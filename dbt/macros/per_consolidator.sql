{# Average fare and number of bookings: together, and for each consolidator. #}
{% macro average_fares(in_average="fare_use = 'in average'") -%}
    round(avg(total_fare) filter (where {{ in_average }})) as average_fare,
    count(*) filter (where {{ in_average }}) as bookings,
    round(avg(total_fare) filter (where {{ in_average }} and source_system = 'consolidator_a')) as average_fare_a,
    count(*) filter (where {{ in_average }} and source_system = 'consolidator_a') as bookings_a,
    round(avg(total_fare) filter (where {{ in_average }} and source_system = 'consolidator_b')) as average_fare_b,
    count(*) filter (where {{ in_average }} and source_system = 'consolidator_b') as bookings_b
{%- endmacro %}
