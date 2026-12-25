"""Emails when the Airflow scheduler goes quiet. A scheduler that is down cannot send that email itself.

It runs in its own container. By hand:  python -m gobird.watchdog
"""
import logging
import time
import urllib.request

SCHEDULER = "http://airflow-scheduler:8974/health"
SECONDS_BETWEEN_CHECKS = 30
QUIET_CHECKS = 4        # about two minutes, so a normal restart sends nothing

log = logging.getLogger(__name__)


class Watchdog:
    """Remembers how long the scheduler has been quiet, and says when an email is due."""

    def __init__(self):
        self.quiet = 0

    def check(self, answered):
        if answered:
            was_down, self.quiet = self.quiet >= QUIET_CHECKS, 0
            return "back" if was_down else None
        self.quiet += 1
        return "down" if self.quiet == QUIET_CHECKS else None


def scheduler_answers():
    try:
        with urllib.request.urlopen(SCHEDULER, timeout=10) as answer:
            return answer.status == 200
    except OSError:
        return False


def main():
    from .alerts import send        # Airflow is slow to import, and the tests do not need it
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    dog = Watchdog()
    while True:
        news = dog.check(scheduler_answers())
        if news:
            log.info("The scheduler is %s", news)
        try:
            if news == "down":
                send("DOWN: the scheduler does not answer",
                     "The scheduler has not answered for two minutes. No step runs, and a run that was busy has stopped.",
                     "scheduler_down")
            elif news == "back":
                send("The scheduler is back", "The scheduler answers again. A run that was cut off carries on by itself.",
                     "scheduler_back")
        except Exception:           # a mail server that is down must not stop the watching
            log.exception("The email could not be sent")
        time.sleep(SECONDS_BETWEEN_CHECKS)


if __name__ == "__main__":
    main()
