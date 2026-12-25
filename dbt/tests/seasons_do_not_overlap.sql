-- A travel day in two seasons would be counted twice.
select a.season, b.season as other_season
from {{ ref('seasons') }} as a
join {{ ref('seasons') }} as b on a.season < b.season and a.high_from <= b.high_to and b.high_from <= a.high_to
union all
select season, 'holiday outside its own high-fare days'
from {{ ref('seasons') }} where starts_on < high_from or ends_on > high_to or starts_on > ends_on
