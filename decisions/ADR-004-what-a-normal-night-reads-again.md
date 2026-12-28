# ADR-004: Work out again only the bookings that arrived in the last 3 days

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision owner:** Yaw Asiamah

## Context

Building all bookings again each night is simple, but Rafiq expects ten times the volume within the year. A file can also come late or be corrected, so a night
cannot look only at its own rows. I had to decide what a normal night reads, and how far back.

## Decision

I update `fct_bookings` by booking, and a normal night works out again every booking that had a row arrive in the last 3 days. A normal night:

1. finds the bookings in rows that **arrived** in the 3 days before the newest row we already have,
2. adds the bookings with a date that can still be read two ways, because a new file can settle it,
3. adds the bookings whose copies are not the ones it counted, because a file was replaced or taken out,
4. reads **every** copy of those bookings, old and new, and replaces them. A booking that is in no file any more is deleted.

Once a week every booking is worked out again: in the run for Friday's files, on Saturday at 02:00.

**Why 3 days is enough.** The window counts the day a row arrives, not the day of the booking. A file for last month that arrives tonight arrived
tonight, so it is inside. The 3 days only cover nights when the tables failed after the files were loaded, such as a weekend. The window starts from the
newest row in the table, so it does not matter how long the computer was off.

## Alternatives considered

### Alternative A: Go by booking date

- **How it would work:** Each night works out the bookings made in the last so many days again.
- **Why it is attractive:** It is a common choice, and easy to explain.
- **Why rejected:** B can send any old booking late. The window must then be as long as the longest delay, and I do not know that delay.

### Alternative B: Read only the new rows

- **How it would work:** Each night reads the rows that came tonight and nothing older.
- **Why it is attractive:** It is the least work for the database.
- **Why rejected:** An old file that comes late would win over a newer one, because the older copy is never compared.

### Alternative C: Build everything every night

- **How it would work:** The bookings table is made from nothing each time.
- **Why it is attractive:** Nothing can be left behind, and today it is hardly slower. This table takes 4.62 seconds in full and 1.88 seconds in a normal run
  ([normal and full run](../evidence/phase3/07_normal_and_full_run.txt)).
- **Why rejected:** The full build grows with all the history. I chose the harder way because of the growth Rafiq expects, and kept the full build once a week.

## Consequences

- **What this buys:** Late and corrected files land in the right place. I held back a whole day, and its 391 bookings were all counted once
  when it came ([change request](../change_request.md)). A normal run and a full build gave the same table, value for value.
- **What this costs:** After somebody changes a rule or a spelling, old bookings keep the old answer until Saturday, or until somebody starts a full rebuild.
  2,101 bookings are read again every night because one of their dates can be read two ways: 2,100 travel dates and one booking date. The 39 with a blank or impossible travel date are
  not among them, because no new reading can help those.
- **What it costs the client if I am wrong:** If the tables fail for more than 3 nights in a row and nobody acts, some bookings would be missing from Rafiq's
  numbers until Saturday. The check that every raw row has a place would fail and send an email.
- **What would make me revisit this:** Tables that fail for more than 3 nights in a row, or rules that change so often that once a week is too late.

## What this survives

- **Ten times the volume:** yes, with a limit. A night of 337 rows on ten times the history took 122 seconds, against 26 to 36 seconds on today's size
  ([10x run](../evidence/phase4/04_normal_and_10x_times.txt)). This table reads only what changed, but the tables before it are still built in full.
- **Hourly files:** yes, at today's volume. Each hourly run took 30 to 37 seconds ([hourly schedule](../evidence/phase4/08_hourly_schedule.txt)).
  With both together, `int_booking_rows` and `int_bookings_dated` should also read only new rows. I would build that when a normal run takes longer than 10 minutes.
- **A third consolidator:** the window goes by arrival, so it does not depend on who sent the file. I have not tested it with a third file.
