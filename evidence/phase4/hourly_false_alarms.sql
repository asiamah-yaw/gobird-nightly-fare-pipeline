-- One line for each row of the first two files: the consolidator, and 1 if the row has a value that is left out of a figure.
select r.source_system, count(q.landing_id)
from staging.int_booking_rows as r
left join (select distinct landing_id, line_number from mart.quarantine where left_out_of <> 'nothing') as q using (landing_id, line_number)
group by r.source_system, r.landing_id, r.line_number
order by r.source_system, r.landing_id, r.line_number;
