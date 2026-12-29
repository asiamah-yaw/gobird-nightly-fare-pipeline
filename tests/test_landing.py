"""Landing against a real PostgreSQL, in a database made for the test and removed after it.

    docker compose exec airflow-scheduler python -m unittest discover -s /opt/airflow/tests -v
"""
import csv
import datetime as dt
import os
import pathlib
import shutil
import sys
import tempfile
import unittest
from contextlib import closing
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "dags"))

try:
    from gobird import landing, settings
except ModuleNotFoundError as missing:
    raise unittest.SkipTest(f"{missing.name} is only installed in the Airflow container")

from gobird.consolidators import ALL, CONSOLIDATOR_B, identify  # noqa: E402
from gobird.file_checks import BadFile  # noqa: E402

DAY = dt.date(2026, 9, 5)
TEST_DB = "gobird_landing_test"
HEADER = ",".join(CONSOLIDATOR_B.columns)
ROW = "FA-9000{n},24-08-2026,EK,DAC,DXB,01-10-2026,,Y,\"BDT 1,100.00\",10,1,,BDT,1,FLYASIA"


def run_sql(statement, values=()):
    with closing(settings.connect()) as connection:
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.execute(statement, values)
            return cursor.fetchall() if cursor.description else None


class FileNames(unittest.TestCase):
    def test_accepted_names(self):
        for name, date, hour in (("fares_consolidator_b.csv", None, None),
                           ("fares_consolidator_b_2026-09-06.csv", dt.date(2026, 9, 6), None),
                           ("fares_consolidator_b_2026-09-06T14.csv", dt.date(2026, 9, 6), 14)):
            self.assertEqual(identify(name), (CONSOLIDATOR_B, date, hour))

    def test_other_names_are_unknown(self):
        for name in ("fares_consolidator_c.csv", "fares_consolidator_b_20260906.csv",
                     "fares_consolidator_b_2026-02-31.csv", "fares_consolidator_b_2026-09-06T24.csv",
                     "fares_consolidator_b.csv.bak", "Fares_consolidator_b.csv", "report.xlsx"):
            self.assertIsNone(identify(name), name)


