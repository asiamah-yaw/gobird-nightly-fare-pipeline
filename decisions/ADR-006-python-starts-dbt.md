# ADR-006: Start dbt from one Python step, and stop the numbers only for faults that make them wrong

> **Draft, to be reviewed by Yaw.**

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
| A file is missing, broken or has other columns | Refuses that file, loads the other one, builds the tables. The run fails and an email is sent. | New numbers without that file. The morning page says in red which file is missing and why. |
| A check **before** the figures fails: fares far from the usual, a booking twice or without an airline, a broken list of cities or airlines (18 checks) | Stops. All three figures are held back. The run fails and an email is sent. | The numbers of the last good night. |
| The list of seasons is broken (7 checks) | Holds back only the seasons. The run fails and an email is sent. | New fares and routes, and the seasons of the last good night. |
| A check **after** the figures fails: the figures do not add up to all bookings, a raw row has no place, or far more unusable values than on a normal bad day (13 checks) | The run fails and an email is sent, but the figures are already built. | The new numbers. |
| A check warns: a new city spelling or airline, booking numbers out of order, travel dates outside 1 to 120 days, or a holiday list that ends too soon (5 checks) | Builds everything and sends an email. | The new numbers. |

[Every check and what it holds back](../evidence/phase8/03_what_each_check_stops.txt)

- **Why fares far from the usual stop the night:** one file with every fare 100 times too high would change every average. In my drill this check held it back, and
  Rafiq kept the numbers of the night before ([drill](../evidence/phase4/05_drill_junk_file.txt)).
- **Why a jump in unusable values does not hold the figures back:** each of those values is already left out of the figure it would spoil. The numbers are thinner and not
  wrong, so I would rather show them and tell somebody.
- **Why a new spelling only warns:** that booking still counts in the average and is missing only from the routes. Stopping three tables for one word would cost Rafiq more
  than it saves.

**When a file is too old.** A check looks at the newest row of each consolidator. After 26 hours without a new row it warns, and after 50 hours the
run fails. Files come once a day, so 26 is one day and 50 is two days, each with two hours to spare for a night that ran late. This is the second net. The
first is the file check: once a consolidator sends files with the day in the name, a day without its file fails the same night.

## Alternatives considered

### Alternative A: BashOperator

- **How it would work:** Airflow runs the dbt command like a person would in a terminal.
- **Why it is attractive:** It is the common choice and needs less code.
- **Why rejected:** It only knows whether the command ended well. The email would say that a command failed with exit code 1, and nobody would hear about a
  warning at all, because then the command ends well. [The emails we send now](../evidence/phase3/05_alert_emails.txt) name the check, the consolidator, the day and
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

- **What this buys:** An email somebody can act on, and numbers that do not change while a serious fault is open.
- **What this costs:** 73 lines of Python that GoBird has to own. If dbt changes its results file in a new version, they must follow. Both versions are
  fixed in the image, so that cannot happen by surprise.
- **What it costs the client if I am wrong:**
  - The 13 checks after the figures come too late to hold them back. If one of them finds a real fault, Rafiq can read a wrong number until somebody acts on the email. The
    morning page does not show it.
  - The check for odd fares finds a file that is 10 times too high or too low. A file where every fare is doubled passes, and his average would be wrong.
  - If a consolidator sends yesterday's file again under tonight's name, no email comes the first night, because the newest row is then only about 24 hours old. The email comes
    on the second night. The morning page does show on the first night that this consolidator's newest file is older than the other one.
- **What would make me revisit this:** One morning on which Rafiq used a number that a later check had failed, or files that come every hour. Then 26 hours is too long,
  and only the check for a missing hour is quick enough.

## What this survives

- **Ten times the volume:** yes. The same step built the 10x file in 114 seconds, and its limit is 20 minutes ([10x run](../evidence/phase4/04_normal_and_10x_times.txt)).
- **Hourly files:** the checks yes, the 26 hours no. In my test the email named hour 03 of B in the run for that hour
  ([hourly schedule](../evidence/phase4/08_hourly_schedule.txt)). The 26 and 50 hours must be lowered when files come every hour.
- **A third consolidator:** the step and the emails stay the same. The new file needs its own entry in the age check and its own limit for unusable values. I have not
  tested it.
