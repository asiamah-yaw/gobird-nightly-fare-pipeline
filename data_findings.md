# Data findings — GoBird Travel

I measured both files after they were loaded unchanged into PostgreSQL. Every number here comes from a saved
query in [evidence/phase1](evidence/phase1), with its result beside it. The pipeline then
reads the files with the same rules in dbt, and its answers [are the same](evidence/phase2/01_same_as_phase_1.txt).
Results in [evidence/phase2](evidence/phase2) and [evidence/phase3](evidence/phase3) come from the tables dbt built. To run the queries again:

```
python evidence/run_queries.py phase1
python evidence/run_queries.py phase2
python evidence/run_queries.py phase3
```

Rafiq has not given me earlier figures of his own to compare with. So for each fault I show what the number becomes if the
fault is left alone, next to what it is when the file is read correctly.

"A" is `fares_consolidator_a.csv` and "B" is `fares_consolidator_b.csv`.

## Summary

- Both files loaded completely: 61,366 rows from A and 2,661 from B. They hold 63,677 different bookings.
  The other 350 rows are second copies of a booking.
- The most dangerous fault is the dates in A. Some are written day first and some month first, in the same column,
  and nothing on the row says which. Reading them all day first puts 2,461 rows in the wrong month and
  raises no error.
- The most visible fault is spelling. The files write 38 real routes in hundreds of ways, so the popular routes
  table is wrong from the first line.
- The average fare is 54,757 taka. Each money fault moves it by less than 1 percent overall, so nobody
  would notice from the total that something is wrong.
- The average is well above the middle booking, which is 40,870 taka. A few expensive bookings pull it up.
- B looks 16 percent more expensive than A on the morning page (63,135 against 54,409 taka), and 28 percent over the same 13 booking days (against 49,332).
  It is not. It sells more flights abroad. On the same routes, B is no dearer.
- The airlines do not differ either. The dearest is 4.3 percent above the cheapest, and chance alone would give a gap of that size. The order
  in the fare table is not a reason to change a price. [Airline differences](evidence/phase3/10_airline_differences.txt)
- Fares follow the day people fly, not the day they book. On the published Eid holidays the average is 77.6 percent (Eid-ul-Fitr) and
  77.2 percent (Eid-ul-Azha) above ordinary days, and in the winter holidays 68.3 percent.
  [Fares by season](evidence/phase3/02_three_figures.txt)
- Those percentages depend a little on where a holiday starts and ends. With each holiday 2 days shorter or longer at both ends they lie
  between 62.2 and 83.4 percent. [Holiday window](evidence/phase3/09_holiday_window.txt)
- Some rows look wrong and are right. Refunds are negative on purpose, and an empty return date is a one-way trip.

## Reconciliation

Nothing goes missing between the files and the figures. The last three lines each start from the 63,677 bookings.

| Stage | Rows | Delta | Reason |
|---|---|---|---|
| Lines in both files | 64,027 | | 61,366 from A and 2,661 from B |
| Raw tables | 64,027 | 0 | Every line was loaded unchanged |
| Bookings | 63,677 | -350 | Second copies of a booking: 220 in A and 130 in B |
| In the average fare | 63,431 | -246 | 95 refunds, 150 in US dollars and 1 without a fare |
| In the popular routes | 63,619 | -58 | No destination on any copy |
| With a known travel date, for the seasons | 61,538 | -2,139 | 2,100 can be read two ways, 39 are blank or impossible |

The tables below show the same for each consolidator. Every row ends in exactly one place. Source: [every row accounted for](evidence/phase1/12_every_row_accounted_for.txt)
and [rows landed](evidence/phase1/01_rows_landed.txt).

| | A | B | Both |
|---|---|---|---|
| Rows in the file | 61,366 | 2,661 | 64,027 |
| Rows in the raw table | 61,366 | 2,661 | 64,027 |
| Second copies set aside | 220 | 130 | 350 |
| **Bookings** | **61,146** | **2,531** | **63,677** |

Average fare: where each booking goes.

| | A | B | Both |
|---|---|---|---|
| In the average | 60,901 | 2,530 | 63,431 |
| Refund, counted beside it | 95 | 0 | 95 |
| US dollars, counted beside it | 150 | 0 | 150 |
| No fare on any copy | 0 | 1 | 1 |
| **Bookings** | **61,146** | **2,531** | **63,677** |

Popular routes: where each booking goes.

| | A | B | Both |
|---|---|---|---|
| In the routes count | 61,146 | 2,473 | 63,619 |
| No destination on any copy | 0 | 58 | 58 |
| **Bookings** | **61,146** | **2,531** | **63,677** |

