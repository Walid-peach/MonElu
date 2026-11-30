select p.deputy_id, count(*) as positions, min(v.voted_at) as first_vote, max(v.voted_at) as last_vote
from {{ source('raw', 'vote_positions') }} p
join {{ source('raw', 'votes') }} v using (vote_id)
where not exists (
    select 1
    from {{ source('raw', 'deputy_stints') }} s
    where s.deputy_id = p.deputy_id
      and (v.voted_at at time zone 'Europe/Paris')::date
          between s.started_at::date and s.ended_at::date
)
group by p.deputy_id
