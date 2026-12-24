-- Can the two-way departure dates be settled by the time between booking and travel?
\echo 'Days from booking to departure, only where both dates have one possible reading (rows)'
select source_system, count(*) as rows, min(departure_date_clear - booking_date_clear) as shortest,
       max(departure_date_clear - booking_date_clear) as longest
from staging.int_booking_rows
where departure_date_clear is not null and booking_date_clear is not null group by 1 order by 1;

\echo 'How we know each departure date (bookings)'
select departure_date_status, count(*) as bookings,
       count(*) filter (where source_system = 'consolidator_a') as a,
       count(*) filter (where source_system = 'consolidator_b') as b
from mart.fct_bookings group by 1 order by 2 desc;

\echo 'Bookings without a usable departure date'
select count(*) filter (where departure_date is null) as unknown, count(*) as bookings,
       round(100.0 * count(*) filter (where departure_date is null) / count(*), 1) as percent
from mart.fct_bookings;
