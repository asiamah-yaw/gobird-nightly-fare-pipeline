{# Without a booking reference a row cannot be counted once, so it cannot be used at all. #}
{% macro usable_reference() -%}
    booking_ref ~ '^(GB\d{6}|FA-\d{5})$'
{%- endmacro %}
