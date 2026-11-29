select d.dossier_uid, d.has_scrutins
from "postgres"."public"."dossiers" d
where d.has_scrutins is distinct from exists (
    select 1 from "postgres"."public"."votes" v where v.dossier_id = d.dossier_uid
)