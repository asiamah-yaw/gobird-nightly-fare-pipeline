-- Both consolidators together, one row for each raw row, with each value read on its own.
-- Rules that need other rows, such as settling a two-way date, come in int_bookings_dated.
with sent as (
    select * from {{ ref('stg_consolidator_a') }}
    union all
    select * from {{ ref('stg_consolidator_b') }}
),

dates_read as (
    select
        *,
        {{ read_date('booking_date_text', first='day') }} as booking_day_first,
        {{ read_date('booking_date_text', first='month') }} as booking_month_first,
        {{ read_date('departure_date_text', first='day') }} as departure_day_first,
        {{ read_date('departure_date_text', first='month') }} as departure_month_first,
        {{ read_date('return_date_text', first='day') }} as return_day_first,
        {{ read_date('return_date_text', first='month') }} as return_month_first,
        {{ read_money('base_fare_text') }} as base_fare,
        {{ read_money('taxes_text') }} as taxes,
        {{ read_money('fees_text') }} as fees,
        {{ read_money('total_fare_text') }} as total_fare_sent
    from sent
)

select
    d.*,
    -- A clear date is one with a single possible reading.
    {{ clear_date('booking') }} as booking_date_clear,
    {{ clear_date('departure') }} as departure_date_clear,
    {{ clear_date('return') }} as return_date_clear,
    upper(trim(airline_code_text)) as airline_code,
    origin.city_name as origin_city,
    destination.city_name as destination_city,
    case upper(trim(cabin_text))
        when 'Y' then 'Economy'
        when 'W' then 'Premium Economy'
        when 'J' then 'Business'
        when 'F' then 'First'
        else nullif(trim(cabin_text), '')
    end as cabin_class,
    case lower(trim(passengers_text))
        when 'one' then 1
        when 'two' then 2
        else nullif(substring(passengers_text from '^\s*(\d{1,3})\M')::int, 0)
    end as passengers,
    case when upper(trim(currency_text)) in ('USD', 'US$') then 'USD'
         else nullif(upper(trim(currency_text)), '') end as currency
from dates_read as d
left join {{ ref('city_spellings') }} as origin on origin.spelling = lower(trim(d.origin_text))
left join {{ ref('city_spellings') }} as destination on destination.spelling = lower(trim(d.destination_text))
