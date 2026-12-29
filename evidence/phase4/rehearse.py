"""Rehearse the change request and print the numbers after each step.

    python evidence/phase4/rehearse.py FOLDER

FOLDER holds the files of "make_files.py hourly". Start with a new stack that has only run the first two files. This copies
files into data/ and runs three backfills, so use a copy of the project and not the one Rafiq reads.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
HELD_BACK = "2026-09-07"


def compose(*command, stdin=None):
    for _ in range(20):
        done = subprocess.run(["docker", "compose", "exec", "-T", *command], cwd=ROOT, input=stdin, capture_output=True, text=True)
        if "AlreadyRunningBackfill" not in done.stderr:
            break
        time.sleep(10)      # Airflow needs up to a minute to close a backfill after its last run
    if done.returncode != 0:
        sys.exit(done.stdout + done.stderr)
    return done.stdout


def runs():
    text = compose("airflow-scheduler", "airflow", "dags", "list-runs", "nightly_fares", "-o", "json")
    return {r["run_id"]: r for r in json.loads(text[text.index("["):])}


def backfill(first, last, *options):
    command = ["airflow", "backfill", "create", "--dag-id", "nightly_fares", "--from-date", f"{first}T00:00:00+06:00",
               "--to-date", f"{last}T23:59:00+06:00", "--max-active-runs", "1", *options]
    print("$", " ".join(command))
    before = runs()
    compose("airflow-scheduler", *command)
    days = int(last[-2:]) - int(first[-2:]) + 1
    while True:
        time.sleep(5)
        done = [r for r in runs().values() if r["run_id"].startswith("backfill") and r["end_date"]
                and r["end_date"] != before.get(r["run_id"], {}).get("end_date")]
        if len(done) == days:
            break
    for run in sorted(done, key=lambda r: r["run_id"]):
        print(f"  {run['run_id']}: {run['state']}, {run['start_date'][11:19]} to {run['end_date'][11:19]}")


def numbers(title):
    print(f"\n{'=' * 90}\n{title}\n")
    print(compose("postgres", "sh", "-c", "psql -X -q -U $POSTGRES_USER -d gobird",
                  stdin=(ROOT / "evidence/phase4/numbers.sql").read_text(encoding="utf-8")), flush=True)


def main(folder):
    files = sorted(pathlib.Path(folder).glob("*.csv"))
    held = [f for f in files if HELD_BACK in f.name]
    numbers("1. Before: only the first two files")
    for file in files:
        if file not in held:
            shutil.copy(file, ROOT / "data")
    backfill("2026-09-06", "2026-09-08")
    numbers(f"2. The files of {HELD_BACK} are held back")
    for file in held:
        shutil.copy(file, ROOT / "data")
    backfill(HELD_BACK, HELD_BACK, "--reprocess-behavior", "completed")
    numbers(f"3. The files of {HELD_BACK} came and that day was filled in")
    backfill("2026-09-06", "2026-09-08", "--reprocess-behavior", "completed")
    numbers("4. The whole backfill once more. Nothing may change")


if __name__ == "__main__":
    if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_dir():
        sys.exit(__doc__)
    main(sys.argv[1])
