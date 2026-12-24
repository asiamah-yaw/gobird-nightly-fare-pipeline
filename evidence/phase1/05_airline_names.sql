-- One airline, many spellings: what does that do to "average fare by airline"?
\echo 'Spellings in file A against real airlines'
select count(distinct code_text) as code_spellings, count(distinct airline) as codes,
       count(distinct name_text) as name_spellings,
       count(*) filter (where code_text <> airline) as rows_with_untidy_code
from rows_ where file = 'A';

\echo 'Every name used for each code'
select airline, count(distinct name_text) as names, string_agg(distinct name_text, ' | ') as spellings
from rows_ where file = 'A' group by 1 order by 1;

\echo 'Airline codes that only one of the two files has'
select count(*) from (
    select airline from rows_ group by 1 having count(distinct file) = 1) x;

\echo 'File A average fare by spelling: lowest and highest line for the same airline (bookings, BDT, no refunds)'
with s as (
    select airline, name_text, avg(total) as fare
    from bookings where file = 'A' and currency = 'BDT' and total > 0 group by 1, 2
)
select airline, count(*) as lines_in_the_table, round(min(fare)) as lowest_line, round(max(fare)) as highest_line,
       round(100 * (max(fare) / min(fare) - 1), 1) as gap_percent
from s group by 1 order by 5 desc;

\echo 'What is untidy about the codes in file A (rows)'
select count(*) filter (where code_text <> trim(code_text)) as with_spaces_around,
       count(*) filter (where trim(code_text) <> airline) as not_all_capitals
from rows_ where file = 'A';
