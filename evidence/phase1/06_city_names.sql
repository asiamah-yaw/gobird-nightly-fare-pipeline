-- One city, many spellings: what does that do to "most popular routes"?
\echo 'Spellings against real places'
select file, count(distinct from_text) as origin_spellings, count(distinct origin) as origins,
       count(distinct to_text) as destination_spellings, count(distinct destination) as destinations,
       count(distinct (from_text, to_text)) as routes_as_written,
       count(distinct (origin, destination)) filter (where destination is not null) as real_routes
from rows_ group by 1 order by 1;

\echo 'Values that match no place'
select file, 'destination' as field, coalesce(nullif(to_text, ''), '(blank)') as value,
       count(*) as rows, count(distinct ref) as bookings
from rows_ where destination is null group by 1, 2, 3
union all
select file, 'origin', from_text, count(*), count(distinct ref) from rows_ where origin is null group by 1, 2, 3
order by 1, 2, 3;

\echo 'Bookings that have no destination on any copy'
select file, count(*) as bookings from bookings where destination is null group by 1;

\echo 'Top 10 routes, read correctly (bookings)'
select row_number() over (order by count(*) desc, origin, destination) as place,
       origin || ' to ' || destination as route, count(*) as bookings,
       count(*) filter (where file = 'A') as from_a, count(*) filter (where file = 'B') as from_b
from bookings where destination is not null group by origin, destination order by 1 limit 10;

\echo 'Top 10 routes as written, both files together, nothing cleaned (rows)'
select row_number() over (order by count(*) desc, from_text, to_text) as place,
       '"' || from_text || '" to "' || to_text || '"' as route, count(*) as rows
from sent group by from_text, to_text order by 1 limit 10;

\echo 'Rows of A where a city is not written as its plain name, such as Dhaka'
select count(*) as rows, count(*) filter (where from_text <> origin or to_text <> destination) as at_least_one_city_differs
from rows_ where file = 'A';

\echo 'Real routes that only one of the two files has'
select count(*) from (
    select origin, destination from rows_ where destination is not null group by 1, 2 having count(distinct file) = 1) x;
