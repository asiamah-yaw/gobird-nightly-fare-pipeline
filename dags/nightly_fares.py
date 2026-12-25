"""The nightly fare pipeline: load both files, clean them, build Rafiq's three tables, and publish how they were made."""
import datetime as dt

import pendulum
from airflow.sdk import Param, dag, task
from airflow.sdk.exceptions import AirflowFailException
from airflow.timetables.interval import CronDataIntervalTimetable

from gobird import alerts, dbt, landing
from gobird.consolidators import CONSOLIDATOR_A, CONSOLIDATOR_B
from gobird.file_checks import BadFile

DHAKA = "Asia/Dhaka"
SCHEDULE = "0 2 * * *"      # 02:00 in Dhaka, for the day that just ended. "0 * * * *" makes it hourly.
FULL_REBUILD_DAY = "Friday"


def data_date(data_interval_start):
    """The day the files are for. A run started by hand without a date takes yesterday, like the nightly run."""
    start = data_interval_start or pendulum.now(DHAKA).subtract(days=1)
    return start.in_timezone(DHAKA).date()


@dag(
    schedule=CronDataIntervalTimetable(SCHEDULE, timezone=DHAKA),
    start_date=pendulum.datetime(2026, 9, 1, tz=DHAKA),
    catchup=False,
    max_active_runs=1,
    is_paused_upon_creation=False,      # it starts by itself after a clean docker compose up
    default_args={
        "retries": 2,
        "retry_delay": dt.timedelta(minutes=1),
        "execution_timeout": dt.timedelta(minutes=20),      # a slow step ends in an email, not in silence
        "on_failure_callback": alerts.task_failed,
        "on_retry_callback": alerts.task_will_retry,
    },
    params={"full_rebuild": Param(False, type="boolean", description="Work out every booking again")},
    tags=["gobird"],
    doc_md=__doc__,
)
def nightly_fares():

    def land(consolidator):
        @task(task_id=f"land_{consolidator.source_system}")
        def load(data_interval_start=None, data_interval_end=None, run_id=None):
            day = data_date(data_interval_start)
            end = data_interval_end.in_timezone(DHAKA) if data_interval_end else None
            # In the middle of the day, with an hourly schedule, only the hours so far can be missing.
            hours_due = end.hour if end and end.date() == day else 24
            try:
                landing.land(consolidator, day, run_id, hours_due)
            except BadFile as problem:      # trying again would read the same bad file
                raise AirflowFailException(str(problem)) from problem
        return load()

    @task
    def check_file_names(run_id=None):
        try:
            landing.refuse_unknown_files(run_id)
        except BadFile as problem:
            raise AirflowFailException(str(problem)) from problem

    # One bad file must not hold back the good one, so these two run whatever happened before them.
    @task(trigger_rule="all_done")
    def check_freshness():
        run_dbt("source", "freshness", results_file="sources.json")

    @task(trigger_rule="all_done", max_active_tis_per_dag=1)    # a backfill waits here for the nightly run
    def build_tables(data_interval_start=None, params=None):
        full = params["full_rebuild"] or data_date(data_interval_start).strftime("%A") == FULL_REBUILD_DAY
        run_dbt("build", *(["--full-refresh"] if full else []))

    @task
    def publish_docs():
        dbt.publish_docs()

    # Without this the run would look green when a file was refused but the tables were built.
    @task(trigger_rule="one_failed", retries=0, on_failure_callback=None)
    def mark_run_as_failed():
        raise AirflowFailException("A step before this one failed. Its own email says what to do.")

    loaded = [land(CONSOLIDATOR_A), land(CONSOLIDATOR_B), check_file_names()]
    built = build_tables()
    fresh = check_freshness()
    loaded >> fresh
    loaded >> built
    pages = publish_docs()
    built >> pages
    [*loaded, fresh, built, pages] >> mark_run_as_failed()


def run_dbt(*command, **options):
    try:
        dbt.run(*command, **options)
    except dbt.DbtFailed as problem:        # the same data would fail again
        raise AirflowFailException(str(problem)) from problem


nightly_fares()
