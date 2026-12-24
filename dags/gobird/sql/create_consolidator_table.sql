-- Used once per consolidator. The table name and the columns come from consolidators.py.
-- Every column the consolidator sends stays text, exactly as it arrived.
CREATE TABLE IF NOT EXISTS {table} (
    {columns},
    _landing_id  bigint      NOT NULL REFERENCES raw.landing_log (landing_id),
    _source_file text        NOT NULL,
    _file_date   date,
    _line_number bigint      NOT NULL,
    _loaded_at   timestamptz NOT NULL,
    PRIMARY KEY (_landing_id, _line_number)
);
CREATE INDEX IF NOT EXISTS {index} ON {table} (_loaded_at);
