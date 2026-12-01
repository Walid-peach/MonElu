# CLAUDE.md

This file provides guidance to Claude Code when working with code in this repository.

> **Before writing any code, read [`docs/decisions.md`](docs/decisions.md).**
> It documents every real architectural decision made during the build.
> If anything here contradicts that file, the ADRs take precedence.
>
> [`VISION.md`](VISION.md) says what MonÉlu is for and what it refuses to become.
> Check a new feature or backlog item against it before proposing or building it.

## Issue workflow

GitHub Issues in `Walid-peach/MonElu` is the active backlog. Use `/solve-issue`,
`/top-issues`, `/plan-epic`, and `/diagnose`.
Use `/po-agent sync` explicitly to reconcile GitHub issues after merge, `/po-agent detect`
for read-only matching, or `/po-agent fill` to draft and create backlog items.
Read the [shared backlog conventions](.claude/skills/solve-issue/references/github-issues.md)
before selecting or updating issues. Linear links are historical references, not a writable tracker.
A PR that adds or changes anything a user sees (`frontend/` or `ios/`) embeds screenshots of each changed state in light and dark mode: publish them with `scripts/pr-screenshots.sh <pr-number> <image>...`, which pushes them to the orphan `pr-screenshots` branch and prints Markdown pinned to that commit (the Screenshots section of the `pr-create` skill).

