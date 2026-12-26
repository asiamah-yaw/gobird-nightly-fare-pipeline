-- Rafiq said a booking is one row in a file. Does the order of the routes change if every row is counted?
\echo 'Routes, and routes whose place changes when every row is counted instead of every booking'
with places as (
    select route, bookings, file_rows, rank() over (order by bookings desc) as by_booking, rank() over (order by file_rows desc) as by_row
    from mart.popular_routes where place is not null
)
select count(*) as routes, sum(bookings) as bookings, sum(file_rows) as file_rows,
       count(*) filter (where by_booking <> by_row) as places_that_change,
       count(*) filter (where by_booking <> by_row and by_booking <= 10) as of_them_in_the_first_ten
from places;

\echo 'The routes that change place'
with places as (
    select route, bookings, file_rows, rank() over (order by bookings desc) as by_booking, rank() over (order by file_rows desc) as by_row
    from mart.popular_routes where place is not null
)
select route, bookings, file_rows, by_booking, by_row from places where by_booking <> by_row order by by_booking;

\echo 'The average fare of a booking, if both copies of a booking were counted'
select round(avg(total_fare), 2) as once, round(sum(total_fare * rows_received) / sum(rows_received), 2) as every_row
from mart.fct_bookings where fare_use = 'in average';
