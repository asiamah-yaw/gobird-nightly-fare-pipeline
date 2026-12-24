{#
  Use the schema name exactly as written in dbt_project.yml.
  Without this, dbt joins the two names and builds "staging_mart".
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ (custom_schema_name or target.schema) | trim }}
{%- endmacro %}
