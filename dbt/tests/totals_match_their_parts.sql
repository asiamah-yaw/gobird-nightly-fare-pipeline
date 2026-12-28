-- Warns when many totals of one file do not match base fare, taxes and fees. These totals are in the average as they were sent.
-- On the worst real day it was 4.1 percent of the bookings (evidence/phase8/09_short_and_corrected_files.txt).
{{ config(severity='warn') }}
select f.source_system, f.source_file, f.row_count, count(*) as totals_that_do_not_match
from {{ ref('quarantine') }} as q
join {{ ref('int_files') }} as f using (landing_id)
where q.reason = 'total does not match its parts' and f.is_newest_version
group by f.source_system, f.source_file, f.row_count
having count(*) > 0.1 * f.row_count and count(*) > 2       -- one row is a lot in a small hourly file
