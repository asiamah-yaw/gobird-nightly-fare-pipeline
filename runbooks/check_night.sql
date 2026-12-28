-- Is each night complete? The last 5 days for both consolidators, from the raw files to the bookings.
-- Only days with a file for each day or hour. The first two files have no day in their name and are not in this list.
\pset null '-'
with named as (     -- every day a run looked for, also when its file never came or was refused
    select substring(source_file from '_(\d{4}-\d\d-\d\d)')::date as day from raw.landing_log
    where source_system <> 'unknown' and source_file ~ '_\d{4}-\d\d-\d\d'
),
days as (
    select day::date as file_date, source_system
    from generate_series((select greatest(min(day), max(day) - 4) from named), (select max(day) from named), '1 day') as day,
         (values ('consolidator_a'), ('consolidator_b')) as both_of_them (source_system)
),
files as (
    select l.source_system, l.file_date, l.landing_id, l.row_count, o.landing_id is null as counts,
           substring(l.source_file from 'T(\d\d)\.csv$') as hour
    from raw.landing_log l left join staging.files_left_out o using (landing_id)
    where l.status = 'loaded' and l.file_date is not null
),
night as (
    select d.file_date, d.source_system, count(*) filter (where counts) as files_used,
           count(*) filter (where not counts) as files_left_out,
           coalesce(sum(row_count) filter (where counts), 0) as rows_used,
           24 - count(distinct hour) filter (where counts) as hours_missing,
           coalesce(bool_or(hour is null) filter (where counts), false) as whole_day,
           (select count(*) from mart.fct_bookings b join files g using (landing_id)
            where g.file_date = d.file_date and g.source_system = d.source_system) as bookings
    from days d left join files f using (file_date, source_system) group by 1, 2
)
select file_date, source_system, files_used, files_left_out, rows_used, bookings,
       case when files_used = 0 then 'NO FILE' when not whole_day and hours_missing > 0 then hours_missing || ' HOURS MISSING'
            when bookings = 0 then 'NOT BUILT' else 'ok' end as night
from night order by file_date desc, source_system;

\echo 'Does every raw row have a place? The last column must be 0'
select r.raw_rows, b.rows_in_bookings, q.no_usable_number, t.left_out,
       r.raw_rows - b.rows_in_bookings - q.no_usable_number - t.left_out as rows_lost
from (select (select count(*) from raw.consolidator_a) + (select count(*) from raw.consolidator_b) as raw_rows) r,
     (select sum(rows_received) as rows_in_bookings from mart.fct_bookings) b,
     (select count(*) as no_usable_number from mart.quarantine where left_out_of = 'every figure') q,
     (select coalesce(sum(row_count), 0) as left_out from raw.landing_log join staging.files_left_out using (landing_id)) t;

\echo 'The last 5 files that were refused'
select logged_at::timestamp(0) as utc, source_file, left(reason, 90) as reason
from raw.landing_log where status = 'refused' order by landing_id desc limit 5;
