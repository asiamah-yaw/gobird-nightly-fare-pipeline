# Runbook: a junk file

Use this when an email from the pipeline says one of these:

| Subject of the email | First line under "What broke" | Go to |
|---|---|---|
| `FAILED: land_consolidator_a` or `_b` | this is not a booking file, not a readable text file, the file is empty, the file may be cut off | Case 1 |
| `FAILED: land_consolidator_a` or `_b` | the file did not arrive, or no file for hour ... | Case 1 |
| `FAILED: land_consolidator_a` or `_b` | this is the same file as ... | Case 1 |
| `Warning: check the data` | `WARN test days_are_not_cut_short` | Case 1 |
| `FAILED: check_freshness` or `Warning: check the data` | `STALE SOURCE raw.consolidator_a` or `_b` | Case 1 |
| `FAILED: build_tables` | `FAIL test fares_are_in_the_usual_range` | Case 2 |
| `FAILED: build_tables` | `FAIL test quarantine_has_not_jumped` | Case 3 |

If it says "the column layout changed", use [changed_layout.md](changed_layout.md).

## What Rafiq sees right now

- **Case 1:** his numbers are right, but the bookings of this one file are missing. The other consolidator is up to date.
- **Case 2 and 3:** his numbers are those of the last good night, for both consolidators. The bad values are not in them.

The morning page says the same in red. Tell him which of the two it is before he opens his numbers.

You type every command in a terminal in the project folder. Change the date in the examples to the date in the file name of the email.

## Case 1: the file was refused or is missing

1. Look at the file in the `data` folder. Open it in Notepad. Junk is usually a web page, an empty file or half a file.
   If the email says it is the same file as another one, the file is fine but old, and tonight's bookings are not in it.
   If the email says `days_are_not_cut_short`, the file loaded but most of the day is missing. It shows how many rows came and how many are usual. Ask the consolidator whether it
   was a quiet day. If it was, you are done.
2. Ask the consolidator to send that day again, under the same file name. If you do not know whom to call, ask Rafiq.
3. Put the new file in the `data` folder, over the bad one.
4. Run that night again:

   ```
   docker compose exec airflow-scheduler airflow backfill create --dag-id nightly_fares --from-date 2026-09-09T00:00:00+06:00 --to-date 2026-09-09T23:59:00+06:00 --reprocess-behavior completed
   ```

   If it answers `AlreadyRunningBackfill`, an earlier backfill is not closed yet. Wait a minute and type it again.

5. Go to "Is it fixed?".

## Case 2: the file loaded, but its fares cannot be right

The email shows `middle_fare` and `usual_fare`. About 100 times too high is paisa. About 100 times too low is dollars.

1. Take the file out. Its rows stay in the raw table, but nothing counts them:

   ```
   docker compose exec -w /opt/airflow/dags airflow-scheduler python -m gobird.landing --take-out fares_consolidator_b_2026-09-09.csv --reason "fares in paisa"
   ```

   It answers "is taken out" and the number of rows. If it says the file is not loaded, check the name.
2. Ask the consolidator for a corrected file with the same name, and put it in the `data` folder over the bad one.
   If it cannot come today, delete nothing. Go on with step 3. That night stays red until the file comes, and the other nights work.
3. Run that night again:

   ```
   docker compose exec airflow-scheduler airflow backfill create --dag-id nightly_fares --from-date 2026-09-09T00:00:00+06:00 --to-date 2026-09-09T23:59:00+06:00 --reprocess-behavior completed
   ```

   If it answers `AlreadyRunningBackfill`, an earlier backfill is not closed yet. Wait a minute and type it again.

## Case 3: the file loaded, but far too many values cannot be used

The email shows how many rows of that day have a value we cannot use. Usually the consolidator writes a date, a city or an amount in a new way.

1. See what was sent:

   ```
   echo "select reason, value_sent, count(*) from mart.quarantine where left_out_of <> 'nothing' and source_file = 'fares_consolidator_b_2026-09-13.csv' group by 1, 2 order by 3 desc limit 10" | docker compose exec -T postgres sh -c 'psql -U $POSTGRES_USER -d gobird'
   ```

2. Ask the consolidator for the file in the usual form, under the same name. Put it in the `data` folder over the bad one.
3. Run that night again, as in step 3 of case 2. You do not have to take anything out: the new file replaces the old one.
4. If the file cannot come today, take it out as in step 1 of case 2. Then start a run without it:

   ```
   docker compose exec airflow-scheduler airflow dags trigger nightly_fares
   ```

   This run may end red, because the file is still missing. The numbers are new again.

## Is it fixed?

1. Open Airflow at http://localhost:8080 (or the port in your `.env`), then `nightly_fares`. The run of that night is green after about a minute.
2. No new email with FAILED came to Mailpit at http://localhost:8025.
3. Run this. It works in PowerShell and in bash:

   ```
   cat runbooks/check_night.sql | docker compose exec -T postgres sh -c 'psql -U $POSTGRES_USER -d gobird'
   ```

   The night says `ok` for both consolidators, and `rows_lost` is 0. `rows_used` is close to the night before.

Then tell Rafiq the numbers are complete, and write it in [the incident log](../incident_log.md).

If a step here does not do what it says, stop. Rafiq's numbers are still those of the last good night, so nothing gets worse by waiting.
