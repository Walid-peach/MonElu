# Architecture map and audit

Two self-contained HTML pages that describe MonÉlu's architecture and challenge it.
Open either file in a browser: no build step, no server.
Mermaid loads from jsDelivr, with unpkg as a fallback; offline, each diagram shows its source instead.

Both were produced on 2026-12-09 from a read-only review of `master@9a845207`.
No application code was changed to make them.

## The pages

| File | What it holds |
|------|---------------|
| [`architecture-map.html`](architecture-map.html) | Five tabs: system topology, sign-in and request sequences, web layers, iOS layers, data model with the web and iOS field mismatches. Diagrams pan and zoom; clicking a box cites the files behind it. |
| [`architecture-audit.html`](architecture-audit.html) | A component-by-component audit, what breaks first, web vs iOS drift, the latency and security tax, today's cost, Options A, B and C at today's budget, Option D for 10k to 100k users, a comparison matrix and three zero-cost wins. |

Published copies, private to the owner on claude.ai:

- Map: https://claude.ai/artifact/UXrdoNN9AJrUVL26xbJeRz
- Audit: https://claude.ai/artifact/G3BMZQezwNRAvzxyDxAkgP

## Where the analysis stands

The audit's verdict is Option A now (static site on a CDN plus the existing API on the same domain), then Option B's iOS offline pieces, with Option C held behind a trigger.
Option D is where that path ends up once traffic justifies the paid tiers.

The three zero-cost wins are not implemented yet:

1. Make the public pool in `api/db.py` wait for a connection instead of raising `PoolError`, and add `GZipMiddleware` in `api/main.py`.
2. Add `stale-while-revalidate` and `stale-if-error` in `api/cache_headers.py`, and let the iOS services fall back to `URLCache` on a network error.
3. Give the website's server-side fetches an API key in `frontend/src/lib/api.ts`, and raise the anonymous limit on cacheable GETs while keeping `/search` and `/verify` low.

## What is estimated

Costs are list prices, because no billing data was read.
Latency figures are p95 estimates for a reader in France.
Anything the code does not show is marked `[inferred]` on the pages, and estimates are marked `[est.]`.
Check those first when picking the work up again.

## Editing the pages

Each diagram is a Mermaid source string inside the page's script.
In the audit, the option diagrams sit between the `/*D*/` and `/*END*/` markers.
After an edit, check that every diagram still parses with `mermaid@10.9.1` before publishing.
