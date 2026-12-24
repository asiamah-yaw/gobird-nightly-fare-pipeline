-- One row for each booking. Repeated copies are counted, not kept.
with usable as (
    select *,
        -- A blank total is rebuilt when every part is there.
        coalesce(total_fare_sent, case when base_fare > 0 then base_fare + taxes + fees end) as total_fare,
        count(*) over (partition by booking_ref) as rows_received,
        row_number() over (
            partition by booking_ref
            order by file_date desc, landing_id desc,     -- the latest file wins
                     num_nonnulls(total_fare_sent, nullif(base_fare, 0), origin_city, destination_city,
                                  cabin_class, departure_date, passengers) desc,   -- then the fullest row
                     line_number desc                     -- then the later line
        ) as preference
    from {{ ref('int_bookings_dated') }}
    where {{ usable_reference() }}
)

select
    booking_ref,
    source_system,
    booking_date,
    booking_date_status,
    departure_date,
    departure_date_status,
    return_date_clear as return_date,
    airline_code,
    origin_city,
    destination_city,
    origin_city || ' to ' || destination_city as route,
    cabin_class,
    passengers,
    currency,
    base_fare,
    taxes,
    fees,
    total_fare,
    case
        when total_fare is null or total_fare = 0 then 'no fare'
        when currency <> 'BDT' then 'other currency'
        when total_fare < 0 then 'refund'
        else 'in average'
    end as fare_use,
    rows_received,
    sales_channel,
    landing_id,
    source_file,
    line_number,
    loaded_at
from usable
where preference = 1
