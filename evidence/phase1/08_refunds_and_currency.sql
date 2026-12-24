-- Negative fares and other currencies: faults, or not?
\echo 'Signs of base, tax, fee and total (rows)'
select file, sign(base) as base, sign(tax) as tax, sign(fee) as fee, sign(total_sent) as total, count(*)
from rows_ where total_sent is not null and base is not null group by 1, 2, 3, 4, 5 order by 1, 6 desc;

\echo 'Negative rows: does the total equal the negative base, less tax and fee?'
select count(*) as negative_rows, count(distinct ref) as bookings,
       count(*) filter (where abs(total_sent - (base - tax - fee)) <= 0.02) as follow_the_rule,
       string_agg(distinct currency, ', ') as currencies, round(sum(total_sent)) as sum_of_totals
from rows_ where total_sent < 0;

\echo 'Currency as written'
select file, currency_text, count(*) as rows, count(distinct ref) as bookings
from rows_ group by 1, 2 order by 1, 3 desc;

\echo 'Size of the totals by currency (bookings, refunds left out)'
select currency, count(*) as bookings, round(min(total), 2) as lowest,
       round((percentile_cont(0.5) within group (order by total))::numeric) as median,
       round(avg(total)) as average, round(max(total), 2) as highest
from bookings where total > 0 group by 1 order by 1;
