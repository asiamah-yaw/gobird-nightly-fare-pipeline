-- Loaded before every query here. Makes temporary helpers that vanish at the end.
-- Nothing in the raw tables is changed.
\set ON_ERROR_STOP on
\pset footer off
\pset null '(null)'
set client_min_messages = warning;

-- Text to a number. "BDT 4,301.53", "BDT4302" and "BDT 6,911/-" all work. "TBA" and "BDT --" give null.
create function pg_temp.money(t text) returns numeric immutable language sql as $$
    select case when cleaned ~ '^-?\d+(\.\d+)?$' then cleaned::numeric end
    from (select regexp_replace(t, 'BDT|,|/-|\s', '', 'g') as cleaned) x
$$;

create function pg_temp.real_date(y int, m int, d int) returns date immutable language plpgsql as $$
begin
    return make_date(y, m, d);
exception when others then
    return null;
end $$;

-- Every real date a text could mean: none, one or two. The day-first reading comes first.
create function pg_temp.readings(t text) returns date[] immutable language plpgsql as $$
declare
    p text[];
    a date;
    b date;
begin
    if t ~ '^\d{4}-\d\d-\d\d$' then
        a := pg_temp.real_date(left(t, 4)::int, substr(t, 6, 2)::int, right(t, 2)::int);
    elsif t ~ '^\d{8}$' then
        a := pg_temp.real_date(left(t, 4)::int, substr(t, 5, 2)::int, right(t, 2)::int);
    elsif t ~ '^\d\d-[A-Za-z]{3}-\d{4}$' then
        a := to_date(t, 'DD-Mon-YYYY');
    elsif t ~ '^\d\d\.\d\d\.\d\d$' then
        p := string_to_array(t, '.');
        a := pg_temp.real_date(2000 + p[3]::int, p[2]::int, p[1]::int);
    elsif t ~ '^\d\d[-/]\d\d[-/]\d{4}$' then
        p := regexp_split_to_array(t, '[-/]');
        a := pg_temp.real_date(p[3]::int, p[2]::int, p[1]::int);
        b := pg_temp.real_date(p[3]::int, p[1]::int, p[2]::int);
        if b = a then b := null; end if;
    end if;
    return array_remove(array[a, b], null);
end $$;

-- One name for each city, from the spellings of A and the airport codes of B.
create temp table city (spelling text primary key, city text not null);
insert into city values
    ('dhaka', 'Dhaka'), ('dacca', 'Dhaka'), ('dac', 'Dhaka'),
    ('chattogram', 'Chattogram'), ('chittagong', 'Chattogram'), ('cgp', 'Chattogram'),
    ('sylhet', 'Sylhet'), ('zyl', 'Sylhet'),
    ('cox''s bazar', 'Cox''s Bazar'), ('coxs bazar', 'Cox''s Bazar'), ('cox bazar', 'Cox''s Bazar'), ('cxb', 'Cox''s Bazar'),
    ('dubai', 'Dubai'), ('dxb', 'Dubai'),
    ('riyadh', 'Riyadh'), ('riyad', 'Riyadh'), ('ruh', 'Riyadh'),
    ('doha', 'Doha'), ('doh', 'Doha'),
    ('abu dhabi', 'Abu Dhabi'), ('abudhabi', 'Abu Dhabi'), ('auh', 'Abu Dhabi'),
    ('jeddah', 'Jeddah'), ('jedda', 'Jeddah'), ('jed', 'Jeddah'),
    ('singapore', 'Singapore'), ('sin', 'Singapore'),
    ('colombo', 'Colombo'), ('cmb', 'Colombo'),
    ('kathmandu', 'Kathmandu'), ('ktm', 'Kathmandu'),
    ('bangkok', 'Bangkok'), ('bkk', 'Bangkok'),
    ('kuala lumpur', 'Kuala Lumpur'), ('kl', 'Kuala Lumpur'), ('kul', 'Kuala Lumpur'),
    ('chennai', 'Chennai'), ('madras', 'Chennai'), ('maa', 'Chennai'),
    ('kolkata', 'Kolkata'), ('calcutta', 'Kolkata'), ('ccu', 'Kolkata'),
    ('delhi', 'Delhi'), ('new delhi', 'Delhi'), ('del', 'Delhi');

-- Both files side by side, as sent.
create temp table sent as
select 'A' as file, booking_id as ref, right(booking_id, 6)::int as ref_number, _line_number as line,
       booking_date as booked_text, depart_date as depart_text, return_date as return_text,
       airline_code as code_text, airline_name as name_text,
       origin_city as from_text, destination_city as to_text,
       cabin_class as cabin_text, passengers as pax_text, currency as currency_text,
       base_fare as base_text, taxes as tax_text, surcharges as fee_text, total_fare as total_text
from raw.consolidator_a
union all
select 'B', ref, right(ref, 5)::int, _line_number, txn_dt, out_date, in_date, carrier, null, "from", "to",
       class_of_service, pax, ccy, fare_amount, tax_amount, fee_amount, grand_total
from raw.consolidator_b;

-- The same rows with the value each text means.
create temp table rows_ as
select s.*,
       upper(trim(code_text)) as airline,
       o.city as origin,
       d.city as destination,
       case when upper(currency_text) in ('USD', 'US$') then 'USD' else currency_text end as currency,
       pg_temp.money(base_text) as base,
       pg_temp.money(tax_text) as tax,
       pg_temp.money(fee_text) as fee,
       pg_temp.money(total_text) as total_sent,
       pg_temp.readings(booked_text) as booked_options,
       pg_temp.readings(depart_text) as depart_options,
       pg_temp.readings(return_text) as return_options
from sent s
left join city o on o.spelling = lower(trim(from_text))
left join city d on d.spelling = lower(trim(to_text));

-- A two-way booking date is settled only when exactly one reading fits.
-- File A: between the latest clear date at or below its booking number and the earliest at or above it.
-- File B: inside the clear dates of the file, because its numbers are not in date order.
create temp table booked as
with clear as (
    select *, case when cardinality(booked_options) = 1 then booked_options[1] end as clear_date
    from rows_
), fenced as (
    select file, line, booked_options, clear_date,
           case file when 'A' then max(clear_date) over (partition by file order by ref_number)
                     else min(clear_date) over (partition by file) end as low,
           case file when 'A' then min(clear_date) over (partition by file order by ref_number desc)
                     else max(clear_date) over (partition by file) end as high
    from clear
)
select file, line, clear_date, low, high,
       (select array_agg(x) from unnest(booked_options) x where x between low and high) as fits
from fenced;

create temp table every_row as
select r.*,
       coalesce(b.clear_date, case when cardinality(b.fits) = 1 then b.fits[1] end) as booked_on,
       case when b.clear_date is not null then 'CLEAR'
            when cardinality(b.fits) = 1 then 'INFERRED'
            else 'AMBIGUOUS' end as booked_status,
       -- A blank total is rebuilt from its parts when every part is usable.
       coalesce(total_sent, case when base > 0 then base + tax + fee end) as total,
       (total_sent is not null)::int + (coalesce(base, 0) > 0)::int
         + (origin is not null)::int + (destination is not null)::int
         + (cabin_text <> '')::int + (cardinality(depart_options) > 0)::int
         + (pax_text ~ '^[1-9]')::int as filled_fields
from rows_ r
join booked b using (file, line);

-- One row for each booking: the most complete copy, then the later line.
create temp table bookings as
select distinct on (file, ref) *
from every_row
order by file, ref, filled_fields desc, line desc;
analyze;
