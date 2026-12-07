import os
import json
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image
from expense_tracker.invoice import CATEGORIES, normalize_draft

# Đường dẫn tuyệt đối đến thư mục gốc dự án (file này nằm trong utils/)
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

MODEL_NAME = "gemini-3.5-flash-lite"

PROMPT = """
Bạn là hệ thống trích xuất dữ liệu từ ảnh hóa đơn, biên lai và chứng từ thanh toán.

Hãy đọc ảnh và chỉ trả về một đối tượng JSON hợp lệ.
Không sử dụng markdown ```json, không giải thích và không thêm lời chào.

Quy tắc:
1. "ten_cua_hang" là tên cửa hàng, siêu thị, nhà hàng hoặc đơn vị cung cấp dịch vụ.
   Ví dụ: EVN, công ty nước, nhà mạng, bệnh viện hoặc trường học.
2. Nếu không xác định được giá trị nào, trả về null, không tự suy đoán.
3. "ngay_thanh_toan" là ngày khách hàng thực sự thanh toán.
   Nếu ảnh chỉ có ngày phát hành hoặc hạn thanh toán mà không có ngày thanh toán, trả về null.
4. Ngày phải có định dạng YYYY-MM-DD.
5. "tong_tien" là số tiền cuối cùng khách hàng phải trả hoặc đã trả.
6. Các giá tiền phải là số, không chứa dấu chấm phân cách, ký hiệu tiền tệ hoặc chữ.
7. "danh_muc" chỉ nhận một trong các giá trị:
   {categories}.
8. Với hóa đơn dịch vụ không có danh sách món, hãy tạo một mục mô tả dịch vụ.
   Ví dụ: "Tiền điện tháng 10/2026", "Cước Internet tháng 10/2026".
9. Không được tự tạo thông tin không xuất hiện hoặc không thể suy ra chắc chắn từ ảnh.

Cấu trúc JSON:
{
  "ten_cua_hang": "Tên cửa hàng hoặc đơn vị cung cấp dịch vụ",
  "ngay_thanh_toan": "YYYY-MM-DD hoặc null",
  "tong_tien": 65000,
  "danh_muc": "Một trong các danh mục quy định",
  "danh_sach_mon": [
    {
      "ten_mon": "Tên mặt hàng hoặc nội dung dịch vụ",
      "gia": 65000
    }
  ]
}
""".replace("{categories}", ", ".join(json.dumps(category, ensure_ascii=False) for category in CATEGORIES))


