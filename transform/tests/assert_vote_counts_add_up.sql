with recorded as (
    select
        vote_id,
        count(*) filter (where position = 'pour') as pour,
        count(*) filter (where position = 'contre') as contre,
        count(*) filter (where position = 'abstention') as abstention
    from {{ source('raw', 'vote_positions') }}
    group by vote_id
)

select v.vote_id, 'total_voters is not pour + contre + abstentions' as problem
from {{ source('raw', 'votes') }} v
where v.total_voters is distinct from v.votes_for + v.votes_against + v.abstentions

union all

select v.vote_id, 'more recorded positions than the AN counted' as problem
from {{ source('raw', 'votes') }} v
join recorded r using (vote_id)
where r.pour > v.votes_for or r.contre > v.votes_against or r.abstention > v.abstentions

union all

select v.vote_id, 'result contradicts the required majority' as problem
from {{ source('raw', 'votes') }} v
where v.suffrages_requis is not null
  and (v.result = 'adopté') is distinct from (v.votes_for >= v.suffrages_requis)

union all

select v.vote_id, 'result contradicts the count' as problem
from {{ source('raw', 'votes') }} v
where v.suffrages_requis is null
  and coalesce(v.scrutin_kind, 'autre') <> 'motion'
  and (v.result = 'adopté') is distinct from (v.votes_for > v.votes_against)
