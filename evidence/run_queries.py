"""Run every saved query of a phase and save each result beside it.

    python evidence/run_queries.py phase1        all of them
    python evidence/run_queries.py phase1 06     only the query that starts with 06

Needs the stack to be running. It only reads the warehouse.
"""
import datetime as dt
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
PSQL = ["docker", "compose", "exec", "-T", "postgres", "sh", "-c",
        "psql -X -q -U $POSTGRES_USER -d gobird"]


def main(folder, start=""):
    setup = (HERE / folder / "00_setup.sql").read_text(encoding="utf-8")
    failed = 0
    for query in sorted((HERE / folder).glob(f"{start}*.sql")):
        if query.name.startswith("00_"):
            continue
        done = subprocess.run(PSQL, input=(setup + query.read_text(encoding="utf-8")).encode(),
                              capture_output=True, cwd=HERE.parent)
        if done.returncode != 0:
            failed += 1
            print("ERROR", query.name, done.stderr.decode()[:500])
            continue
        header = (f"Query: evidence/{folder}/{query.name}\n"
                  f"Command: python evidence/run_queries.py {folder}\n"
                  f"Date: {dt.datetime.now():%Y-%m-%d %H:%M}\n"
                  "Run by: assisted run, owner to repeat\n\n")
        query.with_suffix(".txt").write_text(header + done.stdout.decode().rstrip() + "\n",
                                             encoding="utf-8", newline="\n")
        print("ok   ", query.name)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
