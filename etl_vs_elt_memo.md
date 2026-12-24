# Should the files be cleaned before they are loaded?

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
