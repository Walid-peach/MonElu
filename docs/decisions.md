# MonÉlu — Architecture Decision Records

This file documents real architectural decisions made during the build.
Every future development session should read this file first before writing any code.
If a decision contradicts the original CLAUDE.md spec, this file takes precedence.

---

## ADR-001 — No Kafka, no Spark Streaming
**Date:** Phase 5
**Status:** Final

**Decision:** Kafka + Spark Structured Streaming removed from the architecture.
Replaced by Airflow DAG polling every 5 minutes on session days.

**Reason:** The AN data source publishes static ZIP exports updated every few
minutes — not a real event stream. Kafka solves problems MonÉlu doesn't have:
- One producer, one consumer — no fan-out needed
- Data is reproducible from AN — no need for message replay
- 2-3 vote events per hour — Spark is designed for millions/second

Using Kafka + Spark would be simulated streaming over a batch source.
Airflow polling is the architecturally honest choice.

**Impact on Terraform:** Remove the Kafka/MSK module from infra/.
Do not add it back unless streaming is explicitly re-scoped.

---

## ADR-002 — Phase 5 vote alerts deferred
**Date:** Phase 5
**Status:** Deferred — will build when real users exist

**Decision:** The full alert system (SendGrid emails, subscription confirmation,
Airflow alert DAG) is not built. The database schema (subscriptions +
alert_log tables) is ready. A stub FastAPI endpoint exists at POST /alerts/subscribe.

**Reason:** Zero subscribers at this stage. The engineering investment is not
justified before real user demand. GitHub PR #[number] is left open and labeled
deferred.

**Trigger to build:** First real user asks for alerts, or monelu.fr is live
with real traffic.

**Correction (2026-09-22, ADR-040):** the inventory below is stale.
`subscriptions` and `alert_log` do **not** exist in `data/migrations/` and were never applied to any database, and there is no `POST /alerts/subscribe` stub in `api/`.
Treat the list as a design sketch, not as deployed state - resuming alerts starts with a migration, not with a schema that is already there.
ADR-040 also narrows this ADR: it forbids *scheduled or bulk* dispatch, and permits transactional authentication mail.
That permission is not an argument for building alerts; the hold on #359 stands on its own terms.

**What's ready when we resume:**
- subscriptions + alert_log tables in Postgres (claimed migrated to prod - see the correction above; they do not exist)
- Full implementation spec exists in this conversation history
- SendGrid free tier: 100 emails/day, no credit card needed
- Airflow DAG spec: dag_vote_alerts.py, schedule */5 * * * 1-5

---

## ADR-003 — Railway + Supabase instead of AWS
**Date:** Phase 1
**Status:** Current — migrate to AWS when justified by traffic or revenue

**Decision:** Production runs on Railway ($5/month for FastAPI) +
Supabase (free tier for PostgreSQL + pgvector).

**Reason:** No real users yet. AWS costs ~$130/month minimum for the full
stack. Railway + Supabase costs $5/month and covers all current needs.

**Migration trigger:** Real users, revenue, or Supabase free tier limits hit
(500MB — currently at ~135MB).

**Current production architecture:**
```
Vercel (Next.js — future)     ← Free
│
Railway (FastAPI)              ← $5/month
│
Supabase (PostgreSQL           ← Free tier
         + pgvector)
│
GitHub Actions                 ← Free
(ingestion cron every 6h)
```

---

## ADR-004 — Terraform validate-only (no apply)
**Date:** Phase 6A
**Status:** Superseded by ADR-021 (infra/ archived)

**Decision:** Terraform IaC is written and validated but never applied.
`terraform apply` is explicitly not run.

**Reason:** Portfolio value comes from having correct, reviewable IaC on GitHub.
Applying would cost ~$130/month on AWS with no current justification.

**What runs in CI:** terraform fmt + terraform init -backend=false +
terraform validate on every PR touching infra/.

**Apply trigger:** Same as ADR-003 — real users or revenue.

---

## ADR-005 — Kafka module removed from Terraform
**Date:** Phase 6A
**Status:** Final

**Decision:** infra/modules/kafka/ deleted. MSK not included in the
Terraform stack.

**Reason:** Follows from ADR-001. IaC should reflect actual architecture,
not aspirational features. Having an MSK module implies Kafka is planned —
it is not. An interviewer asking "why MSK?" deserves an honest answer,
and the honest answer is "we don't use Kafka."

**Future:** If streaming is ever re-scoped, add the module at that point
with a clear ADR explaining the decision.

---

## ADR-006 — Airflow runs locally only (not in production)
**Date:** Phase 3
**Status:** Current

**Decision:** Airflow runs in Docker locally for development and demos.
GitHub Actions is the production scheduler.

**Reason:** Airflow needs 4 always-on processes. Railway free tier sleeps
inactive services — the scheduler cannot sleep. Astronomer free tier
(5 DAGs, limited runs) is the next step when real scheduling is needed.

**Production scheduling today:**
- GitHub Actions cron: every 6h on weekdays
- Runs: ingest_deputies + ingest_votes + ingest_positions + dbt run + dbt test + RAG index rebuild

**Migration path:**
Local Docker → Astronomer free tier → AWS EC2 (Phase 6A applied)

---

## ADR-007 — dbt CI runs against production Supabase
**Date:** Phase 6B
**Status:** Known limitation — acceptable for solo project

**Decision:** dbt test in CI (ci.yml) runs against the production Supabase
database, not an isolated CI database.

**Reason:** Setting up an ephemeral CI database (spin up Postgres in GitHub
Actions runner, seed with sample data, test, destroy) adds significant
complexity for a solo portfolio project.

**Risk:** Low — all dbt tests are read-only (not_null, unique, accepted_values,
relationships). No mutations happen. Risk would increase if dbt run
was added to CI (which it is not).

**Proper fix:** Spin up an ephemeral Postgres in the GitHub Actions runner,
seed with a fixture dataset, run dbt against it, destroy on completion.
Implement when CI reliability becomes a real concern.

---

## ADR-008 — RAG chunking strategy
**Date:** Phase 2
**Status:** Final for current corpus

**Decision:** Four chunk types in the RAG index:
- Vote chunks (3,149): one scrutin = one French prose paragraph
- Deputy chunks (577): one deputy = summary with presence rate + vote breakdown
- Party chunks (12): one parliamentary group = aggregate vote stats
- Global stats chunk (1): total deputies, votes, positions, party breakdown

**Reason:** MLflow eval (k=3 vs k=5, keyword scoring on 10 golden Q&A pairs)
revealed that aggregate facts (total deputies = 577, party counts) were not
in any individual chunk, causing 3 of 4 retrieval failures. Adding party
chunks and a global stats chunk raised keyword_score from 0.58 to 0.80+.

**Notable deputy pinning (removed MON-76):** Retriever used to bypass cosine
search for known deputy names (Attal, Le Pen) and fetch their chunk
directly, then fill remaining slots with semantic search — a workaround for
an IVFFlat recall gap on rare named entities. Migration 003 dropped IVFFlat
in favor of an exact cosine scan (perfect recall at this corpus size, see
ADR-053 decision 5), so the pin became scaffolding around a problem
that no longer existed. Re-evaluated with a local MLflow run comparing
pin-on vs pin-off on the retrieval suite: identical keyword_score (0.875 =
0.875) and *higher* average top similarity with the pin off (0.622 vs
0.571) — the plain cosine scan on its own ranks the richer `deputy` chunk
above the hand-authored `notable_deputy` chunk. The pin, its DB-backed
notable-deputy map, and the forced-first-result logic in `retrieve()` were
removed; `get_notable_deputy_ids()` / `detect_notable_deputy()` remain in
`rag/chain/retriever.py` because `rag/chain/llm_router.py` still uses them
to route deputy-specific questions to RAG instead of a ranking-intent SQL
query — that is a routing concern, not a retrieval-ranking one.

**Total index:** 3,739 chunks. Cost: $0.0064 one-time (OpenAI
text-embedding-3-small). Per-query cost: ~$0 (question embedding only).

---

## ADR-009 — party and department data required a secondary parse
**Date:** Phase 2 prep
**Status:** Resolved

**Decision:** Deputies table required two separate fix scripts before
the RAG index could be built.

**What happened:**
- party column: all NULL after initial ingestion. The AN deputy JSON stores
  organeRef IDs (e.g. PO800520), not party names. Required downloading
  Organes.json.zip separately, building a mapping dict, and running
  scripts/update_party.py to backfill.
- department column: stored as numeric codes (e.g. "78" not "Yvelines").
  Fixed with a hardcoded DEPT_NAMES dict in the same script.

**Result:** 575/577 deputies have real party names. 2 NULL deputies have
no active parliamentary group — expected edge case, not a bug.

**Update (MON-219):** the department fix above was a second-pass backfill,
which meant a soft-failed `update_party.py` run left every deputy showing
raw codes for a full day. `scripts/ingest_deputies.py`'s `parse_deputy()`
now expands the code to its full name at insert time, importing the shared
`DEPT_NAMES` map from `api/departments_data.py` (the same map
`update_party.py` now also imports, instead of keeping its own copy).
`update_party.py`'s `update_departments()` step stays as a defensive
backfill for any row still holding a raw code, but is no longer the only
path to a correct value. Party remains a genuine two-phase dependency —
AMO10 has no inline party, so `party`/`party_short` are still NULL at
insert time and only `update_party.py` can fill them.

---

## ADR-010 — AN portal has no REST API
**Date:** Phase 1, Day 2
**Status:** Permanent constraint

**Decision:** All data ingestion uses static ZIP exports, not REST API calls.

**What happened:** The Assemblée Nationale documentation implies REST API
endpoints exist at /api/v2/acteurs/deputes etc. All return 404.
The actual data is published as ZIP exports:
- Deputies: AMO10_*json.zip (individual JSON files per deputy)
- Votes: Scrutins.json.zip (one JSON file per scrutin)
- Orgs: Organes.json.zip (parliamentary groups)

**Impact:** No incremental API polling possible. Every ingestion downloads
the full ZIP. Hash-based change detection (ADR-011) mitigates unnecessary
DB writes.

---

## ADR-011 — Hash-based change detection in Bronze layer
**Date:** Phase 3
**Status:** Planned — not yet implemented. Current production scheduler is GitHub Actions, not Airflow (see ADR-006).

**Decision:** When Airflow is promoted to production (see ADR-006 migration path), DAGs should compute an MD5 hash of each downloaded ZIP before writing to a Bronze storage layer. If the hash matches the last run, skip the write.

**Reason:** The AN exports the full dataset every time — no incremental
endpoint exists. Without change detection, every DAG run would re-ingest
50MB+ of unchanged data and re-upsert 500k+ rows unnecessarily.

---

## ADR-012 — Supabase requires PgBouncer pooler on port 6543
**Date:** Phase 1 (Supabase migration)
**Status:** Permanent constraint

**Decision:** All production connections to Supabase use the PgBouncer
pooler (port 6543, host aws-0-eu-west-3.pooler.supabase.com) not the
direct connection (port 5432).

**Reason:** Supabase free tier blocks direct port 5432 connections from
external IPs. Railway → Supabase fails silently on port 5432.

**Impact on dbt:** dbt prod profile uses port 6543.
PgBouncer transaction mode means no prepared statements — if psycopg2
prepared statement errors appear, add ?options=-c%20statement_timeout%3D0
to the connection string.

**Local dev:** Use direct connection (port 5432) from .env —
PgBouncer transaction mode breaks some local psycopg2 features.

---

## ADR-013 — BM25 hybrid retrieval reverted
**Date:** RAG Phase B
**Status:** Final

**Decision:** BM25 hybrid retrieval (hybrid_retriever.py) is not
used as the default retriever. Cosine similarity (retriever.py)
remains the default.

**Reason:** MLflow eval showed BM25 hybrid scored 0.844 vs 0.911
for cosine on 15 golden questions. Regression driven by noisy
reranking on questions where cosine was already correct.

**Root cause of eval failures:** Data coverage gaps and missing
SQL router patterns — not retrieval algorithm quality.
Fixing 4 SQL patterns raised score from 0.622 to 0.911 with
zero retrieval changes.

**When to revisit:** If semantic multi-hop questions become a real
failure mode after Phase C chunks are added (law summaries,
temporal chunks). hybrid_retriever.py is ready to re-enable.

---

## ADR-014 — RAG Phase C deferred
**Date:** Post Phase B
**Status:** Deferred

**Decision:** Phase C (query decomposition, answer verification,
Cohere reranking) not built.

**Reason:** Phase B reached 0.911 keyword score — production quality
for a portfolio RAG. Remaining gap (0.5 on "122" RN deputies) is a
local data artifact, not present on production.

**What Phase C would add:** query decomposition (+0.03-0.05),
answer verification (hallucination detection), Cohere reranking.
Estimated 5-7 days effort for marginal gain.

**Trigger to build:** Real users reporting specific failure patterns
that Phase A + B don't cover.

---

## ADR-016 — Confidence computed from retrieval quality, not LLM self-rating
**Date:** RAG polish (2026-06-04)
**Status:** Final

**Decision:** The `confidence` field returned by `POST /search/` is computed from
chunk similarity scores, not extracted from an LLM-generated `[Confiance]` tag.
Thresholds: top similarity ≥ 0.65 AND ≥ 2 strong chunks → ÉLEVÉ; top ≥ 0.5 → MOYEN;
otherwise → FAIBLE. The LLM tag is still stripped from the answer text but its value
is discarded.

**Reason:** Post-deploy testing showed the LLM always self-rated ÉLEVÉ regardless of
answer quality, making the field meaningless as a reliability signal. Retrieval-based
confidence is deterministic, requires no extra LLM call, and reflects actual evidence
quality rather than LLM overconfidence.

**Impact on `rag/chain/rag_chain.py`:** `compute_confidence(chunks)` replaces the
`extract_confidence()` return value in the `ask()` response dict.

---

## ADR-017 — High-profile deputies always indexed
**Date:** RAG polish
**Status:** Final

**Decision:** ALWAYS_INCLUDE dict in chunk_notable_deputies.py forces
indexing of high-profile deputies (Attal, Le Pen) regardless of vote
count rank, since the production data window (July 2025+) doesn't rank
them in the top 100 by vote count.

**Reason:** These are the names users and journalists actually search.
They must always have dedicated chunks even when their recent vote
count is low.

---

## ADR-018 — Rebuild logo as inline SVG React component (Plan C)
**Date:** 2026-06-09
**Status:** Logo superseded by ADR-045; dark-mode deferral superseded by ADR-027

**Decision:** Replace the existing `MonEluLogo.tsx` (a simplified geometric placeholder — 8 rotating squares) with a new inline SVG component that faithfully renders the hemicycle arc + deputy figure + wordmark from the canonical brand asset (`docs/assets/MonElu_LOGO-SVG.png`).

**Reason:** Three options were evaluated:
- **Plan A (use PNG as-is):** Rejected. Rasterized, 162 KB per use, cannot adapt to dark mode.
- **Plan B (keep existing SVG component):** Rejected. Scalable but wrong visual — the nav shows a geometric placeholder that doesn't match the actual brand identity.
- **Plan C (rebuild as SVG component):** Chosen. Pixel-perfect at any size, ~2–4 KB inline, dark mode is free via a `variant` prop, unblocks fixing broken PWA icons.

**Component API:**
```tsx
<MonEluLogo size={32} variant="light" />               // default — navy + red
<MonEluLogo size={32} variant="dark" />                // white + red, for dark backgrounds
<MonEluLogo size={32} variant="light" hideWordmark />  // icon only, no text
```

**Impact:**
- `frontend/src/components/MonEluLogo.tsx` must be replaced with the hemicycle design
- Do NOT use the PNG file (`docs/assets/MonElu_LOGO-SVG.png`) directly in JSX — it exists as reference only
- PWA icons (`public/icon-192.png`, `public/icon-512.png`) were 1×1 placeholders until MON-115 — they are now generated from `src/app/icon.svg` via `frontend/scripts/generate_icons.js` (which also emits `src/app/apple-icon.png`); re-run that script if the icon changes
- Dark mode infrastructure (next-themes, dark: Tailwind classes) is **deferred** — build only when there is real user demand — **superseded by ADR-027**

**Trigger to revisit:** Dark mode request from users, or if the brand asset changes.

---

## ADR-019 — One canonical presence definition
**Date:** 2026-06-12 (transform diagnostics, MON-22/MON-23)
**Status:** Final

**Decision:** Presence rate is defined exactly one way, everywhere:

- **Numerator:** every recorded position — `pour`, `contre`, `abstention`,
  **and `nonVotant`**. A nonVotant deputy was in the chamber; that is the
  documented data quirk and it counts as present.