Rafiq described a booking as one row in a file. Counted that way, the routes table adds up to 63,968 rows
instead of 63,619 bookings. I use bookings as the main number, because a second copy is not a second trip, and I
keep the row count beside it. The first 10 routes have the same places either way. Further down, 9 routes move by one or two places.
[Rows or bookings](evidence/phase3/11_rows_or_bookings.txt). My first count gave 63,967, because one row has no destination itself while
its second copy does. The table counts both rows of that booking.

Seasons: how the booking date was settled.

| | A | B | Both |
|---|---|---|---|
| Only one reading possible | 53,760 | 1,518 | 55,278 |
| Two readings, settled by a rule | 7,385 | 1,013 | 8,398 |
| Two readings, not settled | 1 | 0 | 1 |
| **Bookings** | **61,146** | **2,531** | **63,677** |

The travel date matters too, because fares follow the day people fly. Source: [travel dates](evidence/phase2/03_travel_dates.txt)

| | A | B | Both |
|---|---|---|---|
| Only one reading possible | 53,665 | 1,663 | 55,328 |
| Two readings, settled by a rule | 5,596 | 614 | 6,210 |
| Two readings, not settled | 1,846 | 254 | 2,100 |
| Blank or impossible | 39 | 0 | 39 |
| **Bookings** | **61,146** | **2,531** | **63,677** |

So 2,139 bookings, 3.4 percent, have no known travel date.

## Findings, ranked by risk

I ranked them by how wrong Rafiq's number gets and how likely it is that nobody notices. A fault that gives an
error is less dangerous than one that gives a believable wrong number.

- **High:** a table Rafiq reads, or a comparison he makes, is wrong.
- **Medium:** a number moves by less than 1 percent, or a few hundred bookings are counted wrongly.
- **Low:** fewer than 200 bookings are missing from one figure.

| | Severity | Fault | Rows | What it hits | Would anyone notice? |
|---|---|---|---|---|---|
| F-01 | High | Day-first and month-first dates in one column | 8,472 | Seasons | No |
| F-02 | High | One city, many spellings | 54,910 in A | Routes | Only if they know the market |
| F-03 | High | One airline, many spellings | 6,181 untidy codes in A | Fare by airline | Partly |
| F-04 | High | Money written as text in B | 2,660 | Fare | No, B just disappears |
| F-05 | Medium | US dollars next to taka | 150 | Fare | No |
| F-06 | Medium | Bookings sent twice | 350 | All three | No |
| F-07 | Medium | Totals that do not match their parts | 342 | Fare | No |
| F-08 | Low | No destination | 60 | Routes | No |
| F-09 | Low | Base fare missing or zero, or total blank, in B | 222 | Fare | No |
| F-10 | Low | Impossible or missing travel dates, passengers and cabin | see below | Detail only | No |

What catches the same fault when it comes again. `test_dbt_models.py` sends most of these faults through the pipeline to see that the check speaks up
([tests](tests/test_dbt_models.py), [what each check stops](evidence/phase8/03_what_each_check_stops.txt)).

| | The check |
|---|---|
| F-01 | `booking_numbers_follow_the_dates` and `departures_are_1_to_120_days_ahead` warn |
| F-02 | `no_new_city_spelling` warns |
| F-03 | A check of every code against the airline list warns |
| F-04 | `quarantine_has_not_jumped` stops the figures when many amounts cannot be read |
| F-05 | `fares_are_in_the_usual_range` stops a file of dollars that calls them taka |
| F-06 | `unique_fct_bookings_booking_key` and `routes_count_every_booking` fail |
| F-07 | `totals_match_their_parts` warns when they are more than 10 percent of a file. Each one is listed in `mart.quarantine` |
| F-08 | `quarantine_has_not_jumped` stops the figures when many are missing |
| F-09 | `quarantine_has_not_jumped`, the same way |
| F-10 | `quarantine_has_not_jumped`, for travel dates. Passengers, cabins and return dates have no check, because no figure uses them |

### F-01: Day-first and month-first dates in one column — Severity: High

- **What it is:** A date such as `03/04/2026` is 3 April or 4 March. File A uses both ways. B does too.
- **How I detected it:** I looked for dates that allow only one reading. In A, 20,653 dates with a slash can only be
  day first and 10,571 can only be month first. In B, 349 dates with a dash can only be month first.
  [Date formats](evidence/phase1/03_date_formats.txt)
