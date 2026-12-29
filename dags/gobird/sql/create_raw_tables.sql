-- One row for every file in every run: loaded, skipped or refused.
CREATE TABLE IF NOT EXISTS raw.landing_log (
    landing_id     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_system  text        NOT NULL,   -- 'unknown' when the file name is not one we know
    source_file    text        NOT NULL,
    file_date      date,                   -- only when the name has a date
    status         text        NOT NULL CHECK (status IN ('loaded', 'skipped', 'refused')),
    reason         text,                   -- why it was skipped or refused
    content_sha256 text,
    byte_count     bigint,
    row_count      bigint,
    run_id         text        NOT NULL,
    logged_at      timestamptz NOT NULL DEFAULT now(),
    CHECK (status = 'loaded' OR reason IS NOT NULL),
    CHECK (status = 'refused' OR (content_sha256 IS NOT NULL AND row_count > 0))
);

-- The database itself refuses a second load of the same content.
CREATE UNIQUE INDEX IF NOT EXISTS landing_log_loaded_once
    ON raw.landing_log (source_system, content_sha256) WHERE status = 'loaded';

-- Files a person took out after they were loaded. Their rows stay in raw, and dbt leaves them out.
CREATE TABLE IF NOT EXISTS raw.withdrawn_files (
    landing_id   bigint      PRIMARY KEY REFERENCES raw.landing_log,
    reason       text        NOT NULL,
    withdrawn_at timestamptz NOT NULL DEFAULT now()
);

-- The morning page says which files are missing or were taken out (dags/gobird/page_login.py).
GRANT SELECT ON raw.landing_log, raw.withdrawn_files TO morning_page;
