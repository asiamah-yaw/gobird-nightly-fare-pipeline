-- What Rafiq sees each morning.
\x off
\echo '1. Average fare by airline (taka)'
select airline_name, average_fare, bookings, average_fare_a, bookings_a, average_fare_b, bookings_b,
       refunds_left_out as refunds, other_currency_left_out as other_currency, no_fare_left_out as no_fare
from mart.average_fare_by_airline order by average_fare desc;

\echo '2. Most popular routes: the first 10, and bookings without a destination'
select * from mart.popular_routes where place <= 10 or place is null order by place nulls last;

\echo '3. Fares by season, by the day of travel (taka)'
select season, starts_on, ends_on, still_being_booked, average_fare, percent_above_ordinary_days as percent_above, bookings, average_fare_a, average_fare_b, bookings_b, left_out_of_average as left_out
from mart.fares_by_season order by starts_on nulls last, season;

\echo '3b. The same by the day of booking'
select season, average_fare_by_booking_date, bookings_by_booking_date, left_out_by_booking_date
from mart.fares_by_season order by starts_on nulls last, season;

\echo 'Are seasons dearer only because people fly other routes? Season fares against ordinary days on the same routes'
with r as (
    select coalesce(s.season, 'Ordinary days') as season, route, count(*) as n, avg(total_fare) as fare
    from mart.fct_bookings f left join staging.seasons s on f.departure_date between s.starts_on and s.ends_on
    where fare_use = 'in average' and departure_date is not null and route is not null group by 1, 2
)
select s.season, round(sum(s.n * s.fare) / sum(s.n)) as average_fare, round(sum(s.n * o.fare) / sum(s.n)) as ordinary_fare_on_the_same_routes,
       round(100 * (sum(s.n * s.fare) / sum(s.n * o.fare) - 1), 1) as percent_above
from r s join r o on o.route = s.route and o.season = 'Ordinary days'
where s.season <> 'Ordinary days' group by 1 order by 1;
