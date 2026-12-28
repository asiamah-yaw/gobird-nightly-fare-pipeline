"""Make the files for the change request and the drills from real rows of the first two files.

    python evidence/phase4/make_files.py hourly FOLDER    48 hourly files each for 6 and 7 September, one of them
                                                          10 times the size, and one nightly file each for 8 September
    python evidence/phase4/make_files.py drills FOLDER    one good nightly file each for 9, 10 and 11 September
    python evidence/phase4/make_files.py tenfold FOLDER   file A with ten bookings for every real one, then a normal
                                                          night (8 September) and a night 10 times the size (9 September)

Each new booking copies the messy text of a real row. Only the number, the dates and nothing else are new.
The same command always makes the same files.
"""
import csv
import datetime as dt
import pathlib
import random
import re
import sys

DATA = pathlib.Path(__file__).resolve().parents[2] / "data"
PER_DAY = {"a": 142, "b": 195}              # evidence/phase3/04_number_growth.txt
FIRST_NUMBER = {"a": 461147, "b": 92532}    # the next number after the first two files
DATE_COLUMNS = {"a": (1, 6, 7), "b": (1, 5, 6)}     # booked, leaves, returns
BIG_HOUR = ("a", dt.date(2026, 9, 7), 10)


def real_rows(source):
    with (DATA / f"fares_consolidator_{source}.csv").open(encoding="utf-8", newline="") as handle:
        header, *rows = csv.reader(handle)
    return header, rows


def written_like(text, day, rng):
    """The date in the same form as the real text. Slashes and dashes are day first or month first, as in the files."""
    if re.fullmatch(r"\d{4}-\d\d-\d\d", text):
        return day.isoformat()
    if re.fullmatch(r"\d{8}", text):
        return f"{day:%Y%m%d}"
    if re.fullmatch(r"\d\d\.\d\d\.\d\d", text):
        return f"{day:%d.%m.%y}"
    if re.fullmatch(r"\d\d-[A-Za-z]{3}-\d{4}", text):
        return f"{day:%d-%b-%Y}"
    mark = "/" if "/" in text else "-"
    return day.strftime(rng.choice(["%d{0}%m{0}%Y", "%d{0}%m{0}%Y", "%m{0}%d{0}%Y"]).format(mark))


def bookings(source, day, count, first_number, rows, rng):
    booked, leaves, returns = DATE_COLUMNS[source]
    for number in range(first_number, first_number + count):
        row = list(rng.choice(rows))
        out = day + dt.timedelta(days=rng.randint(1, 120))
        row[0] = f"GB{number}" if source == "a" else f"FA-{number}"
        row[booked] = written_like(row[booked], day, rng)
        row[leaves] = written_like(row[leaves], out, rng)
        if row[returns]:
            row[returns] = written_like(row[returns], out + dt.timedelta(days=rng.randint(2, 30)), rng)
        yield row


def write(folder, name, header, rows):
    with (folder / name).open("w", encoding="utf-8", newline="") as handle:
        csv.writer(handle).writerows([header, *rows])


def hourly(folder):
    for source in ("a", "b"):
        rng = random.Random(source)
        header, rows = real_rows(source)
        number = FIRST_NUMBER[source]
        for day in (dt.date(2026, 9, 6), dt.date(2026, 9, 7)):
            for hour in range(24):
                count = PER_DAY[source] // 24 + (hour < PER_DAY[source] % 24)
                if (source, day, hour) == BIG_HOUR:
                    count *= 10
                write(folder, f"fares_consolidator_{source}_{day}T{hour:02}.csv", header,
                      bookings(source, day, count, number, rows, rng))
                number += count
        day = dt.date(2026, 9, 8)
        write(folder, f"fares_consolidator_{source}_{day}.csv", header,
              bookings(source, day, PER_DAY[source], number, rows, rng))


def nights(folder, source, sizes, number):
    """One nightly file for each day and size."""
    rng = random.Random(source)
    header, rows = real_rows(source)
    for day, count in sizes.items():
        write(folder, f"fares_consolidator_{source}_{day}.csv", header, bookings(source, day, count, number, rows, rng))
        number += count


def drills(folder):
    days = [dt.date(2026, 9, day) for day in (9, 10, 11)]
    nights(folder, "a", dict.fromkeys(days, PER_DAY["a"]), 461627)      # the next numbers after hourly
    nights(folder, "b", dict.fromkeys(days, PER_DAY["b"]), 93117)


def tenfold(folder):
    header, rows = real_rows("a")
    write(folder, "fares_consolidator_a.csv", header,
          ([f"GB{int(row[0][2:]) * 10 + copy}", *row[1:]] for row in rows for copy in range(10)))
    for source, factor in (("a", 10), ("b", 1)):
        sizes = {dt.date(2026, 9, 8): PER_DAY[source], dt.date(2026, 9, 9): PER_DAY[source] * 10}
        nights(folder, source, sizes, FIRST_NUMBER[source] * factor)


if __name__ == "__main__":
    kinds = {"hourly": hourly, "drills": drills, "tenfold": tenfold}
    if len(sys.argv) != 3 or sys.argv[1] not in kinds:
        sys.exit(__doc__)
    target = pathlib.Path(sys.argv[2])
    target.mkdir(parents=True, exist_ok=True)
    kinds[sys.argv[1]](target)
