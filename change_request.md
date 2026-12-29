# Change request: hourly files, a 10x file and a missed day

This is a rehearsal. I ran it myself on 25 December 2026, in clean copies of the pipeline, each with its own database. I made the files from real rows, with new booking numbers
and dates ([how](evidence/phase4/make_files.py)). The real change request has not come yet. When its files arrive, I run the same steps and add the result here.

## The answer

| Asked | Result |
|---|---|
| 48 hours of hourly files from both consolidators | 96 files loaded, no row lost |
| A missed day, filled in later | 391 bookings, each exactly once |
| The whole backfill again | No booking and no figure changed |
| A file of ten times the size | 613,660 rows loaded and built in 2 minutes 39 seconds, no row lost |
| Rafiq's numbers before breakfast | The run starts at 02:00. The slowest one took less than 3 minutes. |

## Rows for each day

| Day | Files | Rows in the files | Before | After the missed day came | After the second backfill |
|---|---|---|---|---|---|
| The first two files (July 2025 to 5 September 2026) | 2 | 64,027 | 64,027 rows, 63,677 bookings | the same | the same |
| 6 September, hourly | 48 | 337 | 337 | 337 | 337 |
| 7 September, hourly, held back | 48 | 391 | **0** | **391** | 391 |
| 8 September, nightly | 2 | 337 | 337 | 337 | 337 |
| **All** | **100** | **65,092** | **64,701 rows** | **65,092 rows** | **65,092 rows** |

"Before" is after the runs for 6 to 8 September, when the files of 7 September were not there yet. The file for hour 10 of A on 7 September is ten times the size of the others: 60 rows
against 6. [Every file, one by one](evidence/phase4/03_rows_per_file.txt)

The missed day was noticed. The run for 7 September failed and two emails said that the file did not arrive. The run for 8 September went on as normal.

## Rafiq's numbers before and after

| | Before | After the missed day came | After the second backfill |
|---|---|---|---|
| Bookings | 64,351 | 64,742 | 64,742 |
| Average fare, taka | 54,788.84 | 54,813.88 | 54,813.88 |
| Bookings on a known route | 64,287 | 64,675 | 64,675 |
| Fingerprint of all bookings | e26d7c3a | f3b59d95 | f3b59d95 |
| Fingerprint of average fare by airline | 32e53908 | 4ed2e301 | 4ed2e301 |
| Fingerprint of popular routes | 0aacfd09 | 333cf2eb | 333cf2eb |
| Fingerprint of fares by season | f3562028 | 452f5f58 | 452f5f58 |

A fingerprint is worked out from the text of every row. If one fare changed by 0.01 taka, it would be different. These are the first 8 characters. For the bookings
it covers the 10 columns that the figures use. [The commands and the full result](evidence/phase4/02_change_request.txt)

I did the whole rehearsal again on 26 December on another computer, with Linux. Every number and every fingerprint above came out the same. This time I also took a
fingerprint of all columns of the bookings, except the two that differ in every database (landing number and arrival time). It did not move either:
313ad61c before the second backfill and 313ad61c after it. [Result on Linux](evidence/phase4/10_change_request_on_linux.txt)

To repeat it in a copy of the project, after the first nightly run:

```
python evidence/phase4/make_files.py hourly FOLDER
python evidence/phase4/rehearse.py FOLDER
```

[numbers.sql](evidence/phase4/numbers.sql) makes the tables and the fingerprints.

## Run times

On my Windows computer with 8 processors, each measured once. "10x file" means that the whole history of A is ten times as long.

| | Normal file | 10x file |
|---|---|---|
| Rows of A | 61,366 | 613,660 |
| First run, everything from nothing | 51 seconds | 159 seconds |
| A normal night after it (337 rows) | 26 to 36 seconds | 122 seconds |
| A night with ten times the rows (3,370) | see below | 115 seconds |

