with deputies as (
    select * from "postgres"."analytics_staging"."stg_deputies"
),

positions as (
    select * from "postgres"."analytics_staging"."stg_vote_positions"
),

votes as (
    select * from "postgres"."analytics_staging"."stg_votes"
),

-- Deputies are re-upserted on every successful ingestion run, recess or not
-- (see transform/models/staging/sources.yml), so their ingested_at is the
-- cron-death detector. stg_vote_positions.ingested_at only advances when a
-- new vote falls inside the cron's --since window, which legitimately
-- stalls for 30+ days during a parliamentary recess (MON-231).
last_ingested as (
    select max(ingested_at) as ingested_at from "postgres"."analytics_staging"."stg_deputies"
),

stints as (
    select * from "postgres"."analytics_staging"."stg_deputy_stints"
),

mandate_votes as (
    select
        s.deputy_id,
        v.vote_id,
        v.vote_type,
        date_trunc('day', v.voted_at) as voting_day
    from stints s
    join votes v on v.voted_on between s.started_at::date and s.ended_at::date
),

eligible as (
    select
        deputy_id,
        count(*)                                   as votes,
        count(*) filter (where vote_type = 'sps')  as solennels,
        count(distinct voting_day)                 as voting_days
    from mandate_votes
    group by deputy_id
),

deputy_stats as (
    select
        p.deputy_id,
        count(*)                                              as votes_cast,
        count(*) filter (where p.position = 'pour')          as votes_pour,
        count(*) filter (where p.position = 'contre')        as votes_contre,
        count(*) filter (where p.position = 'abstention')    as votes_abstention,
        count(*) filter (where p.position = 'nonvotant')     as votes_nonvotant,
        count(*) filter (
            where p.position in ('pour', 'contre', 'abstention')
        )                                                     as votes_expressed,
        count(*) filter (where mv.vote_type = 'sps')          as solennels_cast,
        count(distinct mv.voting_day)                         as voting_days_present
    from positions p
    join mandate_votes mv
        on mv.deputy_id = p.deputy_id
        and mv.vote_id = p.vote_id
    group by p.deputy_id
),

final as (
    select
        d.deputy_id,
        d.full_name,
        d.first_name,
        d.last_name,
        d.party,
        d.department,
        d.mandate_started_at,
        d.mandate_ended_at,
        d.photo_url,
        d.is_active,

        -- vote counts
        coalesce(s.votes_cast, 0)                            as total_votes_cast,
        coalesce(s.votes_pour, 0)                            as total_pour,
        coalesce(s.votes_contre, 0)                          as total_contre,
        coalesce(s.votes_abstention, 0)                      as total_abstention,
        coalesce(s.votes_nonvotant, 0)                       as total_nonvotant,
        coalesce(e.votes, 0)                                 as eligible_votes,

        case
            when e.votes > 0
            then round(coalesce(s.votes_cast, 0)::numeric / e.votes, 4)
            else 0
        end                                                  as presence_rate,

        -- pour/abstention percentages use expressed positions only
        -- (pour + contre + abstention) — nonVotant is presence, not an opinion.
        case
            when coalesce(s.votes_expressed, 0) > 0
            then round(s.votes_pour::numeric / s.votes_expressed, 4)
            else 0
        end                                                  as votes_for_pct,

        case
            when coalesce(s.votes_expressed, 0) > 0
            then round(s.votes_abstention::numeric / s.votes_expressed, 4)
            else 0
        end                                                  as abstention_pct,

        coalesce(s.solennels_cast, 0)                        as total_solennels_cast,
        coalesce(e.solennels, 0)                             as eligible_solennels,
        case
            when e.solennels > 0
            then round(coalesce(s.solennels_cast, 0)::numeric / e.solennels, 4)
            else 0
        end                                                  as solennel_participation_rate,

        coalesce(s.voting_days_present, 0)                   as total_voting_days_present,
        coalesce(e.voting_days, 0)                           as eligible_voting_days,
        case
            when e.voting_days > 0
            then round(coalesce(s.voting_days_present, 0)::numeric / e.voting_days, 4)
            else 0
        end                                                  as voting_days_rate,

        -- metadata: last deputies ingest, not query time or vote-positions
        -- ingest (see last_ingested above) - makes the recency test meaningful
        -- year-round, including during a recess (MON-231)
        l.ingested_at                                        as updated_at

    from deputies d
    left join deputy_stats s on d.deputy_id = s.deputy_id
    left join eligible e on d.deputy_id = e.deputy_id
    cross join last_ingested l
)

select * from final