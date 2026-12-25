# Post-mortem: A changed its layout

> **Draft.** I will rewrite this in my own words before I hand it in.

Night of 11 September 2026. A drill I ran myself on 25 December 2026. Times are UTC. [Run and proof](../evidence/phase4/07_drill_changed_layout.txt)

## In short

A renamed the column with the total fare and added a new column, without telling anyone. The file was refused before any row was loaded.

## Timeline

| Time | What happened |
|---|---|
| 06:49:28 | The night starts. B's file is good. A's file has `amount_due` instead of `total_fare`, and a new column `loyalty_tier`. |
| 06:49:35 | Email: the layout changed. It names the missing column and both new ones. |
| 06:50:27 | The run ends red. The tables are built with B and without A. |
| 06:50:28 | A sends the file in the agreed layout. |
| 06:51:26 | The night is green. The figures are the same as if nothing had gone wrong. |

## What Rafiq would have seen

Until 06:51:26 the 142 bookings of A for this one night were missing: 65,611 bookings instead of 65,753, and an average of 54,868.66 taka instead of 54,873.47. The
difference is small, so he would not have noticed it himself. The email is what tells him.

## Root cause

The layout is in the contract, but nobody at A checks a file against it before sending. We only see a change when the file is here.

## Why the pipeline caught it

It compares the first line of each file with the agreed columns, in the agreed order, before it loads anything. A loader that goes by position would have put wrong
values into the wrong columns without an error.

## What changed

- **Done:** the email names the runbook for a changed layout.
- **Done:** the junk file and the changed layout now have different messages, so the person on call starts in the right place.
- **Proposed:** GoBird asks both consolidators for a sample file two weeks before any change. We can try a sample in a copy of the pipeline without
  touching Rafiq's numbers.
