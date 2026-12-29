# GoBird nightly fare pipeline

Every night this pipeline takes the booking files of two fare consolidators and gives Rafiq three
numbers each morning: average fare by airline, the most popular routes, and fares by season.

## In short

| | |
|---|---|
| Main finding | A writes some dates day first and some month first, in the same column. Read the wrong way, 2,461 rows land in the wrong month without an error. [Data findings](data_findings.md) |
| Main numbers | 63,677 bookings, average fare 54,757 taka. On the Eid holidays fares are 77 to 78 percent above ordinary days. [The three tables](evidence/phase3/02_three_figures.txt) |
| What I decided against | Cleaning the files before loading them. What a script drops cannot be shown later. [Memo to the contractor](etl_vs_elt_memo.md) |
| Does it hold? | In my own rehearsals, yes. A clean clone runs by itself and gives the same figures, all 47 tests pass, three nights run twice gave the same figures, and three broken nights were noticed and repaired. [Clean clone](evidence/phase8/01_clean_clone.txt), [tests](evidence/phase8/08_tests.txt), [the same on Linux](evidence/phase8/05_linux.txt), [change request](change_request.md), [incident log](incident_log.md) |

## How a number is made

```mermaid
flowchart LR
    A[File of consolidator A] --> C{Can this file<br/>be loaded?}
    B[File of consolidator B] --> C
    C -- no --> M[Email that names the file<br/>and the runbook]
    C -- yes --> R[(raw<br/>every line as sent)]
    R --> S[staging<br/>one shape, clean values]
    S --> F[(fct_bookings<br/>one row for each booking)]
    S --> Q[(quarantine<br/>values we could not use, and why)]
    F --> K1[Average fare by airline]
    F --> K2[Popular routes]
    F --> K3[Fares by season]
    K1 & K2 & K3 --> P[Morning page]
    F -- a check fails --> M
```

Airflow starts each step at 02:00 in Dhaka, and dbt does everything after raw, in SQL. The [lineage page](evidence/phase6/01_lineage.txt) shows the same
way with every table ([picture](evidence/phase6/lineage.png)).

## Status

