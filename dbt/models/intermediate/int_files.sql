-- One row for each loaded file: its date, and the range of its clear booking dates.
select
    l.landing_id,
    l.source_system,
    l.source_file,
    min(r.booking_date_clear) as first_booking_date,
    max(r.booking_date_clear) as last_booking_date,
    -- A file without a date in its name gets the latest clear booking date inside it.
    coalesce(l.file_date, max(r.booking_date_clear)) as file_date,
    count(*) as row_count
from {{ source('raw', 'landing_log') }} as l
join {{ ref('int_booking_rows') }} as r on r.landing_id = l.landing_id
where l.status = 'loaded'
group by l.landing_id, l.source_system, l.source_file, l.file_date
