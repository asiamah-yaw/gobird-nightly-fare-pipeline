"""Run dbt and turn its results into something a person can act on."""
import fcntl
import json
import logging
import shutil
import subprocess
from contextlib import closing

from . import alerts, settings

log = logging.getLogger(__name__)
LOCK = "/tmp/gobird_dbt.lock"


class DbtFailed(Exception):
    """dbt finished, and a model, a test or a source has a problem. Trying again will not help."""


def run(*command, results_file="run_results.json"):
    """Run one dbt command. Warnings are emailed. Failures raise DbtFailed with their names."""
    with open(LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)        # all steps write the same results file, so they wait for each other
        return _run(command, results_file)


def _run(command, results_file):
    results_path = settings.DBT_DIR / "target" / results_file
    results_path.unlink(missing_ok=True)        # never read the results of an earlier run
    with subprocess.Popen(["dbt", "--no-use-colors", *command, "--project-dir", str(settings.DBT_DIR)],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as process:
        try:
            for line in process.stdout:
                log.info(line.rstrip())
        except BaseException:                   # the task was stopped, so stop dbt too
            process.terminate()
            raise
    if not results_path.exists():
        raise RuntimeError(f"dbt {' '.join(command)} stopped with exit code {process.returncode} "
                           "before it had any results. The task log has its last words.")

    results = json.loads(results_path.read_text())["results"]
    failed = [_describe(r) for r in results if r["status"] in ("error", "fail", "runtime error")]
    warned = [_describe(r) for r in results if r["status"] == "warn"]
    if failed:
        skipped = sum(r["status"] == "skipped" for r in results)
        note = [f"{skipped} steps that depend on this were skipped."] if skipped else []
        raise DbtFailed("\n".join([*failed, *note, *warned]))
    if warned:
        try:
            alerts.step_warns("\n".join(warned))
        except Exception:       # the tables are good, so a mail server that is down must not fail the night
            log.exception("The email about these warnings could not be sent:\n%s", "\n".join(warned))
    if process.returncode != 0:
        raise RuntimeError(f"dbt {' '.join(command)} ended with exit code {process.returncode}.")
    return len(results)


def publish_docs():
    """Make the lineage page and put it where the docs service serves it."""
    run("docs", "generate", "--static")
    folder = settings.DBT_DIR / "target" / "docs"       # only this folder is served
    folder.mkdir(exist_ok=True)
    shutil.copy(settings.DBT_DIR / "target" / "static_index.html", folder / "index.html")


def _describe(result):
    """One line for one result: what it is, and what dbt said about it."""
    kind, _, *name = result["unique_id"].split(".")
    if kind == "source":
        hours = result.get("max_loaded_at_time_ago_in_s", 0) / 3600
        return (f"STALE SOURCE raw.{name[-1]}: the newest row arrived {hours:.0f} hours ago "
                f"({result['status']}). It came with {_newest_file(name[-1])}.")
    if kind == "test" and result.get("failures") and result.get("relation_name"):
        return f"{result['status'].upper()} test {name[0]}, broken by:\n{_first_rows(result['relation_name'])}"
    return f"{result['status'].upper()} {kind} {name[0]}: {(result.get('message') or '').strip()}"


def _newest_file(source_system):
    """The last file that brought rows. The raw tables carry the name of their consolidator."""
    with closing(settings.connect()) as connection, connection.cursor() as cursor:
        cursor.execute("select source_file from raw.landing_log where source_system = %s and status = 'loaded' "
                       "order by landing_id desc limit 1", (source_system,))
        return cursor.fetchone()[0]


def _first_rows(relation, limit=5):
    """The first rows a failed test found. dbt keeps them in the schema test_failures."""
    with closing(settings.connect()) as connection, connection.cursor() as cursor:
        cursor.execute(f"select * from {relation} limit {limit}")
        columns = [column.name for column in cursor.description]
        rows = [", ".join(f"{c} {v}" for c, v in zip(columns, row)) for row in cursor]
    return "\n".join(f"  {row}" for row in [*rows, f"All of them: select * from {relation}"])
