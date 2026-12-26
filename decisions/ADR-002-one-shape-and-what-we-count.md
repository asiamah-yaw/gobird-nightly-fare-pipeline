# ADR-002: Give both files one shape, and count each booking once

> **Draft, to be reviewed by Yaw.**

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision owner:** Yaw Asiamah

## Context

The two files have different columns, codes and date forms, and Rafiq wants one set of numbers from both. "Average fare", "popular" and "season" can each mean
more than one thing, and the files do not say which. Two of my definitions are still waiting for Rafiq's word. They are marked below.

## Decision

I rename both files into one shared shape, write every rule once after that, and count each booking once in every figure.

- **One shape.** Each file has one small staging model that only renames its columns. Every rule after it works for both. Only the reading of two-way booking
  dates differs, because only A numbers its bookings in date order ([ADR-005](ADR-005-dates-with-two-readings.md)).
- **Average fare** is the average total of a booking in taka. 95 refunds and 150 bookings in dollars are left out and counted beside it.
  I do not divide by passengers, because the total does not rise with them. *Rafiq to confirm.*
- **Popular routes** count each booking once. Rafiq described a booking as one row in a file, so the number of rows stands beside it (Alternative E).
  The two files hold 350 second copies.
- **Seasons** go by the day of travel, with published holiday dates. The days when fares were high stand beside them, but I read those from the
  fares, so they are not proof. *Rafiq to confirm which days he plans with.*
- **Every figure shows A and B apart** as well as together.
- **Airline names.** The average fare table groups by the airline's code and shows its name today, so an airline that changes its name stays one line.
  `fct_bookings` keeps the name on the booking date, so an old booking still shows the name it was sold under
  ([an airline that changes its name](../evidence/phase8/07_airline_history.txt)).

## Alternatives considered

### Alternative A: A cleaning script for each file

- **How it would work:** Each consolidator has its own script with its own rules, and the results are joined at the end.
- **Why it is attractive:** Each script fits its file exactly and can be changed without touching the other.
- **Why rejected:** Each rule would live in two places, and one day they would differ.

### Alternative B: Refunds inside the average

- **How it would work:** The average takes every total, also the negative ones.
- **Why it is attractive:** It is the simplest average, and nothing has to be explained.
- **Why rejected:** Refunds lower it by 173 taka and mean something else ([refunds](../evidence/phase1/08_refunds_and_currency.txt)).

### Alternative C: Dollars turned into taka

- **How it would work:** The 150 dollar bookings are multiplied by an exchange rate and join the average.
- **Why it is attractive:** No booking would be left out for its currency.
- **Why rejected:** The files have no exchange rate, and I will not guess one.

### Alternative D: Seasons by booking date

- **How it would work:** A booking belongs to the season in which it was made.
- **Why it is attractive:** Almost every booking has a booking date, and 2,139 have no known travel date.
- **Why rejected:** By booking week the dearest week is 1.47 times the cheapest, by travel week 2.12 times
  ([season dates](../evidence/phase3/01_season_dates.txt)). People pay for the day they fly.

### Alternative E: Every row counts as a booking, as Rafiq said

- **How it would work:** The routes table counts the rows of the files, also when a booking was sent twice.
- **Why it is attractive:** It is what he asked for, word for word, and it adds up to the lines in the files.
- **Why rejected:** 350 trips would count twice. In B that is 130 of 2,661 rows, so B would look busier than it is. It changes no place in the
  first 10 routes ([rows or bookings](../evidence/phase3/11_rows_or_bookings.txt)). I tell him in the memo, and his count stands in the last column.

## Consequences

- **What this buys:** One set of numbers for both consolidators, and a rule that is changed once is changed for both.
- **What this costs:** 2,139 bookings have no known travel date, so they are in no season. They have their own line in the table.
- **What it costs the client if I am wrong:** If the total is a price for each person, the label "per booking" is wrong and the average is the same. If
  Rafiq wants every row counted as a booking, the number is already in the next column. If he plans with other days, the season percentages move: with
  each holiday 2 days shorter or longer at both ends they lie between 62.2 and 83.4 ([holiday window](../evidence/phase3/09_holiday_window.txt)).
- **What would make me revisit this:** Rafiq's answer to one of the two open questions, a source for exchange rates, or a consolidator that says the
  fare is for each passenger.

## What this survives

- **Ten times the volume:** yes, after one change. My first checks demanded booking numbers of exactly the length we have today. B uses about 195 numbers
  a day and would pass FA-99999 in 38 days, or in 3 days with ten times the volume, and then its whole file would have been refused. The checks now accept
  longer numbers and compare them as numbers ([how fast the numbers grow](../evidence/phase3/04_number_growth.txt),
  [tests before and after](../evidence/phase3/03_growth_tests.txt)).
- **Hourly files:** yes. A file for an hour has the same columns, and all 96 were read by the same rules ([change request](../change_request.md)).
- **A third consolidator:** partly, and I have not tested it. The rules stay as they are. It needs its list of columns, a staging model and a line in the model
  that joins them. The nightly run, the check that counts all rows and the limit for unusable values each need its name. The columns that show A and B apart
  need a third one, in the three tables and on the morning page.
