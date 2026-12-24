-- How are dates written, and how many can be read in two ways?
create temp table dates as
select file, 'booking' as field, booked_text as t, booked_options as options from rows_
union all select file, 'departure', depart_text, depart_options from rows_
union all select file, 'return', return_text, return_options from rows_;

\echo 'Every way a date is written (9 stands for any digit, x for any letter)'
select file, field,
       coalesce(nullif(regexp_replace(regexp_replace(t, '\d', '9', 'g'), '[A-Za-z]', 'x', 'g'), ''), '(blank)') as written_as,
       count(*), min(t) as example
from dates group by 1, 2, 3 order by 1, 2, 4 desc;

\echo 'Dates by number of possible readings. Impossible means it is filled in but is no real date'
select file, field,
       count(*) filter (where cardinality(options) = 1) as one_reading,
       count(*) filter (where cardinality(options) = 2) as two_readings,
       count(*) filter (where t = '') as blank,
       count(*) filter (where t <> '' and cardinality(options) = 0) as impossible,
       string_agg(distinct t, ', ') filter (where t <> '' and cardinality(options) = 0) as impossible_values
from dates group by 1, 2 order by 1, 2;

\echo 'Dates that can only be day first, and dates that can only be month first'
with d as (
    select file, left(regexp_replace(t, '\d', '', 'g'), 1) as separator, regexp_split_to_array(t, '[-/.]') as p
    from dates where t ~ '^\d\d[-/.]\d\d[-/.]\d{2,4}$'
)
select file, separator,
       count(*) filter (where p[1]::int > 12) as only_day_first,
       count(*) filter (where p[2]::int > 12) as only_month_first
from d group by 1, 2 order by 1, 2;
