# Target architecture V

V is the architecture MonÉlu builds toward, recorded in [ADR-054](../decisions.md#adr-054---target-architecture-v-agreed-layer-verdicts-with-f-as-its-compatible-successor) on 2026-12-18.
It came out of a six-phase architecture challenge that started from the maps and audits in this folder.
The architecture is approved; launch is not, and waits on the launch gates in ADR-054 §15.

## The picture

```mermaid
flowchart TB
    iphone["iPhone app<br/>page store: opened screens readable 7 days, dated<br/>read origin from configuration"]
    browser["Browser<br/>static pages, D-cookie on the signed-in part"]
    checker["External checker<br/>API, website, freshness: run, release, vote"]

    subgraph cf["Cloudflare"]
        edge["Proxy and public edge cache<br/>allowlisted public responses, stale-if-error<br/>private responses never cached"]
        site["Static site<br/>prerendered pages carry their data"]
    end

    api["FastAPI on Railway<br/>/v1, waiting pool, GZip<br/>chat in the request, capped<br/>$10 AI ledger before each call"]
    batch["Daily batch, B3<br/>Assemblée data to a candidate<br/>validate, then publish one release in one transaction"]
    an["Assemblée open data"]
    db[("Supabase<br/>Postgres: whole legislature, releases, last_release_id, release_deletions<br/>Auth: email codes and Sign in with Apple")]
    ext["Groq and SES<br/>AI answers, sign-in mail"]
    f["F, later: R2 read models<br/>same contract, release ids"]

    iphone -->|"/v1"| edge
    browser --> site
    browser -->|"sign-in, public API"| edge
    edge --> api
    an --> batch
    batch -->|"publish changed rows"| db
    batch -->|"static export after publish"| site
    api --> db
    api --> ext
    checker -.-> edge
    batch -.->|"when F's trigger fires"| f
```

Dashed arrows are watching or later steps.
The only way data reaches readers is the daily batch publishing one validated release.

## What each layer holds

| Layer | Verdict |
|-------|---------|
| 1 iOS | Persistent page store; screens already opened stay readable offline 7 days, dated |
| 2 Edge and domain | Own domain on Cloudflare; proxy and public edge cache are launch requirements, after trusted client addresses and the cache allowlist |
| 3 Accounts | Optional; Supabase Auth with Sign in with Apple and email codes; SES preferred; Turnstile; follows stay on the device |
| 4 API | One FastAPI on Railway; waiting pool; GZip; `/v1`; rate limits that do not treat one address as one reader; an identifier shipped to clients labels traffic and never selects a rate-limit bucket; credentialed CORS only on the website's session and account routes |
| 5 Slow work | Chat and verify in the request, capped with `Retry-After`; no queue |
| 6 Database | Supabase, whole legislature; Pro when the billing average nears 450 MB or a disk peak nears 70% |
| 7 Ingestion | B3 publication with releases, `last_release_id` and `release_deletions`; freshness read from `ingestion_runs` and `releases` after the cutover; dbt kept; RAG published apart |
| 8 AI | Groq behind a durable ledger that keeps reserved plus spent at or under $10 a month |
| 9 Web | Static site on Cloudflare from one bulk export after publication |
| 10 Monitoring | External checker and a freshness address with three signals |

## F stays reachable

F adds immutable read models on R2 that survive an outage of the API, the database, or both.
V holds four rules from day one so that F is an addition, not a rebuild: published reads are the API's own response models, every published read carries a release id, the read origin is configuration, and a first-time client can find a fallback origin without the API.

## Launch gates

| Gate | Passes when |
|------|-------------|
| 1 B3 publication | Passed in phase 5 |
| 2 Storage | Billing average and disk peak inside the margins of layer 6 |
| 3 D-cookie | Sign-in, refresh races, cold-tab recovery and logout pass on real Supabase in Safari and Chrome |
| 4 Static site | Under 16,000 files, vote URLs shareable, crawlers served from cache, pages complete with the API off, rollback rehearsed |
| 5 iPhone on 4G | Cold first open p95 under 1 s and cached open p95 under 300 ms, measured apart |
| 6 Capacity | 13 requests a second for three hours, zero 5xx and zero 429 to readers, shared carrier addresses included |
| 7 Budget | At most $30 a month on Free and $55 on Pro, the $10 AI ceiling absolute in either case |
