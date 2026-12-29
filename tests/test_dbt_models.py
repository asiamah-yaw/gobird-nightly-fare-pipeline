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

from gobird import landing, page_login, settings
from gobird.consolidators import CONSOLIDATOR_A, CONSOLIDATOR_B
from gobird.file_checks import BadFile

A = "{ref},{booked},{code},Emirates,Dhaka,{to},{leaves},,Economy,{base},90,10,{total},BDT,1,web"
B = "{ref},{booked},EK,DAC,DXB,{leaves},,Y,1000,90,10,{b_total},BDT,1,FLYASIA"
GOOD = {"booked": "2026-09-06", "leaves": "2026-10-20", "code": "EK", "to": "Dubai",
        "base": 900, "total": 1000, "b_total": 1100}
DAY = dt.date(2026, 9, 6)


class WithOwnDatabase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        name = f"gobird_test_{cls.__name__.lower()}"        # one each, so the classes can run side by side
        run_sql(f"DROP DATABASE IF EXISTS {name}")
        run_sql(f"CREATE DATABASE {name}")
        cls.addClassCleanup(run_sql, f"DROP DATABASE {name}")        # runs last, when we are out of it
        cls.work = pathlib.Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.work)
        (cls.work / "data").mkdir()
        for patch in (mock.patch.dict(os.environ, GOBIRD_DB_NAME=name, DBT_TARGET_PATH=str(cls.work),
                                      DBT_LOG_PATH=str(cls.work)),
                      mock.patch.object(settings, "DATA_DIR", cls.work / "data")):
            patch.start()
            cls.addClassCleanup(patch.stop)
        run_sql("CREATE SCHEMA raw")

    def send(self, day, a_rows, b_rows, hour=None):
        for consolidator, line, rows in ((CONSOLIDATOR_A, A, a_rows), (CONSOLIDATOR_B, B, b_rows)):
            header = HEADER if consolidator is CONSOLIDATOR_B else ",".join(CONSOLIDATOR_A.columns)
            text = "\n".join([header, *(line.format(**{**GOOD, **row}) for row in rows)]) + "\n"
            (settings.DATA_DIR / f"{consolidator.file_stem}_{day}{'' if hour is None else f'T{hour:02}'}.csv").write_text(text)
            landing.land(consolidator, day, "test", hours_due=0)

    def build(self, *options):
        """Only the tables, for tests that look at the rows and not at the dbt tests."""
        return self.dbt("build", "--exclude-resource-type", "test", "--exclude-resource-type", "unit_test", *options)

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
    def routes(self):
        return run_sql("SELECT sum(bookings) FROM mart.popular_routes")

    def status(self):
        return dict(run_sql("SELECT figure, state FROM test_failures.figure_status"))

    def test_faults_are_caught(self):
        figures = ("average_fare_by_airline", "fares_by_season", "popular_routes")
        a = [{"ref": f"GB47000{n}"} for n in range(1, 6)]
        b = [{"ref": f"FA-9500{n}"} for n in range(1, 6)]

        with self.subTest("a good day raises nothing"):
            self.send(dt.date(2026, 9, 6), a, b)
            self.assertEqual(self.dbt("build"), {})
            self.assertEqual(self.status(), dict.fromkeys(figures, "good"))

        with self.subTest("the morning page may read the tables it shows, and nothing else"):
            may_read = run_sql("SELECT relname FROM pg_class WHERE relkind IN ('r', 'v') AND relnamespace::regnamespace::text IN "
                               "('raw', 'staging', 'mart', 'test_failures') AND has_table_privilege('morning_page', oid, 'SELECT')")
            shown = {table.split(".")[1] for table in page_login.TABLES} | {"quarantine"}
            self.assertEqual({row[0] for row in may_read}, shown)
            self.assertEqual(run_sql("SELECT count(*) FROM pg_class WHERE relkind = 'r' AND relnamespace::regnamespace::text IN ('raw', 'mart') "
                                     "AND has_table_privilege('morning_page', oid, 'INSERT, UPDATE, DELETE, TRUNCATE')"), [(0,)])

        with self.subTest("a finished table that lost bookings is named, and only that one"):
            run_sql("DELETE FROM mart.popular_routes")
            self.assertEqual(self.dbt("build", "--select", "routes_count_every_booking"), {"routes_count_every_booking": "fail"})
            self.assertEqual(self.status(), {**dict.fromkeys(figures, "good"), "popular_routes": "do not use"})
            self.dbt("build", "--select", "popular_routes")
            self.assertEqual((self.status(), self.routes()), (dict.fromkeys(figures, "good"), [(10,)]))

        with self.subTest("each fault in the next day's files is named"):
            self.send(dt.date(2026, 9, 7),
                      [{"ref": "GB470006", "booked": "2026-09-01"},         # numbers no longer follow the dates
                       {"ref": "GB470007", "to": "Dubayy"},                 # a spelling we do not know
                       {"ref": "GB470008", "code": "ZZ"},                   # an airline we do not know
                       {"ref": "GB470009", "leaves": "2027-06-01"}],        # further ahead than 120 days
                      [{"ref": f"FA-9501{n}", "leaves": "Oct 20 2026"} for n in range(6)])   # a new date format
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
            self.assertEqual(run_sql("SELECT count(*) FROM mart.fct_bookings"), [(20,)])

        with self.subTest("the figures stay at the last good night, and say so"):
            self.assertEqual(self.routes(), [(10,)])
            self.assertEqual(self.status(), dict.fromkeys(figures, "held back"))
            run_sql("UPDATE test_failures.figure_status SET state = 'do not use' WHERE figure = 'popular_routes'")
            self.dbt("build", "--exclude", "test_type:unit")
            self.assertEqual(self.status()["popular_routes"], "do not use")     # the table is still the wrong one

        with self.subTest("a booking lost on the way is noticed"):
            run_sql("DELETE FROM mart.fct_bookings WHERE booking_ref = 'GB470001'")
            self.assertEqual(self.dbt("test", "--select", "every_raw_row_is_accounted_for"),
                             {"every_raw_row_is_accounted_for": "fail"})

        with self.subTest("a fault that is listed twice is noticed"):
            run_sql("INSERT INTO mart.quarantine SELECT * FROM mart.quarantine LIMIT 1")
            self.assertEqual(self.dbt("test", "--select", "quarantine_lists_each_fault_once"),
                             {"quarantine_lists_each_fault_once": "fail"})

        with self.subTest("a changed airline name is kept as history"):
            run_sql("UPDATE staging.airlines SET airline_name = 'Emirates Airline' WHERE airline_code = 'EK'")
            self.dbt("snapshot")
            names = run_sql("SELECT airline_name, dbt_valid_to IS NULL FROM staging.airline_history "
                            "WHERE airline_code = 'EK' ORDER BY dbt_valid_from")
            self.assertEqual(names, [("Emirates", False), ("Emirates Airline", True)])


