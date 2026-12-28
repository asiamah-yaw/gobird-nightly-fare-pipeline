-- Consolidator A in the shared shape. Only names change here, and the text is still as sent. Two exceptions:
-- the booking reference is trimmed and in capitals, and files that must not count are left out.
select
    'consolidator_a' as source_system,
    upper(trim(booking_id)) as booking_ref,
    booking_date as booking_date_text,
    depart_date as departure_date_text,
    return_date as return_date_text,
    airline_code as airline_code_text,
    origin_city as origin_text,
    destination_city as destination_text,
    cabin_class as cabin_text,
    passengers as passengers_text,
    currency as currency_text,
    base_fare as base_fare_text,
    taxes as taxes_text,
    surcharges as fees_text,
    total_fare as total_fare_text,
    channel as sales_channel,
    _landing_id as landing_id,
    _source_file as source_file,
    _line_number as line_number,
    _loaded_at as loaded_at
from {{ source('raw', 'consolidator_a') }}
where _landing_id not in (select landing_id from {{ ref('files_left_out') }})
