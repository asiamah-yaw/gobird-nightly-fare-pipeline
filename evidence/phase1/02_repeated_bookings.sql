-- How often is a booking sent more than once, and do the copies agree?
\echo 'Rows, bookings and extra copies'
select file, count(*) as rows, count(distinct ref) as bookings, count(*) - count(distinct ref) as extra_copies
from sent group by 1 order by 1;

\echo 'What differs between the two copies of a repeated booking'
with pairs as (
    select a.file, concat_ws(', ',
        case when a.booked_text <> b.booked_text then 'booking date' end,
        case when a.depart_text <> b.depart_text then 'departure date' end,
        case when a.return_text <> b.return_text then 'return date' end,
        case when a.code_text <> b.code_text or a.name_text <> b.name_text then 'airline' end,
        case when a.from_text <> b.from_text then 'origin' end,
        case when a.to_text <> b.to_text then 'destination' end,
        case when a.cabin_text <> b.cabin_text then 'cabin' end,
        case when a.pax_text <> b.pax_text then 'passengers' end,
        case when a.currency_text <> b.currency_text then 'currency' end,
        case when a.base_text <> b.base_text then 'base fare' end,
        case when a.tax_text <> b.tax_text then 'tax' end,
        case when a.fee_text <> b.fee_text then 'fee' end,
        case when a.total_text <> b.total_text then 'total' end) as differs
    from sent a join sent b on a.file = b.file and a.ref = b.ref and a.line < b.line
)
select file, coalesce(nullif(differs, ''), 'nothing, exact copy') as differs, count(*)
from pairs group by 1, 2 order by 1, 3 desc, 2;
