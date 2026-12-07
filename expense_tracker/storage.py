import json
from uuid import uuid4
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock

import pandas as pd
from expense_tracker.invoice import CATEGORIES, parse_payment_date, parse_vnd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "database.csv"

COLUMNS = ["ngay_thanh_toan", "ten_cua_hang", "tong_tien", "danh_muc", "danh_sach_mon", "image_hash"]
DATABASE_LOCK = Lock()


class DuplicateImageError(ValueError):
    """Ảnh này đã được dùng cho một hóa đơn đã lưu."""


def ensure_database():
    """Tạo thư mục dữ liệu và khởi tạo CSV có hàng tiêu đề khi chưa có sổ.

    Raises:
        OSError: Khi không thể tạo thư mục hoặc tệp CSV.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not DB_PATH.exists():
        pd.DataFrame(columns=COLUMNS).to_csv(DB_PATH, index=False, encoding="utf-8-sig")


def load_expenses():
    """Đọc sổ chi tiêu dưới khóa và chuẩn bị cột tổng tiền cho báo cáo.

    Returns:
        DataFrame chứa mọi hóa đơn, gồm ID và mã băm ảnh. Tổng tiền được
        chuyển sang kiểu số và dùng 0 cho ô thiếu hoặc không đọc được.

    Raises:
        OSError: Khi không thể đọc hoặc cập nhật tệp CSV.
        pd.errors.ParserError: Khi pandas không thể phân tích cấu trúc CSV.
    """
    with DATABASE_LOCK:
        df = _read_rows()
    df["tong_tien"] = pd.to_numeric(df["tong_tien"], errors="coerce").fillna(0)
    return df


def _clean_record(record):
    """Chuẩn hóa dữ liệu hóa đơn thành các giá trị có thể ghi vào CSV.

    Args:
        record: Mapping chứa tổng tiền và các trường hóa đơn tùy chọn, gồm
            tên cửa hàng, ngày, danh mục, danh sách món và mã băm ảnh.

    Returns:
        Dict gồm các cột dữ liệu hóa đơn. Ngày bỏ trống thành None, danh mục
        ngoài danh sách thành Khác và danh sách món được mã hóa thành JSON.

    Raises:
        ValueError: Khi ngày hoặc tổng tiền không hợp lệ.
        TypeError: Khi danh sách món chứa giá trị không thể mã hóa JSON.
    """
    danh_sach = record.get("danh_sach_mon") or []
    total = parse_vnd(record.get("tong_tien"))
    if total is None:
        raise ValueError("Tổng tiền phải là số nguyên VND không âm.")
    category = str(record.get("danh_muc") or "Khác").strip()
    return {
        "ngay_thanh_toan": parse_payment_date(record.get("ngay_thanh_toan")),
        "ten_cua_hang": str(record.get("ten_cua_hang") or "").strip(),
        "tong_tien": total,
        "danh_muc": category if category in CATEGORIES else "Khác",
        "danh_sach_mon": json.dumps(danh_sach, ensure_ascii=False),
        "image_hash": record.get("image_hash") or "",
    }


def save_expense(record):
    """Thêm hóa đơn có ID mới vào sổ chi tiêu.

    Giữ cùng một khóa trong lúc đọc, kiểm tra trùng ảnh và cập nhật CSV.

    Args:
        record: Mapping chứa các trường hóa đơn. Nếu có mã băm ảnh, mã này
            được đối chiếu với các hóa đơn đã lưu.

    Raises:
        DuplicateImageError: Khi mã băm ảnh đã xuất hiện trong sổ.
        ValueError: Khi ngày hoặc tổng tiền không hợp lệ.
        TypeError: Khi danh sách món không thể mã hóa JSON.
        OSError: Khi không thể đọc hoặc cập nhật tệp CSV.
    """
    row = _clean_record(record)
    with DATABASE_LOCK:
        df = _read_rows()
        row["invoice_id"] = uuid4().hex
        if row["image_hash"] and df["image_hash"].eq(row["image_hash"]).any():
            raise DuplicateImageError

        updated = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
        _write_rows(updated)


def _write_rows(updated):
    """Ghi toàn bộ sổ ra tệp tạm cùng thư mục rồi thay thế CSV hiện tại.

    Dọn tệp tạm sau khi thử ghi, kể cả khi ghi hoặc thay thế thất bại.

    Args:
        updated: DataFrame chứa toàn bộ nội dung sổ sau khi cập nhật.

    Raises:
        OSError: Khi không thể tạo, ghi, thay thế hoặc dọn tệp.
    """
    with NamedTemporaryFile(dir=DB_PATH.parent, delete=False) as temporary:
        temporary_path = Path(temporary.name)
    try:
        updated.to_csv(temporary_path, index=False, encoding="utf-8-sig")
        temporary_path.replace(DB_PATH)
    finally:
        temporary_path.unlink(missing_ok=True)


def _read_rows():
    """Đọc các hàng CSV dưới dạng chuỗi, giữ ô trống là chuỗi rỗng.

    Bổ sung cột mã băm rỗng khi cần. Nếu sổ cũ chưa có cột ID hóa đơn, cấp ID
    cho từng hàng và ghi lại CSV. Hàm gọi cần giữ DATABASE_LOCK trong quá trình đọc.

    Returns:
        DataFrame chứa các hàng và các cột đã được bổ sung.

    Raises:
        OSError: Khi không thể tạo, đọc hoặc cập nhật tệp CSV.
        pd.errors.ParserError: Khi pandas không thể phân tích cấu trúc CSV.
    """
    ensure_database()
    rows = pd.read_csv(DB_PATH, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    if "image_hash" not in rows:
        rows["image_hash"] = ""
    if "invoice_id" not in rows:
        rows["invoice_id"] = [uuid4().hex for _ in rows.index]
        _write_rows(rows)
    return rows


def change_invoice(invoice_id, changes=None):
    """Cập nhật hoặc xóa đúng một hóa đơn trong sổ theo ID.

    Args:
        invoice_id: ID của hóa đơn đã lưu.
        changes: Mapping các trường hóa đơn theo định dạng của save_expense,
            hoặc None để xóa. Khi sửa, chỉ ghi tên cửa hàng, ngày thanh toán,
            tổng tiền và danh mục.

    Raises:
        ValueError: Khi ID không khớp đúng một hàng, hoặc ngày hay tổng tiền
            của dữ liệu sửa không hợp lệ.
        TypeError: Khi danh sách món được truyền vào không thể mã hóa JSON.
        OSError: Khi không thể đọc hoặc cập nhật tệp CSV.
    """
    with DATABASE_LOCK:
        rows = _read_rows()
        matches = rows["invoice_id"].eq(invoice_id)
        if matches.sum() != 1:
            raise ValueError("Không tìm thấy hóa đơn. Hãy tải lại trang.")
        if changes is None:
            rows = rows.loc[~matches]
        else:
            clean = _clean_record(changes)
            for field in ("ten_cua_hang", "ngay_thanh_toan", "tong_tien", "danh_muc"):
                rows.loc[matches, field] = str(clean[field] if clean[field] is not None else "")
        _write_rows(rows)