class OddFares(WithOwnDatabase):
    def averages(self):
        return run_sql("SELECT average_fare_b, bookings_b FROM mart.average_fare_by_airline")

    def test_a_file_with_odd_fares_never_reaches_the_figures(self):
        """Every fare is 100 times too high, as if sent in paisa. Each row looks fine on its own."""
        name = "fares_consolidator_b_2026-09-07.csv"
        self.send(dt.date(2026, 9, 6), [{"ref": f"GB47000{n}"} for n in range(9)], [{"ref": f"FA-9500{n}"} for n in range(9)])
        self.dbt("build", "--exclude", "test_type:unit")
        good = self.averages()
        a = [{"ref": f"GB47001{n}", "booked": "2026-09-07"} for n in range(5)]
        self.send(dt.date(2026, 9, 7), a, [{"ref": f"FA-9501{n}", "booked": "2026-09-07", "b_total": 110000} for n in range(5)])
        with self.subTest("the check stops the tables behind it"):
            self.assertEqual(self.dbt("build", "--exclude", "test_type:unit"), {"fares_are_in_the_usual_range": "fail"})
            self.assertEqual(self.averages(), good)
        with self.subTest("a file taken out leaves nothing behind"):
            self.assertEqual(landing.withdraw(name, "fares in paisa"), 5)
            with self.assertRaisesRegex(BadFile, "taken out: fares in paisa"):
                landing.land(CONSOLIDATOR_B, dt.date(2026, 9, 7), "test")       # the bad file is still in the folder
            self.send(dt.date(2026, 9, 7), a, [{"ref": f"FA-9501{n}", "booked": "2026-09-07"} for n in range(4)])
            self.assertEqual(self.dbt("build", "--exclude", "test_type:unit"), {})
            self.assertEqual(self.averages(), [(1100, 13)])
        with self.subTest("a file that was already counted can still be taken out"):
            landing.withdraw(name, "a wrong file")
            self.assertEqual(self.dbt("build", "--exclude", "test_type:unit"), {})
            self.assertEqual(self.averages(), good)


