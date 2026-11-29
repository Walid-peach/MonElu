with tagged as (
    select v.vote_id, v.dossier_id, v.voted_at::date as vote_date
    from {{ source('raw', 'votes') }} v
    join {{ source('raw', 'dossiers') }} d on d.dossier_uid = v.dossier_id
    where d.has_scrutins and v.voted_at is not null
),

bound as (
    select
        t.vote_id,
        t.vote_date,
        (
            select a.date_acte
            from {{ source('raw', 'dossier_actes') }} a
            join {{ source('raw', 'dossiers') }} d on d.dossier_uid = a.dossier_uid
            where a.dossier_uid = t.dossier_id
              and a.last_seen_at >= d.last_seen_at
              and a.code_acte ~ '^(AN[A-Z0-9]*-DEBATS-(SEANCE|DEC)|CMP-DEBATS-AN-(SEANCE|DEC))$'
              and a.date_acte is not null
              and a.date_acte <= t.vote_date
            order by a.date_acte desc, a.ordinal desc
            limit 1
        ) as bound_date
    from tagged t
)

select vote_id, vote_date, bound_date
from bound
where bound_date is distinct from vote_date
