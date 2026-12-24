-- Runs once, the first time the postgres volume is created.
--
-- Two databases in one instance: `gobird` (the warehouse, created by the image
-- from POSTGRES_DB) and `airflow` (Airflow's own metadata).
CREATE DATABASE airflow;

\connect gobird

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS mart;