class Landing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run_sql(f"DROP DATABASE IF EXISTS {TEST_DB}")
        run_sql(f"CREATE DATABASE {TEST_DB}")
        cls.env = mock.patch.dict(os.environ, GOBIRD_DB_NAME=TEST_DB)
        cls.env.start()
        run_sql("CREATE SCHEMA raw")

    @classmethod
    def tearDownClass(cls):
        cls.env.stop()
        run_sql(f"DROP DATABASE {TEST_DB}")

    def setUp(self):
        landing.create_raw_tables()
        run_sql("TRUNCATE raw.withdrawn_files, raw.landing_log, raw.consolidator_a, raw.consolidator_b")
        self.folder = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)
        patch = mock.patch.object(settings, "DATA_DIR", self.folder)
        patch.start()
        self.addCleanup(patch.stop)

    def send(self, name, *numbers, content=None):
        text = content or "\n".join([HEADER, *(ROW.format(n=n) for n in numbers)]) + "\n"
        (self.folder / name).write_bytes(text if isinstance(text, bytes) else text.encode())

    def land(self, day=DAY, **options):
        return landing.land(CONSOLIDATOR_B, day, "test", **options)

    def rows(self):
        return run_sql("SELECT count(*) FROM raw.consolidator_b")[0][0]

    def statuses(self):
        return [r[0] for r in run_sql("SELECT status FROM raw.landing_log ORDER BY landing_id")]

    def test_every_real_row_lands_exactly_as_sent(self):
        for consolidator in ALL:
            path = self.folder / f"{consolidator.file_stem}.csv"
            shutil.copy(ROOT / "data" / path.name, path)
            landing.land(consolidator, DAY, "test")
            with path.open(encoding="utf-8", newline="") as handle:
                in_file = [tuple(row) for row in csv.reader(handle)][1:]
            columns = ", ".join(f'"{c}"' for c in consolidator.columns)
            in_raw = run_sql(f"SELECT {columns} FROM {consolidator.raw_table} ORDER BY _line_number")
            self.assertEqual(len(in_raw), len(in_file))
            self.assertEqual(in_raw, in_file)

    def test_raw_columns_are_the_file_columns_as_text(self):
        for consolidator in ALL:
            schema, table = consolidator.raw_table.split(".")
            found = run_sql("SELECT column_name, data_type FROM information_schema.columns "
                            "WHERE table_schema = %s AND table_name = %s "
                            "AND column_name NOT LIKE '\\_%%' ORDER BY ordinal_position", (schema, table))
            self.assertEqual(found, [(c, "text") for c in consolidator.columns])

    def test_a_new_column_is_added_to_the_table_we_already_have(self):
        self.addCleanup(run_sql, "DROP TABLE raw.consolidator_b")       # the next test makes it again
        self.send("fares_consolidator_b.csv", 1)
        self.land()
        run_sql("ALTER TABLE raw.consolidator_b DROP COLUMN source")    # as if the layout had just got it
        self.send("fares_consolidator_b.csv", 1, 2)
        self.land()
        self.assertEqual(run_sql("SELECT source, count(*) FROM raw.consolidator_b GROUP BY 1 ORDER BY 1"), [("FLYASIA", 2), (None, 1)])

    def test_same_file_twice_lands_once(self):
        self.send("fares_consolidator_b.csv", 1, 2)
        self.land()
        self.land()
        self.assertEqual((self.rows(), self.statuses()), (2, ["loaded", "skipped"]))

    def test_yesterdays_file_under_a_new_name_is_refused(self):
        tomorrow = DAY + dt.timedelta(days=1)
        self.send("fares_consolidator_b_2026-09-05.csv", 1, 2)
        self.land()
        self.send("fares_consolidator_b_2026-09-06.csv", 1, 2)
        words = "2026-09-06.csv: this is the same file as fares_consolidator_b_2026-09-05.csv"
        self.refused(lambda: self.land(tomorrow), words)
        self.refused(lambda: self.land(tomorrow), words)        # running the night again does not make it new
        self.land()                                             # the first night again stays silent
        self.send("fares_consolidator_b_2026-09-06.csv", 3)
        self.land(tomorrow)
        self.assertEqual((self.rows(), self.statuses()), (3, ["loaded", "refused", "refused", "skipped", "loaded"]))

    def test_changed_file_is_added_as_a_new_version(self):
        self.send("fares_consolidator_b.csv", 1, 2)
        self.land()
        self.send("fares_consolidator_b.csv", 1, 2, 3)
        self.land()
        self.assertEqual((self.rows(), self.statuses()), (5, ["loaded", "loaded"]))

    def test_only_files_of_the_run_date_are_taken(self):
        self.send("fares_consolidator_b_2026-09-05T08.csv", 1)
        self.send("fares_consolidator_b_2026-09-05T09.csv", 2)
        self.send("fares_consolidator_b_2026-09-06.csv", 3)
        self.land(hours_due=0)
        self.assertEqual(run_sql("SELECT ref, _file_date FROM raw.consolidator_b ORDER BY ref"),
                         [("FA-90001", DAY), ("FA-90002", DAY)])

    def refused(self, step, words):
        before = self.rows()
        with self.assertRaises(BadFile) as caught:
            step()
        self.assertIn(words, str(caught.exception))
        logged = run_sql("SELECT status, reason FROM raw.landing_log ORDER BY landing_id DESC LIMIT 1")[0]
        self.assertEqual(logged[0], "refused")
        self.assertIn(words, logged[1])
        self.assertEqual(self.rows(), before)

    def test_junk_file_is_refused_and_changes_nothing(self):
        self.send("fares_consolidator_b.csv", 1, 2)
        self.land()
        self.send("fares_consolidator_b.csv", content=b"\x89PNG\xff\xfe" * 40)
        self.refused(self.land, "not a readable text file")

    def test_changed_layout_is_refused_and_changes_nothing(self):
        self.send("fares_consolidator_b.csv", content=HEADER.replace("grand_total", "total") + "\n" + ROW.format(n=1))
        self.refused(self.land, "Missing: ['grand_total']")

    def test_missing_file_is_refused(self):
        self.refused(self.land, "did not arrive")

    def test_a_day_without_a_file_is_noticed_beside_the_undated_file(self):
        tomorrow = DAY + dt.timedelta(days=1)
        self.send("fares_consolidator_b.csv", 1, 2)
        self.land()
        self.land(tomorrow)         # with only undated files, the freshness check watches for new rows
        self.send("fares_consolidator_b_2026-09-05.csv", 3)
        self.land()
        self.refused(lambda: self.land(tomorrow), "2026-09-06.csv: the file did not arrive")
        self.send("fares_consolidator_b_2026-09-06.csv", 4)
        self.land(tomorrow)
        self.assertEqual(self.rows(), 4)

    def test_missing_hours_are_named(self):
        for hour in range(24):
            if hour not in (5, 17):
                self.send(f"fares_consolidator_b_2026-09-05T{hour:02}.csv", hour)
        with self.assertRaisesRegex(BadFile, "2026-09-05: no file for hour 05, 17"):
            self.land()
        self.assertEqual(self.rows(), 22)       # the hours that came are loaded
        self.land(hours_due=5)      # at 05:00 nothing is missing yet

    def test_wrong_name_is_refused(self):
        self.send("fares_consolidator_b_20260905.csv", 1)
        self.refused(lambda: landing.refuse_unknown_files("test"), "not one we know")

    def test_good_file_lands_when_another_is_refused(self):
        self.send("fares_consolidator_b_2026-09-05T08.csv", 1)
        self.send("fares_consolidator_b_2026-09-05T09.csv", content="junk")
        with self.assertRaises(BadFile):
            self.land(hours_due=0)
        self.assertEqual((self.rows(), self.statuses()), (1, ["loaded", "refused"]))

    def test_a_crash_halfway_leaves_nothing_behind(self):
        self.send("fares_consolidator_b.csv", 1, 2)
        real = landing._RowStream._read

        def breaks(path, entry, chunk_rows):
            yield from real(path, entry, chunk_rows)
            raise OSError("the disk went away")

        with mock.patch.object(landing._RowStream, "_read", staticmethod(breaks)), self.assertRaises(Exception):
            self.land()
        self.assertEqual((self.rows(), self.statuses()), (0, []))
        self.land()
        self.assertEqual((self.rows(), self.statuses()), (2, ["loaded"]))


if __name__ == "__main__":
    unittest.main()
