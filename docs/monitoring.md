# Monitoring setup (MON-99)

This repo now ships the code half of uptime/error monitoring: Sentry in the
API and frontend, and a real email alert on ingestion failure or stale data
(see `api/main.py`, `frontend/instrumentation-client.ts` /
`frontend/sentry.server.config.ts` / `frontend/sentry.edge.config.ts`, and
`.github/workflows/ingest_prod.yml`).

The uptime half is the external checker of section 3, which runs from this
repository. The rest is configured once, by hand:

## 1. Sentry (error tracking)

1. Create a free org/project at <https://sentry.io> — one project for the
   API (Python/FastAPI platform), one for the frontend (Next.js platform).
2. Set these as **Railway** environment variables (API project):
   - `SENTRY_DSN`
   - `SENTRY_ENVIRONMENT=production`
   - `SENTRY_TRACES_SAMPLE_RATE=0.1` (optional, defaults to `0.1`)
3. Set these as **Vercel** environment variables (frontend project):
   - `NEXT_PUBLIC_SENTRY_DSN`
   - `NEXT_PUBLIC_SENTRY_ENVIRONMENT=production`
   - `SENTRY_DSN` (server-side; can be the same DSN as the public one)
   - `SENTRY_ENVIRONMENT=production`
   - `SENTRY_ORG`, `SENTRY_PROJECT`, `SENTRY_AUTH_TOKEN` (build-time source
     map upload — generate the token under User Settings → Auth Tokens with
     `project:releases` and `org:read` scopes)
4. Redeploy both. Trigger a test error (e.g. a bad request) and confirm it
   shows up in each Sentry project with request context attached.

## 2. Ingestion failure email

Add these as **GitHub Actions repository secrets** (Settings → Secrets and
variables → Actions):

- `MAIL_SERVER`, `MAIL_PORT` — your SMTP provider (e.g. Gmail SMTP,
  SendGrid, or any transactional email provider)
