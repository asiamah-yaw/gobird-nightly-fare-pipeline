# Post-mortem: B's junk file

> **Draft.** I will rewrite this in my own words before I hand it in.

Night of 9 September 2026. A drill I ran myself on 25 December 2026. Times are UTC. [Run and proof](../evidence/phase4/05_drill_junk_file.txt)

## In short

B sent a web page instead of its bookings. The second try looked like a normal file, but every fare was 100 times too high. Neither reached Rafiq's average.

## Timeline

| Time | What happened |
|---|---|
| 06:40:01 | The night starts. A's file is good. B's file is a web page with "502 Bad Gateway". |
| 06:40:06 | Email: the file is not a booking file. A is loaded and the tables are built without B. |
| 06:40:49 | B sends the file again. Names and columns are right, so all 195 rows are loaded into raw. The fares are in paisa. |
| 06:41:18 | Email: the middle fare of B is 5,155,211 against 53,209 usual. The tables behind it are not built. |
| 06:41:36 | I take the file out with the reason "fares in paisa" and put in B's corrected file. |
| 06:42:24 | The night is green. The figures are the same as if nothing had gone wrong. |

## What Rafiq would have seen

- Until 06:42:24 the 195 bookings of B for this one night were missing. 64,884 bookings instead of 65,079, and an average of 54,798.26 taka instead of 54,834.80.
- He never saw a fare in paisa.

## Root cause

A file can be wrong in two ways. The first is its form, and that was checked before loading from the start. The second is its content: each row is fine on
its own, and only the whole file is impossible. Nothing looked at the whole file.

## Why the pipeline caught it, and nearly did not

I found the gap while I prepared this drill. My first version had no check on the size of the fares, so a file in paisa would have gone straight into the average.
I wrote a test with such a file, saw it fail, and then added the check ([tests before and after](../evidence/phase4/09_tests.txt)).

## What changed

- **Done:** a check compares the middle fare of each day with what that consolidator usually sends. More than 10 times higher or lower stops the tables.
- **Done:** a loaded file can be taken out with one command. Its rows and the reason are kept.
- **Done:** a web page is now called "not a booking file". Before, the email said the layout had changed and sent people to the wrong runbook.
- **Limit that stays:** a file where every fare is doubled passes. Single hours of normal files go down to 0.14 times the usual fare, so a tighter limit would stop good files.
