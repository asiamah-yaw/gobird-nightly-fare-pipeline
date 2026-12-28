-- Two-way departure dates are settled by this range. A clear date outside it means the range has to change.
-- Only a warning, because one mistyped year stays in raw and would hold the seasons back for ever (ADR-006).
{{ config(severity='warn') }}
select source_system, booking_ref, booking_date_clear, departure_date_clear
from {{ ref('int_booking_rows') }}
where departure_date_clear - booking_date_clear not between 1 and {{ var('longest_days_ahead') }}
