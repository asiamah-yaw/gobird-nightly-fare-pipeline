-- Faults we looked for and did not find, so that nobody has to wonder.
\echo 'Counts that should be 0'
select 'route starts and ends in the same city' as looked_for, count(*) as found from rows_ where origin = destination
union all select 'clear departure before clear booking date', count(*) from rows_
    where cardinality(depart_options) = 1 and cardinality(booked_options) = 1 and depart_options[1] < booked_options[1]
union all select 'origin that matches no place', count(*) from rows_ where origin is null
union all select 'blank airline code, currency or reference', count(*) from sent
    where '' in (trim(code_text), trim(currency_text), trim(ref))
union all select 'airline name used with two different codes', count(*) from (
    select name_text from rows_ where file = 'A' group by 1 having count(distinct airline) > 1) x
union all select 'booking date that is blank or impossible', count(*) from rows_ where cardinality(booked_options) = 0
union all select 'tax or fee that cannot be read', count(*) from rows_ where tax is null or fee is null
union all select 'negative tax or fee', count(*) from rows_ where tax < 0 or fee < 0
union all select 'copies of one booking with two real destinations', count(*) from (
    select ref from rows_ where destination is not null group by file, ref having count(distinct destination) > 1) x;

\echo 'Is any booking in both files? Same airline, route and booking day, totals less than 1 taka apart'
select count(*) from bookings a
join bookings b on a.file = 'A' and b.file = 'B' and a.airline = b.airline and a.origin = b.origin
 and a.destination = b.destination and a.booked_on = b.booked_on and abs(a.total - b.total) < 1;

\echo 'Fares more than 4 standard deviations from similar bookings (file A, same route and cabin, log scale)'
with g as (
    select ln(total) as v, avg(ln(total)) over w as m, stddev(ln(total)) over w as s, count(*) over w as n
    from bookings where total > 0 and currency = 'BDT' and file = 'A' and cabin_text <> ''
    window w as (partition by origin, destination, cabin_text)
)
select count(*) as compared, count(*) filter (where abs(v - m) > 4 * s) as far_from_normal from g where n >= 20;

\echo 'Highest taka total in each file (bookings)'
select file, max(total) from bookings where currency = 'BDT' group by 1 order by 1;

\echo 'Does the total grow with the number of passengers? Economy, file A, BDT, no refunds (bookings)'
select pax_text as passengers, count(*) as bookings,
       round((percentile_cont(0.5) within group (order by total))::numeric) as median_total,
       round(avg(total)) as average_total
from bookings where file = 'A' and currency = 'BDT' and total > 0 and cabin_text = 'Economy' and pax_text ~ '^[1-9]$'
group by 1 order by 1;

\echo 'Flights inside Bangladesh on airlines that are not Bangladeshi (bookings)'
select count(*) filter (where airline not in ('BG', 'BS', 'VQ')) as foreign_airline, count(*) as all_domestic
from bookings
where origin in ('Dhaka', 'Chattogram', 'Sylhet', 'Cox''s Bazar')
  and destination in ('Dhaka', 'Chattogram', 'Sylhet', 'Cox''s Bazar');
