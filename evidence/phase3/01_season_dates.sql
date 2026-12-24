-- When do fares really go up? Average fare for each travel day, against a normal day.
-- Only travel dates with one possible reading are used here, so no rule can shape the answer.
create temp table daily as
select departure_date, count(*) as bookings, avg(total_fare) as fare
from mart.fct_bookings
where fare_use = 'in average' and departure_date_status = 'CLEAR' group by 1;

\echo 'A normal travel day: the middle of all the daily averages, for days with at least 50 bookings (taka)'
select count(*) as days, round((percentile_cont(0.5) within group (order by fare))::numeric) as normal_day from daily where bookings >= 50;

\echo 'Every run of 4 or more days in a row where the daily average is at least 40 percent above a normal day'
with normal as (select percentile_cont(0.5) within group (order by fare) as fare from daily where bookings >= 50),
high as (select departure_date, bookings, d.fare, departure_date - (row_number() over (order by departure_date))::int as run
         from daily d, normal n where d.bookings >= 50 and d.fare >= 1.4 * n.fare)
select min(departure_date) as first_day, max(departure_date) as last_day, count(*) as days, sum(bookings) as bookings,
       round(min(fare)) as lowest_day, round(max(fare)) as highest_day
from high group by run having count(*) >= 4 order by 1;

\echo 'The two days before and after each of those runs, to see how sharp the edges are'
select departure_date, bookings, round(fare) as average_fare from daily
where departure_date in ('2025-12-13', '2025-12-14', '2025-12-15', '2025-12-16', '2026-01-04', '2026-01-05', '2026-01-06', '2026-01-07',
                         '2026-03-13', '2026-03-14', '2026-03-15', '2026-03-16', '2026-03-25', '2026-03-26', '2026-03-27', '2026-03-28',
                         '2026-05-20', '2026-05-21', '2026-05-22', '2026-05-23', '2026-06-01', '2026-06-02', '2026-06-03', '2026-06-04')
order by 1;

\echo 'The same weeks by booking day: does the fare move with the day people book?'
with b as (select date_trunc('week', booking_date)::date as week, avg(total_fare) as fare from mart.fct_bookings
           where fare_use = 'in average' and booking_date is not null group by 1 having count(*) >= 50),
     t as (select date_trunc('week', departure_date)::date as week, avg(total_fare) as fare from mart.fct_bookings
           where fare_use = 'in average' and departure_date is not null group by 1 having count(*) >= 50)
select 'by booking week' as view, round(min(fare)) as cheapest_week, round(max(fare)) as dearest_week, round((max(fare) / min(fare))::numeric, 2) as times from b
union all select 'by travel week', round(min(fare)), round(max(fare)), round((max(fare) / min(fare))::numeric, 2) from t;

\echo 'Travel dates in file B: do they reach an Eid?'
select min(departure_date) as first_travel_day, max(departure_date) as last_travel_day, count(*) as bookings
from mart.fct_bookings where source_system = 'consolidator_b' and departure_date is not null;
