-- A file that was cut off at the end of a line looks fine, but most of the day is missing.
-- It warns when a whole day has less than a quarter of the usual bookings. The quietest of 445 real days had 28 percent
-- (evidence/phase8/09_short_and_corrected_files.txt). Only a warning: a quiet day can be real, and the rows that came are right.
{{ config(severity='warn') }}
with usual as (
    select source_system, percentile_disc(0.5) within group (order by bookings) as usual_rows
    from (
        select source_system, booking_date, count(distinct booking_ref) as bookings
        from {{ ref('int_bookings_dated') }} where booking_date is not null group by source_system, booking_date
    ) as d
    group by source_system having count(*) >= 5     -- too few days say nothing about what is usual
),

days as (
    select source_system, file_date, sum(row_count) as rows_received,
           max(file_date) over (partition by source_system) as newest_day
    from {{ ref('int_files') }}
    where source_file ~ '_\d{4}-\d\d-\d\d' and is_newest_version
    group by source_system, file_date
    having bool_or(source_file !~ 'T\d\d\.csv$') or count(*) = 24       -- a day whose hours are still coming is not short
)

select source_system, file_date, rows_received, usual_rows
from days join usual using (source_system)
where rows_received < usual_rows / 4.0 and file_date > newest_day - 3   -- after three days everybody knows
