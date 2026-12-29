"""Give the morning page its own database login, which can only read the tables the page shows.

airflow-init runs this at every start, so it also works on a database that already exists. By hand:

    docker compose run --rm airflow-init
"""
import os
from contextlib import closing

from psycopg2 import sql

from . import settings

ROLE = "morning_page"
SCHEMAS = ("raw", "staging", "mart", "test_failures")
# dbt makes most of these again every night and gives the right again itself: see "grants" in dbt/dbt_project.yml.
TABLES = ("raw.landing_log", "raw.withdrawn_files", "staging.int_files", "staging.files_left_out", "mart.fct_bookings",
          "mart.average_fare_by_airline", "mart.popular_routes", "mart.fares_by_season", "test_failures.figure_status")


def create(password):
    with closing(settings.connect()) as connection, connection, connection.cursor() as cursor:
        cursor.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (ROLE,))
        if cursor.fetchone() is None:
            cursor.execute(f"CREATE ROLE {ROLE} LOGIN")
        cursor.execute(sql.SQL("ALTER ROLE {} PASSWORD {}").format(sql.Identifier(ROLE), sql.Literal(password)))
        for schema in SCHEMAS:
            cursor.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
            cursor.execute(f"GRANT USAGE ON SCHEMA {schema} TO {ROLE}")
        for table in TABLES:
            cursor.execute("SELECT to_regclass(%s)", (table,))
            if cursor.fetchone()[0]:        # not there before the first nightly run
                cursor.execute(f"GRANT SELECT ON {table} TO {ROLE}")


if __name__ == "__main__":
    create(os.environ["PAGE_DB_PASSWORD"])
    print("The morning page has its own login.")
