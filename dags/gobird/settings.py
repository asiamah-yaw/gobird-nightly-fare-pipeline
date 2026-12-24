"""Where things are and how to connect. Secrets are read from the environment."""
import os
from pathlib import Path

import psycopg2

DATA_DIR = Path(os.environ.get("GOBIRD_DATA_DIR", "/opt/airflow/data"))
DBT_DIR = Path(os.environ.get("DBT_PROFILES_DIR", "/opt/airflow/dbt"))
SQL_DIR = Path(__file__).parent / "sql"


def connect():
    return psycopg2.connect(
        host=os.environ["GOBIRD_DB_HOST"],
        port=os.environ["GOBIRD_DB_PORT"],
        dbname=os.environ["GOBIRD_DB_NAME"],
        user=os.environ["GOBIRD_DB_USER"],
        password=os.environ["GOBIRD_DB_PASSWORD"],
    )