class NormalRuns(WithOwnDatabase):
    def bookings(self):
        return run_sql("SELECT booking_ref, total_fare, rows_received, booking_date, source_file "
                       "FROM mart.fct_bookings ORDER BY booking_ref")

    def test_a_normal_run_gives_the_same_table_as_a_full_rebuild(self):
        # 07-09-2026 can be 7 September or 9 July. Nothing in the first file settles it.
        self.send(dt.date(2026, 9, 6),
                  [{"ref": f"GB47000{n}"} for n in range(1, 6)] + [{"ref": "GB470100", "booked": "07/09/2026"}],
                  [{"ref": f"FA-9500{n}"} for n in range(1, 6)])
        self.build()
        self.assertIn(("GB470100", 1000, 1, None, "fares_consolidator_a_2026-09-06.csv"), self.bookings())
        for table in ("raw.consolidator_a", "raw.consolidator_b", "mart.fct_bookings", "staging.int_booking_rows",
                      "staging.int_bookings_dated"):
            column = "_loaded_at" if table.startswith("raw") else "loaded_at"
            run_sql(f"UPDATE {table} SET {column} = {column} - interval '10 days'")
        self.send(dt.date(2026, 9, 7), [{"ref": "GB470099", "booked": "2026-09-07"}],
                  [{"ref": "FA-95006", "booked": "2026-09-07"}])
        self.build()

        with self.subTest("only new, changed and unsettled bookings are worked out again"):
            self.send(dt.date(2026, 9, 8),
                      [{"ref": "GB470001", "base": 1900, "total": 2000},             # a new fare for an old booking
                       {"ref": "GB470101", "booked": "2026-09-08"}],
                      [{"ref": "FA-95007", "booked": "2026-09-08"}])
            self.build()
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
            self.build()
            found = {row[0]: row[1:] for row in self.bookings()}
            self.assertEqual(found["GB470001"], (2000, 3, dt.date(2026, 9, 6), "fares_consolidator_a_2026-09-08.csv"))
            self.assertIn("GB470000", found)

        with self.subTest("a corrected file replaces the old one: a booking that is not in it any more is gone"):
            self.send(dt.date(2026, 9, 8), [{"ref": "GB470101", "booked": "2026-09-08", "base": 700, "total": 800}],
                      [{"ref": "FA-95007", "booked": "2026-09-08"}])
            self.build()
            found = {row[0]: row[1:] for row in self.bookings()}
            self.assertEqual(found["GB470001"], (1000, 2, dt.date(2026, 9, 6), "fares_consolidator_a_2026-09-06.csv"))
            self.assertEqual(found["GB470101"][:2], (800, 1))
            self.send(dt.date(2026, 9, 5), [{"ref": "GB470000", "booked": "2026-09-05"}], [{"ref": "FA-95008", "booked": "2026-09-05"}])
            self.build()
            found = {row[0]: row[1:] for row in self.bookings()}
            self.assertNotIn("FA-95000", found)         # it was only in the file that was replaced
            self.assertEqual(found["GB470001"][1], 1)
            self.assertEqual(self.dbt("test", "--select", "every_raw_row_is_accounted_for"), {})

        with self.subTest("the first file put back counts again"):
            self.send(dt.date(2026, 9, 5), [{"ref": "GB470001", "base": 400, "total": 500}, {"ref": "GB470000", "booked": "2026-09-05"}],
                      [{"ref": "FA-95000", "booked": "2026-09-05"}])
            self.build()
            self.assertIn("FA-95000", {row[0] for row in self.bookings()})
            self.assertNotIn("FA-95008", {row[0] for row in self.bookings()})

        with self.subTest("a full rebuild changes nothing"):
            before = self.bookings()
            self.build("--full-refresh")
            self.assertEqual(self.bookings(), before)


