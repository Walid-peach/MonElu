CREATE TABLE IF NOT EXISTS releases (
    release_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id       BIGINT NOT NULL UNIQUE REFERENCES ingestion_runs (run_id),
    published_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    row_counts   JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS release_deletions (
    release_id BIGINT NOT NULL REFERENCES releases (release_id),
    table_name TEXT NOT NULL,
    row_key    JSONB NOT NULL,
    row_data   JSONB NOT NULL,
    PRIMARY KEY (release_id, table_name, row_key)
);

CREATE INDEX IF NOT EXISTS idx_releases_published_at ON releases (published_at DESC);

ALTER TABLE releases          ENABLE ROW LEVEL SECURITY;
ALTER TABLE release_deletions ENABLE ROW LEVEL SECURITY;

ALTER TABLE deputies        ADD COLUMN IF NOT EXISTS last_release_id BIGINT NOT NULL DEFAULT 0;
ALTER TABLE deputy_mandates ADD COLUMN IF NOT EXISTS last_release_id BIGINT NOT NULL DEFAULT 0;
ALTER TABLE votes           ADD COLUMN IF NOT EXISTS last_release_id BIGINT NOT NULL DEFAULT 0;
ALTER TABLE vote_positions  ADD COLUMN IF NOT EXISTS last_release_id BIGINT NOT NULL DEFAULT 0;
ALTER TABLE vote_amendments ADD COLUMN IF NOT EXISTS last_release_id BIGINT NOT NULL DEFAULT 0;
ALTER TABLE vote_articles   ADD COLUMN IF NOT EXISTS last_release_id BIGINT NOT NULL DEFAULT 0;
ALTER TABLE vote_bills      ADD COLUMN IF NOT EXISTS last_release_id BIGINT NOT NULL DEFAULT 0;
ALTER TABLE dossiers        ADD COLUMN IF NOT EXISTS last_release_id BIGINT NOT NULL DEFAULT 0;
ALTER TABLE dossier_actes   ADD COLUMN IF NOT EXISTS last_release_id BIGINT NOT NULL DEFAULT 0;
ALTER TABLE agenda_items    ADD COLUMN IF NOT EXISTS last_release_id BIGINT NOT NULL DEFAULT 0;
