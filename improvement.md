# One improvement: the morning page

> **Draft.** I will rewrite this in my own words before I hand it in.

**What it is.** One page with Rafiq's three tables. Above them, one line for each consolidator says whether a file is missing from the numbers.
[Picture](evidence/phase6/morning_page.jpg), [the same as text](evidence/phase6/02_morning_page.txt).

**The brief did not ask for it.** It asks for three tables in a database and for emails when something breaks.

## What it is worth

- **Rafiq reads his numbers himself.** Without the page, somebody has to look them up in the database and send them. That is a spreadsheet again.
- **He sees when a number is not complete.** In my rehearsal, 391 bookings of one day were missing. The average fare was 54,788.84 taka without them and 54,813.88 with
  them. Nobody notices 25 taka. The number looked fine, and only a message could say that a day was missing. The email goes to one inbox, and the page tells everybody
  who reads the number. [Change request](change_request.md)

## What went wrong while I built it

My first version said "complete" although a day was missing, because a good file that came later hid it. I tested seven situations and changed the rule. Now a
missing file stays on the page until that file, or that day, has arrived.

## What speaks against it

- It is one more service to keep running. If it stops, the tables and the emails still work.
- It has no login. On GoBird's own network that is fine. It must not be put on the internet like this.

## What I thought of instead

- **A summary email every morning.** It is less to run. But an email is old when a file comes in late, and the page is not.
- **A full dashboard with filters.** Rafiq asked for three numbers. More would take longer to read.