The likeliest case is one night of ten times the size on the history of today. I measured that on the Linux computer: 24.4 seconds for 3,370 rows, against 24.0 for a
normal night of 337. [Ten times in one night](evidence/phase4/11_tenfold_night.txt)

The night with 3,370 rows was not slower than the one with 337: 115 seconds against 122. Nearly all the time goes into building the tables from the whole history,
and I measured each once, so 7 seconds say nothing.

Loading the 10x file took 42 seconds. The file is read in pieces, so it does not fill the memory.
[All times, step by step](evidence/phase4/04_normal_and_10x_times.txt)

**The honest part.** A normal night on ten times the history takes about four times as long, although only 337 rows are new. The bookings table reads only what changed, but the tables
before it are built again in full every night. At this size that is no problem for a run at 02:00.

## What I had to change

| Change | Why |
|---|---|
| A day without its file now fails and sends an email. | In my first try the run for the missed day was green. The first two files have no date in their name, so the pipeline always found "a file". This was the worst gap, because nobody would have known that a day was missing. Once a consolidator sends files with a date in the name, every day must have one. |
| Missing hours are named in the email. | With 24 files a day, one can go missing without anyone seeing it. |
| The day in the file name now helps to read two-way dates. | A small file often has no clear date. 106 of 195 bookings of B on an hourly day had no booking date. Now it is 0. [Before and after](evidence/phase4/01_dates_in_hourly_files.txt) |
| The limit for unusable values counts every file of the day. | It left out the files without a bad row. With 24 small files that made 3 bad rows out of 18, although the day had 142. That was a false alarm. |

Loading, removing repeats, and the three tables did not change. Hourly names such as `_2026-09-06T14` were already understood.

**Running every hour, not only reading hourly files.** The schedule is one line in `dags/nightly_fares.py`: `SCHEDULE = "0 * * * *"`. The other
step is to lower the 26 and 50 hours in `_sources.yml`, or a missing consolidator is noticed too late. I tried it with five hours of files and
held back one file of B. Each run took 30 to 37 seconds, the email named hour 03, and after the file came every booking was there once.
[Hourly schedule](evidence/phase4/08_hourly_schedule.txt)
On the day of the switch Airflow can skip one hour, because the last nightly run already has that hour's name. The next hour loads every file of the day, so nothing is lost.

Later I found a weak spot that my five hours did not show. The first file of a day has about 6 rows of A, and one bad row in 6 was already over the limit of 15 percent. That
would have held back all three tables on about one normal day in six. Now 5 bad rows or fewer never stop a night. By chance a normal hourly day of A is still stopped in 0.1
percent of cases, and one of B in 3.1 percent, about once a month. [How I worked it out](evidence/phase4/12_hourly_false_alarms.txt)

## What would need rebuilding later

Nothing has to be rebuilt for ten times the volume, or for hourly files at today's volume. With **both together** it gets tight: every hour the pipeline would spend two
minutes working out old rows again. Then the tables before the bookings table (`int_booking_rows` and `int_bookings_dated`) should also read only new
rows. I have not built that, because at today's size it would save nothing and could hide mistakes. The sign to do it is a normal run that takes longer than 10 minutes.

## What I expect from the real files

I write this down on 26 December 2026, before the real change request, so that it can show where I was wrong.

| What will come | What I expect | What would prove me wrong |
|---|---|---|
| 48 hours of hourly files | They load without a change in the code | A file name I do not know. It is refused and named in an email, and the name is one line in `dags/gobird/consolidators.py`. |
| One file of ten times the size | The run stays under 3 minutes, on today's history | A run longer than 10 minutes |
| A day held back and released late | Its run fails and an email names the day. After the backfill each of its bookings is there once. | A green run for a day without files, or a booking counted twice |
| The backfill a second time | No figure and no fingerprint changes | Any other fingerprint |
| Dates in small files | Nearly every booking date is settled by the day in the file name | More than a few bookings with no booking date |
