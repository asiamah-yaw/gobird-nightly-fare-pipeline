"""Send small files through landing and dbt, and check the tables and the dbt tests.

Uses its own database and removes it afterwards. Takes about two minutes.

    docker compose exec airflow-scheduler python -m unittest discover -s /opt/airflow/tests -p test_dbt*.py -v
"""
import datetime as dt
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from test_landing import HEADER, run_sql

from gobird import landing, settings
from gobird.consolidators import CONSOLIDATOR_A, CONSOLIDATOR_B

TEST_DB = "gobird_dbt_test"
A = "{ref},{booked},{code},Emirates,Dhaka,{to},{leaves},,Economy,{base},90,10,{total},BDT,1,web"
B = "{ref},{booked},EK,DAC,DXB,{leaves},,Y,1000,90,10,1100,BDT,1,FLYASIA"
GOOD = {"booked": "2026-09-06", "leaves": "2026-10-20", "code": "EK", "to": "Dubai",
        "base": 900, "total": 1000}


class WithOwnDatabase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run_sql(f"DROP DATABASE IF EXISTS {TEST_DB}")
        run_sql(f"CREATE DATABASE {TEST_DB}")
        cls.addClassCleanup(run_sql, f"DROP DATABASE {TEST_DB}")     # runs last, when we are out of it
        cls.work = pathlib.Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.work)
        (cls.work / "data").mkdir()
        for patch in (mock.patch.dict(os.environ, GOBIRD_DB_NAME=TEST_DB, DBT_TARGET_PATH=str(cls.work),
                                      DBT_LOG_PATH=str(cls.work)),
                      mock.patch.object(settings, "DATA_DIR", cls.work / "data")):
            patch.start()
            cls.addClassCleanup(patch.stop)
        run_sql("CREATE SCHEMA raw")

    def send(self, day, a_rows, b_rows):
        for consolidator, line, rows in ((CONSOLIDATOR_A, A, a_rows), (CONSOLIDATOR_B, B, b_rows)):
            header = HEADER if consolidator is CONSOLIDATOR_B else ",".join(CONSOLIDATOR_A.columns)
            text = "\n".join([header, *(line.format(**{**GOOD, **row}) for row in rows)]) + "\n"
            (settings.DATA_DIR / f"{consolidator.file_stem}_{day}.csv").write_text(text)
            landing.land(consolidator, day, "test")

    def dbt(self, *command):
        """Run dbt and return the names of the tests that failed or warned."""
        done = subprocess.run(["dbt", *command, "--project-dir", str(settings.DBT_DIR)],
                              capture_output=True, text=True)
        results = json.loads((self.work / "run_results.json").read_text())["results"]
        self.rows_written = {r["unique_id"].split(".")[2]: r["adapter_response"].get("rows_affected") for r in results}
        errors = [r["message"] for r in results if r["status"] == "error"]
        self.assertEqual(errors, [], done.stdout[-2000:])
        return {r["unique_id"].split(".")[2]: r["status"] for r in results if r["status"] in ("fail", "warn")}


class Faults(WithOwnDatabase):
    def test_faults_are_caught(self):
        a = [{"ref": f"GB47000{n}"} for n in range(1, 6)]
        b = [{"ref": f"FA-9500{n}"} for n in range(1, 6)]

        with self.subTest("a good day raises nothing"):
            self.send(dt.date(2026, 9, 6), a, b)
            self.assertEqual(self.dbt("build"), {})

        with self.subTest("each fault in the next day's files is named"):
            self.send(dt.date(2026, 9, 7),
                      [{"ref": "GB470006", "booked": "2026-09-01"},         # numbers no longer follow the dates
                       {"ref": "GB470007", "to": "Dubayy"},                 # a spelling we do not know
                       {"ref": "GB470008", "code": "ZZ"},                   # an airline we do not know
                       {"ref": "GB470009", "leaves": "2027-06-01"}],        # further ahead than 120 days
                      [{"ref": f"FA-9501{n}", "leaves": "Oct 20 2026"} for n in range(5)])   # a new date format
            found = self.dbt("build")
            self.assertEqual(found, {
                "booking_numbers_follow_the_dates": "warn",
                "no_new_city_spelling": "warn",
                "relationships_fct_bookings_airline_code__airline_code__ref_airlines_": "warn",
                "departures_are_1_to_120_days_ahead": "warn",
                "season_list_covers_the_travel_dates": "warn",
                "quarantine_has_not_jumped": "fail",
            })
            # None of the bookings disappeared, whatever was wrong with them.
            self.assertEqual(run_sql("SELECT count(*) FROM mart.fct_bookings"), [(19,)])

        with self.subTest("a booking lost on the way is noticed"):
            run_sql("DELETE FROM mart.fct_bookings WHERE booking_ref = 'GB470001'")
            self.assertEqual(self.dbt("test", "--select", "every_raw_row_is_accounted_for"),
                             {"every_raw_row_is_accounted_for": "fail"})

        with self.subTest("a changed airline name is kept as history"):
            run_sql("UPDATE staging.airlines SET airline_name = 'Emirates Airline' WHERE airline_code = 'EK'")
            self.dbt("snapshot")
            names = run_sql("SELECT airline_name, dbt_valid_to IS NULL FROM staging.airline_history "
                            "WHERE airline_code = 'EK' ORDER BY dbt_valid_from")
            self.assertEqual(names, [("Emirates", False), ("Emirates Airline", True)])


