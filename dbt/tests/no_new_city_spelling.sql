-- A spelling we have never seen. Add it to seeds/city_spellings.csv, or the booking stays out of the routes.
{{ config(severity='warn') }}
select source_system, spelling, count(*) as row_count
from (
    select source_system, origin_text as spelling from {{ ref('int_booking_rows') }} where origin_city is null
    union all
    select source_system, destination_text from {{ ref('int_booking_rows') }} where destination_city is null
) as unknown
where trim(spelling) not in ('', 'XXX', 'N/A')      -- how the files say "no value"
group by source_system, spelling
