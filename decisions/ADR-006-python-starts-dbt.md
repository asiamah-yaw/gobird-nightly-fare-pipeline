# ADR-006: Python starts dbt

> **Draft.** I will rewrite this in my own words before I hand it in.

**Date:** 25 December 2026. **Status:** in use.

## The question

Airflow decides when things run and dbt builds the tables. How does Airflow start dbt?

## What I chose

One Airflow step runs `dbt build` from a small Python file, `dags/gobird/dbt.py`. When dbt is done, it reads dbt's own results file and puts the
name of the failed check and its first rows in the email.

## What I did not choose

- **BashOperator**, as in the course. It is less code. But it only knows whether the command ended well. The email would say that a command failed with
  exit code 1, and the brief asks for what broke, for which file, and where to look first. Compare
  [the emails we send now](../evidence/phase3/05_alert_emails.txt): they name the check, the consolidator, the day and the number of rows.
- **One Airflow step for each model** (Cosmos). It shows more in Airflow and can repeat one model. It is one more package for GoBird's team to keep up to date, and the
  whole build takes less than a minute, so repeating all of it costs little.

Warnings matter too. With BashOperator a dbt warning ends well, so nobody would hear about it. My step sends an email for it.

## What it costs

73 lines of Python that GoBird has to own. Seven of them put the lineage page in place. If dbt changes its results file in a new version, those lines must follow. Both versions are fixed in the image,
so that cannot happen by surprise.

## If I am wrong

The step can become a BashOperator in a few lines, because dbt does not know who starts it. We would lose the detail in the emails, not the tables.