The four shared workflow skills and their `solve-issue/references/` resources are mirrored
between `.agents/skills/` and `.claude/skills/`; update both when changing common behavior.
The `ios-run` skill (run the iPhone app through a Maestro flow and save screenshots, #450) is mirrored the same way.
So is the `ios-device` skill (install `master` on the user's own iPhone with `make ios-device`, keeping the installed app's data).
So is the `delete-comment` skill (clear one area's comments under ADR-050 and lower the comment ratchet).
Preserve Claude-specific presentation instructions in `plan-epic`.

## Project Overview

**MonÉlu** is a civic transparency platform exposing the complete voting record of every deputy in the French Assemblée Nationale (17th legislature, since 2024-07-07). The tagline is "Every vote. Every deputy. In plain French."

This is a production application — not a data engineering exercise. The API, landing page, RAG search, dbt transform layer, and CI/CD pipelines are all live.

Production API: https://monelu-production.up.railway.app

### Phases

| Phase | Status | Scope |
|-------|--------|-------|
| Phase 1 | Live | Ingestion pipeline, REST API, deputy profiles, vote records, scorecards |
| Phase 2 | Live | Semantic search — RAG over the legislative corpus (pgvector + Groq) |
| Phase 3 | Live | Automated refresh — GitHub Actions cron ingestion + RAG re-index (daily, weekdays) |
| Phase 4 | Live | dbt transform layer — staging → intermediate → marts; lineage docs on GitHub Pages |
| Phase 5 | Deferred | AWS infrastructure — Terraform IaC was written and validate-passing but modeled an Airflow+Spark architecture never built, with no compute for the actual FastAPI app; archived to `archive/infra-aws/` (MON-46). Managed services (Railway + Supabase) cover current load; a real AWS migration would start fresh with a state backend and an App Runner/ECS module. |
| Phase 6 | Live | CI/CD — PR gates (ruff, pytest, dbt test bot), deploy workflow |
| Phase 7 | In progress | Native iPhone app in SwiftUI under `ios/`, built by agents; Android stays on the web/PWA until a measured trigger (ADR-041, epic #429). Phase 0 (#430) is done; Phase 1 (#431) builds the skeleton, harness and TestFlight pipeline. Rules for agents: [`ios/CLAUDE.md`](ios/CLAUDE.md) |

---

## Production Stack

| Layer | Technology | Notes |
|-------|-----------|-------|
| API hosting | Railway | Builds `Dockerfile` (ADR-052); auto-deploys on push to `master` except commits confined to `ios/` (`watchPatterns`, ADR-041); `migrate.py` runs as start hook |
| Database | Supabase (PostgreSQL 15 + pgvector) | Managed; free tier limits prod data to votes from 2025-07-01 onward |
| Local database | Docker — Postgres 15 + pgAdmin 8 | Full legislature from 2024-07-07 |
| API framework | FastAPI + uvicorn | Direct psycopg2, no ORM |
| Transform layer | dbt (staging → intermediate → marts) | Runs against prod Supabase on merge to `master` |
| RAG embeddings | OpenAI `text-embedding-3-small` | 1 536 dimensions, ~$0.006 per full re-index |
| RAG inference | Groq `openai/gpt-oss-120b` | temperature=0.2; free tier. Routing/claim detection use `openai/gpt-oss-20b`. Both are reasoning models - reasoning tokens count against `max_tokens` |
| Vector index | Exact cosine scan via pgvector (`<=>`) | ANN index dropped at ~3.7k chunks (migration 003) — exact scan is ms-fast with perfect recall |
| CI/CD | GitHub Actions (7 workflows) | See Workflows section |
| Error tracking | Sentry (API + frontend) | Opt-in via `SENTRY_DSN`/`NEXT_PUBLIC_SENTRY_DSN` — no-ops when unset. See `docs/monitoring.md` |
| Experiment tracking | MLflow (local) | router suite + retrieval suite eval (17 questions total) · needs the dbt marts populated (ADR-038) |
| IaC | Terraform ~> 5.0 (AWS, archived) | `archive/infra-aws/` — not applied, kept as reference |

---

## Common Commands

```bash
# Local infrastructure
make start          # Start Postgres + pgAdmin via Docker
make stop           # Stop Docker services
make psql           # Open psql shell inside container

# Database
make migrate        # Apply schema (001_init.sql) and verify pgvector
make check-db       # Print table sizes and row counts

# Data ingestion
make ingest         # Full local ingestion: deputies → votes → positions
make fix-deputies   # Resolve party names and department codes
make ingest-prod    # Production ingestion (last 3 months)

# API
make api            # Start dev server with hot-reload at http://localhost:8000

# RAG pipeline (Phase 2)
make rag-index      # Full rebuild via the staging swap; re-embeds only changed text (ADR-037)
make rag-stats      # Print chunk counts by type
make rag-clear      # Truncate document_chunks only
make rag-test       # Run 3 test questions through the full RAG chain
make rag-eval       # Run MLflow k=3 vs k=5 evaluation
make mlflow-ui      # Open MLflow UI at http://localhost:5001

# iPhone app (ADR-041) - the only build entry points for ios/, see ios/CLAUDE.md
make ios-generate   # Generate the Xcode workspace from ios/Project.swift (Tuist, pinned via mise)
make ios-build      # Build the app for the iOS Simulator
make ios-test       # App tests + every package's Swift Testing tests on the Simulator (PKG="MonEluCore app" for only some)
make ios-run        # Build, install and launch in the Simulator
make ios-flow FLOW=tabs  # Run a Maestro flow in light and dark; screenshots in ios/build/screenshots/<flow>/ (ios-run skill)
make ios-smoke      # The smoke flows ios.yml runs: tabs, link routing, votes, deputies
make ios-store      # App Store screenshots on an iPhone 18 Pro Max, clean status bar (ios/CLAUDE.md)
make ios-device     # Sign, build, install and launch on the plugged-in iPhone (Apple ID in Xcode; ios/CLAUDE.md)

# Linting
ruff check .        # Lint
ruff format .       # Format
pre-commit run --all-files  # Run all hooks
python3 scripts/comments.py check   # Comment ratchet (ADR-050); `update` after deleting comments
```

---

## Architecture

### Actual Production Data Flow

```
Assemblée Nationale Open Data (ZIPs)
  → scripts/ingest_*.py          fetch · parse · upsert (ON CONFLICT DO UPDATE)
  → Supabase PostgreSQL          deputies · votes · vote_positions · document_chunks
  → dbt (GitHub Actions)         staging → intermediate → analytics_marts
  → api/routers/                 direct psycopg2, RealDictCursor, parameterized SQL
  → Railway (FastAPI)            JSON responses · POST /search (RAG)
  → Next.js (frontend/)          Cinematic landing page · live stats · RAG search UI
```

### GitHub Actions Workflows

| Workflow | Trigger | What it does |
|----------|---------|--------------|
| `ci.yml` | Every PR to `master`, except PRs confined to `ios/` other than the OpenAPI snapshot (ordered `paths`, #449) | ruff lint + pytest (unit) + dbt compile + dbt test + frontend lint/typecheck/jest/build + Playwright smoke tier (MON-241: no-horizontal-overflow and nav-visibility checks on `/`, `/deputes`, `/deputes/[id]`, `/votes`, `/votes/[id]`, `/chat`, `/quiz` at 390px/1280px, light/dark, against a `next build`, plus canonical-link and 404-status checks on `desktop-light` only - MON-269, MON-275, and a single-`h1`/server-rendered-summary check on `/` at both viewports - MON-270); posts dbt results as PR comment. `api-image` builds `Dockerfile` with the GitHub Actions layer cache (`type=gha`), starts it against a Postgres service and checks `/health` and the boundary file (ADR-052) |
| `ios.yml` | PRs and pushes to `master` touching `ios/**`, `api/**` or `data/reference/**` (#449, #469) | Parallel jobs on pinned Xcode 27.0 with an iPhone 18 Pro / iOS 27.0 Simulator (the snapshots render only there). `test`, a two-shard matrix: `app` (the design-token and path tests, then the app and MonEluFeatures) and `packages` (the other packages), each `make ios-test PKG=...`; uploads snapshot diffs and `.xcresult` per shard on failure. `smoke`, in parallel: the Maestro flows (`make ios-smoke`), light mode only on PRs (the snapshots cover dark there) and both appearances after a merge, skipped when a change does not touch `ios/` or `data/reference/` (smoke hits the production API, so it cannot test an API-only PR); uploads `smoke-screenshots` on every run and Maestro's output on failure. `changes` decides that. Every Xcode job restores the build cache and only `test (app)` saves it (without it every package compiled its dependencies from scratch and one test job took up to 37 minutes). `tests/unit/test_ios_ci_paths.py` pins all of it |
| `deploy.yml` | Merge to `master`, except iOS-only merges (`paths-ignore: ios/**`, ADR-041) | dbt deps → run → test against prod Supabase |
| `ingest_prod.yml` | Daily 06:00 UTC, weekdays | Ingest new votes + deputies + rebuild RAG index, then `dbt run` → operational tail. Every step after `dbt run` is `continue-on-error` + `!cancelled()`, and a final **data-quality gate** re-fails the job on `dbt snapshot`/`dbt test`/`dbt source freshness`/quiz-validation outcomes (MON-250) plus a failed cache revalidation (GH #352 — with every ISR interval a one-day fallback, a missed purge is a day of stale pages, and the `curl` retries first). The revalidation `curl` POSTs the run's **cache scope** (GH #353, ADR-039): the data families and the individual scrutins/deputies this run actually changed, so a no-op run purges nothing — a failing assertion must never skip cache revalidation or the monitoring probes. The DB-size probe is deliberately outside the gate. |
| `summarize_backfill.yml` | Daily 07:00 UTC | Retries vote summaries (`summary_state = 'queued'`, ADR-048) independent of `ingest_prod.yml`'s `--since` window - the actual retry backstop (MON-221). `check_summary_yield()` exits 1 when the run attempted work and generated nothing (GH #384 - six green runs against an expired Groq key), or when a vote reaches `MAX_SUMMARY_ATTEMPTS` failed calls (#681); a partial failure stays green and retries tomorrow. The job summary ends with the count of votes per `summary_state`. Its revalidation is scoped to the `summaries` family plus the vote ids it wrote (GH #353) - never the `votes` family, which carries the `health` tag the root layout reads. The `Run summarizer` step captures that exit code (`|| status=$?`) and re-raises it only after writing `generated`/`errors` to `$GITHUB_OUTPUT` - `shell: bash` runs with `-eo pipefail`, so letting the pipeline fail on its own would abort the step before the counts are parsed and the job summary would report 0/0 on exactly the runs that need them. |
| `dbt_docs.yml` | Push to `master` touching `transform/` | Generate + deploy lineage docs to GitHub Pages |
| `llm_contract.yml` | Weekly Mon 08:00 UTC + on changes to the LLM call sites | Runs `tests/live` against the real Groq API: asserts the configured models still exist and still satisfy the call shapes (tool call, JSON mode, token budgets). The PR gate mocks Groq and `/health` never calls it, so this is the only check that catches an upstream model decommission - the 2026-09 outage was invisible to both. Deliberately off the PR gate: a third-party outage must not block merges. |

### Key Layers

**`api/`** — FastAPI application
- `main.py`: App factory, CORS (GET + POST — POST is needed for `/search`; an empty `CORS_ORIGINS` blocks all cross-origin requests and logs a startup warning), slowapi rate limiting (30 req/min global, 10 req/min on scorecard and search), global exception handler. `/health` returns DB status, record counts, last ingestion timestamp, and dbt mart row counts, plus `rag_staging_chunks` - null unless the RAG index's staging table exists, which outside a running rebuild means a killed build left a second copy of the vectors behind (MON-256). The landing page is now the Next.js frontend (`frontend/`), not a FastAPI-served HTML page.
- `routers/deputies.py`, `routers/votes.py`, `routers/search.py`, `routers/verify.py`, `routers/departments.py`, `routers/groups.py`, `routers/quiz.py`, `routers/agenda.py`, `routers/lois.py`: All DB queries — direct SQL, no ORM. `quiz.py` is the vote-matching quiz surface (MON-109, ADR-025): `GET /quiz/questions` serves the curated repo-file question set (`api/quiz_data.py`) enriched at request time with each question's live vote tallies from the `votes` table (`votes_for`, `votes_against`, `abstentions`, `result`, `vote_date` — MON-180; the question *content* still never comes from the DB), `POST /quiz/match` is a stateless agreement computation (nothing persisted or logged) that accepts an optional `focus_deputy_id` (MON-183 — the `/quiz?deputy=<id>` personalized entry from a deputy's profile page): when set, the response carries a `focus` field with that deputy's match, returned even below the ranking threshold (422 if the deputy is unknown; not persisted in shares), and `POST /quiz/share` / `GET /quiz/share/{id}` store and serve immutable result snapshots (recomputed server-side from the submitted answers — client percentages are never trusted) behind `/quiz/s/<id>` share URLs. `POST /quiz/share` also takes an opt-in `include_answers` flag, default off (MON-184, ADR-028): when set, the submitted answers are added into the stored snapshot so a later visitor can run a friend comparison — computed entirely client-side in `QuizClient.tsx` against `/quiz?compare=<share_id>`, no `/quiz/compare` endpoint. The same flag gates the `themes` field (MON-203) — the themes answered pour/contre, feeding the poster share card (`frontend/src/app/quiz/QuizResultCard.tsx`, rendered as the hero of both `/quiz/s/[id]` and the live results screen). With one curated question per theme, that summary re-encodes the answers, so it is stripped from the stored snapshot without the opt-in; `POST /quiz/match` always returns it. `verify.py` is the fact-check surface (MON-126, ADR-022): `POST /verify/` runs the verification chain and stores an immutable verdict snapshot; `GET /verify/{id}` serves stored verdicts with no LLM call. `search.py` also carries the chat share surface (MON-66, ADR-024): `POST /search/share` persists a chat answer already returned by `POST /search/` (question, answer, sources, confidence) as an immutable snapshot; `GET /search/share/{id}` serves it with no LLM call, at share URL `/chat/s/<id>`. `departments.py` (MON-107) serves `GET /departments/{code}` — current deputies of a department with scorecard highlights, aggregates, and recent split votes; the code↔name map lives in `api/departments_data.py` (imported by `scripts/ingest_deputies.py` to expand the code at insert time, and by `scripts/update_party.py` for its defensive backfill of any row still holding a raw code — MON-219; frontend copy in `frontend/src/lib/departments.ts`). `groups.py` (MON-150, ADR-026) serves `GET /groups` (every group with its current seat count, largest first, for the app's Explorer, #488) and `GET /groups/{slug}` — a parliamentary group's current members with presence/dissident highlights, average participation and dissidence, most-dissident members, and votes ranked by how divided the group was, plus its most recent scrutins; no new dbt mart — aggregates live over `mart_deputy_scorecard`/`mart_party_alignment` and raw `vote_positions`. The slug↔party label map lives in `api/groups_data.py` (12 canonical labels enforced by `scripts/backfill_party_labels.py`), with `CANONICAL_SHORT_LABELS`, the one label→abbreviation map: `GET /groups` derives each group's `party_short` from it rather than from `deputies`, and `update_party.py` rewrites every row's `party_short` from it and exits 1 (`check_deputy_labels`) when a row still holds a raw organe uid (`PO…`) or a bare département code (#517). Rendered by the frontend at `/groupes/[slug]` (`frontend/src/app/groupes/[slug]/page.tsx`, MON-151), with the mirrored slug map in `frontend/src/lib/groups.ts`; the route is included in `frontend/src/app/sitemap.ts` (MON-153). `agenda.py` (MON-212, ADR-030) serves `GET /agenda` — upcoming séance publique items over the raw `agenda_items` table (no dbt mart), grouped by sitting day within a `from`/`to` window (default: current ISO week, max span 90 days); an item is visible only when its `last_seen_at` matches the table's most recent ingestion run and neither its réunion nor its own state is `Annulé`/`Supprimé`, and it carries a `vote_id`/`result` once a scrutin exists for its dossier, falling back to the official AN dossier URL (the same construction MON-89 uses on vote cards) otherwise. That visibility condition is defined once, in `api/agenda_visibility.py`, which the summary generator and `visible_agenda_count()` import too; it holds only while `ingest_agenda.py` writes a run in one transaction, which `tests/unit/test_ingest_transactions.py` pins (#684).
- **`lois.py` is the bill page read, and a scrutin binds only to an AN séance acte** (#369, ADR-035). `GET /lois/{dossier_uid}` returns the `dossier_actes` parcours flat in `ordinal` order as the primary array, with each headline scrutin (`scrutin_kind` not `amendement`/`article`) on the acte it falls under and per-acte `amendement_count`/`article_count`; amendment votes are never inlined and are listed only by `GET /lois/{dossier_uid}/amendements`. `bind_scrutin()` picks the latest *dated AN séance or decision acte* (`AN*-DEBATS-SEANCE|DEC`, `CMP-DEBATS-AN-SEANCE|DEC`) on or before the vote, last in `ordinal` on a tie - never "the latest acte by date", because actes are not date-ordered across readings and on a navette day a Sénat deposit shares the AN decision's date and sits after it in the tree. Over the L17 export every tagged scrutin binds to an acte of its own date. A dossier with `has_scrutins` false, and a `votes.dossier_id` with no `dossiers` row (the four L16 refs), is a 404, never an empty page. `SCRUTIN_COVERAGE_START` (2026-03-26, the first systematically tagged scrutin) is returned with `parcours_predates_coverage` so the page can say its early stages carry no vote. `DOSSIER_STATUSES` mirrors `scripts/ingest_dossiers.STATUS_VALUES`, pinned by `tests/unit/test_lois_router.py`. `GET /votes/{vote_id}` embeds a `dossier` block built by the same module (`lois_url` null when there is no page).
- **Every route must carry a `summary=` on its decorator and a docstring on its handler** (MON-260). `/openapi.json` is the spec ChatGPT Actions, MCP bridges and generated clients read, so the docstring is the agent-facing manual for that endpoint: what it returns, in what units, and the domain caveat that applies (the `nonVotant`/`abstention` distinction, what `presence_rate` really counts, the 2025-07-01 data horizon, the 2000 `offset` ceiling). `tests/unit/test_readme_endpoints.py` fails the build on a route with an empty or trivially short description. Each operationId is the handler name in camelCase (`_operation_id` in `main.py`, ADR-041 §5): generated clients - the iOS app included - call operations by that name, so a handler name must be unique across routers and renaming one is an API change; `tests/unit/test_operation_ids.py` pins both. The app-level preamble and the per-tag descriptions live in `API_DESCRIPTION` / `OPENAPI_TAGS` in `main.py`; response-model examples live in `schemas.py` (read that module's docstring first - a `None` in an example is silently dropped, and examples are not safely inherited).
- **Account routes verify the token and use the restricted pool** (#413, ADR-040). `account_auth.py` verifies the Supabase access token itself - ES256/RS256 only, pinned, against `<SUPABASE_URL>/auth/v1/.well-known/jwks.json`, checking signature, expiry, audience `authenticated` and issuer; the legacy HS256 shared secret is deliberately unsupported, so the API holds no token-minting secret. It is unrelated to `auth.py` (public API keys). `require_verified_user` gives the token's `sub`; `require_account` also resolves the MonÉlu profile id and answers 401 when there is none (a deleted account's still-unexpired token must stop working, #414). An unreachable or misconfigured JWKS (no usable asymmetric key, which is what a project still on the legacy secret publishes) or an unreachable account pool is 503, never 401, so the Next layer does not sign everyone out over a blip. Account handlers read through `db.account_transaction(profile_id)`: the second pool, connecting as `monelu_app_user` via `ACCOUNT_DATABASE_URL`, opening every transaction with `SET LOCAL app.user_id` (the **profile** id the migration 013 policies key on, not `sub`). That pool is created lazily on the first account request so a NOLOGIN role cannot block startup, and its `minconn` must stay >= 1: psycopg2 closes every returned connection beyond `minconn`, so 0 means a fresh Supabase connection per request. `resolve_profile_id()` is the one deliberate owner-connection read on an account path (it runs before the GUC is known). Account routes carry no IP rate limit - requests arrive from the Next server's IPs or from phones behind carrier NAT - so `require_verified_user` counts every *verified* request against a 120/min allowance per token subject instead (`ACCOUNT_RATE_LIMIT`, ADR-041 §6); a rejected token counts against nothing, and `tests/conftest.py` resets the buckets between tests. Never log a token or a claim; failures log the exception class only. `tests/integration/test_account_transaction.py` proves the GUC is gone on the same backend after commit and after rollback.
- **Every account statement names its owner explicitly, in one spelling** (#414). `api/routers/account.py` keeps its SQL in module-level `SQL_*` constants, and each one that reads, changes or removes account rows filters on `profile_id = %(profile_id)s` (`id = %(profile_id)s` on `profiles`) even though RLS would scope it anyway. `tests/integration/test_account_endpoints.py` runs every cross-user test twice, the second time with that clause rewritten to `(TRUE OR …)` in every constant, so the only remaining barrier is RLS - a filter written any other way escapes that proof, and `tests/unit/test_account_endpoints.py` fails on a statement without it. `POST /account/me` creates the profile row for an already-verified Supabase identity (not sign-up). `DELETE /account/me` is one `DELETE` on `profiles` that cascades to every child table; the Supabase Auth user (the email) is outside these tables and is not removed by the API. Notification preferences are stored and returned only - nothing in the API sends or enqueues a message.
- `routers/app_config.py` serves `GET /app/config` for the iOS app (ADR-041 §5): minimum supported app version, remote feature switches for the Groq-backed `chat` and `verify`, the data horizon, the caveat texts and `site_url` (the website origin from `frontend_base_url()`, the base of the app's share links, #489), all in `api/app_config_data.py` with env overrides (`APP_MIN_IOS_VERSION`, `APP_FEATURE_CHAT`, `APP_FEATURE_VERIFY`). Its caveats are the same texts as `CAVEATS` in `frontend/src/lib/llms.ts`, and `tests/unit/test_app_config.py` fails when the two lists differ.
- `routers/install_events.py` serves `POST /install-events` (#598): one of nine fixed install-flow event names, with a coarse `platform` (`android`/`ios`/`other`, worked out in the browser), adds one to a `(Paris day, event, platform)` row in `install_event_counts`, and nothing about the caller is stored; there is no read endpoint. `INSTALL_EVENTS`/`PLATFORMS` there, the migration 014 CHECKs and `frontend/src/lib/installEvents.ts` must list the same values (`tests/unit/test_install_events.py`). The frontend sends them fire-and-forget (`keepalive`, errors swallowed), with `standalone_visit` and `install_prompt_available` once per session from `InstallEventsReporter` in the root layout.
- `routers/election.py` serves `GET /election/2027` for the iPhone app's 2027 tab (#718, ADR-049): the legislature's figures (public scrutins, whole-text scrutins adopted - not a count of laws - censure motions, median presence), the five `ensemble`/`motion` scrutins with the smallest pour/contre margin, and a grid of each group's majority position on them, which uses ADR-034's one formula via `groups._majority_position` and is null only when a group expressed nothing. `GET /app/config` carries the matching `election` block: `APP_ELECTION_2027_FIRST_ROUND` (ISO date, unset until a decree fixes it) derives the second round and the registration deadline; nothing is invented while it is unset.
- `routers/feed.py` serves `GET /feed`, the iPhone app's Accueil feed (#562, ADR-042): ready-to-show `scrutin`/`agenda`/`rollup` items for `tab=pour_vous|assemblee`, one ISO week in Europe/Paris. Follows arrive as repeated `deputies` ids (the older single `deputy_id` still accepted and merged first, at most `MAX_FOLLOWED_DEPUTIES` = 10, ADR-042 amendment #582) and repeated `theme` slugs and are never stored; an unknown deputy anywhere in the set is 404, an unknown theme or an over-cap set 422. Each scrutin card lists every followed deputy's position in `positions`, each deputy gets their own `rollup`, and `/feed/week` reports one `deputies` entry per deputy, never summed; `deputy_position`/`deputy` keep the first deputy's for installed builds. The noise rule (`ensemble`/`motion` always carded, other kinds only within `CLOSE_MARGIN` = 20 votes, each deputy's remaining votes counted in their own `rollup`), the deduplication and the week's `closest` scrutin are pure functions in the router, so the app never filters or merges; a week with no scrutin sets `no_sitting` and falls back to the last week that sat. `latest_by_theme` gives each requested theme's newest `ensemble`/`motion` in the week shown, which the app compares with the last one that theme's filter showed to light its circle (#573). It reads raw `votes`/`vote_positions`/`agenda_items`, no mart. `GET /feed/week` (#563) is the recap card over the same week (`_sitting_week` is shared, so the card and the feed always describe one week): scrutin, law and motion counts, and the deputy's `cast`/`pour`/`contre`/`abstention` with `non_votant` kept out of both `cast` and `abstention`.
- `routers/circonscriptions.py` serves `POST /circonscriptions/locate` and `GET /circonscriptions/abroad` (ADR-047, #662): the client geocodes the address itself and sends only `{lat, lon}`, matched in memory against `data/geo/circonscriptions.geojson` (loaded on first use); a point within `BOUNDARY_TOLERANCE_M` (50 m, measured in #661) of a second seat gets every such seat and `uncertain: true`. The point is never stored, logged or put in a URL, and no request body reaches Sentry (next bullet).
- **What a visitor sends never reaches a log or Sentry** (#716, `docs/app-store/app-privacy.md`). `sentry_sdk.init` in `main.py` reads no request body (`max_request_body_size="never"`) and no frame locals, and `_drop_private_request_data` strips the body, query string and cookies from every event and trace, so Sentry sees the method and path only. `_DropQueryString` keeps query strings (the followed ids on `/feed`) out of uvicorn's access log. A handler logs an error without the question, claim or answers that caused it. The iPhone privacy manifest and `/confidentialite` both rely on this; `tests/unit/test_private_request_data.py` pins it.
- `cache_headers.py` adds `Cache-Control: public, max-age=300` to successful public `GET` responses (ADR-041 §5), so a CDN and the app's URLCache can absorb app traffic the website's ISR cache never sends; never on `/account/*`, `/keys/*`, `/health`, writes or errors, and never over a handler's own header. It is deliberately short while no CDN purge exists (#433).
- `config.py`: shared runtime configuration read from the environment. `frontend_base_url()` is the single definition of the public frontend origin (MON-274) — used by `main.py`'s `GET /` redirect and by the share URLs `quiz.py`, `search.py` and `verify.py` return. Never re-declare it per router.
- **A mart read a page can do without goes through `fetch_mart_rows()`** (`api/db.py`, #723): it returns None when the dbt marts are absent, and since every public-pool statement is its own transaction (autocommit, one round trip per statement) the request's other statements are unaffected, so a router never opens a second connection just to read a mart (groups, departments, the 2027 median). A route whose primary data is a mart raises `MART_UNAVAILABLE` (503) instead.
- `schemas.py`: Pydantic response models; all fields `Optional` to match DB NULLs
- `limiter.py`: Shared slowapi `Limiter` instance imported by routers

**`scripts/`** — Data ingestion and maintenance
- Scripts fetch ZIPs from the AN open data portal with exponential-backoff retry (5 attempts, 2 s base) and upsert via `ON CONFLICT ... DO UPDATE`
- **Every ingest script opens its DB connection through `connect_with_retry()`** (`scripts/_http.py`), never `psycopg2.connect()` directly (MON-255).
Supabase sits behind PgBouncer, and `ingest_deputies.py`/`ingest_votes.py` are `critical=True` steps in `run_ingestion_prod.py` - an unretried proxy drop there aborts the whole daily run, RAG rebuild and monitoring probes included.
`tests/unit/test_http_retry.py` asserts on the source of all five ingest modules so a new script cannot drift back to a bare connect.
- **Every parser must fail loudly on an upstream shape change** (MON-220, MON-249).
`SKIP_RATE_THRESHOLD = 0.05` lives in `scripts/_http.py` and is shared by all five parsers - never re-declare it per script.
`ingest_deputies.py` and `ingest_votes.py` exit 1 before upserting when more than 5% of records fail to parse.
`ingest_positions.py` streams its batches, so `check_position_yield()` runs after the loop instead: it exits 1 when nothing was written while the votes table had rows to attach positions to, or when more than 5% of extracted positions name an unknown `deputy_id`.
`ingest_agenda.py`'s `check_agenda_yield()` exits 1 when in-window séance publique ODJ points exist but none (or more than 5%) survive `parse_point`.
`ingest_dossiers.py`'s `check_dossier_yield()` exits 1 on the same skip rate and, separately, when every dossier parses but not a single acte does - a rename anywhere in the nested `actesLegislatifs.acteLegislatif` path leaves the dossier rows intact and silently empties the parcours, which is the entire content of a bill page.
A new parser without such a guard ships a skeleton dataset on a green run - the exact failure mode these guards exist to remove.
- **`ingested_at` and `changed_at` are two different signals and must never be merged** (GH #353, ADR-039, migration 011).
`ingested_at` means "the last run that wrote this row" and is stamped unconditionally: `transform/models/staging/sources.yml` uses it as `loaded_at_field`, the `deputies` source is the "cron silently died" detector at `error_after: 7 days` *because* all 577 rows are rewritten every run, and the three marts publish `max(ingested_at)` as their `updated_at`.
`changed_at` means "the last run that wrote something different" and is what `run_ingestion_prod.py` builds the frontend cache-invalidation scope from; every upsert sets it through a `CASE`.
Never guard a `DO UPDATE` with a `WHERE` that skips unchanged rows, and never make `ingested_at` conditional - either one turns the daily job red about a week into a recess and destroys the cron-death alert at the same time.
`ingest_agenda.py` has a third column, `last_seen_at`, which ADR-030 makes visibility depend on.
The summary generators leave both AN-facing columns alone (our own text is not a new AN record) and report the ids they wrote through `--changed-ids-out`, rewritten after every committed batch so a crash mid-sweep still reports what landed.
- `migrate.py` doubles as the Railway start hook (runs before uvicorn in `railway.json`)
- **A deputy who leaves the Assemblée must get a `mandate_end`** (#621).
`ingest_deputies.py` reads AMO10, which lists sitting deputies only, so a departed deputy just drops out of it and the upsert never touches their row again.
After the upsert, `record_departed_deputies()` reads AMO20 (all mandates of the legislature, 2.7 MB, every run): it finds the rows still sitting that AMO10 no longer lists and closes them with the date AMO20 records, and inserts every legislature-17 deputy whose seats have all ended and who has no row yet (#745), already departed and with no `last_listed_at`, and writes every legislature-17 seat to `deputy_mandates` (#747).
Without the insert a fresh database only knows the deputies sitting today, so `ingest_positions.py` drops every position a departed deputy cast (88 044 over the legislature) and its unknown-deputy guard fails the run.
It never raises, since it runs inside a critical step; `transform/tests/assert_one_sitting_deputy_per_seat.sql` is the guard instead, failing the daily data-quality gate when a seat has two sitting deputies or the chamber more than 577.
Fewer than 577 is normal: a seat stays vacant until a by-election.
- **"Sitting" has one definition: the `sitting_deputies` view** (#682, migration 019).
The upsert stamps `last_listed_at` on every deputy that run's AMO10 lists, all with the same `NOW()`, and `deputy_seat_status` derives three states: `departed` (`mandate_end` set), `sitting` (listed by the latest run, `MAX(last_listed_at)`) and `unconfirmed` (neither: dropped from AMO10 with no AMO20 end date).
`mandate_end` stays the legal date, written from AMO20 only and never guessed.
Every "current Assemblée" reader (the `active` filter, `/groups` seat counts, group and department rosters, the quiz, `/circonscriptions/locate`, the RAG chunks, `stg_deputies.is_active`) filters on `sitting_deputies`, so an unconfirmed deputy is not counted while their profile page stays up; `transform/tests/assert_no_unconfirmed_deputy.sql` fails the daily data-quality gate on the first run one appears.
`last_listed_at` is a third signal beside `ingested_at` and `changed_at`, never folded into either, and stays out of the `changed_at` comparison.
Never write `mandate_end IS NULL` in `api/` or `rag/` (`tests/unit/test_seat_status_definition.py` fails on it); a mandate window that must cover a date writes `COALESCE(mandate_end, 'infinity')`.
- **`ingest_amendments.py` is the only source of an amendment summary** (#630, ADR-043).
It matches amendment scrutins to `Amendements.json.zip` by number, first author and dates, stores the text of voted amendments in `vote_amendments`, and leaves a vote unmatched rather than guess between candidates.
`generate_vote_summaries.py` makes no LLM call for an amendment vote without a row, sets `votes.summary_basis`, and leaves a summary empty when `rejection_reason()` refuses it.
`--limit` keeps a run inside Groq's quota.
- **`ingest_articles.py` is the only source of an article summary** (#642, ADR-044).
It matches article scrutins by title to the deposited or committee text last published before the vote, reads the article from `/dyn/opendata/<uid>.html`, and stores it in `vote_articles`.
A title with no matching document, an article with no heading (budget bills mark none) or a deleted article gets no row, so `generate_vote_summaries.py` makes no LLM call and the vote keeps its title.
- **`ingest_bills.py` is the only source of a whole-text vote summary** (#645, ADR-046).
It matches `ensemble` and bill-naming `autre` scrutins by title to the newest examined text, as for articles, and stores the articles in `vote_bills`.
A motion needs no source: `motion_summary()` writes its sentence from the type and result, with `summary_basis = 'procedure'`.
Any other vote keeps its title, and a vote with no source gets a theme-only LLM call, never a sentence.
- **A vote summary's lifecycle is `votes.summary_state`** (#681, ADR-048, migration 018): `no_source`, `queued`, `published`, `rejected`, with `summary_rejection_reason` and `summary_attempts`.
Each transition has one writer: the three text ingesters (and `ingest_votes.py` for motions) move `no_source -> queued` through the statements in `scripts/_summaries.py`; `generate_vote_summaries.py` moves `queued` to `published` or `rejected` and counts failed attempts.
A rejected summary is queued again only by `generate_vote_summaries.py --retry-rejected`, run by hand after a prompt or model change.
`summary_basis` stays the kind of a published summary, which is what the API and the chunker read; CHECK constraints keep it set exactly when the state is `published`.
- `run_ingestion_prod.py` orchestrates the full pipeline for production runs, including `ingest_agenda.py` (MON-210) and `ingest_dossiers.py` (MON-243) as non-critical steps - an agenda- or dossier-feed failure must not block core deputies/votes/positions ingestion
- **`ingest_dossiers.py` is the bill parcours, and it is not driven by `--since`** (MON-243, ADR-035).
It ingests every `DLR5L17*` dossier from `Dossiers_Legislatifs.json.zip` and flattens the nested `actesLegislatifs` tree into `dossier_actes`, preserving the structure through `parent_uid`/`depth`/`ordinal` (a per-dossier pre-order counter, so `ORDER BY ordinal` replays the tree in one pass).
`acteLegislatif` is a bare dict when a node has one child and a list otherwise, at every level including the top - `_as_list` is the single place that is handled.
`derive_status()` implements ADR-035 §5's seven ordered rules, first match wins, matching on the *first word* of the accent-stripped `statutConclusion.libelle` rather than on equality, because that field is free text with more than fifteen observed values; rule 7 is a total fallback, so the set always resolves and `tests/test_dossier_parsers.py` asserts that totality.
The derived enum goes in `status` and the raw AN wording in `status_label` - never discard the raw label.
It runs after `ingest_votes.py` because it ends by recomputing `dossiers.has_scrutins` from `votes.dossier_id`, which is what publishes a bill's page (70 dossiers today; the 4 further references L17 scrutins carry point at **L16** dossiers, which this L17-scoped export does not contain).
- **The two summary generators share one implementation** (MON-211).
`generate_vote_summaries.py` and `generate_agenda_summaries.py` take their model, prompts, `VALID_THEMES` and retry/parse logic from `scripts/_summaries.py` - never re-declare any of them per script, the same rule `SKIP_RATE_THRESHOLD` follows.
Agenda one-liners follow ADR-030 §5: a stub `objet` (blank, identical to `point_type`, or at most `STUB_OBJET_MAX_LEN` = 30 chars - the bound the MON-208 spike measured) gets **no LLM call at all**, so `summary_plain` stays NULL by design and the frontend renders `point_type` instead.
**Regeneration is not the generator's job.** `ingest_agenda.py`'s upsert nulls `summary_plain`/`theme` whenever an item's `objet_hash` changes, so a reworded item simply reappears in the `summary_plain IS NULL` sweep. This is why nothing stores "the hash the summary was generated from": `objet_hash` is overwritten on every upsert and so cannot by itself report staleness - clearing at the moment of change is what makes that comparison unnecessary.
Unlike vote summaries there is no `summarize_backfill.yml` equivalent behind the agenda step: an item is only worth summarizing while it is still upcoming, so a failure is retried by tomorrow's run or not at all.
- `create_dbt_profile.py` generates `transform/profiles.yml` from `DBT_*` env vars (used by CI and deploy workflows)
- `export_openapi.py` writes the OpenAPI snapshot the iOS app generates its client from (`ios/Packages/MonEluAPI/Sources/MonEluAPI/openapi.json`, ADR-041 §4, #448), in-process from `api.main:app.openapi()`. Rerun it after any change to a route, a response model or a docstring: `tests/unit/test_openapi_snapshot.py` fails on drift. The snapshot rewrites FastAPI's nullable `anyOf` unions as optional fields, because Swift OpenAPI Generator drops a property whose schema includes `null`. `fastapi` and `pydantic` are exact-pinned in `requirements.txt` for the same reason: they render the document, and a floating release would turn the drift test red on an unrelated PR - bump them deliberately and re-export.
- `export_reference_data.py` writes `data/reference/{departments,groups,themes,dossier_statuses,dossier_stages}.json` from `api/*_data.py` (the last two from `api/lois_data.py`: ADR-035 §5's status labels and the reading stages on the AN, Sénat, CMP, loi strip, #482) (ADR-041 §4, #439) - the copy the iOS app bundles. Rerun it after editing any of those maps: `tests/unit/test_reference_data.py` fails on drift, and `frontend/__tests__/lib/reference-data.test.ts` fails when the website's own copies disagree with the JSON. `vote_positions.json` is hand-written, checked by the Jest test against `vote-position.ts`.
- `export_circonscriptions.py` writes `data/geo/circonscriptions.geojson`, the boundaries of 559 of the 577 seats that the circonscription lookup matches a point against (ADR-047, #661). It lives outside `data/reference/` because the app bundles that folder whole. Run it only when the source publishes a new version, then rerun `measure_circonscription_accuracy.py`, which checks the file against Base Adresse Nationale addresses in communes wholly inside one seat and, for communes split between seats, against Insee's electoral-register extract (#670), and sets the boundary tolerance. `tests/unit/test_circonscription_boundaries.py` fails on a missing, extra, invalid or overlapping seat.

**`transform/`** — dbt project
- Three layers: `staging/` (typed views over raw tables) → `intermediate/` (business logic) → `marts/` (analytics-ready: `mart_deputy_scorecard`, `mart_vote_summary`)
- Tests run in CI on every PR and block merge on failure; results posted as PR comment
- Lineage docs auto-deployed to GitHub Pages on push to `master`

**`rag/`** — Phase 2 semantic search
- Generated summaries are never evidence (#631): `chunker.py` keeps a summary only with `summary_basis` `official_text` or `procedure` (ADR-046) and labels every summary as a reading aid (`READING_AID_LABEL`), and `RAG_TEMPLATE` forbids citing it. `verify.py` sends the model official titles and recorded positions only, so a summary cannot reach a verdict.
- `pipeline/chunker.py`: Five chunk strategies: `vote` (one per scrutin), `deputy` (one per député), `party` (one per parliamentary group), `global_stats` (aggregate overview), `notable_deputy` (vote-by-vote for high-profile deputies). Uses tiktoken (cl100k_base) for token counting.
- `pipeline/embedder.py`: Batched OpenAI embedding (100 chunks/batch) into the staging table. `copy_unchanged` first copies the vector of every chunk whose text (matched by SHA-256) the live index already holds, so only changed text is sent to OpenAI (ADR-037 amendment, #757). Reuse happens only from a live table whose `COMMENT ON TABLE` names the current `EMBEDDING_MODEL`; only `tag_embedding_model` may write that comment.
- `pipeline/index_manager.py`: `build` / `stats` / `clear` CLI. **`build` has exactly one mode** (ADR-037, MON-256): a full rebuild that writes every chunk into a `document_chunks_staging` table, re-embedding only text the live index lacks, and swaps it in atomically (`ALTER TABLE ... RENAME`) once every step succeeds (MON-233) - `document_chunks` is never truncated up front, so a mid-run failure leaves the previous index live.
The incremental `build --since` path was removed: nothing called it (the cron and `make rag-index` both run a bare `build`, unconditionally since MON-218), and it issued `DELETE FROM document_chunks` before embedding into the live table - the exact non-atomic failure MON-233 removed from the full path.
Cleanup runs on **every** exit path that did not complete the swap, not just on an exception: `_raise_on_termination` turns the SIGTERM a job timeout or a cancelled workflow sends into an ordinary exception so the `finally` drops the staging table.
SIGKILL stays uncatchable, so `staging_chunk_count()` and `/health`'s `rag_staging_chunks` report a surviving orphan rather than leaving it to be inferred from `db_size_mb`.
- `chain/retriever.py`: Exact cosine similarity via pgvector `<=>`. Supports `chunk_type`, `deputy_id`, and auto-detected `result` filters (`adopté`/`rejeté`). Notable deputy names detected and their chunk pinned as first result. TTL-cached notable-deputy map (1h). Note: `register_vector` requires a plain psycopg2 cursor, not a `RealDictCursor`.
- `chain/prompts.py`: TTL-cached system prompt (data horizon refreshed hourly) via `build_system_prompt()`. Call per request — do not cache the return value.
- `chain/rag_chain.py`: `ask()` — retrieve → format → Groq `openai/gpt-oss-120b` (temperature=0.2). RAG-path answers to claim-shaped input carry `suggested_action: "verify"` (ADR-023): `detect_claim()` in `llm_router.py` (regex pre-filter + small classifier) only annotates the response for the UI nudge - it never calls the verify chain.
- `chain/verify.py`: `verify_claim()` — claim verification (MON-126, ADR-022): deputy detection over all deputies, vote-chunk retrieval, positions join, structured JSON verdict (`vrai`/`faux`/`trompeur`/`inverifiable`). Cited vote_ids are validated against the votes table in code; low similarity, parse failure, or a factual verdict with no valid citation all force `inverifiable`.
- `experiments/mlflow_eval.py`: 17 golden Q&A pairs split into router suite (13, live SQL ground truth) and retrieval suite (4, keyword scoring). `keyword_score` is a substring match, so it penalises a correct answer that differs in typography or wording - read the per-question breakdown, not the average (ADR-038). The router suite queries `analytics_marts`, so run `dbt run` against the local DB first or `party_alignment` misroutes to RAG.
- ~5,900 chunks in production (2026-07): 5,105 vote + 645 deputy + 12 party + 1 global_stats + 102 notable_deputy + 20 law_summary · party and global chunks count active mandates only · deputy and notable_deputy chunks keep departed deputies but describe a closed mandate in the past tense with its end date (`deputy_identity()` in `chunker.py`, #674)

**`frontend/`** - Next.js App Router
- **Never put a `loading.tsx` at or above a route that calls `notFound()`** (MON-275). A `loading.tsx` wraps its whole segment subtree in a Suspense boundary, and streaming flushes HTTP 200 before the page body runs, so `notFound()` under one renders the 404 body with a 200 status - an indexable soft-404 that ISR then caches for `revalidate` seconds. `/deputes` and `/votes` keep their skeletons inside `(liste)` route groups, which scope the boundary to the list page and leave `/deputes/[id]` and `/votes/[id]` free to 404. `frontend/__tests__/app/not-found-status.test.ts` enforces both halves of this.
- A detail page's *identity* fetch uses `.catch(nullIfMissing)` (`src/lib/api.ts`), never a bare `.catch(() => null)`: only a genuine 404/422 becomes `notFound()`, while a 429 or 5xx is rethrown and surfaces as a server error. The supporting fetches on the same page keep `.catch(() => null)` - each one degrades a section rather than deciding whether the page exists.
- `/votes/[id]` and `/themes/[slug]` deliberately have **no `generateStaticParams`** (MON-275). Prerendering the 100 most recent votes plus the 10 themes meant ~220 API calls from one IP inside a build, which exhausted the API's DB connections and came back as 500s on endpoints that answer in 200 ms on every manual request - three CI builds in a row died on a different page each. `dynamicParams` plus `revalidate` already cover both routes on demand, and static pages generated dropped from 135 to 25. Do not reintroduce either without a way to throttle the burst; `sitemap.ts` is the remaining build-time burst and is still build-fatal if the API fails.
- Every route declares `alternates.canonical` via `canonicalUrl()` (MON-269) - see the Deployment section.
- **A fetch in the root layout sets the ISR floor for every route on the site** (GH #354).
Next.js takes the lowest `revalidate` across a route and all of its layouts, so `FreshnessBadge`'s `/health` fetch at `revalidate: 300` was making otherwise-static pages like `/quiz` and `/deputes/comparer` regenerate every five minutes - 460 903 ISR Write Units in a month against a Hobby allowance of 200 000.
That fetch is now tagged (`HEALTH_TAG` in `frontend/src/lib/cacheTags.ts`) with a one-day fallback, and `/api/revalidate` - which both `ingest_prod.yml` and `summarize_backfill.yml` already call after publishing - invalidates the tag.
- **Every ISR interval is a one-day fallback, never the refresh mechanism** (GH #352).
All server-rendered data changes at most once a day and `/api/revalidate` invalidates it on demand, so `DAILY_REVALIDATE_SECONDS` in `frontend/src/lib/cachePolicy.ts` is the floor for both route segment `revalidate` literals and fetch-level intervals; that file holds the rationale, including why immutable share snapshots cannot cache longer than the root layout's health fetch.
A route family that reads ingestion-refreshed data needs a `revalidatePath` line in `/api/revalidate` (use `'layout'` on `/deputes/[id]`-style paths so nested routes like `dossier` and OG images are covered).
`__tests__/lib/cachePolicy.test.ts` enumerates the route tree and fails on a server route reading the API that is neither purged nor explicitly exempted, on a route segment interval below a day, on any numeric fetch-level `revalidate` in `src/`, and on an `api.ts` fetch not using a policy constant.
The one exception is a render encoding a **date window** rather than a table snapshot: `/agenda` bakes in the current ISO week, which rolls at Monday 00:00 Paris - hours before any webhook - so it uses `WINDOWED_REVALIDATE_SECONDS` (1 h) and is allowlisted in that test.
No amount of post-ingestion revalidation fixes a stale calendar; do not "align" it back to a day.
Any new server fetch added to the root layout must use the same shape; a short `revalidate` there is a site-wide cost, not a per-page one.
`__tests__/lib/api.test.ts` and `__tests__/api/revalidate.route.test.ts` pin both halves, and `__tests__/app/layout-isr-floor.test.ts` fails if any server component the root layout renders reaches the API outside that contract.
- **`/api/revalidate` purges by cache tag, and a body-less call is the full purge** (GH #353, ADR-039).
Ingestion POSTs a *scope* naming the data families and the individual scrutins/deputies it changed; the endpoint maps those to the tags declared by the fetches in `src/lib/api.ts` (`SCOPE_FAMILY_TAGS` in `src/lib/cacheTags.ts`).
A run that ingested nothing sends `{"families":[]}` and purges nothing; a call with **no body** keeps the old behaviour and purges every route family by path, which is the fallback for a crashed run, an older workflow revision or a manual `curl`.
Every failure mode must land on that side: never make a caller send `{}` or `{"families":[]}` when it failed to build a scope - those are valid targeted payloads that purge nothing, and the result is a silently stale day rather than a costly one.
A change set over `MAX_ENTITY_IDS` (50) in `scripts/_cache_scope.py` falls back to the full purge for the same reason: a scrutin's own page is reached only through its `vote:<id>` tag, so dropping the ids and keeping the family would under-purge.
A route's cache entry depends on the tags of every fetch its render touched, **including the root layout's**, so `HEALTH_TAG` invalidates the entire site and belongs to the `votes` family alone (`/health` reports `last_ingestion` as `MAX(voted_at)`).
Adding a second fetch to the root layout inherits that blast radius and needs the same treatment.
The scope is derived from `changed_at`, not `ingested_at` - see the scripts section for why those are two columns.
`__tests__/lib/cachePolicy.test.ts` fails on an untagged `api.ts` fetch and on `health` reaching a second family; `tests/unit/test_cache_scope.py` asserts the guards and the Python/TypeScript family vocabularies match.
- The homepage carries **exactly one `<h1>`**, and it lives in `AssemblyScrollExperience`'s server-rendered half (MON-270).
`CinematicExperience` only mounts after `useSyncExternalStore` confirms a desktop viewport, so on desktop the DOM is the union of both trees - its two scroll-panel titles are `<h2>`, never `<h1>`.
`HomeSummary` (`src/components/home/HomeSummary.tsx`) is the static prose block below the cinematic: it is what a crawler or an LLM actually reads about this site, since the scroll experience itself is ~1 KB of display strings inside animated panels.
It is also the only place linking every `/groupes/[slug]` and `/themes/[slug]` from the homepage - keep it a server component with no interactivity.
`e2e/smoke.spec.ts` asserts both halves at 390px and 1280px.
- **A generated summary is never the headline, and it always carries a label** (#634).
The official title leads every surface; `SummaryTag` sits beside a summary in a list, and `SummaryDisclosure` on the vote page links to `/methodologie#resumes` and the official scrutin.
The wording comes from `summary_basis` through `src/lib/summaryLabel.ts`, because only `official_text` may claim the official text: a motion's sentence is written by code.
The API reads that column from raw `votes`, not from the mart, so a release never waits on a dbt run.
- **Visible copy follows [`docs/writing-guide.md`](docs/writing-guide.md)** (#635): every claim checkable, every changing figure from the API, no em dash in a sentence or title, models named through `src/lib/aiModels.ts`. `__tests__/app/visible-copy.test.ts` fails on a visible em dash and on a figure À propos writes in place of `/health`.
- **Grey text goes through `--dp-text-secondary` / `--dp-text-muted`, never a literal** (#559).
Tailwind's `gray-mid` is retired, and `#9CA3AF`, `#6B7280` and faint translucent white all missed WCAG AA as text.
A surface that keeps one palette in both themes (the white popovers and the embed stay light; the footer, the chat sidebar and the `/a-propos` navy sections stay dark) carries the `dp-light` or `dp-dark` class from `globals.css`, which pins the tokens of its subtree to that palette (custom properties only: `dark:` utilities inside it still follow `<html>`).
`__tests__/lib/text-token-contrast.test.ts` checks every text token on each surface and fails on a grey text literal, `text-gray-mid`, or sub-AA white text in `src/` (Open Graph images excepted).
- **A page never keeps its own theme state** (MON-168).
`ThemeProvider` (`src/components/ThemeProvider.tsx`) is the single source, stored under `THEME_STORAGE_KEY = 'monelu-theme'` and applied as the `dark` class on `<html>`; every consumer reads it through `useTheme()`.
`/chat` shipped with a private `monelu-dark` localStorage flag instead, so the nav toggle darkened the chrome and left the whole conversation panel white - the two systems shared no state and no key, and neither toggle moved the other half.
The chat page still computes its colors as inline styles rather than Tailwind classes (it is the largest file in the app), which is fine: what matters is that the `dk` boolean feeding them comes from `useTheme()`.
`__tests__/app/chat-theme.test.tsx` fails if `'monelu-dark'` reappears in `ChatClient.tsx` or if the panel background stops tracking the stored site theme.
- **Phones get a different chrome in the browser and in the installed web app** (#614).
In the browser, `MobileTopBar` (☰, search, "Installer", and the `MobileDrawer` menu) sits at the top; inside the installed app, `BottomNav` sits at the bottom, and neither shows from `md` up.
The switch is CSS, keyed on `data-installed`, which `INSTALLED_FLAG_SCRIPT` (`src/lib/installState.ts`) sets on `<html>` from `<head>` before the first paint, with the same test as `isStandalone()` (iOS home-screen icons need `navigator.standalone`).
Style anything that differs between the two with the Tailwind `installed:` variant (`tailwind.config.ts`), never with a client-side `isStandalone()` branch, which would flash the wrong bar until hydration.
The bottom spacing the floating tab bar needs (`MainFrame` on `/chat`, the phone `Footer`) is `installed:` only, and `/chat`'s full-screen shell subtracts the top bar's 60px on phones in the browser.
- **Every static route must appear in `sitemap.ts`** (MON-265).
`/deputes/comparer` shipped as a client-only page with no metadata and no sitemap entry, reachable only by clicking through from inside the app - a finished feature invisible to search and to LLM crawlers, with nothing reporting it.
`__tests__/app/sitemap-coverage.test.ts` now enumerates every non-dynamic `page.tsx` and fails if its path is absent from `sitemap.ts`; `~offline` is the single allowlisted exclusion, and dynamic routes are out of scope (they are enumerated from the API, from a slug table, or are snapshot URLs kept out by decision - MON-264).
- A query-driven page still owes a crawler a server-rendered `<h1>` and prose (MON-265).
`/deputes/comparer` keeps its header and its explainer block in `page.tsx` (a server component) and hydrates only the comparison itself from `ComparerClient`, the same split `HomeSummary` uses on the homepage - a `Suspense` fallback is what a JS-less crawler otherwise indexes as the whole page.
- `/agenda` opens scrolled to today, or to the next sitting day, and never filters (#679). `landingDay` in `src/lib/agenda.ts` picks the day (the app's `AgendaWeek.landingDay` is its twin) and `ScrollToToday` scrolls to it in the browser, since the page is ISR-cached for the day and the server cannot know the visitor's today. The phone layout is one list of the week's days, its day buttons jump rather than select; `AGENDA_DAY_ATTR` lives in `lib/agenda.ts`, not in a `'use client'` file, because a server component importing a constant from one gets a reference, not the string.
- `/lois` and `/lois/[dossier_id]` are the bill pages (#370, ADR-035), over `GET /lois`. The parcours grouping in `src/lib/lois.ts` is the website twin of the app's `ParcoursSection` (`LoiModels.swift`), and its status and stage tables mirror `data/reference/dossier_{statuses,stages}.json` (held by `reference-data.test.ts`). Amendment and article votes are never inline: `LoiAmendements` loads them from `/lois/{uid}/amendements` on demand.
- The web quiz's screens are one state moved by a pure reducer, `reduce` in `src/lib/quizFlow.ts` (#683): `QuizClient` renders from `state.step` and keeps only what the visitor entered (answers, the postal code being typed, share options) in `useState`, and the match request runs from an effect when the reducer enters `matching`. Add a screen or a transition there, never as a new flag in the component; `__tests__/lib/quizFlow.test.ts` checks every step against every event. The reducer's doc comment sets the graph beside the app's `QuizModel.Phase`.
- `FindMyDeputy` (`src/components/FindMyDeputy.tsx`, ADR-047, #663) is the address search on `/mon-depute` and in the quiz: suggestions come from the Base Adresse Nationale's geocoder (`src/lib/address.ts`, data.geopf.fr) called from the browser, only house numbers and lieux-dits are offered, and only the chosen point goes to `POST /circonscriptions/locate`. The postal code stays as the fallback; `resolvePostalCodeToDepartments` (`src/lib/postal.ts`) returns every department a code covers, and callers offer each rather than keeping the first. Both lookups are GETs with what the visitor typed in the query string, so `src/lib/sentryPrivacy.ts` strips the query of URLs to those two hosts from browser Sentry breadcrumbs and spans (`instrumentation-client.ts`); a new client-side lookup of personal input needs its host added there.
- `src/lib/hemicycle.ts` has a Swift twin in the iOS app (`MonEluCore.Hemicycle`, #461). `scripts/hemicycle-fixture.ts` records what the TypeScript produces for a fixed set of deputies into the iOS test folder, and `__tests__/lib/hemicycle-fixture.test.ts` fails when that fixture is stale - so a change to the layout needs `npm run export:hemicycle-fixture`, and the Swift test then shows whether the app still matches.
- `src/lib/hemicycle3d.ts` stands `layoutSeats()`'s seats up as a stepped 3D chamber for `HemicycleReplay`, the default hemicycle view on `/votes/[id]` (the flat `HemicycleChart`, with its per-seat tooltips, is one click away): seat n is the same deputy, ring and angle in both views, so a change to the flat layout moves the 3D seats with it (`__tests__/lib/hemicycle3d.test.ts` pins that). The replay is a client-only `next/dynamic` chunk, starts its first run when the chamber scrolls into view, and shows the final state at once under reduced motion.
- `/.well-known/apple-app-site-association` is a route handler (`src/lib/appleAppSiteAssociation.ts`, ADR-041, #439) that answers 404 until `APPLE_TEAM_ID` and `IOS_BUNDLE_ID` are both set on Vercel. It is `force-static`, so setting them takes a redeploy - and since Vercel only builds when `frontend/` changes (#356), that means a manual one. The exclusions in `APP_LINK_COMPONENTS` come before the broad patterns because Apple applies the first component that matches.
- `/llms.txt` and `/llms-full.txt` are **route handlers**, not files in `public/` (MON-261).
Every absolute URL in them derives from `SITE_URL`, and the section index is generated from `GROUP_ENTRIES`/`THEME_ENTRIES`, so a new group or theme cannot silently fall out of the file and a domain move carries them along.
The body lives in `src/lib/llms.ts`; `__tests__/app/llms-txt.test.ts` fails if either file links a path with no matching `page.tsx` (`/verifier` is a 308 route handler, not a page - it is deliberately absent), drops a group or theme, or hardcodes a host.
- Every deputy and vote page has a Markdown twin at `/deputes/{id}.md` and `/votes/{id}.md`, plus a static `/methodologie.md` (MON-271) - content only, no nav chrome, for agents that would otherwise parse tens of kilobytes of markup for a few hundred words of substance. Built as explicit `.md` URLs rather than `Accept`-header content negotiation: the alternative needs `Vary: Accept` on every negotiated response or a CDN serves the wrong representation to the wrong client on a heavily ISR-cached site - the exact defect the feature exists to fix. `next.config.mjs`'s `rewrites()` maps the literal `.md` path to a route handler under `src/app/md/**/route.ts`; the formatter lives in `src/lib/markdown.ts` so a future MCP server (MON-259) can reuse it. Each twin inlines the same caveats `llms.ts` exports (`CAVEATS`, `calculationDefinitions()`) so it stands alone as a citation. The HTML pages advertise the twin via `alternates.types` (`<link rel="alternate" type="text/markdown">`), and each twin answers with a `Link: <html-url>; rel="canonical"` header - one extra crawlable URL per deputy and per vote carrying content we actively SEO-tune, so ranking is consolidated onto the HTML page rather than split with its copy; this does not restrict AI crawlers, which gate on robots.txt, not on indexing directives. **The rewrite is the only thing connecting the public `.md` URL to its handler**, so `__tests__/app/md-rewrites.test.ts` pins it - without that, deleting the `rewrites()` block would 404 every advertised `.md` URL with the whole suite still green; `llms-txt.test.ts` resolves `.md` links through the same rewrite table rather than bypassing them. `__tests__/app/md-routes.test.ts` and `__tests__/lib/markdown.test.ts` cover the handlers and the formatter - including that a null `mandate_start`/`mandate_end` never renders as `Invalid Date`, since `formatDate` is `new Date(s)` and every `schemas.py` field is Optional.
- `robots.ts` names GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, Claude-User, Claude-SearchBot, PerplexityBot, Perplexity-User, Google-Extended, Applebot-Extended, CCBot, Bytespider and meta-externalagent explicitly, all `allow: '/'` (MON-261).
They are already covered by the `*` rule; listing them records the permissiveness as deliberate - this is Licence Ouverte 2.0 data whose purpose is reuse - so a later "tighten robots.txt" is a visible deletion rather than an inherited default.
`Google-Extended` is the one entry with a distinct effect: it governs AI Overviews eligibility separately from Googlebot.
- The share-snapshot routes `/chat/s/[id]`, `/verifier/v/[id]` and `/quiz/s/[id]` are **`noindex`, not merely absent from the sitemap** (ADR-036, MON-264).
The corpus is user-submitted and unmoderated - anyone can POST a claim or a question and get a permanent MonÉlu-branded URL - and `/quiz/s/*` can additionally carry the sharer's own answers via the ADR-028 `include_answers` opt-in.
Since `robots.ts` allows every crawler on `/`, sitemap omission is only a discovery hint: one external link makes the page indexable, so each page applies `SNAPSHOT_ROBOTS` (`{ index: false, follow: true }`) on **every** `generateMetadata` return path, including the early return taken when the snapshot fetch fails.
`SNAPSHOT_ROBOTS` is defined once in `frontend/src/lib/seo.ts` - never re-declare it per route, the same rule `frontend_base_url()` follows on the backend.
Social sharing is unaffected: unfurlers ignore `noindex`, and the `openGraph`/`twitter` metadata and `opengraph-image` routes are untouched.
Canonicals stay (a `noindex` page still claims its own URL across preview hosts).
Never add these routes to `sitemap.ts`, and never add `ClaimReview`/`QAPage` or other rich-result markup to them - that is a request to be surfaced, which is what the ADR declines; MON-263 is closed as won't-do on those grounds.
`frontend/__tests__/app/snapshot-noindex.test.ts` enforces all of it.
- The oEmbed provider (MON-266) is two halves that only work together: the endpoint `src/app/api/oembed/route.ts` and the discovery `<link rel="alternate" type="application/json+oembed">` a page emits via `alternates.types` in its `generateMetadata`.
Notion, Slack, Substack, Ghost, WordPress and Discourse read the link tag off the page before they will ever call the endpoint, so an embeddable route that ships without it unfurls as a blue link and nothing reports an error.
Making a new route embeddable therefore takes three edits, not one: an `/embed/...` page, an entry in `EMBEDDABLE_PATHS` in `src/lib/oembed.ts`, and the discovery link on the canonical page.
The endpoint validates the caller's `url` against that allowlist before building an iframe `src` out of it - the same discipline `src/lib/portraits.ts` applies to the portrait proxy - and rebuilds every URL it emits from `SITE_URL`, so a domain move carries the provider with it.

**`ios/`** - SwiftUI iPhone app (ADR-041, epic #429)
- **Read [`ios/CLAUDE.md`](ios/CLAUDE.md) before touching anything under `ios/`.** It carries the app's rules: the API computes and the app shows, generated files (the Tuist-generated `.xcodeproj`/`.xcworkspace`, the OpenAPI client) are never edited by hand, and `make ios-*` are the only build entry points.
- A Tuist project (`Project.swift`, Tuist pinned in `ios/mise.toml`) with an app target and five local packages: `MonEluCore`, `MonEluAPI`, `MonEluUI`, `MonEluFeatures` (the screens), `MonEluAccount`.
- Changes confined to `ios/` never redeploy the API or re-run dbt (`railway.json` `watchPatterns`, `deploy.yml` `paths-ignore`).

**`archive/infra-aws/`** — Archived AWS Terraform IaC (not live)
- Modeled an Airflow+Spark architecture never built, with no compute for the actual FastAPI app — archived rather than fixed (MON-46). See Phase 5 and decision 1 in the decisions log.
- `networking`, `s3`, `rds` modules are the only parts worth salvaging if an AWS migration ever happens; `ec2` does not survive that design.

**`data/migrations/`** - 24 sequential migration files applied by `migrate.py`'s ledger; `001_init.sql` is the core four-table baseline
- `001_init.sql`: `deputies`, `votes`, `vote_positions`, `document_chunks`
- All `CREATE TABLE IF NOT EXISTS` — safe to re-run
- `migrate.py` keeps a `schema_migrations` ledger: each file is applied once and skipped on later deploys
- The integration tests build their database with the same `apply_migrations()` the start hook runs (#673), so every PR applies the whole chain, in order, on a bare Postgres; a new migration is covered there without editing any test list
- **Every new table in `public` must get `ENABLE ROW LEVEL SECURITY`** (MON-248). On Supabase, `public` is exposed through PostgREST and the anon role holds default privileges there, so RLS is the only gate — the app, ingestion and dbt all connect as the table owner and bypass it. `migrate.py`'s `assert_rls_on_created_tables` enforces this and exits 1 on a violation; `010_rls_backfill.sql` backfilled the seven tables that 004-009 missed. Tables created from Python rather than from a `.sql` file are outside that check and must enable RLS at their own creation site — `schema_migrations` (`scripts/migrate.py`) and `document_chunks_staging` (`rag/pipeline/index_manager.py`) both do. Add a `public_read` `FOR SELECT USING (true)` policy only for data meant to be readable by an anon key directly; the default is no policy at all.
- **Personal data does not live in `public` at all** (#412, ADR-040). `013_account_schema.sql` creates the account tables in `app_private`, which is not one of Supabase's exposed schemas, so PostgREST never serves it — the MON-248 failure mode is removed rather than guarded. Three things follow, and none of them are optional:
  1. `assert_rls_on_created_tables` compares **schema-qualified** names (`qualify_table`, `scan_tables` in `scripts/migrate.py`), so a table created outside `public` is held to the same RLS rule. Before #412 the regexes captured `app_private` as the table name and then failed to match the `ALTER`, reporting a table that does not exist as unguarded.
  2. RLS on these tables is a **real** gate, not the decorative one it is in `public`: the account routes connect as `monelu_app_user`, a non-owner role with no `BYPASSRLS`, and each policy reads `NULLIF(current_setting('app.user_id', true), '')::uuid`. A missing or empty identity makes every policy false, so the query returns nothing. The owner connection still bypasses all of it, which is exactly why account routes must not use it.
  3. `SET LOCAL app.user_id`, inside an explicit transaction — **never** a session-scoped `SET`. Supabase's PgBouncer pools by transaction, so a session `SET` outlives the request and hands the next caller on that connection the previous caller's identity.
  `monelu_app_user` is created `NOLOGIN` so no credential for it is in the repository; an operator sets a password out of band (`ALTER ROLE monelu_app_user WITH LOGIN PASSWORD …`). The migration verifies `rolsuper`/`rolbypassrls` and raises rather than running `ALTER ROLE … NOSUPERUSER`, which needs a real superuser and would fail on Supabase while passing locally. `tests/integration/test_account_rls.py` proves the isolation against a live database, and `tests/unit/test_account_schema.py` pins the invariants without one (including that the `theme_slug` CHECK still matches `api/themes_data.py`).
- `011_changed_at.sql` adds the `changed_at` column the cache-invalidation scope reads (GH #353) — see the scripts section for why it is not `ingested_at`
- `012_dossiers.sql` adds `dossiers`, `dossier_actes` and `votes.scrutin_kind` (MON-243, ADR-035). `dossier_actes` is keyed on `PRIMARY KEY (dossier_uid, acte_uid)`, never on `acte_uid` alone: 43 acte uids belong to two different dossiers each (merged dossiers sharing one procedural event), so a single-column key fails on first ingestion. The issue text calls this migration `011`; it is `012` because GH #353 took that prefix first
- `020_positions_covering_index.sql` replaces `idx_positions_deputy` with `idx_positions_deputy_covering (deputy_id, vote_id) INCLUDE (position)`, so `GET /deputies/{id}/votes` reads a deputy's positions from the index alone, and lowers the table's autovacuum threshold so the pages the daily ingestion rewrites are marked all-visible again after each run. Do not drop `position` from that index: each row then costs a visit to the table, about 11 ms from disk on production
- `021_unaccent_search.sql` enables `unaccent` (in `extensions`, where Supabase keeps extensions, or wherever it already is) and adds `public.f_unaccent(text)`, an `IMMUTABLE` wrapper naming that schema, which `GET /deputies?search=` applies to both sides so a name typed without accents still matches (#739)
- `022_deputy_mandates.sql` adds `deputy_mandates`, one row per legislature-17 seat from AMO20 dated from `datePriseFonction` (#747), and two views: `deputy_stints` (each deputy's seats merged into disjoint intervals, or the `deputies` window for a deputy with none recorded) and `deputy_presence` (scrutins held during those stints, positions recorded on them, and the ratio). `deputies` keeps one window, the current one, so a deputy whose seat was interrupted needs the table
- `023_votes_suffrages_requis.sql` adds `votes.suffrages_requis`, the AN's `syntheseVote.nbrSuffragesRequis`: the votes a scrutin needed to pass, which is more than a simple majority for a censure motion or an organic law in lecture définitive (Constitution art. 46). On all 10 181 L17 scrutins a vote is adopted exactly when `votes_for >= suffrages_requis`, which `assert_vote_counts_add_up.sql` checks; it is part of the `changed_at` comparison
- `024_presence_dates.sql` redefines both views to compare the scrutin's Paris date with the stint's dates, inclusive, instead of a TIMESTAMPTZ with a midnight timestamp, which depended on the session time zone (ADR-019 amendment). `ingest_deputies.write_stints` writes the seats in a transaction of their own behind the shared skip-rate guard, so a rejected seat cannot roll back the end dates or the departed deputies; `assert_sitting_deputy_has_an_open_seat` and `assert_positions_within_stints` fail the gate on a stale table. The SQL router reads presence from `mart_deputy_scorecard` (`eligible_votes`), not the view, which is too slow for its 5 s timeout
- Numeric prefixes must be unique (`assert_unique_numeric_prefixes`, MON-226) — the duplicate `005` pair is grandfathered and that set must never grow

### Database

| Table | Purpose |
|-------|---------|
| `deputies` | 577 deputy profiles (party, department, photo_url, mandate dates) |
| `deputy_mandates` | Every legislature-17 seat, one row per AMO20 mandate, dated from the day it was taken up (#747); `deputy_stints` and `deputy_presence` read it |
| `votes` | Legislative votes (title, result adopté/rejeté, aggregate counts) |
| `vote_positions` | Per-deputy position per vote (pour/contre/abstention/nonVotant) |
| `vote_amendments` | Official text of each voted amendment, one row per scrutin (#630, ADR-043): the only source of an amendment summary |
| `vote_articles` | Official text of each voted article, one row per scrutin (#642, ADR-044): the only source of an article summary |
| `vote_bills` | Official text of the bill decided by a whole-text vote, one row per scrutin (#645, ADR-046): the only source of its summary |
| `document_chunks` | Phase 2: content + JSONB metadata + vector(1536) |
| `api_keys` | Manually-issued public API keys (sha256 hash, label, rate_limit_multiplier) |
| `api_key_usage` | Per-key, per-endpoint, per-day request counters for usage accounting |
| `verifications` | Stored fact-check verdicts (ADR-022): immutable snapshots behind `/verifier/v/<id>` share URLs |
| `chat_shares` | Stored chat/RAG answer snapshots (MON-66, ADR-024): immutable snapshots behind `/chat/s/<id>` share URLs |
| `quiz_shares` | Stored quiz result snapshots (MON-139, ADR-025): server-recomputed, immutable snapshots behind `/quiz/s/<id>` share URLs; `result` JSONB optionally carries the sharer's answers when they opt in (MON-184, ADR-028) |
| `feedback` | Generic user-feedback sink (MON-70, MON-101): `type`-discriminated rows (`chat` thumbs / `report` data-page error reports) with a JSONB `payload`; weekly manual triage query in `docs/monitoring.md` |
| `install_event_counts` | Daily `(day, event, platform) -> count` totals for the web app install flow (#598): `POST /install-events` increments them, `docs/monitoring.md` section 7 reads them against the ADR-041 §2 Android trigger. No visitor data at all; RLS on, no policy |
| `app_private.profiles` | Private account profile (#412, ADR-040): own UUID key, Supabase `auth.users.id` as a unique attribute, display name, language, department code + circonscription. In `app_private`, not `public` |
| `app_private.followed_deputies` | Followed deputies, one row per profile+deputy; cascades from the profile |
| `app_private.followed_themes` | Followed themes, constrained to the ten slugs in `api/themes_data.py`; cascades from the profile |
| `app_private.bookmarks` | Saved votes, one row per profile+vote; cascades from the profile |
| `app_private.notification_preferences` | Stored preferences only — **nothing is ever sent** (ADR-002 as narrowed by ADR-040: transactional auth mail only, and #359's alert hold stands) |
| `dossiers` | One row per legislature-17 dossier législatif (MON-243, ADR-035): AN title, procédure, derived `status` + raw `status_label`, `current_stage`, parcours date range, and `has_scrutins` — recomputed from `votes.dossier_id` on every run, and the only thing that decides whether a bill gets a public page |
| `dossier_actes` | The flattened acte parcours, one row per procedural step, `PRIMARY KEY (dossier_uid, acte_uid)`. The nesting lives in `parent_uid`/`depth`/`ordinal`, not in document structure. Upserted only; a vanished acte keeps its stale `last_seen_at` and is filtered out on read, as ADR-030 does for agenda items |
| `agenda_items` | Séance publique ODJ points (MON-210, ADR-030): one denormalized row per point, upserted only - never deleted. `dossier_id` joins `votes.dossier_id`. `last_seen_at` plus `reunion_etat`/`point_etat` (not `DELETE`) are how cancelled or dropped items are reflected. `summary_plain`/`theme` are the MON-211 one-liner, NULL by design for stub `objet`s and cleared by the upsert when `objet_hash` changes |

Important data quirks:
- `nonVotant` ≠ `abstention`: present in chamber but did not vote vs. formally abstained
- Yaël Braun-Pivet shows 100% presence — Présidente de l'AN, appears on every scrutin by design
- Production DB holds votes from `2025-07-01` (Supabase free tier); local dev can hold the full legislature from `2024-07-07`
- `votes.dossier_id` is sparse, and the sparsity is upstream and permanent (ADR-035, MON-242). The AN only began populating `objet.dossierLegislatif` on scrutins in **March 2026** - it is absent on every scrutin before that, so only ~74 dossiers in the legislature have a linkable scrutin at all. Never group votes by `dossier_id` to reconstruct a bill's history - see ADR-035. `votes.scrutin_kind` (`ensemble` | `motion` | `amendement` | `article` | `autre`, migration 012) is classified from `objet.libelle` at ingestion time: 96 % of the dossier-tagged scrutins are amendment or article votes, so a bill timeline collapses those into a count instead of listing them (ADR-035 §4). `ingest_votes.py`'s `backfill_scrutin_kinds()` fills any row the `--since` window never touched, classifying from `vote_title` with the same function - `titre` and `objet.libelle` are byte-identical on all 8 434 scrutins in the export, so there is no second implementation of the rules to drift.
The separate *corruption* (1 570 rows holding the Python `repr()` of the dict rather than its `dossierRef`, written before commit `7e29131` and left unhealed by the cron's 30-day `--since` window) is fixed: a one-off script, deleted once it had run, repaired them in prod on 2026-09-02, and `check_dossier_refs()` in `ingest_votes.py` now exits 1 if a future run writes non-conforming refs (MON-258).

---

## Environment

Copy `.env.example` to `.env` for local development:

```ini
DATABASE_URL=postgresql://monelu:monelu@localhost:5432/monelu
AN_API_BASE_URL=https://data.assemblee-nationale.fr
CORS_ORIGINS=*
# Phase 2 — required for POST /search
OPENAI_API_KEY=sk-...
GROQ_API_KEY=gsk_...
# Accounts (ADR-040) - optional; /account/* answers 503 while unset
SUPABASE_URL=https://<project-ref>.supabase.co
ACCOUNT_DATABASE_URL=postgresql://monelu_app_user.<project-ref>:<password>@<pooler-host>:6543/postgres
```

Production uses Supabase (managed Postgres + pgvector). Local uses Docker (`docker-compose.yml` starts Postgres 15 + pgAdmin 8).

---

## Deployment

Hosted on Railway. Every push to `master` triggers an auto-deploy, unless every changed file is under `ios/`: `railway.json` declares `watchPatterns` of `**` then `!/ios/**` (ADR-041 §3), and `tests/unit/test_ios_deploy_isolation.py` pins both that and `deploy.yml`'s matching `paths-ignore`. The image is built from `Dockerfile` (ADR-052): layers run from the base image to `requirements.txt` to the source, and `.dockerignore` is an allowlist, so a file the API reads at runtime must be added to both. Railway runs a Dockerfile service's start command without a shell, so `railway.json` wraps it in `/bin/sh -c`, and the image's `CMD` is the same command (`tests/unit/test_dockerfile.py`). It runs:
```
python scripts/migrate.py && exec uvicorn api.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'
```
To build and run it locally: `docker build -t monelu-api .` then `docker run -p 8000:8000 --env-file .env monelu-api`, with `DATABASE_URL` naming `host.docker.internal` instead of `localhost` to reach the Docker Postgres.

Health check: `GET /health` — returns DB status, record counts, `last_ingestion` timestamp, and dbt mart row counts (degrades gracefully if marts are absent), and `rag_staging_chunks` (MON-256).

**Moving to a new domain** takes two environment variables, not one (MON-254, MON-274): `FRONTEND_BASE_URL` on Railway (backend — the `GET /` redirect and every share URL) and `NEXT_PUBLIC_SITE_URL` on Vercel (frontend — `metadataBase`, canonicals, sitemap, robots, OG cards). Same origin under two names; the Vercel one is inlined at build time, so it only takes effect on the next build. Every frontend route builds its `alternates.canonical` from `canonicalUrl()` in `frontend/src/lib/site.ts` (MON-269), so the move carries the canonicals with it; `frontend/__tests__/app/canonical.test.ts` fails if a new `page.tsx` ships without one or hardcodes the origin instead. The only allowlisted exceptions are `~offline` (service-worker fallback) and `embed/votes/[id]` (already `robots: noindex`). The reuse-attribution line that `/donnees`, `/licence-donnees` and `/llms.txt` all print is `DATA_ATTRIBUTION` in the same file (MON-261) - it is built from `SITE_HOST`, so the move cannot leave the site asking reusers to credit a host it no longer answers on.

**The App Store badge turns on with one Vercel variable, after one file is committed** (#597).
`NEXT_PUBLIC_IOS_APP_STORE_ID` (the digits after `id` in the App Store URL) replaces the iPhone "arrive bientôt" message on the homepage section and `/application` with Apple's badge linking to `https://apps.apple.com/app/id<ID>`, and adds Safari's Smart App Banner (`smartAppBannerMetadata()` in `frontend/src/lib/appStore.ts`).
It is inlined at build time, so setting it takes a redeploy - and since Vercel only builds when `frontend/` changes (#356), a manual one.
The badge must be Apple's own unmodified artwork: commit the French black "Télécharger dans l'App Store" SVG from Apple's Marketing Tools at `frontend/public/badges/app-store-fr-black.svg` before setting the variable.
`frontend/scripts/app-store-badge-guard.mjs`, run from `next.config.mjs`, fails the build when the variable is set without that file or is not numeric.

**Account routes need two Railway variables and one database step** (#413, ADR-040): `SUPABASE_URL` (tokens are verified against its JWKS, so the Supabase project must use asymmetric JWT signing keys, not the legacy HS256 secret) and `ACCOUNT_DATABASE_URL` (the `monelu_app_user` role, after `ALTER ROLE monelu_app_user WITH LOGIN PASSWORD …`; through the Supavisor pooler the username is `monelu_app_user.<project-ref>`, not the bare role name - #422). Until all three are in place `/account/*` answers 503 and every public route is unaffected. The password is operator-managed: setting, verifying and rotating it is `docs/monitoring.md` section 6.

**Vercel only builds when `frontend/` changes** (#356).
The Vercel project's Root Directory is `frontend/`, and `ignoreCommand` in `frontend/vercel.json` runs `frontend/scripts/vercel-ignore-build.sh` - the repository copy overrides whatever the dashboard's Ignored Build Step field says, so the policy lives in git rather than drifting in project settings.
The script diffs `frontend/` against `VERCEL_GIT_PREVIOUS_SHA` (the branch's last successful deployment) and skips the deployment only when nothing under `frontend/` changed.
Vercel leaves that variable unset on a branch's first push, so without it production falls back to `HEAD^`, which a merge commit's first parent makes cover the whole PR, while a preview compares the whole branch against its merge base with `master` - `HEAD^` there would judge a branch on its tip commit alone.
A base that cannot be resolved, or a failed diff, builds.
That path set is complete because the frontend imports nothing from outside its own directory - the backend data it mirrors (`src/lib/departments.ts`, `src/lib/groups.ts`) are copies, so changing the backend side alone never changes what Vercel ships.
If the frontend ever starts reading a file outside `frontend/`, add that path to the script's `git diff` or the deployment will silently go stale.
Railway, dbt and the GitHub Actions workflows never read this file and are unaffected, and ISR revalidation through `/api/revalidate` is a runtime call rather than a deployment, so it is unaffected too.
`frontend/__tests__/scripts/vercel-ignore-build.test.ts` runs the real script against a throwaway git repository.

**Contact and English alias redirects** (MON-272): `/contact` is the single contact surface - who edits MonÉlu, how to report a data error, how to request an API key, press and research. The address itself is `CONTACT_EMAIL` in `frontend/src/lib/site.ts`, printed only by the three pages where a direct address is the point (`mentions-legales`, `confidentialite`, `accessibilite`); every other page links to `/contact` instead, so moving off the personal inbox is a one-line change. The conventional English paths agents and scanners probe before parsing navigation (`/about`, `/privacy`, `/terms`, `/legal`, `/api`, `/docs`, `/data`, `/methodology`, `/license`, `/accessibility`, `/deputies`) are 308 redirects declared in `frontend/next.config.mjs` - the French URL stays canonical. `/api` is exact-match only and does not shadow the `/api/revalidate`, `/api/oembed` or `/api/portraits/[id]` route handlers. `frontend/__tests__/app/alias-redirects.test.ts` fails if an alias points at a route that does not exist, stops being permanent, or starts shadowing a real page.

---

## Code Style

**Code carries no comments** (ADR-050). A decision goes to `docs/decisions.md` (ADR-051 holds the ones recovered from `api/`), an API field's meaning to its `Field(description=...)`, a hack to a GitHub issue, and a tautology nowhere. Directives (`noqa`, `pragma: allowlist secret`, `eslint-disable`, dbt `depends_on:`) and docstrings are not comments. `scripts/comments.py check` fails a file that gains a comment line and a file whose allowance in `comment-baseline.json` was not lowered after a deletion; it runs in pre-commit, `ci.yml` and `ios.yml`. `/delete-comment <area>` clears the rest, one area at a time.

Ruff is the single tool for lint and formatting (`ruff.toml`):
- Line length: 100
- `print()` allowed in `scripts/` and `rag/` (T201 ignored there), blocked elsewhere
- B008 ignored to allow FastAPI `Depends()` defaults
- Pre-commit hooks run automatically on `git commit`

### Dependency pinning convention

Across `requirements*.txt`: exact-pin (`==`) packages with a history of breaking
changes or where a newer version forced a downstream ceiling (e.g. `openai`,
`tiktoken`, `pgvector`); range-pin (`>=`) everything else. The same package must
use the same floor in every file it appears in (e.g. `groq>=0.11.0` everywhere) —
a mismatched floor between `requirements.txt` and `requirements-ingest.txt` is a
drift bug, not an intentional difference. No lockfiles are generated; each
`requirements-*.txt` documents intent, not a fully resolved dependency graph.

---

## Decisions Log

Key architectural choices made during the build and why. Consult this before proposing changes that touch these areas.

### 1. Railway + Supabase over self-hosted AWS

**Decision:** Host on Railway (API) + Supabase (PostgreSQL) rather than provisioning EC2 + RDS.

**Why:** Zero ops overhead. Railway auto-deploys on push, handles TLS and routing. Supabase provides managed PostgreSQL 15 with pgvector pre-installed and a generous free tier. At current scale (577 deputies, ~1 200 votes, ~715 k positions) there is no load that justifies the complexity and cost of a self-managed AWS stack. The original Terraform IaC modeled an Airflow+Spark architecture that was never built and was archived to `archive/infra-aws/`; a real AWS migration would start fresh with a state backend and an App Runner/ECS module for the FastAPI app.

### 2. No ORM — direct psycopg2

**Decision:** All DB queries use direct SQL via psycopg2 `RealDictCursor`, with no SQLAlchemy or other ORM.

**Why:** The queries are analytical (aggregate counts, filtered vote records, scorecard rankings) and benefit from explicit SQL. An ORM adds indirection without value here. Parameterized queries handle injection safety; `RealDictCursor` returns dicts directly, matching the JSON response shape without a mapping layer.

### 3. Kafka removed — batch over streaming

**Decision:** Kafka (MSK) was planned for a streaming ingestion phase but removed entirely. The MSK security group and module were deleted from `infra/`. There is no streaming pipeline.

**Why:** The Assemblée Nationale publishes vote data as daily ZIP exports, not a real-time stream. A daily GitHub Actions cron job (`ingest_prod.yml`, 06:00 UTC weekdays) is the correct unit of work. Adding Kafka would introduce broker management, consumer group state, and schema registry complexity for no latency benefit — the data source itself is not real-time. If the AN ever publishes a live API, this decision should be revisited.

### 4. Groq for RAG inference, OpenAI for embeddings

**Decision (revised 2026-09-04):** Embeddings use OpenAI `text-embedding-3-small`; inference uses Groq `openai/gpt-oss-120b`, with `openai/gpt-oss-20b` for routing and claim detection.

**Original decision:** inference used Groq `llama-3.3-70b-versatile`, with `llama-3.1-8b-instant` as the classifier.

**Why the provider split stands:** OpenAI embeddings are the quality baseline for French text and are cheap at this corpus size ($0.006 per full re-index). Groq inference is free-tier, significantly faster than OpenAI Chat, and adequate for civic Q&A at temperature=0.2. Separating the embedding and inference providers gives independent cost and quality control over each.

**Why the models changed:** Groq decommissioned both Llama models. There was no deprecation window visible to us - `/search`, `/verify` and the nightly summary backfill simply began returning 500s, and `/health` kept reporting `groq: ok` because it only checked that the API key was not a placeholder string. `tests/live/test_groq_contract.py` now asserts the configured models still exist; it is the only check in the repo that spends a real token. `/health` now probes Groq's model catalog (`api/groq_health.py`, GH #385), cached for 10 minutes and spending no inference quota: a rejected key or a model missing from the catalog reads `groq: failing` and flips `status`, while a probe that cannot reach Groq reads `unknown` and does not.

**The constraint this introduced:** gpt-oss are *reasoning* models, and Groq bills reasoning tokens against `max_tokens` **before** any content or tool call is emitted. Every token budget in the codebase was written against a non-reasoning model and is therefore suspect:
- Classifier calls set `reasoning_effort="low"` and a 512-token floor. At the inherited 32/64 the model spent the whole allowance thinking and returned no tool call, which Groq rejects as `tool_use_failed`.
- `LLM_MAX_TOKENS` (2048) is a *shared* ceiling for reasoning plus answer on the generation paths, not an answer-length budget. Measured spend on a realistic 5-chunk verify prompt is ~220 tokens.
- Tool calling is avoided for binary classification. `detect_claim` asks for one word of plain text: with a tool schema, gpt-oss-20b emitted enum values as parameter names and the call failed, which `detect_claim` swallows into `False` - a silent loss of the ADR-023 nudge. Reserve tool calls for genuinely structured output (`classify_intent`), not for one bit.

### 5. IVFFlat dropped; notable-deputy retrieval pin removed (MON-76)

**Decision (revised 2026-07-13):** the IVFFlat index was dropped (migration 003) — it had been built on an empty table (degenerate clustering) and at ~3.7k chunks an exact cosine scan is faster *and* exact. The notable-deputy retrieval pin was re-evaluated with a local MLflow run (pin-on vs pin-off, retrieval suite) and removed: pin-off matched pin-on on keyword_score (0.875 = 0.875) and scored *higher* on average top similarity (0.622 vs 0.571) — the exact cosine scan alone already ranks the deputy's own chunk first. See decision ADR-008 in `docs/decisions.md` for the full eval writeup.

**Original decision:** pgvector uses IVFFlat (not HNSW) with `ivfflat.probes=10`. A DB-backed map of indexed `notable_deputy` chunks pins the named deputy's chunk as the first result, bypassing the index.

**Why it existed:** At 3 741 chunks, IVFFlat had known recall gaps for high-profile deputies whose names appear across many chunks — the index could return a generic vote chunk instead of the deputy profile. The pin was a targeted workaround: it added one exact-match lookup before the vector search, cheaper than retuning the entire index.

**Why it's gone:** IVFFlat itself is gone (see above), so the recall gap the pin was compensating for no longer exists. `get_notable_deputy_ids()` / `detect_notable_deputy()` still live in `rag/chain/retriever.py` — they're used by `rag/chain/llm_router.py` to route deputy-specific questions to RAG instead of a ranking-intent SQL query, which is a routing concern, not a retrieval-ranking one.

### 6. dbt for the transform layer

**Decision:** Raw ingestion tables feed a dbt project (`transform/`) with staging → intermediate → marts layers. Marts are tested in CI on every PR.

**Why:** Clean separation between ingestion (idempotent upserts) and analytics (typed, tested, documented models). dbt provides lineage docs (auto-deployed to GitHub Pages), schema tests that block bad data from reaching the API, and a reproducible `dbt run` that can rebuild marts from scratch. The alternative — embedding business logic in the API queries — makes the queries fragile and untestable.

### 7. Supabase free tier data horizon

**Decision:** Production ingestion starts from `2025-07-01`, not from the legislature start date (`2024-07-07`).

**Why:** Supabase free tier has a 500 MB database limit. The full legislature from 2024-07-07 exceeds this. Local dev uses Docker and can hold the full dataset. If the production tier is upgraded, `make ingest-prod` can be run with an earlier start date to backfill — the upsert logic is idempotent.

### 8. Upsert-only ingestion

**Decision:** All ingestion scripts use `INSERT ... ON CONFLICT ... DO UPDATE`. There are no `DELETE` statements in the pipeline.

**Why:** The AN open data portal is append-only in practice (votes are not retroactively removed). Upsert semantics make the pipeline safe to re-run at any time without data loss, simplifying the cron job — it does not need to track state between runs. If a vote record is corrected upstream, the next run overwrites it correctly.

**Correction horizon:** that guarantee only holds inside whatever `--since` window the run actually uses, and four different windows exist. The production cron (`ingest_prod.yml`) computes `--since` as today minus 30 days - the narrowest of the four. `make ingest-prod` passes a 90-day window (matching the "last 3 months" in the Common Commands table above). The scripts' own argparse defaults (`run_ingestion_prod.py`, `ingest_agenda.py`, `ingest_votes.py`, `generate_vote_summaries.py`) fall back to 365 days when `--since` is omitted entirely, which only happens for manual/local runs. In practice this means: an upstream correction to a vote or agenda record older than 30 days is never picked up by the daily cron. Catching it requires a manual `make ingest-prod` (90 days) or an explicit `--since` further back - the upsert logic is idempotent either way, so re-running with a wider window is always safe. Why the cron uses 30 days rather than the 90-day Makefile window is undocumented; it is not because corrections are assumed to stop after 30 days.
