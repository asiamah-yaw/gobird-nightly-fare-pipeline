# Should the files be cleaned before they are loaded?

**No.** Load every file as it came, and clean it inside the database. What a script drops before loading cannot be shown to Rafiq later. Version 1 is my first answer
to you, and version 2 is what I learned from building it.

## Version 1, 24 December 2026, written before the data findings and the dbt models

I think the files should not be cleaned before they go into the database, because the raw file should be stored exactly as it arrived, and the cleaning should then be done in SQL inside the database. That gives Rafiq's analyst cleaning rules she can read, and it lets us change a rule and rerun it against the original data without asking a consolidator to resend anything. Cleaning first means the only copy of the original is the file on disk. If a rule turns out to be wrong, there is nothing to rebuild from. The only checks I would run before loading are the ones that decide whether the file can be loaded at all, such as whether it is empty or has the expected columns.

I think rows that fail should not be deleted, because a failed row is still a booking, and Rafiq counts a booking as one row in a consolidator file. A fare of "BDT --" means the fare is unknown, not that the booking did not happen. Deleting the row would remove it from the routes count and make the total row count disagree with the file, with nothing to explain the gap. I would keep the row, set the parsed fare to null, mark why it failed, and leave it out of the average fare only. Rows that cannot be used at all would go to a quarantine table where they can be counted and inspected, and a test would fail loudly if their number jumps.

I am not sure about:

* What "BDT --" means in practice. It could be a fare not yet quoted, a cancelled booking or a consolidator placeholder, and the right treatment differs for each.
* How many rows fail and which faults are common. I have not seen the data, so I cannot say whether quarantine will hold ten rows or ten thousand.
* Which odd-looking values are real. A very high fare in an Eid week may be correct, so a rule that flags it as wrong would be a mistake.
* Whether FlyAsia's backwards dates are day-first or month-first in every row, and whether duplicate rows are repeats of one booking or separate bookings.
* Whether quarantining is right for every kind of failure, or whether some should stay in the marts with a flag.

If Rafiq asks a month later what happened to that booking, under the contractor's plan I could only say it was deleted before it reached the database, and that I cannot show what it contained unless someone kept the original file. Under my plan I could show him the raw row with its file name and line, the reason the fare could not be read, that it was counted in the routes table, and that it was left out of the average fare.

## Version 2, 25 December 2026, written after building it

Version 1 above stays as I sent it.

My answer is the same: keep every file as it came, and clean it inside the database. But I had three things wrong or half right, and the results below show it.

**What the contractor proposes.** Clean the files with a script, drop the rows that fail, and load only what is left.

**What that would do to Rafiq's four wishes:**

| What Rafiq wants | With the contractor's plan | With what we built |
|---|---|---|
| His three numbers every morning | He gets them. This part works in both plans. | He gets them, from both consolidators together. |
| Someone can show where a number comes from | Only as far as the cleaned rows. What was dropped cannot be shown. | From the figure to the file and the line in it. [One booking, step by step](evidence/phase2/04_trail_of_one_booking.txt) |
| He hears about junk from the system | A row that fails is dropped without a word. | An email says which file, what is wrong and what to do. [Three drills](incident_log.md) |
| The same files always give the same numbers | Only if the script never changes. After a change the old rows are gone. | I ran three nights a second time and nothing changed. [Change request](change_request.md) |

**What I had wrong or did not know in version 1:**

1. *I wrote that I would only check before loading whether a file can be loaded at all.* That is not enough. In a drill, a file had the right columns and every fare
   100 times too high. Each row looked fine. Now a second check looks at the whole file after loading and before the numbers are made.
   [Junk file drill](evidence/phase4/05_drill_junk_file.txt)
2. *I expected rows to fail and be set aside.* Not one row fails as a whole. What fails is one value in a row: a fare, a city or a date. So I set aside values and not
   bookings, and each one says which number it is left out of. [Quarantine](evidence/phase2/02_quarantine.txt)
3. *I worried most about values we cannot read.* The dangerous ones are those we can read in two ways. 2,461 rows would have gone into the wrong month without any error.
   A cleaning script would have done that to them before loading, and nobody could have seen it later. [Dates](evidence/phase1/04_two_way_dates.txt)

**Where the contractor is right.** For two small files their plan is less work, and less is stored. If Rafiq never asked why a number is what it is, I would take it. He does ask,
and it is his second wish.

**What our plan costs.** We keep every file for ever. With ten times the bookings that is less than 1 GB today ([10x run](evidence/phase4/04_normal_and_10x_times.txt)). Someone at GoBird must decide one day how long to
keep it.
