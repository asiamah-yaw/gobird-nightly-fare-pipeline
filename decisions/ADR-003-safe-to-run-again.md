# ADR-003: Load each file's content once, keep one row per booking, and run one night at a time

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision owner:** Yaw Asiamah

## Context

A night can be run twice, a file can be sent twice, and a run can die halfway. No booking may be counted twice, and the same files must always give the same
numbers. Two runs that write the same tables at the same moment would put both at risk, so the schedule belongs to this decision too.

## Decision

I recognise a file by its content, save each load completely or not at all, keep one row for each booking, and let one night run at a time.

1. **By content.** Each file gets a fingerprint of its bytes. The same content is loaded once, whatever its name. The database itself refuses a second load.
2. **All or nothing.** The rows of a file and its line in the landing log are saved together. If the load breaks off, neither is there.
3. **A corrected file replaces the one with the same name.** Both stay in raw, and only the one we saw last counts. So a booking that the consolidator took out of
   the file is gone from the figures too ([tried out](../evidence/phase8/09_short_and_corrected_files.txt)). The first two files have no date in their name. There a
   newer file is added and does not replace the old one, because it may hold only the new days.
4. **One row for each booking.** The key is the consolidator and the booking number. The latest file wins, then the later arrival, then the fullest row,
   then the later line.
5. **A person can take a file out.** Its rows stay in raw, and no figure counts them from the next run on.
6. **One night at a time.** The nightly run has a limit of one active run. A backfill does not follow that limit: Airflow has a separate one for it, and unless
   told otherwise it runs up to 10 nights side by side. So a backfill of more than one night gets `--max-active-runs 1`. As a second lock,
   the step that builds the tables allows only one of itself, also across a backfill and the nightly run.
7. **Each run belongs to a day, not to a moment.** The run at 02:00 on 25 December is for the files of 24 December, and Airflow keeps that period with
   the run. A night that is run again a week later still looks for its own day's files.
8. **Old nights are never started by surprise.** After the computer was off, only the latest night runs by itself. Older ones are a backfill that a person
   starts.

## Alternatives considered

### Alternative A: Delete the day and load it again

- **How it would work:** Each run first removes the rows of its day and then loads the files of that day.
- **Why it is attractive:** It is simple and well known.
- **Why rejected:** The first two files have no date in their name and hold more than a year. A correction would also erase what was sent before.

### Alternative B: Go by file name

- **How it would work:** A file whose name was loaded before is skipped.
- **Why it is attractive:** It is easy to explain, and nothing has to be worked out from the content.
- **Why rejected:** A corrected file has the same name, so it would be ignored.

### Alternative C: Remove double rows only in the last table

- **How it would work:** Everything is loaded every time, and the repeats are removed at the end.
- **Why it is attractive:** Loading needs no memory of what came before.
- **Why rejected:** Raw would grow with every run, and nobody could tell a resent file from a new one.

### Alternative D: Several nights side by side

- **How it would work:** A backfill uses Airflow's own setting of up to 10 nights at once.
- **Why it is attractive:** A long backfill could finish earlier.
- **Why rejected:** All nights write the same tables, so the builds have to wait for each other anyway. I would gain little and have more that can go wrong.

### Alternative E: A plain daily schedule without a period

- **How it would work:** The run is only told when it starts, and works out the day itself.
- **Why it is attractive:** It is one familiar line, and one idea less to learn.
- **Why rejected:** In Airflow 3 such a run carries the day it runs on and not the day its files are for. A night that is run again later could pick the wrong day.

## Consequences

- **What this buys:** Running again is always safe. I ran three nights a second time, and the fingerprints of the bookings and of all three figures
  stayed the same ([change request](../change_request.md)). After each of the three drills they were the same as in a database where nothing
  had gone wrong ([incident log](../incident_log.md)).
- **What this costs:** When a corrected file is worse than the old one, for example cut off, the worse one counts. A warning comes when most of a day is missing.
  The rule "the fullest row wins" keeps an old value when a consolidator blanks it on purpose in the same file. I have not seen that happen.
  And a long backfill takes as long as all its nights together, and holds up the nightly build while one of its own is running.
- **What it costs the client if I am wrong:** If a consolidator uses a booking number again for another trip, two bookings become one and Rafiq's counts are too
  low. The check that booking numbers follow the dates warns for A. B's numbers are not in date order, so there I would not see it.
- **What would make me revisit this:** A booking number that comes back for another trip, or a backfill so long that Rafiq's morning numbers wait for it.

## What this survives

- **Ten times the volume:** yes. After the 10x file a normal night took 122 seconds, so one night at a time still ends long before breakfast
  ([10x run](../evidence/phase4/04_normal_and_10x_times.txt)).
- **Hourly files:** yes. With an hourly schedule each run took 30 to 37 seconds, so each one ends long before the next starts. An hour that came late was
  counted once ([hourly schedule](../evidence/phase4/08_hourly_schedule.txt)).
- **A third consolidator:** the consolidator's name is part of the key, so the same number from two senders stays two bookings. A test covers that for A and B.
  I have not run it with a third file.
