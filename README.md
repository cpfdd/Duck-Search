# Duck-Search

Duck-Search is a public-facing duck clue map with a protected operations backend for editing published locations, news evidence, and search status.

The project still keeps the original GEO event research engine modules for internal analysis, but the active public product surface is the Wuhan drifting duck search workflow.

## MVP Scope

- Initial demo scenario: Red Sea shipping risk.
- Initial event categories: conflict, maritime, disaster, infrastructure.
- Initial users: prediction-market researchers, Polymarket-style users, trading research teams, and risk analysts.
- Initial output: structured `Event Object`, object observations, timeline playback, candidate accept/reject controls, confidence fields, GeoJSON, related-market matching, and a simple internal dashboard.

## Repository Layout

```text
Duck-Search/
  backend/
    app/
      main.py
      models.py
      schemas.py
      routers/
        events.py
        markets.py
        objects.py
        research.py
        sources.py
        system.py
      services/
        connectors/
          gdacs.py
        confidence.py
        extractor.py
        geocoder.py
        llm.py
        matcher.py
        objects.py
        polymarket.py
        research_agent.py
        runtime_store.py
        source_refresh.py
        sources.py
        store.py
        system_status.py
      data/
        sample_events.json
        sample_objects.json
        sample_observations.json
        raw_sources.json
        source_registry.json
  frontend/
    src/
      App.tsx
      EventCard.tsx
      EventTimeline.tsx
      InternalDashboard.tsx
      MapView.tsx
      ObjectIcon.tsx
      main.tsx
      styles.css
      timelineTypes.ts
  docs/
    event_schema.md
    data_sources.md
    competitor_research.md
    mvp_plan.md
```

## Backend Quick Start

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Then open:

- `http://localhost:8000/health`
- `http://localhost:8000/v1/events`
- `http://localhost:8000/v1/events.geojson`
- `http://localhost:8000/v1/sources/candidates`
- `http://localhost:8000/docs`

## Frontend Quick Start

```bash
cd frontend
npm install
npm run dev
```

The frontend expects the backend at `http://localhost:8000`. The default route is a Polymarket research page that accepts a Polymarket event or market URL and calls `POST /v1/markets/analyze_polymarket_link`. After the market snapshot loads, the page can run a Research Job through `POST /v1/research/jobs` using either the deterministic mock provider or the controlled OpenAI live provider. The same page also loads recent Research Jobs from `GET /v1/research/jobs` so previous runs can be reopened. The internal operations dashboard remains available at `/dashboard` or `#dashboard`; it consumes `GET /v1/timeline`, `GET /v1/sources/candidates/queue`, and `GET /v1/sources/candidates/clusters`. Override with `VITE_API_BASE_URL` if needed.

## Research Agent Foundation

Phase 12 adds the backend contract for agent-style research without enabling
live web search by default. `POST /v1/research/jobs` runs a deterministic
`mock` provider against stored GEO events and returns structured findings,
evidence, citations, limitations, and job status.

Phase 13 adds a controlled OpenAI live provider. It uses the Responses API with
the `web_search` tool and normalizes URL citation annotations into the
project's own `ResearchCitation` records. Live calls are still disabled by
default; set `GEO_LIVE_LLM_ENABLED=true` and `OPENAI_API_KEY` before using
`provider: "openai"`. Gemini remains reserved for a later provider.

Phase 18 adds provider preflight checks before live calls. Use
`GET /v1/research/providers/{provider}/preflight` or the smoke script's
`--check-config` flag to confirm whether a provider is ready without printing
or exposing API keys.

Phase 19 adds a redacted OpenAI live smoke report tool. It records whether a
live smoke run was blocked, attempted, completed, or failed at
`backend/app/data/raw/openai_live_smoke_reports.json`. That path is ignored by
Git so runtime results and citations do not become fixture data.

Phase 20 adds a Research Brief output layer. Completed Research Jobs can now be
rendered as structured report JSON or Markdown through
`GET /v1/research/jobs/{job_id}/report` and
`GET /v1/research/jobs/{job_id}/report.md`.

Phase 21 adds a saved report registry. Research Briefs can now be frozen into
ignored local storage, listed, reopened, and rendered as Markdown from saved
report ids.

Phase 22 adds lightweight saved-brief review status. Saved reports can be
marked as `draft`, `ready`, `needs_update`, or `archived` with an optional
review note.

Phase 23 adds saved-brief filtering. `GET /v1/research/reports` accepts
`review_status`, `provider`, and `query` filters, and the frontend Saved briefs
list exposes the same controls.

Phase 24 centralizes the lightweight runtime JSON persistence used by Research
Jobs and saved Research Briefs in `backend/app/services/runtime_store.py`. This
keeps the current local MVP storage simple while making a later database
migration easier to reason about.

