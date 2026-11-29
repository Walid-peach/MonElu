with actes as (
    select a.dossier_uid, a.acte_uid, a.parent_uid, a.depth, a.ordinal
    from {{ source('raw', 'dossier_actes') }} a
    join {{ source('raw', 'dossiers') }} d on d.dossier_uid = a.dossier_uid
    where a.last_seen_at >= d.last_seen_at
),

bad_ordinals as (
    select dossier_uid, null as acte_uid, 'ordinals are not 0..n-1' as problem
    from actes
    group by dossier_uid
    having min(ordinal) <> 0
        or max(ordinal) <> count(*) - 1
        or count(distinct ordinal) <> count(*)
),

bad_root as (
    select dossier_uid, acte_uid, 'top-level acte below depth 0' as problem
    from actes
    where parent_uid is null and depth <> 0
),

bad_parent as (
    select child.dossier_uid, child.acte_uid, 'parent is not the nearest earlier acte one level up' as problem
    from actes child
    where child.parent_uid is distinct from (
        select earlier.acte_uid
        from {{ source('raw', 'dossier_actes') }} earlier
        join {{ source('raw', 'dossiers') }} d on d.dossier_uid = earlier.dossier_uid
        where earlier.dossier_uid = child.dossier_uid
          and earlier.last_seen_at >= d.last_seen_at
          and earlier.depth = child.depth - 1
          and earlier.ordinal < child.ordinal
        order by earlier.ordinal desc
        limit 1
    )
)

select * from bad_ordinals
union all select * from bad_root
union all select * from bad_parent
