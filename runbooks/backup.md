# Runbook: save the database and put it back

The files in `data` can be loaded again. Three things live only in the database: older versions of a file that was replaced, the landing log with every
refused file, and the names an airline had before. Save it once a week, and before you change or remove anything in Docker.

You type every command in a terminal in the project folder. They work in PowerShell and in bash.

## Save it

```
docker compose exec -T postgres sh -c 'pg_dump -U $POSTGRES_USER -Fc -f /tmp/gobird.dump gobird'
docker compose cp postgres:/tmp/gobird.dump gobird.dump
```

Then move `gobird.dump` to another computer or disk. It holds every booking, so treat it like the files themselves. Git ignores it.

## Put it back

This replaces everything in the `gobird` database. Do it when the database is lost or damaged, and never while a night is running.

1. Put `gobird.dump` in the project folder. Stop everything and start only the database:

   ```
   docker compose stop
   docker compose up -d --wait postgres
   ```

2. Put the saved copy back:

   ```
   docker compose cp gobird.dump postgres:/tmp/gobird.dump
   docker compose exec -T postgres sh -c 'pg_restore -U $POSTGRES_USER --clean --if-exists --no-privileges -d gobird /tmp/gobird.dump'
   ```

3. Start the pipeline again with `docker compose up -d`. Then run every night since the copy was made, as in case 1 of [junk_file.md](junk_file.md).

## Is it fixed?

```
cat runbooks/check_night.sql | docker compose exec -T postgres sh -c 'psql -U $POSTGRES_USER -d gobird'
```

Every night says `ok` for both consolidators, and `rows_lost` is 0.

I tried this on purpose: [saved, damaged or lost, and put back](../evidence/phase8/10_backup_and_restore.txt).

## Going back to an earlier version of the code

Check out the earlier commit, run `docker compose up -d --build`, and start one run with a full rebuild ([README](../README.md#the-nightly-run)).
The raw rows stay, so nothing has to be sent again.
