-- People are booking trips on days for which we have not looked up the holidays yet.
-- Add the next Eid or winter to seeds/seasons.csv, then move season_list_complete_until in dbt_project.yml.
{{ config(severity='warn') }}
select max(departure_date) as last_travel_day, '{{ var("season_list_complete_until") }}'::date as list_complete_until
from {{ ref('fct_bookings') }}
having max(departure_date) > '{{ var("season_list_complete_until") }}'::date
