-- Bookings on each route, most popular first. Each booking counts once, however often it was sent.
-- It waits for the checks on the values we could not use: {{ ref('quarantine') }}
select
    case when route is not null
         then rank() over (order by route is null, count(*) desc) end as place,
    coalesce(route, 'Destination not given') as route,
    count(*) as bookings,
    count(*) filter (where source_system = 'consolidator_a') as bookings_a,
    count(*) filter (where source_system = 'consolidator_b') as bookings_b,
    sum(rows_received)::bigint as file_rows
from {{ ref('fct_bookings') }}
group by route
