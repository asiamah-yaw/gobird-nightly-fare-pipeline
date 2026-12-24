-- Can the two-way booking dates be settled, and what goes wrong if they are guessed?
\echo 'Is the booking number in date order? Clear dates earlier than a clear date with a lower number (rows)'
with c as (
    select file, clear_date,
           max(clear_date) over (partition by file order by ref_number
                                 range between unbounded preceding and 1 preceding) as before
    from booked join rows_ using (file, line)
    where clear_date is not null
)
select file, count(*) as clear_dates, count(*) filter (where clear_date < before) as out_of_order
from c group by 1 order by 1;

\echo 'Hide each clear date in file A and guess it from its neighbours (rows). How often does the true date fit?'
with c as (
    select ref_number, clear_date from booked join rows_ using (file, line)
    where file = 'A' and clear_date is not null
), n as (
    select clear_date,
           max(clear_date) over (order by ref_number rows between unbounded preceding and 1 preceding) as low,
           min(clear_date) over (order by ref_number rows between 1 following and unbounded following) as high
    from c
)
select count(*) as hidden, count(*) filter (where clear_date between low and high) as true_date_fits
from n where low is not null and high is not null;

\echo 'Result for the two-way booking dates, in rows and in bookings'
select file, booked_status, count(*) as rows, count(distinct ref) as bookings
from every_row where cardinality(booked_options) = 2 group by 1, 2 order by 1, 2;

\echo 'Of the settled ones, which reading was right? (rows)'
select file, case when booked_on = booked_options[1] then 'day first' else 'month first' end as right_reading, count(*)
from every_row where cardinality(booked_options) = 2 and booked_on is not null group by 1, 2 order by 1, 2;

\echo 'If every two-way date is read day first, how many go wrong? (rows)'
select file, count(*) as rows,
       count(*) filter (where booked_options[1] <> booked_on) as wrong_date,
       count(*) filter (where date_trunc('month', booked_options[1]) <> date_trunc('month', booked_on)) as wrong_month,
       count(*) filter (where booked_options[1] > (select max(high) from booked)) as after_the_last_real_date
from every_row group by 1 order by 1;

\echo 'Bookings and average fare for each month: read correctly, and read day first'
with x as (
    select to_char(booked_on, 'YYYY-MM') as right_month, to_char(booked_options[1], 'YYYY-MM') as day_first_month, total
    from bookings where currency = 'BDT' and total > 0
), r as (
    select right_month as month, count(*) as n, avg(total) as fare from x group by 1
), g as (
    select day_first_month as month, count(*) as n, avg(total) as fare from x group by 1
)
select coalesce(r.month, g.month) as month, r.n as bookings, g.n as bookings_day_first,
       round(100.0 * (g.n - r.n) / r.n, 1) as change_percent,
       round(r.fare) as average_fare, round(g.fare) as average_fare_day_first
from r full join g using (month) order by 1;

\echo 'Two-way departure and return dates settled by one rule: not before the booking (rows)'
select file, 'departure' as field, count(*) as two_way,
       count(*) filter (where (select count(*) from unnest(depart_options) x where x >= booked_on) = 1) as settled
from every_row where cardinality(depart_options) = 2 group by 1
union all
select file, 'return', count(*),
       count(*) filter (where (select count(*) from unnest(return_options) x where x >= booked_on) = 1)
from every_row where cardinality(return_options) = 2 group by 1
order by 2, 1;

\echo 'Days from booking to departure, where both dates are clear (rows)'
select file, count(*) as rows, min(depart_options[1] - booked_options[1]) as shortest,
       max(depart_options[1] - booked_options[1]) as longest
from rows_ where cardinality(depart_options) = 1 and cardinality(booked_options) = 1 group by 1 order by 1;

\echo 'The booking dates that stay unsettled, with the clear dates on each side'
select e.file, e.ref, e.booked_text, e.booked_options as could_mean, b.low as clear_date_below, b.high as clear_date_above
from every_row e join booked b using (file, line) where booked_status = 'AMBIGUOUS';

\echo 'Phantom months: bookings that day-first reading puts before the first or after the last real booking month'
select count(*) filter (where booked_options[1] < (select date_trunc('month', min(clear_date)) from booked)) as before_the_first_month,
       count(*) filter (where booked_options[1] >= (select date_trunc('month', max(clear_date)) + interval '1 month' from booked)) as after_the_last_month
from bookings;

\echo 'First and last clear booking date in each file'
select file, min(clear_date) as first, max(clear_date) as last from booked group by 1 order by 1;
