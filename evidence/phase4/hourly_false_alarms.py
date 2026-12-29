"""How often would quarantine_has_not_jumped stop a normal day by chance, when files come every hour?

    docker compose exec -T postgres sh -c 'psql -X -q -At -U $POSTGRES_USER -d gobird' < evidence/phase4/hourly_false_alarms.sql > rows.txt
    python evidence/phase4/hourly_false_alarms.py rows.txt

rows.txt has one line for each real row: the consolidator, and 1 if the row has a value we cannot use. This draws 20,000 made-up
days of 24 files from those rows. After each file the check looks at everything that came that day, as in a real hourly run.
"""
import random
import sys
from collections import defaultdict

DAYS = 20_000
ROWS_PER_DAY = {"consolidator_a": 142, "consolidator_b": 195}      # evidence/phase3/04_number_growth.txt
LIMIT = {"consolidator_a": 15, "consolidator_b": 25}               # quarantine_limit in dbt/dbt_project.yml


def share_stopped(rows, per_day, limit, smallest):
    """Percent of days on which more than `smallest` bad rows are also over the limit after one of the 24 files."""
    random.seed(1)      # the same days for every rule
    stopped = 0
    for _ in range(DAYS):
        day = random.choices(rows, k=per_day)
        ends = [per_day * hour // 24 for hour in range(1, 25)]
        stopped += any(sum(day[:n]) > smallest and sum(day[:n]) * 100 > limit * n for n in ends)
    return 100 * stopped / DAYS


def main(path):
    rows = defaultdict(list)
    for line in open(path, encoding="utf-8"):
        source, bad = line.strip().split("|")
        rows[source].append(int(bad))
    print("consolidator    rows with a value we cannot use   normal days stopped: only the percentage   and more than 5 bad rows")
    for source, values in sorted(rows.items()):
        old, new = (share_stopped(values, ROWS_PER_DAY[source], LIMIT[source], smallest) for smallest in (0, 5))
        print(f"{source}  {100 * sum(values) / len(values):29.1f} %   {old:38.1f} %   {new:22.1f} %")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
