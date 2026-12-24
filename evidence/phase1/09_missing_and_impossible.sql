-- Blank, impossible and odd values in the other columns. All counts are rows.
\echo 'Return dates before the departure date, where both are clear'
select file, return_text, count(*) as rows
from rows_
where cardinality(depart_options) = 1 and cardinality(return_options) = 1 and return_options[1] < depart_options[1]
group by 1, 2 order by 3 desc;

\echo 'Rows with a return date that can only be before the first booking date in the file'
select r.file, r.return_options[1] as return_date, f.first as first_booking_date, count(*) as rows
from rows_ r join (select file, min(clear_date) as first from booked group by 1) f using (file)
where cardinality(r.return_options) = 1 and r.return_options[1] < f.first group by 1, 2, 3 order by 1, 2;

\echo 'Passengers as written'
select file, coalesce(nullif(pax_text, ''), '(blank)') as passengers, count(*)
from sent group by 1, 2 order by 1, 3 desc;

\echo 'Cabin as written'
select file, coalesce(nullif(cabin_text, ''), '(blank)') as cabin, count(*),
       round(100.0 * count(*) / sum(count(*)) over (partition by file), 1) as percent
from sent group by 1, 2 order by 1, 3 desc;

\echo 'Departure dates that are blank or impossible'
select file, coalesce(nullif(depart_text, ''), '(blank)') as departure, count(*)
from rows_ where cardinality(depart_options) = 0 group by 1, 2 order by 1, 3 desc;

\echo 'Blank return dates'
select file, count(*) as rows, count(*) filter (where return_text = '') as blank_return,
       round(100.0 * count(*) filter (where return_text = '') / count(*), 1) as percent
from sent group by 1 order by 1;
