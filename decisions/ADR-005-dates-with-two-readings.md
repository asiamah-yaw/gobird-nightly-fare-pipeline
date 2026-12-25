# ADR-005: Dates with two readings

> **Draft.** I will rewrite this in my own words before I hand it in.

**Date:** 25 December 2026. **Status:** in use.

## The question

In A, `03/04/2026` can be 3 April or 4 March. Both forms are in the same column and nothing on the row says which. This is the fault that worries me most, because
a wrong date looks as good as a right one.

## What I chose

A date is only filled in when exactly one reading is possible. If not, it stays empty and is counted.

- **A, booking date.** Booking numbers follow the dates: 53,957 clear dates, none out of order. So a date must lie between its neighbours.
- **B, booking date.** Its numbers are not in order. The date must lie within the days of its file. A file named with a day holds that day and at most 20 days
  before it. The two readings of a date are at least 27 days apart, so they never both fit.
- **Travel date.** Every clear one is 1 to 120 days after the booking, so the right reading must be too.

Each date says how we know it: CLEAR, INFERRED, AMBIGUOUS or MISSING.

## How sure I am

I hid clear dates and let the rule find them again. For A it found 14,951 of 14,953 and got none wrong. For B it found 43 of 43
([test of the rule](../evidence/phase2/05_date_rule_wrong_reading.txt)).

## What I did not choose

- **Always day first.** 2,461 rows of A land in the wrong month, without any error.
- **Leave them all empty.** Then 7,386 bookings of A have no date, and I have the means to know it.
- **Only clear dates inside the same file for B.** That was my first rule. With hourly files it left 106 of 195 bookings without a date, because a small file often has
  no clear date at all ([dates in hourly files](../evidence/phase4/01_dates_in_hourly_files.txt)). That is why the file's own day counts now.

## What it costs

2,100 travel dates stay unknown, so those bookings are in no season.

## If I am wrong

- If A stops numbering in date order, a warning says so the same night.
- If B sends a file with bookings more than 20 days old and all of them in the two-way form, a date could be read wrongly. One clear old date in the file is enough to
  prevent it, because it makes the range wider.
