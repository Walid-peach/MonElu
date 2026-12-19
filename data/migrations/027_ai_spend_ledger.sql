CREATE TABLE IF NOT EXISTS ai_spend_months (
    month           DATE PRIMARY KEY CHECK (month = date_trunc('month', month)::date),
    ceiling_micros  BIGINT NOT NULL CHECK (ceiling_micros > 0 AND ceiling_micros <= 10000000),
    reserved_micros BIGINT NOT NULL DEFAULT 0 CHECK (reserved_micros >= 0),
    spent_micros    BIGINT NOT NULL DEFAULT 0 CHECK (spent_micros >= 0),
    CONSTRAINT ai_spend_months_within_ceiling CHECK (reserved_micros + spent_micros <= ceiling_micros)
);

CREATE TABLE IF NOT EXISTS ai_spend_calls (
    call_id             UUID PRIMARY KEY,
    month               DATE NOT NULL REFERENCES ai_spend_months (month),
    purpose             TEXT NOT NULL,
    provider            TEXT NOT NULL,
    model               TEXT NOT NULL,
    max_micros          BIGINT NOT NULL CHECK (max_micros > 0),
    state               TEXT NOT NULL DEFAULT 'reserved'
                        CHECK (state IN ('reserved', 'settled', 'charged_max', 'reconciled')),
    settled_micros      BIGINT CHECK (settled_micros >= 0 AND settled_micros <= max_micros),
    provider_request_id TEXT,
    prompt_tokens       INTEGER CHECK (prompt_tokens >= 0),
    completion_tokens   INTEGER CHECK (completion_tokens >= 0),
    reserved_at         TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    settled_at          TIMESTAMPTZ,
    CHECK ((state = 'reserved') = (settled_micros IS NULL)),
    CHECK ((state = 'reserved') = (settled_at IS NULL)),
    CHECK (state <> 'reconciled' OR (prompt_tokens IS NOT NULL AND completion_tokens IS NOT NULL))
);

CREATE INDEX IF NOT EXISTS idx_ai_spend_calls_open ON ai_spend_calls (reserved_at) WHERE state = 'reserved';
CREATE INDEX IF NOT EXISTS idx_ai_spend_calls_provider_request ON ai_spend_calls (provider_request_id);

CREATE TABLE IF NOT EXISTS ai_spend_refusals (
    day       DATE NOT NULL,
    purpose   TEXT NOT NULL,
    refusals  INTEGER NOT NULL CHECK (refusals > 0),
    PRIMARY KEY (day, purpose)
);

ALTER TABLE ai_spend_months   ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_spend_calls    ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_spend_refusals ENABLE ROW LEVEL SECURITY;