- `MAIL_USERNAME`, `MAIL_PASSWORD` — SMTP credentials (for Gmail, use an
  [app password](https://myaccount.google.com/apppasswords), not your normal
  password)
- `NOTIFY_EMAIL_TO` — where alerts should land

Until these are set, the `Email failure alert` step in `ingest_prod.yml` is
skipped silently — the existing job-log `::error::` and step-summary output
still fire either way. Once set, a failed ingestion step *or* a `dbt source
freshness` failure (stale data past the thresholds in
`transform/models/staging/_sources.yml`) both trigger an email.

A run that takes too long also counts as a failure.
`Run ingestion` stops at 28 minutes and `Rebuild RAG index` at 16, both inside the job's 50.
A step past its own limit fails, so the dbt steps after it that run on `!cancelled()`, the cache revalidation and the alert still run, and GitHub marks the run as failed.
A job past its limit is only marked as cancelled, which is how the run of 25 December 2026 stopped without an alert.
If that still happens, or if someone cancels the run by hand, the two failure steps run on `cancelled()` too.

If the run's error says `the server sent a web page (Site en cours de maintenance) instead of the export`, the Assemblée's open-data site is down and nothing here needs fixing.
The run stays red because no data was published, and the existing data is left as it was.
The next daily run catches up, since each one reads the last 30 days; to catch up sooner, start the workflow by hand once <https://data.assemblee-nationale.fr> is back.

Since MON-250 the data-quality assertions no longer fail the job directly.
`dbt snapshot`, `dbt test`, `dbt source freshness` and the quiz vote_id
validation each run with `continue-on-error`, and a final `Data-quality gate`
step re-fails the job when any of them reports `failure`, naming which one in
the run summary.
The alerting is unchanged — `Notify failure` and `Email failure alert` still
fire, because the gate itself is what turns the job red.
What changed is that a failing assertion no longer skips the steps after it:
cache revalidation, the quiz gate and the database-size probe now run on every
attempt, which matters most during a recess, when `source freshness` errors on
the same stale data every single day.
The database-size probe stays outside the gate: a transient `/health` hiccup is
a monitoring gap, not an ingestion failure, and must not send a false
"ingestion failed" alert.
A failed cache revalidation **is** fatal, as of GH #352: the gate counts it
alongside the dbt assertions. It was warning-only when every page had an
hourly or sub-hourly fallback, so a missed purge cost minutes. Now that every
ISR interval is a one-day fallback and `/api/revalidate` is the only mechanism
that publishes ingested data to the site, a missed purge means a day of stale
pages — most likely from a broken `REVALIDATE_SECRET` or `FRONTEND_URL`, which
fails silently and identically every run until someone looks. The `curl`
retries three times first, so a red job here means the endpoint is genuinely
unreachable, not that one request blipped.
The same step in `summarize_backfill.yml` stays warning-only: that workflow is
a retry backstop, and a missed summary corrects itself within the one-day
fallback.
Note that since GH #353 the next ingestion run no longer covers for it: both
calls are *scoped* now, so an ingestion run that generated no summaries of its
own does not purge the summary caches.

Both revalidation steps print the scope they sent to the job summary — the data
families, and the number of scrutins and deputies named. A run whose scope reads
"nothing changed" purged nothing, which is the expected shape of a recess
weekday, not a fault. A run that reports a full purge did not manage to publish
a scope, which is the safe fallback but is worth looking at if it repeats.

### Reading past runs (#684)

Every run of `run_ingestion_prod.py` is a row of `ingestion_runs`, and every step it ran a row of `ingestion_run_steps`, so "the agenda step has failed three days running" is a query rather than an archaeology of workflow logs.
The last three runs, with their steps:

```sql
SELECT r.run_id, r.started_at, r.finished_at, r.status, r.cache_scope_summary,
       json_agg(json_build_object('step', s.step, 'status', s.status,
                                  'critical', s.critical, 'duration_s', s.duration_s,
                                  'rows_seen', s.rows_seen)
                ORDER BY s.finished_at) AS steps
FROM (SELECT * FROM ingestion_runs ORDER BY run_id DESC LIMIT 3) r
LEFT JOIN ingestion_run_steps s ON s.run_id = r.run_id
GROUP BY r.run_id, r.started_at, r.finished_at, r.status, r.cache_scope_summary
ORDER BY r.run_id DESC;
```

A run reads `partial` when a non-critical step failed and `failed` when a critical one did or the process stopped; a run still `running` with no process behind it is closed `failed` by the next run.
`rows_seen` on the agenda and dossiers steps is how many rows that run saw; `GET /agenda` shows what the latest succeeded agenda step with `rows_seen` above zero saw, or a later run.
Every run holds the ingestion advisory lock while it is open, so a feed started on its own (`python scripts/ingest_agenda.py`) while the daily job runs refuses to start with "another ingestion run holds the lock"; run it again once the job ends.
The same query is `LAST_RUNS_SQL` in `scripts/_runs.py`.

### Summary backfill generating nothing (GH #384)

`summarize_backfill.yml` used to report success every day while generating zero
summaries.
Per-vote failures are caught and logged at WARNING so one bad vote cannot abort
a backfill of a thousand, and the workflow parsed the resulting error count into
a step output it never asserted on, so six consecutive runs against an expired
Groq key went green while 1 243 votes sat unsummarized.
`check_summary_yield()` now exits 1 when the run attempted work and generated
nothing at all, which is the unambiguous shape: an expired or revoked key, a
decommissioned model (the 2026-09 outage in GH #351), or a Groq outage.
A partial failure stays green and is surfaced as a `::warning::` with the count:
those votes stay `summary_state = 'queued'` and are retried the next morning,
and a ratio guard like the ingestion parsers' `SKIP_RATE_THRESHOLD` would
redden a small daily backlog over one transient 429.
Diagnosing a red run: open the run log, and the repeated `[WARNING] Groq error:`
lines name the cause directly (`expired_api_key`, `model_decommissioned`, 429).
Replacing `GROQ_API_KEY` in the repository secrets is the usual fix; the backlog
drains on its own from the next scheduled run.

Every vote carries a `summary_state` (ADR-048, #681), and the job summary ends
with a table of votes per state.
A queued vote whose call keeps failing gains a `summary_attempts` each run, and
the run goes red once one reaches `MAX_SUMMARY_ATTEMPTS` (5); the error line
names the votes.
A rejected summary is never retried by a run.
After changing a summary prompt or model, queue the refusals again and let the
next run rewrite them:

```bash
python -m scripts.generate_vote_summaries --retry-rejected
```

Why each one was refused:

```sql
SELECT summary_rejection_reason, COUNT(*) FROM votes
WHERE summary_state = 'rejected' GROUP BY 1 ORDER BY 2 DESC;
```

### Orphaned RAG staging table (MON-256)

`/health` reports `rag_staging_chunks`. It is `null` almost always: the
`document_chunks_staging` table exists only while a full RAG rebuild is running.

A **number** means one of two things:

* a rebuild is in flight right now - normal during the 06:00 UTC window, ignore it;
* a rebuild was killed before it could clean up (only SIGKILL gets past the
  SIGTERM handler, so in practice a hard job kill), and the table is holding a
  second copy of the vectors - roughly 35-40 MB at ~5,900 chunks, against the
  Supabase free tier's 500 MB cap.

It self-heals: the next successful build recreates the table from scratch, so
the worst case is one day of doubled index storage. Nothing needs doing unless
the reading persists across a successful ingestion run, which would mean the
cleanup is not covering the real kill path (see ADR-037's revisit trigger).

To clear one by hand: `DROP TABLE IF EXISTS document_chunks_staging;` - but only
once you have confirmed no build is running, since dropping it mid-build aborts
that build (harmlessly: the live index is untouched either way).

The daily workflow's database-size step cannot catch this. It runs *after* the
RAG build, which drops and recreates the staging table, so yesterday's orphan is
already gone by the time the probe reads `/health`. The orphan is visible in the
window between two runs, to a human reading `/health`.

## 3. External checker (ADR-054 layer 10, #795)

ADR-054 makes monitoring an independent external checker that watches three things: API availability, website availability and one freshness address.
It runs as `.github/workflows/external_checker.yml`, a scheduled GitHub Actions workflow, so it sits outside Railway and Supabase and costs nothing on a public repository.
It is scheduled every 15 minutes (at :07, :22, :37 and :52), though GitHub runs it far less often (see Limits), and it runs `scripts/external_check.py`, which uses only the standard library and read-only `GET` requests to public addresses, and needs no new secret.

| Check | Address | Red when |
|---|---|---|
| API availability | `GET <api>/health` | no `200` or `207` after three tries 10 s apart |
| Website availability | `GET <website>/` | no `200` after three tries, or no website address configured |
| Freshness: `pipeline_run` | `GET <api>/health/freshness` | the signal is `stale` or `missing`, or the address cannot be read |
| Freshness: `publication` | same | same |
| Freshness: `latest_vote` | same | `stale` or `missing`; `recess` stays green |

A `207` from `/health` is a degraded service (Groq down, marts absent), which the body assertion of the old monitor reported; availability counts it as up.
The run summary holds the table above with every signal's source, moment and threshold.

### The freshness address

`GET /health/freshness` is unauthenticated, carries timestamps and thresholds only, and is `private, no-store`, so no cache keeps a copy past any threshold (`api/cache_headers.py`).
It answers `200` when every signal is `ok` or `recess`, `503` with `"status": "stale"` when one is not, and `503` with `"status": "unavailable"` when the database cannot be read.
The code is `api/freshness.py`.

| Signal | Reads | Threshold |
|---|---|---|
| `pipeline_run`, the last finished pipeline run | the last `succeeded` or `partial` row of `ingestion_runs` (#684) whose `ingest_votes` step succeeded; `deputies.ingested_at` only before migration 025 | a run finished since the last weekday 06:00 UTC slot, once that slot is 21 h overdue |
| `publication`, the last approved publication | `releases.published_at` once `releases` has a row; `deputies.ingested_at` until then | 7 days |
| `latest_vote`, the latest parliamentary vote | `MAX(votes.voted_at)` | 30 days, suspended from 15 July to 14 October (Paris) |

The run threshold follows the schedule of `ingest_prod.yml` (`0 6 * * 1-5`), so a weekend is never a missed run and one missed weekday run is red by 03:00 UTC the next day.
The 21 h grace is measured: between 30 October and 25 December 2026 GitHub started nearly every run 6 to 20 h after its 06:00 slot, so the first grace of 3 h was red on ordinary weekdays.
A test fails if the workflow's cron and `api/freshness.py` disagree.
A `partial` run counts as finished: it failed only non-critical steps and still published, and the daily job itself reports the failed step.
Only the daily pipeline runs `ingest_votes`, so an agenda or dossiers feed refreshed on its own (`run_alone` in `scripts/_runs.py`) never stands in for a missed pipeline.
Once `ingestion_runs` exists the ledger is the only source: with no pipeline row the signal is `missing`, never a legacy stamp.

`publication` reads `deputies.ingested_at` today because every successful run writes the published tables in place (rule 24).
At the B3 cutover (#796, #813) the first row of `releases` switches it to `releases.published_at` with no code change.
A run that changes nothing writes no release (ADR-054 §7), so #813 decides whether 7 days still fits a quiet stretch, or whether the signal should count a validated no-change run.

`latest_vote` stalls whenever the Assemblée does not sit.
The ordinary session runs from 1 October to 30 June, July usually holds an extraordinary session, and the Christmas break is under 30 days, so only the summer break needs the suspension.
Between 15 July and 14 October an old vote reads `recess`, which is green; from 15 October a vote older than 30 days is red again.

### Alerts

A red check fails the run, and GitHub notifies the account that last changed the workflow's cron line, by email if that account's Actions notifications are on.
When the `MAIL_*` and `NOTIFY_EMAIL_TO` secrets of section 2 are set, the workflow also sends the report by email, once when the verdict turns red and once when it turns green again, not on every red run.
It finds the previous verdict with `gh run list` and the workflow's own `GITHUB_TOKEN`.

### What to set up by hand

- Nothing is required: the API address defaults to `https://monelu-production.up.railway.app`, and the website address to the existing `FRONTEND_URL` secret.
- Check that your GitHub notification settings email you on failed workflow runs (Settings, Notifications, Actions).
- When the domain moves (#419), set the repository variables `CHECK_API_URL` and `CHECK_WEBSITE_URL` (Settings, Secrets and variables, Actions, Variables); they override both defaults.
- Run the workflow once by hand (Actions, External checker, Run workflow) after merging, and read its summary.

### Limits

- GitHub drops or delays most scheduled runs: in late December 2026 the last 16 were a median of 6.1 hours apart, and 7.5 hours at most, so an outage can go unreported for that long.
  A missed ingestion is red from 03:00 UTC the next day and may be reported as late as about 10:30 UTC.
  If the next ingestion succeeds before a check runs, the miss is never reported.
- GitHub disables scheduled workflows in a public repository after 60 days without a commit; re-enable it from the Actions tab if that happens.
- The checker and the daily ingestion both run on GitHub Actions, so an Actions outage silences both. `pipeline_run` turns red once Actions is back, but nothing reports during the outage itself.
  A free uptime monitor (UptimeRobot or Better Stack) on `GET /health/freshness` expecting `200` would cover that gap; it is optional and needs an account.

### Reading a red signal

- `pipeline_run` red: open the last `MonÉlu Production Ingestion` run. No run at all means the schedule stopped; a failed run names its step, and the `ingestion_runs` query in section 2 shows the history.
- `publication` red with `pipeline_run` green: runs finish but publish nothing. Before the cutover that means the deputies step stopped writing; after it, the publication gate refused every candidate.
- `latest_vote` red during the session: the votes feed returns nothing new, or the Assemblée has stopped sitting (a dissolution). Check the votes step's `rows_seen` and the Assemblée's agenda.
- All three freshness checks red with the API red: the API is down, and the freshness address is unreadable because of it.

### Optional: public status page

Both UptimeRobot and Better Stack offer a free public status page; it needs the optional uptime monitor above and an account.

## 4. User feedback triage (MON-101)

Every user signal lands in one generic `feedback` table (see
`data/migrations/005_feedback.sql`), discriminated by a `type` column:

- `type = 'chat'` — thumbs up/down on a RAG chat answer (MON-70). Payload:
  `{vote, question, answer, sources}`.
- `type = 'report'` — a "Signaler une erreur" report from a data page (MON-101).
  Payload: `{entity_type, entity_id, entity_label, page_url, message, email}`.

There is no dashboard yet — review is a weekly manual query. Run this against
prod Supabase to list the last week's feedback, newest first:

```sql
SELECT
  created_at,
  type,
  payload ->> 'entity_type' AS entity_type,
  payload ->> 'entity_label' AS entity_label,
  payload ->> 'vote'         AS chat_vote,
  left(coalesce(payload ->> 'message', payload ->> 'question'), 200) AS text,
  payload ->> 'email'        AS reply_to
FROM feedback
WHERE created_at >= now() - interval '7 days'
ORDER BY created_at DESC;
```

Error reports (`type = 'report'`) that carry a `reply_to` e-mail are the ones a
user expects a response to. Build a dashboard only once weekly volume makes the
manual query impractical.

## 5. Supporter API tier: bumping `rate_limit_multiplier` on payment (MON-190, ADR-029)

Per ADR-029: no Stripe/webhook billing is built until a real paying commercial
API customer exists. Until then, a heavy commercial user is moved to a paid
tier by hand, reusing MON-98's existing `api_keys.rate_limit_multiplier`
column and manual issuance flow. This is the runbook for that manual step.

### Step 1 — the customer pays

A commercial user asking for a higher rate limit is pointed at one of:

- **HelloAsso** (default) — the same donation link used on the `/couts`
  cost-transparency page. Fits a recurring or one-off contribution from an
  organisation comfortable giving through an association donation rail.
- **A one-off Stripe payment link**, for a business that needs a proper
  invoice/receipt HelloAsso doesn't produce. Create a single Stripe Payment
  Link by hand in the Stripe Dashboard for the agreed amount — no MonÉlu-side
  Stripe integration, webhook, or API key is involved. Delete or let the link
  expire after use.

Either way, payment confirmation is a manual check (HelloAsso dashboard /
Stripe Dashboard / bank statement) — there is no automated hook.

### Step 2 — issue or find their API key

If the customer already has a free-tier key (issued per the process on
`/developpeurs`, which routes the request through `/contact` — then a manual
row insert), skip to Step 3. Otherwise, issue one first:

```bash
# Generate a raw key and its sha256 hash (never store the raw key).
# Run in a shell with history disabled/cleared afterward, e.g. `set +o history` first.
python3 -c "import secrets, hashlib; raw = secrets.token_urlsafe(32); print('raw:', raw); print('hash:', hashlib.sha256(raw.encode()).hexdigest())"
```

```sql
INSERT INTO api_keys (key_hash, label, contact_email, rate_limit_multiplier)
VALUES ('<hash from above>', '<customer/org name>', '<their email>', 4);
```

Send the customer the raw key over a private channel (email) — it is never
recoverable from the database afterwards.

Issue a key only to a holder that keeps it on a server (ADR-054 §4, rule 37).
Never insert a row for an identifier that ships inside the website, the app or
any other client: it is public, and a recognised key puts every request that
carries it into one bucket, so every install would share one quota (#777).
Such an identifier labels traffic for metrics only, and the limiter treats a
request carrying it exactly like an anonymous one.

### Step 3 — bump the multiplier

`contact_email` is neither unique nor required, so confirm the exact row
first rather than matching on email alone:

```sql
SELECT id, label, contact_email, rate_limit_multiplier
FROM api_keys
WHERE contact_email = '<their email>' AND revoked_at IS NULL;
```

Once payment is confirmed, raise that key's multiplier by `id` (effective
limit is `base * rate_limit_multiplier`, see
`data/migrations/004_api_keys.sql`):

```sql
UPDATE api_keys
SET rate_limit_multiplier = <agreed multiplier>
WHERE id = <id from the SELECT above>;
```

Pick the multiplier by agreement with the customer (e.g. 10x-20x for a small
commercial integration); there is no fixed pricing tier table yet — this is
one-off, negotiated per customer, consistent with ADR-029 not building a
`plan` column. The in-process key cache (`api/auth.py`) picks up the change
within 5 minutes (`_CACHE_TTL_SECONDS`), no deploy needed.

### Step 4 — revoke on non-payment / offboarding

If a paid arrangement ends, either revoke the key entirely or drop it back to
the default multiplier. Again, confirm the `id` via the `SELECT` above first:

```sql
-- Revoke outright:
UPDATE api_keys SET revoked_at = now() WHERE id = <id>;

-- Or just drop back to the free-tier default:
UPDATE api_keys SET rate_limit_multiplier = 4 WHERE id = <id>;
```

## 6. Account database role: `monelu_app_user` (#422, ADR-040)

The account routes (`/account/*`) read and write personal data through a second connection pool that logs in as `monelu_app_user`, a non-owner role with no `BYPASSRLS`, so the migration 013 RLS policies actually apply.
Migration 013 creates that role `NOLOGIN`, so no credential for it ever lives in the repository.
Its password is operator-managed: set in Supabase by hand, stored in a password manager, and handed to the API through one Railway variable.

| Where | What |
|---|---|
| Supabase SQL Editor | `ALTER ROLE monelu_app_user WITH LOGIN PASSWORD '…'` - the only place the password is set |
| Railway, API service | `ACCOUNT_DATABASE_URL` - the only place the API reads it |
| Password manager | The only other copy |

Never paste the password into an issue, a PR, a chat, a log or a shell whose history is kept.
Generate it with `openssl rand -hex 32 | pbcopy`: hex needs no URL-encoding in the DSN, and piping to the clipboard keeps it off the screen.

### Connection string

Use the same Supavisor pooler host and port as `DATABASE_URL` (transaction mode, port 6543), with the project ref appended to the role name.
The pooler routes on that suffix; a bare `monelu_app_user` has no tenant to route to.

```
postgresql://monelu_app_user.<project-ref>:<password>@aws-1-eu-west-3.pooler.supabase.com:6543/postgres?sslmode=require
```

Transaction pooling is safe here because `api/db.py`'s `account_transaction()` never relies on session state: it sets the identity with `SET LOCAL app.user_id` and the statement timeout with `SET LOCAL`, both inside the request's own transaction.
Never point `ACCOUNT_DATABASE_URL` at the owner DSN - the owner bypasses RLS, and every account query would then run with no isolation at all.

### Verifying the role

Run from a normal terminal (not one whose output is shared), pasting the value of `ACCOUNT_DATABASE_URL`:

```bash
psql "<ACCOUNT_DATABASE_URL>" <<'SQL'
select current_user;
show is_superuser;
select count(*) from app_private.profiles;
select count(*) from public.vote_positions;
SQL
```

| Query | Expected | Proves |
|---|---|---|
| `current_user` | `monelu_app_user` | the pooler username format works |
| `is_superuser` | `off` | the session is not a superuser |
| `app_private.profiles` | `0` | RLS fails closed when no `app.user_id` is set |
| `public.vote_positions` | `permission denied for table vote_positions` | the role holds nothing in `public` beyond `SELECT` on `deputies` and `votes` |

Check the role's flags from the owner side, in the Supabase SQL Editor:

```sql
SELECT rolname, rolsuper, rolbypassrls, rolcanlogin FROM pg_roles WHERE rolname = 'monelu_app_user';
```

Expected: `false | false | true`.
Run this as the owner, not as the role: on 2026-09-27 the same query run as `monelu_app_user` through the pooler returned no row at all, while the owner saw the expected flags, so the role-side result proves nothing either way.

Then `curl -i https://monelu-production.up.railway.app/account/me` without a token must answer 401, not 503.

### Rotating the password

1. Generate a new password as above and store it in the password manager.
2. Run the `ALTER ROLE … WITH LOGIN PASSWORD` in the Supabase SQL Editor.
3. Update `ACCOUNT_DATABASE_URL` in Railway, which redeploys the API.
4. Re-run the verification above.

Between steps 2 and 3, a new connection with the old password fails, so account routes may answer 503 for the length of a deploy; public routes use the owner pool and are unaffected.
Do steps 2 and 3 back to back.
Rotate after any suspected exposure, and whenever someone who held the password loses access.

### Disabling account routes in an emergency

`ALTER ROLE monelu_app_user NOLOGIN;` refuses every new login as the role, but a connection the API already holds stays open.
Unset `ACCOUNT_DATABASE_URL` in Railway as well: the redeploy drops the held connections, and from then on `/account/*` answers 503 while the rest of the API keeps serving.

## 7. Install-flow counters and the Android trigger (#598, ADR-041 §2)

ADR-041 keeps Android on the website and its installable web app until Android visitors exceed half the iPhone app's weekly active devices (App Store Connect, App Analytics) for two consecutive months.
The Vercel plan does not record custom analytics events, so the install flow is counted first-party, in `install_event_counts` (`data/migrations/014_install_events.sql`).
Each row is a Paris day, an event, a coarse platform (`android`, `ios` or `other`, worked out in the browser) and a count; nothing about the visitor is stored, so there is nothing to export or delete for anyone.

| Event | Sent when |
|---|---|
| `install_section_tap` | The homepage "MonÉlu sur votre téléphone" install link or `/application` link is tapped |
| `menu_entry_tap` | The mobile Menu "MonÉlu sur votre téléphone" entry is tapped |
| `install_prompt_available` | The browser offers installation (`beforeinstallprompt`), once per session, on any page |
| `install_prompt_shown` | The browser's install window opens from the `/application` button, counted when it opens |
| `install_prompt_accepted` / `install_prompt_dismissed` | The visitor answers that window (an unanswered window counts only as shown) |
| `app_installed` | The browser fires `appinstalled`, whatever started the install (button, browser menu, Chrome's own hint) |
| `app_store_badge_tap` | The App Store badge is tapped (only once `NEXT_PUBLIC_IOS_APP_STORE_ID` is set) |
| `standalone_visit` | A browsing session runs as the installed web app (sent once per session) |

Weekly totals, newest week first:

```sql
SELECT
  date_trunc('week', day)::date AS week,
  event,
  platform,
  sum(count) AS total
FROM install_event_counts
WHERE day >= (now() AT TIME ZONE 'Europe/Paris')::date - interval '10 weeks'
GROUP BY 1, 2, 3
ORDER BY 1 DESC, 2, 3;
```

Reading it against the trigger:

- Read the `android` rows for the trigger: installed-app sessions and installs also happen on iPhone (home-screen web apps) and on desktop, under `ios` and `other`.
- `standalone_visit` on `android` per week is the number of sessions in the installed web app on Android, the closest Android-side counterpart to the iPhone app's weekly active devices.
  It counts sessions, not devices, so it overstates people who open the app several times a week; read it as an upper bound.
- `app_installed` per week, set against `install_section_tap + menu_entry_tap`, shows whether the entry points lead anywhere.
  `install_prompt_shown / install_prompt_available` is how often an offered install gets as far as the window, and `install_prompt_accepted / install_prompt_shown` is the acceptance rate of windows opened.
- The trigger itself compares all Android visitors to the website, which these counters do not measure.
  That number comes from Vercel Web Analytics page views broken down by operating system, which the Hobby plan does record once Web Analytics is enabled for the project in the Vercel dashboard (in October 2026 the API reported it as not enabled).
- Note the comparison on the first of each month; the trigger needs two consecutive months above half before ADR-041 is revisited.
- Every figure is a floor and can be gamed: ad blockers, offline taps and private browsing (no session storage, so no `standalone_visit` or `install_prompt_available`) lose counts, and the endpoint is anonymous, so anyone can add counts within its 20-per-minute per-IP limit.
  Treat a sudden jump as suspect and check it against `app_installed` and the Vercel page views before acting on it.

## 8. The AI spend ledger (#802, ADR-054 §8)

Every model call reserves its maximum cost in `ai_spend_months` before it is sent, and the month's reserved plus spent can never pass $10.
Migration 027 creates the tables; the Railway start hook applies it with the others.
Run the commands below with `DATABASE_URL` pointing at the database you mean to read, from the repository root.

```bash
python -m rag.ai_ledger status
```

`status` prints the month's ceiling, spend, open reservations, calls charged at their maximum and refusals.
Open reservations older than a few minutes belong to a process that died mid-call; they stay counted at their maximum until swept.

```bash
python -m rag.ai_ledger sweep
```

`sweep` charges every reservation older than 15 minutes at its maximum, which moves it from reserved to spent without changing what the ceiling sees.
It never releases one by age.

```bash
python -m rag.ai_ledger reconcile usage.jsonl
```

`reconcile` lowers calls charged at their maximum to what the provider billed.
Each line of the file is one request from the provider's usage record: `{"request_id": "...", "prompt_tokens": 0, "completion_tokens": 0}`.
`request_id` is either MonÉlu's call id, which every request sends as `X-Client-Request-Id`, or the provider's own request id.
Both counts must be present, integers and not negative; an embeddings call needs only `prompt_tokens`.
A record that misses one is rejected and reported, and its call keeps its maximum, as does a call with no record at all.
A call reconciles once: a second record for it changes nothing.

When the ceiling is reached, chat and verify answer 503 with `Retry-After` until the next month, the summary jobs stop early, and every civic read keeps working.
The refusals behind the 95% objective, per day and purpose:

```sql
SELECT day, purpose, refusals FROM ai_spend_refusals ORDER BY day DESC, purpose;
```

Prices live in `PRICES` in `rag/ai_ledger.py`, in dollars per million tokens; a model missing from it is refused, so a model change must add its price first.
