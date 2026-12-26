-- The numbers before and after a run: rows for each file, rows and bookings for each day, Rafiq's figures, and a fingerprint of each table.
-- A fingerprint is worked out from the text of every row. If one value changes, the fingerprint is another one.
\set ON_ERROR_STOP on
\pset footer off
\echo 'Rows and bookings for each day'
select f.source_system, coalesce(f.file_date::text, 'no date in the name') as day, count(*) as files, sum(f.row_count) as rows_in_files, coalesce(sum(b.bookings), 0) as bookings
from raw.landing_log f
left join (select landing_id, count(*) as bookings from mart.fct_bookings group by 1) b using (landing_id)
where f.status = 'loaded' group by 1, 2 order by 2, 1;

\echo 'The figures'
select count(*) as bookings, sum(rows_received) as raw_rows,
       round(avg(total_fare) filter (where fare_use = 'in average'), 2) as average_fare,
       count(*) filter (where route is not null) as in_routes
from mart.fct_bookings;

-- The landing number and the arrival time are left out, because they are never the same in two databases.
-- "main columns" is what the results of 25 December used, so it is kept to compare with them.
\echo 'Fingerprints'
select 'bookings, every column' as table_name,
       md5(string_agg((to_jsonb(t) - 'landing_id' - 'loaded_at')::text, '|' order by booking_key)) as fingerprint from mart.fct_bookings t
union all
select 'bookings, main columns', md5(string_agg(t::text, '|' order by booking_key))
from (select booking_key, booking_date, departure_date, airline_code, route, total_fare, fare_use, rows_received, source_file, line_number
      from mart.fct_bookings) t
union all select 'average_fare_by_airline', md5(string_agg(t::text, '|' order by airline_code)) from mart.average_fare_by_airline t
union all select 'popular_routes', md5(string_agg(t::text, '|' order by route)) from mart.popular_routes t
union all select 'fares_by_season', md5(string_agg(t::text, '|' order by season)) from mart.fares_by_season t
order by 1;
