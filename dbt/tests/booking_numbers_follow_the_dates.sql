-- Two-way dates in file A are settled by the booking number. That only works while the numbers follow the dates.
{{ config(severity='warn') }}
select *
from (
    select booking_date, lowest_ref, max(highest_ref) over (order by booking_date rows between unbounded preceding and 1 preceding) as highest_ref_before
    from {{ ref('int_booking_number_dates') }}
) as d
where lowest_ref <= highest_ref_before
