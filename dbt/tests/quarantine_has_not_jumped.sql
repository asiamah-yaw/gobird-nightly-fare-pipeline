-- Fails when one day's files have far more unusable values than a normal bad day.
-- A corrected file from the consolidator settles it.
with bad as (
    select landing_id, count(distinct line_number) as bad_rows
    from {{ ref('quarantine') }} where left_out_of <> 'nothing' group by landing_id
),

days as (
    select f.source_system, f.file_date, sum(f.row_count) as rows_received, sum(coalesce(b.bad_rows, 0)) as bad_rows
    from {{ ref('int_files') }} as f
    left join bad as b using (landing_id)
    where f.is_newest_version
    group by f.source_system, f.file_date
)

select * from days
where {% for source_system, limit in var('quarantine_limit').items() -%}
    (source_system = '{{ source_system }}' and bad_rows * 100.0 / rows_received > {{ limit }}){{ ' or ' if not loop.last }}
{%- endfor %}
