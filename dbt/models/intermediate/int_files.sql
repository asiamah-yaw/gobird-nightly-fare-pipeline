-- One row for each loaded file: its date, and the days its bookings can be from.
-- A file named with a day holds bookings of that day or a little before it. We allow 20 days. The two readings of a
-- date are at least 27 days apart, so they never both fit. If a clear date in the file lies outside those days, the
-- range grows, and then a two-way date stays unknown when both readings fit.
select
    l.landing_id,
    l.source_system,
    l.source_file,
    least(l.file_date - 20, min(r.booking_date_clear)) as first_booking_date,
    greatest(l.file_date, max(r.booking_date_clear)) as last_booking_date,
    -- A file without a date in its name gets the latest clear booking date inside it.
    coalesce(l.file_date, max(r.booking_date_clear)) as file_date,
    count(*) as row_count,
    -- A file sent again under the same name is a new version. Checks look at the newest one only.
    l.landing_id = max(l.landing_id) over (partition by l.source_file) as is_newest_version
from {{ source('raw', 'landing_log') }} as l
join {{ ref('int_booking_rows') }} as r on r.landing_id = l.landing_id
where l.status = 'loaded'
group by l.landing_id, l.source_system, l.source_file, l.file_date
