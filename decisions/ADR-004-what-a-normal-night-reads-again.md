# ADR-004: What a normal night reads again

> **Draft.** I will rewrite this in my own words before I hand it in.

**Date:** 25 December 2026. **Status:** in use.

## The question

Building all bookings again each night is simple, but the volume may grow ten times. What should a normal night read, and how far back?

## What I chose

`fct_bookings` is updated by booking. A normal night:

1. finds the bookings in rows that **arrived** in the 3 days before the newest row we already have,
2. adds the bookings with a date that is still unknown, because a new file can settle it,
3. reads **every** copy of those bookings, old and new, and replaces them.

On Fridays every booking is worked out again.

## Why 3 days is enough

The window counts the day a row arrives, not the day of the booking. A file for last month that arrives tonight arrived tonight, so it is inside.
The 3 days only cover nights when the tables failed after the files were loaded, such as a weekend. The window starts from the newest row in the table, so it does
not matter how long the computer was off.

I tested it with a held-back day: 391 bookings came late and were all counted once ([change request](../change_request.md)).

## What I did not choose

- **Go by booking date**, as the course example does. B can send any old booking late. A window on the booking date must be as long as the longest delay,
  and I do not know that delay.
- **Read only the new rows.** An old file that comes late would then win over a newer one.
- **Build everything every night.** Today that is the better choice if you look only at time: this table takes 4.62 seconds in full and 1.88 seconds
  in a normal run ([normal and full run](../evidence/phase3/07_normal_and_full_run.txt)). I chose the harder way because of the growth Rafiq expects.

## What it costs

After somebody changes a rule or a spelling, old bookings keep the old answer until Friday, or until somebody starts a full rebuild.
2,101 bookings with an unsettled date are read again every night.

## If I am wrong

If the tables fail for more than 3 nights in a row and nobody acts, some bookings would be missing until Friday. The check that every raw row has a place
fails before that and sends an email.
