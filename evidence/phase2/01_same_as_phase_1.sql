-- Phase 1 read the raw rows with its own queries. dbt has different code. The answers must be the same.
\echo 'Where each booking goes in the average fare. Compare with evidence/phase1/12'
select coalesce(fare_use, 'all bookings') as fare_use, count(*) as bookings,
       count(*) filter (where source_system = 'consolidator_a') as a,
       count(*) filter (where source_system = 'consolidator_b') as b
from mart.fct_bookings group by rollup (fare_use) order by 2 desc;

\echo 'Raw rows, and the rows counted inside the bookings'
select (select count(*) from raw.consolidator_a) + (select count(*) from raw.consolidator_b) as raw_rows,
       sum(rows_received) as rows_in_bookings, count(*) as bookings,
       count(*) filter (where destination_city is null) as without_destination
from mart.fct_bookings;

\echo 'Average fare by airline in taka. Compare with evidence/phase1/11'
select airline_code, count(*) as bookings, round(avg(total_fare)) as average_fare
from mart.fct_bookings where fare_use = 'in average' group by 1 order by 3 desc;
