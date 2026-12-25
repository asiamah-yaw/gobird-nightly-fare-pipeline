# Incident log

One line for each incident, newest first. Times are UTC on 25 December 2026. These are drills. I started all three myself, in a copy of the pipeline with its own
database, so I knew they were coming. A drill started by someone else has not happened yet. It goes above these when it comes.

| | Changed layout | Killed run | Junk file |
|---|---|---|---|
| Night | 11 September | 10 September | 9 September |
| What failed | A renamed `total_fare` and added a column | The scheduler was killed while the bookings table was being written | B sent a web page, then a file with every fare in paisa |
| When it started | 06:49:28 | 06:43:28 | 06:40:01, and again 06:40:49 |
| When I knew, by email | 06:49:35 | 06:45:22 | 06:40:06, and again 06:41:18 |
| What Rafiq would have seen | B's bookings of that night, and none of A's. 65,611 instead of 65,753. | The night before, complete. 65,079 bookings. | First the night without B: 64,884 instead of 65,079. The paisa fares never reached him. |
| What I did | Asked for the file in the agreed layout, ran the night again | Started the scheduler. The run finished by itself. | Took the paisa file out, put the corrected one in, ran the night again |
| Fixed | 06:51:26 | 06:46:35 | 06:42:24 |
| Bookings lost or counted twice | 0 | 0 | 0 |
| Proof | [run and proof](evidence/phase4/07_drill_changed_layout.txt) | [run and proof](evidence/phase4/06_drill_killed_run.txt) | [run and proof](evidence/phase4/05_drill_junk_file.txt) |
| What we learned | [post-mortem](postmortems/changed_layout.md) | [post-mortem](postmortems/killed_run.md) | [post-mortem](postmortems/junk_file.md) |

The proof is the same each time. I loaded the same nights into an empty database with only the good files, and compared the bookings and all three of Rafiq's
tables. They were equal.
