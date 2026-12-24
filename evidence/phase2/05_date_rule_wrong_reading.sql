-- The date rule must not only accept the true date. It must also refuse the wrong one.
-- Take dates we are sure of that would be two-way if they were written with a slash (day 1 to 12, not equal to
-- the month). Hide each one, offer the rule both readings, and use only the other booking numbers.
\echo 'File A: what the rule does with a hidden date (bookings)'
with sure as (
    select distinct booking_ref, booking_date_clear as true_date
    from staging.int_booking_rows where source_system = 'consolidator_a' and booking_date_clear is not null
), limits as (
    select *, max(true_date) over (order by booking_ref rows between unbounded preceding and 1 preceding) as earliest,
              min(true_date) over (order by booking_ref desc rows between unbounded preceding and 1 preceding) as latest
    from sure
), offered as (
    select *, make_date(extract(year from true_date)::int, extract(day from true_date)::int,
                        extract(month from true_date)::int) as swapped
    from limits
    where extract(day from true_date) <= 12 and extract(day from true_date) <> extract(month from true_date)
), result as (
    select coalesce(true_date between earliest and latest, false) as true_fits,
           coalesce(swapped between earliest and latest, false) as wrong_fits from offered
)
select count(*) as hidden_dates,
       count(*) filter (where true_fits and not wrong_fits) as settled_right,
       count(*) filter (where wrong_fits and not true_fits) as settled_wrong,
       count(*) filter (where true_fits and wrong_fits) as both_fit_left_unsettled,
       count(*) filter (where not true_fits and not wrong_fits) as none_fits_left_unsettled
from result;

\echo 'File B: the same test. The limits are the first and last clear date of the file (bookings)'
with sure as (
    select distinct r.booking_ref, r.booking_date_clear as true_date, f.first_booking_date, f.last_booking_date
    from staging.int_booking_rows r join staging.int_files f using (landing_id)
    where r.source_system = 'consolidator_b' and r.booking_date_clear is not null
), offered as (
    select *, make_date(extract(year from true_date)::int, extract(day from true_date)::int,
                        extract(month from true_date)::int) as swapped
    from sure where extract(day from true_date) <= 12 and extract(day from true_date) <> extract(month from true_date)
)
select count(*) as hidden_dates,
       count(*) filter (where swapped not between first_booking_date and last_booking_date) as settled_right,
       count(*) filter (where swapped between first_booking_date and last_booking_date) as both_fit_left_unsettled
from offered;

\echo 'Departure dates: the same test with 1 to 120 days after a booking date we are sure of (bookings)'
with sure as (
    select distinct source_system, booking_ref, booking_date_clear as booked, departure_date_clear as true_date
    from staging.int_booking_rows where booking_date_clear is not null and departure_date_clear is not null
), offered as (
    select *, make_date(extract(year from true_date)::int, extract(day from true_date)::int,
                        extract(month from true_date)::int) - booked as days_if_swapped
    from sure where extract(day from true_date) <= 12 and extract(day from true_date) <> extract(month from true_date)
)
select source_system, count(*) as hidden_dates,
       count(*) filter (where days_if_swapped not between 1 and 120) as settled_right,
       count(*) filter (where days_if_swapped between 1 and 120) as both_fit_left_unsettled
from offered group by 1 order by 1;