- **Scale:** 7,409 booking dates in A and 1,063 in B can be read two ways.
- **Effect on the client's number:** Read day first, 2,461 rows of A and 101 of B land in the wrong month. 541 bookings move
  to months before the first real booking, and 364 to months after the last one. September 2026 loses 4.5 percent of
  its bookings and its average fare falls from 59,993 to 58,769 taka.
  [Two-way dates](evidence/phase1/04_two_way_dates.txt)
- **What I did about it:** Booking numbers in A follow the booking date: 53,957 clear dates and none out of
  order. So a two-way date must lie between the clear dates around it. I tested the idea by hiding clear dates and
  checking whether the true one fits between its neighbours. It did for 53,955 out of 53,955. The rule settles
  7,385 of the 7,386 two-way bookings in A. B's numbers are not in date order (97 breaks), so there I only
  use the first and last clear date in the file. That settles all 1,013. Settled dates are marked INFERRED.

  A rule that accepts the true date could still accept a wrong one. So I also took 14,953 dates in A that I am sure of, hid them, and
  offered the rule both readings. It chose right 14,951 times, wrong 0 times, and left 2 open.
  [Second test](evidence/phase2/05_date_rule_wrong_reading.txt)

  For travel dates I use the gap between booking and departure. Where both dates are clear, it is always 1 to 120 days. If
  only one reading fits that gap, I take it. If both fit, the date stays unknown.

- **Residual risk:** The order in A is a habit, not a promise. If they change how they number bookings, the rule gives wrong
  dates, so a check watches the order and warns. One booking, GB400001, stays unsettled because nothing comes before it. 2,100 travel
  dates that fit both ways stay unknown, and I do not try to settle return dates, because no figure uses them.

### F-02: One city, many spellings — Severity: High

- **What it is:** A writes Dhaka as `Dhaka`, `DHAKA` or `Dacca`, and Chattogram also as `Chittagong`. B uses airport codes such
  as `DAC`.
- **How I detected it:** I counted the different values in each city column and matched each one to a real place.
  [City names](evidence/phase1/06_city_names.txt)
- **Scale:** A has 16 spellings for 4 origins and 50 for 17 destinations. Its 38 real routes appear as 496
  different pairs, and 54,910 rows have at least one city that is not written plainly. B has the same 38 routes in its
  own codes.
- **Effect on the client's number:** Uncleaned, the top route is Dhaka to Doha with 967 rows. Read correctly, it is Dhaka to
  Riyadh with 6,005 bookings. All ten lines of the uncleaned top 10 start in Dhaka, and cities repeat. The real top 10 has five routes from Dhaka and
  five between cities in Bangladesh.
- **What I did about it:** One table gives each spelling one city.
- **Residual risk:** A new spelling will not be in that table. A check then sends a warning. The booking stays, but it is not in the routes until
  somebody adds the spelling.

### F-03: One airline, many spellings — Severity: High

- **What it is:** A writes names such as `Biman` and `BIMAN BANGLADESH AIRLINES` for one airline, and codes with spaces around
  them or in small letters.
- **How I detected it:** I grouped the names by the cleaned code. Every name belongs to one code only.
  [Airline names](evidence/phase1/05_airline_names.txt)
- **Scale:** 12 airlines appear under 39 names and 48 codes. 4,104 codes have spaces around them and 2,077 are not in
  capitals.
- **Effect on the client's number:** Each airline splits into 3 or 4 lines with different averages. Malaysia Airlines would show
  50,675 on one line and 58,037 on another, a gap of 14.5 percent.
- **What I did about it:** The cleaned code identifies the airline. The name comes from one list.
- **Residual risk:** A code that is not on the list gets the same warning as a new city.

### F-04: Money written as text in B — Severity: High

- **What it is:** B writes amounts as `BDT 100,044.20`, `BDT100` or `BDT 1,000/-`.
- **How I detected it:** I replaced every run of digits with a 9 and counted the patterns that were left.
  [Money](evidence/phase1/07_money.txt)
- **Scale:** 2,660 of B's 2,661 rows have at least one amount that is not a plain number.
- **Effect on the client's number:** If only plain numbers are read, the average fare drops from 54,757 to 54,457 taka and 2,298
  bookings silently leave it. [Effect on the average](evidence/phase1/11_effect_on_average_fare.txt)
- **What I did about it:** The currency letters, commas and `/-` are removed before the text becomes a number.
- **Residual risk:** A new way of writing money becomes an unknown fare with a reason, not a zero. If many come at once, the run fails and an email says so.

### F-05: US dollars next to taka — Severity: Medium

