-- B looks more expensive than A. Is it the price, or is it what they sell?
create temp table same_days as
select * from mart.fct_bookings
where fare_use = 'in average' and booking_date between (select first_booking_date from staging.int_files where source_system = 'consolidator_b')
                                                   and (select last_booking_date from staging.int_files where source_system = 'consolidator_b');
\echo 'Same booking dates, all routes'
select source_system, count(*) as bookings, round(avg(total_fare)) as average_fare,
       round(100.0 * avg((destination_city not in ('Dhaka', 'Chattogram', 'Sylhet', 'Cox''s Bazar'))::int), 1) as percent_abroad
from same_days where destination_city is not null group by 1 order by 1;

\echo 'The five Gulf routes from Dhaka: share of the bookings'
select source_system, round(100.0 * avg((route in ('Dhaka to Dubai', 'Dhaka to Riyadh', 'Dhaka to Doha', 'Dhaka to Abu Dhabi', 'Dhaka to Jeddah'))::int), 1) as percent
from same_days where destination_city is not null group by 1 order by 1;

\echo 'A re-weighted to sell what B sells. Only groups that both files have'
create function pg_temp.compare(groups text) returns table (held_the_same text, b_bookings_compared bigint, a_bookings_used bigint, a_as_sold numeric, a_with_the_mix_of_b numeric, b numeric, gap_left_percent numeric)
language plpgsql as $$
begin
    return query execute format($q$
        with a as (select %1$s as g, count(*) n, avg(total_fare) fare from same_days where source_system = 'consolidator_a' and destination_city is not null group by 1),
             b as (select %1$s as g, count(*) n, avg(total_fare) fare from same_days where source_system = 'consolidator_b' and destination_city is not null group by 1),
             j as (select a.n as an, a.fare as af, b.n as bn, b.fare as bf from a join b using (g) where b.g is not null)
        select %2$L::text, sum(bn)::bigint, sum(an)::bigint, round(sum(an * af) / sum(an)), round(sum(bn * af) / sum(bn)),
               round(sum(bn * bf) / sum(bn)), round(100 * (sum(bn * bf) / sum(bn * af) - 1), 1) from j$q$,
        groups, groups);
end $$;
select * from pg_temp.compare('route')
union all select * from pg_temp.compare('route || cabin_class')
union all select * from pg_temp.compare('route || airline_code')
union all select * from pg_temp.compare('route || cabin_class || airline_code');

\echo 'How sure is the route comparison? The gap that is left, in taka, and its standard error'
with r as (
    select source_system, route, count(*) as n, avg(total_fare) as fare, var_samp(total_fare) as spread
    from same_days where destination_city is not null group by 1, 2
), j as (
    select b.n as bn, b.fare - a.fare as gap, a.spread / a.n + b.spread / b.n as error2
    from r a join r b on a.route = b.route and a.source_system = 'consolidator_a' and b.source_system = 'consolidator_b'
    where a.n > 1 and b.n > 1
)
select count(*) as routes, round(sum(bn * gap) / sum(bn)) as gap_in_taka,
       round(sqrt(sum(bn * bn * error2)) / sum(bn)) as standard_error from j;