Phase 25 adds a lightweight system status surface. `GET /v1/system/status`
reports seed data counts, candidate queue counts, provider readiness, runtime
JSON file status, saved report counts, and recent Research Jobs. The frontend
research page displays the same status in a compact panel.

Phase 26 adds source refresh run history. Every `POST /v1/sources/refresh`
attempt records a completed or failed run at
`backend/app/data/raw/source_refresh_runs.json`, and
`GET /v1/sources/refresh/runs` exposes recent runs for the internal dashboard.

Phase 27 adds a lightweight batch refresh entrypoint. `POST
/v1/sources/refresh/batch` refreshes all enabled sources by default, or a
provided source id list, and returns completed and failed source results in one
response. `scripts/refresh_sources.py --all-enabled` uses the same service.

Phase 28 adds a source schedule plan view. `GET /v1/sources/schedule` explains
each registry source's refresh frequency, latest completed refresh, next
planned refresh, and whether it is currently due. This is a planning surface
only; it does not start a background scheduler.

Phase 29 adds scheduled refresh dry-run. `GET /v1/sources/refresh/dry-run`
returns which scheduled sources would refresh now, which would be skipped, and
the query/limit that would be used. It is read-only and never calls connectors.

Phase 30 adds scheduled refresh execution. `POST /v1/sources/refresh/scheduled`
runs the same due-source decision as the dry-run endpoint, refreshes only
sources marked due, and returns both the dry-run plan and the batch result. If
no source is due, it returns `executed_count=0` without calling connectors.

Phase 31 adds a scheduled refresh runner script. `scripts/run_scheduled_refresh.py`
calls the same scheduled execution service and exits nonzero if any due source
fails, which makes it suitable for Windows Task Scheduler, Linux cron, or a
future agent trigger.

Phase 32 adds source schedule health to system status. `GET /v1/system/status`
now includes source counts, due/manual/disabled/unknown-frequency counts,
recent refresh failures, and the next scheduled refresh time when available.

Phase 33 adds source automation readiness metadata. Source registry entries can
now declare whether they are `manual_only`, `scheduled_ready`, `scheduled`,
`paused`, or `blocked`, plus reliability tier, review requirement, and
automation notes. GDACS is marked `scheduled_ready` while its actual
`update_frequency` remains `manual` until an operator deliberately enables
scheduled fetching.

Phase 35 adds source activation preflight. `GET
/v1/sources/{source_id}/activation-preflight` and
`scripts/check_source_activation.py` check whether a source is ready to move
from ready to scheduled without writing registry files or calling connectors.

Phase 37 hardens the GDACS connector against truncated RSS responses. If a live
GDACS read ends with `IncompleteRead`, the connector keeps the downloaded bytes
and recovers complete `<item>` entries instead of failing the whole refresh.

Phase 38 adds a source activation proof command. `scripts/prove_source_activation.py`
refreshes a source once, then immediately runs activation preflight so an
operator can prove a ready source is safe to schedule in one step.

Phase 41 exposes the same activation proof workflow through `POST
/v1/sources/{source_id}/activation-proof`, allowing clients to run a controlled
refresh proof and receive the follow-up preflight result from the API.

Phase 42 connects that proof workflow to the frontend system panel. Source
activation diagnostic rows now include a `Run proof` action that calls the API,
shows the proof result, and refreshes system status after success.

Phase 43 adds the guarded schedule activation API and frontend action. After a
successful proof, the system panel can activate a source schedule through `PATCH
/v1/sources/{source_id}/schedule`; the backend still runs activation preflight
before writing `source_registry.json`.

Phase 44 adds a read-only scheduled refresh dry-run action to the main system
panel. Operators can inspect which sources are due and which will be skipped
before running any scheduled refresh execution.

Phase 45 adds guarded scheduled refresh execution to the main system panel.
After reviewing a dry-run plan, operators can run due scheduled sources through
`POST /v1/sources/refresh/scheduled` and see executed, skipped, failed, and
generated-candidate counts.

Phase 46 adds recent source refresh runs to the main system panel. Operators can
load `GET /v1/sources/refresh/runs` from the market workspace and inspect
recent success or failure records after scheduled refresh execution.

Phase 47 promotes accepted extraction candidates into the canonical event
surfaces. Accepted candidates now appear in `GET /v1/events`, event detail,
GeoJSON, timeline playback, system event counts, and market-event matching;
rejected candidates remain in raw/source review surfaces only.

Phase 48 adds event provenance for promoted candidates. Canonical events can
now carry raw source id, source metadata, candidate decision status, decision
reason, decision time, extraction confidence, and extraction notes; the
frontend event card shows this trace beside the normal sources.

