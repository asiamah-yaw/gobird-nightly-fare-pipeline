"""Send bad files through landing and dbt, and check that the right dbt tests complain.

Uses its own database and removes it afterwards. Takes about a minute.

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
A = "{ref},{booked},{code},Emirates,Dhaka,{to},{leaves},,Economy,900,90,10,1000,BDT,1,web"
B = "{ref},{booked},EK,DAC,DXB,{leaves},,Y,1000,90,10,1100,BDT,1,FLYASIA"
GOOD = {"booked": "2026-09-06", "leaves": "2026-10-20", "code": "EK", "to": "Dubai"}


class DbtCatchesFaults(unittest.TestCase):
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
        errors = [r["message"] for r in results if r["status"] == "error"]
        self.assertEqual(errors, [], done.stdout[-2000:])
        return {r["unique_id"].split(".")[2]: r["status"] for r in results if r["status"] in ("fail", "warn")}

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


if __name__ == "__main__":
    unittest.main()
