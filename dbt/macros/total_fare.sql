{# The total of a booking. A blank total is rebuilt when every part is there. #}
{% macro total_fare() -%}
    coalesce(total_fare_sent, case when base_fare > 0 then base_fare + taxes + fees end)
{%- endmacro %}
