-- Consolidator A numbers its bookings in the order they were made.
-- One row for each clear booking date, with the lowest and highest booking number on that date.
select
    booking_date_clear as booking_date,
    min(booking_ref) as lowest_ref,
    max(booking_ref) as highest_ref
from {{ ref('int_booking_rows') }}
where source_system = 'consolidator_a' and booking_date_clear is not null
group by booking_date_clear
