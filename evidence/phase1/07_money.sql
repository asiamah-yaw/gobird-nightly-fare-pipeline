-- Can the money columns be read, and does each total equal its parts?
\echo 'How money is written (9 stands for any run of digits)'
with m as (select file, unnest(array[base_text, tax_text, fee_text, total_text]) as t from sent)
select file,
       coalesce(nullif(regexp_replace(regexp_replace(t, '\d+', '9', 'g'), '9(,9)+', '9,9', 'g'), ''), '(blank)') as written_as,
       count(*), min(t) as example
from m group by 1, 2 order by 1, 3 desc;

\echo 'Rows of B with money that is not a plain number'
select count(*) as rows,
       count(*) filter (where concat(base_text, tax_text, fee_text, total_text) ~ '[A-Z,/]') as rows_not_plain,
       count(*) filter (where total_text <> '' and total_text !~ '^\d+(\.\d+)?$') as total_not_plain
from sent where file = 'B';

\echo 'Base fare that is a placeholder or zero in B (rows)'
select base_text, count(*) as rows, count(*) filter (where total_text = '') as total_also_blank
from rows_ where file = 'B' and coalesce(base, 0) = 0 group by 1 order by 1;

\echo 'Blank totals in B (rows)'
select count(*) filter (where total_text = '') as blank_totals,
       count(*) filter (where total_text = '' and base > 0) as can_be_rebuilt
from rows_ where file = 'B';

\echo 'Bookings with no fare on any copy'
select file, ref, line, base_text, tax_text, fee_text, total_text from bookings where total is null order by 1, 2;

\echo 'Total against base + tax + fee, ordinary bookings (rows). Refunds are in query 08'
with d as (
    select file, abs(total_sent - base - tax - fee) as gap from rows_ where base > 0 and total_sent is not null
)
select file, count(*) as rows, count(*) filter (where gap = 0) as equal,
       count(*) filter (where gap > 0 and gap <= 0.02) as within_2_paisa,
       count(*) filter (where gap > 0.02 and gap <= 1) as within_1_taka,
       count(*) filter (where gap > 1 and gap <= 2) as within_2_taka,
       count(*) filter (where gap > 2) as wrong
from d group by 1 order by 1;

\echo 'The wrong totals: how far from their parts (rows)'
with d as (
    select file, total_sent, base + tax + fee as parts from rows_
    where base > 0 and total_sent is not null and abs(total_sent - base - tax - fee) > 2
)
select file, count(*) as rows, count(*) filter (where total_sent < parts) as total_too_low,
       count(*) filter (where total_sent > parts) as total_too_high,
       round(min(total_sent / parts), 2) as lowest_ratio, round(max(total_sent / parts), 2) as highest_ratio,
       round(sum(total_sent - parts)) as sum_of_gaps
from d group by 1;

\echo 'Bookings of B with an unusable base fare: is the total still there?'
select count(*) as bookings, count(total_sent) as total_was_sent
from bookings where file = 'B' and coalesce(base, 0) = 0;
