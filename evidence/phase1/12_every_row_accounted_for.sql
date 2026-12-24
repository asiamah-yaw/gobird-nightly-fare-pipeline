-- Every raw row ends in exactly one place. The parts must add up to the rows in the files.
\echo 'From rows to bookings'
select coalesce(file, 'both') as file, count(*) as raw_rows, count(distinct ref) as bookings,
       count(*) - count(distinct ref) as repeated_copies_set_aside
from sent group by rollup (file) order by 1;

\echo 'Where each booking goes in the average fare'
select coalesce(place, 'all bookings') as place, count(*) as bookings,
       count(*) filter (where file = 'A') as a, count(*) filter (where file = 'B') as b
from (select file, case when total is null then '4 no fare on any copy'
                        when currency <> 'BDT' then '3 other currency'
                        when total < 0 then '2 refund'
                        else '1 in the average' end as place from bookings) x
group by rollup (place) order by 1;

\echo 'Where each booking goes in the routes count'
select coalesce(place, 'all bookings') as place, count(*) as bookings,
       count(*) filter (where file = 'A') as a, count(*) filter (where file = 'B') as b
from (select file, case when destination is null then '2 no destination' else '1 in the routes count' end as place
      from bookings) x
group by rollup (place) order by 1;

\echo 'How the booking date of each booking was settled'
select coalesce(booked_status, 'all bookings') as status, count(*) as bookings,
       count(*) filter (where file = 'A') as a, count(*) filter (where file = 'B') as b
from bookings group by rollup (booked_status) order by booked_status nulls last;

\echo 'Routes count two ways'
select (select count(*) from bookings where destination is not null) as each_booking_once,
       (select count(*) from every_row where destination is not null) as each_file_row_once;
