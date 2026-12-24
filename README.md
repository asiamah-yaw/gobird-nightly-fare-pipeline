# GoBird Travel: lab stack (Airflow 3 + dbt + PostgreSQL 16 + Mailpit)

This folder is the plumbing so you can spend your hours on the pipeline.

| Service | What it is | Where |
|---|---|---|
| `postgres` | PostgreSQL 16. Database `airflow` (Airflow metadata, ignore it) and database `gobird` (your warehouse, with empty `raw`, `staging`, `mart` schemas) | `localhost:${POSTGRES_PORT}` |
| `airflow-apiserver` | Airflow 3.3.2 UI and REST API | http://localhost:8080 |
| `airflow-scheduler`, `airflow-dag-processor`, `airflow-triggerer` | The rest of Airflow 3 (LocalExecutor, so no worker or Redis) | - |
| `mailpit` | Local mail catcher: every alert the pipeline sends lands here, nothing leaves your machine | http://localhost:8025 |
| `airflow-init` | Runs once: migrates the metadata DB and creates your admin user | - |

## What's in the folder

- `docker-compose.yml`: the stack. It holds no passwords; everything secret comes from `.env`.
- `Dockerfile`: `apache/airflow:3.3.2-python3.12` plus dbt-core 1.11.15 and dbt-postgres 1.11.0 in a **separate virtualenv**, `/opt/dbt-venv`.
- `.env.example`: copy to `.env` and fill in.
- `init-db.sql`: creates the `airflow` database and the `raw`, `staging`, `mart` schemas in `gobird`.
- `data/`: the two consolidator files. Don't edit them.

## One-time setup

```bash
cp .env.example .env        # fill in every blank value; never commit .env
```

Generate the three secrets `.env` asks for (any machine with Python):

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"   # JWT secret, API secret key
python -c "import base64, os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())"   # Fernet key
```

On Linux, also run `echo "AIRFLOW_UID=$(id -u)" >> .env` so files Airflow writes are yours.

Then build and initialise, once:

```bash
docker compose build              # a few minutes the first time
docker compose up airflow-init    # wait for "init complete", exit code 0
```

## Normal start-up

```bash
docker compose up -d
docker compose ps                 # wait until every service shows (healthy)
```

Airflow is slow to start: allow two to five minutes on a laptop before every
service reports healthy. Log in at http://localhost:8080 with the admin user
and password from `.env`. Open http://localhost:8025 to see alert emails.

Stop with `docker compose down`. `docker compose down -v` also deletes the
database volume: you'll lose the warehouse and must run `airflow-init` again.

## Where your work goes

Create these folders next to `docker-compose.yml` (they are mounted into Airflow):

- `dags/`: your DAG files -> `/opt/airflow/dags`
- `dbt/`: your dbt project **and** `profiles.yml` -> `/opt/airflow/dbt` (`DBT_PROFILES_DIR` points here)
- `data/` -> `/opt/airflow/data` (drop new consolidator files here)
- `logs/`, `plugins/`: Airflow's own

## Calling dbt from Airflow

dbt lives in its own virtualenv so its dependencies never mix with Airflow's.
Airflow doesn't import dbt; tasks run the `dbt` executable as a separate
process. `dbt` on the PATH points to `/opt/dbt-venv/bin/dbt`:

```python
from airflow.providers.standard.operators.bash import BashOperator

dbt_build = BashOperator(
    task_id="dbt_build",
    bash_command="dbt build --project-dir /opt/airflow/dbt",
)
```

Your `profiles.yml` should read the connection from the environment, never from literals:

```yaml
gobird:
  target: dev
  outputs:
    dev:
      type: postgres
      host: "{{ env_var('GOBIRD_DB_HOST') }}"
      port: "{{ env_var('GOBIRD_DB_PORT') | int }}"
      dbname: "{{ env_var('GOBIRD_DB_NAME') }}"
      user: "{{ env_var('GOBIRD_DB_USER') }}"
      password: "{{ env_var('GOBIRD_DB_PASSWORD') }}"
      schema: staging
      threads: 4
```

To try dbt by hand: `docker compose exec airflow-scheduler dbt --version`.

## Sending alerts

Airflow's SMTP settings and the `smtp_default` connection already point at
Mailpit. Use the SMTP provider's `SmtpNotifier` (for example as
`on_failure_callback`) or `EmailOperator` with `conn_id="smtp_default"`.
`ALERT_TO` in `.env` is the address to send to. Check the current Airflow 3
docs on notifiers for the exact arguments.
