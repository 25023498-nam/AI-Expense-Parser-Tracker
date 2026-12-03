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
    """Đọc số nguyên VND hoặc chuỗi có dấu phân cách hàng nghìn."""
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
    """Chuẩn hóa ngày ISO hoặc trả về None nếu chưa có ngày."""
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
    """Kiểm tra dữ liệu AI trước khi đưa vào biểu mẫu."""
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
