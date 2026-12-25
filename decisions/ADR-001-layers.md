# ADR-001: Keep every file as it came, and clean it in SQL inside the database

> **Draft, to be reviewed by Yaw.**

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision owner:** Yaw Asiamah

## Context

Two consolidators send booking files we cannot change. Rafiq wants to know why a number is what it is, so every figure must lead back to a line in a file.
I had to decide where a file goes first and where it is cleaned.

## Decision

I load every line unchanged into raw tables and do all cleaning afterwards, in SQL.

1. **Raw** holds every line exactly as it came. All columns are text. Each row also has its file name, line number and arrival time.
2. **Staging** gives both files the same column names, reads dates, money and names, and settles what can be settled.
3. **Marts** hold one row for each booking, the values we could not use, and Rafiq's three tables.

Before loading I only check whether a file can be loaded at all. Every cleaning rule is SQL, so Rafiq's analyst can read it.

## Alternatives considered

### Alternative A: Clean before loading

- **How it would work:** A script reads each file, repairs or drops rows, and loads only what is left.
- **Why it is attractive:** Less is stored, and the tables are clean from the start.
- **Why rejected:** The file on disk would be the only original. When I found that 2,461 rows of A are month first
  ([dates](../evidence/phase1/04_two_way_dates.txt)), I changed one rule and built the tables again. Nobody had to send anything twice.

### Alternative B: Raw tables with real dates and numbers

- **How it would work:** The raw columns are dates and amounts, and the database checks them while loading.
- **Why it is attractive:** The database does part of the checking for free.
- **Why rejected:** It would refuse "TBA" and "31/02/2026", and I would lose the proof of what was sent.

### Alternative C: One big query from raw to figure

- **How it would work:** Each figure has one query that reads the raw tables and does everything.
- **Why it is attractive:** There are fewer files to read at first.
- **Why rejected:** Nobody could see at which step a number changed, and each cleaning rule would be written three times.

## Consequences

- **What this buys:** Any booking can be followed from the figure back to its file and line
  ([one booking](../evidence/phase2/04_trail_of_one_booking.txt)). A wrong rule can be changed and everything built again.
- **What this costs:** Raw keeps every version of every file for ever, and somebody must decide one day how long to keep it. The staging tables are built
  again in full every night, which grows with the total number of rows and not with one night's rows.
- **What it costs the client if I am wrong:** If raw turns out to be too big or too slow, old files have to be moved out by date. Each row knows its file, so
  that is maintenance to plan and not a wrong number for Rafiq.
- **What would make me revisit this:** A normal night that takes longer than 10 minutes, or a rule about how long booking data may be kept.

## What this survives

- **Ten times the volume:** yes. 613,660 rows of A were loaded in 42 seconds, no row was lost, and the whole database was 749 MB
  ([10x run](../evidence/phase4/04_normal_and_10x_times.txt)).
- **Hourly files:** yes. 96 hourly files were loaded and every row was there ([change request](../change_request.md)). With hourly runs **and** ten times the
  volume, the staging tables should read only new rows. That is not built.
- **A third consolidator:** the layers stay the same. It gets its own raw table. I have not tested this with a third file.
