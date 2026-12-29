# ADR-006: Start dbt from one Python step, and stop the numbers only for faults that make them wrong

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision owner:** Yaw Asiamah

## Context

Airflow decides when things run, and dbt builds and checks the tables. Something has to connect the two. When a check fails, somebody has to be told what
broke, for which file, and where to look first. And I had to decide what happens to Rafiq's numbers at that moment: keep yesterday's, or show today's with a
warning.

## Decision

One Python step in Airflow runs `dbt build` and puts the failed check in the email. A check stops the tables when its fault would make a number wrong, and only
warns when the number is right but somebody has to do something soon.

The step is a small Python file, `dags/gobird/dbt.py`. When dbt is done, it reads dbt's own results file and puts the name of the failed check and its first
rows in the email.

**What stops, what warns, and what Rafiq sees at 8 a.m.**

| What happened | What the pipeline does | What Rafiq sees at 8 a.m. |
|---|---|---|
| A file is missing, broken, has other columns, or is an old file under a new name | Refuses that file, loads the other one, builds the tables. The run fails and an email is sent. | New numbers without that file. The morning page says in red which file is missing and why. |
| A check **before** the figures fails: fares far from the usual, far more unusable values than on a normal bad day, a booking twice or without an airline, a raw row without a place, a fault listed twice, a broken list of cities or airlines (27 checks) | Stops. All three figures are held back. The run fails and an email is sent. | The numbers of the last good night. The morning page says so in red and names the check. |
| The list of seasons is broken (7 checks) | Holds back only the seasons. The run fails and an email is sent. | New fares and routes, and the seasons of the last good night. The page says so. |
| A check **on a finished table** fails: it does not add up to all bookings, or has a line twice or without a name (10 checks) | The table is already built. The run fails and an email is sent. | The morning page says in red not to use that table, and names it. The other two can be used. |
| A check warns: a new city spelling or airline, booking numbers out of order, travel dates outside 1 to 120 days, a holiday list that ends too soon, a day with less than a quarter of the usual bookings, or many totals that do not match their parts (7 checks) | Builds everything and sends an email. | The new numbers. |

[Every check and what it holds back](../evidence/phase8/03_what_each_check_stops.txt)

- **Why fares far from the usual stop the night:** one file with every fare 100 times too high would change every average. In my drill this check held it back, and
  Rafiq kept the numbers of the night before ([drill](../evidence/phase4/05_drill_junk_file.txt)).
- **Why a jump in unusable values stops the night too:** each of those values is already left out of the figure it would spoil, so the numbers would be thinner and not wrong. But
  a season without any of B's bookings looks like a real change, and Rafiq cannot see the difference. In my rehearsal all 195 travel dates of B came in a new format, and
  the figures stayed at the night before ([seven situations and one more](../evidence/phase8/04_repeated_file_and_failed_checks.txt)).
- **Why ten checks still come after a table:** they look at the finished table itself. Building each table twice, once to check and once to show, would hold these back too.
  I chose the red line instead, because these checks can only fail through a mistake in our own code and not through a file.
- **Why a new spelling only warns:** that booking still counts in the average and is missing only from the routes. Stopping three tables for one word would cost Rafiq more
  than it saves.
- **Why dates that look wrong only warn:** booking numbers out of order, or a trip further ahead than 120 days, can mean that two-way dates were read wrongly, and those
  dates decide the season. But one mistyped date does the same, and its row stays in raw, so a check that stops would hold the seasons back for ever. A two-way date is
  filled in only when one reading fits, so one odd date leaves more dates open and does not turn them round. Somebody has to look the same day.
- **Why a short day only warns:** the bookings that came are right, and a quiet day can be real. The quietest of 445 real days had 28 percent of the usual bookings, so the limit is
  a quarter ([a file cut off after 20 rows](../evidence/phase8/09_short_and_corrected_files.txt)).

**When a file is too old.** A check looks at the newest row of each consolidator. After 26 hours without a new row it warns, and after 50 hours the
run fails. Files come once a day, so 26 is one day and 50 is two days, each with two hours to spare for a night that ran late. This is the second net. The
first is the file check, and it works the same night: a day without its file fails once files come with the day in the name, and so does a file with the same content as one
we already have under another name.

## Alternatives considered

### Alternative A: BashOperator

- **How it would work:** Airflow runs the dbt command like a person would in a terminal.
- **Why it is attractive:** It is the common choice and needs less code.
- **Why rejected:** It only knows whether the command ended well. The email would say that a command failed with exit code 1, and nobody would hear about a
  warning at all, because then the command ends well. [The emails we send now](../evidence/phase8/06_one_of_each_alert.txt) name the check, the consolidator, the day and
  the number of rows.

### Alternative B: One Airflow step for each model (Cosmos)

- **How it would work:** An extra package turns each dbt model into its own step in Airflow.
- **Why it is attractive:** It shows more in Airflow and can repeat one model alone.
- **Why rejected:** It is one more package for GoBird's team to keep up to date. Everything together took 26 to 36 seconds on a normal night, so repeating
  all of it costs little.

### Alternative C: Every failed check stops the night

- **How it would work:** No table changes until every check has passed.
- **Why it is attractive:** Rafiq would never see a number with an open question behind it.
- **Why rejected:** One new spelling of a city would leave him without new numbers. After a few such mornings somebody would switch the checks off.

### Alternative D: Checks only warn

- **How it would work:** The tables are always built, and the emails list what looked odd.
- **Why it is attractive:** There are new numbers every morning.
- **Why rejected:** Fares in paisa would be in the average before anybody has read the email.

## Consequences

- **What this buys:** An email somebody can act on, and a page that says so when a check has failed on a number.
- **What this costs:** 92 lines of Python, and 31 lines that write down the state of each table after a build. GoBird has to own both. If dbt changes its results in a new
  version, they must follow. Both versions are
  fixed in the image, so that cannot happen by surprise.
- **What it costs the client if I am wrong:**
  - If a normal bad day is worse than the days I have seen, the numbers stay at the night before although nothing is wrong. Then the limit has to go up.
  - Somebody who reads the tables in the database and not on the morning page does not see the red line. The state of each table stands in `test_failures.figure_status`.
  - The check for odd fares finds a file that is 10 times too high or too low. A file where every fare is doubled passes, and his average would be wrong.
  - If a consolidator sends an old file with one row changed, it is a new file for us. Only the booking numbers show that the rest is old, and those are counted once.
- **What would make me revisit this:** A good night that was held back, or files that come every hour. For those, 26 hours is too long,
  and only the check for a missing hour is quick enough.

## What this survives

- **Ten times the volume:** yes. The same step built the 10x file in 114 seconds, and its limit is 20 minutes ([10x run](../evidence/phase4/04_normal_and_10x_times.txt)).
- **Hourly files:** the checks yes, the 26 hours no. In my test the email named hour 03 of B in the run for that hour
  ([hourly schedule](../evidence/phase4/08_hourly_schedule.txt)). The 26 and 50 hours must be lowered when files come every hour. The limit for
  unusable values ignores 5 bad rows or fewer, because one in the first 6 rows of a day is chance. A normal day of B would still be stopped about once a month
  ([worked out](../evidence/phase4/12_hourly_false_alarms.txt)).
- **A third consolidator:** the step and the emails stay the same. The new file needs its own entry in the age check and its own limit for unusable values. I have not
  tested it.
