-- Fails when the middle fare of one day's files is far from what this consolidator usually sends.
-- It finds a whole file in paisa or in dollars, where every row looks fine on its own.
-- It reads the rows before the figures are made, so when it fails the figures keep the last good night.
with fares as (
    select r.source_system, f.file_date, f.is_newest_version, r.total_fare_sent
    from {{ ref('int_booking_rows') }} as r
    join {{ ref('int_files') }} as f using (landing_id)
    where r.currency = 'BDT' and r.total_fare_sent > 0
),

usual as (
    select source_system, percentile_disc(0.5) within group (order by total_fare_sent) as usual_fare
    from fares group by source_system
),

days as (
    select source_system, file_date, count(*) as fares_received,
           percentile_disc(0.5) within group (order by total_fare_sent) as middle_fare
    from fares where is_newest_version group by source_system, file_date
)

select * from days join usual using (source_system)
where middle_fare > usual_fare * {{ var('times_the_usual_fare') }}
   or middle_fare < usual_fare / {{ var('times_the_usual_fare') }}
