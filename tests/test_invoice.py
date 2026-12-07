import unittest

from expense_tracker.invoice import MAX_VND, normalize_draft, parse_payment_date, parse_vnd


class InvoiceValidationTests(unittest.TestCase):
    def test_vnd_accepts_whole_amounts_within_limits(self):
        for value, expected in [(0, 0), (" 65.000 ", 65000), (65000.0, 65000), (MAX_VND, MAX_VND)]:
            with self.subTest(value=value):
                self.assertEqual(parse_vnd(value), expected)

    def test_vnd_rejects_invalid_amounts(self):
        for value in (None, "", True, -1, 12.5, "12.34", "65.000 đ", float("inf"), MAX_VND + 1):
            with self.subTest(value=value):
                self.assertIsNone(parse_vnd(value))

    def test_payment_date_accepts_blank_and_valid_leap_day(self):
        self.assertIsNone(parse_payment_date(""))
        self.assertEqual(parse_payment_date(" 2024-02-29 "), "2024-02-29")

    def test_payment_date_rejects_invalid_dates(self):
        for value in ("2025-02-29", "31/12/2026", "2026-1-02"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_payment_date(value)

    def test_draft_retains_fields_that_require_manual_review(self):
        draft = normalize_draft({
            "ten_cua_hang": "  Cửa hàng mẫu  ",
            "ngay_thanh_toan": "2025-02-29",
            "danh_muc": "Danh mục lạ",
            "danh_sach_mon": [None, {"gia": 1000}, {"ten_mon": " Trà ", "gia": "sai"}],
        })
        self.assertEqual(draft, {
            "ten_cua_hang": "Cửa hàng mẫu",
            "ngay_thanh_toan": "2025-02-29",
            "tong_tien": None,
            "danh_muc": "Khác",
            "danh_sach_mon": [{"ten_mon": "Trà", "gia": None}],
        })