- **Denominator:** the number of votes held **while the deputy sat**: during
  any of their stints (amended by #747, below). A deputy elected
  mid-legislature is not "absent" for votes that happened before they held a
  seat.
- The numerator counts only positions on those same votes, so the rate can
  never exceed 1 and is no longer capped.

Pour/contre/abstention **percentages** divide by expressed positions only
(`pour + contre + abstention`) — nonVotant is presence, not an opinion.

**Where it lives:** `mart_deputy_scorecard` is the reference implementation.
The RAG chunker (`chunker.py`, `chunk_notable_deputies.py`) runs against raw
tables before the daily dbt run refreshes the marts, so it reads the
`deputy_presence` view (migration 022) instead, and
`assert_presence_matches_deputy_presence_view` fails when the two disagree.
The SQL router answers a question inside a 5 s `statement_timeout`, and the
view scans every position (about 2 s locally, more on Supabase), so the router
reads the mart, which also carries `eligible_votes` for its 100-scrutin floor.

**Amendment (post-merge review of #747, 2026-11-30): dates, not timestamps.**
A stint is a run of days, so the view and the mart compare the scrutin's Paris
date (`(voted_at AT TIME ZONE 'Europe/Paris')::date`, `stg_votes.voted_on`)
with the stint's dates, inclusive at both ends (migration 024).
Comparing the TIMESTAMPTZ `voted_at` with a stint's midnight timestamp made the
result depend on the session time zone (41 deputies changed under
`America/New_York` on the production-horizon copy) and dropped a scrutin held
after midnight on a seat's last day.
`assert_sitting_deputy_has_an_open_seat` and `assert_positions_within_stints`
report a stale `deputy_mandates` and a position that would fall out of the
scorecard.

**Amendment (#747, 2026-11-29): stints, not one window.**
The window used to be `deputies.mandate_start` to `mandate_end`, the current
mandate only, while the numerator counted every position the deputy ever had.
A deputy whose seat was interrupted was counted over the wrong votes: a
substitute or a returning minister has an AN `dateDebut` of election day, so
the votes held while someone else had the seat counted as absences, and a
deputy whose election was annulled and re-run had their first stint's
positions divided by the second stint's votes (the cap hid it at 1).
`deputy_mandates` now holds every legislature-17 seat from AMO20, dated from
`datePriseFonction`, and `deputy_stints` merges them into disjoint intervals;
a deputy with no seat recorded keeps the `deputies` window. On production
data this moved 59 of 656 rates and no recorded position fell outside a
stint.

**Reason:** the diagnostic found presence computed three different ways
(mart/deputy chunks counted nonVotant as present; notable chunks and the SQL
router did not), so the platform's flagship metric contradicted itself
depending on which path answered the question.

**Rule:** any new consumer of presence either reads
`mart_deputy_scorecard.presence_rate` or copies this exact formula. Do not
invent a fourth definition.

---

## ADR-020 — Railway/dbt deploy ordering is a known race, not a bug
**Date:** 2026-06-13
**Status:** Final — documented constraint

**Decision:** On merge to `master`, Railway auto-deploys the API and `deploy.yml`
runs dbt concurrently, with no coordination between them. Railway is typically
faster. This race is accepted at current scale.

**Reason:** At current scale (two small mart tables, no column additions under active
development), the window where the API queries pre-deploy marts is seconds long and
causes only graceful degradation (`/health` degrades, routers return stale counts —
no crash). Sequencing the Railway deploy after dbt would require maintaining a
Railway deploy webhook and adds operational complexity that isn't justified today.

**Constraint:** Any PR that adds a new mart column the API reads must either:
1. Be backward-compatible (API reads the column with a fallback) so the pre-dbt
   window doesn't break anything; or
2. Trigger the Railway deploy explicitly from `deploy.yml` using the Railway deploy
   hook — revisit this ADR at that point.

Do not assume dbt has run before the API starts serving a new deployment.

---

## ADR-021 — infra/ archived (MON-46)
**Date:** 2026-06-16
**Status:** Final

**Decision:** The Terraform IaC moved from `infra/` to `archive/infra-aws/`.
The `terraform.yml` CI workflow was deleted. This supersedes ADR-004.

**Reason:** The diagnostic audit (infra axis, 2026-06-11) found the stack was
well-written and validate-clean but blueprinted the wrong system: an
Airflow+Spark data platform ADR-001 explicitly decided not to build, with no
compute module for the actual FastAPI app. If applied, it would produce a
~$250/mo VPC, four empty buckets, and a blank Postgres serving nothing.
Keeping it validate-only (ADR-004) cost nothing in CI but kept a fourth
deployment story alive that contradicted Railway + Supabase — every future
session reading CLAUDE.md or this file paid a small tax parsing it.

**What's salvageable:** `networking`, `s3`, and `rds` modules are kept as
reference in the archive — roughly 40% of the stack. The `ec2` module
(Airflow/Spark hosts) does not survive a real migration design and should be
rewritten from scratch.

**Future:** If an AWS migration becomes real, start with a state backend
(none exists today, not even commented) and an App Runner/ECS module for the
FastAPI app — a different module set than what's archived here.

---

## ADR-022 - Fact-check verdicts are stored, not recomputed (MON-125)
**Date:** 2026-07-14
**Status:** Final

**Decision:** The "Vérifier une affirmation" feature (MON-111) persists each verification in a new `verifications` table.
The share URL is `/verifier/v/<id>` where `<id>` is a server-generated UUID.
A shared verdict is an immutable snapshot; it is never recomputed on view.

**Reason:** The rejected alternative was a stateless share URL that encodes the claim in the query string and re-runs the verification chain on every load.
It fails on three counts:

- **The share moment is the product.** A verdict link posted under a viral claim gets hit by social-media crawlers and burst traffic. Stateless means every preview fetch and every click runs retrieval + a Groq call: seconds of latency behind a 10 req/min rate limit, exactly when the link matters most. Stored verdicts are indexed DB reads.
- **Unauthenticated LLM-cost surface.** A URL that triggers an LLM call on arbitrary attacker-controlled text is an abuse vector (crawler loops, scripted hammering). Stored ids make shared pages LLM-free; only the explicit "vérifier" action costs a model call.
- **Verdict integrity.** A fact-check that silently changes between the moment it was shared and the moment it is read undermines the trust the feature exists to build. The snapshot states "vérifié le \<date\>" and the data horizon; freshness is handled by an explicit "re-vérifier" action that creates a new verification, not by mutating the old one.

Costs accepted: one additive migration (idempotent, follows the `schema_migrations` ledger pattern) and persisting short user-submitted claim text.
Mitigations: no user identity is stored with a claim, UUIDs are unguessable so stored claims are not enumerable, and there is no public listing of verifications.

**Canonical `VerifyResponse` schema** (MON-126 implements this verbatim; all fields present on every verdict, nullable where noted):

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID string | Verification id; path segment of the share URL |
| `claim` | string | The claim as verified (trimmed, length-capped) |
| `verdict` | enum | `vrai` \| `faux` \| `trompeur` \| `inverifiable` |
| `explanation` | string | French prose justification citing the scrutins |
| `deputy` | object \| null | `{deputy_id, name, party}`; null when no deputy was identified |
| `citations` | array | `[{vote_id, title, voted_at, result, deputy_position}]`; may be empty only when verdict is `inverifiable`; every `vote_id` must exist in `votes` (enforced in code) |
| `confidence` | enum | `ÉLEVÉ` \| `MOYEN` \| `FAIBLE`, retrieval-based per ADR-016, never LLM self-rated |
| `data_horizon` | string (ISO date) | Earliest vote date in the production window |
| `verified_at` | string (ISO datetime) | When this verification was computed |
| `share_url` | string | Absolute URL `/verifier/v/<id>` |

**Impact:**
- MON-126 adds the `verifications` table (additive migration) and `POST /verify/` returning this schema; `GET /verify/<id>` serves stored verdicts with no LLM call.
- MON-127/MON-128 build the share page and OG card from the stored verdict only; they must not trigger verification on view.
- Do NOT recompute a verdict on page load, and do NOT add a claim query-string mode that runs the chain on GET.
- Do NOT add listing/browsing of stored verifications without a moderation decision first.

**Trigger to revisit:** if verifications become a moderation or storage problem (spam volume, legal takedown requests), revisit retention and add an expiry policy; if the Supabase free tier nears its limit, verifications are the first table to get a TTL.

---

## ADR-023 - Verifier UI merges into the chat; verify chain and share pages unchanged
**Date:** 2026-07-15
**Status:** Final

**Decision:** The claim-verification UI moves into the chat page as a "Vérifier" input mode plus a `verdict` chat-message type rendering the existing `VerdictCard`.
The standalone `/verifier` form page becomes a redirect to `/chat?mode=verify` (preserving the `?claim=` prefill used by "re-vérifier").
The backend split is untouched: `POST /search` and `POST /verify/` stay separate endpoints with separate rate limits, and `/verifier/v/<id>` share pages remain standalone immutable snapshots per ADR-022.

**Reason:** A chat question and a claim verification are the same user gesture - type French text, get a sourced answer - differing only in which chain runs (`ask()` vs `verify_claim()`) and how the result renders.
Two separate pages force the user to know the taxonomy before typing; one entry point with a mode toggle does not.
Verdicts as chat messages also join the conversation history, so a verification lives next to the exploration that led to it.

The rejected alternative was full auto-routing: the chat silently detects claim-shaped input and runs the verify chain.
It fails on three counts:

- **Misclassification cost is asymmetric.** A question wrongly routed to `/verify` burns the stricter 10 req/min verify budget, adds seconds of latency, and confuses the user; a claim wrongly routed to `/search` just gets a normal answer. Silent routing pays the expensive failure mode.
- **Every `/verify` call writes an immutable row.** Per ADR-022, verification creates a stored snapshot. A classifier should never decide when to create persistent records from user text.
- **Explicit verification is the trust signal.** The product's positioning is that a verdict is a deliberate, citable act against official scrutins - not a chat answer with a badge.

Auto-detection is kept but demoted to a nudge: a `verify_claim` intent added to the `llm_router` classifier makes the chat answer normally and offer a one-click "Vérifier cette affirmation" chip that runs `/verify` only on click.

**Impact:**
- The chat gains a mode toggle (Question | Vérifier), a persisted `verdict` message role, and reuses `VerdictCard` inside assistant bubbles with the `share_url` intact.
- `/verifier` (form page) redirects to `/chat?mode=verify`; its `?claim=` param must keep working.
- Do NOT auto-run `POST /verify/` from intent detection - detection may only render a nudge chip; the LLM call and the stored snapshot happen only on explicit user action.
- Do NOT touch `/verifier/v/[id]` pages or their OG cards - they stay standalone, LLM-free reads of stored verdicts (ADR-022); only their "re-vérifier" link retargets to the chat.
- Do NOT merge the endpoints or their rate limits; the frontend picks the endpoint from the active mode.

**Trigger to revisit:** if nudge click-through shows users overwhelmingly accept the detected intent (say >80% over a meaningful sample), revisit auto-running verification with an undo affordance; if verify traffic through the chat makes the 10 req/min limit a real bottleneck, revisit limits, not the routing.

---

## ADR-024 - Chat answers are shareable via a stored snapshot, mirroring ADR-022 (MON-66)

**Date:** 2026-07-17
**Status:** Final

**Decision:** A chat assistant message gets a "Partager" action that persists the answer the user already saw - question, answer text, sources, confidence, data source, and caveat - into a new `chat_shares` table via `POST /search/share`, and returns a share URL `/chat/s/<id>`. `GET /search/share/<id>` serves the stored snapshot with no LLM call. The share page is a standalone read-only view (`ChatAnswerCard`), not a re-render of the interactive chat bubble.

**Reason:** This is the same shape of decision as ADR-022, applied to `/search` instead of `/verify`: the share moment is unauthenticated, potentially high-traffic, and must not trigger a Groq call. Two design points specific to chat answers:

- **Store the client-submitted answer, don't recompute it.** Unlike `/verify`, which computes its own verdict server-side from the claim, a chat share persists the *exact* answer text the user already received from an earlier `/search` call - the user is sharing what they saw, and the LLM is non-deterministic at temperature 0.2, so recomputing at share time could silently produce a different answer than what was shared. This mirrors the existing `POST /feedback/chat` endpoint (MON-70), which already accepts client-submitted `question`/`answer`/`sources` without recomputation - `chat_shares` uses the same trust boundary, not a new one.
- **A dedicated table, not the generic `feedback` sink.** `feedback` is write-only (moderation triage, never served back to users per row). A share is read back publicly at a stable URL and needs OG metadata, so it gets its own table with the immutable-snapshot shape from `verifications` (UUID PK, no user identity, `created_at`), not a `type`-discriminated `payload` row.

**Impact:**
- MON-66 adds the `chat_shares` table (additive migration `007_chat_shares.sql`) and `POST /search/share` / `GET /search/share/<id>`.
- The chat page's assistant message gains a "Partager" action next to "Copier", reusing the `ShareButton` component's native-share-or-clipboard behavior.
- `mdToHtml`, `mapSource`, and the confidence badge metadata moved from `chat/page.tsx` into `frontend/src/lib/chatFormat.ts` so the share page renders an answer identically to the chat bubble.
- Do NOT recompute the answer on `POST /search/share` or on `GET /search/share/<id>` - both are LLM-free by construction (share stores what was already computed; get is a plain SELECT).
- Do NOT add listing/browsing of stored shares without a moderation decision first (same constraint as ADR-022's verifications).

**Trigger to revisit:** if shared answers become a moderation or impersonation problem (fabricated MonÉlu-branded content circulating), add server-side validation against a real `/search` call or a moderation queue before serving new shares; if storage nears the Supabase free tier limit, `chat_shares` is a TTL candidate alongside `verifications`.

---

## ADR-025 - Quiz matching is server-side, shares are stored snapshots, questions live in the repo (MON-135)

**Date:** 2026-07-17
**Status:** Final

**Decision:** The vote-matching quiz (MON-109) is built on three choices:

1. **Agreement computation is server-side** - one `POST /quiz/match` call in a new `api/routers/quiz.py` computes agreement against all deputies and groups from `vote_positions`. Nothing about the request is persisted or logged: answers in, results out (RGPD-clean by construction).
2. **Shared results are stored immutable snapshots** - a `quiz_shares` table with the exact shape and semantics of `chat_shares` (ADR-024) / `verifications` (ADR-022): UUID PK, no user identity, never updated, served by a plain SELECT at `/quiz/s/<id>` with a per-route OG image.
3. **The curated question set is a versioned repo file, not a DB table** - ~10 entries (vote_id, plain-French question, one-line context) plus a question-set version string (e.g. `2026-Q3`), curated quarterly by PR. The backend serves it via `GET /quiz/questions` so the frontend never hardcodes it.

**Reason:**

- **Server-side over client-side matching.** Client-side needs the full position matrix for the quiz votes (~10 × 577 rows) shipped to every visitor, either as a per-visit fetch or a prebuilt static file that goes stale against the daily ingestion cron. Server-side keeps one source of truth in Postgres, keeps the denominator rules (nonVotant/absent excluded - consistent with ADR-019's presence definition) in one tested place, gets rate limiting for free via the shared limiter, and the share endpoint can trust the result it stores because the server computed it. RGPD is not the differentiator - both variants can avoid storing anything - but server-side makes the "we store nothing" claim auditable in one router.
- **Stored snapshot over URL-encoded results.** A URL-encoded result card is forgeable: anyone can craft "Je vote à 100% comme X" links with arbitrary numbers, and MonÉlu-branded OG images would render whatever the URL claims - unacceptable for a civic-credibility product. Snapshots created by `POST /quiz/share` only ever contain server-computed results, match the two existing share surfaces (one pattern, one moderation story), and keep share URLs short. This deliberately diverges from ADR-024's trust boundary (chat shares store the client-submitted answer without recomputation): that was justified there because LLM answers are non-deterministic and cannot be recomputed faithfully, whereas quiz results are deterministic functions of the answers and can always be recomputed or validated server-side. The snapshot stores the rendered result (top matches, group alignment, department comparison, question-set version) - not the postal code and not any identity; the raw answers are stored only insofar as they appear in the rendered card.
- **Repo file over DB table for questions.** Ten entries touched four times a year need PR review of French phrasing and neutrality, git history, and CI validation (an integration test can assert every vote_id exists) - a DB table would need a migration, seeding logic, and editing tooling for no benefit at this size. The version string stored in each share keeps old share cards attributable to the question set that produced them.

**Impact:**
- MON-137 implements `POST /quiz/match` + `GET /quiz/questions` (no new table); MON-139 adds the `quiz_shares` migration + `POST /quiz/share` / `GET /quiz/share/<id>`.
- Do NOT persist or log quiz answers, postal codes, or department codes on `/quiz/match` - the request must stay stateless.
- Do NOT accept client-computed percentages on `POST /quiz/share` - the share payload must be validated against (or recomputed by) the server-side matching, otherwise the forgery problem returns through the back door.
- Do NOT put the question set in the database or fetch it from the AN portal at runtime - it is a curated editorial artifact, updated by PR (MON-136 documents the curation criteria).
- Do NOT add listing/browsing of stored quiz shares without a moderation decision first (same constraint as ADR-022/024).

**Trigger to revisit:** if the quiz outgrows ~30 questions or needs non-engineer curation, move the question set to a table with an admin surface; if `/quiz/match` traffic makes per-request SQL a bottleneck, precompute the deputy-position matrix for the active question set into a cache (it changes only on ingestion); storage pressure follows the same TTL path as ADR-022/024.

---

## ADR-026 - Group profile pages: no new mart, slugs from a canonical label enum (MON-108/MON-149)

**Date:** 2026-07-21
**Status:** Final

**Decision:** Parliamentary group profile pages (`/groupes/[slug]`) are built on three choices:

1. **Live SQL aggregation over existing marts, not a new dbt mart.** `GET /groups/{slug}` (MON-150) computes group-level participation and cohesion by aggregating `mart_deputy_scorecard` and `mart_party_alignment` `GROUP BY party` at request time, plus a raw `vote_positions`/`votes` query for the most-divided votes - the same shape as the `/departements/[code]` endpoint (MON-107), which needed no new mart either.
2. **Slugs are derived from the canonical `deputies.party` enum, not a new dimension table.** `scripts/backfill_party_labels.py` already enforces exactly 12 canonical `party` string values (`CANONICAL_LABELS`), including the literal group `"Non inscrit"`. `api/groups_data.py` hardcodes a `{slug: canonical_label}` map for these 12 values (mirroring `DEPT_NAMES` in `api/departments_data.py`) rather than introducing a `groups` table or a slug column.
3. **"Non inscrit" gets its own group page; NULL-party deputies get none.** `"Non inscrit"` is a real, enforced canonical label (deputies formally unattached to any group) and is treated as the 12th group with a normal roster page. The 2/577 deputies whose `party` is still `NULL` (ADR-009's documented edge case - ingested but never backfilled) are excluded from every group roster and render with no group link on their own profile, rather than 404s or a 13th synthetic group.

**Reason:**

- **No new mart.** At current scale (577 deputies, 12 groups) a `GROUP BY` over two existing marts plus one raw-table query costs nothing extra and ships in one PR. A new `mart_group_stats` model would need its own dbt test suite, and - per ADR-020 - any new mart column the API reads risks the Railway/dbt deploy race (API deployed before dbt has run against it). Skipping the new mart sidesteps that risk entirely; the existing marts are already live and stable.
- **Enum-based slugs over a dimension table.** Group membership has been a free-text column since ADR-009 (organeRef IDs backfilled to plain names via `scripts/update_party.py`, later tightened to an enforced canonical set by `scripts/backfill_party_labels.py`). Introducing a `groups` table now would need a migration, a foreign key backfill, and a join added to every existing query that reads `deputies.party` - all to serve twelve fixed strings that already have exactly one enforced spelling each. A hardcoded slug map costs one file and mirrors a pattern (`departments_data.py`) already proven in production.
- **Participation/cohesion reuses ADR-019.** The group's presence/participation aggregate is the mean of `mart_deputy_scorecard.presence_rate` over the group's current members - the same canonical formula, not a new definition, per ADR-019's rule.
- **"Non inscrit" as a real group vs. NULL as no group.** Conflating them would either hide "Non inscrit" deputies from the navigation graph (they are real, current deputies who chose no group) or dress up 2 malformed rows as a fake 13th group with no real cohesion signal. Treating them differently keeps the page honest: every deputy with a real group value gets a working link, and the 2 NULL rows are a data-quality artifact, not a group.

**Slug scheme:** lowercase, strip French diacritics, replace `&`/`,`/spaces with `-`, collapse repeats. Canonical label -> slug map (`api/groups_data.py`), e.g.:
- Rassemblement National -> `rassemblement-national`
- Ensemble pour la République -> `ensemble-pour-la-republique`
- La France insoumise - Nouveau Front Populaire -> `lfi-nfp`
- Socialistes et apparentés -> `socialistes-et-apparentes`
- Droite Républicaine -> `droite-republicaine`
- Écologiste et Social -> `ecologiste-et-social`
- Les Démocrates -> `les-democrates`
- Horizons & Indépendants -> `horizons-independants`
- Libertés, Indépendants, Outre-mer et Territoires -> `liot`
- Union des droites pour la République -> `union-des-droites`
- Gauche Démocrate et Républicaine -> `gauche-democrate-republicaine`
- Non inscrit -> `non-inscrits`

These are full human-readable slugs, not the existing `CANONICAL_SHORT_LABELS` codes (`scripts/backfill_party_labels.py`, e.g. `LFI`, `LIOT`, `RN` - already the source `partyShort()` reads on the frontend): the epic's own rationale is citable, SEO-legible URLs ("les frondeurs de X"), which two- or three-letter codes don't serve. `liot` happens to coincide with its existing short code; `lfi-nfp` is a deliberate one-off exception (not a mechanical derivation of `LFI`) chosen for search relevance, since "Nouveau Front Populaire" is the more current, more-searched coalition name for that group. Do not "simplify" `lfi-nfp` to `lfi` to match the short-label table - the two naming schemes serve different purposes and are allowed to diverge.

**Impact:**
- MON-150 (`api/routers/groups.py`, `api/groups_data.py`) implements `GET /groups/{slug}` per this decision - no dbt migration, no new mart.
- MON-151 (`/groupes/[slug]` page) and MON-152 (cross-links) rely on the slug map above; the frontend must use the same twelve slugs (mirrored into `frontend/src/lib/groups.ts`, following the `departments.ts` precedent) rather than re-deriving them.
- Do NOT create a `groups`/`parties` table or a slug column on `deputies` for this feature.
- Do NOT link to a group page for a deputy whose `party` is `NULL` - render the party cell as plain text instead.
- Do NOT slugify `party` strings at request time - the map is a fixed enum matching `CANONICAL_LABELS`, so an unrecognized value is a data bug (flag it), not a new group to render.

**Trigger to revisit:** if `CANONICAL_LABELS` changes (a group renames, splits, or merges - it has happened before with French legislature groups), update the slug map in the same PR that updates `backfill_party_labels.py`. If group-level aggregation ever needs cross-vote joins expensive enough to matter (materialized view or dedicated mart), revisit choice 1 - nothing here blocks adding a mart later.

---

## ADR-027 — Dark mode deferral reversed (MON-103)

**Date:** 2026-07-21
**Status:** Current
**Supersedes:** the dark-mode deferral clause in ADR-018

**Decision:** Build dark mode across the app. The cinematic landing page (`frontend/src/app/page.tsx` and its section components) is explicitly excluded — it keeps its fixed navy/red visual treatment with no dark variant. Every other page gets dark theme tokens, a light/dark toggle, and persistence (localStorage, falling back to `prefers-color-scheme`).

**Reason:** ADR-018 deferred dark mode infrastructure "until there is real user demand," with the trigger to revisit being "dark mode request from users." MON-103 is a direct product decision to build it now — the trigger has been pulled. Since ADR-018's deferral was a single clause inside a decision primarily about the logo rebuild (which remains valid and already ships a `variant="dark"` prop on `MonEluLogo` in anticipation of this), this is recorded as its own ADR rather than rewriting ADR-018.

**Impact:**
- `MON-103` is decomposed into solve-mon-sized sub-issues (theme infra + toggle, per-surface page/component passes, chart/badge contrast audit) — see the epic's sub-issues in Linear.
- Do NOT add a dark variant to the landing page (`frontend/src/app/page.tsx`) or its section components — out of scope by design, not an oversight.
- `MonEluLogo`'s existing `variant="dark"` prop (ADR-018) is the intended way to render the logo on dark surfaces — reuse it, don't fork the logo again.
- Tailwind `darkMode` strategy (class-based, driven by the toggle) and the toggle's persistence mechanism are decided in the first sub-issue (theme infra), not re-litigated per page.

**Trigger to revisit:** N/A — this is the terminal state for the deferral question. Future revisits would only concern the toggle's UX or token values, not whether dark mode gets built.

### Amendment (2026-10-25, #612): the landing page follows the theme

The landing page is no longer excluded.
It now follows the site theme like every other page, and the toggle shows on it.
The desktop cinematic scroll panels keep their fixed navy/red treatment, which already reads the same in both themes; the exclusion is lifted for everything else on `/`, chiefly the phone home page (`MobileHome` and the phone sections), which did not exist when this ADR was written and is a cream page.

**Reason:** most visitors never touch the toggle, so a phone set to dark resolved the theme from the system on every page except `/`.
Every trip through Accueil flipped the whole screen between light and dark, and the toggle was hidden on the one page where the flip started.
A landing page that ignores the visitor's setting is the inconsistency, not the dark variant.

**Impact:**
- `isLightOnlyPath` is gone; `frontend/src/lib/theme.ts` holds the single theme store and the `<head>` script that applies it before the first paint.
- The "Do NOT add a dark variant to the landing page" bullet above is superseded, except for the cinematic panels.
- Homepage surfaces use the `--dp-*` tokens; the solid ink fill that draws "Pour" and selected chips is `--dp-solid-bg`/`--dp-solid-text`, which inverts in dark mode.

---

## ADR-028 — Friend comparison: opt-in answer storage in quiz shares, client-side comparison (MON-178/MON-179)

**Date:** 2026-07-23
**Status:** Final
**Amends:** ADR-025's "Stored snapshot over URL-encoded results" reason bullet, which stated raw quiz answers are "stored only insofar as they appear in the rendered card" — friend comparison (MON-184) needs the sharer's full answer set available to a later visitor, so that clause is superseded by this ADR. The rest of ADR-025 (server-side match computation, snapshot immutability, repo-file question set, rate limiting) is unchanged.

**Decision:** Three choices, scoped to the friend-comparison feature (MON-178 step 6 / MON-184):

1. **Storage shape: extend `quiz_shares.result` JSONB with an optional `answers` array — no new column, no new table.** `POST /quiz/share` gains a request field `include_answers: bool = False`. When `false` (the default), the insert is byte-identical to today's `(version, result)` row. When `true`, the server adds the already-validated `answers` (the same `list[QuizAnswer]` submitted for the match computation, never a client-supplied separate payload) into the `result` JSONB before insert. `GET /quiz/share/{id}` returns `answers` when present, `null`/absent otherwise — no schema migration needed since `result` is already JSONB.
2. **Opt-in, default off, surfaced as a checkbox.** The frontend share flow (`QuizClient.tsx` ShareResultButton area) adds a checkbox, unchecked by default, gating `include_answers`. A share created without checking it must be indistinguishable from a pre-MON-184 share.
3. **Comparison is computed client-side — no `POST /quiz/compare` endpoint.** A visitor arriving at `/quiz?compare=<share_id>` fetches the stored share (which includes the sharer's `answers` because the CTA only appears when they're present) and, on completing their own quiz, diffs the two answer sets in the browser. Nothing is persisted or logged for the comparison itself, matching `/quiz/match`'s statelessness.

**Reason:**

- **JSONB extension over a new column/table.** The two answer sets involved (sharer's `QuizAnswer[]`, already validated by the existing `_answers_known_and_unique` validator) are small (~10 entries), have no independent query pattern (never filtered, joined, or indexed on), and are always read as a unit alongside the rest of the snapshot. A new column would need a migration for a field that's optional and structurally identical to data already inside `result`; a separate table would need its own FK, its own retention/moderation story, and buys nothing since answers are only ever fetched together with the share they belong to.
- **Opt-in, not opt-out.** ADR-025 built quiz matching to be RGPD-clean by construction ("answers in, results out"); storing raw answers is a real behavior change, not a rendering detail, so it must be an explicit, visible, off-by-default user choice — consistent with the privacy-first posture the quiz intro copy already promises (see MON-175). This is why `include_answers` defaults to `False` at the API layer, not just in the frontend UI: a client that omits the field must get today's behavior, not an implicit opt-in.
- **Client-side comparison over a new endpoint.** ADR-025's server-side-computation principle exists to make match *results* non-forgeable — a visitor could otherwise claim "je vote à 100% comme X" with fabricated numbers on a MonÉlu-branded card. Friend comparison doesn't have that risk: both answer sets being compared are already server-computed and already in the visitor's possession (their own submitted answers, and the sharer's answers from the fetched snapshot) before any comparison math runs. Counting agreement between two known, trusted sets client-side produces the same output a server endpoint would, without adding persistence, a new rate-limit surface, or a new router — and nothing about the comparison is stored or shareable as its own artifact (the visitor's *own* subsequent share, per MON-184's acceptance criteria, never carries the original sharer's data forward).
- **Privacy copy contract with MON-175.** MON-175 fixes the general share-flow disclosure. The `include_answers` checkbox needs its own line, additive to that base disclosure, not a competing paragraph: base disclosure always shows when sharing; a second line appears only when the checkbox is checked, stating that the sharer's answers will be included and visible to anyone who opens the link (enabling comparison). MON-175 and MON-184 must both reference this same disclosure component rather than each inventing wording. **Resolved (MON-175):** the base disclosure is "Le lien créé est public." — the département clause was pulled out into its own conditional line (only rendered when a `department` was resolved), gated by its own opt-out checkbox (default checked — `includeDepartment`) mirroring `includeAnswers`'s opt-in shape. Unchecking it omits `department` from the `POST /quiz/share` call entirely, so the server never computes or stores `my_department` for that share — no backend change needed, since `_compute_match` already treats a missing `department` as "no department section."

- **The opt-in gates derived encodings too, not just the raw `answers` array (MON-203).**
The curated question set carries exactly one question per `theme` (a hard rule in `docs/quiz-curation.md`),
so naming the themes a taker voted pour / contre identifies their answers exactly — it is the same
information in different words, not a coarser summary.
That is the reasoning `_strip_detail` already applies to the per-question `detail` block, and it generalizes:
any snapshot field from which the sharer's answers can be reconstructed is subject to `include_answers`,
whatever its shape.
The `themes` summary added for the MON-203 share card is therefore stripped from the stored snapshot unless the sharer opted in.
`POST /quiz/match` always returns it — the live results screen is the taker's own browser, not a published document.

**Impact:**
- MON-184 implements: `include_answers` field on `POST /quiz/share`; `answers` returned by `GET /quiz/share/{id}` when present; the opt-in checkbox with the two-tier disclosure copy described above; client-side comparison logic in `QuizClient.tsx` for `/quiz?compare=<share_id>`; version-mismatch (`share.result.version !== QUIZ_VERSION`) falls back to the plain quiz flow with a notice, since answers are keyed to a specific question-set version.
- Do NOT add a `POST /quiz/compare` endpoint or persist/log comparison results — comparison stays exactly as stateless as `/quiz/match`.
- Do NOT default `include_answers` to `true`, and do NOT let a request that omits the field behave as if it were `true`.
- Do NOT let the comparison taker's own share (if they choose to share their result) carry the original sharer's `answers` forward — each share's `answers` field reflects only its own creator's opt-in choice.
- Do NOT invent separate disclosure copy for the opt-in checkbox — it must compose with the base share-link disclosure from MON-175, not contradict it.
- Do NOT add a snapshot field that lets the sharer's answers be reconstructed without gating it on `include_answers` — `detail` (MON-181) and `themes` (MON-203) are both stripped for this reason. Check any new derived field against "could a reader recover which way they answered?", not against whether it literally contains an answers array.

**Trigger to revisit:** if comparison needs to extend beyond two parties (e.g. group/leaderboard comparison), the client-side-diff approach may need a server aggregation step — revisit choice 3. If `answers` storage meaningfully changes `quiz_shares` row size or moderation exposure at scale, revisit choice 1 in favor of a separate table with its own retention policy.

---

## ADR-029 — Sustainability model: donations first, supporter tier on existing infra, grants opportunistic (MON-116)

**Date:** 2026-07-27
**Status:** Final

**Decision:** Three funding tracks, not one, with an explicit priority order:

1. **Donations are the primary mechanism.** A "coûts du projet" page (new `frontend/src/app/couts/`) publishes actual monthly infra spend (Railway ~$5/month, Supabase — free today, paid tier once upgraded) next to a HelloAsso donation link. HelloAsso is chosen over Stripe for the donation flow specifically: no mandatory platform fee (donors get an optional tip prompt instead), and no MonÉlu-run payment code to build, secure, or reconcile — it's an outbound link, not an integration. (HelloAsso primarily serves declared associations, not informal projects — confirming MonÉlu's eligibility for an account is part of the follow-up page issue, not settled by this ADR.) This mirrors the NosDéputés/Wikipedia trust model the issue proposes: donations funding a transparently-costed public good, fully decoupled from content or ranking.
2. **The supporter API tier ships on infrastructure that already exists — no new billing integration.** MON-98 already gives every `api_keys` row a `rate_limit_multiplier` column and a manual issuance flow (email request → row insert). A paid tier reuses this as-is: a heavy commercial user pays via the same HelloAsso (or a Stripe payment link, for a one-off business invoice HelloAsso doesn't fit) and an admin bumps their key's multiplier by hand. No `stripe`/webhook code, no `plan` column, no automated billing is built now.
3. **Institutional grants are pursued opportunistically, not scheduled.** NGI/EU civic-tech funds and French foundations (e.g. Fondation pour le progrès de l'homme) are worth applying to, but grant cycles are external and slow — this track has no code impact and blocks nothing else here.

**First spend target:** once donation income covers it, the Supabase upgrade to backfill the full legislature (`2024-07-07` instead of the free-tier-forced `2025-07-01`, ADR-053 decision 7 / ADR-003's migration trigger). The ingestion pipeline already supports this — `make ingest-prod` with an earlier `--since` — so the upgrade is pure spend, not engineering work.

**Reason:**

- **Why donations over supporter-tier-first:** the API tier already has real technical debt in the other direction — MON-98 shipped it manually-issued specifically because no signup/billing flow exists, and heavy commercial users of a civic-transparency API are a smaller, slower-to-materialize audience than potential individual donors reacting to "your presence rate ignores year one." Donations can start collecting before any code ships (the page is the only build); a monetized API tier needs a paying customer to show up first.
- **Why not build a full billing integration now:** zero paying customers exist today. Wiring Stripe subscriptions or a webhook against `api_keys.rate_limit_multiplier` before a single commercial user has asked to pay is exactly the kind of premature engineering ADR-002 (alerts) and ADR-014 (RAG Phase C) already reject elsewhere in this project — build the trigger, not the infrastructure, first.
- **Why HelloAsso for donations specifically:** Stripe takes a percentage fee on every transaction and is built for commercial checkout, not association giving; HelloAsso is the standard French civic/nonprofit donation rail (used by NosDéputés and similar transparency projects) with no mandatory platform fee, and needs zero MonÉlu-side payment code — just a link and a page stating where the money goes.
- **Why the Supabase backfill is the named first spend target, not left generic:** the issue itself identifies the data horizon (2025-07-01 vs the legislature's 2024-07-07 start) as "the single biggest product weakness vs Datan/NosDéputés" per this ADR's own research — it's the one spend that directly fixes a named competitive gap, is already engineered (idempotent upsert, just needs an earlier `--since`), and gives donors a concrete, achievable target to fund rather than an abstract "support us."

**Impact:**
- Follow-up issues (filed separately, not built under MON-116 itself): a donations/cost-transparency page (`/couts`) with the HelloAsso link and live-ish infra cost figures; a Footer.tsx + `sitemap.ts` entry for that page; a documented manual process for bumping `rate_limit_multiplier` on payment (no code change — an ops runbook note, not a migration).
- Do NOT build Stripe/webhook billing integration or a `plan` column on `api_keys` until a real paying commercial API customer exists — reuse the existing manual `rate_limit_multiplier` flow (MON-98) instead.
- Do NOT block the donations page or the Supabase backfill spend on grant outcomes — grants are a parallel, opportunistic track with no dependency in either direction.
- Do NOT run the Supabase upgrade or `make ingest-prod --since 2024-07-07` backfill until donation (or other) income actually covers the higher tier — this ADR sets the spend target, it does not authorize the spend itself.

**Amended by ADR-054 (2026-12-18):** phase 5's backfill rehearsal projects the billing-period average at about 436 MB, inside Supabase Free (to be confirmed in production by ADR-054's gate 2), so it no longer waits on income; Pro is bought on ADR-054 §6's storage trigger, inside the $55 ceiling, not on donations. The rest of this ADR stands.

**Trigger to revisit:** first paying commercial API customer (build the minimal billing hook then, not before); Supabase free tier hit (500 MB, ADR-003's existing migration trigger) or donation income sufficient to upgrade voluntarily; a grant application actually being awarded (would likely fund the backfill directly, making the donation-funded path moot for that specific spend).

---

## ADR-030 — Agenda: one denormalized table, soft-state refresh, séance publique only (MON-209)

**Date:** 2026-08-02
**Status:** Final

**Decision:** The MON-110 agenda ingestion lands in a single new table, scoped to séance publique, refreshed by upsert with no DELETE.

**1. One denormalized `agenda_items` table, not two, and not an extension of `votes`.**
One row per ODJ point, with the parent réunion's fields inlined.
`votes` is keyed on the AN scrutin uid and only exists once a vote has happened; an agenda item may never become a scrutin at all, and 69 % of them carry no dossier reference to become one by.
The exact column set MON-210 must create:

```sql
CREATE TABLE IF NOT EXISTS agenda_items (
    point_uid       TEXT PRIMARY KEY,        -- ODJ point uid, e.g. RUANR5L17S2026IDS29879PT50907
    reunion_uid     TEXT NOT NULL,           -- parent réunion uid
    sitting_start   TIMESTAMPTZ NOT NULL,    -- réunion timeStampDebut
    sitting_end     TIMESTAMPTZ,             -- réunion timeStampFin
    objet           TEXT,                    -- free text; may be a one-word stub
    point_type      TEXT,                    -- typePointODJ ("Vote solennel", "Discussion", …)
    travaux_nature  TEXT,                    -- natureTravauxODJ (ODJPR | ODJSN | ODJAN)
    procedure_label TEXT,                    -- point procedure; present on ~5 % of points
    dossier_id      TEXT,                    -- dossiersLegislatifsRefs.dossierRef; joins votes.dossier_id
    reunion_etat    TEXT NOT NULL,           -- réunion cycleDeVie.etat (Confirmé | Annulé | Supprimé | Eventuel)
    point_etat      TEXT,                    -- point cycleDeVie.etat
    published_at    DATE,                    -- cycleDeVie.chrono.creation, when the item was scheduled
    cancelled_at    DATE,                    -- cycleDeVie.chrono.cloture, set when cancelled
    objet_hash      TEXT,                    -- sha256 of objet; drives summary regeneration
    summary_plain   TEXT,                    -- Groq one-liner; NULL for stubs, by design
    theme           TEXT,                    -- one of VALID_THEMES, or NULL
    last_seen_at    TIMESTAMPTZ NOT NULL,    -- stamped on every ingestion run
    ingested_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

`point_uid` is verified present and unique across all 3 644 séance ODJ points in the export, so it is a safe natural key and no surrogate is needed (MON-77 removed exactly such a surrogate elsewhere).
Index `sitting_start` (every API query is a date window) and `dossier_id` (the join to `votes`).
No dbt mart: the API reads this table directly, as ADR-026 established for group pages.

**2. Refresh is soft-state plus `last_seen_at`. The upsert-only rule survives intact.**
Ingestion upserts on `point_uid` with `ON CONFLICT DO UPDATE` and stamps `last_seen_at` on every row it touches, including unchanged ones.
Nothing is ever deleted.
The API surfaces an item only when it was seen in the most recent completed ingestion run and its state is not `Annulé`/`Supprimé`.

This covers two distinct disappearance modes, which is why the freshness stamp is not redundant with `etat`:
the Assemblée usually *marks* a cancelled sitting (`Supprimé`, 27 % of séances), but an item silently dropped from the export would otherwise sit on the page as a phantom forever, and MON-208 could not measure how often that happens.

**3. Séance publique only (`@xsi:type = seance_type`).**
Commission réunions are not ingested, despite being the bulk of the export and having better dossier coverage (72 % vs 31 %).

**4. Dossier linking.** An item links to a scrutin through `dossier_id = votes.dossier_id`.
Where a dossier has several scrutins, bind to the earliest one on or after the sitting date, so an item points at the vote it actually scheduled rather than an unrelated later reading of the same bill.
Where no scrutin exists yet, the link falls back to the official AN dossier page, the construction MON-89 already uses on vote cards.

**5. Summaries are generated only where there is something to summarize.**
Groq `openai/gpt-oss-120b` at temperature 0.1, reusing the prompt and the `VALID_THEMES` set from `scripts/generate_vote_summaries.py`.
Items whose `objet` is a stub get **no LLM call and no summary**; the UI renders `point_type` instead.
A summary is regenerated when `objet_hash` changes.

**Reason:**

- **Why a new table rather than extending `votes`:** the two have different lifecycles and different cardinality. An agenda item exists before, and often without, a vote. Forcing them into `votes` would mean nullable-everything rows that break every existing query's assumption that a row means a vote happened, and would corrupt `mart_vote_summary` and the RAG vote chunks downstream.
- **Why denormalized rather than a `reunions` + `agenda_items` pair:** every read is "points for a date window", so the join would be paid on every request to save roughly 1 000 duplicated sitting rows. At this scale normalization buys nothing. Cancelling a sitting updates its handful of point rows in one statement.
- **Why soft-state over full-replace:** a delete-and-reinsert window breaks the no-DELETE rule outright, discards the record that something *was* scheduled and then pulled (which is itself civic information), and makes a mid-run ingestion failure visible to users as an empty agenda. Upsert keeps the pipeline re-runnable at any time, which is the property ADR-053 decision 8 exists to protect.
- **Why `last_seen_at` and not just `etat`:** `etat` covers cancellations the Assemblée announces. It cannot cover an item that quietly vanishes from the export. MON-208 deliberately deferred measuring silent churn because the feed exposes only current values; the freshness stamp makes that unmeasured risk structurally harmless instead of leaving it as an open question the page would eventually expose.
- **Why séance-only, against the better dossier coverage of commissions:** "what your committee is hearing this week" is a different product from "what gets voted this week", and MonÉlu's subject is votes. Ingesting commissions to keep them in reserve would double the summary spend and the ingestion surface for a product decision not yet taken. The parser is type-agnostic, so adding them later is a `--type` argument and a backfill, not a redesign.
- **Why the earliest scrutin on or after the sitting date:** a dossier accumulates scrutins across readings and years. Binding to the latest would make a 2024 agenda item link to a 2026 vote on the same bill; binding to the earliest overall would link forward to a vote that had already happened. Neither is what "here is how that sitting turned out" means.
- **Why no summary for stubs:** 16 % of ODJ points have `objet` values whose entire content is `Discussion` or `Questions au Gouvernement`. Sending one word to an LLM and rendering the result would produce invented specifics on a civic-transparency site, which is worse than showing the type label. Measured in MON-208, raised on MON-211.

**Impact:**
- MON-210 implements exactly the table above in `data/migrations/009_agenda.sql`, with no further schema decisions to make.
- MON-212's `GET /agenda` must filter on both freshness and state; an item not seen in the last run is invisible regardless of its `etat`.
- MON-213 renders `point_type` wherever `summary_plain` is NULL, and never renders a placeholder summary.
- ADR-053 decision 8 ("Upsert-only ingestion") is **unchanged and now applies here too**. This ADR does not create an exception to it; it shows the rule holds for a mutable source given a freshness column.
- Out of scope, deliberately: RAG indexing of agenda chunks, alert triggers (MON-91, and ADR-002 still defers the dispatch machinery), and bill-timeline deep links (MON-105).
- Scope note carried from MON-208 for MON-213: `Vote solennel` (84 points over two years) is the headline section and `Suite de la discussion` should be collapsed rather than listed per day, since the latter repeats across consecutive days of one bill.

**Trigger to revisit:** commission agenda demand (the parser already supports it, so this is a product call, not an engineering one); the AN publishing a real REST agenda API, which would supersede ADR-010's ZIP-only constraint; or observed phantom items surviving on the page, which would mean `last_seen_at` is being stamped incorrectly rather than that the model is wrong.

### Amendment (2026-12-19, #684): visibility follows the run that saw the row, not a timestamp

Decided by ADR-054 §7, which needs a record of every ingestion run before B3 publication (#796).

**What changes.**
Every pipeline run is now a row of `ingestion_runs` (`run_id`, `started_at`, `finished_at`, `status` in `running | succeeded | partial | failed`, the `since` window, and the cache scope it published), and every step it ran is a row of `ingestion_run_steps` (`run_id`, `step`, `status`, `critical`, `duration_s`, `rows_seen`), both from `data/migrations/025_ingestion_runs.sql`, RLS on and no policy.
A step is named after its script: `ingest_agenda`, `ingest_dossiers`, `update_party`.
`scripts/run_ingestion_prod.py` opens the run, writes each step's outcome as it ends, and closes the run `partial` when a non-critical step failed, `failed` when a critical one did.
A feed run on its own (`python scripts/ingest_agenda.py`) is a run of its own.
Every run that opens a ledger row holds the ingestion advisory lock while it is open, the pipeline and a feed on its own alike, so runs never overlap and run ids stamped on rows only grow; a feed that finds the lock taken refuses to start, and a feed given a pipeline's `--run-id` is covered by its parent's lock.
A run left `running` by a process that died is closed `failed` by the next run to take the lock.

`agenda_items`, `dossiers` and `dossier_actes` carry `last_seen_run_id`, the run that last saw them, and §2's "seen in the most recent completed ingestion run" now reads it:

- an agenda item is shown when its `last_seen_run_id` is at least that of the latest run whose `ingest_agenda` step succeeded with `rows_seen` above zero (`api/agenda_visibility.py`);
- an acte is shown when the run that last saw its dossier saw it too, `a.last_seen_run_id >= d.last_seen_run_id` (`api/routers/lois.py`).

**Why.**
The timestamp rule held only because each feed wrote a run in one transaction, so that `NOW()` gave every row of the run the same stamp; a run committed in batches would have shown only its last batch, with no failing test.
A run id is the same on every batch, so that dependency is gone.
The single transactions stay, for what a reader sees while a run is being written.
"The latest completed run" now means a step that succeeded: rows from a run still in progress, or from one whose step failed after its upsert committed, are shown, and nothing they would replace is hidden until a later step succeeds.
A completed run that wrote no item moves nothing, as before; `check_agenda_yield` is what fails a run whose feed stopped parsing.
`rows_seen` counts the rows stamped with the run's id when its step ends, under the lock, and never changes afterwards.
The cutoff is read from it rather than from the rows, because a later run restamps rows: once every item run 2 saw has been restamped by run 3, nothing carries run 2's id, and a cutoff read from the rows would fall back to run 1 and bring back what run 2 withdrew.

**What does not change.**
`last_seen_at` is still stamped on every run for one more release, then goes; the dbt tests on the acte tree still read it until then.
From #811, readers filter on `is_listed` instead of comparing `last_seen_run_id`, and `last_seen_at` goes after that (ADR-054's 2026-12-22 amendment, #808).
`ingested_at`, `changed_at` and dbt's source freshness are untouched here, as rule 24 requires: they move to `ingestion_runs` and `releases` only in the B3 cutover (ADR-054 §7, #796).

**Migration.**
Rows from before the migration get the legacy run 0, written only when the tables hold data, with its steps' `rows_seen`: the agenda items stamped with the latest `last_seen_at`, every dossier, and each acte stamped at least as late as its dossier.
Every other row keeps a NULL run id and stays hidden, so `GET /agenda` and every bill page show exactly what they showed before (`tests/integration/test_ingestion_runs.py`).

---

## ADR-031 - Null voted_at is a warn-only anomaly, not a hard test failure (MON-232)

**Date:** 2026-08-07
**Status:** Final

**Decision:** `votes.voted_at` stays nullable at ingestion (per ADR from MON-13's remediation), and null-dated rows stay filtered out of `stg_votes` and everything downstream.
The dbt source `not_null` test on `voted_at` (`transform/models/staging/sources.yml`) is downgraded to `severity: warn` instead of being dropped.

**Reason:**
Before this ADR, one upstream scrutin missing `dateScrutin` produced three contradictory outcomes at once: ingestion succeeded (by design, since MON-13 made the column nullable so a single bad record can't abort the whole `execute_batch`), the daily dbt test step failed hard and emailed a "stale data" alert that wasn't about staleness, and the vote itself never reached a mart or the API regardless of the test outcome.
Dropping the test entirely would remove the only visibility into how often this quirk actually happens.
Keeping it at `severity: warn` preserves that visibility in the dbt run output without blocking the daily pipeline or triggering a misleading failure email.
The staging filter is unchanged: a vote with no date is not something the API, marts, or RAG corpus can meaningfully render, so it stays invisible past `stg_votes` by design, not by accident.

**Impact:**
- `api/routers/votes.py`'s `NULLS LAST` keyset-cursor handling over `mart_vote_summary` cannot currently be exercised, since the mart can never contain a null `voted_at` row under this contract.
  It is kept as defense-in-depth rather than removed, since it only matters if the staging filter is ever relaxed, and the code cost of keeping it is small.
- Any future change to relax the `stg_votes` filter (e.g. surfacing undated votes in the UI) must revisit this ADR, since the warn-only test and the "invisible by design" framing both assume the filter stays in place.

**Trigger to revisit:** if the AN source starts omitting `dateScrutin` often enough that the warn becomes noise, or if a product decision surfaces undated votes to users instead of hiding them.

---

## ADR-034 - One canonical group-majority definition; quiz's tie-skip is a deliberate divergence (MON-228)

**Date:** 2026-08-10
**Status:** Final

**Decision:** "What did group X's majority vote on scrutin Y" is defined exactly one way, everywhere that a single majority position must be produced:

- **Formula:** plurality of the group's expressed positions (`pour`/`contre`/`abstention`) on that scrutin.
- **Tiebreak (MON-24):** when two or more positions tie for the top count, the tie resolves alphabetically — `abstention` < `contre` < `pour`. This is arbitrary but deterministic, which is the property that matters: the same tied scrutin must not resolve differently depending on which code path answers the question.

**Where it lives:** `transform/models/intermediate/int_party_vote_majority.sql` is the reference implementation (`select distinct on (party, vote_id) ... order by party, vote_id, position_count desc, position`) — it feeds `mart_party_alignment`, dissident counts, and `/deputies/{id}/dissident-votes`.
`api/routers/groups.py`'s `_majority_position` replicates the same formula and tiebreak in Python, over raw tables, rather than reading the mart — per ADR-026, group pages must keep working when the dbt marts are absent, and adding a mart dependency here isn't worth the Railway/dbt deploy-race risk (ADR-020). The ranking and the limits run in SQL (`SQL_GROUP_VOTES`, #722), so the query returns only the votes the page lists; the Python sort over those rows keeps the same order and tiebreak.

**Quiz is a deliberate exception, not a bug:** `api/routers/quiz.py`'s `compute_group_alignment` (MON-183/MON-228) skips scrutins where the group's top two positions tie, rather than picking one via the tiebreak. A quiz "you agree with group X on this vote" is a claim about a real stance; on a genuine tie there is no line to agree or disagree with, so asserting one via an arbitrary tiebreak would misrepresent the group's actual position. This means quiz agreement percentages and the group page's majority-line badges can legitimately disagree on a tied scrutin — that is intended, not the MON-228 bug (the bug was groups.py and dbt each using a *different, undocumented* tiebreak; quiz's skip was always intentional, just previously undocumented).

**Reason:** the diagnostic (`api_diagnostic_2026-08-05.md`, Finding #1) found the group majority computed three different ways — dbt's alphabetical tiebreak, groups.py's old pour-first priority order (`pour >= contre >= abstention`, which silently favored `pour` on every tie), and quiz's skip-ties — so a tied scrutin could show a majority position on `/groupes/[slug]` that the mart-derived dissident stats on the same page contradicted, and that the quiz would have excluded entirely. Same shape as ADR-019 (MON-22, presence rate): one civic-credibility metric needs one definition, or the platform contradicts itself depending on which endpoint answered the question.

**Rule:** any new consumer that must produce a single group-majority position either reads `int_party_vote_majority` / `mart_party_alignment` or copies `_majority_position`'s exact formula (max count, alphabetical tiebreak). A consumer that only needs "does the group have a clear line" (not asserting one on ties) may follow quiz's skip-ties pattern instead, but must say so explicitly in a docstring, the way `compute_group_alignment` does now. Do not invent a third behavior.

**Trigger to revisit:** if `int_party_vote_majority` ever changes its tiebreak (e.g. to a non-alphabetical rule), `groups.py`'s `_majority_position` must change in the same PR — the two are required to stay byte-for-byte equivalent, not just similar.

---

## ADR-032 - Snapshot table retention: purgeable past 12 months, purge job deferred until the size alert fires (MON-225)

**Date:** 2026-08-11
**Status:** Deferred - policy decided, automated purge not built

**Decision:** `verifications`, `chat_shares`, `quiz_shares`, and `feedback` are immutable-by-design (never updated) but not immortal-by-design: rows older than 12 months are purgeable, since a share/verdict/feedback row's value is overwhelmingly in the weeks after it is created (viral share spikes, active triage), not a permanent archive obligation.
`api_key_usage` is a rolling per-day-per-key counter, not a user-facing snapshot, so it is purgeable on a much shorter horizon (90 days) once it needs it - accounting only ever looks at the current billing period.
No automated purge job is built in this change. `pg_database_size()` is now surfaced in `/health` (`db_size_mb`, `db_size_warning` at 400 MB) and polled by `ingest_prod.yml`, which emails an alert past that threshold - the purge job is built when that alert actually fires, not preemptively.

**Reason:** These four tables accept anonymous public writes with no delete path, on a 500 MB Supabase free-tier database already dominated by `vote_positions` (~715k rows). Unbounded growth is a real risk (a scripted client could write ~14k rows/day/IP before the existing 10/min rate limit even engages), but at current traffic none of these tables are a meaningful fraction of the 500 MB budget - building a purge job now would be speculative engineering against a threat that hasn't materialized. Deciding the retention window now (rather than improvising it under pressure when the DB is actually full) is the part worth doing today; writing the `DELETE` job is not, per the project's usual "decide now, build on trigger" pattern (see ADR-002).
A `DELETE`-based purge is also a real behavior change worth flagging explicitly: it breaks the "upsert-only, nothing is ever deleted" property these tables have had since launch, and it means old `/chat/s/<id>`, `/verifier/v/<id>`, and `/quiz/s/<id>` share links will eventually 404. That is an acceptable tradeoff for a 12-month horizon on links whose value is front-loaded, but it should not happen silently - the purge job's implementation should link back to this ADR when it's built.

**Impact:**
- `ChatShareRequest.sources` / `ChatFeedbackRequest.sources` now go through a bounded `ShareSourceItem` model (`api/routers/search.py`) instead of `list[dict]`: per-item `content` capped at 4000 chars, `metadata` capped at 20 keys / 2000 serialized bytes with scalar-only values, `similarity` bounded to `[0, 1]`. This closes the "megabytes of arbitrary JSONB in one request" gap independently of the retention question.
- No migration, cron, or script is added by this ADR. A future purge job is a normal follow-up issue (`DELETE FROM <table> WHERE created_at < now() - interval '12 months'`, batched, run from a workflow step) - not urgent today.

**Trigger to build the purge job:** `db_size_warning` in `/health` goes true (>= 400 MB) and the growth is attributable to these tables (check via `scripts/check_db_size.py`), or a scripted-abuse pattern is observed in `api_key_usage`/share row counts well before the size threshold.

---

## ADR-033 — Local Airflow/MinIO stack archived (MON-239)

**Date:** 2026-08-11
**Status:** Final
**Related:** ADR-021 (MON-46, the AWS half of the same dead architecture)

**Decision:** The local Airflow/MinIO stack moves from the live tree to `archive/airflow-local/`, next to `archive/infra-aws/`. This covers `ingestion/dags/` (both DAGs), `ingestion/utils/bronze_writer.py`, `quality/expectations/` (the Great Expectations suites, used only by these DAGs), `Dockerfile.airflow`, `docker-compose.airflow.yml`, `requirements-airflow.txt`, `scripts/setup_minio.py`, and `tests/test_bronze_writer.py`. The nine Makefile targets that drive this stack (`setup-minio`, `airflow-up`, `airflow-down`, `airflow-logs`, `minio-up`, `airflow-ui`, `minio-ui`, `dag-deputies`, `dag-votes`) and the Airflow/MinIO block in `.env.example` are removed rather than archived, since they are pure orchestration with nothing to preserve as reference.

**Reason:**

ADR-021 archived the AWS/Terraform half of the Airflow+Spark architecture ADR-001 decided not to build. The local half survived because it runs (docker compose up works, the DAGs execute against real scripts), so nothing ever forced the question the AWS half faced. That made it look like live infrastructure rather than the other half of the same shelved design — same architecture, same verdict, just not yet applied to this half.

Three concrete costs, all cited in the MON-239 issue and confirmed while implementing this ADR:

- **It breaks under normal cleanup.** PR #145 deleted `requirements-airflow.txt` as apparently-dead and broke the Airflow image build; PR #146 restored it with a warning comment telling future readers not to repeat the mistake. A file that needs a comment to survive routine dead-code sweeps is a sign the architecture around it, not the comment, is the problem.
- **It inflates the ingestion test surface with no production payoff.** `tests/test_bronze_writer.py` stubs the `airflow` package itself just to import the DAG modules, and is excluded from the default pytest run via a `pyproject.toml` `--ignore` addopt (`boto3` isn't installed in CI). The June tests diagnostic found this was the deepest-covered part of ingestion — coverage effort spent on a path nothing in production calls.
- **It carries its own lint carve-out.** `ruff.toml` exempts `ingestion/*` from T201 (no-print) specifically because it's "the Airflow DAG path" — a standing exception whose only justification is that this code exists.

**Why archive over keeping it as a documented sandbox:** the alternative this ADR considered — write down why a local Airflow sandbox stays, with an owner and a smoke test — was rejected because there is no real owner (solo project) and no smoke test would do anything a code read can't: the two DAGs are thin wrappers that hash the fetch, write to MinIO Bronze, run a Great Expectations suite, and call the exact same `scripts/ingest_deputies.py` / `scripts/ingest_votes.py` / `scripts/ingest_positions.py` functions the GitHub Actions cron already calls directly (ADR-006). Keeping it "for local orchestration experiments" (the stack's own docker-compose comment) with no experiment currently running is the deferred-but-never-triggered pattern ADR-002/ADR-014 already reject for other features. Nothing is lost by archiving: the scripts underneath are untouched and still ingest production data every weekday via `ingest_prod.yml`.

**What's salvageable:** all of it, as reference. The DAGs demonstrate a working hash-based change-detection pattern (ADR-011 describes this exact design as "planned, not yet implemented" for a future promoted-to-production Airflow) and a Bronze-layer S3 writer — useful if Airflow is ever actually promoted per ADR-006's migration path (Local Docker → Astronomer → AWS EC2). Nothing here is rewritten or cleaned up before archiving; it moves as-is, same as ADR-021 archived Terraform as-is.

**Impact:**
- `archive/airflow-local/` holds the files listed above under their original relative paths, with its own `README.md` mirroring `archive/infra-aws/README.md`'s framing.
- `ingestion/` and `quality/` are removed from the live tree (both existed solely to support this stack — confirmed no other production code imports either package).
- `ruff.toml`'s `ingestion/*` T201 carve-out is removed along with the directory.
- `pyproject.toml`'s `--ignore=tests/test_bronze_writer.py` addopts line is removed along with the test file.
- `Makefile`, `docker-compose.yml`'s header comment, and `.env.example` lose their Airflow/MinIO references.
- ADR-006 ("Airflow runs locally only") and ADR-011 (hash-based change detection, "planned — not yet implemented") are **not superseded** — they describe what a promoted-to-production Airflow would look like, and stay accurate as forward-looking design notes even with today's sandbox implementation archived.
- Do NOT resurrect `ingestion/dags/`, `quality/`, or the Makefile Airflow/MinIO targets without a new ADR — the trigger below is the bar.

**Trigger to revisit:** GitHub Actions cron scheduling becomes a real bottleneck (finer-than-cron scheduling, DAG-level retries/backfill, or multi-step dependency graphs GitHub Actions can't express) — at that point, restore from `archive/airflow-local/` and follow ADR-006's migration path (Local Docker → Astronomer free tier → AWS EC2) rather than rebuilding from scratch.

---

## ADR-035 - Bill timelines are built on the dossier acte parcours, not on scrutins (MON-242)

**Date:** 2026-08-26
**Status:** Final
**Related:** ADR-030 (agenda storage, the pattern this follows and departs from), ADR-010 (AN publishes ZIPs, not an API), ADR-026 (no new mart for a page-shaped read)

**Decision:** MON-105's `/lois/[dossier_id]` pages are built on the **legislative acte parcours** ingested from the AN `Dossiers_Legislatifs` export, with scrutins attached to it, rather than on a list of scrutins grouped by `votes.dossier_id` as the epic proposed.
Two new tables (`dossiers`, `dossier_actes`) hold the parcours.
All 2 854 legislature-17 dossiers are ingested; only dossiers carrying at least one scrutin get a public page.
The page URL is `/lois/{dossier_uid}`.

### 1. The scrutin-only timeline the epic proposed does not work

MON-105 assumed `votes.dossier_id` is a usable grouping key across the legislature.
It is not, and the reason is a hard cutover in the upstream feed rather than a data-quality defect that can be patched.

Measured over the full `Scrutins.json.zip` export (8 434 scrutins, legislature 17):

| Period | Scrutins | Carrying `objet.dossierLegislatif` |
|---|---|---|
| 2024-10 through 2026-02 | 5 828 | **0 %** (2 rows) |
| 2026-03 through 2026-07 | 2 606 | **100 %** |

The Assemblée began populating `objet.dossierLegislatif` in March 2026 and has populated it on every scrutin since.
Nothing before that date carries it, and there is no evidence the AN intends to backfill.

The consequence is that only **75 distinct dossiers** in the entire legislature have even one linkable scrutin, and **59 of those 75 (79 %) opened before the cutover**.
Their scrutin history therefore begins months or years after the bill itself did.
"Fin de vie" (`DLR5L17N51670`) opened on 2025-03-11; its first linkable scrutin is 2026-06-22, a fifteen-month hole at the front of the page.

A page whose entire content is the post-March-2026 slice cannot answer "où en est cette loi ?" for four bills in five.
It would answer "what did the Assemblée vote on this bill recently", while presenting itself as the bill's full parcours.
On a civic-transparency site that is worse than not shipping the page.

**Why title matching was rejected as a repair.** Matching untagged scrutin `objet.libelle` text against the 75 known short titles recovers 908 of the 5 826 untagged scrutins (16 %) with no ambiguous matches.
That is a real but small gain, and it buys the wrong thing: it adds more amendment votes to pages that already have too many (see section 4), while doing nothing about the missing front half of the parcours, which is not made of scrutins at all.
Fuzzy string matching that silently attributes a vote to the wrong bill is exactly the failure mode this project cannot absorb.

**Why `voteRefs` was rejected as a better join.** The dossier export's decision actes carry a `voteRefs` field pointing at scrutin uids, which would be a cleaner join than `dossier_id`.
It is populated on only 206 of 617 decision actes, and there are just 617 decision actes across all 2 854 dossiers.
It is too sparse to replace the `dossier_id` join and is not ingested.

### 2. The acte parcours is the spine, and it is complete

`Dossiers_Legislatifs.json.zip` (10 MB, 2 854 `DLR5L17*` dossiers) carries, for every dossier, a nested `actesLegislatifs` tree of dated procedural steps from first deposit to promulgation.
Unlike the scrutin tagging, this is complete from the start of the legislature.
It is the only source that can say where a bill actually stands.

Each acte carries `codeActe` (`AN1-DEPOT`, `AN1-COM-FOND-RAPPORT`, `AN1-DEBATS-DEC`, `SN1-...`, `CMP-DEC`, `PROM`), a `libelleActe`, a `dateActe`, and, on decision actes, a `statutConclusion`.
That is enough to render a full vertical parcours with real dates, which is what the page's header question demands.

Scrutins attach to this spine where they exist, by `votes.dossier_id`, and are simply absent where the AN never tagged them.
The page then degrades honestly: the parcours is always complete, and the vote detail is richer for recent stages than for old ones.
This is a visible, explainable gap rather than a silent truncation.

### 3. Two tables, not one, and no JSONB parcours

```sql
CREATE TABLE IF NOT EXISTS dossiers (
    dossier_uid     TEXT PRIMARY KEY,        -- titreDossier uid, e.g. DLR5L17N51670; joins votes.dossier_id
    legislature     TEXT,                    -- carried through from the source; ingestion is scoped to L17, this is not a multi-legislature key
    titre           TEXT NOT NULL,           -- titreDossier.titre; the readable short title, median 94 chars
    titre_chemin    TEXT,                    -- titreDossier.titreChemin; stored for a future slug URL, not routed on
    procedure_code  TEXT,                    -- procedureParlementaire.code
    procedure_label TEXT,                    -- procedureParlementaire.libelle
    initiateur      TEXT,
    status          TEXT NOT NULL,           -- derived enum, section 5
    status_label    TEXT,                    -- raw statutConclusion.libelle of the deciding acte, verbatim
    current_stage   TEXT,                    -- codeActe of the last top-level acte, e.g. AN1, SN1, PROM
    parcours_start  DATE,                    -- earliest dateActe in the tree
    parcours_end    DATE,                    -- latest dateActe in the tree
    has_scrutins    BOOLEAN NOT NULL DEFAULT FALSE,  -- drives page scope, section 6
    last_seen_at    TIMESTAMPTZ NOT NULL,
    ingested_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS dossier_actes (
    dossier_uid     TEXT NOT NULL REFERENCES dossiers(dossier_uid) ON DELETE CASCADE,
    acte_uid        TEXT NOT NULL,           -- acteLegislatif uid, e.g. L17-VD223914DEC
    parent_uid      TEXT,                    -- enclosing acte_uid within the same dossier; NULL at top level
    depth           SMALLINT NOT NULL,       -- 0 for a top-level stage
    ordinal         INTEGER NOT NULL,        -- document order within the parent, preserves sibling sequence
    code_acte       TEXT NOT NULL,
    acte_type       TEXT,                    -- @xsi:type, e.g. Decision_Type, Etape_Type
    libelle         TEXT,                    -- libelleActe.nomCanonique
    date_acte       DATE,
    statut_label    TEXT,                    -- statutConclusion.libelle, verbatim
    organe_ref      TEXT,
    last_seen_at    TIMESTAMPTZ NOT NULL,
    ingested_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (dossier_uid, acte_uid)
);

CREATE INDEX IF NOT EXISTS idx_dossiers_status ON dossiers (status);
CREATE INDEX IF NOT EXISTS idx_dossiers_scrutin_pages ON dossiers (dossier_uid) WHERE has_scrutins;
CREATE INDEX IF NOT EXISTS idx_dossier_actes_order ON dossier_actes (dossier_uid, ordinal);
CREATE INDEX IF NOT EXISTS idx_dossier_actes_date ON dossier_actes (date_acte);
```

**The acte primary key is composite, and that is not a formality.**
Measured over the export, the 2 854 legislature-17 dossiers flatten to **20 485 acte rows carrying 20 442 distinct uids**: every acte has a uid, but **43 uids appear in two different dossiers each** (never twice within one dossier).
They are shared procedural events, typically where dossiers were merged: `L17-VD223530` is `AN21-DGVT` on `DLR5L17N51427` and `ANNLEC-DGVT` on `DLR5L17N50588`.
`acte_uid` alone as the primary key would therefore fail on ingestion.
`(dossier_uid, acte_uid)` is verified unique across the whole export and models the real relationship, which is that one procedural event can legitimately belong to two dossiers.

**Why two tables rather than ADR-030's single denormalized one.** ADR-030 denormalized because every agenda read is a date window across many parents, so a join would be paid on every request to save a thousand duplicated sitting rows.
The shape here is the opposite: the parent is always fixed (one dossier) and the children *are* the page content.
The acte is the timeline node, the thing rendered and the thing a scrutin binds to by date.

**Why not a JSONB `parcours` column on `dossiers`.** It would serve the one-dossier read in a single row, but it moves the acte-to-scrutin join out of SQL and into Python, makes the parcours untestable by dbt, and makes "which bills reached CMP" a JSONB scan instead of an index lookup.
At 20 485 acte rows across 2 854 dossiers the normalized form costs nothing.
The nesting is preserved by `parent_uid` / `depth` / `ordinal` rather than by document structure, so the tree can be rebuilt for rendering in one ordered pass.

**Why no dbt mart.** As in ADR-026 (groups) and ADR-030 (agenda), the API reads these tables directly.
The read is page-shaped, not analytical, and a mart would add a build step between ingestion and a page that needs no aggregation.

**Upsert-only, as everywhere else.** Both tables are keyed on the AN's own uids, upserted with `ON CONFLICT DO UPDATE`, and stamped with `last_seen_at` on every run.
Nothing is deleted, so ADR-053 decision 8 holds unchanged.
`dossier_actes` rows that vanish from the export keep their stale `last_seen_at` and are filtered out on read, exactly as ADR-030 §2 does for agenda items.
Since #684 the comparison reads `last_seen_run_id`, the run that last saw the row, rather than the timestamp (ADR-030's 2026-12-19 amendment).
From #811 it reads `dossier_actes.is_listed`, which each complete dossiers run sets (ADR-054's 2026-12-22 amendment, #808).

### 4. The timeline is headline-first; amendment scrutins collapse

Of the 2 606 tagged scrutins, **96 % are amendment or article votes** (2 262 amendments, 239 articles) against just 71 "ensemble" votes, 19 motions and 17 others.
The median dossier has **one** headline scrutin; `DLR5L17N54085` has 422 scrutins of which 395 are amendments.

This read "87 %" until MON-243 implemented the classifier and re-measured: the absolute counts were right and the percentage was an arithmetic slip - 2 262 + 239 of 2 606 is 96 %.
The re-measurement over the whole export on 2026-09-22 found 2 261 amendments, 241 articles, 72 "ensemble", 19 motions and 15 others over 2 608 tagged scrutins, so the counts themselves stand.
The decision this section makes is unaffected by the correction: it gets stronger, not weaker.

A literal "vertical timeline of every scrutin attached to the dossier", as MON-105 words it, is therefore 400 rows of amendment noise around four meaningful nodes.

Rendering rule: a scrutin is a timeline node when it is a vote on the whole text, a motion, or otherwise not an amendment or single-article vote.
Amendment and article scrutins are collapsed into a count on the acte they fall under, expandable on demand, never listed inline by default.
This is the same judgment ADR-030's scope note made for `Suite de la discussion` on the agenda.

Classification is done from `objet.libelle` at ingestion time and stored on `votes` as `scrutin_kind TEXT` (`ensemble` | `motion` | `amendement` | `article` | `autre`), added by the same migration as the two tables above.
It is not recomputed per request, and it is not a `dossier_actes` column: it is a property of the scrutin, and `GET /votes` benefits from it independently of any bill page.

### 5. Status is derived by ordered prefix rules over free text, and both forms are stored

`statutConclusion.libelle` is **free text, not an enum**.
Across 617 decision actes there are more than fifteen distinct values, including "adoptée", "adopté", "modifiée", "Accord", "adoptée sans modification", "rejeté", "considérée comme définitive en application de l'article 151-7 du Règlement", and "adopté, dans les conditions prévues à l'article 45, alinéa 3, de la Constitution".

So status derivation must not match on equality.
It is an ordered rule list resolving to one of seven values, written against `codeActe` structure rather than against prose.
The thirteen top-level `codeActe` values observed in legislature 17 fall into three groups:

- **Reading stages:** `AN1`, `AN2`, `AN20`, `AN21`, `ANNLEC`, `ANLUNI`, `ANLDEF`, `SN1`, `SN2`, `SNNLEC`, `CMP`
- **Post-parliamentary:** `PROM` (promulgation), `CC` (Conseil constitutionnel)
- **Sub-acte prefixes within a reading stage:** `-DEPOT` (deposit), `-COM` (commission), `-DEBATS` (séance), `-DEC` (decision)

Rules are evaluated **top to bottom, first match wins**, over the dossier's flattened acte tree.
`decisions` means the `Decision_Type` actes carrying a `dateActe`, sorted by that date; `latest` is the last of them.

| # | `status` | Citizen-facing label | Condition |
|---|---|---|---|
| 1 | `promulguee` | Promulguée | a `PROM` top-level acte exists |
| 2 | `conseil_constitutionnel` | Devant le Conseil constitutionnel | a `CC` top-level acte exists |
| 3 | `rejetee` | Rejetée | `latest.statut_label` normalises to a first word starting `rejet` |
| 4 | `adoptee_definitivement` | Adoptée définitivement | `latest.statut_label` first word starts `adopt`, `latest` sits in the only reading stage the dossier has, and that stage is the last in document order |
| 5 | `deposee` | Déposée | there are no decisions and no `-COM` acte |
| 6 | `en_commission` | En commission | there are no decisions and a `-COM` acte exists |
| 7 | `en_navette` | En navette parlementaire | everything else |

Rule 7 is a total fallback, so the rule set always resolves and never needs an "unknown" value.
"Normalises" means lowercased and stripped of accents before the prefix test, so "rejeté", "rejetée" and "rejet du texte par la commission préalable" all satisfy rule 3, and the `article 45, alinéa 3` and `sans modification` variants all satisfy rule 4's first test.
Match the **first word only**: the long constitutional labels always lead with the outcome word, and prefix-matching the whole string would need one rule per variant.

Rule 4 is deliberately conservative: a text adopted at first reading with a second chamber still to come is genuinely in navette, not finished, so it falls to rule 7 rather than claiming a conclusion the parcours does not support.
That is also where "Accord" (CMP), "modifiée", and "considérée comme définitive en application de l'article 151-7 du Règlement" land, each with its raw label displayed.

These rules were run over all 2 854 dossiers before being written down, and over the 75 that actually get a page:

| `status` | All 2 854 | The 75 with a page |
|---|---|---|
| `promulguee` | 107 | **36** |
| `en_navette` | 175 | **32** |
| `rejetee` | 20 | **3** |
| `adoptee_definitivement` | 32 | **2** |
| `deposee` | 428 | 1 |
| `en_commission` | 2 090 | 1 |
| `conseil_constitutionnel` | 2 | 0 |
| unresolved | **0** | **0** |

`en_commission` dominating the full set is expected and harmless: it is the 2 090 propositions de loi that were deposited, referred to committee, and never scheduled, none of which gets a page.
Across the dossiers that do get one the field is well spread and carries real information, which is the test that mattered.

MON-243 must implement these seven rules as written and assert the totality property in a unit test.

### 6. Ingest all 2 854 dossiers, publish pages for the ones with scrutins

Ingestion covers every `DLR5L17*` dossier.
The export is 10 MB and parses in seconds, so filtering at ingestion time would save nothing and would make the `has_scrutins` flag impossible to maintain as new scrutins arrive.

Pages are published only where `has_scrutins` is true, which is 75 dossiers today.
The remaining 2 779 are propositions de loi that were deposited and never debated; a page for one would show a single "déposée" node and nothing else.
Publishing 2 779 near-empty pages would be thin content on a site whose SEO case rests on being the one source that answers the question properly.

`has_scrutins` is recomputed at the end of every ingestion run from `votes.dossier_id`, so a bill acquires its page automatically on its first scrutin.

**Measured after MON-243 shipped: the flag lands on 70 dossiers, not 75, and that is correct.**
74 distinct well-formed refs exist in `votes.dossier_id`; four of them - `DLR5L16N49263`, `DLR5L16N49868`, `DLR5L16N49075`, `DLR5L16N49364` - are **legislature 16** dossiers, carried over from texts that began before this legislature.
This export is L17-scoped, so they have no `dossiers` row and get no page.
That is the intended outcome and not a gap to close: ingesting the L16 export to publish four pages whose parcours mostly predates the site's own data horizon buys nothing.
What it does mean is that a scrutin can carry a `dossier_id` that resolves to nothing, so MON-244's `GET /lois/{dossier_uid}` must 404 on those and MON-245 must render "no bill page" rather than treating the dangling ref as an error.

**`GET /lois` and the sitemap read the flag, not a hardcoded list.**
No slug map is hardcoded here, unlike ADR-026's group slugs: group labels are a closed set of twelve political facts, whereas dossiers are an open, growing set.

### 7. The URL is the dossier uid

`/lois/{dossier_uid}`, for example `/lois/DLR5L17N51670`.

`titreChemin` is unique across all 75 in-scope dossiers and near-unique across all 2 854 (one collision, 19 nulls), which makes it tempting as a readable slug.
It is rejected as the route key: it is only empirically unique, it is up to 134 characters long, and it is an upstream string that can change under us and silently break every inbound link and share card.
The uid is what `votes.dossier_id`, `agenda_items.dossier_id`, and MON-89's external link already carry, so routing on it means no translation layer anywhere.

The SEO cost is small: descriptive words carry far more weight in the `<title>`, `<h1>` and body copy, all of which MON-247 sets from `titre`.
`titre_chemin` is stored so a future `/lois/{slug}` alias that 301s to the canonical uid route is an additive follow-up, not a rewrite.

### 8. No LLM for the header

`titreDossier.titre` is already the short readable name, not a bureaucratic long form: "Fin de vie", "Projet de loi relatif à la protection des enfants".
Median length is 94 characters, p90 is 171.
It is identical to the short `dossierLegislatif.libelle` the scrutin feed carries.

So the header uses the AN title verbatim, with no generation step.
This is the same judgment as ADR-030 §5: do not send an LLM something that is already adequate, and do not invent specifics on a civic-transparency site.
A Groq one-liner for the long-tail titles above p90 is a legitimate later idea and is explicitly **not** part of MON-105.

The epic's premise that this could reuse existing work does not hold.
`rag/pipeline/chunk_law_summaries.py` produces per-vote **party-breakdown** chunks for the top 20 votes by turnout, keyed on `vote_id`.
They are named `law_summary` but they are not per-dossier summaries and cannot seed a bill header.

### 9. Production `votes.dossier_id` was corrupt and has been backfilled (resolved, MON-258)

`scripts/ingest_votes.py` stored the Python `repr()` of the `dossierLegislatif` dict instead of its `dossierRef` until commit `7e29131` (2026-07-13, MON-89 review).
The AN began tagging in March 2026.
Every scrutin ingested between those two dates was written with the broken form, and the daily cron's 30-day `--since` window has only healed rows from roughly 2026-06-13 onward.

This is confirmed live in production today: `GET /votes/VTANR5L17V5994` returns

```
"{'libelle': 'Projet de loi relatif à la lutte contre les fraudes sociales et fiscales', ...}"
```

where `DLR5L17N52985` is expected.
On the order of 1 700 of the 2 606 usable tagged scrutins are affected, which is the majority of the only data this feature can use.

`frontend/src/app/votes/[id]/VoteDetailClient.tsx:141` masks this with a regex guard, which is why it has not been visible.

This is tracked as **MON-258**, filed separately from the MON-105 epic because it is corrupting live data today and its fix does not depend on anything else here.
It blocks MON-243: `has_scrutins` computed against the corrupt column lands at roughly 8 dossiers instead of 75, and `GET /lois` returns near-empty parcours until it runs.
It must re-extract `dossierRef` from the stored repr where possible, re-ingest with a wide `--since` where not, and add a guard so a non-conforming `dossier_id` cannot ship silently again.

**Resolved 2026-09-02 (MON-258).**
`scripts/backfill_dossier_ids.py` (deleted in #742 once it had run) extracted the reference from all 1 570 corrupt rows with a narrow regex anchored on the `'dossierRef':` key - none needed re-ingestion.
Production now holds 2 607 well-formed refs over 74 distinct dossiers, and a second run of the script changes zero rows.
`check_dossier_refs()` in `ingest_votes.py` is the guard: `parse_vote` drops a reference that fails `^DLR[A-Za-z0-9]+$` rather than storing it, and the run exits 1 when more than `SKIP_RATE_THRESHOLD` of the dossier-carrying scrutins are malformed.
Scrutins with no dossier at all are excluded from that ratio - an all-null run is normal history for anything before 2026-03, not a regression.
What remains is the sparsity in §1, which is upstream and permanent.

**Reason (summary):**

The epic was written from the shape of the data as it appears today on recent votes, where `dossier_id` is present and clean.
Measuring the full export showed that appearance is four months old, that it covers a fifth of the relevant bills' actual history, and that the field is corrupt in production for most of the period where it exists at all.
Building the page on the acte parcours instead costs one extra table and one extra ingestion step, and produces a page that is correct for every bill rather than for the sixteen that happen to postdate the cutover.

**Impact:**

- MON-243 implements exactly the two tables above, plus `votes.scrutin_kind`. The `votes.dossier_id` backfill is MON-258, which blocks it. **Shipped 2026-09-23 (GH #368 / PR #420)** as `data/migrations/012_dossiers.sql` - `011` had been taken by GH #353 by then - and `scripts/ingest_dossiers.py`, a non-critical step in `run_ingestion_prod.py`. The same migration indexes `votes.dossier_id`, which this ADR turns from a display field into a join key.
- MON-244's `GET /lois/{dossier_uid}` returns the acte parcours as the primary array, with scrutins attached to actes, not a flat scrutin list. It must expose the amendment counts separately from headline scrutins.
- MON-245 renders actes as the timeline spine and never lists amendment scrutins inline by default. It shows the raw `status_label` next to the derived badge.
- MON-247's sitemap reads `has_scrutins`, so it emits on the order of 75 URLs, not 2 854. The 50 000-URL concern raised on that issue does not materialize.
- The horizon caveat MON-242 was asked to decide is **not** about the Supabase 2025-07-01 limit, which is nearly irrelevant here (74 of 75 dossiers have a scrutin after it). It is about the AN's 2026-03 tagging cutover, and the acte spine is the answer to it rather than a disclaimer.
- Do NOT group votes by `dossier_id` alone to build a bill page. Do NOT fuzzy-match scrutin titles to bills. Do NOT publish a page for a dossier with no scrutins. Do NOT route `/lois` on `titreChemin`. Do NOT discard `statutConclusion.libelle` in favour of the derived enum.
- Out of scope, deliberately: RAG indexing of dossier chunks, "follow this law" (MON-91, still deferred by ADR-002), Sénat-side acte detail beyond what the export already carries, and generated plain-French bill summaries.

**Trigger to revisit:** the Assemblée backfills `objet.dossierLegislatif` onto pre-March-2026 scrutins, which would make the scrutin timeline complete on its own and reduce the acte parcours to supporting context; the AN publishing a real dossier API, which would supersede ADR-010's ZIP-only constraint; or the in-scope dossier count growing past roughly a thousand, at which point the sitemap and the `GET /lois` pagination assumptions in MON-247 need re-checking.

---

## ADR-036 - The share-snapshot corpus is noindex, not merely unlisted (MON-264)

**Date:** 2026-09-06
**Status:** Final
**Related:** ADR-022 (verification snapshots), ADR-024 (chat snapshots), ADR-025/ADR-028 (quiz snapshots and the `include_answers` opt-in), ADR-032 (snapshot retention)

**Decision:** `/chat/s/[id]`, `/verifier/v/[id]` and `/quiz/s/[id]` declare `robots: { index: false, follow: true }`.
They stay out of the sitemap, as they already were, and they are now out of the index as well.
Share links keep working exactly as before - they are unguessable UUIDs meant to be sent to a person, not documents meant to be found by a stranger through a search engine.

This closes MON-263 (`ClaimReview` JSON-LD on verdict pages) as won't-do: `ClaimReview` on a `noindex` page is inert, since Google's Fact Check ingestion needs a crawlable, indexable URL, and emitting it would in any case be MonÉlu formally publishing a fact-check rating over an unmoderated corpus.

**Reason:**

The state this replaces was not a decision. `sitemap.ts` omitted the three snapshot routes with an explanatory comment, but `robots.ts` allows every crawler on `/` with only `/partager` and `/~offline` disallowed, and none of the three pages set `noindex`. Absence from a sitemap is a discovery hint, not a directive: the moment anyone posts a share link on a forum or a social account, the page is fully indexable. So the corpus was already one external link away from being indexed, under a policy nobody had chosen. Writing the intent into the pages makes it enforced rather than merely documented.

**Why not curate a subset** (the option MON-264 itself recommended): curation needs an editorial flag on `verifications`/`chat_shares`, someone to set it, and a `/questions` index page. This project has no admin surface at all - no auth, no CMS, no moderation queue - so the promotion step has no operator. A quality gate that nobody runs is a guarantee on paper only, which is the same objection ADR-033 raised against keeping a sandbox with no real owner, and the deferred-but-never-triggered pattern ADR-002 and ADR-014 already reject elsewhere. If a curation workflow ever acquires a real operator, lifting a `noindex` is a one-line change per route; building the flag now against a process that does not exist is not.

**Why not index chat and verify wholesale:** the corpus is user-submitted questions and claims answered by a RAG chain that can be wrong. Indexing it means MonÉlu's domain hosts and ranks arbitrary third-party text under MonÉlu's authority - anyone can POST a defamatory claim to `/verify/` and get a permanent, MonÉlu-branded, search-visible URL for it. For a product whose entire premise is trustworthiness, a wrong answer ranking as MonÉlu's is worse than not ranking at all. The unbounded, thin, near-duplicate page count is a textbook index-bloat pattern on top of that.

`/quiz/s/*` has an additional, independent reason: per ADR-028 its stored `result` can carry the sharer's own answers when they opt into friend comparison. That is personal political opinion, and it must not be search-indexable regardless of what is decided for the other two.

**What is given up:** this is genuinely the only content MonÉlu produces that is natively in the question→grounded-answer-with-citations shape LLM search rewards, and it grows for free as users share. That upside is real and is being declined, deliberately, because it is inseparable from putting unmoderated text under the site's name.

**Impact:**
- `SNAPSHOT_ROBOTS` is defined once in `frontend/src/lib/seo.ts` and imported by the three routes, the same single-definition rule `frontend_base_url()` follows on the backend. It is a policy that must be identical everywhere it appears, so it must not be re-declared per route.
- The three snapshot pages apply it in `generateMetadata`, including on the early-return path taken when the snapshot fetch fails - a `noindex` that disappears when the API is down is not a policy.
- **Social sharing is unaffected.** `noindex` is a search-engine directive; link unfurlers do not honor it, and the `openGraph`/`twitter` metadata and the `opengraph-image` routes are untouched. A shared link still renders its preview card exactly as before - which is the entire point of these pages. The `opengraph-image.tsx` routes need no directive of their own: image routes carry no robots meta, and image indexing follows the parent page's.
- `follow: true`, not `false`: the outbound links on these pages point at `/chat`, `/quiz` and vote pages that *should* be crawled. Only the snapshot document itself is withheld.
- Canonicals stay. A `noindex` page still benefits from claiming its own URL across preview hosts (MON-269), and `canonical.test.ts` continues to require one.
- `frontend/__tests__/app/snapshot-noindex.test.ts` enforces this: each of the three routes must declare `index: false`, and the list is checked against the real filesystem so a renamed route cannot silently drop out.
- Do NOT add these routes to `sitemap.ts`, and do NOT add `ClaimReview`, `QAPage` or any other rich-result markup to them - markup is a request to be surfaced, which is exactly what this ADR declines.
- MON-263 is closed as won't-do under this ADR rather than deferred, since it is not waiting on a date or a threshold - it is waiting on a different answer to this question.

**Trigger to revisit:** a real moderation operator exists for the snapshot corpus - a person or an automated gate that actually reviews a verdict before it is promoted - at which point option 2 (a curated `/questions` index carrying `QAPage`, and `ClaimReview` on promoted verdicts only) becomes buildable as filed, and this ADR is superseded rather than amended. Absent that, growth in share volume is not a trigger: more unmoderated pages is an argument for this decision, not against it.

---

## ADR-037 - The RAG index has one build mode: full rebuild into a staging table (MON-256)

**Date:** 2026-09-08
**Status:** Final
**Related:** ADR-032 (snapshot retention and the 500 MB size alert), MON-233 (the atomic swap this completes), MON-218 (why the rebuild became unconditional), MON-225 (the free-tier cap)

**Decision:** `python -m rag.pipeline.index_manager build` has no `--since` flag and no incremental mode.
Every build embeds the whole corpus into `document_chunks_staging` and swaps it in with `ALTER TABLE ... RENAME`.
Every exit path that does not complete that swap drops the staging table, including the SIGTERM a GitHub Actions job timeout or a cancelled workflow sends.
Whatever still survives - SIGKILL cannot be caught - is reported by `staging_chunk_count()` and by `/health`'s `rag_staging_chunks`.

**Reason:**

MON-233 made the full rebuild atomic so a mid-run failure could not leave `/search` blind, and it did that correctly for exceptions.
It did not cover the process being killed. `ingest_prod.yml` runs the whole job - ingestion, a full re-embed, `dbt run`/`test`/`snapshot`/`source freshness` - under a single `timeout-minutes: 30`, and a timeout or a cancel sends SIGTERM first.
Under the default disposition that ends the process without unwinding, so the `except` block never ran and the staging table survived with however many `vector(1536)` rows had been embedded: roughly 35-40 MB at ~5,900 chunks, on a tier ADR-032 is already rationing at 500 MB.
It self-healed on the next successful run, but nothing said it had happened, and the one instrument pointed at this - `/health`'s `db_size_mb`, polled daily by the workflow's MON-225 probe - would have read the jump as organic growth.

A SIGTERM handler that raises turns the kill into an ordinary exception, so the cleanup that already existed simply runs. That is the whole fix for the catchable case; the reporting exists for the case that stays uncatchable.

**Why the incremental path is removed rather than kept:**

It had no caller. `ingest_prod.yml` and the `make rag-index` target both run a bare `build`, and have since MON-218 made the daily rebuild unconditional - a party change or a corrected vote arrives with no new votes, so a new-votes-only refresh was skipping the days that most needed it.
That leaves `--since` as roughly sixty lines exercised by nothing, which is the state ADR-033 archived the Airflow stack for.

It also contradicts the contract this same module now advertises. The incremental path issued `DELETE FROM document_chunks` for the aggregate chunks and then embedded into the live table, so a crash between the delete and the embed left production search missing its party and global chunks - precisely the failure MON-233 removed from the full path. Two build modes with opposite safety properties behind one command is worse than one mode.

**Why not the third option - full rebuild weekly, `--since` on weekdays:**
it trades a real safety property for an unmeasured cost saving. A full re-index is about $0.006; six days of incremental builds saves fractions of a cent and buys back the non-atomic write path, plus a corpus whose correctness now depends on a code path with no tests and no production mileage. If embedding spend ever becomes material, the answer is to make the *staged* build incremental - embed only what changed into the staging table, copying the rest - not to reintroduce writes against the live index.

**Impact:**
- `build_index()` takes no arguments. `tests/unit/test_index_manager_staging.py` asserts the argparse `--since` literal and `DELETE FROM document_chunks` are both absent from the module, so the path cannot drift back in.
- `_build_full_index_atomic` is `try/finally` on a `swapped` flag rather than `except Exception`: a build that ends any other way than a completed swap drops the staging table. A failure inside that drop is printed, never allowed to mask the error that caused it.
- `_raise_on_termination` installs the SIGTERM/SIGINT handlers only for the build and restores the previous ones on the way out, and no-ops off the main thread where `signal.signal` is unavailable.
- `/health` gains `rag_staging_chunks`: `null` normally, a row count when the table exists. It is deliberately **not** part of `status` - a rebuild in flight is a legitimate cause, and a health check that goes yellow every morning during ingestion teaches people to ignore it.
- The daily workflow is unchanged. Its DB-size probe runs *after* the RAG build, which recreates the staging table from scratch, so an orphan from the previous day is already gone by the time the probe reads `/health` - the orphan is visible to a human or an external monitor in the window between the two runs, not to that step.

**Trigger to revisit:** embedding spend becomes material (a corpus large enough that $0.006/day is no longer noise), at which point build incrementally *into the staging table* and keep the swap. A second trigger: if `rag_staging_chunks` is ever observed non-null outside a build window, SIGTERM handling did not cover the real kill path and the orphan needs an active cleanup - a startup sweep in `migrate.py` - rather than a report.


### Amendment (2026-11-30, #757): the staged build reuses unchanged vectors

The trigger to revisit fired on runtime, not on spend.
On 2026-11-27 the RAG step of `ingest_prod.yml` took 547 s, about 517 s of it embedding and uploading some 8,000 chunks from a GitHub runner on the far side of the Atlantic from Supabase, inside a job that takes 12 to 28 minutes under `timeout-minutes: 30` and was cancelled at that limit on 2026-11-02.
On a normal day a few hundred chunks change.

**Decision:** the build stays one mode, full and staged, and keeps the swap.
What changes is how the staging table is filled:

- Every chunk is still built from the database on every run.
- `copy_unchanged` (`rag/pipeline/embedder.py`) copies, inside the database, the vector of every chunk whose text the live `document_chunks` already holds, matched on the SHA-256 of the UTF-8 text.
  The new chunk's metadata is kept; only the text and its vector are reused.
- Only the remaining chunks are sent to OpenAI and inserted.
- Reuse only ever writes into the staging table. The live table is read, never written, before the swap; the rule in the decisions index that no path writes to the live `document_chunks` stands.

**The model tag.** A vector is only reusable if the same model produced it, and a table of vectors does not say which model that was.
`_create_staging_table` records `EMBEDDING_MODEL` with `COMMENT ON TABLE`, through `tag_embedding_model`, and the comment moves with the table when the swap renames it into place.
`copy_unchanged` reads nothing from a live table whose comment is missing or names another model, so:

- changing `EMBEDDING_MODEL` re-embeds the whole corpus on the next build;
- the first build after #757 re-embeds in full, because the index it replaces was never tagged;
- an index restored from a dump without comments, or recreated by hand, is re-embedded rather than trusted.

**Rule:** nothing but `tag_embedding_model` writes a comment on `document_chunks` or `document_chunks_staging`.
A comment written for documentation would either stop all reuse or, if it happened to name the current model on a table of vectors from another one, silently break retrieval.

**Impact:**
- `tests/integration/test_rag_embedding_reuse.py` covers the matching, the kept metadata, and the refusal to reuse from an untagged table or one tagged with another model.
- `tests/integration/test_rag_model_tag_survives_build.py` runs the real `_create_staging_table` and `_swap_in_staging_table` and checks that `document_chunks` carries the tag afterwards and that a second build reuses every chunk.
- Measured at 100 ms RTT with a stubbed OpenAI client: 456 s and 228 embedding calls before, 33 s and none on an unchanged corpus.

---

## ADR-038 - gpt-oss keeps the Llama prompts unchanged; the eval's keyword scoring is the weak part (#386)

**Date:** 2026-09-13
**Status:** Final

**Decision:** keep `openai/gpt-oss-120b` and the existing prompts as they are.
The swap made under outage pressure in #351 is confirmed as no quality regression, so nothing is retuned and `tests/live/test_groq_contract.py` fixtures are left alone.

**Evidence:** a local MLflow sweep on 2026-09-13 against the full local corpus (577 deputies, 5 380 votes, 800 k positions, 6 092 chunks), compared with the last complete Llama run, `monelu-rag-phase_a_k5` of 2026-07-04.

| Metric | Llama 3.3 70B (2026-07-04) | gpt-oss-120b (2026-09-13) |
|---|---|---|
| keyword_score, `phase_a_k5` | 1.000 | 0.951 |
| keyword_score, `phase_b_final` | not recorded | 0.980 |
| routing_accuracy | 0.824 | 1.000 |
| SQL-routed questions | 14/17 | 13/17 |
| rag_avg_similarity | not recorded | 0.642 |

Routing improved outright, from 0.824 to a clean sweep.
Retrieval is unchanged, as expected: the embeddings never changed, and 0.642 sits just above the 0.622 that ADR-008's pin-off arm measured on the same metric.

**Read the two columns as two observations, not as a controlled experiment.**
The runs are two months apart on different corpora, and `_get_live_counts()` derives the router suite's expected keywords from the database at eval time, so both the ground truth and the retrieved corpus moved between them.
Which database the July run used is no longer recoverable.
The argument for "no regression" rests on the per-question breakdown below, where every deficit has an identified non-model cause, rather than on the difference between two keyword_score averages.

**Why the keyword_score gap is not a quality gap:** every deficit in the first sweep was traced to the harness or the environment, not to the model.

- `router - discipline RN` scored 0/2 because `analytics_marts.mart_party_alignment` was empty in the local database, so `execute_intent` returned None and the question fell through to RAG.
  `classify_intent` returned the correct `party_alignment` on three consecutive probes.
  Building the marts locally (`dbt run`, 575 rows) moved routing_accuracy from 0.941 to 1.000 and the question to 2/2.
  The eval silently depends on dbt marts existing, which is worth knowing before reading any future run.
- `retrieval - Braun-Pivet présence` scores 2/3 against a correct answer.
  The model writes "Braun‑Pivet" with a non-breaking hyphen (U+2011) and `keyword_score` is a plain substring match, so the keyword "Braun-Pivet" misses.
  This is the only remaining deficit in the clean run.
- `retrieval - Attal PLFSS vote` scored 1/2 in one sweep and 2/2 in the next, because the model sometimes expands "PLFSS" to "projet de loi de financement de la sécurité sociale".
  Both answers were factually correct and cited a real scrutin.

**What this says about the eval:** `keyword_score` measures surface form, not correctness, so it penalises a right answer for its typography and moves between runs on synonym choice.
Read it as a smoke test, not a quality score, and read the per-question breakdown before concluding anything from the average.
Normalising Unicode punctuation and accepting known synonyms would remove both artifacts, and is deliberately left undone here because it changes the metric that the historical runs were recorded under.

**The stale half of #386:** the issue asks whether `extract_confidence` still receives well-formed `Confiance:` trailers.
It does not receive them from anywhere, and nothing depends on it.
Since ADR-016 confidence is computed from retrieval quality, no production prompt asks for a trailer, and `extract_confidence()` only strips a stray one defensively.
`tests/live/test_groq_contract.py` still prompts for a `Confiance: haute|moyenne|faible` trailer that no production call site requests, which is harmless but tests a format the app no longer uses.

**Trigger to revisit:** a Groq model decommission (the failure mode #351 hit), or a prompt change to the RAG or verify templates.
Either invalidates this comparison and needs a fresh sweep against the numbers above.

---

## ADR-039 - Cache invalidation is scoped by data family, and `health` rides on `votes` alone (#353)

**Date:** 2026-09-17
**Status:** Final
**Related:** #352 (one-day ISR fallbacks), #354 (the freshness badge's site-wide floor), MON-275 (build-time generation, 135 pages to 25), MON-240 (the route families the webhook covers)

**Decision:** `POST /api/revalidate` accepts an optional scope payload naming the data families, scrutins and deputies a run changed, and invalidates only the Next.js cache tags those map to.
A request with **no body** keeps the previous behaviour - every route family purged by path, every family tag invalidated - and is the fallback for anything unrecognised.
Ingestion builds that payload from a new `changed_at` column (migration 011), which every upsert sets through a `CASE` that fires only when the record really differs.
The `health` tag belongs to the `votes` family and to no other.

**Reason:**

#352 and #354 attacked ISR write volume from the timer side and left the runtime side untouched: the weekday ingestion workflow purged every route family unconditionally, and the daily summary backfill did the same whenever it generated a single sentence.
A quiet recess weekday and a sitting day therefore cost the same - every deputy, vote, group, department and theme page regenerated on the next crawl.
The Aug 5 to Sep 4 window reached 460 903 ISR Write Units against a Hobby allowance of 200 000.

A path purge cannot express "only this changed" for a dynamic family: `revalidatePath('/deputes/[id]', 'layout')` is all 577 pages or none.
A tag can, because it names the data a cache entry read rather than the URL it was served at, and Next.js invalidates both the data-cache entry and every rendered route that consumed it.

**The constraint that shapes the whole design:** a route's cache entry depends on the union of the tags of every fetch its render touched, *including the fetches in its layouts*.
`FreshnessBadge` renders from the root layout, so `revalidateTag('health')` invalidates every page on the site - the same coupling #354 found on the timer axis, on the tag axis.
The blanket purge was therefore not merely path-based; it was also unconditionally purging the whole site through that one tag.
`/health` reports `last_ingestion` as `MAX(voted_at)`, which moves only when a new scrutin lands, so `health` is attached to the `votes` family and nothing else.
A new scrutin still purges the whole site, which is correct - the badge's date really did change on every page.
A retried summary no longer does.

**Why a new column rather than reusing `ingested_at`:** the obvious move is to guard each `DO UPDATE` with `IS DISTINCT FROM` so `ingested_at` stops moving on an unchanged row. That breaks two things.
`transform/models/staging/sources.yml` sets `loaded_at_field: ingested_at` on all three raw sources and documents the `deputies` source as the "cron silently died" detector at `error_after: 7 days` - precisely *because* every successful run re-upserts all 577 rows whether the AN changed anything or not.
`dbt source freshness` runs in `ingest_prod.yml` and the MON-250 data-quality gate re-fails the job on it, so a conditional `ingested_at` turns the daily run red about a week into any quiet stretch while simultaneously destroying the alert for a cron that has really died.
The three marts publish `max(ingested_at)` as their `updated_at` and would stall the same way.

So the run signal and the change signal are two columns and one write: `ingested_at` keeps meaning "the last run that wrote this row", `changed_at` means "the last run that wrote something different".
A `WHERE` that skips the row is not an option either - a skipped row stamps neither column.
`ingest_agenda.py` already had this split before the ADR, for the same reason under a different name: `last_seen_at` is its per-run stamp because ADR-030 makes visibility depend on it.
The cost is that the daily rewrite of the vote and position rows stays; removing it would need `loaded_at_field` repointed at a third column, which is a bigger change than this issue is worth.

**The asymmetry that makes this safe:** an unset workflow variable, a crashed manifest query, an older script revision, a change set over the 50-entity cap and a manual `curl` all send no body, and no body is the full purge.
The cap deliberately falls back rather than dropping the ids and keeping the family: a scrutin's own page is reached only through its `vote:<id>` tag, because the family tags live on the *lists* - that split is what makes one retried summary cheap, and it is also what would leave those pages stale if the ids were silently dropped.
Every way of getting this wrong over-purges - a costly day - rather than under-purging, which is a silently stale day.
Never "fix" an empty scope into `{}` or `{"families":[]}` in a workflow: those are valid *targeted* payloads that purge nothing.

**Accepted gap:** `/deputes/[id]` renders each recent vote's `summary_plain`, but `deputies.votes()` carries no summary tag, so a summary retried by `summarize_backfill.yml` reaches the deputy timeline on the next ingestion run or within the one-day fallback, whichever comes first.
Tagging it would mean one retried sentence purges all 577 deputy pages, which is the cost this ADR exists to remove.
The vote's own page, the vote lists and the theme pages all carry the tag and update immediately.

**Rejected:** moving the freshness badge to a client fetch so `health` stops being a layout dependency.
It buys back the full-site purge on sitting days, but costs a request per page view against an API rate-limited at 30 req/min and a badge that pops in above the fold after hydration.
Revisit only if sitting-day purges become the dominant write driver.

**Two blind spots row timestamps cannot see, and how they are covered:** an agenda item withdrawn from the AN feed is never upserted at all (ADR-030 removes by omission), so `run_ingestion_prod.py` compares the count of currently-visible items either side of the agenda step.
A summary generator that dies mid-sweep may have committed summaries it never reported, so it rewrites its changed-id file after every committed batch, and an absent file after a failed step forces the full purge.

**Trigger to revisit:** a second fetch added to the root layout (it inherits the site-wide blast radius and needs the same treatment), a change to `loaded_at_field` in `sources.yml` (the two columns' meanings are a contract between this ADR and dbt), or a measured window where the remaining volume is still over the allowance.

**Amended by ADR-054 (2026-12-18) for B3 publication.**
Everything above holds for ingestion into the B3 candidate, which keeps re-upserting and stamping `ingested_at` on every run.
Published rows are written only when they change, so at the B3 cutover `loaded_at_field` moves off `ingested_at`: run freshness reads `ingestion_runs`, publication freshness reads `releases`, and the marts' `updated_at` becomes the publication time of the release that last wrote them (ADR-054 §7).
`changed_at` keeps its meaning here and stays the cache-invalidation signal.
A row entering or leaving its feed flips `is_listed` and moves `changed_at`, so the first blind spot above closes at the cutover (ADR-054's 2026-12-22 amendment, #808).

---

## ADR-040 - Accounts are Supabase Auth with email codes, a server-side session, and a restricted DB role (#411)

**Date:** 2026-09-22
**Status:** Final

**Decision:** MonÉlu gets private accounts on six settled choices.

| Layer | Choice |
|-------|--------|
| Identity provider | **Supabase Auth** - no new subprocessor, no credential written here |
| Sign-in | **Email verification code (OTP)**, no passwords at all in v1 |
| Email delivery | **Resend as Supabase custom SMTP**, on a domain MonÉlu controls |
| Session | **Held server-side by Next.js**, which calls FastAPI; the browser never holds a token |
| User data | **Private schema + a restricted DB role + RLS that actually applies** |
| Public data | **Reading stays anonymous, permanently** |

### 1. Supabase Auth, because it adds no one to the privacy policy

Every alternative adds a named third party to a French civic-transparency privacy policy.
Clerk, Auth0 and Descope are faster to wire and would be defensible for a startup; here they add a US identity vendor to the RGPD chain and reach into the frontend deeply enough that leaving is a rewrite.
Supabase already holds every row MonÉlu has, so using its auth changes the *volume* of personal data processed, not the *list of processors* - the cheapest possible answer to "who else sees this".

Custom FastAPI auth was rejected on the opposite ground: it adds no vendor but makes this project the custodian of password hashes, reset tokens, lockout logic and timing-attack surface, for a solo maintainer, forever.
That is 15 to 20 days of work to reimplement something already paid for, and the failure mode is a breach rather than a bug.

FranceConnect - the obvious answer for a civic site - is legally unavailable.
Under the arrêté du 8 novembre 2018 it serves public administrations; a private body or association qualifies only by citing a law that *obliges* it to verify its users' identity (the documented example is a bank's anti-money-laundering duty).
Reading voting records carries no such obligation, so MonÉlu cannot be habilitated.
This is recorded here so it is not re-proposed.

### 2. Email codes, not magic links, and no passwords

Sign-in is: enter an email, receive a six-digit code, type it.
That is the whole flow.

**Why no password:** there is no password to breach, reset, rotate, or store, and no "forgot password" path to build - recovery *is* the sign-in path.
A password can be added later as an additional method; it must never become the identifier.

**Why a code rather than a link:** corporate mail scanners and link pre-fetchers consume single-use links before the human clicks, which turns a magic link into an intermittent, unreproducible support ticket.
A code also works across devices (read on a phone, type on a laptop) and never puts a credential in a URL that can land in a log, a referrer, or a shared screenshot.

**Cost, stated plainly:** an inbox round trip on every sign-in.
That is the honest price of holding no credential, and the reason the session (§4) is long-lived enough that this is rare.

### 3. Resend as custom SMTP, which makes the domain a prerequisite

Supabase's built-in sender is capped at **2 auth emails per hour** and its own documentation calls it unfit for production - two strangers signing up in the same hour is an outage.
So auth email goes through Resend as Supabase's custom SMTP provider (free tier: 3 000/month, 100/day - the daily cap is the binding one).

This makes a domain MonÉlu controls a **hard prerequisite**: SPF and DKIM cannot be published for `vercel.app` or `up.railway.app`, so no provider will send as MonÉlu until the domain exists.
Acquiring it is therefore its own issue and blocks the sign-in work, not something to discover halfway through.
The same purchase also lets the API move to a subdomain of the site later, which is the real fix for the cross-site problem §4 works around.

**Amended by ADR-054 (2026-12-18):** the mail provider is a choice, not Resend by name: pay-per-use SMTP, Amazon SES preferred, Resend free on standby.

**Relationship to ADR-002, which forbade email dispatch:** this ADR **amends** ADR-002 rather than superseding it.
ADR-002 deferred *scheduled bulk dispatch* - a cron, a digest assembled per subscription, curated content, a send volume proportional to the subscriber list.
Transactional auth mail is a different machine on the same pipe: user-triggered, single-recipient, no scheduler, no content pipeline, volume proportional to sign-ins.
Rule 6 is narrowed to "no scheduled or bulk dispatch" accordingly.
**#359 is not unblocked by this.** Its hold stands on its own terms, and the existence of an SMTP provider is not an argument for building alerts - when that hold is re-evaluated, it is re-evaluated as a product decision.

ADR-002 also contains a stale claim: it states that `subscriptions` and `alert_log` tables are "migrated to prod".
Neither exists in `data/migrations/`, and the stub `POST /alerts/subscribe` it describes is not in `api/`.
That entry is annotated in place.

### 4. The session lives on the Next.js server, and FastAPI verifies independently

The frontend (`mon-elu.vercel.app`) and the API (`monelu-production.up.railway.app`) are different registrable domains, so a cookie set by the API is a **third-party** cookie: `SameSite=None` at best, dropped by Safari's ITP, partitioned by Chrome, and incompatible with the `CORS_ORIGINS=*` the project ships.
Rather than manage that, this design removes it:

1. `@supabase/ssr` keeps the Supabase session in a **first-party httpOnly cookie on the Next origin**.
  Client JavaScript never sees a token, so an XSS cannot exfiltrate a session.
2. Authenticated calls go through **Next route handlers**, which read the session server-side and forward the Supabase **access token** as a bearer to FastAPI.
  Precedent exists: `api/portraits/[id]` and `md/deputes/[id]` already proxy the API server-side.
3. FastAPI **verifies that JWT itself** against the Supabase signing key and takes `sub` as the user identity.

Step 3 is not optional and is the reason this is not simply "Next asserts who the user is".
A shared service token plus a forwarded user id would make the Next layer the authorizer, and then any header-injection or SSRF in a route handler becomes account impersonation.
Verifying the signature at the API keeps the trust boundary at the API, where the data is.

**Consequences to hold onto:** the API stays `allow_credentials=False` and its CORS config does not change, because the browser never calls it with a credential.
Authenticated route handlers are per-user and must stay outside the ISR contract of GH #352 - never cached, never given a `revalidate`.
Every authenticated request costs one extra hop; that is the price of keeping the token out of the browser.
`PyJWT` joins `requirements.txt`; `@supabase/supabase-js` and `@supabase/ssr` join `frontend/package.json`.
No other auth dependency is warranted.

**Amended by ADR-041 (2026-09-28) for native clients.** Everything above still governs the browser.
A native app has no cookie jar shared with the site and no XSS surface of that kind, so the iOS app holds its Supabase session in the Keychain and sends the access token straight to FastAPI, which already verifies it.
See ADR-041 §6 for what that changes on the API (a per-account rate limit) and what it does not (CORS, the trust boundary).

**Amended by ADR-054 (2026-12-18) for the static website.**
The website moves off Next.js to a static site, so no server is left to hold the session.
On the signed-in web surface only, the API sets an HttpOnly, Secure `__Host-` cookie for exact approved origins, with Origin and CSRF checks and no shared caching (D-cookie); page scripts still never read a token.
Public API CORS stays without credentials, and Sign in with Apple joins email codes (ADR-054 §3).

### 5. A private schema and a restricted role, because RLS as used today is theatre

MON-248 requires RLS on every new `public` table, and that rule is sound - but the API, ingestion and dbt all connect **as the table owner**, which bypasses RLS entirely.
For public data that is harmless: RLS is there to guard the PostgREST anon surface, and the app's own isolation needs are nil.
For user data it would be a comfortable illusion: the policy would be visible in the migration, and a single forgotten `WHERE user_id = …` would expose every account.

So user data gets three layers instead of one:

1. **A private schema** (`app_private`) that is not in Supabase's exposed schemas.
  PostgREST never serves it, so the failure mode MON-248 exists to catch cannot occur for these tables at all - removed rather than guarded.
2. **A restricted role** for the account routes: no ownership, no `BYPASSRLS`, `USAGE` on the schema and table privileges only.
  The API opens a second connection pool as this role, and only the account routers use it.
  Public routes keep the existing owner connection unchanged.
3. **RLS policies that therefore apply.** Each authenticated transaction sets the verified identity as a GUC and the policies read it:

```sql
-- per transaction, inside an explicit BEGIN
SET LOCAL app.user_id = '<sub from the verified JWT>';

-- policy shape
USING (user_id = current_setting('app.user_id', true)::uuid)
```

A forgotten `WHERE` now returns zero rows instead of everyone's.
That is the whole point of paying for the extra pool.

Two traps, written down because both are easy and silent:

- **`SET LOCAL`, never `SET`.** Supabase sits behind PgBouncer in transaction-pooling mode, so a session-scoped `SET` outlives the request and leaks the previous caller's identity to whoever gets that connection next.
  Transaction-scoped is the only safe form, which also means every authenticated query runs inside an explicit transaction.
- **`auth.uid()` does not apply here.** MonÉlu's API is not PostgREST and does not connect as a GoTrue-issued role, so Supabase RLS tutorials that use `auth.uid()` are wrong for this codebase.
  The GUC above is the identity source.

**Identity keys:** the profile row's primary key is a MonÉlu UUID, with the Supabase `auth.users.id` stored beside it as a unique attribute.
Application rows reference the MonÉlu id.
Never key application data on the provider's subject id: it makes leaving Supabase Auth, or adding a second sign-in method, a migration of every follow and bookmark instead of one column.

**If a second sign-in method is ever added** (Google, passkey), link it only on a **verified** email match.
Auto-linking on an unverified address is account takeover, and it is the single most common way this feature is broken.

### 6. Reading stays anonymous, and accounts are additive

No public data ever moves behind sign-in.
Deputies, votes, groups, themes, the agenda, the quiz, search and the `.md` twins stay readable with no account, no cookie and no identification - that is what MonÉlu is.

Personalization already exists anonymously: `frontend/src/lib/mon-depute.ts` stores a followed deputy and a per-deputy `lastSeenAt` in `localStorage`, and `/mon-depute` renders from it.
That path **stays**.
An account is an upgrade for visitors who want their follows on more than one device, and first sign-in offers a one-time import of the stored deputy which the visitor can decline, leaving `localStorage` untouched.

**Data collected is the minimum for civic personalization:** display name, preferred language, department, circonscription, followed deputies, followed themes, bookmarks, notification preferences.
No birthdate, no gender, no address, no phone.
Each field carries an on-page explanation of why it is asked.

**Amended by ADR-054 §11 (2026-12-19, #801):** followed deputies and followed themes are no longer collected.
The `/account/follows/*` routes are gone and the export no longer carries follows; the two tables, empty on 2026-12-19, wait for a separate drop migration on Walid's decision (#819).

**No political profile is ever derived.** Followed themes and quiz answers are stored as chosen and are never aggregated into an inferred label - the ADR-028 discipline extends here.

**Territory granularity in v1 is department + circonscription.**
`deputies.circonscription` holds a bare number scoped to `department`, and no commune-to-circonscription dataset is ingested anywhere in this repo, so a municipality picker has no data behind it.
Commune-level lookup is deferred until such a dataset is verified and ingested - it is not a frontend task.

**Notification preferences are stored and nothing is sent.** The UI says so.
This is the ADR-002 line, held on the product surface as well as in the code.

**Amended by #423 (2026-09-28): v1 ships no notification-preferences UI.**
The `app_private.notification_preferences` table (#412) and the `/account/preferences` endpoints (#414) stay, and the RGPD export keeps returning the row; `/mon-compte` (#416) shows no form for them.
A settings screen for notifications that never arrive is the part of an account a user reads as broken, and "the UI says so" does not fix a control that does nothing.
The account in v1 therefore promises exactly what it delivers: follows, bookmarks, territory and a dashboard across devices.
The endpoints are kept rather than removed because they are already built, tested under RLS, and cost nothing idle; when alerts are designed, the stored shape is a starting point, not a commitment.

Rejected: **re-opening #359 now, rewritten on top of accounts.**
Three reasons, each sufficient on its own.
The Resend free tier's 100 emails a day is shared with sign-in codes, so a weekly digest to a few dozen subscribers would use up that day's quota and lock people out of signing in; a digest needs its own sending budget first.
The domain (#419) that any sender needs is not acquired yet.
And no account exists yet, so there is no evidence of who would subscribe or to what - alerts should be designed from how accounts are actually used, not ahead of it.
Meanwhile, #424's RSS feed lets anyone follow new votes with no email and no account.

#359 stays on hold with a new re-evaluation date: **no earlier than 2027-03-01, and not before sign-in (#415) has been live for three months.**
When it is re-evaluated it is rewritten on this ADR's identity model, not on ADR-002's email-and-token design, and it needs a sending budget separate from the sign-in codes.

**Retention:** deletion is self-serve, immediate and total, and is tested with a second account's data present in the fixture.
Dormant accounts are **not** auto-purged today; that follows ADR-032's precedent of building the purge when a size alert actually fires, not preemptively.

**The privacy policy becomes false the day sign-up ships.** `/confidentialite` currently states MonÉlu asks for no account, no e-mail and no password, and argues from that to having no cookie banner.
The rewrite ships *with* the sign-up flow, not after it.
The project's position on the banner: a session cookie for a service the visitor asked for is strictly necessary and needs no consent prompt - but the page must say that, rather than resting on an argument that has stopped being true.

**Reason (summary):** this is the only combination that adds no subprocessor, stores no credential, keeps the session out of the browser, makes RLS a real boundary rather than a decorative one, and leaves every public page anonymous.
Each of the cheaper options fails one of those: Google-only excludes citizens without a Google account on a site whose whole positioning is neutral access; a client-held bearer token trades the XSS surface for one hop saved; `public` + RLS + an application filter leaves per-user isolation resting on review discipline alone.

**Impact:**
- Acquiring a domain and wiring Resend SPF/DKIM is a **prerequisite** of the sign-in work, tracked as its own issue.
- `#412` targets `app_private` with a restricted role, not `public` - and the next free migration prefix is 012, since 011 is taken by ADR-039.
- `#413` is not "build sign-up endpoints".
  Supabase Auth and the Next layer own the flow; FastAPI's job is JWT verification, the restricted-role pool, and the `SET LOCAL` discipline.
- `#415` implements the Supabase OTP flow and the `/confidentialite` rewrite together.
- ADR-002's rule 6 is narrowed to bulk dispatch; ADR-002's stale table claim is annotated.
- Do **not** add a password, a social button, or a second sign-in method without amending this ADR - each one is a support path, a privacy-policy line and, for social, a subprocessor.
- Do **not** use a session-scoped `SET`, an `auth.uid()`-based policy, or the owner connection on an account route.
- Do **not** put any public read behind sign-in, and do not cache an authenticated route handler.

**Trigger to revisit:** a Supabase Auth pricing or availability change; a real need for a password or social sign-in voiced by actual users; a commune-to-circonscription dataset becoming available (territory granularity only); the API moving to a subdomain of the site domain, which would allow a simpler same-site cookie and make the Next hop optional; or the #359 alert hold being lifted, which would be the first *bulk* use of the SMTP provider this ADR authorizes for transactional mail only.

---

## ADR-041 - A native iPhone app in SwiftUI, built by agents, with Android on the web (#437)

**Date:** 2026-09-28
**Status:** Final

**Decision:** MonÉlu ships a native iPhone app written in SwiftUI, kept in `ios/` in this repository.
Android users keep the website and its PWA until the trigger in §2 is met.
The app is a client of the existing public API and computes nothing the API already computes.

| Layer | Choice |
|-------|--------|
| UI | SwiftUI, Swift 6 strict concurrency, iOS 17 minimum |
| Project | Tuist manifest; the `.xcodeproj` is generated and git-ignored |
| API client | Swift OpenAPI Generator, from a committed `openapi.json` snapshot |
| Auth | supabase-swift with email codes; session in the Keychain (§6) |
| Tests | Swift Testing, snapshot tests, Maestro flows in the Simulator |
| Release | fastlane on GitHub Actions with an App Store Connect API key |
| Errors | Sentry Cocoa; no analytics SDK |

### 1. SwiftUI rather than Expo, a WebView wrapper, or Flutter

The app is written by Claude Code agents, and the owner reads neither Swift nor React Native, so familiarity decides nothing.
What decides it is what happens around the code.
Swift 6's type system and concurrency checks reject whole classes of bugs before a test runs, which matters more when no human reviews the source line by line.
There is no JavaScript framework to upgrade between the app and iOS, and widgets, Live Activities, App Intents, Dynamic Type and VoiceOver are first class.

Expo's main argument was shared TypeScript, and it is weaker than it looks: the portable modules in `frontend/src/lib` total about 535 lines across seven files, because scorecards, quiz matching, RAG answers and verdicts already live in the API.
A WebView wrapper around the site was rejected because App Store guideline 4.2 turns away repackaged websites, and because the site is server-rendered with ISR rather than a static export.
Flutter and Kotlin Multiplatform add a third language to a Python and TypeScript repository for a cross-platform benefit this plan does not use yet.

**Cost, stated plainly:** an Android app, if one is ever built, is a second native app rather than another build of this one.
§4's parity scheme is what keeps a second client affordable.

### 2. iPhone first, Android on the web until a measured trigger

Android is where the web app is already closest to native: Chrome offers installation of the existing PWA, its share target works there, and Web Push is unrestricted.
iOS is where the web is weakest, and where users expect an App Store listing.

**Trigger for an Android app:** Android visitors to the website exceed half the iPhone app's weekly active devices (App Store Connect App Analytics) for two consecutive months, or a prioritized feature cannot be delivered by the PWA on Android.
The first step is then a Trusted Web Activity listing of the existing PWA; a Kotlin and Jetpack Compose app follows only if that is not enough.

### 3. One repository, and iOS changes never redeploy the web or the API

`ios/` sits beside `frontend/` so an API change and the app change that follows land in one history, one backlog and one PR when they must.
Three deploy triggers are kept blind to it:

- Vercel already builds only when `frontend/` changes (#356).
- `railway.json` declares `watchPatterns` of `**` then `!/ios/**`, so a change confined to `ios/` creates no Railway deployment.
  The include-everything-then-exclude form keeps every current trigger, rather than enumerating the paths the API image reads and silently missing one.
- `deploy.yml` ignores `ios/**`, so an iOS-only merge does not run `dbt run` against production.

`ci.yml` is left as it is until the iOS workflow exists (#431), so that the jobs an iOS-only PR skips are replaced in the same change by the jobs that do test it.
**Done in #449:** `ios.yml` tests the app, and `ci.yml` skips PRs confined to `ios/` through an ordered `paths` filter that keeps the OpenAPI snapshot in scope; `tests/unit/test_ios_ci_paths.py` pins both filters.
`master` has no branch protection or ruleset today; if checks are ever made required, a workflow-level path filter becomes unsafe, because a required check that never runs never reports, and the filter must then move into the jobs.

### 4. The API computes, the app shows, and shared tables have one source

A rule that lives in three languages drifts unless something fails when it does:

- API shapes come from `/openapi.json`; the app builds from a committed snapshot and CI fails when `api/` changes without it.
- Departments, groups and themes are exported from `api/*_data.py` to `data/reference/*.json`; the app bundles that JSON and tests on both clients compare their copies against it.
- The caveats and the data horizon the app displays are served by `GET /app/config`, so their wording can change without an app release.
- Share URLs are the ones the API returns; the app never builds one.

### 5. The API contract for a client that cannot be redeployed

Phones keep an installed version for months, and a release waits for App Review, so the API changes its habits:

- **Additive only** for any field or route the app reads: add, never rename or retype.
  A necessary break ships as a new field or route first, and the old one goes only after `GET /app/config`'s minimum supported version has moved past every build that reads it.
- **operationIds are handler names in camelCase**, and generated clients call them by name, so renaming a handler is an API change.
- **`GET /app/config`** carries the minimum supported app version and remote switches (chat first, since it runs on Groq's free tier), so an emergency does not wait for review.
- **No Railway hostname in a public App Store binary.** TestFlight builds may use it; the public release waits for the API to be served from a subdomain of the site's domain (#419), so the backend can move without stranding installed apps.
- **Public reads are cacheable.** App traffic does not pass through Vercel's ISR cache, so public `GET` responses carry `Cache-Control` for a CDN and the app's `URLCache`, and account routes never do.

**Amended by ADR-054 (2026-12-19, #792): an explicit allowlist, with an edge lifetime and `stale-if-error`.**
Public is now opt-in: `CACHEABLE_ROUTES` in `api/cache_headers.py` names every public, anonymous `GET` the edge may cache, and every other response is `private, no-store`, errors, writes and unknown routes included.
A request with a cookie, an `Authorization` header or an `X-API-Key`, and `/feed` or `/feed/week` naming followed deputies or themes in the query are private even on an allowlisted route.
So is a response that sets a cookie, carries `X-RateLimit-*`, or whose handler already said `private` or `no-store`: the request alone cannot prove a response is impersonal.
`/account/*`, `/keys/*`, `/health`, `/search/*`, `/verify/*` and quiz share links are never allowlisted, each with its reason in `NEVER_CACHED_ROUTES`.
A test walks the OpenAPI schema and fails on a read that is in neither list, so a new route is a decision rather than a default.
The values and their reasons:

- Parliamentary reads: `public, max-age=300, s-maxage=3600, stale-if-error=604800`.
  `max-age` stays five minutes because nothing can purge a phone's `URLCache` or a browser.
  `s-maxage` is one hour at the edge, which ingestion purges by tag, so the hour bounds staleness only if a purge is missed.
  `stale-if-error` is seven days, the iOS page store's offline horizon (ADR-054 §1), so an origin outage serves a dated copy for as long as an opened screen stays readable (ADR-054 §16).
- `GET /app/config`: `public, max-age=60, s-maxage=60, stale-if-error=86400`.
  Its remote switches must reach phones within a minute in an emergency, while an outage may still serve the last day's config.

Private responses never carry `stale-if-error` and are never served stale (ADR-054 §15).
Every public read carries a `Cache-Tag` for purging by ADR-039's scope: `api` (the full purge), the ADR-039 families the route reads, and `vote:<id>` or `deputy:<id>` when the path names one.
Over-tagging is the accepted direction, as in ADR-039: an extra family costs a miss, a missing one serves stale data.
Wiring the purge into ingestion, and bypassing the edge cache for identified requests, belong to the proxy (#793).

### 6. Native sign-in (amends ADR-040 §4)

ADR-040 keeps the access token out of the browser because an XSS on the site could otherwise read it.
A native app has no such surface, and the Keychain is the platform's store for exactly this.
So the app signs in with supabase-swift using the same email codes, keeps the session in the Keychain, and calls FastAPI with the access token as a bearer.

What does not change: FastAPI still verifies every token itself (the trust boundary stays at the API), the browser rule stands, CORS stays `allow_credentials=False` (native clients are not subject to CORS), and reading never requires an account (ADR-040 §6).
What does change: `/account/*` requests stop arriving only from the Next server, so they are rate-limited **per verified account** rather than per IP; an IP bucket would throttle every signed-in user together behind Next, and every phone together behind a carrier's shared address.
Email codes are not a third-party social login, so App Store guideline 4.8 (Sign in with Apple) does not apply; adding a social provider later would bring it in, and needs an ADR-040 amendment anyway.
In-app account deletion is required by guideline 5.1.1(v) and is built on the existing `/account/*` endpoints.

**Amended by ADR-054 (2026-12-18) for the static website.**
`allow_credentials=False` stays the rule for public reads.
The website's session and account routes accept credentialed requests from exact approved origins only, for the D-cookie session (ADR-040 §4 as amended); native clients keep the bearer token and are unaffected.

### 7. Push is out of v1

ADR-002 forbids scheduled dispatch and #359's hold stands.
The app stores its APNs device token once accounts ship, and sends nothing, so lifting the hold later is a backend decision rather than an app release.

### 8. Code nobody reads line by line must prove itself

Every app PR carries its own evidence: the compiler, Swift Testing, snapshot images of each changed screen in light and dark and at a large text size, and Maestro flows in the Simulator.
The owner using each TestFlight build on a real iPhone is part of acceptance, not an extra.

**Reason (summary):** SwiftUI gives the best iPhone app with the strictest compiler and no framework upgrade treadmill, the shared-code case for Expo is small in this codebase, and the API is already the place where MonÉlu's logic lives.
Keeping Android on the PWA matches where the web is already good, with a written trigger instead of a feeling.

**Impact:**
- #430 prepares the API (operationIds, `/app/config`, `Cache-Control`, the per-account limit) and the shared fixtures before any Swift is written.
- #433 moves the API behind a CDN on a subdomain of the site's domain before the public release, and depends on #419.
- `railway.json` and `deploy.yml` ignore `ios/`; `ci.yml` is revisited with the iOS workflow in #431.
- Do **not** put business logic in the app that the API already computes.
- Do **not** rename, retype or remove an API field or route the app reads without the §5 sequence.
- Do **not** ship a public build that talks to a Railway hostname.

**Trigger to revisit:** the Android trigger in §2 firing; Apple or Swift changes that make the Tuist or OpenAPI-generator choices untenable; a second maintainer joining who reviews TypeScript but not Swift; or the #359 hold being lifted (§7).

---

## ADR-042 - The app's Accueil is a feed the API computes from data we already ingest, with local follows and no engagement mechanics (#561, #560)

**Date:** 2026-10-15
**Status:** Final

**Decision:** The iPhone app's Accueil tab becomes a feed with two tabs, *Pour vous* and *À l'Assemblée*, a row of followed items above it and a weekly recap card at the top.
The API builds both the feed and the recap: `GET /feed` returns ready-to-show items and `GET /feed/week` returns the week's counts.
Follows stay on the phone and travel as query parameters.
Only scrutins, positions and agenda items feed it - the data MonÉlu already ingests.

### 1. The API computes the feed, the app shows it

The app could assemble the feed from `/deputies/{id}/votes`, `/votes` and `/agenda`, but those shapes were not made for it: `DeputyVoteItem` carries no tallies or theme and `VoteSummary` carries no `scrutin_kind`.
Merging, deduplicating, applying the noise rule (§3) and counting the recap in Swift would put business logic in the app, which ADR-041 §4 forbids, and would freeze that logic in every installed build.
So `GET /feed` returns typed items (`scrutin`, `agenda`, `rollup`) with everything a card shows, including the deputy's position, the AN scrutin URL (`https://www.assemblee-nationale.fr/dyn/scrutins/{vote_id}`) and `lois_url`.
The recap is a separate route, `GET /feed/week`, so each stays small; the app loads them in parallel.

### 2. Follows are local and the request stays anonymous

Following needs no account: reading stays anonymous permanently (ADR-040 §6, rule 25).
The app keeps one followed deputy (already the case) and any number of followed themes in `UserDefaults`, and sends them as `deputy_id` and repeated `theme` parameters (theme slugs from `api/themes_data.py`).
Nothing about a follow is stored server-side.
The `app_private.followed_*` tables can sync follows later for signed-in users (#434); the feed endpoint never reads them.

**Amended by ADR-054 (2026-12-18):** follows are not account data, so the `app_private.followed_*` tables do not sync them; they are retired once a recount before removal shows them still empty (0 rows on 2026-12-18). Synchronisation through the reader's own iCloud is permitted, not built.

Validation: an unknown `deputy_id` is a 404 and an unknown theme slug a 422, never a silently empty feed.

### 3. The noise rule

About 96 % of dossier-tagged scrutins are amendment or article votes (ADR-035 §4), so a feed of every vote is unreadable.

- `ensemble` and `motion` scrutins get a full card.
- An `amendement`, `article` or `autre` scrutin gets a full card only when it was **close**: `|votes_for - votes_against| <= 20` and a result is known.
- In *Pour vous*, every other vote of the followed deputy that week collapses into one `rollup` item carrying the count by `scrutin_kind`.
- An unclassified scrutin (`scrutin_kind` null) is treated as `autre`.

The threshold is a constant in the router, not a query parameter, so the app cannot drift from it.

### 4. What each tab holds

- **Pour vous**: the followed deputy's votes that pass §3 (with their position), plus `ensemble`/`motion` scrutins in followed themes, deduplicated by `vote_id` (a vote in both keeps the deputy's position), newest first; the `rollup`; and agenda items of the next seven days in followed themes.
- **À l'Assemblée**: the week's `ensemble` and `motion` scrutins, the closest scrutin of the week whatever its kind, and every agenda item of the next seven days.
- With nothing followed, *Pour vous* is empty and the app shows its follow prompt; the API does not substitute the other tab.

### 5. Which week

A week is the ISO week, Monday to Sunday, in Europe/Paris - the same window `GET /agenda` defaults to.
`week` takes any date inside the wanted week and defaults to today.
When the requested week has no scrutin at all (recess, a week before the session opens), the response sets `no_sitting: true` and the items come from the most recent earlier week that had one, with that week's bounds in `week_start`/`week_end`, so the screen is never blank and never pretends the old week is current.

### 6. What is deliberately out

- **Editorial stories** ("why it matters" slides): they need verified prose every week and would repeat the feed. A later version may generate story slides from the same data, never from an LLM-written analysis.
- **Amendment authorship and interventions in séance**: neither is ingested. Each needs its own ingestion issue with the parse guards MON-220 requires before a card can claim "votre député a déposé".
- **Engagement mechanics**: no likes, reactions, public counts, trending, daily streaks or notifications (ADR-002, #359).
- **The feed on the website**: the endpoints are public and could serve it, but nothing is planned.

**Reason (summary):** A feed answers "what did my deputy do this week" in one screen, and every card can be built from tables that are already ingested, tested and cached.
Computing it in the API keeps ADR-041's rule and lets the noise rule change without an app release; keeping follows on the phone keeps reading anonymous.

**Impact:**
- #562 adds `GET /feed`, #563 adds `GET /feed/week`; both are public `GET`s with the standard `Cache-Control` and rate limit, and land in the OpenAPI snapshot.
- #564 adds a local theme store beside `FollowedDeputyStore`; #565 and #566 rebuild the Accueil screen.
- Do **not** merge or filter feed items in the app, and do **not** read the account follow tables from `/feed`.
- Do **not** add a card type that needs data MonÉlu does not ingest.

**Trigger to revisit:** amendment authorship or comptes rendus being ingested; accounts in the app (#434) wanting server-side follows; the #359 hold lifting; or the feed reaching the website.

### Amendment (2026-10-18, #582): several followed deputies (amends §2 and §4)

**Status:** Final. Epic #577.

The app follows several deputies, not one.
§2's "the app keeps one followed deputy" is superseded; the rest of ADR-042 stands, including the noise rule (§3), the week (§5) and what is out (§6).

**1. The API shape is additive.**
`GET /feed` and `GET /feed/week` gain a repeated `deputies` parameter (`?deputies=PA1&deputies=PA2`) beside `deputy_id`, which keeps its meaning (ADR-041 §5: never retype a parameter an installed app sends).
The followed set is `deputy_id` first, then `deputies` in request order, with duplicates dropped; sending both is valid and the server merges them.
New builds send only `deputies`; `deputy_id` stays for the builds already installed.
The responses echo the merged set as `deputy_ids`, and keep `deputy_id` as its first entry, so a `deputy_id`-only request gets every field it got before with the same value.

**2. A cap of 10, and the same errors as before.**
More than 10 distinct deputies is a 422 (`detail` names the cap); the app enforces the same cap and says so on « Suivre » instead of sending a request it knows will fail.
Ten keeps the position join and the URL small (ten ids is under 300 characters), and is more deputies than anyone follows to read a weekly feed.
An unknown id anywhere in the set is a 404 for the whole request, as `deputy_id` already is: a follow that no longer resolves must be visible, never a silently shorter feed.

**3. « Pour vous » with several deputies.**
A scrutin is a candidate when *any* followed deputy has a position on it, and the noise rule decides its card exactly as before: it is a property of the scrutin, not of who voted.
Each scrutin appears once (deduplicated by `vote_id`, as theme votes already are).
`FeedScrutin` gains `positions`: one entry `{deputy_id, position}` per followed deputy with a recorded position on it, in the followed order; `deputy_position` stays and holds the first followed deputy's position, as before.
The card shows one line per entry of `positions` (« Votre député » becomes the deputy's name when more than one is followed); the app renders the list it receives and never merges cards.

**4. One roll-up per deputy.**
Each followed deputy with votes that earned no card gets their own `rollup` item, in the followed order, and `FeedRollup` gains `deputy_id`.
A shared roll-up would count one scrutin once per deputy who voted on it, and « 34 autres votes » with no owner reads as nobody's.

**5. The recap is per deputy, never summed.**
`FeedWeekResponse` gains `deputies`: one `{deputy_id, cast, pour, contre, abstention, non_votant}` entry per followed deputy, in the followed order; `deputy` stays and holds the first one.
The app shows « Votre semaine à l'Assemblée » as a horizontal pager with one card per deputy, the week's chamber counts on each.
Positions are never added up across deputies: « 31 pour » summed over two people describes no one's vote.

**6. All follows are equal.**
There is no separate « Mon député » role: the deputy found by postal code is followed like any other and added to the list, and the follows row shows each deputy under their own name.
A distinct role would need a second store, a second API parameter and rules for when the two disagree, for a distinction the feed does not use.
Tapping a deputy's circle filters the feed by requesting it with that deputy alone (`deputies=<id>`), so the filter stays a server query, as it is for themes.

**7. Storage.**
The list lives in `UserDefaults` on the phone; the previous single `monelu.followedDeputyID` migrates into it on first launch so no install loses its follow, and the per-deputy `monelu.lastSeenVoteAt.<id>` keys are unchanged.
`app_private.followed_deputies` already holds several rows per profile, so the later account sync (#434) needs no schema change.

**Amended by ADR-054 (2026-12-19, #801):** there is no account sync; the follow list never leaves the phone, and the `followed_*` tables are retired (#819).

**Rejected:** retyping `deputy_id` into a list (breaks installed builds); a summed recap (a number about no one); one shared roll-up (double counts); keeping « Mon député » as a distinct single role (two stores for one concept).

**Impact:** #583 adds `deputies`, `deputy_ids`, `positions`, the per-deputy roll-up and the recap's `deputies`; #584 turns `FollowedDeputyStore` into a list; #585 shows them on Accueil.

---

## ADR-043 - Amendment summaries are written from the official text or not at all (#630)

**Status:** Accepted, 2026-10-30.

### Context

Vote summaries were generated from the title and result alone.
An amendment's title gives its number, author and article, not what it changes, so the model filled the gap.
Of the 435 amendment summaries among the 500 latest votes, 215 only said an article was modified and 76 used filler or hedging, and some described the wrong change.

### Decision

1. **The source is `Amendements.json.zip`.** The AN publishes it at about 348 MB and 975 MB unpacked, and it parses in seconds.
It is downloaded only when an amendment vote in the run's window still has no text.
2. **Only voted amendments are stored**, in `vote_amendments`, one row per scrutin.
The export holds about 143 000 amendments, and the database has 500 MB on the free tier.
3. **The match comes from the title, and uncertainty means no match.**
A scrutin carries no amendment reference, so `ingest_amendments.py` uses the number, the first author and the dates.
Over the 2 200 latest votes, 1 852 of 1 937 amendment votes matched, and 1 848 of the 1 850 dated matches agree with the recorded outcome.
A wrong match publishes a confident summary of another amendment, so ambiguity never picks a candidate.
4. **No source text, no LLM call.** An unmatched vote keeps its official title, which frontends already fall back to.
5. **Guards in code, not only in the prompt.** `rejection_reason()` refuses guesses, « Le texte » as a subject, bare paragraph references and restated titles.
Two different texts may not share a sentence.
A refused summary stays empty with `summary_basis = 'rejected'` and is not retried, so it costs no quota the next day.
Since ADR-048 the refusal is stored as `summary_state = 'rejected'` with its reason, and `summary_basis` holds only the kind of a published summary.
6. **The dispositif outranks the exposé.** The exposé is advocacy, and it can describe a different change: amendment 1359's speaks of the employer share while its dispositif excludes the employee share.
7. **Old summaries are cleared at once and rewritten gradually.** `backfill_amendment_text.yml` (deleted in #742 once it had run) clears them, and the daily runs rewrite up to 210 a day, newest first.
Groq's free tier allows 8 000 tokens a minute and one amendment call uses about 900, and a reader losing a summary is better than a reader getting a false one.

### Consequences

- `summary_basis` tells a checked summary from a title-only one, and only amendments use it.
Other vote kinds keep the title-based prompt, because their titles name the whole text.
- Amendment votes have no theme until they get a summary.
- The code-built short title for votes without a summary is left to #634, which decides what the headline is.

## ADR-044 - Article summaries are written from the examined text or not at all (#642)

**Status:** Accepted, 2026-10-31.

### Context

ADR-043 kept the title-based prompt for other vote kinds "because their titles name the whole text".
That is false for an article vote: its title names the whole bill, so its summary described the bill.
Of 188 sampled article summaries, 96 opened with "Le texte" and 33 used guessing words.

### Decision

1. **The source is the HTML the AN publishes for each text**, at `/dyn/opendata/<uid>.html`.
Standard texts mark every article heading (`assnat9ArticleNum`) and its body (`assnatLoiTexte`).
`Dossiers_Legislatifs.json.zip` lists the documents and their titles.
2. **The text is the one examined, not the one adopted.** Only deposited and committee texts count (`B` and `BTC`), and the newest published on or before the vote wins.
An adopted text is left out because a rejected article is not in it.
So a summary describes the article as debated, and an amendment adopted during the sitting is not reflected.
3. **The bill comes from the title and the document list, not from `votes.dossier_id`.** That field is empty before March 2026 (ADR-035).
A title that matches no document, or an article missing from every examined text, gets no row.
4. **A deleted article has no source.** When the newest text holds the heading with no real content, an older reading is not used, because it is not what was voted.
5. **Only voted articles are stored**, in `vote_articles`, one row per scrutin.
6. **The ADR-043 rules apply unchanged:** no source means no LLM call, `summary_basis` records what happened, and a refused summary stays empty and is not retried.
`rejection_reason()` now also refuses a summary whose subject is the bill.
A summary the model declines to write counts as refused too, so it costs no quota the next day.
7. **Old summaries are cleared and the marts rebuilt in one run**, by `backfill_article_text.yml` (deleted in #742 once it had run).
Articles go before the amendment backlog in the daily sweep, because there are few of them.

### Consequences

- 548 of the 643 article votes in production find their text, a real count over the published files.
- Budget bills and other texts published in an older template mark no article heading, so they keep their official title.
- `summary_basis` now covers amendments and articles, and `_reading_aid()` keeps a title-only summary of either out of the RAG index.

## ADR-045 — Share the approved MÉ monogram across iOS and web
**Date:** 2026-10-31
**Status:** Current

**Decision:** Use the user-approved “Seamless fold” MÉ monogram (combination 25), with its navy ligature, equally bold connecting stroke, red accent and cream background, for the native app and website.

**Reason:** The user selected this design and explicitly asked to update the website too. Preserve the approved artwork instead of approximating its geometry with a new hand-drawn SVG. This supersedes ADR-018's hemicycle-logo implementation; ADR-027's dark-mode behavior remains in force.

**Impact:**
- The tracked master is `ios/MonElu/Resources/Assets.xcassets/AppIcon.appiconset/AppIcon.png` (1024 × 1024, opaque). The app target includes that asset catalog.
- Run `node scripts/generate_icons.js` from `frontend/` to produce the compact WebP header mark, PNG browser icon, Apple touch icon and PWA icons. The maskable icon adds safe-area padding.
- Reuse `MonEluLogo` in navigation, the mobile home brand row, the mobile top bar, both menus and both footers. Its cream icon stays identical in both themes; `variant="dark"` changes the wordmark for dark surfaces and `variant="theme"` follows the CSS theme on first paint.
- Place the mark beside the MonÉlu name, separate from editorial page headings. Do not restore the old hemicycle logo or use the full-size raster master in the header.

**Trigger to revisit:** A new approved brand design or a faithful vector master supplied for this same monogram.

---

## ADR-046 - Whole-text vote summaries come from the articles, motions from code (#645)

**Status:** Accepted, 2026-11-02.

### Context

ADR-043 and ADR-044 kept the title-based prompt for every other vote kind.
Those were the 221 most visible votes in production, all with a summary written from a title and stored unchecked.
Of the 131 `ensemble` summaries, 20 used guessing words such as "notamment".
Suspensions de séance were summarized as the bill under debate being adopted, and an article 34-1 resolution as an entry into the Constitution.
A guard can catch guessing words but not invented content, so checks alone could not fix this.

### Decision

1. **A vote deciding a whole text is summarized from its articles or not at all.** This is `ensemble`, and `autre` when the title names a bill.
The source is the one ADR-044 uses, the examined text published before the vote, stored in `vote_bills`.
2. **Only the newest examined text counts.** When it has no article headings or no content, the vote gets no row, because an older reading is not what was voted.
A vote on a CMP text therefore reads the last deposited or committee text, the same limit ADR-044 accepts.
3. **Each article gets an equal share of `MAX_BILL_CHARS`**, so a long bill is not read from its first articles alone.
4. **A motion's sentence is written by code**, from its type and result, with `summary_basis = 'procedure'` and no LLM call.
What a motion decides does not depend on the bill.
A type or result with no certain sentence stores none and counts as refused.
5. **Every other vote shows its title.** Suspensions, requests to extend the sitting, déclarations and budget parts get no summary.
A resolution changes no law, so its summary must start with "Demander" or it is refused.
6. **A title may still give a theme.** A vote with no source gets a theme-only call, because theme pages and the feed depend on it. A theme is a classification, not a claim about content.
7. **The RAG index takes a summary only with `summary_basis` `official_text` or `procedure`,** for every vote kind.
8. **The ADR-043 rules apply unchanged:** a refused summary stays empty and is not retried. Old summaries are cleared and replaced in one run by `backfill_bill_text.yml` (deleted in #742 once it had run).

### Consequences

- 115 of the 142 votes naming a bill find their text: 105 of 131 `ensemble` and 10 of 11 `autre`, counted over the published files.
- In a trial of 14 real bills, 12 summaries passed the guards and 2 were declined.
- The rest keep their official title, including budget bills and texts in an older template.
- Summaries describe the text as examined, so a change made during the sitting is not reflected.
- A bill prompt is large, so Groq's rate limit holds a run to about 3 votes a minute. `backfill_bill_text.yml` (deleted in #742 once it had run) allows 150 minutes for this, and still rebuilds the marts if it runs out.

## ADR-048 - A vote summary's lifecycle is an explicit column (#681)

**Status:** Accepted, 2026-11-11.

### Context

ADR-043, ADR-044 and ADR-046 gave a vote summary a lifecycle without a column for it.
A vote's state was the combination of `summary_plain`, `summary_basis`, `scrutin_kind` and whether `vote_amendments`, `vote_articles` or `vote_bills` held a row.
`summary_plain IS NULL AND summary_basis IS NULL` meant four things: no text yet, no text ever, queued, or a failed model call.
The generator's pending query needed five `OR` branches over three joins to tell them apart.
A refusal was `summary_basis = 'rejected'`, so a refused vote could never be selected again, even after a prompt or model change, and its reason was only in the run log.
Nothing reported how many votes sat in each state.

### Decision

1. **`votes.summary_state` holds the lifecycle**: `no_source`, `queued`, `published` or `rejected` (migration 018).
`summary_rejection_reason` holds why a summary was refused, and `summary_attempts` counts failed model calls on a queued vote.
CHECK constraints tie them together: a basis exactly when published, a reason exactly when rejected.
2. **`summary_basis` keeps one meaning, the kind of a published summary** (`official_text` or `procedure`).
Its `rejected` value moves to `summary_state`, so the API, the frontends and the RAG chunker read it unchanged.
3. **Each transition has one writer.**
`no_source -> queued`: `ingest_amendments.py`, `ingest_articles.py` and `ingest_bills.py` when they attach a text, `ingest_votes.py` for a motion, through statements shared in `scripts/_summaries.py`.
`queued -> published`, `queued -> rejected` and a failed attempt: `generate_vote_summaries.py`, each statement guarded on `summary_state = 'queued'`.
4. **A rejected summary is queued again only by `generate_vote_summaries.py --retry-rejected`.**
An operator runs it after a prompt or model change.
A prompt version that re-queues refusals by itself was considered and left out for now: it costs quota without anyone deciding the change deserves it, and it needs a prompt version to be stored first.
5. **A vote failing `MAX_SUMMARY_ATTEMPTS` (5) times turns the daily run red**, since that is a text or prompt problem rather than a transient 429.
6. **The theme stays outside the lifecycle.** A theme is a classification, not a summary, so a vote in any state may still get one from its title.
7. **`summarize_backfill.yml` prints the count of votes in each state** in its job summary.

### Consequences

- The pending query is `summary_state = 'queued'`, plus the theme-only branch.
- Migration 018 derives every vote's state from the old columns; a refusal from before it carries the reason `unrecorded`.
- A queued vote whose kind changes so it has no source any more is refused with `no_source_text` rather than left in the queue.
- A summary is still our own text: no transition touches `ingested_at` or `changed_at` (ADR-039).

## ADR-047 - A voter's circonscription comes from their address, matched against bundled boundaries (#660)

**Status:** Accepted, 2026-11-08.

### Context

The website and the app find a deputy from a postal code, through geo.api.gouv.fr, and stop at the department.
A visitor in Paris or the Nord then picks their deputy from a list of 18 or 21, and most people do not know their circonscription number.
A postal code cannot go further on its own: large cities are split between circonscriptions, and one postal code can cover communes in different circonscriptions, sometimes in different departments.
`frontend/src/lib/postal.ts` keeps the department of the first commune returned, so a postal code that crosses a department border can show the wrong one.
ADR-040 records that no commune-to-circonscription data exists in this repository.
Every election feature that is per seat (last result, candidates, programmes) needs the exact circonscription first.

No official, precise boundary file exists.
The most used one on data.gouv.fr, "Contours géographiques des circonscriptions législatives" (Licence Ouverte 2.0, last updated June 2024), is published by an individual.
It joins polling-station contours derived from INSEE to a polling-station-to-circonscription list derived from Ministère de l'Intérieur data, then simplifies the result with Mapshaper.
INSEE publishes an official file, which that dataset describes as less precise.

### Decision

1. **The boundaries are reference data, not ingested data.** They follow the 2010 redistricting and change only by law.
A script writes `data/geo/circonscriptions.geojson` from the chosen source, and a test fails when it does not hold exactly one shape per seat it covers, keyed like `deputies` (department code plus circonscription number).
The file records its source, version and licence.
It sits outside `data/reference/` on purpose: the iPhone app bundles that whole folder (ADR-041 §4), and a file of several megabytes the app never reads does not belong in it.
2. **The API matches a point to a seat in memory**, with `shapely`, from that file loaded on first use.
There is no PostGIS, no migration and no database storage, so the free-tier size limit is not touched and the local Docker image is unchanged.
3. **One endpoint, `POST /circonscriptions/locate`, takes `{lat, lon}`** and returns the department, the circonscription number and its sitting deputy, or says the seat is vacant (`mandate_end`, #621).
It is a POST so a precise location never sits in a URL, a server log or a cache.
The coordinates are neither stored nor logged, and the handler logs nothing about the request beyond its outcome.
4. **The address becomes coordinates on the visitor's device**, through the Base Adresse Nationale's geocoder (`data.geopf.fr/geocodage`, IGN's Géoplateforme, which took over api-adresse.data.gouv.fr), never through MonÉlu.
The address itself never reaches MonÉlu, only the point.
Only a result with a house number, or a lieu-dit, is located: a street's or a town's point is its middle, which in a city split between seats would name the wrong one with confidence.
Visible copy that today says a postal code is "ni conservé ni envoyé à MonÉlu" must be rewritten to say exactly what is sent and that nothing is kept.
5. **A point near a boundary is reported as uncertain, never guessed.** The file is simplified, so near an edge it can be wrong.
When a point is within `BOUNDARY_TOLERANCE_M` of another seat, the response lists every such seat; a point inside no seat (a coastline the simplification moved) gets the seats within that tolerance, and nothing beyond it and the page asks the visitor to choose, pointing to the circonscription printed on their voter card and to the official "Interroger sa situation électorale" service.
The tolerance is set from a measurement (see Consequences), not chosen by hand.
6. **The postal code stays as the fallback**, unchanged in what it does: postal code, then department, then the list of that department's deputies.
When the communes behind a postal code sit in several departments, both departments are offered instead of the first one.
The `/deputes` search box keeps its role as a list filter.
7. **The 11 circonscriptions for French people abroad are chosen from a list**, each seat described by its region ("Canada et États-Unis", "Benelux"...), never from an address.
`GET /circonscriptions/abroad` serves that list with each seat's sitting deputy.
A country-to-seat table would be better, but its only authority is tableau n° 1 ter of the Code électoral, and the copies that can be read automatically disagree with each other (Bhoutan and Corée du Nord are in none of them).
It is added only once it is taken from that official text.
Overseas departments and collectivities use the address flow when the boundary file covers them, and the department list otherwise: the Base Adresse Nationale does not cover Nouvelle-Calédonie, Polynésie française or Wallis-et-Futuna, and the boundary file has no shape for them or for Saint-Barthélemy et Saint-Martin.

### Consequences

- Before release, the matcher is measured: for a sample of Base Adresse Nationale addresses in communes that lie entirely inside one circonscription, the share that lands on that seat, and how far the misses are from a boundary.
The tolerance in point 5 comes from that distance, and the issue records the numbers.
- Measured in #661 over 3.8 million addresses in 12 départements: the p20 variant puts 99.81 % in the right seat, the p10 variant 99.71 % and INSEE's file 99.20 %, so p20 is the source.
With `BOUNDARY_TOLERANCE_M` at 50 m, 0.011 % of addresses get one wrong seat and 1.1 % are asked to choose; 100 m only brings the first to 0.010 % and doubles the second.
Communes split between seats (Paris, Marseille, Lyon) cannot be checked this way, because the address data does not say which polling station an address votes in.
- Measured in #670 for those communes too, from Insee's extract of the electoral register (September 2022), which gives the polling station of every registered address: each address takes the seat of its station.
Every station in Paris, Marseille and Lyon matches the polling-station list; in the other split communes 2.0 % of addresses vote at a station the list does not have (renumbered or created since 2022, since every one of those communes is in the list) and are reported, not counted.
Over addresses Insee geocoded with a score of at least 0.9, at 50 m: communes wholly inside one seat 0.001 % one wrong seat and 0.7 % asked to choose, Paris, Marseille and Lyon 0.010 % and 8.6 %, other split communes 0.064 % and 4.2 % (re-measured in #746, below).
The register finds fewer errors than #661 in communes wholly inside one seat (0.001 % against 0.011 %) because it holds residential addresses only and the score filter drops its worst points, so split communes are compared with that 0.001 %, not with #661.
Below that score the register's own points are often in the wrong street (5.5 % land more than 250 m inside another seat under 0.6, 0.025 % at 0.9 and above), an error in the test data that a visitor's chosen suggestion does not have.
100 m would only bring the other split communes to 0.053 % while doubling the share asked to choose, so the tolerance stays at 50 m; #671 looks for the cause of what remains there.
- Re-measured in #746 with distances taken on the ground.
Both the matcher and the measurement script took the nearest point in raw longitude and latitude, where a degree of longitude is `cos(lat)` times shorter, so across an oblique edge a seat 49 m away read as 53 m and was dropped.
They now share `ground_distances_m` in `api/circonscriptions_data.py`, which measures in a local frame around each point.
Over the same inputs (BAN of 2026-11, 3 801 491 addresses in the 12 départements), at 50 m: 98.75 % one right seat, 0.011 % one wrong seat, 1.14 % asked to choose (1.10 % before); over the register, Paris, Marseille and Lyon 8.6 % asked to choose (8.3 %), other split communes 4.2 % and 0.064 % (4.1 % and 0.065 %).
No group's wrong-seat share moved by more than 0.001 point at 50 m, so the tolerance stays.
- The repository carries a boundary file of a few megabytes.
- `shapely` becomes an API dependency, exact-pinned like the other geometry-sensitive packages.
- Election features that are per seat (the last result, the candidates, their programmes) build on the circonscription this returns rather than on a department.
- Accounts can store the circonscription that was found rather than asking for it (#416).
- A redistricting is a new file and a re-export, and the drift test is what reports it.

**Trigger to revisit:** an official, precise boundary file or an official address-to-circonscription service; a redistricting; or the measured accuracy falling short of what a "your deputy" answer needs.

## ADR-049 - The 2027 tab shows the record before the election, from one endpoint, in a custom tab bar (#718)

**Status:** Accepted, 2026-11-20.

### Context

The presidential election of April 2027 will send many people looking for something to read about politics.
MonÉlu is not a campaign tool (VISION.md): it reports what the Assemblée nationale voted, measured the same way for everyone, and says nothing about candidates or programmes.
A tab placed in the middle of the iPhone app's bar can serve that moment without breaking the vision, if its angle is "the record before the ballot box".
The date of the first round is not known: the decree that fixes it is not published.

### Decision

1. **The tab is a record, never a recommendation.**
   It shows the legislature's figures, the closest whole-text and motion scrutins, how each group's majority voted on them, a claim check wired to the existing verify feature, the quiz, the followed deputy's term review and the election calendar.
   It names no candidate, ranks no programme and says nothing about how to vote.
2. **One endpoint computes everything the tab counts.**
   `GET /election/2027` returns the figures, the key votes (`ensemble` and `motion` scrutins, smallest margin between pour and contre first) and the group grid.
   The app computes nothing (ADR-041 §4), so it never counts, ranks or takes a majority.
   "Textes adoptés" counts whole-text scrutins whose result is `adopté`: one reading is one scrutin, so the tab never calls it a number of laws.
   The figures cover the data horizon, and the tab says so rather than claiming the whole legislature.
3. **A group's cell is the formula every group surface uses.**
   Plurality of the expressed positions, ties broken alphabetically (ADR-034), imported from `groups.py`; `nonVotant` never decides a cell.
   A group with no expressed position has no cell value, which is shown as "no majority" rather than as an abstention.
   Members are grouped by the group they sit in today, as everywhere else (`group_alignment` caveat).
4. **No election date is invented.**
   `GET /app/config` carries an `election` block.
   Until the operator sets `APP_ELECTION_2027_FIRST_ROUND`, its dates are null and the app shows "avril 2027, date exacte fixée par décret".
   Once it is set, the API derives the second round (two weeks later) and the registration deadline (the sixth Friday before the first round), and the app shows a countdown.
   A malformed value is ignored, so a typo can hide a date but never show a wrong one.
5. **The tab bar is custom.**
   The system `TabView` cannot draw one item larger than the others, so the app hides the system bar and draws `MonEluTabBar` (MonEluUI): four ordinary items and, in the middle, a raised round button.
   This replaces the rule "never replace the system bar" of #516 for the bar only: the router's `selection` stays the single source of truth, each item is an accessibility button reading "<title>, onglet, n sur 5", and every tab keeps its own `NavigationStack`.
6. **A claim typed on the tab is verified in Demander.**
   The 2027 card hands the sentence to the Demander tab's verify mode (`PendingClaim`) and opens it, so there is one place that shows a verdict, its states and its retry.
   The card is hidden while the `verify` switch of `GET /app/config` is off.

### Consequences

- A new route, a field on `GET /app/config`, and a new case in `AppTab`; all additive (ADR-041 §5).
- Setting `APP_ELECTION_2027_FIRST_ROUND` on Railway turns the countdown on in every installed app with no release.
- A long-press, VoiceOver and Dynamic Type behave as for any button: the bar is plain SwiftUI.
- The tab is the first part of the app whose content is tied to an event; it is removed or replaced after the election by a decision, not left to age.

### Would reopen this

The decree sets a date that is not a Sunday of April, a candidate-facing feature is requested for the tab (declined by VISION.md), or iOS adds a native way to draw a larger centre tab item.

---

## ADR-050 - Code carries no comments; decisions live here, and a ratchet keeps the count falling (#727)

**Status:** Accepted, 2026-11-21.

### Context

An audit on 2026-11-21 found 9,708 comment lines in 626 tracked files outside `archive/`: 9,469 on lines of their own and 239 trailing code.
They fell into four kinds.
A tautology restates what the code already says (section banners, `# Rate limiting` above the rate limiter).
A stale comment describes code or numbers that have since changed (`~1,200 votes total at current scale` over a table of 5,000).
An excuse lets a hack stand by explaining it (`Keep in sync with ...` with no test, a silent fallback that drops a timeout).
A decision record explains a choice that the code cannot show.
Agents read comments as instructions and copy their patterns, so an excuse spreads, and a decision record buried in one file is invisible from every other file that depends on it.

### Decision

1. **No comments in code.**
   Python, Swift, TypeScript, JavaScript, CSS, SQL, YAML, shell, TOML and the Makefile carry none.
   Directives that a tool reads are not comments and stay (`noqa`, `type: ignore`, `pragma: allowlist secret`, `eslint-disable`, `@ts-expect-error`, `swiftlint:`, `swift-tools-version:`, dbt `depends_on:`, shebangs).
   Python docstrings are not comments: route docstrings are the OpenAPI manual (MON-260), and a module or function docstring stays the place to say what something is for.
2. **Each kind has one fate.**
   A tautology or a stale comment is deleted.
   An excuse is deleted and a GitHub issue is filed to fix what it excused.
   A decision record moves to this file, in the ADR that owns the area or in an implementation-notes ADR such as ADR-051, naming the symbol it applies to.
   Where the knowledge describes an API field, it moves to that field's `Field(description=...)`, which reaches `/openapi.json`.
3. **A ratchet, not a big bang.**
   `scripts/comments.py` counts comment lines per file with each language's own lexer (Python's `tokenize`, the TypeScript compiler through `frontend/scripts/list-comments.mjs`, small lexers for the rest).
   `comment-baseline.json` holds each file's allowance.
   `python scripts/comments.py check` fails when a file has more comment lines than its allowance, which bans every new comment, and also when it has fewer, so the baseline is lowered with `python scripts/comments.py update` in the same change and the allowance never grows back.
   `update` refuses to raise an allowance.
   Pre-commit checks the staged files, so it needs Node only when a JavaScript or TypeScript file is staged; `ci.yml` checks every tracked file, which also catches a deleted file whose allowance was left behind, and `ios.yml` checks `ios/`.
4. **The cleanup repeats with `/delete-comment`.**
   The skill takes one area, classifies every comment in it, applies the fates above and tightens the baseline.

### Consequences

- The first pass cleared `api/` (574 comment lines): 7 excuses became #720 to #726, the decision records became ADR-051 and field descriptions, and the rest were deleted.
- About 9,100 comment lines remain under the ratchet; deleting them all removes roughly 8,900 lines, since trailing comments shorten a line rather than remove it.
- A reader who wants the why of a constant greps this file for its name instead of reading the line above it.

### Would reopen this

A class of knowledge is found that has no home outside the line it explains and that a name, a test, a docstring or an ADR cannot carry.

---

## ADR-051 - API implementation decisions, recovered from code comments (ADR-050, #727)

**Status:** Accepted, 2026-11-21.

### Context

The comments in `api/` held decisions that no ADR recorded at the level of the symbol they govern.
They are kept here, grouped by module, so ADR-050 could delete them without losing the reasons.
Each entry names the symbol, so a grep for it lands here.

### Decision

**`api/main.py`**
- Sentry (MON-99) no-ops when `SENTRY_DSN` is unset, so the integration is safe to ship before the project exists.
- `_SENTRY_PRIVATE_REQUEST_KEYS`: a request body can hold a question, a claim, quiz answers or a location (ADR-047 §3), and a query string the followed deputies and themes (`GET /feed`); the SDK reads no bodies or frame locals, and the hook removes what an integration still attached, so an event carries the method and path only (#716).
- `_drop_private_span_attributes`: sentry-sdk 3.x sends traces as streamed spans, which never pass through `before_send`, and has no `before_send_transaction`; `before_send_span` cannot drop a span, so the hook removes the query, body, cookie, client address and user attributes and cuts the query off every URL attribute.
- `_SENTRY_IP_HEADER_TERMS` are the terms sentry-sdk 2.x itself denylisted for `send_default_pii=False`, so `X-Forwarded-For`, `X-Real-IP` and the like stay out of a request's headers after the 3.x move.
- `_DropQueryString` relies on uvicorn's access-log record args being the 5-tuple `(client_addr, method, full_path, http_version, status)`; anything else is passed through untouched.
- The lifespan opens no account connection at startup (`init_account_pool()`), and warms the SQL router pool.
- `API_DESCRIPTION` is written for the model that reads `/openapi.json` (MON-260): it states the data horizon, `nonVotant` versus `abstention`, what `presence_rate` counts and the offset ceiling, rather than trusting each endpoint to.
  It is filled with `str.replace`, never `str.format`, because it names paths like `/themes/{slug}`.
- `OPENAPI_TAGS` order is the order the spec renders, so the endpoints an agent reaches for first come first.
- API key usage (MON-98): only keyed requests touch the database, and both the key lookup and the usage write run in the threadpool so neither blocks the event loop; usage aggregates per route template, not per resource id.
- `/health` reads `COUNT(*)` from one snapshot refreshed at most every 60 s (`_STATS_TTL_SECONDS`), since the data changes once a day; liveness itself is never cached.
- `_DB_SIZE_WARN_MB = 400` leaves headroom under the Supabase free tier's 500 MB (MON-225); the daily ingestion workflow polls `db_size_mb` to alert before writes fail.
- `rag_staging_chunks` is non-null only while a rebuild runs or after one was killed (MON-256), so an orphan is not mistaken for organic growth.
- `status` ignores `dbt_marts` (absent on every fresh deploy) and a Groq `unknown` (an inconclusive probe, GH #385), so neither trips Railway's health check.
- `GZipMiddleware(minimum_size=1000)` is the outermost middleware (#775), so it compresses what the cache-header and CORS middlewares produced and adds `Vary: Accept-Encoding`; a response under 1 KB is not worth the CPU.
- `VersionPrefixMiddleware` sits just inside it (#791): it rewrites `/v1<path>` to `<path>` rather than mounting every router twice, so the limiter, the cache-header allowlist and API key usage see one path per route, the OpenAPI document keeps one operation per operationId, and a router added later is versioned with no extra line.
  A redirect it answers to a `/v1` request, such as the trailing-slash redirect, gets the prefix back in its `Location` when it points at the same host, so a client is never sent out of `/v1`.
- `_database_busy_handler` answers `DatabaseBusy` with 503 and `Retry-After` (#775), never the catch-all 500; a write route that turns its own failures into 500 re-raises `DatabaseBusy` first.

**`api/db.py`**
- A connection-level failure always discards the connection, since `rollback()` can succeed on a dead socket.
- The account pool (#413, ADR-040 §5) is created lazily on the first account request, so a missing or not-yet-enabled `monelu_app_user` cannot stop the public API from booting, and a failed creation is retried by the next request.
- Its `minconn` stays at least 1: psycopg2 closes every returned connection beyond `minconn`, so 0 means a TLS handshake per request.
- Connecting is retried for PgBouncer's proxy drops (MON-255); an idle connection the pooler dropped overnight is only discovered at `SET LOCAL`, so `_ACCOUNT_BEGIN_ATTEMPTS = 2` retries once on a fresh connection, and a second failure is an outage.
- `_ACCOUNT_CONNECT_TIMEOUT_SECONDS = 5`: libpq waits forever by default, and pool creation holds a lock that would otherwise queue every account request and starve the shared threadpool.
- `_ACCOUNT_STATEMENT_TIMEOUT` is set per transaction because the transaction-mode pooler rejects startup `options=`.
- The public pool's `_STATEMENT_TIMEOUT` (5 s) follows the same rule (#720): `_TimedCursor` sends every statement as `SET LOCAL statement_timeout = ...; <statement>` in one message, so the timeout covers every statement a caller runs, whatever it committed or rolled back before.
  The pool used to ask for a startup `options=` and, when the pooler refused it, fell back to a pool with no timeout at all; there is no such fallback now.
- The public pool's connections are in autocommit (`_AutocommitPool`), so each statement is its own implicit transaction: a request costs one database round trip per statement, where it used to cost a `BEGIN`, a `SET LOCAL` and a `ROLLBACK` on top.
  Production's server time is mostly those round trips (about 10 ms each between Railway and Supabase), so this halved it or better on every public route; the before-and-after numbers are in the pull request.
  Two statements of one request no longer share a snapshot, which is harmless while the data changes once a day; every write on this pool is a single statement, and a write that needs two must take the account pool's explicit-transaction route instead of this one.
  A named (server-side) cursor needs a transaction and is refused on this pool.
- Both pools are `_WaitingPool` (#775, ADR-054 layer 4): a checkout waits up to `POOL_WAIT_SECONDS` (2 s) for a free connection, then raises `DatabaseBusy`, which the public routes answer with 503 and the account routes with `AccountStoreUnavailable`'s 503.
  psycopg2's own pool raises the moment `maxconn` connections are out, so 13 requests a second answered 500 in ADR-054's phase 5.
  The wait is a `BoundedSemaphore` of `maxconn` slots around psycopg2's pool, taken in `getconn` and freed in `putconn` and on a failed connect.
  `psycopg_pool`, which waits natively, was not taken: it needs psycopg 3, and the move would rewrite every router, the RAG chains, their own pools and the tests that build psycopg2 errors and cursors, while the semaphore changes no caller.
  Move to it together with any psycopg 3 migration, keeping `prepare_threshold=None` for the transaction-mode pooler.
- The account pool does not call `register_uuid()`: ids travel as strings in both pools.
- `autocommit` stays off on account connections, or `SET LOCAL` is a no-op and statements run with no identity.
- `profile_id` is parsed as a UUID before it becomes the GUC, even though the policies fail closed.
- A failure after `SET LOCAL` is not retried, since the caller's statements may have run; `QueryCanceledError` is an `OperationalError` and is treated the same way.
- Connection errors are logged by class name and re-raised `from None`, because a libpq message can quote the DSN.

**`api/account_auth.py`**
- `SUPABASE_AUDIENCE = "authenticated"`: the anon and service keys do not carry it.
- `ALLOWED_ALGORITHMS` is pinned so a token cannot choose `none` or HS256 against a public key.
- `ACCOUNT_RATE_LIMIT = 120/minute` stops a runaway client, not a person: one dashboard render reads several account routes; storage is in-process, which fits one Railway instance.
- `HTTPBearer(auto_error=False)`, because FastAPI answered 403 for a missing header in some versions and a protected route must answer 401.
- The JWKS client is cached per URL; PyJWT refetches on an unknown `kid`, which is how a key rotation works without a restart, and at most once per cooldown window (PyJWT >= 2.15), so random kids cannot force a fetch per request.
- A key set that cannot be fetched or holds no usable key (what a legacy-HS256 project publishes) is 503, checked before anything is read from the token; only a token naming a key the set lacks is 401.
- A symmetric key in the set is a misconfiguration, not a bad token.
- `leeway` absorbs clock skew on a freshly issued `iat`.
- Anonymous sign-ins mint `authenticated` tokens too; ADR-040 has no anonymous accounts, so they are rejected.
- A rejection is logged by exception class or a fixed string, never the token or a claim.

**`api/auth.py`**
- The key-cache timestamp advances even when the reload fails (MON-229), keeping the stale cache, so a database blip does not make every keyed request repeat a blocking query on the event loop.

**`api/cache_headers.py`**
- `CACHEABLE_ROUTES` is matched on the request path, not on `scope["route"]`: with routers included under a prefix, FastAPI 0.142 leaves only the router's own path there (`/config`, not `/app/config`).
- `/agenda` carries the `votes` tag as well as `agenda`: a point shows its scrutin's id and result once voted, and a vote-only run claims `votes` without `agenda`.

**`api/route_templates.py`**
- A request's route template is read from the app's OpenAPI paths, which are public and complete, rather than from FastAPI's private include structures; API key usage records it, so `/app/config` is no longer logged as `/config`.
- Exact templates are matched before parametrised ones, so `/votes/latest` is never read as `/votes/{vote_id}`; a `/v1` prefix matches its original's entry (#791).
- The middleware overwrites any `Cache-Control` a handler set, so the allowlist is the only way a response becomes public.
- A 500 is answered by `ServerErrorMiddleware`, outside the middleware, so `_unhandled_exception_handler` sets `private, no-store` itself.

**`api/routers/account.py`**
- The `SQL_*` statements are module-level so the integration suite can neutralise each ownership clause and prove RLS alone isolates users (#414); `{assignments}` in `SQL_UPDATE_PROFILE` is filled only from a fixed column allowlist.
- A circonscription is stored as a bare number ("01" becomes "1"), the form of `deputies.circonscription` and migration 013.
- When the department changes without a new circonscription, the old number is cleared, because it names a different seat in the new department; `SET` expressions read the pre-update row, which is what makes the comparison work.
- Clearing a display name takes an explicit `null`; a blank string is rejected as a likely client bug.
- `ON DELETE CASCADE` on every child table makes `SQL_DELETE_PROFILE` one statement.
- A `NULL` in `SQL_UPSERT_PREFERENCES` keeps the stored value, and an empty preferences body stores nothing, so the export never reports a choice that was not made.
- A profile deleted between `require_account` and the transaction gets the same 401 as a deleted account; a concurrent first `POST /account/me` falls through and returns the row the other request created.

**`api/routers/quiz.py`**
- `/quiz/weekly` (MON-185) applies docs/quiz-curation.md criteria 1, 3 and 4 automatically; criterion 2 is moot because it reads whichever database it runs against. The criteria run in SQL, so the latest qualifying scrutin before the cutoff is found however old it is (#724).
- The weekly pick is stable for an ISO week and the candidate cutoff keeps the row set fixed, so the resolved pick, including "none", is cached per `week_start` (MON-230).
- `WILSON_Z = 1.96` is the standard 95 % value, not tuned on this corpus.
- A tied group plurality gives the group no line on that scrutin (ADR-034's deliberate quiz exception, rule 18).
- A department's deputies are fetched separately so one absent from every quiz scrutin still appears, with `compared = 0`.
- A share recomputes the result from the submitted answers (ADR-025); `detail` and `themes` re-encode the answers, so they are stored only with `include_answers` (ADR-028), and `answers` is omitted, not null, without it, keeping such a share byte-identical to a pre-ADR-028 snapshot.

**Share snapshot reads (`quiz.py`, `search.py`, `verify.py`)**
- `GET` on a snapshot is on the 300/min tier (MON-173): unfurlers and Vercel's edge egress share few addresses, and the base per-IP limit tripped during viral spikes.

**`api/routers/search.py` and `api/routers/verify.py`**
- The handlers are plain `def` because the chains do blocking psycopg2, OpenAI and Groq I/O, which must run in the threadpool.
- A pipeline error is logged without the question or the claim (#716).
- `_METADATA_MAX_KEYS` and the other share bounds (MON-225) cap an anonymous public write; real chunks stay under 500 tokens (`TOKEN_WARN_THRESHOLD`) and their metadata is a flat dict of scalars, so the bounds are generous, not guesses.

**`api/routers/votes.py`**
- `CHAMBER_SEATS = 577` is the turnout denominator (#627): `deputies` holds only deputies ingested since the pipeline began, so counting mandates on an old date comes out short, while a vacancy moves the rate by under a point.
- `CENSURE_MAJORITY` is a majority of the chamber's members (Constitution, art. 49) whatever the turnout; every other scrutin needs a majority of votes cast.
- `BELOW_TYPICAL` and its upper band are relative to the vote type's typical turnout, because ordinary scrutins sit near a fifth of the chamber.
- `SQL_GROUP_MEMBERS` uses ADR-019's mandate window, so a deputy elected later is not absent from a group they had not joined.
- A malformed cursor is decoded before a connection is opened, so it fails fast with 422; an unclassified `scrutin_kind` counts as `autre`, as on the bill page.
- The keyset comparison coalesces `voted_at` to `-infinity` on both sides, because a bare row comparison is NULL, and drops the row, when either side is NULL.
- The mart row is built as a dict, because it carries its own `pct_pour`/`pct_contre` and a repeated keyword raises `TypeError`.

**`api/routers/deputies.py`**
- `ROSTER_ORDER` uses the `fr-x-icu` collation so "Écrivain" sorts among the E's and "de Courson" among the D's whatever the database default, with `deputy_id` breaking ties so offset paging never repeats a namesake (#514).
- `_SCORECARD_ROWS_SQL` is shared by the JSON table and the CSV export so they agree (MON-97).
- `_DEPUTY_VOTES_SQL` reads the deputy's positions from the covering index (migration 020) and joins the scrutins; walking scrutins newest first and probing each was tried in #687 and is slow for a deputy who left.
- A deputy missing from the scorecard mart is not proof of an unknown deputy, since the mart holds only deputies with a group (#622).

**`api/routers/groups.py`, `departments.py`, `themes.py`**
- `NON_INSCRITS` is not a group in any political sense: never ranked or counted among the groups (#526), never a row of the 2027 grid.
- Group and department rosters read `sitting_deputies` (#682): they answer who sits now.
- A group's rank shares places on equal seat counts.
- The split-vote and divided-vote lists read raw tables, so they work without the marts; the organe-id fold in `themes.py` is #721.
- A mart read that a page can do without goes through `api.db.fetch_mart_rows` (#723): each statement on the public pool is its own transaction, so an absent mart fails that statement alone and the request keeps its one connection. A route whose primary data is the mart (`/votes`, the deputy scorecards) answers `MART_UNAVAILABLE` instead.
- `GET /groups/{slug}` ranks and limits its two vote lists in SQL (#722): divided votes by the smaller of pour and contre, then newest, then `vote_id`; recent votes newest first, then `vote_id`.
- A theme's most divided vote is the smallest absolute pour/contre margin among votes with an expressed position.

**`api/routers/lois.py` and `api/lois_data.py`**
- `COLLAPSED_KINDS` are counted, not listed (ADR-035 §4); `ensemble`, `motion`, `autre` and a NULL kind are headline scrutins.
- `SCRUTIN_COVERAGE_START = 2026-03-26`: one stray tagged scrutin on 2026-01-29, then every scrutin from that date (ADR-035 §1's "March 2026").
- `_BINDABLE_ACTE_PATTERN` is the AN's own séance and decision actes, since a date-only rule attaches a vote to a Sénat deposit on a navette day.
- `SQL_ACTES` hides actes the run that last saw their dossier did not see, by `last_seen_run_id` since #684 (ADR-035 §3, ADR-030's 2026-12-19 amendment); ingestion still writes a dossier and its actes in one transaction.
- `_LISTED_CTE`'s `theme` is the most frequent theme of the dossier's scrutins, amendments included, ties alphabetical, because dossiers have no theme and seven have no headline scrutin.
- The bill page reads no mart: its headline scrutins come from raw `votes`, like the collapsed ones (#723), so it answers before `dbt run` finishes.
- `DOSSIER_STAGES` leaves out AN20 and AN21 (a debate, not a reading), and clients show no stage strip for them.

**`api/routers/feed.py`**
- `CLOSE_MARGIN` is a constant, not a parameter, so the app cannot drift from ADR-042 §3; `MAX_FOLLOWED_DEPUTIES` is enforced by the app too.
- The closest scrutin keeps the newest of equal margins (`min` over `newest_first`), and a vote in both lists keeps the row carrying the deputies' positions.

**`api/routers/election.py`, `agenda.py`, `app_config.py`, `circonscriptions.py`, `install_events.py`**
- `EXPRESSED` excludes `nonVotant`, which is not a position taken; key votes are closest first, ties broken by the newest.
- `AGENDA_MAX_SPAN_DAYS = 90`: the agenda feed's forward coverage is short (MON-208) and every use is a week- or month-scale window; `_AGENDA_QUERY` is module-level so integration tests run the exact SQL.
- `APP_CONFIG_RPM = 300`: every launch calls it, phones behind carrier NAT share an address, and it touches no database.
- `MAX_SEAT_LATITUDE` bounds the degree-based pre-filter; the query box is sized by the shorter degree of longitude, so it may return seats slightly too far but never misses a close one.
- `INSTALL_EVENTS` is mirrored by migration 014's CHECKs and `frontend/src/lib/installEvents.ts`.

**`api/agenda_visibility.py`, `api/app_config_data.py`, `api/circonscriptions_data.py`, `api/departments_data.py`, `api/groq_health.py`, `api/quiz_data.py`**
- `CANCELLED_STATES` are SQL literals, not parameters, so no caller can misorder them; the guard keeps a quote or a `%` out of the SQL.
- `DATA_HORIZON` is the Supabase free-tier horizon (ADR-053 decision 7); the legislature began on 2024-07-07.
- `_VERSION` has no pre-release suffix because the app compares components numerically; `CAVEATS` keep their Markdown because SwiftUI renders it.
- The election date is never in code: `ELECTION_FIRST_ROUND_LABEL` shows until the operator sets the decree's date; registration closes on the sixth Friday strictly before the first round.
- `BOUNDARY_SOURCE` was chosen by `scripts/measure_circonscription_accuracy.py` (#661): 99.81 % of 3.8 million addresses land in their seat, against 99.71 % for the "p10" variant and 99.20 % for INSEE's file.
- `BOUNDARY_TOLERANCE_M = 50`: with no tolerance 0.080 % of addresses get a wrong seat; at 50 m 0.011 % do and 1.1 % are asked to choose; at 100 m 0.010 % and 2.2 %; at 500 m 0.010 % and 12.0 % (distances on the ground, #746). Past 50 m the remaining errors are not boundary errors.
- `SEATS_WITHOUT_SHAPE` covers the 11 seats abroad and the collectivités the source lacks (ADR-047 §7); `ABROAD_SEAT_REGIONS` has no country table, whose only authority is tableau n° 1 ter.
- "977" is one AN constituency for Saint-Barthélemy and Saint-Martin.
- Groq's `UNKNOWN` (timeout, 5xx, rate limit) is deliberately not `FAILING`, because a health check that flaps teaches people to ignore it; it is re-probed after 60 s, a verdict after 600 s, and the cache is keyed on the key so a rotation re-probes.
- Quiz questions stay descriptive of what the text does, never leading or evaluative.

### Consequences

- These reasons no longer sit beside their code; a change to one of these symbols checks this ADR first, as any change checks this file.
- An entry that stops being true is edited here in the same change that makes it untrue.

---

## ADR-052 - Railway builds the API from a Dockerfile ordered for layer caching

**Status:** Accepted, 2026-11-30.

### Context

Railway built the API with Nixpacks and no `.dockerignore`, so the Python version came from Nixpacks' default rather than from the repository, and every build uploaded `ios/` and `frontend/` (83 MB) as context.
CI tests on Python 3.11; nothing tied production to that version.
A deploy took 50 to 60 seconds from start to healthy (GitHub deployment statuses, November 2026), so the build was not slow, but it was not reproducible: it could not be run locally, and its base image changed when Nixpacks changed.
Railway runs a Dockerfile service's start command in exec form, without a shell, and accepts a BuildKit cache mount only with an `id` that starts with the service id.

### Decision

1. **`Dockerfile` at the root is the API image, and `railway.json` selects it** (`builder: DOCKERFILE`).
   The base is `python:3.11.x-slim-bookworm`, pinned by digest, the version CI tests.
2. **Layers go from least to most often changed:** base, `requirements.txt` and its `pip install`, the system user, then `data/geo/`, `data/migrations/`, `scripts/migrate.py`, `rag/`, `api/`.
   A change to `api/` rebuilds one `COPY` layer and reuses the installed packages.
3. **`.dockerignore` is an allowlist** that admits only `requirements.txt` and the paths the image copies, so a change anywhere else (`frontend/`, `ios/`, `tests/`, docs) leaves every layer cached and the context is 11 MB.
   A runtime file outside those paths has to be added to both files; the `api-image` job in `ci.yml` builds the image, starts it against Postgres and fails if `/health` does not report the database or the boundary file is missing.
4. **No pip cache mount.**
   Railway needs the service id in its `id`, which would tie the file to one Railway service, and measured locally it saved 0.5 s on a requirements change (12.6 s against 13.1 s); `PIP_NO_CACHE_DIR` keeps the pip cache out of the layer instead.
5. **One start command, in two places, pinned equal.**
   `railway.json`'s `startCommand` wraps `python scripts/migrate.py && exec uvicorn ...` in `/bin/sh -c`, so `$PORT` and `&&` are expanded under exec form, and the image's `CMD` is the same array, so `docker run` starts what Railway starts.
   `exec` makes uvicorn PID 1, so it receives the stop signal and shuts down cleanly.
   `tests/unit/test_dockerfile.py` pins the builder, the shell wrapper, `CMD` equality, the digest pin, the layer order and the allowlist.
6. **The image runs as a non-root user** (`monelu`, uid 10001); nothing in the API writes to its own directory.
7. **Single stage.**
   Every dependency installs from a wheel, so the image needs no compiler and a build stage would only remove pip (15 MB).

### Consequences

- Measured locally with BuildKit: a one-line change in `api/` rebuilds in 1.5 s instead of 16.2 s for a naive `COPY . .` image, a change outside the image's paths in 1.2 s, and the image is 497 MB (107 MB compressed) instead of 739 MB (220 MB).
  Railway's own timings were not measurable from the repository; the gain claimed is reproducibility, not deploy time.
- Changing the Python patch version is a digest bump in `Dockerfile`, reviewed like any change.
- `scripts/comments.py` covers `Dockerfile` and `.dockerignore` (ADR-050).

### Would reopen this

Railway stops honouring `railway.json` (config as code is announced to end on 2027-01-01), or the API needs a dependency without a wheel.

---

## ADR-053 - The founding decisions log, moved from CLAUDE.md

**Date:** 2026-12-04

**Decision:** The eight decisions CLAUDE.md carried as its "Decisions Log" live here, numbered as before, so code that cites "decision 7" or "decision 8" resolves. The root agent file now holds only judgment no check can make (`tests/unit/test_agent_docs.py`).

#### Decision 1 - Railway + Supabase over self-hosted AWS

**Decision:** Host on Railway (API) + Supabase (PostgreSQL) rather than provisioning EC2 + RDS.

**Why:** Zero ops overhead. Railway auto-deploys on push, handles TLS and routing. Supabase provides managed PostgreSQL 15 with pgvector pre-installed and a generous free tier. At current scale (577 deputies, ~1 200 votes, ~715 k positions) there is no load that justifies the complexity and cost of a self-managed AWS stack. The original Terraform IaC modeled an Airflow+Spark architecture that was never built and was archived to `archive/infra-aws/`; a real AWS migration would start fresh with a state backend and an App Runner/ECS module for the FastAPI app.

#### Decision 2 - No ORM — direct psycopg2

**Decision:** All DB queries use direct SQL via psycopg2 `RealDictCursor`, with no SQLAlchemy or other ORM.

**Why:** The queries are analytical (aggregate counts, filtered vote records, scorecard rankings) and benefit from explicit SQL. An ORM adds indirection without value here. Parameterized queries handle injection safety; `RealDictCursor` returns dicts directly, matching the JSON response shape without a mapping layer.

#### Decision 3 - Kafka removed — batch over streaming

**Decision:** Kafka (MSK) was planned for a streaming ingestion phase but removed entirely. The MSK security group and module were deleted from `infra/`. There is no streaming pipeline.

**Why:** The Assemblée Nationale publishes vote data as daily ZIP exports, not a real-time stream. A daily GitHub Actions cron job (`ingest_prod.yml`, 06:00 UTC weekdays) is the correct unit of work. Adding Kafka would introduce broker management, consumer group state, and schema registry complexity for no latency benefit — the data source itself is not real-time. If the AN ever publishes a live API, this decision should be revisited.

#### Decision 4 - Groq for RAG inference, OpenAI for embeddings

**Decision (revised 2026-09-04):** Embeddings use OpenAI `text-embedding-3-small`; inference uses Groq `openai/gpt-oss-120b`, with `openai/gpt-oss-20b` for routing and claim detection.

**Original decision:** inference used Groq `llama-3.3-70b-versatile`, with `llama-3.1-8b-instant` as the classifier.

**Why the provider split stands:** OpenAI embeddings are the quality baseline for French text and are cheap at this corpus size ($0.006 per full re-index). Groq inference is free-tier, significantly faster than OpenAI Chat, and adequate for civic Q&A at temperature=0.2. Separating the embedding and inference providers gives independent cost and quality control over each.

**Why the models changed:** Groq decommissioned both Llama models. There was no deprecation window visible to us - `/search`, `/verify` and the nightly summary backfill simply began returning 500s, and `/health` kept reporting `groq: ok` because it only checked that the API key was not a placeholder string. `tests/live/test_groq_contract.py` now asserts the configured models still exist; it is the only check in the repo that spends a real token. `/health` now probes Groq's model catalog (`api/groq_health.py`, GH #385), cached for 10 minutes and spending no inference quota: a rejected key or a model missing from the catalog reads `groq: failing` and flips `status`, while a probe that cannot reach Groq reads `unknown` and does not.

**The constraint this introduced:** gpt-oss are *reasoning* models, and Groq bills reasoning tokens against `max_tokens` **before** any content or tool call is emitted. Every token budget in the codebase was written against a non-reasoning model and is therefore suspect:
- Classifier calls set `reasoning_effort="low"` and a 512-token floor. At the inherited 32/64 the model spent the whole allowance thinking and returned no tool call, which Groq rejects as `tool_use_failed`.
- `LLM_MAX_TOKENS` (2048) is a *shared* ceiling for reasoning plus answer on the generation paths, not an answer-length budget. Measured spend on a realistic 5-chunk verify prompt is ~220 tokens.
- Tool calling is avoided for binary classification. `detect_claim` asks for one word of plain text: with a tool schema, gpt-oss-20b emitted enum values as parameter names and the call failed, which `detect_claim` swallows into `False` - a silent loss of the ADR-023 nudge. Reserve tool calls for genuinely structured output (`classify_intent`), not for one bit.

#### Decision 5 - IVFFlat dropped; notable-deputy retrieval pin removed (MON-76)

**Decision (revised 2026-07-13):** the IVFFlat index was dropped (migration 003) — it had been built on an empty table (degenerate clustering) and at ~3.7k chunks an exact cosine scan is faster *and* exact. The notable-deputy retrieval pin was re-evaluated with a local MLflow run (pin-on vs pin-off, retrieval suite) and removed: pin-off matched pin-on on keyword_score (0.875 = 0.875) and scored *higher* on average top similarity (0.622 vs 0.571) — the exact cosine scan alone already ranks the deputy's own chunk first. See decision ADR-008 in `docs/decisions.md` for the full eval writeup.

**Original decision:** pgvector uses IVFFlat (not HNSW) with `ivfflat.probes=10`. A DB-backed map of indexed `notable_deputy` chunks pins the named deputy's chunk as the first result, bypassing the index.

**Why it existed:** At 3 741 chunks, IVFFlat had known recall gaps for high-profile deputies whose names appear across many chunks — the index could return a generic vote chunk instead of the deputy profile. The pin was a targeted workaround: it added one exact-match lookup before the vector search, cheaper than retuning the entire index.

**Why it's gone:** IVFFlat itself is gone (see above), so the recall gap the pin was compensating for no longer exists. `get_notable_deputy_ids()` / `detect_notable_deputy()` still live in `rag/chain/retriever.py` — they're used by `rag/chain/llm_router.py` to route deputy-specific questions to RAG instead of a ranking-intent SQL query, which is a routing concern, not a retrieval-ranking one.

#### Decision 6 - dbt for the transform layer

**Decision:** Raw ingestion tables feed a dbt project (`transform/`) with staging → intermediate → marts layers. Marts are tested in CI on every PR.

**Why:** Clean separation between ingestion (idempotent upserts) and analytics (typed, tested, documented models). dbt provides lineage docs (auto-deployed to GitHub Pages), schema tests that block bad data from reaching the API, and a reproducible `dbt run` that can rebuild marts from scratch. The alternative — embedding business logic in the API queries — makes the queries fragile and untestable.

#### Decision 7 - Supabase free tier data horizon

**Decision:** Production ingestion starts from `2025-07-01`, not from the legislature start date (`2024-07-07`).

**Why:** Supabase free tier has a 500 MB database limit. The full legislature from 2024-07-07 exceeds this. Local dev uses Docker and can hold the full dataset. If the production tier is upgraded, `make ingest-prod` can be run with an earlier start date to backfill — the upsert logic is idempotent.

#### Decision 8 - Upsert-only ingestion

**Decision:** All ingestion scripts use `INSERT ... ON CONFLICT ... DO UPDATE`. There are no `DELETE` statements in the pipeline.

**Why:** The AN open data portal is append-only in practice (votes are not retroactively removed). Upsert semantics make the pipeline safe to re-run at any time without data loss, simplifying the cron job — it does not need to track state between runs. If a vote record is corrected upstream, the next run overwrites it correctly.

**Correction horizon:** that guarantee only holds inside whatever `--since` window the run actually uses, and four different windows exist. The production cron (`ingest_prod.yml`) computes `--since` as today minus 30 days - the narrowest of the four. `make ingest-prod` passes a 90-day window (matching the "last 3 months" in the Common Commands table above). The scripts' own argparse defaults (`run_ingestion_prod.py`, `ingest_agenda.py`, `ingest_votes.py`, `generate_vote_summaries.py`) fall back to 365 days when `--since` is omitted entirely, which only happens for manual/local runs. In practice this means: an upstream correction to a vote or agenda record older than 30 days is never picked up by the daily cron. Catching it requires a manual `make ingest-prod` (90 days) or an explicit `--since` further back - the upsert logic is idempotent either way, so re-running with a wider window is always safe. Why the cron uses 30 days rather than the 90-day Makefile window is undocumented; it is not because corrections are assumed to stop after 30 days.

**Amended by ADR-054 (2026-12-18):** Decision 7's horizon ends with the backfill of the whole legislature (ADR-054 §7), and Decision 8's "no `DELETE`" holds for ingestion into the candidate only: B3 publication removes rows that a validated release no longer contains and records each removal (ADR-054 §8).

---

## ADR-054 - Target architecture V: agreed layer verdicts, with F as its compatible successor

**Status:** Accepted as the architecture on 2026-12-18.
Launch is not approved: it waits on the launch gates in §15, tracked apart from this record.

### Context

From 2026-12-09 to 2026-12-18 an architecture challenge reviewed MonÉlu end to end, in six phases kept in Claude Docs: facts, frame, layer verdicts, candidates, pre-mortem with gates, and this record.
Phase 1 measured what two independent audits had guessed: $5 a month of spend, about 10 readers, 90% of API requests from crawlers, a production database at 72% of Supabase Free's 500 MB, and 21 web and iOS type mismatches that can break a page.
Phase 2 locked a frame before any option was scored: ten weighted criteria with a threshold each, ten scenarios with pass conditions, a target of 10,000 monthly readers, a $30 monthly ceiling everything included ($55 once Supabase Pro is bought), a $10 absolute monthly AI ceiling, and 10 chat questions a day per iPhone install.
Phase 3 agreed one verdict per layer, ten in all.
Phase 4 assembled seven complete candidates and scored them: V 81, F 80, E 72, D 69, B 62, A 59, C 58.
Phase 5 assumed V had failed by 2027, wrote why, and ran seven gates locally and read-only against production.

### Decision

V is MonÉlu's target architecture: the ten layer verdicts assembled as one design.

1. **iOS (layer 1): a persistent page store.**
   Every public civic screen a reader opens stays readable offline for at least 7 days, dated, with missing sections named; an incomplete refresh never replaces a complete page.
   Chat, account and location screens are not stored.
   Implemented by `PageStore` and `FallbackDiscovery` in the iPhone app (#778); `ios/CLAUDE.md` holds the rules.
2. **Edge and domain (layer 2): MonÉlu's own domain on Cloudflare, with the proxy and a public edge cache as launch requirements.**
   Phase 3 put the proxy and the cache behind a trigger; phase 5 fired it twice (§17).
   They are turned on in this order: trusted client-address handling first, then an explicit allowlist of cacheable public responses, then the proxy and the edge cache, then a rehearsal of origin failure, stale serving and private-response isolation.
3. **Accounts (layer 3): optional, from day one, on Supabase Auth.**
   Sign in with Apple beside email codes, keyed on a MonÉlu id independent of the provider; sign-in mail through a pay-per-use SMTP provider (Amazon SES preferred, Resend free on standby), Turnstile in front, and Supabase's hourly email limit raised before launch.
   Accounts carry cross-platform bookmarks, selected preferences and recovery; follows are not account data (§11).
   No billing, subscription or entitlement infrastructure.
4. **API (layer 4): one FastAPI process on Railway, fixed in place.**
   A connection pool that waits instead of failing, GZip, `/v1` on the new API hostname beside today's paths, and operational endpoints unversioned.
   Rate limits stop treating one network address as one reader (§17).
   An identifier shipped inside the static site or the app is public: it labels traffic for metrics and is never a credential, so it grants no access and never selects a rate-limit bucket; only a key held by a trusted server selects its own bucket, with its `rate_limit_multiplier` (MON-98).
   CORS stays without credentials for public reads; the website's session and account routes accept credentialed requests from exact approved origins only, and native clients keep bearer tokens (ADR-041 §6, amended).
5. **Slow work (layer 5): chat and verify run in the request**, behind a cap that answers "try later" with `Retry-After`.
   No queue and no broker.
6. **Database (layer 6): Supabase, the whole legislature.**
   Pro is bought when either margin measured in phase 5 is about to be crossed: the billing-period average database size near 450 MB, or a run's disk peak near 70% of the disk.
   Supabase's 500 MB quota is a billing quota on that average and leads to refused requests; read-only mode comes from disk, at 95% of Free's fixed 2 GB.
7. **Ingestion (layer 7): B3 publication.**
   dbt stays.
   Ingestion commits into an isolated candidate; the complete candidate is validated, corrections and deletions included; base data, marts and release metadata are published in one transaction, writing only the rows that changed.
   `ingestion_runs` records every run and `releases` only published ones; published tables carry `last_release_id` (0 for rows older than provenance) and removals go to `release_deletions`.
   Release membership is explicit, never inferred from `changed_at`, which stays a cache-invalidation signal (ADR-039).
   A request reads one release: its queries share one read-only snapshot.
   The RAG index publishes on its own, after the candidate is dropped, and never blocks civic publication (ADR-037).
   **Freshness moves with the cutover.**
   Inside the candidate, ingestion keeps rule 24: every run re-upserts and stamps `ingested_at`.
   Published rows change only when their data does, so their `ingested_at` stops being a run signal, and the B3 cutover moves freshness off it in the same change: run freshness (the "cron silently died" detector) reads the last successful row of `ingestion_runs`, publication freshness reads the last row of `releases`, dbt's source freshness is repointed to those two tables, and the marts' `updated_at` becomes the publication time of the release that last wrote them.
   `changed_at` keeps its ADR-039 meaning and stays the cache-invalidation signal.
   The cutover PR proves it with a successful run that changes nothing: every freshness check stays green and no release row is written.
8. **AI (layer 8): Groq, with hard spend protection in code.**
   Each call reserves its maximum cost in a durable monthly ledger before it is made; a database constraint keeps reserved plus spent at or under $10; the call settles its real cost after.
   A reservation abandoned by a dead process is settled at its maximum until the provider's usage record for its request id shows less: it is never released by age.
   A daily cap per install, and 95% of legitimate questions within quota answered as a monitored objective.
9. **Web (layer 9): a static site on Cloudflare**, built from one bulk export after the publication gate.
   Prerendered pages carry their data and never fetch it on open.
   The signed-in web surface holds its session in an API-set cookie (D-cookie, amending ADR-040 §4).
10. **Monitoring (layer 10): an independent external checker** watches API availability, website availability and a freshness address that reports three signals with their own thresholds: the last finished pipeline run, the last approved publication, the latest parliamentary vote.

These verdicts stand on principles the challenge settled along the way:

11. **Follows stay on the device.**
    MonÉlu does not keep readers' follow lists on its servers, nor in logs or monitoring; synchronisation through the reader's own iCloud is permitted, not built.
12. **Public civic reading is anonymous and never gated**, by an account or by AI availability.
13. **Provenance.** Published parliamentary information is traceable to its official source and to the release it came from.
14. **Infrastructure is built when a measured trigger fires**, not for a hypothetical customer.

### 15. Architecture approval is not launch approval

Phase 5 ran seven gates.
Gate 1 (B3 publication on the full legislature, concurrent readers, an interrupted publication and a rollback) passed.
Gates 2 to 7 must pass before launch, each at the threshold the phase 5 record states:

| Gate | State on 2026-12-18 |
|------|---------------------|
| 2. Storage: billing average and disk peak inside §6's margins | Waits on Walid reading disk and billing figures |
| 3. D-cookie on real Supabase, Safari, Sign in with Apple, refresh races, logout | Blocked on a throwaway project, Safari automation and the domain |
| 4. Cloudflare static deployment within the file limit, with rollback | Failed: at least 54,687 files against 20,000 |
| 5. iPhone on 4G: a cold first open at p95 under 1 s, measured apart from a cached open at p95 under 300 ms | Blocked on a recording on a real iPhone |
| 6. Capacity: 13 requests a second held for three hours, with zero 5xx and zero 429 to readers, shared carrier addresses included | Failed: per-address limits refuse the 11th reader on one screen; a fixed pool of 10 answers 500 |
| 7. Budget from measured consumption: at most $30 a month on Supabase Free and $55 on Pro, with the absolute $10 AI ceiling in either case, enforced in code | Waits on the ledger in code and its kill test |

Gate 4 adds four criteria to any way back under the file limit: under 16,000 files, every vote URL shareable with a link preview, crawler traffic served from cache without using readers' rate limits, and pages that render with the API off.
The launch rehearsal with the origin off checks three cases: a prerendered page is complete with its metadata; a public API response cached before the cut is served stale, with its date, inside the permitted window; a response never cached answers "unavailable for now", never a broken page.
Private responses are never cached and never served stale.
These gates are tracked as their own issues and a launch checklist; merging implementation work does not close them.

### 16. F stays reachable, by rule

F adds immutable read models, published by the batch to R2 behind Cloudflare, that survive an outage of the API, the database, or both.
V keeps that step an addition rather than a rebuild by holding, from day one:

- one contract: published reads are the API's own response models, never a second schema;
- a release identifier on every published read;
- the read origin set by configuration in every client, never hard-coded;
- a way for a first-time client to discover a fallback origin without calling the API.

Availability, as answered on 2026-12-18 (phase 5, Q6): screens already opened stay readable offline, and civic reads survive a failure of sign-in or AI; both are launch requirements.
A screen never opened, read during a database or API outage, is desirable and deferred to F.
Until then V narrows that gap with prerendered pages served by Cloudflare and, once the public cache exists, `stale-if-error` on allowlisted public responses.

### 17. Open at the time of writing

**The edge cache trigger has fired (decided 2026-12-18).**
Two independent requirements need it: crawlers must read cached public content without using up readers' rate limits (gate 4), and public civic responses already cached must survive an origin failure (Q6).
Cloudflare on DNS only meets neither, so the proxy and the public edge cache are launch requirements, in the order §2 gives.

**Rate limits.**
The rule in force is `api/limiter.py`: a keyed request is limited per API key, times its `rate_limit_multiplier` (MON-98, ADR-029), and an anonymous request per network address; `/account/*` is limited per verified account (ADR-041 §6).
Phase 5 showed the per-address bucket refuses readers who share a carrier address, so ADR-054 changes it: anonymous public reads are absorbed by the edge cache first, and what reaches the origin is limited per client address only once that address comes from the trusted proxy, with buckets wide enough for gate 6.
The per-key multiplier stays as ADR-029 set it, for keys held by trusted servers only (§4).
Today `rate_limit_key` puts every request that carries a recognised key into that key's bucket, even at a multiplier of one, so a key shipped to every install would make all installs share one quota and exhaust it for each other.
An identifier bundled in a client is therefore never stored as an `api_keys` row the limiter recognises: requests carrying it are limited exactly as if it were absent.

**ADR-029 and the storage trigger.**
ADR-029 named the full-legislature backfill as the first spend and said not to upgrade Supabase or run the backfill until income covers it.
Phase 5's backfill rehearsal projects the billing-period average at about 436 MB, inside Free (gate 2 confirms it in production), so the backfill no longer needs a spend and ADR-054 lifts that condition on it.
Supabase Pro is bought on the storage trigger of §6, inside the $55 ceiling Walid set in phase 2, not on donation income.
The rest of ADR-029 (donations first, the manual supporter tier, grants) stands; Walid's 2026-12-15 strategy (identity, membership, ownership and entitlements kept apart, for later organisations) revisits it in its own ADR, which this record does not write.

### 18. The AI ledger in code (2026-12-19, #802)

Layer 8 is `rag/ai_ledger.py` and migration 027, and it is the only place that builds a Groq or OpenAI client: `MeteredGroq` and `MeteredOpenAI` wrap the SDKs, and `tests/unit/test_ai_ledger_lint.py` fails on any other construction, `/health`'s catalog probe excepted because it runs no model.
Chat, its classifier calls, verify, the query embeddings, the vote and agenda summaries and the RAG index build all go through them, so embeddings count against the same $10 as Groq.
`ai_spend_months` holds one row per UTC month; its CHECK constraints keep reserved plus spent at or under the month's ceiling and the ceiling itself at or under $10, in micro-dollars.
A reservation is one statement that adds the call's maximum only while it still fits, so concurrent callers are ordered by the row lock and none overshoots.
The maximum is a strict bound: byte-level BPE never yields more tokens than UTF-8 bytes, so the prompt is bounded by its serialized bytes plus the chat template's overhead, and the output by `max_tokens`, which Groq counts reasoning against.
A call without `max_tokens`, a streamed call or a model without a price in `PRICES` is refused, since nothing would bound it.
After the response the call settles the cost the provider's `usage` reports, only when that report is complete: every count present, an integer and not negative, both counts for a chat model and the prompt count for an embeddings model.
A response whose usage is missing or incomplete is charged at its maximum, because an unknown cost never counts as zero.
A request the provider refused before running it (401, 403, 404, 413, 429) settles at zero; every other failure, timeouts included, is charged at its maximum, because it may have been billed.
Each attempt is a reservation of its own: SDK retries are off, and the metered client retries 429, 5xx and connection errors itself.
A reservation whose process died stays counted at its maximum; `python -m rag.ai_ledger sweep` moves reservations older than 15 minutes, past any call's timeout, to `charged_max`, and only `reconcile`, from the provider's usage record for the call's id, lowers one.
`reconcile` holds a record to the same evidence: one without a request id or with a count missing, null, negative or not an integer is rejected and its call keeps its maximum, a call reconciles at most once under a row lock, and a CHECK constraint refuses a reconciled call without its counts.
Every request carries its ledger id as `X-Client-Request-Id`, and a settled call keeps the provider's `x-request-id`, so a usage record can name either.
When the ledger cannot be reached, the call is refused, never sent unmetered.
A refusal reaches readers as 503 with `Retry-After`, the start of the next month for the ceiling and 30 seconds for an unreachable ledger; the summary scripts stop on it instead of counting errors, and civic reads never depend on it (§12).
Refusals are counted per day and purpose in `ai_spend_refusals`, the denominator for the 95% objective.
The daily cap per install is not built yet: no install identity exists in the app or the website, and an identifier a client sends is not a credential (rule 37), so it waits on its own issue.

### Rejected

- **F, publication-first (80):** tied with V on score; its reliability costs a second publication target and a second place where a release can be half-written, for one maintainer with no on-call. It is V's named successor (§16, triggers below).
- **E, V on the existing Hetzner VPS (72):** about $5 a month cheaper, but it reopens layer 4 and makes one maintainer the operator of a server.
- **D, the 10k to 100k target (69):** about $126 a month at 10,000 readers, over the $55 ceiling, and it brings push, which rule 6 holds.
- **B, edge-first and local-first (62):** ships a dataset to the device and syncs follows to an account, against rules 26 and 28 and the "connected civic app" experience chosen on 2026-12-15.
- **A, radical simplification (59):** stays on Free without the backfill and turns the proxy on before the trusted-address fix; audit set 2's variant also pauses accounts and replaces dbt.
- **C, high-scale and modular (58):** an outbox, projector, BFFs and queues before any measured trigger, against principle 14 and layers 4 and 5.

### Consequences

- The superseded parts are marked where they stand: ADR-029's spend condition on the backfill, ADR-040 §3 and §4, ADR-042 §2, and Decisions 7 and 8 of ADR-053.
- The work after this record runs in five groups: foundations (domain, trusted client addresses, rate limits, waiting pool, `/v1` and the shared contract), reliability (cache allowlist, proxy, edge cache, external checker), publication (B3, release ids, freshness, storage check, backfill), product (iOS page store with fallback discovery, accounts, static web, local follows) and launch (AI ledger, staging rehearsals, gate evidence, Walid's go).
- Apple sign-in, SES production access and the Supabase email limit start as soon as the domain exists: they wait on outside parties, not on code.
- The launch gates have their own issues and checklist, closed only by a recorded run of each gate's test.
- Production stays as it is until each change lands through its own PR; this record changes no code.

### Would reopen this

- F becomes the choice before launch if a cold first open on 4G misses p95 1 s with the edge cache on, the origin fails the capacity rehearsal after the layer 4 fixes, or MonÉlu takes a customer whose contract needs first-time reads during an outage.
- F becomes the next step after launch if a measured outage refuses first-time readers during a parliamentary event.
- A failed gate reopens only the layer it names; layer 9 falls back to Next.js on Railway if no way under the file limit meets gate 4's criteria.
- The product strategy changes (Vision B, 2026-12-15), the reader target changes, or a phase 1 fact is shown wrong.

### Amendment, 2026-12-22 - Run stamps stay in the candidate; published readers filter on `is_listed` (#808)

**Status:** Accepted, 2026-12-22, by Walid.
It takes effect with #811 (readers) and #813 (cutover); until then production reads the stamps as before.

**The problem.**
A run stamp is a column every run rewrites on every row it sees.
Three published reads compare one row's stamp with another's, which only works while every row is restamped on every run.
Layer 7 publishes changed rows only, so after the cutover those comparisons break, and not only on a run that changes nothing:

- **Sitting roster.** `deputy_seat_status` calls a deputy sitting when their `last_listed_at` equals the table's maximum.
  One changed deputy is published with a newer stamp, becomes the maximum, and every other deputy turns `unconfirmed`: on 2026-12-22 that is 574 sitting deputies down to 1.
- **Agenda.** The cutoff is the latest successful `ingest_agenda` run, read from the ledger.
  Every item that run saw but did not change keeps an older run id, so the agenda (437 items passing the cutoff on 2026-12-22) keeps only the items that changed.
- **Bill timeline.** An acte shows when its run id is at least its dossier's.
  A changed dossier is published with the new id, its unchanged actes keep the old one, and that bill's timeline goes empty.

Comparing the stamps in the publication diff instead would make every run rewrite every row, against layer 7's changed-rows rule and the cutover's no-change criterion.

**Decision.**
What readers need is membership (has the feed withdrawn this row or not), so membership becomes data.
`deputies`, `agenda_items` and `dossier_actes` get `is_listed BOOLEAN NOT NULL DEFAULT FALSE`, an ordinary column that is compared and published like any other.
It changes only when a row enters or leaves its feed, and that is a real change, published with its release.

| Column | Compared by publication | Published readers | Read instead |
|--------|-------------------------|-------------------|--------------|
| `deputies.last_listed_at` | No | None | `deputies.is_listed` |
| `agenda_items.last_seen_run_id` | No | None | `agenda_items.is_listed`, with the cancelled states as today |
| `dossier_actes.last_seen_run_id` | No | None | `dossier_actes.is_listed` |
| `dossiers.last_seen_run_id` | No | None | Nothing: it is only the other side of the acte comparison |
| `last_seen_at` (all three feed tables) | No | None | `is_listed`, or the ledger for "when did the last dossier run finish" |
| `ingested_at` (every base table that has it) | No | The API's deputy and vote details only, never a condition | `ingestion_runs` and `releases` for freshness (layer 7) |
| `is_listed` | Yes | The three reads above | - |
| `changed_at`, `last_release_id` | No, publication sets them | As layer 7 and ADR-039 say | - |

**Who writes the flag.**
Only the ingestion script of the feed that owns it, by these rules:

- The upsert sets `is_listed` to true on every row it reads from the feed.
- Once the whole feed is written, and only if the run wrote at least one of its rows, the script sets it to false on the rows the run did not see.
  For actes, those are the unseen actes of the dossiers the run saw: a dossier the export dropped keeps its timeline, as today.
  For agenda items, those are the unseen items dated on or after the run's `--since`: an item older than that was not looked for, so not seeing it says nothing.
- A feed that fails before that point withdraws nothing, so readers keep the previous membership.
- A deputy inserted from the all-mandates export (AMO20) starts false.
- A flip of `is_listed` is a content change, so it moves `changed_at`.
  This lets a withdrawal reach the cache scope by itself, which ADR-039 lists as a blind spot; the visible-item count that covers it today goes at the cutover, not before.

**One response changes: past agenda days stay.**
Production ingests the agenda over a rolling 30-day window, so today an item also disappears once its sitting is more than 30 days old.
On 2026-12-22 that is the case of all 448 hidden items of 885; none was withdrawn by the feed.
Flipping the flag as items age would publish a release for a withdrawal that never happened, on days the feed changed nothing.
So an item that ages out keeps its flag, and `GET /agenda` for a past week goes on returning what was on the agenda instead of an empty week.
Items hidden before #811 stay hidden, since its migration fills the flag from today's rule.
The current week, the upcoming agenda and every other read return the same rows.

`mandate_end` still wins over the flag: a deputy with an end date is `departed`, one without is `sitting` when listed and `unconfirmed` when not.

**What happens to the stamps.**
A candidate is a copy of the published tables, so the columns exist on both sides, and publication still copies them with a row that changed for another reason.
There they say which run last changed the row, and no published reader may use them.
`last_seen_run_id` stays, because ingestion needs it to find the rows a run did not see.
`last_seen_at` and `last_listed_at` are dropped in a later migration, once no deployed code reads them; this replaces the "one more release" ADR-030's 2026-12-19 amendment gave `last_seen_at`.

**What `ingested_at` means.**
In the candidate, nothing changes (rule 24).
In a published row, from the cutover, it is the time the run that last changed the row wrote it, not the last time MonÉlu checked it.
`GET /deputies/{id}` and `GET /votes/{id}` keep returning it, because ADR-041 §5 lets a field go only once the minimum app version has moved past every build that reads it, and the app's generated client decodes it; #813 updates its description.
Neither client shows it, and it must not be presented as a freshness date: `GET /health/freshness` answers that, and the release id (#797) says where a row came from.

**dbt.**
The tests validate the candidate and follow the same rule.
Those that compare acte and dossier stamps filter on `is_listed`.
Those that excuse a vote newer than the latest dossier run read that run's time from the last succeeded `ingest_dossiers` step in `ingestion_run_steps`, instead of the maximum stamp.

**Rejected:**
- **Compare the stamps like any other column:** every run would publish every row, and there would be no such thing as a no-change run.
- **Keep the latest run id in a one-row published table:** the unchanged rows would still carry older ids, so the comparison would still fail.
- **Delete the rows a feed drops, through `release_deletions`:** it breaks the upsert-only rule of ADR-030 and ADR-035, loses the summaries written for a row the feed drops for a day, and publication refuses to remove a row a reader's bookmark references.
- **A flag on `dossiers`:** no reader hides a dossier the export dropped, so it would record something nobody reads.

**Would reopen this:** a feed that lists its rows across several runs rather than whole each time, since "not seen by this run" would then no longer mean "withdrawn".

---

## ADR-055 - The iOS workflow builds before it boots the Simulator, without a cache, from a committed API client, and leaves API-only PRs to the snapshot (#756)

**Status:** Accepted, 2026-12-21.

### Context

From 2026-12-18 to 2026-12-20 every `ios.yml` run was cancelled: 30 runs in a row, on six open PRs and on `master`.
Four causes compounded.

- **The runner image regressed.**
  The `xcode-27` image rolled out on 2026-12-17 (`20261216.0451.1`, which added Xcode 27.3 RC) keeps a 3-core runner at a load average above 400 for as long as an iOS Simulator is booted, and Swift compiles about ten times slower meanwhile (actions/runner-images#15553, open, reproduced by other public repositories since 2026-12-17).
  `ios.yml` booted the Simulator in its first steps, so every compile ran on an overloaded machine.
  No file under `ios/` other than documentation changed between the last green run on 2026-12-05 and the first failure.

- **The build cache had become the slowest step.**
  Its key hashes only the package manifests, which had not changed since 2026-09-30, so every job got an exact hit and `actions/cache` never saved again.
  The cache was a 1,966 MB copy of September's build folders.
  Restoring it took 4 to 5 minutes on 2026-10-01, 7 minutes on 2026-12-05 (run 47575891986), and 20 to 45 minutes on 2026-12-20 (runs 50538664417, 50545180173, 50584152333), where it hit the 45-minute job timeout before any test ran.
- **A cold build mostly compiled the code generator, several times per job.**
  `MonEluAPI` ran Swift OpenAPI Generator as a build plugin, so every build folder that depended on it compiled the generator's own toolchain (`_OpenAPIGeneratorCore`, OpenAPIKit, ArgumentParser, Yams, Algorithms, swift-collections) before it could turn the same `openapi.json` into the same Swift code.
  `ios.sh` keeps one build folder per package (#469), so `test (app)` paid it for the app and for MonEluFeatures, and `test (packages)` for MonEluAPI.
  Measured on a 10-core Mac with Xcode 27.3, a cold `MonEluAPI` build compiled for 231 CPU-seconds (48 s wall) into a 1.5 GB folder; the runner has a few slow cores.
  Run 50691497118, with the cache removed and the plugin kept, timed out at 45 minutes in all three jobs, still building.
- **API-only PRs filled the macOS queue.**
  `api/**` was in the trigger list because the app's client is generated from the API's spec, so each API PR started three `xcode-27` jobs.
  Six of the seven PRs blocked on 2026-12-19 changed only the API.
  macOS jobs share one concurrency limit across the account, so their jobs queued for one to three hours before they started.
  The concurrency group `ios-${{ github.ref }}` cancels a superseded run on the same branch only, by design: one PR's push must not cancel another PR's run.

The app reads the API's contract only through the committed snapshot `ios/Packages/MonEluAPI/Sources/MonEluAPI/openapi.json` (ADR-041 §4).
`tests/unit/test_openapi_snapshot.py` runs in `ci.yml` on every API PR and fails when the API's spec and that snapshot differ.
An API PR that changes what the app compiles against therefore has to change a file under `ios/`, and that change triggers `ios.yml`.
An API PR that leaves the snapshot alone changes nothing the app builds, and its runtime behavior against production was never tested here: `smoke` already skipped API-only PRs.

### Decision

1. **Build before booting.**
   The workflow only creates the Simulator; `ios.sh test` builds every target with `build-for-testing`, then boots the Simulator, then runs `test-without-building`, and `ios.sh build` already built before `install_app` boots it.
   `test_ios_ci_paths.py` pins that order.
   The test shards then passed in 14 and 16 minutes (run 50711421795), but `smoke` drives the booted Simulator through Maestro, whose first call to the device waited five minutes and failed.
   A separate boot step for `smoke` then timed out in its own ten minutes (run 50715158004), and `test (app)` passed in 14 minutes in one run and hit its step timeout in the next: on this image booting a new Simulator is itself what loads the runner.
   So `ensure_booted` in `ios.sh`, where every job boots, stops the Siri, Tips and speech services that the issue and `launchctl list` show crash-looping as soon as the Simulator is up, and in CI it logs the load and the busiest processes every 30 seconds while the boot runs, so a slow boot leaves evidence.
   That log showed the load reaching 100 to 150 for about five minutes while the Simulator boots (run 50724491325), and Maestro gave up on its driver after three minutes inside that window.
   So `smoke` gives Maestro's driver ten minutes to start (`MAESTRO_DRIVER_STARTUP_TIMEOUT`).
   A wait in `ensure_booted` for the load to settle was tried and dropped: in run 50734120453 the load stayed between 390 and 630 after the boot, and a 20-second sleep took minutes, as the upstream issue reports for this image.
   In CI `ensure_booted` instead turns off Spotlight indexing and the host's crash reporter and spindump before the boot, and logs the process count, the most numerous processes and the Simulator's services exiting non-zero, so the next slow run shows what multiplies.
   Every job shuts its Simulator down as soon as its long step ends, before the uploads: with it still booted the uploads took up to eight minutes and the job's own timeout then discarded its log (runs 50704643041 and 50727705700).
2. **The generated client is committed, not built by a plugin.**
   `make ios-api` (`ios/scripts/generate-api.sh`) builds Swift OpenAPI Generator 1.13.1 from `ios/Tools/OpenAPIGenerator`, a package of its own outside the app's graph, runs it on the snapshot with the existing config, strips its comment lines (ADR-050, as the website's generated types drop annotations) and writes `Packages/MonEluAPI/Sources/MonEluAPI/Generated/`.
   `MonEluAPI` no longer depends on the generator, so the app's package graph loses OpenAPIKit, ArgumentParser, Yams, Algorithms and swift-numerics, and `ios.sh` no longer needs `-skipPackagePluginValidation`.
   The same cold `MonEluAPI` build now compiles for 101 CPU-seconds (19 s wall) into 465 MB; the full `make ios-test` from an empty build folder takes 251 s on the same Mac.
3. **A Linux job keeps it honest.**
   `ios.yml`'s `client` job runs `generate-api.sh --check` in the `swift:6.1` image on `ubuntu-latest` and fails when `Generated/` differs from what the snapshot generates, so a refreshed snapshot without `make ios-api` fails CI without using a macOS runner.
4. **`ios.yml` no longer triggers on `api/**`.**
   Its paths are `ios/**`, `data/reference/**` and the workflow itself, pinned by `tests/unit/test_ios_ci_paths.py`, which also pins the drift test that makes this safe.
5. **No build cache.**
   Every Xcode job builds from scratch; `test_ios_ci_paths.py` fails if a job uses `actions/cache`.
   A refreshed cache would still move hundreds of megabytes through a download measured between 5 and 45 minutes on this image.
6. **The `changes` job goes.**
   With `api/**` out of the trigger list, every run touches the app, so `smoke` runs on every run.
7. **The shape and the timeouts stay:** two test shards and `smoke` in parallel, 45 minutes each, so a hung Simulator fails before it holds a runner for long.
   Their long step times out at 33 minutes and the Simulator is shut down after it, so the job ends on its own terms and uploads its log and artifacts; a job cut off by its own timeout keeps neither.
8. **On a PR, a failed Xcode job does not fail the run while actions/runner-images#15553 is open.**
   With every change above, each job passed inside its timeout at least once, but in seven runs (50711421795 to 50740541853) the four jobs never all passed together: once a Simulator boots, the load stays between 365 and 630 and a job passes or times out by luck.
   A private repository is reported unaffected, but its macOS minutes are paid, and no paid runner or service is an option.
   So `test` and `smoke` carry `continue-on-error` on `pull_request` events: their results still show on the PR and their logs and artifacts are still uploaded, but a job that fails does not turn the run red, and the reviewer reads it.
   This does not cover a job that reaches its own 45-minute limit: GitHub then marks the whole run cancelled (run 50766772943, where `test (app)` hung past its 33-minute step limit), so a PR's run can still end cancelled because of the runner.
   The Linux `client` job stays a hard gate, and on a push to `master` and a manual run every job fails the run as before.
   `test_ios_ci_paths.py` pins both halves.

### Consequences

- An API PR runs `ci.yml` only and does not wait on macOS runners; one that refreshes the snapshot also runs `make ios-api`, which the drift test's message and `ios/CLAUDE.md` say.
- About 650 KB of generated Swift is committed, marked `linguist-generated` so reviews collapse it; its diff shows what an API change does to the app's client.
- The measured CI timings of every run are recorded on #756 and PR #824; no run had all four jobs green before decision 8.
- While decision 8 holds, a PR that breaks the app can show a green run, and `master`'s run can fail because of the runner alone: the reviewer opens the Xcode jobs, and `make ios-test` on a Mac is the reliable check before merging an iOS change.
- #756 stays open: iOS CI does not yet finish reliably inside its timeout.
- If the snapshot drift test is ever removed or moved out of `ci.yml`, `api/**` has to come back into `ios.yml`'s paths.

### Would reopen this

actions/runner-images#15553 is fixed (booting first would again cost nothing, but building first stays harmless, and decision 8's `continue-on-error` goes), a job's build and test step goes over 30 minutes without the cache, the `xcode-27` image's cache download is measured under 2 minutes for a build folder, the generator gains a step that cannot run outside a build, or the app starts reading anything from the API that is not in the snapshot.

---

## Rules for future development sessions

1. Read this file before writing any code
2. If a prompt contradicts a decision here — flag it, don't build it
3. Kafka is not part of this project (ADR-001, ADR-005)
4. Airflow is local only (ADR-006) — do not write Railway/cloud Airflow config
5. Terraform IaC is archived, not live (ADR-004, ADR-021) — do not add terraform apply steps or resurrect infra/
6. Phase 5 alerts are deferred (ADR-002) — do not build scheduled or bulk email dispatch. Transactional authentication mail (the ADR-040 sign-in code) is explicitly permitted and does not unblock #359. Accounts v1 ships no notification-preferences UI (ADR-040 as amended by #423) - the stored preferences stay, but no form offers them until alerts exist
7. Never auto-run `POST /verify/` from intent detection (ADR-023) — detection only nudges; verification is an explicit user action
8. Quiz matching is stateless and quiz shares store only server-computed results (ADR-025) - never trust client-computed percentages; answers may be persisted only via the opt-in path in ADR-028 (see rule 11), never by default
9. Group profile pages use live SQL aggregation over existing marts and a hardcoded slug map, not a new mart or a groups table (ADR-026) - never link a group page for a NULL-party deputy
10. Dark mode covers every page, the landing page included since #612 (ADR-027 as amended) - only the desktop cinematic panels keep a fixed palette
11. Quiz share answers may be stored only when the sharer opts in (`include_answers`, default off) for friend comparison (ADR-028) — never store answers by default, never add a server-side compare endpoint, and gate any *derived* field that re-encodes them the same way (`detail`, `themes`)
12. When in doubt: check what's actually deployed before writing new code
13. Sustainability funding is donations-first via HelloAsso, with the existing `api_keys.rate_limit_multiplier` (ADR-029, MON-116/MON-98) as the paid-tier mechanism — do not build Stripe/webhook billing until a real paying commercial API customer exists
14. Agenda ingestion is séance publique only, upserted into one `agenda_items` table and never deleted (ADR-030, MON-110) - an item is visible only when it was seen in the latest ingestion run and is not cancelled; never generate a summary for a stub `objet`
15. Null `voted_at` is a tolerated upstream quirk, not an ingestion failure (ADR-031, MON-232) - the source test is `severity: warn`, `stg_votes` keeps filtering the row out, and undated votes stay invisible past staging by design
16. Snapshot tables (`verifications`, `chat_shares`, `quiz_shares`, `feedback`) are purgeable past 12 months and `api_key_usage` past 90 days, but no purge job exists yet (ADR-032, MON-225) - build it only once `/health`'s `db_size_warning` actually fires, not preemptively; do not add a `DELETE` job to these tables without linking back to this ADR
17. The local Airflow/MinIO stack is archived, not live (ADR-033, MON-239) - do not resurrect `ingestion/dags/`, `quality/`, or the Makefile Airflow/MinIO targets without a new ADR; ADR-006 and ADR-011 still describe the design a promoted-to-production Airflow would use
18. Group-majority position is one formula everywhere: plurality with an alphabetical tiebreak, defined in `int_party_vote_majority` and replicated exactly by `groups.py`'s `_majority_position` (ADR-034, MON-24, MON-228) - never invent a different tiebreak; quiz's skip-ties behavior in `compute_group_alignment` is a documented, deliberate exception, not a bug to "fix" into matching
19. Bill timeline pages are built on the dossier acte parcours from `Dossiers_Legislatifs`, not on votes grouped by `dossier_id` (ADR-035, MON-105/MON-242) - the AN only began tagging scrutins with a dossier in March 2026, so a scrutin-only timeline misses the first four fifths of most bills; never fuzzy-match scrutin titles to bills, never publish a page for a dossier with no scrutins, and never list amendment scrutins inline by default
20. The share-snapshot pages `/chat/s/*`, `/verifier/v/*` and `/quiz/s/*` are `noindex`, not merely absent from the sitemap (ADR-036, MON-264) - never add them to `sitemap.ts`, never drop the `robots: { index: false }` from their `generateMetadata` (including its early-return path), and never add `ClaimReview`/`QAPage` or other rich-result markup to them; MON-263 is closed as won't-do under this ADR, and the trigger to reopen is a real moderation operator, not share volume
21. The RAG index has exactly one build mode - a full rebuild into `document_chunks_staging`, swapped in at the end, copying unchanged vectors from a live index tagged with the current model (ADR-037 and its #757 amendment, MON-233/MON-256) - never reintroduce `--since` or any path that writes to the live `document_chunks`; a build that does not complete the swap must drop the staging table on every exit path, and `/health`'s `rag_staging_chunks` must stay informational rather than feeding `status`
22. gpt-oss keeps the prompts written for Llama, and `keyword_score` is a smoke test rather than a quality score (ADR-038, #386/#351) - the 2026-09-13 sweep found no regression (routing 0.824 to 1.000, retrieval similarity 0.642), so do not retune prompts or fixtures on the strength of an eval average; read the per-question breakdown first, and populate the dbt marts before running the eval or the router suite will misroute `party_alignment` and look like a model fault
23. Cache invalidation is scoped, and over-purges on doubt (ADR-039, #353) - `/api/revalidate` with no body is the full purge and must stay the fallback for anything unrecognised; never make a workflow send `{}` or `{"families":[]}` when it failed to build a scope, and never attach the `health` tag to a family other than `votes` (the root layout reads `/health`, so it purges the whole site)
24. `ingested_at` and `changed_at` mean different things and must not be merged (ADR-039, #353, migration 011) - `ingested_at` is "the last run that wrote this row" and is dbt's `loaded_at_field`, the cron-death detector and the marts' `updated_at`; `changed_at` is "the last run that wrote something different" and is what the cache-invalidation scope reads. Never guard an upsert's `DO UPDATE` with a `WHERE` that skips unchanged rows, and never make `ingested_at` conditional: either one silently turns the daily ingestion job red about a week into a recess. With B3 (ADR-054 §7) this holds inside the candidate; published rows change only when their data does, so the cutover itself moves run freshness to `ingestion_runs`, publication freshness to `releases` and the marts' `updated_at` to the release time, and proves it with a no-change run that stays green - never ship changed-row publication before that move
25. Accounts are Supabase Auth with email codes and Sign in with Apple, and a restricted DB role (ADR-040, #411/#365, as amended by ADR-054) - never store a password or add another social sign-in without amending that ADR, never let page scripts read the access token (the static website's session is the API-set `__Host-` HttpOnly cookie of ADR-054 §9, with Origin and CSRF checks; FastAPI verifies the JWT itself rather than trusting an asserted user id), never use the owner connection or a session-scoped `SET` on an account route (PgBouncer transaction pooling leaks it to the next caller - `SET LOCAL` inside an explicit transaction is the only safe form), and never put a public read behind sign-in: reading deputies, votes and every other public surface stays anonymous permanently
26. The iPhone app is SwiftUI in `ios/`, and the API is its source of truth (ADR-041, #429) - never put business logic in the app that the API already computes, never rename, retype or remove an API field, route or operationId the app reads without ADR-041 §5's add-first sequence and a raised minimum version in `GET /app/config`, never ship a public App Store build that talks to a Railway hostname, and keep `railway.json`'s `!/ios/**` watch pattern and `deploy.yml`'s `ios/**` ignore so iOS-only commits never redeploy the API or re-run dbt against production
27. Native clients keep the Supabase session in the Keychain and call FastAPI with the bearer token directly (ADR-041 §6, amending ADR-040 §4) - the browser rule in rule 25 is unchanged; `/account/*` is rate-limited per verified account, never per IP, and CORS stays `allow_credentials=False` for public reads; only the website's session and account routes accept credentialed requests, from exact approved origins (ADR-054 §4)
28. The app's Accueil feed and weekly recap are computed by the API (`GET /feed`, `GET /feed/week`) from scrutins, positions and agenda items only (ADR-042, #560) - follows stay on the phone and travel as `deputies`/`theme` query parameters (`deputy_id` kept for installed builds; at most 10 deputies, all equal, recap never summed across them - ADR-042 amendment, #582), never in the account tables; the noise rule (full cards for `ensemble`/`motion`, others only within 20 votes, the rest rolled up) lives in the router, not the app; never add a card that needs data MonÉlu does not ingest (amendment authors, interventions), and never add likes, reactions, streaks or notifications to it
29. An amendment summary comes from `vote_amendments` or does not exist (ADR-043, #630) - never send an amendment title to the model as its source, never pick a candidate when a vote matches more than one amendment, and never remove a `rejection_reason()` guard to raise the yield
30. An article summary comes from `vote_articles` or does not exist (ADR-044, #642) - never send an article title to the model as its source, and never fall back to an older reading when the newest examined text shows the article deleted
31. A whole-text vote summary comes from `vote_bills` or does not exist, and a motion's sentence comes from `MOTION_SENTENCES` (ADR-046, #645) - never send any vote title to the model to write a summary; a title may only give a theme
32. A voter's circonscription comes from `POST /circonscriptions/locate` over the bundled boundary file (ADR-047) - never add a country-to-seat table for the seats abroad that is not taken from tableau n° 1 ter, never send the address to MonÉlu (the device geocodes it), never put coordinates in a URL, never store or log them, and never pick one seat when a point is within the boundary tolerance of another
33. A vote summary's lifecycle is `votes.summary_state` (ADR-048, #681) - never infer it again from `summary_plain`/`summary_basis` or the source tables, never write a transition from a script that does not own it, never let a run re-queue a rejected summary (only `--retry-rejected` does), and never give `summary_basis` a value that is not the kind of a published summary
34. The 2027 tab is a record, never a recommendation (ADR-049, #718) - it shows what the Assemblée voted from `GET /election/2027`, invents no election date (`APP_ELECTION_2027_FIRST_ROUND` sets it), takes group majorities from the one formula of ADR-034, and never names a candidate or a programme
35. Code carries no comments (ADR-050, #727) - a decision goes to this file, an excuse becomes an issue, a tautology is deleted; directives and docstrings are not comments; never raise an allowance in `comment-baseline.json`, and lower it in the change that deletes comments (`python scripts/comments.py update`)
36. The API image is `Dockerfile` (ADR-052) - a file the API reads at runtime must be copied there and allowed in `.dockerignore`, the start command stays in `/bin/sh -c` and equal to `CMD`, and never add a cache mount or a source `COPY` before the dependency install
37. The target architecture is V (ADR-054) - build toward its ten layer verdicts, keep F reachable (published reads are the API's own response models, every published read carries a release id, the read origin is configuration, a first-time client can find a fallback without the API), never treat merged implementation work as launch approval (launch waits on ADR-054 §15's gates), and never turn on the Cloudflare proxy or edge cache before trusted client-address handling and the public cache allowlist (ADR-054 §2); an identifier shipped in the site or the app is public, labels traffic only and never selects a rate-limit bucket or a `rate_limit_multiplier`
38. B3 publication is the only way data reaches readers (ADR-054 §7) - ingestion writes to the candidate only, publication writes changed rows only in one transaction with its release row, every removal goes to `release_deletions`, release membership is never inferred from `changed_at`, and one request reads one snapshot; run stamps (`last_listed_at`, `last_seen_at`, `last_seen_run_id`, `ingested_at`) are never compared by publication, and from #811 no published reader may filter on one: membership of a feed is `is_listed` (ADR-054's 2026-12-22 amendment, #808)
39. The AI ledger is the $10 ceiling (ADR-054 §8) - reserve before every model call, never release an abandoned reservation by age (settle it at its maximum until the provider's usage record shows less), and never call a model on a path that bypasses the ledger
