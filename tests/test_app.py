import json
import unittest
from datetime import date
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from expense_tracker import extraction, storage


ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "assets" / "images"


class ExpenseAppTests(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.multiple(storage, DATA_DIR=folder, DB_PATH=folder / "database.csv"))
        client = self.enterContext(patch.object(extraction, "get_client")).return_value
        self.generate = client.models.generate_content
        self.generate.side_effect = AssertionError("Unexpected Gemini call")

    def run_app(self):
        app = AppTest.from_file(ROOT / "app.py", default_timeout=10).run()
        self.assertFalse(app.exception)
        return app

    def report(self, page):
        app = AppTest.from_string(
            f"from expense_tracker.ui.reports import {page}\n{page}()",
            default_timeout=10,
        ).run()
        self.assertFalse(app.exception)
        return app

    def sample_uploads(self):
        images = sorted(IMAGES.glob("*.jpg"))
        self.assertGreaterEqual(len(images), 6, "Cần ít nhất 6 ảnh JPEG mẫu.")
        return [(image.name, image.read_bytes(), "image/jpeg") for image in images[:6]]

    def reply(self, payload, *, fenced=False):
        response = json.dumps(payload, ensure_ascii=False)
        self.generate.side_effect = None
        self.generate.return_value = SimpleNamespace(
            text=f"```json\n{response}\n```" if fenced else response,
        )

    def test_photo_review_saves_corrected_values_and_rejects_same_image(self):
        upload = self.sample_uploads()[0]
        image_id = sha256(upload[1]).hexdigest()
        self.reply({
            "ten_cua_hang": "Cửa hàng giả lập",
            "ngay_thanh_toan": "2026-12-01",
            "tong_tien": 10000,
            "danh_muc": "Ăn uống",
            "danh_sach_mon": [{"ten_mon": "Trà đá", "gia": 10000}],
        }, fenced=True)
        app = self.run_app()
        app.file_uploader[0].set_value(upload).run()
        app.button[0].click().run()

        self.assertFalse(app.exception)
        self.assertTrue(storage.load_expenses().empty)
        self.assertEqual(app.number_input(key=f"total_{image_id}").value, 10000)
        pixels = self.generate.call_args.kwargs["contents"][0]
        self.assertEqual(pixels.mode, "RGB")
        app.text_input(key=f"store_{image_id}").set_value("Cửa hàng đã sửa")
        app.number_input(key=f"total_{image_id}").set_value(12000)
        app.button(key=f"save_{image_id}").click().run()

        self.assertFalse(app.exception)
        self.assertEqual(app.success[0].value, "Đã lưu hóa đơn vào sổ.")
        saved = storage.load_expenses().iloc[0]
        self.assertEqual(saved.image_hash, image_id)
        self.assertEqual(saved.ten_cua_hang, "Cửa hàng đã sửa")
        self.assertEqual(saved.tong_tien, 12000)
        details = self.report("invoices")
        self.assertEqual(details.expander[0].label, "Cửa hàng đã sửa · 12.000 đ")
        self.assertEqual(details.text[0].value, "Trà đá · 10.000 đ")

        app.file_uploader[0].set_value(("anh-doi-ten.jpg", upload[1], "image/jpeg")).run()
        self.assertTrue(app.button[0].disabled)
        self.assertTrue(any("đã được dùng" in warning.value for warning in app.warning))
        self.assertEqual(len(storage.load_expenses()), 1)
        self.generate.assert_called_once()

    def test_batch_enforces_upload_limit_and_matches_partial_results_by_id(self):
        uploads = self.sample_uploads()
        unique_uploads = {sha256(upload[1]).hexdigest(): upload for upload in uploads}
        self.assertGreaterEqual(len(unique_uploads), 5, "Cần ít nhất 5 ảnh mẫu khác nhau.")
        first, second, missing, duplicate, last = list(unique_uploads)[:5]
        self.reply([
            {"image_id": last, "invoice": {"tong_tien": 50000}},
            {"image_id": "id-khong-duoc-gui", "invoice": {"tong_tien": 99000}},
            {"image_id": second, "invoice": {"tong_tien": 20000}},
            {"image_id": duplicate, "invoice": {"tong_tien": 40000}},
            {"image_id": first, "invoice": {"tong_tien": 10000}},
            {"image_id": duplicate, "invoice": {"tong_tien": 41000}},
        ])
        app = self.run_app()
        app.file_uploader[0].set_value(uploads).run()
        self.assertTrue(app.button[0].disabled)
        self.assertTrue(any("tối đa 5 ảnh" in warning.value for warning in app.warning))
        self.assertTrue(any("Ảnh trùng trong lượt tải lên" in warning.value for warning in app.warning))
        self.generate.assert_not_called()

        app.file_uploader[0].set_value(list(unique_uploads.values())[:5]).run()
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.generate.assert_called_once()
        contents = self.generate.call_args.kwargs["contents"]
        self.assertEqual(contents[1::2], [f"image_id: {image_id}" for image_id in (
            first, second, missing, duplicate, last,
        )])
        for image_id, amount in [(first, 10000), (second, 20000), (last, 50000)]:
            with self.subTest(image_id=image_id):
                self.assertEqual(app.number_input(key=f"total_{image_id}").value, amount)
        self.assertEqual(set(app.session_state["drafts"]), {first, second, last})
        self.assertEqual(len(app.warning), 2)
        self.assertTrue(storage.load_expenses().empty)

    def test_batch_skips_corrupt_images_without_calling_gemini(self):
        self.assertEqual(extraction.extract_invoice_batch({"broken": BytesIO(b"not a JPEG")}), {})
        self.generate.assert_not_called()

    def test_extraction_failure_does_not_write_invoice(self):
        app = self.run_app()
        app.file_uploader[0].set_value(self.sample_uploads()[0]).run()
        for response in ("", "{invalid"):
            with self.subTest(response=response):
                self.generate.side_effect = None
                self.generate.return_value = SimpleNamespace(text=response)
                app.button[0].click().run()
                self.assertIn("không phải JSON hợp lệ", app.error[0].value)
                self.assertTrue(storage.load_expenses().empty)
        self.generate.side_effect = TimeoutError("Gemini timeout")
        app.button[0].click().run()
        self.assertIn("Gemini timeout", app.error[0].value)
        self.assertTrue(storage.load_expenses().empty)

    def test_manual_entry_and_reports_with_and_without_date(self):
        app = self.run_app()
        app.button(key="FormSubmitter:manual_invoice-Lưu hóa đơn").click().run()
        self.assertTrue(app.error)
        self.assertTrue(storage.load_expenses().empty)
        for name, amount, day, category in [
            ("Quán Trà", 20000, date(2026, 12, 1), "Ăn uống"),
            ("Xe buýt", 10000, None, "Di chuyển"),
        ]:
            app.text_input(key="manual_name").set_value(name)
            app.number_input(key="manual_amount").set_value(amount)
            app.date_input(key="manual_day").set_value(day)
            app.selectbox(key="manual_category").set_value(category)
            app.button(key="FormSubmitter:manual_invoice-Lưu hóa đơn").click().run()
            self.assertFalse(app.exception)
            self.assertTrue(app.success)
        self.generate.assert_not_called()

        monthly = self.report("monthly")
        self.assertEqual([metric.value for metric in monthly.metric], ["20.000 đ", "1", "20.000 đ"])
        categories = self.report("categories")
        self.assertEqual(categories.metric[0].value, "30.000 đ")
        categories.selectbox[0].select_index(1).run()
        self.assertEqual(categories.metric[0].value, "20.000 đ")

        details = self.report("invoices")
        details.text_input[0].set_value("quán trà").run()
        self.assertEqual(details.metric[0].value, "1")
        self.assertEqual(details.expander[0].label, "Quán Trà · 20.000 đ")
        details.text_input[0].set_value("")
        details.radio[0].set_value("Chưa có ngày").run()
        self.assertEqual(details.expander[0].label, "Xe buýt · 10.000 đ")

    def test_reports_handle_empty_ledger_and_month_boundaries(self):
        monthly = self.report("monthly")
        self.assertEqual(monthly.info[0].value, "Chưa có hóa đơn có ngày thanh toán.")
        for day, amount in [("2025-12-31", 10000), ("2026-01-01", 30000), ("2026-03-01", 50000)]:
            storage.save_expense({"ngay_thanh_toan": day, "tong_tien": amount})

        monthly.run()
        self.assertEqual(monthly.selectbox[0].value, 2026)
        self.assertEqual(monthly.metric[0].value, "50.000 đ")
        monthly.selectbox[1].select_index(1).run()
        self.assertEqual([metric.value for metric in monthly.metric], ["0 đ", "0", "—"])
        monthly.selectbox[0].set_value(2025).run()
        self.assertEqual(monthly.metric[0].value, "10.000 đ")

        details = self.report("invoices")
        details.radio[0].set_value("Khoảng ngày").run()
        details.date_input[0].set_value((date(2025, 12, 31), date(2026, 1, 1))).run()
        self.assertFalse(details.exception)
        self.assertEqual([metric.value for metric in details.metric], ["2", "40.000 đ"])

    def test_invoice_results_paginate_at_nine_records(self):
        for day in range(1, 9):
            storage.save_expense({"ngay_thanh_toan": f"2026-12-{day:02}", "tong_tien": 1000})
        details = self.report("invoices")
        self.assertEqual(len(details.expander), 8)
        self.assertFalse(details.selectbox)

        storage.save_expense({"ten_cua_hang": "Cửa hàng cũ nhất", "tong_tien": 1000})
        details.run()
        self.assertEqual(len(details.expander), 8)
        details.selectbox[0].set_value(2).run()
        self.assertFalse(details.exception)
        self.assertEqual(len(details.expander), 1)
        self.assertEqual(details.expander[0].label, "Cửa hàng cũ nhất · 1.000 đ")
