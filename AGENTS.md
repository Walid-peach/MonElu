# AGENTS.md

MonÉlu: FastAPI API (`api/`), ingestion scripts (`scripts/`), dbt (`transform/`), RAG (`rag/`), Next.js (`frontend/`) and SwiftUI (`ios/`) for the votes of the French Assemblée nationale.
Run `make check` before you finish.
Under `ios/`, read `ios/CLAUDE.md` first.

## Workflow

- The backlog is GitHub Issues in `Walid-peach/MonElu`; Linear links are historical.
  The `/solve-issue`, `/top-issues`, `/plan-epic`, `/diagnose`, `/po-agent` skills carry the conventions.
- A PR that changes what a user sees (`frontend/` or `ios/`) embeds light and dark screenshots published with `scripts/pr-screenshots.sh`.
- Operator runbooks (deploys, domain move, secrets, monitoring) are in `docs/deployment.md` and `docs/monitoring.md`.
