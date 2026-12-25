"""The watchdog sends one email when the scheduler goes quiet, and one when it is back.

    docker compose exec airflow-scheduler python -m unittest tests.test_watchdog -v
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "dags"))

from gobird.watchdog import Watchdog  # noqa: E402


class Watching(unittest.TestCase):
    def emails(self, answers):
        """What it says for each check, where y is an answer and n is silence."""
        dog = Watchdog()
        return [dog.check(answer == "y") for answer in answers]

    def test_a_short_silence_is_no_email(self):
        self.assertEqual(self.emails("ynnny"), [None] * 5)

    def test_one_email_when_it_is_down_and_one_when_it_is_back(self):
        self.assertEqual(self.emails("ynnnnnnyy"), [None] * 4 + ["down", None, None, "back", None])


if __name__ == "__main__":
    unittest.main()