- **What it is:** Some bookings in A are in US dollars, written `USD`, `US$` or `usd`.
- **How I detected it:** I counted the currency column and compared the size of the amounts.
  [Refunds and currency](evidence/phase1/08_refunds_and_currency.txt)
- **Scale:** 150 bookings. Their middle total is 254, against 40,870 for taka.
- **Effect on the client's number:** Read as taka, they pull the average down by 128 taka. The most affected airline moves by
  0.37 percent.
- **What I did about it:** They stay out of the taka average and are counted beside it. The files have no exchange rate, and I will
  not make one up.
- **Residual risk:** If dollar bookings grow, leaving them out will hide more. Rafiq has to choose a rate source.

### F-06: Bookings sent twice — Severity: Medium

- **What it is:** The same booking number appears on two rows.
- **How I detected it:** I compared rows with bookings, then compared every column of the two copies.
  [Repeated bookings](evidence/phase1/02_repeated_bookings.txt)
- **Scale:** 220 extra copies in A and 130 in B. 218 and 103 of them are exact copies. In the other 29 at least one value
  differs, most often the total in B.
- **Effect on the client's number:** The average rises by only 39 taka, but 350 bookings are counted twice.
- **What I did about it:** One row is kept for each booking: the later file, then the fullest row, then the later line. The raw
  rows stay.
- **Residual risk:** A real correction that blanks a value would lose to an older, fuller row from the same file.

### F-07: Totals that do not match their parts — Severity: Medium

- **What it is:** In A, the total should be base fare plus taxes plus surcharges. On some rows it is not.
- **How I detected it:** I added the parts and compared. [Money](evidence/phase1/07_money.txt)
- **Scale:** 342 rows are out by more than 2 taka: 258 too low and 84 too high. The totals run from 0.58 to 1.15
  times the sum of the parts.
- **Effect on the client's number:** Using the parts instead would raise the average by 47 taka.
- **What I did about it:** I keep the total as it was sent and flag the row. The file does not say which side is wrong.
- **Residual risk:** Some of these may be discounts or fees we cannot see. Only the consolidator can say.

### F-08: No destination — Severity: Low

- **What it is:** In B the destination is sometimes blank, `XXX` or `N/A`.
- **How I detected it:** These values match no place. [City names](evidence/phase1/06_city_names.txt)
- **Scale:** 60 rows. For 58 bookings no copy has a destination.
- **Effect on the client's number:** The routes table is 58 bookings short.
- **What I did about it:** The bookings stay in the average fare. They are shown as "no destination" beside the routes.
- **Residual risk:** Those 58 trips really happened somewhere, so B's routes are slightly undercounted.

### F-09: Base fare missing or zero, or total blank, in B — Severity: Low

- **What it is:** The base fare is `TBA`, `BDT --`, `BDT 0` or `0.00`, or the total is empty.
- **How I detected it:** I counted the amounts that are not a number above zero. [Money](evidence/phase1/07_money.txt)
- **Scale:** 45 rows have no usable base fare. 180 rows have no total, and 177 of those can be rebuilt from the parts.
  Three rows lack both.
- **Effect on the client's number:** Leaving out the blank totals drops 162 bookings and lowers the average by 24 taka. Treating them
  as zero would be far worse.
- **What I did about it:** A blank total is rebuilt when every part is there. If only the base fare is missing, the total is used as
  sent. After that one booking, FA-92159, has no fare. It still counts as a booking, but not in the average.
- **Residual risk:** I do not know what `BDT --` means. The booking might be cancelled or not priced yet.

### F-10: Impossible or missing travel dates, passengers and cabin — Severity: Low

- **What it is:** Values that cannot be true, or that are not there.
- **How I detected it:** I listed every value in these columns.
  [Missing and impossible](evidence/phase1/09_missing_and_impossible.txt)
- **Scale:** In rows:

  | Column | A | B |
  |---|---|---|
  | Departure date blank or impossible, such as `31/02/2026` | 40 | 0 |
  | Return date 1 June 2025, before the first booking in the file | 43 | 0 |
  | Passengers blank or `0` | 49 | 17 |
  | Passengers in words, such as `one` or `1 adult` | 21 | 21 |
  | Cabin blank | 260 (0.4 percent) | 1,321 (49.6 percent) |

- **Effect on the client's number:** The 39 bookings without a departure date are left out of the seasons. No figure uses the
  other columns.
- **What I did about it:** Words become numbers. Impossible values become unknown, with a reason. The booking stays.
- **Residual risk:** B leaves out the cabin on half its rows, so a fare by cabin would not be fair to B.

