"""What the dbt step does with the results of dbt. dbt itself is replaced by a stand-in.

    docker compose exec airflow-scheduler python -m unittest discover -s /opt/airflow/tests -p test_dbt_step.py -v
"""
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "dags"))

from gobird import dbt, settings  # noqa: E402


class DbtStep(unittest.TestCase):
    def run_with(self, *statuses, mail_server_down=False):
        """Run the step on made-up results. Returns the warnings it emailed."""
        results = [{"status": s, "unique_id": f"test.gobird.check_{n}", "message": s} for n, s in enumerate(statuses)]
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(settings, "DBT_DIR", pathlib.Path(folder)), \
                mock.patch.object(dbt.subprocess, "Popen") as dbt_runs, mock.patch.object(dbt.alerts, "step_warns") as email:
            (pathlib.Path(folder) / "target").mkdir()
            process = dbt_runs.return_value.__enter__.return_value
            process.stdout, process.returncode = [], 0

            def write_results(*_, **__):
                (pathlib.Path(folder) / "target/run_results.json").write_text(json.dumps({"results": results}))
                return dbt_runs.return_value

            dbt_runs.side_effect = write_results
            email.side_effect = OSError("connection refused") if mail_server_down else None
            dbt.run("build")
            return [call.args[0] for call in email.call_args_list]

    def test_a_warning_is_emailed_and_the_step_is_good(self):
        self.assertEqual(self.run_with("pass", "warn"), ["WARN test check_1: warn"])
        self.assertEqual(self.run_with("pass"), [])

    def test_a_mail_server_that_is_down_does_not_fail_a_good_night(self):
        with self.assertLogs("gobird.dbt", "ERROR") as logged:
            self.run_with("warn", mail_server_down=True)
        self.assertIn("WARN test check_0", logged.output[0])

    def test_a_failed_check_fails_the_step_and_is_named(self):
        with self.assertRaisesRegex(dbt.DbtFailed, "FAIL test check_1"):
            self.run_with("pass", "fail", "warn")


if __name__ == "__main__":
    unittest.main()
