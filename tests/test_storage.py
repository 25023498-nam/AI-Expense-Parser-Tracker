import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest.mock import patch

from expense_tracker import storage


class StorageTests(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(TemporaryDirectory()))
        self.db_path = folder / "database.csv"
        self.enterContext(patch.multiple(storage, DATA_DIR=folder, DB_PATH=self.db_path))
        self.invoice = {
            "ngay_thanh_toan": "2026-12-01",
            "ten_cua_hang": "Cửa hàng mẫu",
            "tong_tien": 10000,
            "danh_muc": "Ăn uống",
            "danh_sach_mon": [{"ten_mon": "Trà đá", "gia": 10000}],
            "image_hash": "anh-mau",
        }

    def test_legacy_csv_remains_readable_after_saving_new_invoice(self):
        self.db_path.write_text(
            "ngay_thanh_toan,ten_cua_hang,tong_tien,danh_muc,danh_sach_mon\n"
            ",Hóa đơn cũ,12000,Khác,[]\n",
            encoding="utf-8-sig",
        )
        legacy = storage.load_expenses().iloc[0]
        storage.save_expense(self.invoice)

        rows = storage.load_expenses()
        self.assertEqual(len(rows), 2)
        self.assertTrue(legacy.invoice_id)
        self.assertEqual(rows.iloc[0].invoice_id, legacy.invoice_id)
        self.assertEqual(rows.iloc[0].image_hash, "")
        self.assertEqual(rows.iloc[0].ten_cua_hang, "Hóa đơn cũ")
        self.assertEqual(rows.iloc[1].ten_cua_hang, self.invoice["ten_cua_hang"])
        self.assertEqual(json.loads(rows.iloc[1].danh_sach_mon), self.invoice["danh_sach_mon"])

    def test_concurrent_saves_of_same_image_create_one_invoice(self):
        start = Barrier(2, timeout=5)

        def save():
            start.wait()
            try:
                storage.save_expense(self.invoice)
            except storage.DuplicateImageError:
                return "duplicate"
            return "saved"

        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(save)
            second = executor.submit(save)
            self.assertCountEqual([first.result(), second.result()], ["saved", "duplicate"])
        self.assertEqual(len(storage.load_expenses()), 1)

    def test_edit_and_delete_use_invoice_id(self):
        storage.save_expense(self.invoice)
        storage.save_expense(dict(self.invoice, image_hash=""))
        first, second = storage.load_expenses()["invoice_id"]

        storage.change_invoice(first, dict(self.invoice, tong_tien="15.000"))
        edited = storage.load_expenses().set_index("invoice_id")
        self.assertEqual(edited.loc[first, "tong_tien"], 15000)
        self.assertEqual(edited.loc[second, "tong_tien"], 10000)
        self.assertEqual(edited.loc[first, "image_hash"], self.invoice["image_hash"])
        self.assertEqual(json.loads(edited.loc[first, "danh_sach_mon"]), self.invoice["danh_sach_mon"])

        storage.change_invoice(first)
        with self.assertRaisesRegex(ValueError, "Không tìm thấy hóa đơn"):
            storage.change_invoice(first)
        self.assertEqual(storage.load_expenses()["invoice_id"].tolist(), [second])

    def test_failed_csv_replacement_preserves_previous_file(self):
        storage.save_expense(self.invoice)
        old_csv = self.db_path.read_bytes()
        invoice_id = storage.load_expenses().iloc[0].invoice_id
        operations = [
            (storage.save_expense, (dict(self.invoice, image_hash=""),)),
            (storage.change_invoice, (invoice_id, dict(self.invoice, tong_tien=20000))),
            (storage.change_invoice, (invoice_id,)),
        ]
        for operation, arguments in operations:
            with self.subTest(operation=operation.__name__, arguments=arguments):
                with patch.object(Path, "replace", side_effect=PermissionError("CSV is locked")):
                    with self.assertRaises(PermissionError):
                        operation(*arguments)
                self.assertEqual(self.db_path.read_bytes(), old_csv)
                self.assertEqual(list(self.db_path.parent.iterdir()), [self.db_path])
