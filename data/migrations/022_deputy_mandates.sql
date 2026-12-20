CREATE TABLE IF NOT EXISTS deputy_mandates (
    mandate_uid TEXT PRIMARY KEY,
    deputy_id TEXT NOT NULL,
    started_on DATE NOT NULL,
    ended_on DATE,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (ended_on IS NULL OR ended_on >= started_on)
);

CREATE INDEX IF NOT EXISTS idx_deputy_mandates_deputy ON deputy_mandates (deputy_id);

ALTER TABLE deputy_mandates ENABLE ROW LEVEL SECURITY;

CREATE OR REPLACE VIEW deputy_stints WITH (security_invoker = true) AS
WITH seats AS (
    SELECT deputy_id,
           COALESCE(started_on::timestamp, '-infinity') AS started_at,
           COALESCE(ended_on::timestamp, 'infinity') AS ended_at
    FROM deputy_mandates
    UNION ALL
    SELECT d.deputy_id,
           COALESCE(d.mandate_start::timestamp, '-infinity'),
           COALESCE(d.mandate_end::timestamp, 'infinity')
    FROM deputies d
    WHERE NOT EXISTS (SELECT 1 FROM deputy_mandates m WHERE m.deputy_id = d.deputy_id)
),
marked AS (
    SELECT *,
           CASE WHEN started_at <= MAX(ended_at) OVER (
               PARTITION BY deputy_id ORDER BY started_at, ended_at
               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
           ) THEN 0 ELSE 1 END AS opens
    FROM seats
),
numbered AS (
    SELECT *, SUM(opens) OVER (PARTITION BY deputy_id ORDER BY started_at, ended_at) AS stint
    FROM marked
)
SELECT deputy_id, MIN(started_at) AS started_at, MAX(ended_at) AS ended_at
FROM numbered
GROUP BY deputy_id, stint;

CREATE OR REPLACE VIEW deputy_presence WITH (security_invoker = true) AS
WITH eligible AS (
    SELECT s.deputy_id, COUNT(v.vote_id) AS votes
    FROM deputy_stints s
    JOIN votes v ON v.voted_at BETWEEN s.started_at AND s.ended_at
    GROUP BY s.deputy_id
),
cast_ AS (
    SELECT p.deputy_id, COUNT(*) AS votes
    FROM vote_positions p
    JOIN votes v ON v.vote_id = p.vote_id
    JOIN deputy_stints s
        ON s.deputy_id = p.deputy_id
        AND v.voted_at BETWEEN s.started_at AND s.ended_at
    GROUP BY p.deputy_id
)
SELECT
    d.deputy_id,
    COALESCE(e.votes, 0) AS eligible_votes,
    COALESCE(c.votes, 0) AS votes_cast,
    COALESCE(c.votes, 0)::numeric / NULLIF(e.votes, 0) AS presence_rate
FROM deputies d
LEFT JOIN eligible e ON e.deputy_id = d.deputy_id
LEFT JOIN cast_ c ON c.deputy_id = d.deputy_id;
