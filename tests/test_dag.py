"""Airflow can load the nightly DAG, and it keeps the promises the rest of the project counts on.

    docker compose exec airflow-scheduler python -m unittest discover -s /opt/airflow/tests -p test_dag.py -v
"""
import datetime as dt
import pathlib
import sys
import unittest

import pendulum
from airflow.dag_processing.dagbag import DagBag

DAGS = pathlib.Path(__file__).resolve().parent.parent / "dags"
GATE = "mark_run_as_failed"
sys.path.insert(0, str(DAGS))       # Airflow does this itself for the real runs


class NightlyDag(unittest.TestCase):
    maxDiff = None      # show the whole import error

    @classmethod
    def setUpClass(cls):
        cls.bag = DagBag(dag_folder=str(DAGS))
        cls.dag = cls.bag.dags.get("nightly_fares")

    def setUp(self):
        self.assertEqual(self.bag.import_errors, {})
        self.assertIsNotNone(self.dag, "Airflow found no DAG called nightly_fares")

    def test_it_starts_by_itself_and_runs_one_night_at_a_time(self):
        self.assertEqual((self.dag.is_paused_upon_creation, self.dag.catchup, self.dag.max_active_runs), (False, False, 1))

    def test_the_run_at_two_in_dhaka_is_for_the_day_that_just_ended(self):
        two_o_clock = pendulum.datetime(2026, 9, 7, 2, tz="Asia/Dhaka")
        day = self.dag.timetable.infer_manual_data_interval(run_after=two_o_clock)
        self.assertEqual((day.start.in_tz("Asia/Dhaka").to_datetime_string(), day.end), ("2026-09-06 02:00:00", two_o_clock))

    def test_every_step_sends_an_email_and_ends_in_time(self):
        for task in self.dag.tasks:
            with self.subTest(task.task_id):
                self.assertEqual(task.execution_timeout, dt.timedelta(minutes=20))
                # The last step only turns the run red. The step that failed has sent its own email.
                self.assertEqual(bool(task.on_failure_callback), task.task_id != GATE)

    def test_a_refused_file_does_not_hold_back_the_other_but_turns_the_run_red(self):
        for step in ("build_tables", "check_freshness"):
            self.assertEqual(self.dag.get_task(step).trigger_rule, "all_done")
        gate = self.dag.get_task(GATE)
        self.assertEqual(gate.trigger_rule, "one_failed")
        self.assertEqual(gate.upstream_task_ids, set(self.dag.task_ids) - {GATE})


if __name__ == "__main__":
    unittest.main()