def get_client():
    """Tạo client Gemini bằng khóa trong biến môi trường GEMINI_API_KEY.

    Returns:
        Đối tượng genai.Client dùng để gửi yêu cầu đến Gemini.

    Raises:
        RuntimeError: Khi biến GEMINI_API_KEY thiếu hoặc rỗng.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Chưa có GEMINI_API_KEY. Hãy tạo file .env theo hướng dẫn trong README.")
    return genai.Client(api_key=api_key)


def extract_invoice_data(image_path):
    """Chuyển ảnh hóa đơn sang RGB, gửi đến Gemini và chuẩn hóa bản nháp.

    Args:
        image_path: Đường dẫn ảnh hoặc luồng ảnh nhị phân Pillow có thể đọc.

    Returns:
        Dict bản nháp gồm tên cửa hàng, ngày, tổng tiền, danh mục và các món.

    Raises:
        OSError: Khi không thể mở hoặc giải mã ảnh.
        Image.DecompressionBombError: Khi ảnh vượt giới hạn an toàn của Pillow.
        RuntimeError: Khi chưa có khóa Gemini.
        ValueError: Khi phản hồi không phải JSON hoặc thiếu dữ liệu hóa đơn.
        google.genai.errors.APIError: Khi SDK nhận lỗi từ Gemini.
    """
    with Image.open(image_path) as image:
        invoice = normalize_draft(_generate_json([image.convert("RGB"), PROMPT]))
    if invoice is None:
        raise ValueError("AI không trả về dữ liệu hóa đơn hợp lệ.")
    return invoice


def extract_invoice_batch(files):
    """Gửi các ảnh đọc được trong một yêu cầu và ghép bản nháp theo ID ảnh.

    Bỏ qua ảnh Pillow không đọc được, ID lạ, ID xuất hiện nhiều lần và hóa đơn
    không hợp lệ trong phản hồi. Chỉ gọi Gemini khi có ít nhất một ảnh đọc được.

    Args:
        files: Mapping từ ID ảnh kiểu chuỗi đến luồng ảnh có thể tua về đầu.

    Returns:
        Dict ánh xạ ID ảnh đã gửi đến bản nháp hợp lệ, có thể rỗng.

    Raises:
        RuntimeError: Khi cần gọi Gemini nhưng chưa có khóa.
        ValueError: Khi phản hồi không phải JSON hoặc không có dạng mảng.
        google.genai.errors.APIError: Khi SDK nhận lỗi từ Gemini.
    """
    rules = PROMPT.replace(
        "Hãy đọc ảnh và chỉ trả về một đối tượng JSON hợp lệ.",
        "Áp dụng các quy tắc và cấu trúc hóa đơn dưới đây riêng cho từng ảnh.",
    )
    contents = [
        rules
        + '\nTrả về một mảng JSON. Mỗi phần tử có "image_id" đúng như nhãn ngay trước ảnh '
        + 'và "invoice" là đối tượng hóa đơn theo cấu trúc trên. Nếu không đọc được, '
        + 'đặt "invoice" thành null. Trả về đúng một phần tử cho mỗi ID, không gộp ảnh.'
    ]
    expected = set()
    for image_id, uploaded in files.items():
        uploaded.seek(0)
        try:
            with Image.open(uploaded) as image:
                rgb = image.convert("RGB")
        except (OSError, ValueError, Image.DecompressionBombError):
            continue
        contents.extend([f"image_id: {image_id}", rgb])
        expected.add(image_id)

    if not expected:
        return {}
    response = _generate_json(contents)
    if not isinstance(response, list):
        raise ValueError("AI không trả về danh sách kết quả cho nhóm ảnh.")

    invoices = {}
    seen = set()
    for result in response:
        if not isinstance(result, dict):
            continue
        image_id = result.get("image_id")
        if not isinstance(image_id, str) or image_id not in expected:
            continue
        if image_id in seen:
            invoices.pop(image_id, None)
            continue
        seen.add(image_id)
        invoice = normalize_draft(result.get("invoice"))
        if invoice is not None:
            invoices[image_id] = invoice
    return invoices


def _generate_json(contents):
    """Yêu cầu Gemini trả JSON và giải mã phần văn bản của phản hồi.

    Bỏ dấu hàng rào Markdown nếu mô hình vẫn chèn chúng vào kết quả.

    Args:
        contents: Nội dung gửi cho SDK, gồm lời nhắc, ảnh và nhãn ảnh nếu có.

    Returns:
        Giá trị Python giải mã từ JSON, chẳng hạn dict hoặc list.

    Raises:
        RuntimeError: Khi chưa có khóa Gemini.
        ValueError: Khi văn bản phản hồi không phải JSON hợp lệ.
        google.genai.errors.APIError: Khi SDK nhận lỗi từ Gemini.
    """
    client = get_client()
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=contents,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )

    text = (response.text or "").strip()
    # Dự phòng: bỏ markdown nếu mô hình vẫn trả về ```json
    text = text.replace("```json", "").replace("```", "").strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise ValueError(f"AI trả về không phải JSON hợp lệ: {text[:200]}") from e


# --- CHẠY TEST TRỰC TIẾP ---
if __name__ == "__main__":
    test_image = BASE_DIR / "assets" / "images" / "nghieng.png"
    print("Đang gửi ảnh lên Gemini API...")
    try:
        hoa_don = extract_invoice_data(test_image)
    except Exception as e:
        print("Lỗi:", e)
        raise SystemExit(1)

    print("\n--- KẾT QUẢ AI TRẢ VỀ ---")
    print(json.dumps(hoa_don, ensure_ascii=False, indent=2))
    print("Tổng tiền:", hoa_don.get("tong_tien"))
