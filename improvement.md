# Improvement beyond the brief: the morning page

> **Draft, to be reviewed by Yaw.**

## The problem it solves

Rafiq asked for three numbers every morning and for a warning when something breaks. The numbers are in a database and the warnings go to one inbox. That leaves two gaps:

- **Somebody has to fetch the numbers for him.** They look them up and send them. That is a spreadsheet again.
- **A number does not show that it is not complete.** In my rehearsal, 391 bookings of one day were missing. The average fare was 54,788.84 taka without them and
  54,813.88 with them ([change request](change_request.md)). Nobody notices 25 taka.

## What I built

One page with Rafiq's three tables. Above them, one line for each consolidator says whether a file is missing from the numbers, and why.
[Picture](evidence/phase6/morning_page.jpg), [the same as text](evidence/phase6/02_morning_page.txt).

My first version said "complete" although a day was missing, because a good file that came later hid it. I tested seven situations and changed the rule. Now a
missing file stays on the page until that file, or that day, has arrived.

I thought of two other ways. A summary email every morning is less to run, but it is old as soon as a late file comes in. A full dashboard with filters
would take longer to read, and Rafiq asked for three numbers.

## What it is worth to Rafiq

- He reads his numbers himself, and nobody has to prepare them.
- He sees that a day is missing before he sets a price on the number, and so does everybody else who opens the page.

## What it cost

- **Code:** 107 lines for the page. It only reads, so it cannot change a number.
- **One more service to keep running.** If it stops, the tables and the emails still work.
- **It has no login.** It opens only on the computer that runs it until somebody opens it to the office network. It must not be put on the internet like this.
- **It does not show every problem.** It knows about files that are missing, refused or waiting. A check that fails after the numbers are built comes only by email
  ([ADR-006](decisions/ADR-006-python-starts-dbt.md)).
