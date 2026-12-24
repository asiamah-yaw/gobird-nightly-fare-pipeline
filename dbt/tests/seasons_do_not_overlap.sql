-- A travel day in two seasons would be counted twice.
select a.season, b.season as other_season
from {{ ref('seasons') }} as a
join {{ ref('seasons') }} as b on a.season < b.season and a.starts_on <= b.ends_on and b.starts_on <= a.ends_on