class OneDayFiles(WithOwnDatabase):
    def test_the_file_date_settles_two_way_dates(self):
        """In the first 12 days of a month every date like 06-09-2026 has two readings."""
        texts = ["06-09-2026", "09-06-2026", "06/09/2026", "05-09-2026"]
        self.send(dt.date(2026, 9, 6), [{"ref": "GB470001", "booked": "06/09/2026"}, {"ref": "GB470000"}],
                  [{"ref": f"FA-9500{n}", "booked": text} for n, text in enumerate(texts)])
        # A booking from June in a file of 8 September: the clear date shows the file holds old bookings too.
        self.send(dt.date(2026, 9, 8), [{"ref": "GB470002", "booked": "2026-09-08"}],
                  [{"ref": "FA-95010", "booked": "2026-05-20"}, {"ref": "FA-95011", "booked": "08-06-2026"},
                   *({"ref": f"FA-9502{n}", "booked": "2026-09-08"} for n in range(4))])
        self.build()
        found = dict(run_sql("SELECT booking_ref, booking_date::text || ' ' || booking_date_status FROM mart.fct_bookings"))
        self.assertEqual({ref: found[ref] for ref in ("GB470001", "FA-95000", "FA-95001", "FA-95002", "FA-95003")},
                         {"GB470001": "2026-09-06 INFERRED", "FA-95000": "2026-09-06 INFERRED",
                          "FA-95001": "2026-09-06 INFERRED", "FA-95002": "2026-09-06 INFERRED",
                          "FA-95003": "2026-09-05 INFERRED"})
        self.assertIsNone(found["FA-95011"])        # 8 June or 6 August: both fit, so it stays unknown

    def test_the_quarantine_limit_counts_the_whole_day(self):
        """Six bad rows in 50 are a normal day, also when all six sit in an hour with only eight rows."""
        day = dt.date(2026, 9, 10)
        self.send(day, [{"ref": f"GB4800{n:02}"} for n in range(42)], [{"ref": f"FA-9600{n}"} for n in range(6)], hour=0)
        self.send(day, [{"ref": f"GB4801{n:02}", "to": "Nowhere" if n < 6 else "Dubai"} for n in range(8)], [{"ref": "FA-96006"}], hour=1)
        self.build()
        self.assertEqual(self.dbt("test", "--select", "quarantine_has_not_jumped"), {})

    def test_the_first_hour_of_a_day(self):
        """One bad row in six is chance. Six in six is a new way of writing."""
        check, day = "quarantine_has_not_jumped", dt.date(2026, 9, 11)
        for bad, expected in ((1, {}), (6, {check: "fail"}), (5, {})):
            with self.subTest(bad=bad):
                self.send(day, [{"ref": f"GB49000{n}", "to": "Nowhere" if n < bad else "Dubai"} for n in range(6)], [{"ref": "FA-97000"}], hour=0)
                self.build()
                self.assertEqual(self.dbt("test", "--select", check), expected)


class Limits(WithOwnDatabase):
    """Each limit just inside and just outside. The file of the day is corrected each time."""

    def result(self, check, a_rows, b_rows, day=DAY):
        self.send(day, a_rows, b_rows)
        self.build()
        return self.dbt("test", "--select", check)

    def test_each_limit_is_where_we_say_it_is(self):
        fine = [{"ref": f"FA-9500{n}"} for n in range(9)]
        check = "departures_are_1_to_120_days_ahead"
        for leaves, expected in (("2026-09-07", {}), ("2027-01-04", {}), ("2026-09-06", {check: "warn"}), ("2027-01-05", {check: "warn"})):
            with self.subTest(leaves=leaves):
                self.assertEqual(self.result(check, [{"ref": "GB470001", "leaves": leaves}], fine), expected)

        def b(count, bad, day, fault):
            return [{"ref": f"FA-96{n:03}", "booked": str(day), **(fault if n < bad else {})} for n in range(count)]

        check, day = "quarantine_has_not_jumped", dt.date(2026, 9, 7)
        for bad, expected in ((5, {}), (6, {check: "fail"})):          # 25 percent of 20
            with self.subTest(bad=bad):
                self.assertEqual(self.result(check, [{"ref": "GB470002"}], b(20, bad, day, {"leaves": "soon"}), day), expected)

        check = "fares_are_in_the_usual_range"
        for fare, expected in ((11000, {}), (11001, {check: "fail"})):      # the usual fare is 1100
            with self.subTest(fare=fare):
                self.assertEqual(self.result(check, [{"ref": "GB470002"}], b(5, 5, day, {"b_total": fare}), day), expected)

        check = "totals_match_their_parts"
        for bad, expected in ((3, {}), (4, {check: "warn"})):          # 10 percent of 30
            with self.subTest(bad=bad):
                self.assertEqual(self.result(check, [{"ref": "GB470002"}], b(30, bad, day, {"b_total": 1200}), day), expected)

    def test_a_day_that_is_cut_short_is_noticed(self):
        check, last = "days_are_not_cut_short", dt.date(2026, 9, 25)
        for n in range(5):
            day = dt.date(2026, 9, 20) + dt.timedelta(days=n)
            self.send(day, [{"ref": f"GB47{n}{i:03}", "booked": str(day)} for i in range(8)],
                      [{"ref": f"FA-9{n}{i:03}", "booked": str(day)} for i in range(8)])
        for count, expected in ((2, {}), (1, {check: "warn"}), (8, {})):       # a quarter of the usual 8 is 2
            with self.subTest(count=count):
                b = [{"ref": f"FA-98{i:03}", "booked": str(last)} for i in range(count)]
                self.assertEqual(self.result(check, [{"ref": f"GB479{i:03}", "booked": str(last)} for i in range(8)], b, last), expected)


if __name__ == "__main__":
    unittest.main()
