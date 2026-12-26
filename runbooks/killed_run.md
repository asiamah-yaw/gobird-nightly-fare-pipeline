# Runbook: a run that died halfway

Use this when an email from the pipeline has one of these subjects:

| Subject of the email | What happened |
|---|---|
| `DOWN: the scheduler does not answer` | The program that starts every step has stopped. Nothing runs until you start it. |
| `The scheduler is back` | It runs again. Go to "Is it fixed?". |
| `Interrupted, trying again: ...` | One step was cut off. It starts again by itself after a minute. Go to "Is it fixed?". |

If there is no email at all and Airflow does not open, the whole computer or Docker was off. Start Docker Desktop, then do the same as for DOWN.

## What Rafiq sees right now

His numbers are those of the last good night. A table is replaced only when the new one is complete, so he never sees half a night.

## Start it again

You type every command in a terminal in the project folder.

1. See what is down:

   ```
   docker compose ps -a
   ```

2. Start what is missing. What already runs is left alone:

   ```
   docker compose up -d
   ```

3. Wait two minutes. Do not start the night again by hand. The run that was cut off carries on by itself, and a step that is done is not done twice.
4. If `airflow-scheduler` keeps stopping, read its last lines. A full disk or no memory shows here:

   ```
   docker compose logs --tail 50 airflow-scheduler
   ```

## Is it fixed?

1. Open Airflow at http://localhost:8080 (or the port in your `.env`), then `nightly_fares`. The run that was cut off is green.
2. If it is red, run that night again. Change the date to the night you need:

   ```
   docker compose exec airflow-scheduler airflow backfill create --dag-id nightly_fares --from-date 2026-09-10T00:00:00+06:00 --to-date 2026-09-10T23:59:00+06:00 --reprocess-behavior completed
   ```

   This is safe. The same file is never loaded twice. If it answers `AlreadyRunningBackfill`, an earlier backfill is not closed yet. Wait a minute and type it again.
3. Run this. It works in PowerShell and in bash:

   ```
   cat runbooks/check_night.sql | docker compose exec -T postgres sh -c 'psql -U $POSTGRES_USER -d gobird'
   ```

   The night says `ok` for both consolidators, and `rows_lost` is 0.

Then write it in [the incident log](../incident_log.md).
