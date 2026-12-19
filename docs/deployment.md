# Deployment

How the API, the website and the account routes are deployed and configured.
Moved from the root agent instructions; nothing here is checked by a test unless it names one.

Hosted on Railway. Every push to `master` triggers an auto-deploy, unless every changed file is under `ios/`: `railway.json` declares `watchPatterns` of `**` then `!/ios/**` (ADR-041 §3), and `tests/unit/test_ios_deploy_isolation.py` pins both that and `deploy.yml`'s matching `paths-ignore`. The image is built from `Dockerfile` (ADR-052): layers run from the base image to `requirements.txt` to the source, and `.dockerignore` is an allowlist, so a file the API reads at runtime must be added to both. Railway runs a Dockerfile service's start command without a shell, so `railway.json` wraps it in `/bin/sh -c`, and the image's `CMD` is the same command (`tests/unit/test_dockerfile.py`). It runs:
```
python scripts/migrate.py && exec uvicorn api.main:app --host 0.0.0.0 --port $PORT --no-proxy-headers
```
Uvicorn reads no proxy header (#776, ADR-054 §2): a caller writes the left part of `X-Forwarded-For`, and Railway publishes no fixed range for its edge, so `--forwarded-allow-ips` cannot name it.
`api/client_address.py` takes the client address from `X-Real-IP`, which Railway's edge sets to the address it accepted the connection from, and from `CF-Connecting-IP` only when that address is in Cloudflare's published ranges (`CLOUDFLARE_NETWORKS`, from https://www.cloudflare.com/ips).
The anonymous rate limits key on that address, and `TrustedClientMiddleware` puts it, with the scheme from `X-Forwarded-Proto`, on every request.
Those headers are trusted only on a Railway deployment (`RAILWAY_SERVICE_ID` set) with no TCP proxy (`RAILWAY_TCP_PROXY_PORT` unset): a TCP proxy hands a caller's raw headers to the container, so adding one makes the API key every client on the TCP peer and log an error.
Off Railway (`docker run`, a local uvicorn) the client is the TCP peer and the scheme is the connection's own.
The API service is the only service in its Railway project, so no other service on the private network can set `X-Real-IP`; a new service there would be trusted the same way.
When Cloudflare changes its ranges, update `CLOUDFLARE_NETWORKS`; `tests/unit/test_client_address.py` pins the behavior, not the list.
To build and run it locally: `docker build -t monelu-api .` then `docker run -p 8000:8000 --env-file .env monelu-api`, with `DATABASE_URL` naming `host.docker.internal` instead of `localhost` to reach the Docker Postgres.

Health check: `GET /health` — returns DB status, record counts, `last_ingestion` timestamp, and dbt mart row counts (degrades gracefully if marts are absent), and `rag_staging_chunks` (MON-256).

**Moving to a new domain** takes two environment variables, not one (MON-254, MON-274): `FRONTEND_BASE_URL` on Railway (backend — the `GET /` redirect and every share URL) and `NEXT_PUBLIC_SITE_URL` on Vercel (frontend — `metadataBase`, canonicals, sitemap, robots, OG cards). Same origin under two names; the Vercel one is inlined at build time, so it only takes effect on the next build. Every frontend route builds its `alternates.canonical` from `canonicalUrl()` in `frontend/src/lib/site.ts` (MON-269), so the move carries the canonicals with it; `frontend/__tests__/app/canonical.test.ts` fails if a new `page.tsx` ships without one or hardcodes the origin instead. The only allowlisted exceptions are `~offline` (service-worker fallback) and `embed/votes/[id]` (already `robots: noindex`). The reuse-attribution line that `/donnees`, `/licence-donnees` and `/llms.txt` all print is `DATA_ATTRIBUTION` in the same file (MON-261) - it is built from `SITE_HOST`, so the move cannot leave the site asking reusers to credit a host it no longer answers on.

**Every public route also answers under `/v1`** (#791, ADR-054 layer 4).
`api/versioning.py` hands `/v1<path>` on as `<path>` before any other middleware reads it, so both spellings share one route, one rate-limit bucket and one `Cache-Control` decision; `/health`, `/docs`, `/redoc` and `/openapi.json` stay unversioned, and `/v1/health` is a 404.
`tests/unit/test_versioned_paths.py` walks the OpenAPI route list to prove it.
Today's paths keep answering until installed app builds have moved to `/v1`, with the minimum version raised in `GET /app/config` (ADR-041 §5).

**Moving the API is one setting per client** (#791, ADR-054 §16).
The website reads its API origin from `NEXT_PUBLIC_API_URL` on Vercel, through `frontend/src/config/api.ts`, which holds the only default; set it and rebuild, since it is inlined at build time.
The iPhone app reads `MONELU_API_BASE_URL`: `ios/Configs/Debug.xcconfig` names the Railway host for Simulator and device builds, and `ios/Configs/Release.xcconfig`, which archives use, holds the public origin, empty until `api.<domain>` exists (#419).
A Release build refuses an empty, non-https or Railway origin (rule 26), so no archive, TestFlight included, can carry the Railway host into a binary that could be promoted to the App Store.
`tests/unit/test_api_origin_config.py` fails when an API hostname appears anywhere else in `frontend/src` or `ios/`.
Serving the API on `api.<domain>` beside the Railway hostname waits on the domain (#419).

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
