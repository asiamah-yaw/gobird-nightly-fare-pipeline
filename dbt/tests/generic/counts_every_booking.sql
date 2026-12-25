{# Every booking is in this table exactly once, or counted there as left out. `counted` adds up the table's own columns. #}
{% test counts_every_booking(model, counted) %}
select f.counted, b.bookings
from (select sum({{ counted }}) as counted from {{ model }}) as f,
     (select count(*) as bookings from {{ ref('fct_bookings') }}) as b
where f.counted is distinct from b.bookings
{% endtest %}