Phase 49 carries the same provenance into Polymarket evidence items. Market
analysis responses now return candidate trace metadata for each matched event,
and the frontend evidence list shows the review status and raw source id for
auditable signals.

Phase 50 extends provenance into Research Jobs and saved Research Briefs. Mock
research evidence rows and report evidence rows now preserve canonical event
trace metadata, and the frontend research evidence cards show the same
review/raw-source chip used by market evidence.

Phase 51 adds provenance-aware event filters. `GET /v1/events`,
`GET /v1/events.geojson`, and `POST /v1/events/search_geo` can now filter by
`provenance_type`, `raw_id`, and `candidate_status`, making it easy to inspect
which canonical events came from accepted candidates or a specific raw source.

Phase 52 adds the same provenance filters to the internal dashboard. Operators
can now filter the map, timeline, event queue, and object layer by lineage,
candidate status, or raw source id directly from the UI.

Phase 53 adds a source-to-event audit view in the internal dashboard. Operators
can inspect each raw source's candidate, decision status, canonical event
promotion, object/observation counts, and current market-match coverage in one
place.

Phase 54 connects that audit view to Research Jobs and saved Research Briefs.
The dashboard now checks recent job evidence and saved brief evidence for raw
source provenance, then marks whether each source has reached the research
evidence layer.

Phase 55 adds research evidence drilldown to the audit view. Operators can
expand a raw source row to inspect the exact Research Job or saved brief
evidence claims, summaries, confidence, relevance, signal direction, event id,
and citation/source counts tied to that source.

Phase 56 extends the same drilldown into citations and source URLs. Each
expanded evidence row can now show its citation title, source name, source
type, link, snippet, and saved-brief source URL chips directly inside the audit
view.

Phase 57 adds source and evidence aging indicators to the audit view. Raw
sources, research evidence rows, and citations now show lightweight
fresh/current/stale/unknown freshness badges based on available published,
crawled, or citation timestamps.

Phase 58 adds refresh and review recommendations on top of those aging signals.
Source audit rows and research evidence rows now surface read-only next actions
such as use, monitor, refresh source, re-run research, verify manually, or run
research when evidence is missing.

Phase 59 wires source audit recommendations to controlled actions. Audit rows
now include an action button that can focus candidate review, open canonical
event detail, run a mock Research Job for accepted sources without evidence, or
call the existing source refresh APIs for stale sources.

Phase 60 adds an audit action trail. Controlled recommendation actions now
write completed or failed action logs through `POST /v1/audit/actions`, and
the Source Audit panel loads recent entries from `GET /v1/audit/actions`.

Phase 61 makes the action trail inspectable. `GET /v1/audit/actions` now
supports raw-source, action, and status filters, and the Source Audit panel can
filter recent logs and expand each row to inspect event/source/research ids and
stored metadata.

Phase 62 adds summary metrics for the same audit action trail. `GET
/v1/audit/actions/summary` returns total, completed, failed, raw-source,
action, status, and latest-action counts using the same filters as the log
list, and the Source Audit panel shows those metrics above recent actions.

Research Jobs are persisted to ignored local storage at
`backend/app/data/raw/research_jobs.json`, so local smoke runs and frontend
research runs remain available after a backend restart without committing
runtime output to Git.

Reserved environment variables for the live API phase:

```bash
GEO_LIVE_LLM_ENABLED=false
OPENAI_API_KEY=
GEO_OPENAI_MODEL=gpt-5-mini
GEO_OPENAI_API_BASE=https://api.openai.com/v1
GEMINI_API_KEY=
GEO_GEMINI_MODEL=
```

## Verification

Run these before pushing changes:

```bash
cd backend
.venv\Scripts\activate
pytest
```

```bash
cd ..
backend\.venv\Scripts\python.exe scripts\check_extraction_candidates.py
```

Smoke test the Research Job workflow without live API calls:

```bash
backend\.venv\Scripts\python.exe scripts\smoke_research_job.py --provider mock
```

Check OpenAI live provider configuration without running a paid API call:

```bash
backend\.venv\Scripts\python.exe scripts\smoke_research_job.py --provider openai --check-config
```

Run a live OpenAI smoke test only after configuring `backend/.env` with
`GEO_LIVE_LLM_ENABLED=true` and `OPENAI_API_KEY`:

```bash
backend\.venv\Scripts\python.exe scripts\smoke_research_job.py --provider openai --allow-live-openai --query "Will the Red Sea shipping crisis worsen this month?"
```

Record a redacted OpenAI live smoke report. Without `--allow-live-openai`, or
when preflight is not ready, this writes a blocked report instead of making an
API call:

```bash
backend\.venv\Scripts\python.exe scripts\openai_live_smoke_report.py --allow-live-openai --query "Will the Red Sea shipping crisis worsen this month?"
```

Fetch real GDACS RSS raw sources into an ignored local data file:

