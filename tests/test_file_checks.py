"""Junk files must be refused, and real files must pass.

    python -m unittest discover -s tests -v
"""
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "dags"))

from gobird.consolidators import CONSOLIDATOR_A, CONSOLIDATOR_B  # noqa: E402
from gobird.file_checks import BadFile, check_file  # noqa: E402

HEADER = ",".join(CONSOLIDATOR_B.columns)
ROW = "FA-90001,24-08-2026,EK,DAC,DXB,01-10-2026,,Y,100,10,1,111,BDT,1,FLYASIA"


class FileChecks(unittest.TestCase):
    def refuse(self, content, expected_message):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "fares_consolidator_b.csv"
            if content is not None:
                path.write_bytes(content if isinstance(content, bytes) else content.encode())
            with self.assertRaises(BadFile) as caught:
                check_file(path, CONSOLIDATOR_B)
        self.assertIn(expected_message, str(caught.exception))

    def test_real_files_pass(self):
        for consolidator, rows in ((CONSOLIDATOR_A, 61366), (CONSOLIDATOR_B, 2661)):
            path = ROOT / "data" / f"{consolidator.file_stem}.csv"
            self.assertEqual(check_file(path, consolidator).row_count, rows)

    def test_longer_booking_numbers_pass(self):
        """The numbers grow. File B will pass FA-99999 within weeks (evidence/phase3/04_number_growth.txt)."""
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "fares_consolidator_b.csv"
            path.write_text(f"{HEADER}\n{ROW.replace('FA-90001', 'FA-100000')}\n")
            self.assertEqual(check_file(path, CONSOLIDATOR_B).row_count, 1)

    def test_missing_file(self):
        self.refuse(None, "did not arrive")

    def test_empty_file(self):
        self.refuse("", "empty")

    def test_header_only(self):
        self.refuse(HEADER + "\n", "no bookings")

    def test_web_page_instead_of_csv(self):
        self.refuse("<html><body>503 Service Unavailable</body></html>", "not a booking file. It starts with: <html><body>503")

    def test_binary_content(self):
        self.refuse(b"\x89PNG\xff\xfe\x00\x01" * 50, "not a readable text file")

    def test_renamed_column(self):
        self.refuse(HEADER.replace("grand_total", "total") + "\n" + ROW, "Missing: ['grand_total']")

    def test_reordered_columns(self):
        self.refuse(HEADER.replace("ref,txn_dt", "txn_dt,ref") + "\n" + ROW, "different order")

    def test_file_cut_off(self):
        self.refuse(f"{HEADER}\n{ROW}\n{ROW[:40]}", "cut off")

    def test_one_bad_reference_in_a_hundred_passes_and_two_do_not(self):
        self.refuse(f"{HEADER}\n" + ("x" + ROW + "\n") * 2 + (ROW + "\n") * 98, "2 of 100 rows have no valid ref")
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "fares_consolidator_b.csv"
            path.write_text(f"{HEADER}\nx{ROW}\n" + (ROW + "\n") * 99)
            self.assertEqual(check_file(path, CONSOLIDATOR_B).row_count, 100)

    def test_python_and_dbt_know_the_same_references(self):
        """The pattern is written twice, once for the file and once for the tables."""
        macro = (ROOT / "dbt/macros/usable_reference.sql").read_text()
        self.assertIn(f"'^({CONSOLIDATOR_A.key_pattern}|{CONSOLIDATOR_B.key_pattern})$'", macro)

    def test_rows_without_references(self):
        self.refuse(f"{HEADER}\n" + ("x" + ROW + "\n") * 5, "no valid ref")


if __name__ == "__main__":
    unittest.main()
