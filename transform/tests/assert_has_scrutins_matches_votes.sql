select d.dossier_uid, d.has_scrutins
from {{ source('raw', 'dossiers') }} d
where d.has_scrutins is distinct from exists (
    select 1 from {{ source('raw', 'votes') }} v where v.dossier_id = d.dossier_uid
)
