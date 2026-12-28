# Runbook: a consolidator changed its file layout

Use this when an email has the subject `FAILED: land_consolidator_a` or `FAILED: land_consolidator_b`, and the first line under
"What broke" says **the column layout changed**. The same line names the columns that are missing and the ones we do not know.

## What Rafiq sees right now

His numbers are right, but the bookings of this one file are missing. No row of the file was loaded. The other consolidator is up to date.
Tell him that before he opens his numbers.

## Get the bookings in

You type every command in a terminal in the project folder. Change the date in the example to the date in the file name of the email.

1. Copy the first line of the email. It says exactly what changed.
2. Call the consolidator and read it to them. The layout is in the contract, so ask for the file again in the agreed layout, under the same name.
3. Do not edit the file yourself. A column with a new name can also have a new meaning, for example a total without tax.
4. Put the new file in the `data` folder, over the old one.
5. Run that night again:

   ```
   docker compose exec airflow-scheduler airflow backfill create --dag-id nightly_fares --from-date 2026-09-11T00:00:00+06:00 --to-date 2026-09-11T23:59:00+06:00 --reprocess-behavior completed
   ```

   If it answers `AlreadyRunningBackfill`, an earlier backfill is not closed yet. Wait a minute and type it again.

If the consolidator says the new layout stays, this is no longer a job for 6 a.m. Every night will be refused until the pipeline knows the new
layout. Tell Rafiq, and give the email to the person who looks after the pipeline. The columns are listed in `dags/gobird/consolidators.py`
and renamed in `dbt/models/staging/`. A new column also has to be added to the raw table once, with `ALTER TABLE raw.consolidator_a ADD COLUMN ...`.

## Is it fixed?

1. Open Airflow at http://localhost:8080 (or the port in your `.env`), then `nightly_fares`. The run of that night is green after about a minute.
2. Run this. It works in PowerShell and in bash:

   ```
   cat runbooks/check_night.sql | docker compose exec -T postgres sh -c 'psql -U $POSTGRES_USER -d gobird'
   ```

   The night says `ok` for both consolidators, and `rows_lost` is 0.

Then tell Rafiq the numbers are complete, and write it in [the incident log](../incident_log.md).
