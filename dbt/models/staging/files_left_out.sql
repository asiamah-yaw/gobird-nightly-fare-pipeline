-- Loaded files whose rows stay in raw but count in no figure. A view, so it is right the moment a file arrives.
--   * a person took the file out
--   * the consolidator sent that day or hour again. The file we saw last under a name replaces the earlier ones, so a
--     booking they removed is gone here too. Only names with a day in them: a file without one may hold new days only.
with seen as (
    select l.source_file, l.content_sha256, max(l.landing_id) as last_seen
    from {{ source('raw', 'landing_log') }} as l
    where l.status in ('loaded', 'skipped') and l.file_date is not null
      and l.content_sha256 not in (select content_sha256 from {{ source('raw', 'landing_log') }}
                                   join {{ source('raw', 'withdrawn_files') }} using (landing_id))
    group by l.source_file, l.content_sha256
)

select landing_id, 'taken out by a person' as why
from {{ source('raw', 'withdrawn_files') }}
union all
select l.landing_id, 'replaced by a newer file with the same name'
from {{ source('raw', 'landing_log') }} as l
join seen using (source_file, content_sha256)
where l.status = 'loaded' and exists (select from seen as s where s.source_file = l.source_file and s.last_seen > seen.last_seen)
