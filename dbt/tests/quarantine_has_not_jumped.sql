-- Fails when one day's files have far more unusable values than a normal bad day.
{% for source_system, limit in var('quarantine_limit').items() %}
select f.source_system, f.file_date, sum(f.row_count) as rows_received, sum(q.bad_rows) as bad_rows
from {{ ref('int_files') }} as f
join (
    select landing_id, count(distinct line_number) as bad_rows
    from {{ ref('quarantine') }} where left_out_of <> 'nothing' group by landing_id
) as q using (landing_id)
where f.source_system = '{{ source_system }}'
group by f.source_system, f.file_date
having sum(q.bad_rows) * 100.0 / sum(f.row_count) > {{ limit }}
{% if not loop.last %}union all{% endif %}
{% endfor %}
