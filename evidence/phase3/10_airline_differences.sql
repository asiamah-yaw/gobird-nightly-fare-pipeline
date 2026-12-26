-- Is one airline really dearer than another, or can the order in the table be chance?
create temp view fares as
select airline_name, total_fare as fare,
       total_fare - avg(total_fare) over (partition by route) as fare_against_its_route
from mart.fct_bookings where fare_use = 'in average' and route is not null;

\echo 'Average fare of each airline, and how far an average of that many bookings can be off by chance (standard error), in taka'
select airline_name, count(*) as bookings, round(avg(fare)) as average_fare, round(stddev(fare) / sqrt(count(*))) as standard_error,
       round(avg(fare_against_its_route)) as against_the_average_of_its_routes
from fares group by 1 order by 3 desc;

\echo 'The dearest against the cheapest airline'
select max(a) as dearest, min(a) as cheapest, round(100 * (max(a) / min(a) - 1), 1) as gap_percent
from (select round(avg(fare)) as a from fares group by airline_name) x;

\echo 'F test: how much the airlines differ, against how much bookings differ within an airline.'
\echo '12 airlines and this many bookings: chance alone stays below 1.79 in 95 cases of 100'
with long as (
    select 'fares as they are' as compared, airline_name, fare as x from fares
    union all select 'fares against the average of their route', airline_name, fare_against_its_route from fares
),
per_airline as (
    select compared, count(*) as n, avg(x) as mean, var_samp(x) as variance from long group by compared, airline_name
),
total as (select compared, sum(n * mean) / sum(n) as mean, sum(n) as n, count(*) as airlines from per_airline group by compared)
select compared, round((sum(p.n * (p.mean - t.mean) ^ 2) / (max(t.airlines) - 1)
             / (sum((p.n - 1) * p.variance) / (max(t.n) - max(t.airlines))))::numeric, 2) as f_value
from per_airline p join total t using (compared) group by compared order by compared;
