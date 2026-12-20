with latest_dossier_run as (
    select max(last_seen_at) as seen_at from {{ source('raw', 'dossiers') }}
),

tagged as (
    select v.vote_id, v.dossier_id, v.voted_at::date as vote_date
    from {{ source('raw', 'votes') }} v
    join {{ source('raw', 'dossiers') }} d on d.dossier_uid = v.dossier_id
    where d.has_scrutins
      and v.voted_at is not null
      and coalesce(v.changed_at, '-infinity') <= (select seen_at from latest_dossier_run)
)

select t.vote_id, t.dossier_id, t.vote_date
from tagged t
where not exists (
    select 1
    from {{ source('raw', 'dossier_actes') }} a
    join {{ source('raw', 'dossiers') }} d on d.dossier_uid = a.dossier_uid
    where a.dossier_uid = t.dossier_id
      and a.last_seen_at >= d.last_seen_at
      and a.code_acte ~ '^(AN[A-Z0-9]*-DEBATS-(SEANCE|DEC)|CMP-DEBATS-AN-(SEANCE|DEC))$'
      and a.date_acte is not null
      and a.date_acte <= t.vote_date
)
