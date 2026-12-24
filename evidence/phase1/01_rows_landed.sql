-- Did every row of both files reach the raw tables, and is any booking number missing?
\echo 'Rows in the file, as counted before loading, against rows in raw'
select l.source_file, l.row_count as rows_in_file, count(*) as rows_in_raw, l.row_count - count(*) as difference
from raw.landing_log l
join (select _landing_id from raw.consolidator_a union all select _landing_id from raw.consolidator_b) r
  on r._landing_id = l.landing_id
group by l.landing_id, l.source_file, l.row_count
order by 1;

\echo 'Booking numbers: lowest, highest, how many exist and how many are missing in between'
select file, min(ref), max(ref), count(distinct ref) as bookings,
       max(ref_number) - min(ref_number) + 1 - count(distinct ref) as missing_numbers
from sent group by file order by 1;

\echo 'Booking numbers used by both files'
select count(*) from (select ref from sent where file = 'A' intersect select ref from sent where file = 'B') x;