| Phase | What it adds | State |
|---|---|---|
| 0 | The stack runs, and Airflow and dbt both reach the database | done, [results](evidence/phase0/01_stack_and_logins.txt) |
| 1 | Both files landed unchanged, and the data findings | done, [tests](evidence/phase1/13_landing_tests.txt), [landing](evidence/phase1/14_landing_twice.txt), [findings](data_findings.md) |
| 2 | One shared shape, tests and quarantine | done, [build](evidence/phase2/07_dbt_build.txt), [tests](evidence/phase2/08_all_tests.txt), [quarantine](evidence/phase2/02_quarantine.txt) |
| 3 | The three numbers, the nightly schedule and alerts | done, [numbers](evidence/phase3/02_three_figures.txt), [nightly run](evidence/phase3/08_nightly_run.txt), [one of each alert email](evidence/phase8/06_one_of_each_alert.txt) ([inbox](evidence/phase8/06_inbox.png)), [tests](evidence/phase3/06_all_tests.txt) |
| 4 | Rehearsal of hourly files, a 10x file, a backfill and three incident drills | done, [change request](change_request.md), [incident log](incident_log.md), [tests](evidence/phase4/09_tests.txt) |
| 5 | The real change request | waiting for its files. [The rehearsal](change_request.md) shows the steps and the result with files I made |
| 6 | Lineage pages, decision records and the morning page | done, [lineage](evidence/phase6/01_lineage.txt), [morning page](evidence/phase6/02_morning_page.txt), [decisions](#decisions) |
| 7 | Unannounced drills, started by someone else, and a review of a colleague's post-mortem | waiting. [My own three drills](incident_log.md) are done |
| 8 | Client memo, one improvement and a run from a clean clone, on Windows and on Linux | done, [memo to Rafiq](client_memo.md), [improvement](improvement.md), [clean clone](evidence/phase8/01_clean_clone.txt) |

## What you need

| Tool | Version used here |
|---|---|
| Docker Desktop | engine 29.10.1, Compose 5.8.1 |
| Python, to make the secrets, repeat the saved queries and scan for secrets | 3.15.2 |
| Free disk space | about 5 GB for the images |

These come with the images, so there is nothing to install: Airflow 3.3.2 on Python 3.12, dbt-core 1.11.15,
dbt-postgres 1.11.0, PostgreSQL 16 and Mailpit 1.31.3.

Tested on Windows 11 and on Linux (Ubuntu). A fresh clone on Linux gave exactly the same numbers ([result](evidence/phase8/05_linux.txt)).
macOS has not been tested.

## Set up, once

1. Make your own `.env`. Git ignores it. Never commit it.

   Windows PowerShell:

   ```powershell
   Copy-Item .env.example .env
   ```

   Linux or macOS. On Linux the second line keeps the files Airflow writes in your name:

   ```bash
   cp .env.example .env
   sed -i "s/^AIRFLOW_UID=.*/AIRFLOW_UID=$(id -u)/" .env
   ```

2. Open `.env` and fill in every blank. In `POSTGRES_USER`, `POSTGRES_PASSWORD` and `PAGE_DB_PASSWORD` use only letters, digits,
   `-` and `_`. They go inside a connection address, where a symbol such as `@` sends Airflow to the wrong
   server. Set the first two before the first start, because the database keeps the login it was created with. If `airflow-init` stops with an error, look here first.

   This makes a value for `AIRFLOW_JWT_SECRET` or `AIRFLOW_API_SECRET_KEY`. Run it once for each:

   ```
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

   This makes `AIRFLOW_FERNET_KEY`:

   ```
   python -c "import base64, os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())"
   ```

3. If another program already uses port 5432, 8080, 8025, 8090 or 8501, change `POSTGRES_PORT`, `AIRFLOW_PORT`,
   `MAILPIT_UI_PORT`, `DOCS_PORT` or `MORNING_PAGE_PORT` in `.env`.

## Start and check

```
docker compose up -d
docker compose ps
```

The first start also builds the images, which downloads more than 600 MB. Every service should then run. The page services and the
watchdog have no health check, and all others should show `healthy`. On Windows, this does the same, waits for you and says so if a service crashes:

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

Check that Airflow and dbt both reach the database:

```
docker compose exec airflow-scheduler airflow db check
docker compose exec airflow-scheduler dbt debug --project-dir /opt/airflow/dbt
```

| Page | Address with the default ports |
|---|---|
| Airflow, with the admin login from `.env` | http://localhost:8080 |
| Mailpit, where every alert email arrives | http://localhost:8025 |
| Morning page: Rafiq's three tables, and whether a file is missing or a check has failed | http://localhost:8501 |
| Lineage: what every table and column means, and where it comes from | http://localhost:8090 |

All of them open only on the computer that runs the stack. To let Rafiq and the analyst open the morning page and the lineage page from
their own computers, set `PAGES_ADDRESS=0.0.0.0` in `.env` and run `docker compose up -d` again. Airflow, Mailpit and the database stay closed.

The last two are filled by the first nightly run. On the lineage page, open a table and press the round button at the bottom right to see its way back to the files.

Stop with `docker compose stop`. Adding `-v` to `docker compose down` deletes the warehouse.

## The nightly run

`nightly_fares` switches itself on. It runs at 02:00 in Dhaka for the day that just ended: it loads both files, checks that new
rows arrived, cleans everything and builds the tables. To run it now, for yesterday's files:

```
docker compose exec airflow-scheduler airflow dags trigger nightly_fares
```

| Table | What Rafiq gets |
|---|---|
| `mart.average_fare_by_airline` | Average fare of a booking for each airline, together and for each consolidator |
| `mart.popular_routes` | Routes from the most to the least booked |
| `mart.fares_by_season` | Fares in the Eid and winter weeks against ordinary days, by the day of travel |

A normal run works out only new, changed and unsettled bookings again. Once a week, on Saturday at 02:00 for Friday's files, it works out every booking. Do that by
hand after changing a rule, a spelling or a column:

```
docker compose exec airflow-scheduler airflow dags trigger nightly_fares --conf '{"full_rebuild": true}'
```

In Windows PowerShell 5.1, write the last part as `'{\"full_rebuild\": true}'`.

An email goes to Mailpit when a step fails, when a data check fails or warns, and when a file has brought no new rows for
26 hours. After 50 hours the run fails as well. Each email says what broke and where to look first.
One bad file does not stop the other, but the run is marked as failed. An old file under a new name counts as a bad file.

When the government announces the next Eid, add it to `dbt/seeds/seasons.csv` and move `season_list_complete_until` in
`dbt/dbt_project.yml`. A check warns when people book trips after that day.

## When something goes wrong

Each email names the runbook to follow. Someone who has never seen the code can use them:

| Runbook | For |
|---|---|
| [junk_file.md](runbooks/junk_file.md) | A file that is broken, missing, an old one again, or has impossible fares or many unusable values |
| [killed_run.md](runbooks/killed_run.md) | A run that died halfway, or a scheduler that is down |
| [changed_layout.md](runbooks/changed_layout.md) | A file with other columns than agreed |
| [backup.md](runbooks/backup.md) | Saving the database, and putting it back when it is lost |

To run one night again, use Airflow's backfill. This is safe, because the same file is never loaded twice. The time zone in the dates matters:

```
docker compose exec airflow-scheduler airflow backfill create --dag-id nightly_fares --from-date 2026-09-07T00:00:00+06:00 --to-date 2026-09-07T23:59:00+06:00 --reprocess-behavior completed
```

If it answers `AlreadyRunningBackfill`, an earlier backfill is not closed yet: wait a minute and type it again.
For more than one night, add `--max-active-runs 1`. Without it Airflow starts up to 10 nights at once ([why one](decisions/ADR-003-safe-to-run-again.md)).

To see whether each night is complete:

```
cat runbooks/check_night.sql | docker compose exec -T postgres sh -c 'psql -U $POSTGRES_USER -d gobird'
```

To take out a file that was loaded by mistake, see case 2 in [junk_file.md](runbooks/junk_file.md).

## Load the files by hand

This loads every file in `data/` that belongs to one date, exactly as it arrived. A file without a date in its name
belongs to every run. Running it again adds nothing, because the content is already there:

```
docker compose exec -w /opt/airflow/dags airflow-scheduler python -m gobird.landing --date 2026-09-05
```

A file name may be plain (`fares_consolidator_a.csv`), or end in a date (`_2026-09-06`) or a date and hour
(`_2026-09-06T14`). Any other name, an empty file or a changed layout is refused, and the reason is written to
`raw.landing_log`. The good files still load.

Clean the rows, count the bookings and run every data check. Do this only when no run is busy in Airflow, because both would write the same tables:

```
docker compose exec airflow-scheduler dbt build --project-dir /opt/airflow/dbt
```

| Table | What it holds |
|---|---|
| `mart.fct_bookings` | One row for each booking, with the file and line it came from. It is new before its checks have run, so look at the morning page first: when a check failed, these rows may be wrong |
| `mart.quarantine` | Every value we could not use, the reason, and the figure it is left out of |

A booking with an unusable fare stays a booking. It is only left out of the average.
[This example](evidence/phase2/04_trail_of_one_booking.txt) follows one from the raw line to the count.

If a consolidator writes a city in a new way, a check warns. Add the spelling to `dbt/seeds/city_spellings.csv`.

GitHub runs every test after each push, on a stack it builds from nothing ([workflow](.github/workflows/tests.yml)). The tests use their own databases and remove them
afterwards. Some send bad files through dbt to prove that the checks fail when they should. Run them yourself with:

```
docker compose exec airflow-scheduler python -m unittest discover -s /opt/airflow/tests
```

## Decisions

| Record | The decision |
|---|---|
| [ADR-001](decisions/ADR-001-layers.md) | Keep every file as it came, and clean it in SQL inside the database |
| [ADR-002](decisions/ADR-002-one-shape-and-what-we-count.md) | Give both files one shape, and count each booking once |
| [ADR-003](decisions/ADR-003-safe-to-run-again.md) | Load each file's content once, keep one row per booking, and run one night at a time |
| [ADR-004](decisions/ADR-004-what-a-normal-night-reads-again.md) | Work out again only the bookings that arrived in the last 3 days |
| [ADR-005](decisions/ADR-005-dates-with-two-readings.md) | Fill in a date only when exactly one reading is possible |
| [ADR-006](decisions/ADR-006-python-starts-dbt.md) | Start dbt from one Python step, and stop the numbers only for faults that make them wrong |

The [memo to the contractor](etl_vs_elt_memo.md) answers the plan to clean the files before loading them.

## Data findings

[data_findings.md](data_findings.md) lists every fault in both files, with its effect on Rafiq's numbers.
The most dangerous one: file A mixes day-first and month-first dates, and guessing puts 2,461 rows in the wrong month
([result](evidence/phase1/04_two_way_dates.txt)).
These run the queries again and say for each whether the result is still the same as the saved one. They are for the first two files, so run them before
other nights are loaded. The first set takes about five minutes:

```
python evidence/run_queries.py phase1
python evidence/run_queries.py phase2
python evidence/run_queries.py phase3
```

## Known limits

The login of the pages is for Rafiq to decide. The others are mine. I look at all of them again before the pages are opened to the office, and when files start to come every hour.

- The morning page and the lineage page have no login. Once `PAGES_ADDRESS` opens them, everyone on the network can read them. Nobody can change
  anything there. The morning page has its own database login, which can only read the tables it shows ([tried out](evidence/phase8/11_page_login.txt)). Everything else uses one login that may do anything.
- Every email goes to Mailpit, an inbox on this computer. Nobody is called at night. For real mail, change `AIRFLOW_CONN_SMTP_DEFAULT` in `docker-compose.yml` to the
  company's mail server and set `ALERT_TO` to the person on duty.
- A watchdog sends an email when the Airflow scheduler is down. When the whole computer or Docker is off, no email can be sent.
  If no new run shows in Airflow in the morning, look there first.
- Ten checks look at a finished table. When one of them fails, the morning page says in red not to use that table, but the table in the database is already new
  ([which ones](decisions/ADR-006-python-starts-dbt.md)). `test_failures.figure_status` says for each table whether it is good, held back or not to be used.
- The check for impossible fares finds a file that is 10 times too high or too low. A file where every fare is doubled passes.
- A file that is cut off after a whole line looks fine. A warning comes only when a day has less than a quarter of the usual bookings.
- The first two files never change. So 26 hours after the first load, the check for new rows starts to warn. That is correct.

## Check for secrets before a commit

```
python tests/scan_secrets.py
```

It compares the staged files with the real values in `.env` and prints file names only.

## Use of AI

I used AI to assist me with coding, documentation, testing, and improving my reasoning. I made the major project decisions and take responsibility for the final work.
