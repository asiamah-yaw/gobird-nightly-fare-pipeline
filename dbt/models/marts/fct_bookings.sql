-- One row for each booking. Repeated copies are counted, not kept.
--
-- A normal run works out only the bookings that may have changed, then replaces them:
--   * bookings in rows that arrived in the last days before our newest row (var arrival_window_days)
--   * bookings with a date that is still unknown, because a new file can settle it
-- It reads every row of those bookings, old and new, so an old file that arrives late cannot win by mistake.
{{ config(materialized='incremental', unique_key='booking_key') }}

{% if is_incremental() %}
with changed as (
    select source_system, booking_ref from {{ ref('int_bookings_dated') }}
    where loaded_at >= (select max(loaded_at) from {{ this }}) - interval '{{ var("arrival_window_days") }} days'
    union
    select source_system, booking_ref from {{ this }} where 'AMBIGUOUS' in (booking_date_status, departure_date_status)
),
{% else %}
with
{% endif %}
usable as (
    select *,
        -- A blank total is rebuilt when every part is there.
        coalesce(total_fare_sent, case when base_fare > 0 then base_fare + taxes + fees end) as total_fare,
        count(*) over (partition by source_system, booking_ref) as rows_received,
        row_number() over (
            partition by source_system, booking_ref
            order by file_date desc, landing_id desc,     -- the latest file wins
                     num_nonnulls(total_fare_sent, nullif(base_fare, 0), origin_city, destination_city,
                                  cabin_class, departure_date, passengers) desc,   -- then the fullest row
                     line_number desc                     -- then the later line
        ) as preference
    from {{ ref('int_bookings_dated') }}
    where {{ usable_reference() }}
    {% if is_incremental() %}
      and (source_system, booking_ref) in (select source_system, booking_ref from changed)
    {% endif %}
)

select
    source_system || ' ' || booking_ref as booking_key,
    booking_ref,
    source_system,
    booking_date,
    booking_date_status,
    departure_date,
    departure_date_status,
    return_date_clear as return_date,
    airline_code,
    -- The name the airline had on the booking date. Before our list began, the first name we know.
    (select h.airline_name from {{ ref('airline_history') }} as h
     where h.airline_code = usable.airline_code
     order by h.dbt_valid_from::date > booking_date, abs(h.dbt_valid_from::date - booking_date) limit 1
    ) as airline_name,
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
        when currency is distinct from 'BDT' then 'other currency'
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
