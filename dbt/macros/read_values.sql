{#
  How a text becomes a date or a number. Every rule is written once, here.

  A date is read twice: day first and month first. Formats with only one possible
  order give the same answer both times. A date that does not exist gives null.
#}

{% macro real_date(year, month, day) -%}
    case when pg_input_is_valid({{ year }} || '-' || {{ month }} || '-' || {{ day }}, 'date')
         then ({{ year }} || '-' || {{ month }} || '-' || {{ day }})::date end
{%- endmacro %}

{% macro read_date(text, first) -%}
    {%- set day, month = (1, 4) if first == 'day' else (4, 1) -%}
    case
        when {{ text }} ~ '^\d{4}-\d\d-\d\d$'
            then {{ real_date('left(' ~ text ~ ', 4)', 'substr(' ~ text ~ ', 6, 2)', 'right(' ~ text ~ ', 2)') }}
        when {{ text }} ~ '^\d{8}$'
            then {{ real_date('left(' ~ text ~ ', 4)', 'substr(' ~ text ~ ', 5, 2)', 'right(' ~ text ~ ', 2)') }}
        when {{ text }} ~ '^\d\d-[A-Za-z]{3}-\d{4}$' and pg_input_is_valid({{ text }}, 'date')
            then {{ text }}::date
        -- Dates with dots are day first. The findings show 910 that can only be, and none the other way.
        when {{ text }} ~ '^\d\d\.\d\d\.\d\d$'
            then {{ real_date("'20' || right(" ~ text ~ ', 2)', 'substr(' ~ text ~ ', 4, 2)', 'left(' ~ text ~ ', 2)') }}
        when {{ text }} ~ '^\d\d([-/])\d\d\1\d{4}$'
            then {{ real_date('right(' ~ text ~ ', 4)',
                              'substr(' ~ text ~ ', ' ~ month ~ ', 2)',
                              'substr(' ~ text ~ ', ' ~ day ~ ', 2)') }}
    end
{%- endmacro %}

{# "BDT 4,301.53", "BDT4302" and "BDT 6,911/-" become numbers. "TBA", "BDT --" and blank become null. #}
{% macro read_money(text) -%}
    {%- set digits = "regexp_replace(" ~ text ~ ", 'BDT|,|/-|\\s', '', 'g')" -%}
    case when {{ digits }} ~ '^-?\d+(\.\d+)?$' then ({{ digits }})::numeric end
{%- endmacro %}

{# One reading, or two readings that agree. Two different readings give null. #}
{% macro clear_date(name) -%}
    case when coalesce({{ name }}_day_first, {{ name }}_month_first)
              = coalesce({{ name }}_month_first, {{ name }}_day_first)
         then coalesce({{ name }}_day_first, {{ name }}_month_first) end
{%- endmacro %}

{# The reading that lies between two dates, but only when the other one does not. #}
{% macro only_reading_between(name, earliest, latest) -%}
    case
        when ({{ name }}_day_first between {{ earliest }} and {{ latest }})
             and not ({{ name }}_month_first between {{ earliest }} and {{ latest }}) then {{ name }}_day_first
        when ({{ name }}_month_first between {{ earliest }} and {{ latest }})
             and not ({{ name }}_day_first between {{ earliest }} and {{ latest }}) then {{ name }}_month_first
    end
{%- endmacro %}

{# How we know the date: CLEAR, INFERRED from other dates, AMBIGUOUS, or MISSING. #}
{% macro date_status(name) -%}
    case
        when {{ name }}_date_clear is not null then 'CLEAR'
        when {{ name }}_date is not null then 'INFERRED'
        when {{ name }}_day_first is not null then 'AMBIGUOUS'
        else 'MISSING'
    end
{%- endmacro %}