class NormalRuns(WithOwnDatabase):
    def bookings(self):
        return run_sql("SELECT booking_ref, total_fare, rows_received, booking_date, source_file "
                       "FROM mart.fct_bookings ORDER BY booking_ref")

    def test_a_normal_run_gives_the_same_table_as_a_full_rebuild(self):
        # 07-09-2026 can be 7 September or 9 July. Nothing in the first file settles it.
        self.send(dt.date(2026, 9, 6),
                  [{"ref": f"GB47000{n}"} for n in range(1, 6)] + [{"ref": "GB470100", "booked": "07/09/2026"}],
                  [{"ref": f"FA-9500{n}"} for n in range(1, 6)])
        self.dbt("build")
        self.assertIn(("GB470100", 1000, 1, None, "fares_consolidator_a_2026-09-06.csv"), self.bookings())
        for table in ("raw.consolidator_a", "raw.consolidator_b", "mart.fct_bookings", "staging.int_booking_rows",
                      "staging.int_bookings_dated"):
            column = "_loaded_at" if table.startswith("raw") else "loaded_at"
            run_sql(f"UPDATE {table} SET {column} = {column} - interval '10 days'")
        self.send(dt.date(2026, 9, 7), [{"ref": "GB470099", "booked": "2026-09-07"}],
                  [{"ref": "FA-95006", "booked": "2026-09-07"}])
        self.dbt("build")

        with self.subTest("only new, changed and unsettled bookings are worked out again"):
            self.send(dt.date(2026, 9, 8),
                      [{"ref": "GB470001", "base": 1900, "total": 2000},             # a new fare for an old booking
                       {"ref": "GB470101", "booked": "2026-09-08"}],
                      [{"ref": "FA-95007", "booked": "2026-09-08"}])
            self.dbt("build")
            # The three above, the two of the night before, and GB470100. The other nine are left alone.
            self.assertEqual(self.rows_written["fct_bookings"], 6)
            found = {row[0]: row[1:] for row in self.bookings()}
            self.assertEqual(len(found), 15)
            self.assertEqual(found["GB470001"][:2], (2000, 2))
            self.assertEqual(found["GB470100"][2], dt.date(2026, 9, 7))              # settled by its new neighbours

        with self.subTest("an old file that arrives late adds what was missing and does not undo the new fare"):
            self.send(dt.date(2026, 9, 5), [{"ref": "GB470001", "base": 400, "total": 500},
                                            {"ref": "GB470000", "booked": "2026-09-05"}],
                      [{"ref": "FA-95000", "booked": "2026-09-05"}])
            self.dbt("build")
            found = {row[0]: row[1:] for row in self.bookings()}
            self.assertEqual(found["GB470001"], (2000, 3, dt.date(2026, 9, 6), "fares_consolidator_a_2026-09-08.csv"))
            self.assertIn("GB470000", found)

        with self.subTest("a full rebuild changes nothing"):
            before = self.bookings()
            self.dbt("build", "--full-refresh")
            self.assertEqual(self.bookings(), before)


if __name__ == "__main__":
    unittest.main()
