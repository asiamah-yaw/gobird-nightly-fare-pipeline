-- What happens to "average fare by airline" if one fault is left alone and everything else is right?
create temp table scenario as
select 'correct' as scenario, airline, total from bookings where currency = 'BDT' and total > 0
union all select 'repeated rows counted', airline, total from every_row where currency = 'BDT' and total > 0
union all select 'USD treated as taka', airline, total from bookings where total > 0
union all select 'refunds averaged in', airline, total from bookings where currency = 'BDT' and total is not null
union all select 'blank totals left out', airline, total_sent from bookings where currency = 'BDT' and total_sent > 0
union all select 'B money read only when a plain number', airline, total from bookings
    where currency = 'BDT' and total > 0 and (file = 'A' or total_text ~ '^\d+(\.\d+)?$')
union all select 'file B left out', airline, total from bookings where currency = 'BDT' and total > 0 and file = 'A'
union all select 'wrong totals replaced by the sum of parts', airline,
    case when base > 0 and abs(total - base - tax - fee) > 2 then base + tax + fee else total end
    from bookings where currency = 'BDT' and total > 0;

\echo 'Effect of each fault on the average fare (taka)'
with by_airline as (
    select scenario, airline, avg(total) as fare from scenario group by 1, 2
), overall as (
    select scenario, count(*) as n, avg(total) as fare from scenario group by 1
), biggest as (
    select s.scenario, max(abs(s.fare / c.fare - 1)) as change
    from by_airline s join by_airline c on c.scenario = 'correct' and c.airline = s.airline group by 1
)
select o.scenario, o.n as bookings_averaged, round(o.fare) as average_fare, round(o.fare - c.fare) as change,
       round(100 * (o.fare / c.fare - 1), 2) as change_percent,
       round(100 * b.change, 2) as biggest_change_for_one_airline_percent
from overall o join overall c on c.scenario = 'correct' join biggest b on b.scenario = o.scenario
order by o.scenario <> 'correct', abs(o.fare - c.fare) desc;

\echo 'Average fare by airline read correctly, with each consolidator beside it (bookings, taka)'
select airline, count(*) as bookings, round(avg(total)) as average_fare,
       round(avg(total) filter (where file = 'A')) as only_a, round(avg(total) filter (where file = 'B')) as only_b,
       round((percentile_cont(0.5) within group (order by total))::numeric) as median
from bookings where currency = 'BDT' and total > 0 group by 1 order by 3 desc;

\echo 'All airlines together'
select count(*) as bookings, round(avg(total)) as average_fare,
       round((percentile_cont(0.5) within group (order by total))::numeric) as median
from bookings where currency = 'BDT' and total > 0;

\echo 'The two consolidators over the same booking dates only (B covers less than two weeks)'
select file, count(*) as bookings, round(avg(total)) as average_fare,
       round((percentile_cont(0.5) within group (order by total))::numeric) as median
from bookings
where currency = 'BDT' and total > 0
  and booked_on between (select min(clear_date) from booked where file = 'B')
                    and (select max(clear_date) from booked where file = 'B')
group by 1 order by 1;
