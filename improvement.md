# Improvement beyond the brief: the morning page

## The problem it solves

Rafiq asked for three numbers every morning and for a warning when something breaks. The numbers are in a database and the warnings go to one inbox. That leaves two gaps:

- **Somebody has to fetch the numbers for him.** They look them up and send them. That is a spreadsheet again.
- **A number does not show that it is not complete.** In my rehearsal, 391 bookings of one day were missing. The average fare was 54,788.84 taka without them and
  54,813.88 with them ([change request](change_request.md)). Nobody notices 25 taka.

## What I built

One page with Rafiq's three tables. Above them, one line for each consolidator says whether a file is missing from the numbers, and why.
[A good morning](evidence/phase6/morning_page.png), [a morning with a missing day](evidence/phase6/morning_page_missing_day.png),
[the same as text](evidence/phase6/02_morning_page.txt).

My first version said "complete" although a day was missing, because a good file that came later hid it. I tested seven situations and changed the rule. Now a
missing file stays on the page until that file, or that day, has arrived.

Later I added a second kind of line. When a check fails, the page says which of the three tables still shows the last good night, and which one must not be used
([seven situations and one more](evidence/phase8/04_repeated_file_and_failed_checks.txt)).

Then I added a third. When nothing was built, or no new file came, for 26 hours, the line is yellow and says since when. While testing it I found a fault: when one
consolidator had a missing file, the page put a red line at the other one too. That is fixed ([both](evidence/phase8/09_short_and_corrected_files.txt)).

I thought of two other ways. A summary email every morning is less to run, but it is old as soon as a late file comes in. A full dashboard with filters
would take longer to read, and Rafiq asked for three numbers.

## What it is worth to Rafiq

- He reads his numbers himself, and nobody has to prepare them.
- He sees that a day is missing before he sets a price on the number, and so does everybody else who opens the page.
- A line under the fare table tells him that the airlines differ no more than chance would make them, so he does not price by the order of the table.

## What it cost

- **Code:** 138 lines for the page. It only reads, so it cannot change a number.
- **One more service to keep running.** If it stops, the tables and the emails still work.
- **One more password.** The page reaches the database with its own login, which can only read the tables it shows. So a fault in the page cannot reach the rest.
- **Nobody has to sign in to see it.** It opens only on the computer that runs it until somebody opens it to the office network. It must not be put on the internet like this.
