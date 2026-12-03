import json

from expense_tracker.storage import COLUMNS, DuplicateImageError, _clean_record

import pandas as pd
import streamlit as st

# Fictional invoices used in the preview, including a record without a date.
SAMPLE = (
    ("2026-07-11", "Nhà sách Mây", 840000, "Giáo dục"),
    ("2026-07-24", "Chợ Buổi Sáng", 460000, "Ăn uống"),
    ("2026-08-04", "Điện & nước", 975000, "Hóa đơn & tiện ích"),
    ("2026-08-12", "Siêu thị An Nhiên", 1320000, "Ăn uống"),
    ("2026-09-02", "Vé tàu", 350000, "Di chuyển"),
    ("2026-09-14", "Góc Bếp", 720000, "Ăn uống"),
    ("2026-09-27", "Điện & nước", 1020000, "Hóa đơn & tiện ích"),
    ("2026-10-04", "Rạp Sân Ga", 280000, "Giải trí"),
    ("2026-10-12", "Siêu thị An Nhiên", 1450000, "Ăn uống"),
    ("2026-10-23", "Tiệm Nhà Gỗ", 1230000, "Mua sắm"),
    ("2026-10-25", "Điện & nước", 1050000, "Hóa đơn & tiện ích"),
    ("2026-11-03", "Vé tàu", 560000, "Di chuyển"),
    ("2026-11-08", "Siêu thị An Nhiên", 940000, "Ăn uống"),
    ("2026-11-13", "Góc Bếp", 420000, "Ăn uống"),
    ("2026-11-19", "Tiệm Nhà Gỗ", 685000, "Mua sắm"),
    ("2026-11-24", "Điện & nước", 1040000, "Hóa đơn & tiện ích"),
    ("2026-11-28", "Nhà sách Mây", 245000, "Giáo dục"),
    (None, "Quầy tạp hóa", 80000, "Khác"),
)


SAMPLE_ITEMS = {
    "2026-11-28": [{"ten_mon": "Sổ tay", "gia": 95000}, {"ten_mon": "Sách", "gia": 150000}],
    "2026-11-24": [{"ten_mon": "Tiền điện", "gia": 820000}, {"ten_mon": "Tiền nước", "gia": 220000}],
}


def load_expenses():
    rows = [(*record, json.dumps(SAMPLE_ITEMS.get(record[0], []), ensure_ascii=False), None)
            for record in SAMPLE]
    rows.extend(tuple(row[field] for field in COLUMNS) for row in st.session_state.get("demo_expenses", []))
    return pd.DataFrame(rows, columns=COLUMNS)


def save_expense(record):
    row = _clean_record(record)
    if load_expenses()["image_hash"].eq(row["image_hash"]).any():
        raise DuplicateImageError
    st.session_state.setdefault("demo_expenses", []).append(row)


def extract_invoice_data(uploaded):
    return {
        "ten_cua_hang": "Cửa hàng mẫu",
        "ngay_thanh_toan": "2026-11-30",
        "tong_tien": 125000,
        "danh_muc": "Ăn uống",
        "danh_sach_mon": [{"ten_mon": "Mặt hàng mẫu", "gia": 125000}],
    }


def extract_invoice_batch(pending):
    return {key: extract_invoice_data(uploaded) for key, uploaded in pending.items()}
