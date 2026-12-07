import re
from datetime import date
from decimal import Decimal
from numbers import Integral


CATEGORIES = (
    "Ăn uống", "Mua sắm", "Di chuyển", "Hóa đơn & tiện ích",
    "Y tế", "Giáo dục", "Giải trí", "Khác",
)
MAX_VND = 2**53 - 1  # Giới hạn số nguyên chính xác của ô nhập trên trình duyệt.


def parse_vnd(value):
    """Chuẩn hóa số tiền thành số nguyên VND trong giới hạn ô nhập.

    Args:
        value: Số nguyên, số thực có giá trị nguyên, Decimal có giá trị nguyên
            hoặc chuỗi chữ số có thể dùng dấu chấm phân cách hàng nghìn.

    Returns:
        Số nguyên từ 0 đến MAX_VND, hoặc None nếu giá trị thiếu, sai định dạng
        hay ngoài giới hạn. Giá trị bool cũng được xem là không hợp lệ.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, Integral):
        return int(value) if 0 <= value <= MAX_VND else None
    if isinstance(value, (float, Decimal)):
        amount = Decimal(str(value))
        if amount.is_finite() and 0 <= amount <= MAX_VND and amount == amount.to_integral_value():
            return int(amount)
    if isinstance(value, str):
        value = value.strip()
        if re.fullmatch(r"[0-9]+|[0-9]{1,3}(?:\.[0-9]{3})+", value):
            digits = value.replace(".", "").lstrip("0")
            if len(digits) <= len(str(MAX_VND)):
                amount = int(digits or "0")
                return amount if amount <= MAX_VND else None
    return None


def parse_payment_date(value):
    """Chuẩn hóa ngày thanh toán và kiểm tra ngày theo lịch.

    Args:
        value: Ngày hoặc giá trị có biểu diễn chuỗi theo dạng YYYY-MM-DD.
            None, chuỗi rỗng và chuỗi "none" hoặc "null" biểu thị ngày bỏ trống.

    Returns:
        Chuỗi ngày YYYY-MM-DD hoặc None nếu bỏ trống.

    Raises:
        ValueError: Khi ngày sai định dạng hoặc không tồn tại trên lịch.
    """
    if value is None:
        return None
    value = str(value).strip()
    if value.lower() in {"", "none", "null"}:
        return None
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("Ngày thanh toán phải đúng dạng YYYY-MM-DD.")
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise ValueError("Ngày thanh toán không hợp lệ.") from None


def normalize_draft(invoice):
    """Chuẩn hóa các trường AI trích xuất để người dùng duyệt hóa đơn.

    Giữ nguyên chuỗi ngày sai để người dùng có thể sửa, dùng danh mục Khác
    khi cần và chỉ giữ các mục có tên kiểu chuỗi. Tiền thiếu hoặc sai thành None.

    Args:
        invoice: Dữ liệu đã giải mã từ phản hồi của Gemini.

    Returns:
        Dict gồm tên cửa hàng, ngày thanh toán, tổng tiền, danh mục và danh
        sách món. Trả về None nếu đầu vào không phải dict hoặc không có trường
        hóa đơn nào được nhận diện.
    """
    if not isinstance(invoice, dict) or not invoice.keys() & {
        "ten_cua_hang", "ngay_thanh_toan", "tong_tien", "danh_muc", "danh_sach_mon",
    }:
        return None
    store = invoice.get("ten_cua_hang")
    raw_date = invoice.get("ngay_thanh_toan")
    try:
        payment_date = parse_payment_date(raw_date)
    except ValueError:
        payment_date = raw_date if isinstance(raw_date, str) else None
    category = invoice.get("danh_muc")
    items = invoice.get("danh_sach_mon")
    return {
        "ten_cua_hang": store.strip() if isinstance(store, str) else "",
        "ngay_thanh_toan": payment_date,
        "tong_tien": parse_vnd(invoice.get("tong_tien")),
        "danh_muc": category if category in CATEGORIES else "Khác",
        "danh_sach_mon": [
            {"ten_mon": item["ten_mon"].strip(), "gia": parse_vnd(item.get("gia"))}
            for item in (items if isinstance(items, list) else [])
            if isinstance(item, dict) and isinstance(item.get("ten_mon"), str)
        ],
    }
