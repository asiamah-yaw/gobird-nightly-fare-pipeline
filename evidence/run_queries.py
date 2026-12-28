"""Run every saved query of a phase and compare each result with the saved one.

    python evidence/run_queries.py phase1              all of them
    python evidence/run_queries.py phase1 06           only the query that starts with 06
    python evidence/run_queries.py phase1 06 --save    write the new result over the saved one

Needs the stack to be running. It only reads the warehouse. The saved results are for the first two files, so after a new
night many of them say "different".
"""
import datetime as dt
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
PSQL = ["docker", "compose", "exec", "-T", "postgres", "sh", "-c",
        "psql -X -q -U $POSTGRES_USER -d gobird"]


def main(folder, start="", save=False):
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
        result, saved = done.stdout.decode().rstrip() + "\n", query.with_suffix(".txt")
        if not save:
            before = saved.read_text(encoding="utf-8").partition("\n\n")[2] if saved.exists() else ""
            print("same     " if result == before else "different", query.name)
            continue
        header = (f"Query: evidence/{folder}/{query.name}\n"
                  f"Command: python evidence/run_queries.py {folder}\n"
                  f"Date: {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} (UTC)\n"
                  "Run by: assisted run\n\n")
        saved.write_text(header + result, encoding="utf-8", newline="\n")
        print("saved    ", query.name)
    return 1 if failed else 0


if __name__ == "__main__":
    words = [word for word in sys.argv[1:] if word != "--save"]
    if len(words) not in (1, 2) or not (HERE / words[0] / "00_setup.sql").exists():
        sys.exit(__doc__)
    sys.exit(main(*words, save="--save" in sys.argv))