## Looked wrong, is not wrong

| Apparent problem | Why it looks wrong | Why it is actually fine |
|---|---|---|
| 95 negative fares | A fare cannot be below zero. | They are refunds. On all 95 the total equals the negative base fare less tax and fee. They stay out of the average, because mixing them in lowers it by 173 taka. [Refunds](evidence/phase1/08_refunds_and_currency.txt) |
| 25,665 empty return dates in A and 1,064 in B | It looks like missing data in two rows out of five. | One-way trips. The share is almost the same in both files, 41.8 and 40.0 percent. [Missing](evidence/phase1/09_missing_and_impossible.txt) |
| 1,370 totals in B that are up to 1 taka off | The total should be the sum of its parts. | It fits rounding: B writes some amounts in whole taka. [Money](evidence/phase1/07_money.txt) |
| Very high fares, up to 832,540 taka | That is about 15 times the average. | I compared 60,384 bookings in A with others on the same route and in the same cabin. None is more than 4 standard deviations away. [Checks that passed](evidence/phase1/10_checks_that_passed.txt) |
| B's average fare is 63,135 and A's is 49,332 over the same booking dates | B looks 28 percent dearer. | B sells more flights abroad: 85.1 percent against 58.9. If A sold the same routes as B, A's average would be 66,017 and B's is 62,893. That is 4.7 percent lower, and small enough to be chance. [Why B looks dearer](evidence/phase2/06_why_b_is_dearer.txt) |
| Singapore Airlines is 4.3 percent dearer than Qatar Airways | It looks like the first thing the fare table says. | With about 5,300 bookings each, an average can be off by about 850 taka by chance. The 12 airlines differ less than that would explain (F value 0.69, and 1.79 would be needed). It stays so when each fare is compared with its own route. That query needs the route, so it leaves out the bookings without a destination and shows 4.4. [Airline differences](evidence/phase3/10_airline_differences.txt) |
| B has no airline name | A has one, so it looks like a lost column. | B has the code, and both files use the same 12 codes. [Airline names](evidence/phase1/05_airline_names.txt) |

I also looked for these faults and found none: a route that starts and ends in the same city, a departure before the
booking date where both are clear, a booking number missing from the sequence, a booking number in both files, a negative tax,
and the same trip sold in both files. [Checks that passed](evidence/phase1/10_checks_that_passed.txt)

## Could not verify

Rafiq can answer questions 2 and 7. Consolidator A can answer 1 and 3, and B can answer 1 and 4. Question 5 needs both of them. Question 6 answers itself when
another year of files is here.

1. **Is the total for one passenger or for the whole booking?** For economy in A the middle total is 36,491 taka for
   1 passenger and 34,731 for 6. It does not grow, so I cannot tell. I report the fare for each booking and do not divide it.
2. **Do these airlines really fly inside Bangladesh?** 19,466 of 25,988 domestic bookings are on airlines that are not
   Bangladeshi. It does not change how the numbers are worked out, but Rafiq should ask.
3. **Which side is right when a total does not match its parts?** See F-07.
4. **What does `BDT --` mean?** See F-09.
5. **Did the consolidators send every booking?** No booking number is missing inside either file, but I cannot see bookings
   they never numbered or sent.
6. **Are the seasons complete?** A covers July 2025 to 5 September 2026, so I see one winter and one of each Eid, and have nothing to
   compare them with. People have only begun to book the winter holidays of 2026-27: 259 bookings against 1,373 the year before. B covers only 24 August to
   5 September 2026 and its trips start on 26 August, so it says nothing about Eid. [Season dates](evidence/phase3/01_season_dates.txt)
7. **Which days does Rafiq call Eid and winter?** I use published holidays, so the fares do not choose their own season. The Eid days come
   from the [government list for 2026](https://thedailystar.net/news/bangladesh/news/govt-announces-official-list-public-holidays-2026-4031596).
   Winter is the school break in the [ministry's list for 2026](https://media.prothomalo.com/prothomalo-english/2026-01-10/0suub6sq/2026_School_Holiday_Schedule.pdf),
   20 to 29 December. I could not find the official dates for 2025, so I use the same days for that winter.
   Fares are high for longer than the holidays: 15 December to 5 January, 15 to 26 March and 22 May to 2 June. On those days the average is 74.0,
   82.4 and 90.9 percent above all other days. I read these dates from the fares, so they cannot prove that a season is dear. They stand beside the
   season figures. Rafiq should say which days he plans with. [Season dates](evidence/phase3/01_season_dates.txt)
