-- Average fare in each season. The main figures go by the day of travel, because fares follow that day,
-- and use the published holiday dates. Beside them: the wider days when fares were high, and the day of booking.
-- It waits for the checks on the values we could not use: {{ ref('quarantine') }}
with bookings as (
    select f.*,
        coalesce(t.season, case when f.departure_date is null then 'Travel date not known' else 'Ordinary days' end) as travel_season,
        h.season as high_season,
        coalesce(b.season, case when f.booking_date is null then 'Booking date not known' else 'Ordinary days' end) as booking_season
    from {{ ref('fct_bookings') }} as f
    left join {{ ref('seasons') }} as t on f.departure_date between t.starts_on and t.ends_on
    left join {{ ref('seasons') }} as h on f.departure_date between h.high_from and h.high_to
    left join {{ ref('seasons') }} as b on f.booking_date between b.starts_on and b.ends_on
),

by_travel as (
    select travel_season as season, {{ average_fares() }},
           count(*) filter (where fare_use <> 'in average') as left_out_of_average
    from bookings group by travel_season
),

by_high_days as (
    select high_season as season,
           round(avg(total_fare) filter (where fare_use = 'in average')) as average_fare_high_days,
           count(*) filter (where fare_use = 'in average') as bookings_high_days
    from bookings where high_season is not null group by high_season
),

by_booking as (
    select booking_season as season,
           round(avg(total_fare) filter (where fare_use = 'in average')) as average_fare_by_booking_date,
           count(*) filter (where fare_use = 'in average') as bookings_by_booking_date,
           count(*) filter (where fare_use <> 'in average') as left_out_by_booking_date
    from bookings group by booking_season
)

select
    season,
    s.starts_on,
    s.ends_on,
    -- A season still ahead only has its early bookings.
    s.ends_on > (select max(booking_date) from bookings) as still_being_booked,
    average_fare,
    case when s.ends_on <= (select max(booking_date) from bookings) then
        round(100 * (average_fare / (select average_fare from by_travel where season = 'Ordinary days') - 1), 1)
    end as percent_above_ordinary_days,
    coalesce(bookings, 0) as bookings,
    average_fare_a,
    coalesce(bookings_a, 0) as bookings_a,
    average_fare_b,
    coalesce(bookings_b, 0) as bookings_b,
    coalesce(left_out_of_average, 0) as left_out_of_average,
    s.high_from,
    s.high_to,
    average_fare_high_days,
    bookings_high_days,
    average_fare_by_booking_date,
    coalesce(bookings_by_booking_date, 0) as bookings_by_booking_date,
    coalesce(left_out_by_booking_date, 0) as left_out_by_booking_date
from by_travel
full join by_booking using (season)
left join by_high_days using (season)
left join {{ ref('seasons') }} as s using (season)
