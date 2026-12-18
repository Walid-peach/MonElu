# Architecture maps and audits

The target these reviews led to is [`target-v.md`](target-v.md), recorded as ADR-054 in `docs/decisions.md` on 2026-12-18.
Where the maps, audits or wins below disagree with ADR-054, ADR-054 governs: for example, the static site no longer has a server to hold a secret API key.

Two independent reviews of MonÉlu's architecture, each with a map and an audit.
Both were made on 2026-12-09 from a read-only review of `master@9a845207`, by two separate sessions.
They agree on the direction but not on every number, so they are kept side by side as inputs to the architecture challenge rather than as a verdict.
Open any file in a browser: no build step, no server.
Mermaid loads from a CDN; offline, each diagram falls back to its source or to built-in cards.

## The pages

| Set | File | What it holds |
|-----|------|---------------|
| 1 | [`architecture-map-1.html`](architecture-map-1.html) | Five tabs: system topology, sign-in and request sequences, web layers, iOS layers, data model with the web and iOS field mismatches. Clicking a box cites the files behind it. |
| 1 | [`architecture-audit-1.html`](architecture-audit-1.html) | Component audit, what breaks first, web vs iOS drift, latency and security tax, cost today (~$16 a month with the Apple fee), Options A, B and C at today's budget, Option D for 10k to 100k users, comparison matrix, three zero-cost wins. |
| 2 | [`architecture-map-2.html`](architecture-map-2.html) | Interactive map of the same system, with its own layer and request views. |
| 2 | [`architecture-audit-2.html`](architecture-audit-2.html) | "Principal Architecture Audit & FinOps Blueprint": a 10x spike timeline, eight component verdicts, failure-mode stress tests, web vs iOS drift (12 DTO mismatches), cost (~$8.10 a month without the Apple fee), Options A, B and C, three immediate wins. It links to `architecture-map-2.html`. |

Set 1 came from the `architecture-analysis` branch.
Set 2 came from the `docs/architecture-map-and-audit` branch, where the files sat at the repository root.

Published copies of set 1, private to the owner on claude.ai:

- Map: https://claude.ai/artifact/UXrdoNN9AJrUVL26xbJeRz
- Audit: https://claude.ai/artifact/G3BMZQezwNRAvzxyDxAkgP

## Where the two sets agree

Both say: Option A now (static site behind a CDN, the existing API on the same domain), then Option B's iOS offline pieces, with Option C held behind a trigger.
Set 1 adds Option D, the design that path reaches once traffic justifies paid tiers.

## Where they differ

- Monthly cost: ~$16 in set 1 (includes the Apple Developer fee) against ~$8.10 in set 2 (infrastructure and AI only).
- Set 2 raises findings set 1 does not: `--forwarded-allow-ips='*'` in the `Dockerfile` lets a client spoof `X-Forwarded-For` and dodge the rate limits on the AI endpoints, 12 type mismatches from the hand-written `frontend/src/lib/api.ts`, a composite `GET /deputies/{id}/profile` endpoint, and a privacy page that lists fewer browser storage keys than the code writes.
- Set 1 has the 10k to 100k scaling model and its triggers; set 2 has none.

## Zero-cost wins, not implemented yet

Merged from both sets:

1. Stop trusting every forwarded IP (set 2): key rate limits on a header only a trusted proxy can set.
2. Give the website's server-side fetches an API key in `frontend/src/lib/api.ts`, and take `/deputes` off `force-dynamic` (both sets).
3. Make the public pool in `api/db.py` wait for a connection instead of raising `PoolError`, and add `GZipMiddleware` in `api/main.py` (set 1).
4. Add `stale-while-revalidate` and `stale-if-error` in `api/cache_headers.py`, and let the iOS services fall back to `URLCache` on a network error (both sets).

## What is estimated

Costs are list prices, because no billing data was read.
Latency figures are p95 estimates for a reader in France.
Set 1 marks anything the code does not show as `[inferred]` and estimates as `[est.]`; set 2 does not mark them.
Check those first when picking the work up again.

## Editing the pages

Each diagram is a Mermaid source string inside the page's script.
In `architecture-audit-1.html`, the option diagrams sit between the `/*D*/` and `/*END*/` markers.
After an edit, check that every diagram still parses with `mermaid@10.9.1` before publishing.
