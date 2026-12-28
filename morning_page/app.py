"""Rafiq's morning page. It shows the three tables and whether last night is complete. It changes nothing."""
import os

import pandas as pd
import psycopg2
import streamlit as st

NAMES = {"consolidator_a": "Consolidator A", "consolidator_b": "Consolidator B"}
TITLES = {"average_fare_by_airline": "Average fare by airline", "popular_routes": "Most popular routes", "fares_by_season": "Fares by season"}
DHAKA = "Asia/Dhaka"
LATE = pd.Timedelta(hours=26)     # the same as warn_after in dbt/models/staging/_sources.yml

# For each consolidator: the newest day with a file in the figures, and what is missing from them.
# A file that was refused or taken out is solved when a file with the same name is loaded later. A missing day or hour is
# logged under the day's name, without .csv, so any later file of that day solves it.
COMPLETE = """
with taken_out as (
    select content_sha256, w.reason from raw.withdrawn_files w join raw.landing_log using (landing_id)
),
log as (    -- by content, because the same file can be landed more than once
    select l.*, t.reason is not null as taken_out,
           coalesce(l.source_file || ' was taken out: ' || t.reason || '.', l.reason) as why
    from raw.landing_log l left join taken_out t using (content_sha256)
),
good as (
    select l.source_system, max(l.landing_id) as last_good, max(f.file_date) as newest_day
    from log l join staging.int_files f using (landing_id)
    where l.landing_id in (select landing_id from mart.fct_bookings) group by 1
)
select g.source_system, g.newest_day,
       (select string_agg(distinct bad.why, ' ') from log bad
        where bad.source_system = g.source_system and (bad.status = 'refused' or bad.taken_out)
          and not exists (
            select from log l
            where l.source_system = bad.source_system and l.landing_id > bad.landing_id
              and l.status in ('loaded', 'skipped') and not l.taken_out
              and starts_with(l.source_file, bad.source_file))) as problem,
       (select l.source_file from log l where l.source_system = g.source_system and l.status = 'loaded'
        and l.landing_id > g.last_good and l.landing_id not in (select landing_id from staging.files_left_out)
        order by l.landing_id desc limit 1) as waiting,
       (select max(l.logged_at) from log l where l.source_system = g.source_system and l.status = 'loaded') as last_new_file
from good g order by 1
"""


def read(query):
    connection = psycopg2.connect(
        host=os.environ["GOBIRD_DB_HOST"], port=os.environ["GOBIRD_DB_PORT"], dbname=os.environ["GOBIRD_DB_NAME"],
        user=os.environ["GOBIRD_DB_USER"], password=os.environ["GOBIRD_DB_PASSWORD"])
    connection.set_session(readonly=True)       # the database refuses any change from this page
    try:
        with connection.cursor() as cursor:
            cursor.execute(query)
            return pd.DataFrame(cursor.fetchall(), columns=[column.name for column in cursor.description])
    finally:
        connection.close()


def is_late(moment):
    return pd.Timestamp.now(tz=DHAKA) - moment > LATE


def failed_checks():
    """Say when the last build is old, and which tables a check has stopped. Returns False if there are none."""
    if not read("select to_regclass('test_failures.figure_status') is not null as there").there[0]:
        return False        # before the first nightly run
    built = read("select max(checked_at) as moment from test_failures.figure_status").moment[0]
    if is_late(built):
        st.warning(f"These numbers were last built on {built.tz_convert(DHAKA):%d %B %Y at %H:%M}. No nightly run has built them since.")
    stopped = read("select figure, state, failed_checks from test_failures.figure_status where state <> 'good' order by figure")
    for row in stopped.itertuples():
        if row.state == "do not use":
            st.error(f"Do not use \"{TITLES[row.figure]}\" today. A check on the finished table failed: {row.failed_checks}.")
        else:
            st.error(f"\"{TITLES[row.figure]}\" still shows the last good night, because a check failed: {row.failed_checks}.")
    return len(stopped) > 0


def last_night(stopped):
    days = read(COMPLETE)
    for row in days.itertuples():
        name = NAMES[row.source_system]
        if pd.notna(row.problem):      # pandas turns an empty answer into nan, and nan counts as true
            st.error(f"{name}: a file is missing from these numbers. {row.problem}")
        elif pd.notna(row.waiting):
            st.warning(f"{name}: {row.waiting} arrived, but it is not in these numbers yet.")
        elif row.newest_day < days.newest_day.max():
            st.warning(f"{name}: its newest file is for {row.newest_day:%d %B %Y}, older than the other one.")
        elif is_late(row.last_new_file):
            st.warning(f"{name}: complete up to {row.newest_day:%d %B %Y}. No new file has come since {row.last_new_file.tz_convert(DHAKA):%d %B %Y}.")
        elif not stopped:
            st.success(f"{name}: complete up to {row.newest_day:%d %B %Y}.")


def taka(*columns):
    return {c: st.column_config.NumberColumn(format="localized") for c in columns}


def fares():
    st.header(TITLES["average_fare_by_airline"])
    table = read("select airline_name, average_fare, bookings, average_fare_a, average_fare_b, bookings_b "
                 "from mart.average_fare_by_airline order by average_fare desc")
    table.columns = ["Airline", "Average fare (taka)", "Bookings", "Consolidator A (taka)", "Consolidator B (taka)", "Bookings from B"]
    st.dataframe(table, hide_index=True, height="content", column_config=taka(*table.columns[1:]))
    st.caption("Refunds and bookings in dollars are not in the average. In the bookings up to 5 September 2026 the airlines differed no more "
               "than chance would make them, so do not price by the order of this table. B sells more flights abroad, so its average "
               "is higher. On the same routes it was not dearer.")


def routes():
    st.header(TITLES["popular_routes"])
    table = read("select place, route, bookings, bookings_a, bookings_b, file_rows from mart.popular_routes where place <= 10 order by place")
    table.columns = ["Place", "Route", "Bookings", "Consolidator A", "Consolidator B", "Rows in the files"]
    st.dataframe(table, hide_index=True, column_config=taka(*table.columns[2:]))
    st.caption("A booking that was sent twice counts once. The last column counts every row of the files.")


def seasons():
    st.header(TITLES["fares_by_season"])
    table = read("select season, starts_on, ends_on, average_fare, percent_above_ordinary_days, bookings, still_being_booked "
                 "from mart.fares_by_season where starts_on is not null or season = 'Ordinary days' order by starts_on nulls first")
    done = table[table.still_being_booked.isna() | (table.still_being_booked == False)]      # noqa: E712
    st.bar_chart(done.assign(average_fare=done.average_fare.astype(float), season=done.season.str.replace(" holidays", "")), x="season", y="average_fare",
                 x_label="", y_label="Average fare (taka)", horizontal=True, sort=False)
    table = table.astype({"starts_on": "string", "ends_on": "string", "percent_above_ordinary_days": "string"}).fillna(
        {"starts_on": "", "ends_on": "", "percent_above_ordinary_days": ""})       # an empty cell, not the word None
    table["still_being_booked"] = table.still_being_booked.map({True: "yes"}).fillna("")
    table.columns = ["Season", "From", "To", "Average fare (taka)", "Percent above ordinary days", "Bookings", "Still being booked"]
    st.dataframe(table, hide_index=True, column_config=taka("Average fare (taka)", "Bookings"))
    st.caption("By the day of travel, with the published holiday dates. A season people are still booking has no percentage yet.")


st.set_page_config(page_title="GoBird morning numbers", layout="wide")
st.title("GoBird morning numbers")
last_night(failed_checks())
fares()
routes()
seasons()
