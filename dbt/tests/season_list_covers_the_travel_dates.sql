-- People are booking trips past the end of our season list. Add the next Eid or winter to seeds/seasons.csv.
{{ config(severity='warn') }}
select max(departure_date) as last_travel_day, (select max(ends_on) from {{ ref('seasons') }}) as list_ends_on
from {{ ref('fct_bookings') }}
having max(departure_date) > (select max(ends_on) from {{ ref('seasons') }})