```bash
backend\.venv\Scripts\python.exe scripts\refresh_sources.py --source-id src_gdacs_rss --limit 10
```

Run only scheduled sources that are currently due:

```bash
backend\.venv\Scripts\python.exe scripts\run_scheduled_refresh.py --limit 10
```

Intentionally activate a ready source for scheduled fetching:

```bash
backend\.venv\Scripts\python.exe scripts\set_source_schedule.py --source-id src_gdacs_rss --update-frequency daily --automation-status scheduled --notes "Operator enabled daily GDACS refresh."
```

The activation command runs source activation preflight before writing
`source_registry.json` when enabling a scheduled frequency.

Check whether a source is ready before activating scheduled fetching:

```bash
backend\.venv\Scripts\python.exe scripts\check_source_activation.py --source-id src_gdacs_rss --update-frequency daily
```

Refresh once and immediately prove whether activation can pass:

```bash
backend\.venv\Scripts\python.exe scripts\prove_source_activation.py --source-id src_gdacs_rss --update-frequency daily --limit 5
```

Run the same proof through the API:

```bash
curl -X POST http://localhost:8000/v1/sources/src_gdacs_rss/activation-proof -H "Content-Type: application/json" -d "{\"update_frequency\":\"daily\",\"limit\":5}"
```

Activate a source schedule only after proof/preflight is ready:

```bash
curl -X PATCH http://localhost:8000/v1/sources/src_gdacs_rss/schedule -H "Content-Type: application/json" -d "{\"update_frequency\":\"daily\",\"automation_status\":\"scheduled\",\"automation_notes\":\"Operator enabled daily GDACS refresh.\"}"
```

`GET /v1/system/status` includes a `source_activation` block that aggregates
activation preflight readiness for sources marked `scheduled_ready` or
`scheduled`, so the frontend can show whether source automation is actually
ready before operators enable it. The block also includes per-source
activation details with blockers and warnings for quick diagnosis.

Refreshes maintain ignored local freshness state so candidate items can show
whether a raw source is `new`, `updated`, `seen`, or `unknown`.

```bash
cd frontend
npm audit --audit-level=moderate
npm run build
```

## First Four Weeks

1. Week 1: competitor table, source table, first event enum, annotation template.
2. Week 2: 100 manually reviewed event samples, schema, location-role rules, confidence rules.
3. Week 3: FastAPI prototype backed by JSON first, then PostgreSQL/PostGIS.
4. Week 4: internal dashboard, market-question matching demo, Red Sea scenario script.

## API Endpoints

- `GET /health`
- `GET /v1/audit/actions`
- `GET /v1/audit/actions/summary`
- `POST /v1/audit/actions`
- `GET /v1/events`
- `POST /v1/events/search_geo`
- `GET /v1/events/{event_id}`
- `GET /v1/events.geojson`
- `GET /v1/objects`
- `GET /v1/objects/{object_id}`
- `GET /v1/objects/{object_id}/observations`
- `GET /v1/timeline`
- `GET /v1/sources/registry`
- `GET /v1/sources/{source_id}/activation-preflight`
- `POST /v1/sources/{source_id}/activation-proof`
- `PATCH /v1/sources/{source_id}/schedule`
- `GET /v1/sources/schedule`
- `GET /v1/sources/refresh/dry-run`
- `POST /v1/sources/refresh`
- `POST /v1/sources/refresh/batch`
- `POST /v1/sources/refresh/scheduled`
- `GET /v1/sources/refresh/runs`
- `GET /v1/sources/raw`
- `GET /v1/sources/raw/{raw_id}`
- `GET /v1/sources/candidates`
- `GET /v1/sources/candidates/queue`
- `GET /v1/sources/candidates/clusters`
- `POST /v1/sources/candidates/{raw_id}/decision`
- `POST /v1/sources/extract`
- `POST /v1/markets/match_events`
- `POST /v1/markets/analyze_polymarket_link`
- `GET /v1/research/providers/{provider}/preflight`
- `POST /v1/research/jobs`
- `GET /v1/research/jobs`
- `GET /v1/research/jobs/{job_id}`
- `GET /v1/research/jobs/{job_id}/report`
- `GET /v1/research/jobs/{job_id}/report.md`
- `POST /v1/research/jobs/{job_id}/report/save`
- `GET /v1/research/reports`
- `GET /v1/research/reports/{report_id}`
- `GET /v1/research/reports/{report_id}.md`
- `PATCH /v1/research/reports/{report_id}/review`
- `GET /v1/system/status`

## What This MVP Does Not Do

- No automatic trading.
- No profit claims or buy/sell advice.
- No private or gray-market data sources.
- No global all-news coverage.
- No high-precision military targeting.
- No complex knowledge graph in the first pass.
