-- Every raw row, with its two-way dates settled where exactly one reading is possible.
with two_way as (
    -- Each number once, because a repeated booking has the same neighbours.
    select distinct source_system, booking_ref, landing_id, {{ booking_number() }} as booking_number
    from {{ ref('int_booking_rows') }}
    where booking_day_first <> booking_month_first
),

limits as (
    -- A: between the clear dates of the booking numbers below and above. The newest numbers have none above, so
    -- there the file sets the last day.
    -- B: inside the days of the same file, because its numbers are not in date order.
    select
        t.*,
        case when t.source_system = 'consolidator_a'
            then (select max(n.booking_date) from {{ ref('int_booking_number_dates') }} as n where n.lowest_number <= t.booking_number)
            else f.first_booking_date end as earliest,
        case when t.source_system = 'consolidator_a'
            then (select min(n.booking_date) from {{ ref('int_booking_number_dates') }} as n where n.highest_number >= t.booking_number)
        end as next_clear_date,
        f.last_booking_date
    from two_way as t
    join {{ ref('int_files') }} as f using (landing_id)
),

booked as (
    select
        r.*,
        f.file_date,
        coalesce(r.booking_date_clear,
                 {{ only_reading_between('booking', 'l.earliest', 'coalesce(l.next_clear_date, l.last_booking_date)') }}) as booking_date
    from {{ ref('int_booking_rows') }} as r
    join {{ ref('int_files') }} as f on f.landing_id = r.landing_id
    left join limits as l on l.booking_ref = r.booking_ref and l.landing_id = r.landing_id
),

departed as (
    -- People leave 1 to 120 days after booking. Every row where both dates are clear agrees.
    select
        *,
        coalesce(departure_date_clear,
                 {{ only_reading_between('departure', 'booking_date + 1',
                                         'booking_date + ' ~ var('longest_days_ahead')) }}) as departure_date
    from booked
)

select
    *,
    {{ date_status('booking') }} as booking_date_status,
    {{ date_status('departure') }} as departure_date_status
from departed
