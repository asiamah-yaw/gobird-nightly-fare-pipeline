-- Is each night complete? The last 5 days, from the raw files to the bookings.
\pset null '-'
with files as (
    select l.source_system, l.file_date, l.landing_id, l.row_count, w.landing_id is not null as taken_out
    from raw.landing_log l left join raw.withdrawn_files w using (landing_id)
    where l.status = 'loaded' and l.file_date is not null
),
counted as (
    select f.source_system, f.file_date, count(*) filter (where not taken_out) as files_used,
           count(*) filter (where taken_out) as files_taken_out,
           coalesce(sum(row_count) filter (where not taken_out), 0) as rows_used
    from files f group by 1, 2
),
booked as (
    select f.source_system, f.file_date, count(*) as bookings
    from files f join mart.fct_bookings b using (landing_id) group by 1, 2
)
select c.*, coalesce(b.bookings, 0) as bookings,
       case when rows_used = 0 then 'NO FILE' when coalesce(b.bookings, 0) = 0 then 'NOT BUILT' else 'ok' end as night
from counted c left join booked b using (source_system, file_date)
where file_date > (select max(file_date) from files) - 5
order by file_date desc, source_system;

\echo 'Does every raw row have a place? The last column must be 0'
select r.raw_rows, b.rows_in_bookings, q.no_usable_number, t.taken_out,
       r.raw_rows - b.rows_in_bookings - q.no_usable_number - t.taken_out as rows_lost
from (select (select count(*) from raw.consolidator_a) + (select count(*) from raw.consolidator_b) as raw_rows) r,
     (select sum(rows_received) as rows_in_bookings from mart.fct_bookings) b,
     (select count(*) as no_usable_number from mart.quarantine where left_out_of = 'every figure') q,
     (select coalesce(sum(row_count), 0) as taken_out from raw.landing_log join raw.withdrawn_files using (landing_id)) t;

\echo 'The last 5 files that were refused'
select logged_at::timestamp(0) as utc, source_file, left(reason, 90) as reason
from raw.landing_log where status = 'refused' order by landing_id desc limit 5;
