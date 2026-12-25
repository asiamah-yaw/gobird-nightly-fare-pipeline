# ADR-005: Fill in a date only when exactly one reading is possible

> **Draft, to be reviewed by Yaw.**

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision owner:** Yaw Asiamah

## Context

In A, `03/04/2026` can be 3 April or 4 March. Both forms are in the same column and nothing on the row says which. B mixes them too. This is the fault that
worries me most, because a wrong date looks as good as a right one, and the seasons are built on dates.

## Decision

I fill in a two-way date only when exactly one of its two readings is possible, and otherwise leave it empty and count it.

- **A, booking date.** Booking numbers follow the dates: 53,957 clear dates, none out of order. So a date must lie between its neighbours.
- **B, booking date.** Its numbers are not in order. The date must lie within the days of its file. A file named with a day holds that day and at most 20 days
  before it. The two readings of a date are at least 27 days apart, so they never both fit.
- **Travel date.** Every clear one is 1 to 120 days after the booking, so the right reading must be too.

Each date says how we know it: CLEAR, INFERRED, AMBIGUOUS or MISSING.

## Alternatives considered

### Alternative A: Always day first

- **How it would work:** Every date with a slash or a dash is read the way people in Bangladesh write it.
- **Why it is attractive:** It is one line, and right for most rows.
- **Why rejected:** 2,461 rows of A land in the wrong month, without any error ([dates](../evidence/phase1/04_two_way_dates.txt)).

### Alternative B: Leave every two-way date empty

- **How it would work:** Only dates with one reading are used.
- **Why it is attractive:** It can never be wrong.
- **Why rejected:** 7,386 bookings of A would have no booking date, and I have the means to know all but one of them.

### Alternative C: For B, use only clear dates inside the same file

- **How it would work:** The first and last clear date of a file set the limits for the others.
- **Why it is attractive:** It needs nothing but the file. It was my first rule, and it settled every booking date in B's first file.
- **Why rejected:** With hourly files it left 106 of 195 bookings without a date, because a small file often has no clear date at all
  ([dates in hourly files](../evidence/phase4/01_dates_in_hourly_files.txt)). That is why the file's own day counts now.

## Consequences

- **What this buys:** Dates I can defend. I hid clear dates and let the rule find them again. For A it found 14,951 of 14,953 and got none wrong. For B it
  found 43 of 43 ([test of the rule](../evidence/phase2/05_date_rule_wrong_reading.txt)).
- **What this costs:** 2,100 travel dates stay unsettled because both readings fit. Another 39 are blank or impossible in the file. Together 2,139 bookings,
  3.4 percent, are in no season ([travel dates](../evidence/phase2/03_travel_dates.txt)). One booking date also stays unsettled.
- **What it costs the client if I am wrong:** Bookings would sit in the wrong month, and Rafiq would plan Eid or winter on them without seeing it. If A stops
  numbering in date order, a warning says so the same night. If B sends a file with bookings more than 20 days old, all in the two-way form, a
  date could be read wrongly without a warning. One clear old date in the file is enough to prevent it.
- **What would make me revisit this:** The warning about A's order, a clear travel date outside 1 to 120 days, or a consolidator that starts to write
  dates in one form only.

## What this survives

- **Ten times the volume:** the rule does not depend on the size of a file, and the 10x file was built with it. I tested the correctness of the dates only on today's
  real files.
- **Hourly files:** yes, after one change. With the file's own day in the rule, the bookings of B without a date went from 106 to 0 out of 195.
- **A third consolidator:** it gets B's rule, which asks only for the day in the file name or clear dates in the file. A's rule would need proof that the new
  numbers follow the dates. I have not tested a third file.
