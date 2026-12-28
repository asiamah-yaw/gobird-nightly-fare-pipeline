-- Consolidator B in the shared shape. Only names change here, and the text is still as sent. Two exceptions:
-- the booking reference is trimmed and in capitals, and files that must not count are left out.
select
    'consolidator_b' as source_system,
    upper(trim(ref)) as booking_ref,
    txn_dt as booking_date_text,
    out_date as departure_date_text,
    in_date as return_date_text,
    carrier as airline_code_text,
    "from" as origin_text,
    "to" as destination_text,
    class_of_service as cabin_text,
    pax as passengers_text,
    ccy as currency_text,
    fare_amount as base_fare_text,
    tax_amount as taxes_text,
    fee_amount as fees_text,
    grand_total as total_fare_text,
    source as sales_channel,
    _landing_id as landing_id,
    _source_file as source_file,
    _line_number as line_number,
    _loaded_at as loaded_at
from {{ source('raw', 'consolidator_b') }}
where _landing_id not in (select landing_id from {{ ref('files_left_out') }})
