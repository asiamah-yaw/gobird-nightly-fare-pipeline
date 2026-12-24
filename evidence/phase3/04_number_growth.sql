-- The booking numbers had a fixed length in our checks. When would they have outgrown it?
\echo 'Numbers used so far, and days until they need one more digit'
with used as (
    select source_system, max(substring(booking_ref from '\d+$')::bigint) as highest, count(*) as bookings,
           max(booking_date) - min(booking_date) + 1 as days
    from mart.fct_bookings group by 1
), limits as (
    select *, bookings::numeric / days as per_day,
           case source_system when 'consolidator_a' then 999999 else 99999 end as old_limit from used
)
select source_system, highest, old_limit, round(per_day) as bookings_per_day,
       floor((old_limit - highest) / per_day) as days_left, floor((old_limit - highest) / per_day / 10) as days_left_at_ten_times
from limits order by 1;
