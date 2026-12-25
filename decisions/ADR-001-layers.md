# ADR-001: Raw, staging and marts

> **Draft.** I will rewrite this in my own words before I hand it in.

**Date:** 25 December 2026. **Status:** in use.

## The question

Where do the files go first, and where are they cleaned?

## What I chose

1. **Raw** holds every line exactly as it came. All columns are text. Each row also has its file name, line number and arrival time.
2. **Staging** gives both files the same column names, reads dates, money and names, and settles what can be settled.
3. **Marts** hold one row for each booking, the values we could not use, and Rafiq's three tables.

Raw has only checks that decide whether a file can be loaded at all. Every cleaning rule is SQL, so Rafiq's analyst can read it.

## What I did not choose

- **Clean before loading.** Then the file on disk is the only original. When I found that 2,461 rows of A are month first
  ([dates](../evidence/phase1/04_two_way_dates.txt)), I changed one rule and built the tables again. Nobody had to send anything twice.
- **Raw with real dates and numbers.** The database would refuse "TBA" and "31/02/2026", and I would lose the proof of what was sent.
- **One big query from raw to figure.** It is less to read at first, but nobody could see at which step a number changed.

## What it costs

- Raw keeps every version of every file for ever. With ten times the bookings the whole database is 749 MB
  ([10x run](../evidence/phase4/04_normal_and_10x_times.txt)), so there is room, but one day somebody must decide how long to keep it.
- The staging tables are built again in full every night. That grows with the total number of rows, not with one night's rows.

## If I am wrong

If raw turns out to be too big or too slow, old files can be moved out by date, because each row knows its file. The figures do not change.
