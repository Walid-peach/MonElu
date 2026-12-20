with latest_dossier_run as (
    select max(last_seen_at) as seen_at from {{ source('raw', 'dossiers') }}
)

select d.dossier_uid, d.has_scrutins, 'a vote the latest dossier run saw names it' as problem
from {{ source('raw', 'dossiers') }} d
where not d.has_scrutins
  and exists (
      select 1
      from {{ source('raw', 'votes') }} v
      where v.dossier_id = d.dossier_uid
        and coalesce(v.changed_at, '-infinity') <= (select seen_at from latest_dossier_run)
  )

union all

select d.dossier_uid, d.has_scrutins, 'no vote names it' as problem
from {{ source('raw', 'dossiers') }} d
where d.has_scrutins
  and not exists (
      select 1 from {{ source('raw', 'votes') }} v where v.dossier_id = d.dossier_uid
  )
  and not exists (
      select 1
      from {{ source('raw', 'votes') }} v
      where v.changed_at > (select seen_at from latest_dossier_run)
  )
