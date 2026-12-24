-- Consolidator A numbers its bookings in the order they were made.
-- One row for each clear booking date, with the lowest and highest booking number on that date.
select
    booking_date_clear as booking_date,
    min({{ booking_number() }}) as lowest_number,
    max({{ booking_number() }}) as highest_number
from {{ ref('int_booking_rows') }}
where source_system = 'consolidator_a' and booking_date_clear is not null
group by booking_date_clear
