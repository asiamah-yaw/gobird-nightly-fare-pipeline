# ADR-002: One shape for both files, and what we count

> **Draft.** I will rewrite this in my own words before I hand it in.

**Date:** 25 December 2026. **Status:** in use. Rafiq still has to confirm two definitions, marked below.

## The question

The files have different columns, codes and date forms. How do they become one table, and what do "average fare", "popular" and "season" mean?

## What I chose

- Each file has one small staging model that only renames its columns to the shared names. Every rule after that is written once and works
  for both. A third consolidator needs a list of its columns, one staging model and one line in the model that joins them.
- **Average fare** is the average total of a booking in taka. 95 refunds and 150 bookings in dollars are left out and counted beside it.
  I do not divide by passengers, because the total does not rise with them. *Rafiq to confirm.*
- **Popular routes** count each booking once. The number of raw rows stands beside it, because the brief says a booking is one row in a file.
  The difference is 350 rows.
- **Seasons** go by the day of travel, with published holiday dates. The days when fares were high stand beside them, but I read those from the
  fares, so they are not proof. *Rafiq to confirm which days he plans with.*
- **Every figure shows A and B apart** as well as together.
- **Airline names.** The average fare table groups by the airline's code and shows its name today, so an airline that changes its name stays one line.
  `fct_bookings` keeps the name on the booking date, so an old booking still shows the name it was sold under.

## What I did not choose

- **A cleaning script for each file.** Each rule would live in two places, and one day they would differ.
- **Refunds inside the average.** They lower it by 173 taka and mean something else ([refunds](../evidence/phase1/08_refunds_and_currency.txt)).
- **Turning dollars into taka.** The files have no exchange rate, and I will not guess one.
- **Seasons by booking date.** By booking week the dearest week is 1.47 times the cheapest, by travel week 2.12 times
  ([season dates](../evidence/phase3/01_season_dates.txt)). People pay for the day they fly.

## What it costs

2,139 bookings have no known travel date, so they are in no season. They have their own line in the table.

## If I am wrong

- If the total is a price for each person, the label "per booking" is wrong but the average is the same.
- If Rafiq wants every row counted as a booking, the number is already in the next column.
- If he plans with other days, one line in `dbt/seeds/seasons.csv` changes. Moving each holiday by 2 days at both ends keeps the percentages between
  62.2 and 83.4 ([holiday window](../evidence/phase3/09_holiday_window.txt)).
