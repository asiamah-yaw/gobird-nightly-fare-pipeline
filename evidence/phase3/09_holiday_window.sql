-- Does the answer depend on where a holiday starts and ends?
-- The first and last day of each published holiday are moved by the same number of days.
create temp table trips as select departure_date, total_fare from mart.fct_bookings where fare_use = 'in average' and departure_date is not null;

\echo 'Average fare above all travel days outside the holidays, in percent, when each holiday is made shorter or longer at both ends'
with sizes as (select generate_series(-2, 6, 2) as extra),
windows as (select extra, season, starts_on - extra as from_day, ends_on + extra as to_day from sizes, staging.seasons where ends_on < '2026-09-05'),
ordinary as (
    select extra, avg(total_fare) as fare from sizes, trips
    where not exists (select 1 from windows w where w.extra = sizes.extra and departure_date between from_day and to_day)
      and not exists (select 1 from staging.seasons s where s.ends_on >= '2026-09-05' and departure_date between s.starts_on - extra and s.ends_on + extra)
    group by extra
)
select case when w.extra = 0 then 'published dates' when w.extra < 0 then -w.extra || ' days shorter' else w.extra || ' days longer' end as each_end,
       max(round(o.fare)) as other_days,
       max(pct) filter (where season like 'Eid-ul-Fitr%') as eid_ul_fitr, max(pct) filter (where season like 'Eid-ul-Azha%') as eid_ul_azha,
       max(pct) filter (where season like 'Winter%') as winter_2025_26
from (select w.extra, w.season, round((100 * (avg(t.total_fare) / o.fare - 1))::numeric, 1) as pct
      from windows w join ordinary o using (extra) join trips t on t.departure_date between w.from_day and w.to_day group by w.extra, w.season, o.fare) w
join ordinary o using (extra) group by w.extra order by w.extra;
