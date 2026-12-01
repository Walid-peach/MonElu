select
    m.deputy_id,
    m.presence_rate,
    p.presence_rate as view_rate,
    m.total_votes_cast,
    p.votes_cast,
    m.eligible_votes,
    p.eligible_votes as view_eligible_votes
from "postgres"."analytics_marts"."mart_deputy_scorecard" m
join "postgres"."public"."deputy_presence" p using (deputy_id)
where round(coalesce(p.presence_rate, 0), 4) <> m.presence_rate
   or p.votes_cast <> m.total_votes_cast
   or p.eligible_votes <> m.eligible_votes