{# Without a booking reference a row cannot be counted once, so it cannot be used at all. #}
{% macro usable_reference() -%}
    booking_ref ~ '^(GB\d{6,12}|FA-\d{5,12})$'
{%- endmacro %}

{# The number inside the reference. Compared as text, GB1000000 would come before GB999999. #}
{% macro booking_number() -%}
    case when {{ usable_reference() }} then substring(booking_ref from '\d+$')::bigint end
{%- endmacro %}
