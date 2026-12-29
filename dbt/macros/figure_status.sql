{#
  After each build, write down for each of Rafiq's three tables whether it can be used. The morning page reads it.
    good         built, and every check on it passed
    held back    not built, because a check before it failed. It shows the last good night.
    do not use   built, but a check on the finished table failed
  A table that must not be used stays so until it is built again and passes.
#}
{% macro write_figure_status() %}
{% if execute and flags.WHICH == 'build' %}
    {% set failed = results | selectattr('status', 'in', ['fail', 'error']) | list %}
    {% set names = failed | map(attribute='node.name') | sort | join(', ') %}
    create schema if not exists test_failures;
    create table if not exists test_failures.figure_status (
        figure text primary key, state text not null, failed_checks text, checked_at timestamptz not null);
    grant select on test_failures.figure_status to morning_page;
    {% for figure in ['average_fare_by_airline', 'popular_routes', 'fares_by_season'] %}
        {% set built = results | selectattr('node.resource_type', 'equalto', 'model') | selectattr('node.name', 'equalto', figure) | list %}
        {% set wrong = [] %}
        {% for r in failed if r.node.resource_type == 'test' and ('model.gobird.' ~ figure) in r.node.depends_on.nodes %}
            {% do wrong.append(r.node.name) %}
        {% endfor %}
        {% set state = 'do not use' if wrong else 'good' if built and built[0].status == 'success' else 'held back' if built else none %}
        {% if state %}
            insert into test_failures.figure_status as before
            values ('{{ figure }}', '{{ state }}', nullif('{{ wrong | sort | join(', ') if wrong else names if state == 'held back' }}', ''), now())
            on conflict (figure) do update
                set state = excluded.state, failed_checks = excluded.failed_checks, checked_at = excluded.checked_at
                where not (before.state = 'do not use' and excluded.state = 'held back');
        {% endif %}
    {% endfor %}
{% endif %}
{% endmacro %}
