-- What is in quarantine, and how much of it is normal?
\echo 'Values we could not use'
select reason, left_out_of, source_system, count(*) as rows, count(distinct booking_ref) as bookings
from mart.quarantine group by 1, 2, 3 order by 2, 1, 3;

\echo 'Rows with a value left out of a figure, as a share of each booking day (percent)'
with days as (
    select r.source_system, r.booking_date, count(*) as rows, count(q.line_number) as bad
    from staging.int_bookings_dated r
    left join (select distinct landing_id, line_number from mart.quarantine where left_out_of <> 'nothing') q
           using (landing_id, line_number)
    where r.booking_date is not null
    group by 1, 2
)
select source_system, count(*) as days, round(100.0 * sum(bad) / sum(rows), 1) as normal_share,
       round(max(100.0 * bad / rows), 1) as worst_day
from days group by 1 order by 1;
