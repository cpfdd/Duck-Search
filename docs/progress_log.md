# Progress Log

This file records implementation milestones for GEO Event Engine. Each entry
summarizes what changed, why it matters, and how it was verified.

## 2026-05-21: Initial MVP Scaffold

Commit: `796abaf Initial GEO Event Engine MVP scaffold`

What changed:

- Created the repository structure for backend, frontend, docs, and scripts.
- Added a FastAPI backend with event, GeoJSON, and market matching routes.
- Added a React/Vite frontend with an internal dashboard.
- Added 30 seed demo events in `backend/app/data/sample_events.json`.
- Added initial docs for event schema, source research, competitor research,
  and MVP plan.

Why it matters:

- Turned the intern MVP document from concept into a runnable project.
- Established the first closed loop: seed events -> API -> dashboard.

Verification:

- Backend sample data validated.
- Backend API tests passed.
- Frontend build passed.

## 2026-05-21: Standard Dev Verification Workflow

Commit: `f563d72 Add standard dev verification workflow`

What changed:

- Added frontend dependency lockfile and build workflow.
- Upgraded the frontend toolchain to pass audit checks.
- Documented backend and frontend verification commands.

Why it matters:

- Made the project easier to verify before pushing changes.
- Reduced avoidable drift between local development and GitHub state.

Verification:

- `npm run build` passed.
- Backend tests passed.
- npm audit was clean after dependency upgrade.

## 2026-05-21: Map UI and Object Layer

Commit: `a7fa0b1 Update frontend map UI and object layer`

What changed:

- Reworked the dashboard into a dark operational map style matching the
  reference project in the workspace.
- Added local Leaflet map assets.
- Added event object extraction in the frontend.
- Displayed affected objects and extracted entities as map object icons.
- Added an object list panel and object chips in event details.

Why it matters:

- Moved the frontend from a simple event list into a more realistic internal
  intelligence console.
- Made the product direction clearer: the map is for event-object reasoning,
  not just news dots.

Verification:

- `npm run build` passed.
- Frontend served Leaflet assets locally.
- Backend event API continued returning 30 events.

## 2026-05-22: Draggable Timeline Playback

Commit: `f40221c Add draggable timeline playback`

What changed:

- Added a draggable timeline component.
- Made active map events depend on the selected timeline cursor.
- Dimmed future timeline nodes.
- Added object trail and interpolated object movement in the frontend.

Why it matters:

- Proved the intended user interaction: drag through time and watch events and
  objects change.
- Exposed the need for a real backend object-observation model instead of
  frontend-only inference.

Verification:

- `npm run build` passed.

## 2026-05-22: Object Observation Data Contract

Commit: `550cecb Add object observation data contract`

What changed:

- Added backend model enums for `GeoObjectType` and `SourceType`.
- Added Pydantic schemas for `RawSourceItem`, `GeoObject`,
  `ObjectObservation`, and `TimelineBundle`.
- Extended `GeoEvent` with `object_ids` and `observation_ids`.
- Updated `docs/event_schema.md` with the event/object/observation/source
  relationship.
- Added `docs/implementation_breakdown.md` to turn the MVP document into
  concrete implementation phases.
- Added `backend/pytest.ini` so pytest only collects the intended test suite.
- Added a schema test proving an object observation can be represented in a
  timeline bundle.

Why it matters:

- Establishes the core semantic layer for entity state over time.
- Separates persistent object identity from time-varying observations.
- Prepares the backend for real timeline APIs and evidence-backed object
  movement.

Verification:

- `backend`: `python -m pytest` passed with 6 tests.
- `frontend`: `npm run build` passed.
- `scripts/check_sample_data.py` validated 30 sample events.

## 2026-05-22: Observation Sample Data

Commit: `2606ac9 Add sample object observations`

What changed:

- Added `scripts/generate_sample_observations.py` to deterministically derive
  sample objects and observations from `sample_events.json`.
- Added `backend/app/data/sample_objects.json` with 40 normalized demo objects.
- Added `backend/app/data/sample_observations.json` with 78 object observations.
- Added `backend/app/services/objects.py` to load objects, load observations,
  filter observations, and build a `TimelineBundle`.
- Extended sample data validation to check object IDs, observation IDs,
  event coverage, and evidence text.
- Added tests proving that every demo event is covered by at least one
  observation and that timeline bundles attach object and observation links
  back to events.

Why it matters:

- Converts the data contract into actual sample data.
- Gives the timeline a backend-ready object/observation dataset instead of
  relying only on frontend inference.
- Establishes the repeatable generation path for demo data before real source
  ingestion begins.

Verification:

- `backend`: `python -m pytest` passed with 8 tests.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.

## 2026-05-22: Timeline API

Commit: `97b4d87 Add timeline API endpoints`

What changed:

- Added `backend/app/routers/objects.py`.
- Added `GET /v1/objects` with optional object type and text query filters.
- Added `GET /v1/objects/{object_id}`.
- Added `GET /v1/objects/{object_id}/observations`.
- Added `GET /v1/timeline` returning the backend `TimelineBundle`.
- Mounted the new router in `backend/app/main.py`.
- Updated the README endpoint list.
- Added API tests for object list, filtering, object detail, object observations,
  missing object 404 handling, full timeline bundle, and timeline time-window
  filtering.

Why it matters:

- Makes the object/observation dataset reachable through the API.
- Creates the backend contract the frontend timeline can consume in Phase 4.
- Moves object movement from a local frontend inference toward an
  evidence-backed backend timeline.

Verification:

- `backend`: `python -m pytest` passed with 14 tests.
- `frontend`: `npm run build` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.

## 2026-05-22: Frontend Timeline API Integration

Commit: `47dfd79 Connect frontend to timeline API`

What changed:

- Added frontend timeline bundle types matching the backend `TimelineBundle`.
- Changed the dashboard data source from `GET /v1/events` to `GET /v1/timeline`.
- Replaced frontend-only object extraction in the map and object panel with
  backend `GeoObject` and `ObjectObservation` data.
- Removed the obsolete frontend object extraction module so the UI has one
  object source of truth.
- Made map object tracks interpolate between real observation coordinates.
- Updated event detail object chips to use linked observations.
- Updated README notes so the frontend contract points at `/v1/timeline`.

Why it matters:

- Connects the backend object-observation model to the visible product.
- Makes timeline playback evidence-backed instead of UI-only inference.
- Prepares the frontend for the next step: real source ingestion producing
  persistent objects and observations.

Verification:

- `frontend`: `npm run build` passed.
- `backend`: `.venv\Scripts\python.exe -m pytest` passed with 14 tests.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.

## 2026-05-22: Source Candidate Extraction Pipeline

Commit: `08274d6 Add source candidate extraction pipeline`

What changed:

- Added `ExtractedEventCandidate` to the backend schema.
- Added three demo `RawSourceItem` records in `backend/app/data/raw_sources.json`.
- Replaced the extractor placeholder with a deterministic rule-assisted
  source-to-candidate extraction service.
- Added source endpoints:
  `GET /v1/sources/raw`, `GET /v1/sources/raw/{raw_id}`,
  `GET /v1/sources/candidates`, and `POST /v1/sources/extract`.
- Added `scripts/check_extraction_candidates.py`.
- Added `docs/annotation_template.md` for human review.
- Updated README, event schema docs, and implementation breakdown.

Why it matters:

- Starts the actual data-production path: raw source text can now become a
  reviewable event/object/observation candidate.
- Keeps candidate extraction separate from production demo timeline data.
- Preserves raw source evidence so observations can be audited before release.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest` passed with 19 tests.
- `frontend`: `npm run build` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 3 raw sources and 3
  extraction candidates when run with the backend virtual environment.

## 2026-05-23: Lightweight Candidate Promotion

Commit: `73583ad Add lightweight candidate promotion`

What changed:

- Added `CandidateDecision`, `CandidateDecisionRequest`, and
  `CandidateQueueItem` schemas.
- Added `backend/app/data/candidate_decisions.json` with simple accepted and
  rejected demo decisions.
- Added `GET /v1/sources/candidates/queue`.
- Added `POST /v1/sources/candidates/{raw_id}/decision`.
- Updated `/v1/timeline` so accepted candidates are merged into timeline
  events, objects, observations, and raw sources.
- Kept rejected candidates out of the map/timeline while leaving them visible
  in the candidate queue.
- Updated extraction validation and docs for the lightweight promotion flow.

Why it matters:

- Creates the first end-to-end loop from raw source to candidate to timeline.
- Avoids building a heavy review product before the core data path is proven.
- Makes accept/reject behavior explicit and testable.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest` passed with 23 tests.
- `frontend`: `npm run build` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 3 raw sources and 3
  extraction candidates, including 1 accepted candidate.

## 2026-05-23: Candidate Queue UI

Commit: `704d27c Add candidate queue UI`

What changed:

- Added frontend candidate queue types.
- Added a `candidates` tab to the right-side dashboard panel.
- Loaded `GET /v1/sources/candidates/queue` in the frontend.
- Added Accept and Reject buttons that call
  `POST /v1/sources/candidates/{raw_id}/decision`.
- Refreshes `/v1/timeline` after a decision so accepted candidates appear on
  the map and timeline.
- Added candidate status, confidence, source title, event type, location,
  object count, and observation count to the UI.

Why it matters:

- Makes the lightweight candidate promotion flow visible and usable.
- Keeps review intentionally small: one queue, two actions, immediate timeline
  refresh.
- Lets the user see how raw-source candidates move into the product without a
  heavy review system.

Verification:

- `frontend`: `npm run build` passed.
- `backend`: `.venv\Scripts\python.exe -m pytest` passed with 23 tests.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 3 raw sources and 3
  extraction candidates, including 1 accepted candidate.

## 2026-05-23: GDACS Source Connector

Commit: `cdcacbb Add GDACS source connector`

What changed:

- Added a source registry with GDACS RSS Alerts as the first real public
  connector.
- Added `GET /v1/sources/registry`.
- Added `backend/app/services/connectors/gdacs.py`.
- Added `scripts/fetch_gdacs_sources.py` to fetch live GDACS RSS alerts into
  an ignored local raw-source JSON file.
- Updated raw source loading so optional fetched GDACS items are merged with
  demo raw sources when present.
- Extended candidate extraction to use source metadata coordinates and GDACS
  disaster event types.
- Added connector parser tests that do not require live network access.
- Updated README and implementation breakdown for the source connector path.

Why it matters:

- Moves the project from demo-only raw sources toward real public ingestion.
- Keeps live fetch output out of committed fixtures while still making it
  available to the existing candidate queue.
- Establishes the pattern for future connectors: registry entry, fetcher,
  parser, tests, and candidate reuse.
- Avoids relying on an API that requires approval before a developer can run
  the MVP locally.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest` passed with 28 tests.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/fetch_gdacs_sources.py --limit 5` fetched 5 live GDACS RSS alerts
  into ignored local raw-source storage.
- `scripts/check_extraction_candidates.py` validated 8 raw sources and 8
  extraction candidates, including 1 accepted candidate, after the live fetch.
- `frontend`: `npm.cmd run build` passed.

## 2026-05-23: Source Refresh Entry

Commit: `243c6c0 Add source refresh entry`

What changed:

- Added `SourceRefreshRequest` and `SourceRefreshResult` schemas.
- Added a backend refresh service that dispatches configured source connectors.
- Added `POST /v1/sources/refresh`.
- Added `scripts/refresh_sources.py` as the generic source refresh command.
- Updated the GDACS fetch script to reuse the same refresh service.
- Added a candidate-panel refresh button that calls the backend refresh API and
  reloads the candidate queue and timeline.
- Updated README and implementation breakdown for the refresh flow.

Why it matters:

- Turns real-source ingestion into a repeatable operation instead of a one-off
  script.
- Keeps the design light while creating the natural place for future connector
  scheduling.
- Lets a developer or dashboard user refresh source data and immediately see
  new extraction candidates.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest` passed with 30 tests.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 8 raw sources and 8
  extraction candidates, including 1 accepted candidate.
- `scripts/refresh_sources.py --source-id src_gdacs_rss --limit 5` fetched 5
  live GDACS RSS alerts and generated 5 candidates.
- `scripts/fetch_gdacs_sources.py --limit 5` remained compatible and reused
  the refresh service.
- `frontend`: `npm.cmd run build` passed.

## 2026-05-23: Source Freshness Labels

Commit: `0bceada Add source freshness labels`

What changed:

- Added local seen-state tracking for refreshed raw source IDs.
- Added stable content hashing so repeated source items can be labeled `seen`
  and changed items can be labeled `updated`.
- Added freshness counts to source refresh results.
- Added freshness fields to candidate queue items.
- Updated the candidate panel with freshness badges, fetch counts, and last
  seen time.
- Updated README, implementation breakdown, and extraction validation.

Why it matters:

- Prevents repeat RSS refreshes from looking like brand-new candidate evidence.
- Keeps deduplication intentionally lightweight while the project is still
  JSON-backed.
- Creates a clean bridge toward database-backed source history later.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest` passed with 30 tests.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 8 raw sources and 8
  extraction candidates, including 1 accepted candidate.
- First live `scripts/refresh_sources.py --source-id src_gdacs_rss --limit 5`
  run marked 5 GDACS items as `new`.
- A second live refresh of the same source marked the same 5 GDACS items as
  `seen`.
- `frontend`: `npm.cmd run build` passed.

## 2026-05-25: Realistic Object Icons

Commit: `37988a0 Replace object letters with icons`

What changed:

- Replaced letter-based object markers with SVG object icons.
- Added shared frontend object icon rendering for the map, object list, and
  event detail object chips.
- Added distinct icons for vessels, ports, corridors, facilities, energy
  assets, weather systems, conflict zones, logistics nodes, transport routes,
  market topics, source actors, and unknown objects.
- Added label-aware icon selection so aircraft-like labels can render as an
  aircraft icon even before a dedicated aircraft object type exists.

Why it matters:

- Makes the dashboard more readable at a glance.
- Moves object visualization closer to real operational map conventions.
- Avoids forcing users to decode one-letter object abbreviations.

Verification:

- `frontend`: `npm.cmd run build` passed.

## 2026-05-25: Candidate Evidence Clustering

Commit: `b366605 Add candidate evidence clustering`

What changed:

- Added `CandidateEvidenceCluster` to the backend schema.
- Added deterministic candidate clustering by event type, date, location text,
  and coordinate bucket.
- Added `GET /v1/sources/candidates/clusters`.
- Added evidence group cards to the frontend candidate panel.
- Updated extraction validation so every raw source candidate must appear in a
  cluster.
- Updated README and implementation breakdown.

Why it matters:

- Starts event-level deduplication without introducing a heavy review system or
  database migration yet.
- Lets the dashboard show when multiple source items appear to support the
  same candidate event.
- Preserves the existing accept/reject flow while adding a better evidence
  view above individual raw-source candidates.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest` passed with 32 tests.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `frontend`: `npm.cmd run build` passed.

## 2026-05-25: Polymarket Research Page

Commit: `d06c529 Add Polymarket research page`

What changed:

- Added Polymarket URL parsing for event and market links.
- Added a Polymarket Gamma API reader and market normalization service.
- Added `POST /v1/markets/analyze_polymarket_link`.
- Added market evidence ranking that compares Polymarket market text with
  stored GEO events.
- Added a market research result with YES price, GEO estimated probability,
  evidence list, confidence, direction, and analysis notes.
- Changed the default frontend route into a Polymarket research page.
- Preserved the internal event operations dashboard at `/dashboard` and
  `#dashboard`.

Why it matters:

- Moves the product from an internal data console toward the final user-facing
  prediction-market research workflow.
- Connects real market metadata, event evidence, map context, and a directional
  research conclusion in one screen.
- Keeps the product safely in research mode: no automatic trading, no buy/sell
  advice, and no private data dependency.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest` passed with 35 tests.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `frontend`: `npm.cmd run build` passed.

## 2026-05-25: Research Backend Foundation

Commit: `c299899 Add research backend foundation`

What changed:

- Added Research Job schemas for request, job status, result, finding,
  evidence, and citation records.
- Added a lightweight LLM provider configuration module with reserved OpenAI
  and Gemini environment variables.
- Added `backend/.env.example` for future live provider configuration.
- Added a deterministic mock research agent that matches stored GEO events and
  returns structured findings, evidence, citations, and limitations.
- Added `POST /v1/research/jobs`, `GET /v1/research/jobs`, and
  `GET /v1/research/jobs/{job_id}`.
- Added tests for job creation, retrieval, input validation, missing jobs, and
  rejecting live providers during this foundation phase.
- Updated README and implementation breakdown docs for the new research
  backend contract.

Why it matters:

- Creates the backend place where live web search and LLM calls will plug in
  without forcing them into the Polymarket route directly.
- Keeps Phase 12 deterministic and testable while preserving clear failure
  behavior for unsupported live providers.
- Establishes the evidence/citation shape needed for future real-source
  research results.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest` passed with 40 tests.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `frontend`: `npm.cmd run build` passed.

## 2026-05-25: OpenAI Live Research Provider

Commit: `ecea762 Add OpenAI live research provider`

What changed:

- Added controlled support for `provider: "openai"` in Research Jobs.
- Added local `.env` loading for backend live-provider configuration.
- Added OpenAI Responses API payload generation with the `web_search` tool.
- Added structured JSON output requirements for summary, findings, evidence,
  directional signal, confidence, and limitations.
- Added URL citation annotation normalization into `ResearchCitation`.
- Added evidence-to-citation mapping by source URL.
- Kept live calls disabled by default through `GEO_LIVE_LLM_ENABLED=false`.
- Updated `backend/.env.example`, README, and implementation breakdown docs.
- Added tests for disabled live mode, missing API key, unimplemented Gemini,
  and mocked OpenAI response normalization.

Why it matters:

- Moves the project from a mock research skeleton toward real current-world
  information retrieval.
- Keeps API cost, network dependency, and citation quality explicit instead of
  hidden inside the Polymarket analysis path.
- Establishes the provider pattern needed for additional research backends
  later.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest` passed with 43 tests.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `frontend`: `npm.cmd run build` passed.

## 2026-05-25: Frontend Research Job Integration

Commit: `bdb53e2 Connect frontend to research jobs`

What changed:

- Added frontend Research Job types for results, findings, evidence, and
  citations.
- Added a Research Job panel to the Polymarket research page.
- Added a provider switch for deterministic mock research vs OpenAI live
  research.
- Added a user-triggered `POST /v1/research/jobs` call after a Polymarket
  analysis is loaded.
- Displayed Research Job summary, directional signal, findings, evidence,
  clickable citation links, and limitations.
- Kept live LLM calls behind the backend provider configuration rather than
  exposing API keys in the browser.
- Updated README and implementation breakdown docs.

Why it matters:

- Connects the user-facing Polymarket workflow to the agent/research backend.
- Turns Phase 13's backend capability into a visible product feature.
- Keeps live research explicit and reviewable, with citation links shown to the
  user.

Verification:

- `frontend`: `npm.cmd run build` passed.
- `backend`: `.venv\Scripts\python.exe -m pytest` passed with 43 tests.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.

## 2026-05-25: Research Job Smoke Workflow

Commit: `a171243 Add research job smoke workflow`

What changed:

- Added `scripts/smoke_research_job.py`.
- Added a default mock-provider smoke test for the Research Job workflow.
- Added an explicit `--allow-live-openai` guard before OpenAI live smoke tests
  can run.
- Added concise terminal output for job id, status, provider, signal,
  confidence, findings, evidence, and citation count.
- Added optional JSON output for inspecting the full Research Job payload.
- Updated README and implementation breakdown docs with mock and live smoke
  commands.

Why it matters:

- Gives the project a repeatable way to verify the agent/research path without
  starting the frontend or manually clicking through the app.
- Prevents accidental paid OpenAI calls while still making live verification
  easy once the API key is configured.
- Creates a clean operational check before making Research Jobs persistent or
  more autonomous.

Verification:

- `scripts/smoke_research_job.py --provider mock` completed a mock research
  job with 2 findings, 3 evidence items, and 3 citations.
- `backend`: `.venv\Scripts\python.exe -m pytest` passed with 43 tests.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `frontend`: `npm.cmd run build` passed.

## 2026-05-26: Research Job Persistence

Commit: `f0c5f9d Add research job persistence`

What changed:

- Added a JSON-backed Research Job store.
- Persisted Research Job `running`, `completed`, and `failed` states.
- Stored runtime job output in ignored local storage at
  `backend/app/data/raw/research_jobs.json`.
- Updated Research Job list and detail lookups so they can reload jobs from
  disk.
- Added a test proving a job can be created, written to disk, memory-cleared,
  and loaded again through the API.
- Updated README and implementation breakdown docs.

Why it matters:

- Research runs no longer disappear just because the backend process restarts.
- Live OpenAI smoke results can be inspected after the run instead of existing
  only in memory.
- Keeps the MVP lightweight while preserving a clean migration path to a
  database-backed job table later.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest` passed with 44 tests.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `frontend`: `npm.cmd run build` passed.

## 2026-05-26: Frontend Research History

Commit: `ef09276 Add frontend research history`

What changed:

- Added frontend typing for Research Job requests.
- Loaded recent Research Jobs from `GET /v1/research/jobs`.
- Added a compact recent-run list inside the Research Job panel.
- Added a refresh action for reloading Research Job history.
- Added click-to-open behavior that restores a selected job result.
- Inserted newly completed Research Jobs at the top of the local history list.
- Updated README and implementation breakdown docs.

Why it matters:

- Makes the Research Job persistence visible in the product, not just the API.
- Lets users compare or revisit previous mock/OpenAI research runs without
  rerunning analysis.
- Creates the first useful history workflow before adding heavier saved-report
  or database features.

Verification:

- `frontend`: `npm.cmd run build` passed.
- `backend`: `.venv\Scripts\python.exe -m pytest` passed with 44 tests.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Frontend Source Refresh Runs

Commit: `f1e5614 Add frontend source refresh runs`

What changed:

- Added a read-only `Runs` action to the main system status panel.
- Wired the action to `GET /v1/sources/refresh/runs?limit=5`.
- Added busy and error states for loading recent refresh runs.
- Displayed recent run source id, status, fetched count, generated candidate
  count, error text, and completed time.
- Made failed runs visually distinct from completed runs.
- Reloaded recent runs after scheduled refresh execution.
- Updated README and implementation breakdown docs.

Why it matters:

- Operators can now inspect recent source refresh history from the main UI.
- Scheduled refresh execution results are no longer only transient; the next
  refresh history load shows the persisted run records.
- Failure reasons become visible without opening the internal dashboard or
  runtime JSON files.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 70
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Frontend Scheduled Refresh Execution

Commit: `b57d258 Add frontend scheduled refresh execution`

What changed:

- Added a `Run due refresh` action inside the system panel dry-run result.
- Wired the action to `POST /v1/sources/refresh/scheduled`.
- Added busy and error states for scheduled refresh execution.
- Displayed executed, skipped, failed, and generated candidate counts after
  execution.
- Updated the displayed dry-run plan from the scheduled refresh response.
- Refreshed system status after execution.
- Updated README and implementation breakdown docs.

Why it matters:

- Operators can now move from planning to execution without leaving the main
  UI.
- The flow still makes dry-run review the first step and disables execution
  when nothing is due.
- Execution results are visible immediately, including failed refresh count and
  generated candidate count.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 70
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Frontend Scheduled Refresh Dry Run

Commit: `8fd5643 Add frontend scheduled refresh dry run`

What changed:

- Added a read-only `Dry run` action to the main system status panel.
- Wired the action to `GET /v1/sources/refresh/dry-run?limit=10`.
- Added busy and error states for scheduled refresh planning.
- Displayed due and skipped counts after a successful dry run.
- Displayed the first scheduled-source plan rows, including whether each source
  would refresh or be skipped.
- Updated README and implementation breakdown docs.

Why it matters:

- Operators can now inspect scheduled refresh impact from the main UI before
  running any refresh execution.
- The action is deliberately read-only, so it does not fetch external source
  data or write runtime state.
- This makes the next step, guarded scheduled refresh execution from the UI,
  safer and easier to reason about.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 70
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Guarded Source Schedule Activation

Commit: `0a8e9d2 Add guarded source schedule activation`

What changed:

- Added source schedule update frequency and request schemas.
- Added `PATCH /v1/sources/{source_id}/schedule`.
- Required activation preflight readiness before scheduled hourly/daily/weekly
  writes are allowed.
- Returned 409 with blocker details when activation preflight blocks a schedule
  update.
- Added backend tests for successful guarded activation and blocked activation.
- Added frontend schedule activation after a ready source activation proof.
- Added busy, error, and success states for frontend schedule activation.
- Updated README and implementation breakdown docs.

Why it matters:

- Source automation can now be turned on from the API and UI without bypassing
  the proof/preflight gate.
- A blocked activation does not modify `source_registry.json`.
- This closes the loop from diagnosis, to proof, to guarded schedule activation.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 70
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Frontend Source Activation Proof Action

Commit: `d6628a3 Connect frontend activation proof action`

What changed:

- Added frontend typing for source activation proof API responses.
- Added a `Run proof` action to source activation diagnostic rows in the
  system status panel.
- Wired the action to `POST /v1/sources/{source_id}/activation-proof`.
- Added busy, error, and result states for proof execution.
- Displayed proof readiness plus fetched, new, seen, and generated candidate
  counts after success.
- Refreshed system status after a successful proof run.
- Updated README and implementation breakdown docs.

Why it matters:

- Operators can now run the activation proof workflow from the frontend instead
  of switching to a script.
- The action still uses the strict backend proof path, so connector failures and
  preflight blockers surface directly.
- This is a practical bridge between source diagnostics and future source
  automation controls.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 68
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Source Activation Proof API

Commit: `880309f Add source activation proof API`

What changed:

- Added `SourceActivationProofRequest`.
- Added `POST /v1/sources/{source_id}/activation-proof`.
- Reused the existing activation proof service so the endpoint refreshes once
  and then runs activation preflight.
- Mapped unknown sources to 404, disabled/unsupported sources to 400, and
  refresh failures to 502.
- Added backend endpoint coverage for successful proof creation with a fake
  GDACS fetcher.
- Added backend coverage for rejecting unknown sources.
- Updated README and implementation breakdown docs.

Why it matters:

- Activation proof is no longer only a local script; clients can now call the
  workflow through the API.
- This is the backend contract needed before adding a frontend/operator button
  for source activation.
- It keeps source automation strict: real refresh failures surface as API
  errors instead of being hidden.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 68
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Source Activation Diagnostics

Commit: `1aa3617 Add source activation diagnostics`

What changed:

- Added per-source activation diagnostic details to `GET /v1/system/status`.
- Included blocker and warning counts, blocker messages, warning messages, last
  run status, and last refreshed time for each checked source.
- Kept the diagnostics read-only by reusing existing activation preflight logic.
- Added a compact frontend diagnostic list under the system status panel.
- Added CSS for ready and blocked activation diagnostic rows.
- Updated README and implementation breakdown docs.

Why it matters:

- When source automation is blocked, the UI now shows the direct reason instead
  of only showing an aggregate count.
- This makes the next live step clearer: run the proof command, fix the
  specific blocker, then activate the schedule.
- It gives us better operational visibility before connecting broader
  web-search agents and live LLM workflows.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 66
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-26: Research Provider Preflight

Commit: `2d88e43 Add research provider preflight`

What changed:

- Added a provider preflight schema for Research Job providers.
- Added `GET /v1/research/providers/{provider}/preflight`.
- Added `scripts/smoke_research_job.py --check-config` so provider readiness
  can be checked without running a Research Job or making a paid live call.
- Made OpenAI configuration errors point directly to `backend/.env`.
- Added frontend provider readiness display to the Live Research panel.
- Blocked the frontend live-run button when OpenAI preflight reports a known
  missing configuration.
- Documented Phase 18 in README and implementation breakdown docs.

Why it matters:

- OpenAI live integration can now fail early and clearly when live mode or the
  API key is missing.
- The frontend and smoke script now expose provider readiness without leaking
  secrets.
- This creates the operational check needed before running the first real
  OpenAI live smoke.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest -q` passed with 47 tests.
- `scripts/smoke_research_job.py --provider mock --check-config` reported the
  mock provider as ready.
- `scripts/smoke_research_job.py --provider openai --check-config` correctly
  reported OpenAI as disabled because `backend/.env` is not configured.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `frontend`: `npm.cmd run build` passed.
- Real OpenAI live smoke was not run because this workspace does not currently
  have `backend/.env` with `GEO_LIVE_LLM_ENABLED=true` and `OPENAI_API_KEY`.

## 2026-05-26: OpenAI Live Smoke Report

Commit: `4bda8b5 Add OpenAI live smoke report`

What changed:

- Added `scripts/openai_live_smoke_report.py`.
- Added preflight-first execution before any OpenAI live call can be attempted.
- Kept the explicit `--allow-live-openai` guard for paid live execution.
- Added blocked report output when OpenAI is disabled, missing configuration,
  or not explicitly allowed.
- Added completed/failed report output for future real OpenAI live runs.
- Stored runtime smoke reports at ignored path
  `backend/app/data/raw/openai_live_smoke_reports.json`.
- Documented the command in README and implementation breakdown docs.

Why it matters:

- The first real OpenAI live smoke can now leave a structured, redacted audit
  trail instead of relying on terminal output only.
- When configuration is missing, the tool records exactly why the live run did
  not happen.
- The report path is ignored by Git, so runtime results and citations do not
  become committed fixture data.

Verification:

- `scripts/openai_live_smoke_report.py` correctly wrote a `blocked` report and
  exited nonzero because OpenAI live preflight is currently disabled.
- `scripts/smoke_research_job.py --provider openai --check-config` correctly
  reported OpenAI as disabled because `backend/.env` is not configured.
- `backend`: `.venv\Scripts\python.exe -m pytest -q` passed with 47 tests.
- `frontend`: `npm.cmd run build` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.
- Real OpenAI live smoke was not run because this workspace does not currently
  have `backend/.env` with `GEO_LIVE_LLM_ENABLED=true` and `OPENAI_API_KEY`.

## 2026-05-26: Research Brief Reports

Commit: `29c8d08 Add research brief reports`

What changed:

- Added a `ResearchReport` schema for product-facing research briefs.
- Added a report builder service that turns completed Research Jobs into
  verdict, metrics, key findings, evidence rows, citations, limitations, audit
  notes, and Markdown.
- Added `GET /v1/research/jobs/{job_id}/report`.
- Added `GET /v1/research/jobs/{job_id}/report.md`.
- Added frontend Research Brief loading after a Research Job completes or a
  historical job is reopened.
- Added a Markdown link in the Research Brief panel.
- Updated README and implementation breakdown docs.

Why it matters:

- Research Jobs now produce a stable output artifact instead of only raw run
  details.
- The same report structure can serve the frontend, Markdown export, future
  saved reports, and future database-backed report storage.
- Failed or incomplete jobs now return a clear conflict response instead of
  pretending a brief exists.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest -q` passed with 50 tests.
- `frontend`: `npm.cmd run build` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-26: Saved Research Report Registry

Commit: `a862c49 Add saved research report registry`

What changed:

- Added local JSON-backed saved report storage at
  `backend/app/data/raw/research_reports.json`.
- Added `POST /v1/research/jobs/{job_id}/report/save`.
- Added `GET /v1/research/reports`.
- Added `GET /v1/research/reports/{report_id}`.
- Added `GET /v1/research/reports/{report_id}.md`.
- Added saved report list metadata through `ResearchReportListItem`.
- Added a frontend Save action for the current Research Brief.
- Added a frontend Saved briefs list with refresh and click-to-open behavior.
- Updated README and implementation breakdown docs.

Why it matters:

- Research Briefs can now become durable local research assets instead of only
  temporary generated views.
- Saved reports are frozen by report id, can be reopened later, and can be
  rendered as Markdown without rerunning a Research Job.
- The runtime report registry remains ignored by Git, which keeps generated
  research output out of committed fixture data.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest -q` passed with 51 tests.
- `frontend`: `npm.cmd run build` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-26: Research Brief Review Status

Commit: `224cf5a Add research brief review status`

What changed:

- Added `review_status`, `review_note`, and `reviewed_at` fields to saved
  Research Briefs.
- Added review statuses: `draft`, `ready`, `needs_update`, and `archived`.
- Added `PATCH /v1/research/reports/{report_id}/review`.
- Added review status metadata to saved report list responses.
- Preserved review status and note when the same report is saved again.
- Added frontend status selector and optional review note for saved briefs.
- Updated README and implementation breakdown docs.

Why it matters:

- Saved briefs can now move through a lightweight operational state without a
  heavy review workflow.
- Users can distinguish drafts from reports that are ready to use, stale, or
  archived.
- The implementation stays compatible with the local JSON registry and can be
  migrated to a database later.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest -q` passed with 51 tests.
- `frontend`: `npm.cmd run build` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-26: Saved Research Brief Filters

Commit: `92098c1 Add saved report filters`

What changed:

- Added `review_status`, `provider`, and keyword `query` filters to
  `GET /v1/research/reports`.
- Added backend query matching across title, query, verdict, summary, review
  note, and key findings.
- Added test coverage for combined status/provider/query filtering.
- Added frontend filters for saved brief status and provider.
- Added frontend keyword search and reset controls for Saved briefs.
- Updated README and implementation breakdown docs.

Why it matters:

- Saved briefs are now easier to use once the registry grows beyond a few
  reports.
- Review status becomes operationally useful because drafts, ready reports,
  stale reports, and archived reports can be separated quickly.
- Filtering stays lightweight and local, matching the current JSON-backed MVP
  architecture.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest -q` passed with 51 tests.
- `frontend`: `npm.cmd run build` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-26: Runtime JSON Store Utility

Commit: `5d2ee55 Add runtime JSON store utility`

What changed:

- Added `backend/app/services/runtime_store.py` as a shared helper for loading
  and writing runtime JSON lists of Pydantic models.
- Migrated Research Job persistence to the shared runtime store helper.
- Migrated saved Research Brief persistence to the shared runtime store helper.
- Kept the existing atomic temp-file write behavior in one place.
- Added unit coverage for missing runtime files and write/read round trips.
- Updated README and implementation breakdown docs.

Why it matters:

- The project now has one small place responsible for JSON runtime persistence
  instead of duplicating the same pattern in multiple services.
- This keeps the current MVP lightweight while reducing the work needed to move
  Research Jobs and saved reports to SQLite/Postgres later.
- Runtime outputs remain ignored by Git, so local research runs do not become
  committed fixture data.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest -q` passed with 53 tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-26: Lightweight System Status

Commit: `c22fb4a Add system status endpoint`

What changed:

- Added `GET /v1/system/status`.
- Added system status schemas for data counts, provider readiness, runtime JSON
  files, recent Research Jobs, and warnings.
- Added `backend/app/services/system_status.py` to collect seed data,
  candidate, saved report, provider, and runtime file health.
- Added a frontend system status panel to the Research workspace.
- Added backend test coverage for the system status endpoint.
- Updated README and implementation breakdown docs.

Why it matters:

- Before connecting heavier live data and agent flows, the app can now show
  whether the local runtime is healthy.
- Provider readiness is visible without exposing API keys.
- Runtime JSON files are visible by existence, size, modified time, and JSON
  item count, which helps catch bad local state early.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest -q` passed with 54 tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-26: Source Refresh Run History

Commit: `fa58e37 Add source refresh run history`

What changed:

- Added local JSON-backed source refresh run history at
  `backend/app/data/raw/source_refresh_runs.json`.
- Recorded completed refresh attempts from `POST /v1/sources/refresh`.
- Recorded failed known refresh attempts, including unknown source requests.
- Added `GET /v1/sources/refresh/runs`.
- Added source refresh run counts and runtime file status to
  `GET /v1/system/status`.
- Added internal dashboard refresh history cards in the Candidates panel.
- Added backend tests for completed and failed refresh run records.
- Updated README and implementation breakdown docs.

Why it matters:

- Source refresh is now auditable: we can see when it ran, whether it worked,
  how many items were fetched, and what failed.
- This is a small but important step before scheduled ingestion or agent-driven
  source collection.
- The history remains local runtime state and is ignored by Git.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest -q` passed with 54 tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-26: Batch Source Refresh Entrypoint

Commit: `7e2374c Add batch source refresh endpoint`

What changed:

- Added batch source refresh schemas for request, result, and per-source
  errors.
- Added `POST /v1/sources/refresh/batch`.
- Added a service helper that refreshes all enabled source registry entries by
  default, or a provided source id list.
- Added batch CLI support with `scripts/refresh_sources.py --all-enabled`.
- Updated the internal dashboard Candidates refresh action to use the batch
  endpoint.
- Added backend test coverage for the enabled-source batch refresh path.
- Updated README and implementation breakdown docs.

Why it matters:

- The ingestion path is no longer hard-coded to one source at the API boundary.
- Future source connectors can be enabled in the registry and refreshed through
  the same controlled operation.
- Batch refresh keeps individual run history records, so debugging still stays
  source-by-source.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest -q` passed with 55 tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-27: Source Schedule Plan View

Commit: `10330bf Add source schedule plan view`

What changed:

- Added source schedule status schemas with due flags, interval seconds, last
  refresh time, next planned refresh time, and operator messages.
- Added `GET /v1/sources/schedule`.
- Added schedule planning logic for `manual`, `hourly`, `daily`, and `weekly`
  source registry frequencies.
- Marked manual sources as not due and scheduled sources as due when no
  completed refresh exists or their interval has elapsed.
- Added source schedule cards to the internal dashboard Candidates panel.
- Added backend tests for the current manual GDACS source and a synthetic
  hourly source that is due.
- Updated README and implementation breakdown docs.

Why it matters:

- The app can now explain when each source should be refreshed before a real
  scheduler exists.
- This keeps scheduling policy visible in the registry and API instead of
  hiding it inside future background worker logic.
- Future source connectors can declare refresh frequencies and immediately
  appear in the schedule plan.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest -q` passed with 57 tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-27: Scheduled Refresh Dry Run

Commit: `b172d68 Add scheduled refresh dry run`

What changed:

- Added scheduled refresh dry-run schemas.
- Added `GET /v1/sources/refresh/dry-run`.
- Added dry-run logic that reads the source schedule plan and marks which
  sources would refresh now.
- Included planned query and requested limit for each source in the dry-run
  response.
- Added internal dashboard dry-run summary in the Candidates panel.
- Added backend tests for skipped manual sources and due scheduled sources.
- Updated README and implementation breakdown docs.

Why it matters:

- Operators can preview scheduled ingestion decisions before any network fetch
  or runtime write happens.
- This creates a safe bridge between schedule planning and a future real
  scheduler.
- Manual sources remain visible but skipped; due scheduled sources become
  explicit.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest -q` passed with 59 tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-27: Scheduled Refresh Execute

Commit: `2a4571e Add scheduled refresh execute endpoint`

What changed:

- Added scheduled refresh request and result schemas.
- Added `POST /v1/sources/refresh/scheduled`.
- Added service logic that reuses the dry-run decision and refreshes only
  sources marked `would_refresh=true`.
- Returned an explicit no-op result when no sources are due.
- Added a `Run due` action and scheduled execution summary to the internal
  dashboard Candidates panel.
- Added backend tests for skipped manual sources and executed due sources.
- Updated README and implementation breakdown docs.

Why it matters:

- The MVP now has a normal operator-triggered scheduled refresh path before a
  background scheduler exists.
- Manual sources stay safe: they are visible in the plan but are not refreshed
  by scheduled execution.
- Due scheduled sources flow through the same batch refresh and run-history
  path as manual ingestion, keeping behavior easier to debug.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 61
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-27: Scheduled Refresh Runner Script

Commit: `be0d1ad Add scheduled refresh runner script`

What changed:

- Added `scripts/run_scheduled_refresh.py`.
- The runner calls the same scheduled refresh execution service as
  `POST /v1/sources/refresh/scheduled`.
- Added `--limit` for per-source fetch size.
- Added `--json` output for automation logs.
- Made the runner exit nonzero when any due source fails.
- Documented the command in README and implementation breakdown docs.

Why it matters:

- Scheduled ingestion can now be triggered from a normal command line without
  adding a background worker yet.
- This gives Windows Task Scheduler, Linux cron, and a future agent one stable
  entrypoint.
- API and CLI scheduled refresh behavior now share the same service path, which
  keeps debugging simpler.

Verification:

- `scripts/run_scheduled_refresh.py --limit 1 --json` returned a no-due result
  for the current manual GDACS source without calling connectors.
- `scripts/run_scheduled_refresh.py --limit 1` returned
  `Scheduled refresh: 0/0 due sources executed, 1 skipped.`
- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 61
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-27: Source Schedule Health Status

Commit: `6d86289 Add source schedule health status`

What changed:

- Added a source schedule health schema to `GET /v1/system/status`.
- Summarized total, enabled, due, manual, disabled, unknown-frequency, failed
  refresh, and next refresh values.
- Added system warnings for failed source refresh runs and unsupported refresh
  frequencies.
- Added frontend system status chips for source schedule health.
- Updated the existing system status backend test.
- Updated README and implementation breakdown docs.

Why it matters:

- The product surface can now show ingestion health without opening the
  internal dashboard.
- Operators can see whether scheduled ingestion is due, manual-only, or
  misconfigured from the same runtime status panel used for provider readiness.
- The status endpoint still only reads existing state; it does not trigger
  refreshes.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 61
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/run_scheduled_refresh.py --limit 1 --json` returned a no-due result
  for the current manual GDACS source without calling connectors.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-27: Source Automation Readiness

Commit: `e403c84 Add source automation readiness metadata`

What changed:

- Added source automation metadata to registry entries:
  `manual_only`, `scheduled_ready`, `scheduled`, `paused`, or `blocked`.
- Added reliability tier, human review requirement, and automation notes.
- Marked GDACS as `scheduled_ready` while keeping `update_frequency=manual`.
- Included automation status and review requirement in schedule and dry-run
  responses.
- Added scheduled-ready, scheduled, and review-required counts to system
  status.
- Updated frontend schedule cards and system status chips.
- Updated data-source review docs, README, implementation breakdown, and API
  tests.

Why it matters:

- The project can now distinguish "safe to schedule later" from "currently
  scheduled now."
- GDACS is ready for intentional activation, but the runner still returns
  no-due until an operator changes its update frequency.
- This creates a clean gate before real scheduled network fetching begins.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 61
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/run_scheduled_refresh.py --limit 1 --json` returned
  `automation_status=scheduled_ready`, `schedule_status=manual`, and
  `would_refresh=false`.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-27: Source Schedule Activation Command

Commit: `d01df66 Add source schedule activation command`

What changed:

- Added a source registry update helper for changing `update_frequency`,
  `automation_status`, and optional automation notes.
- Added `scripts/set_source_schedule.py`.
- Added validation that scheduled frequencies require
  `automation_status=scheduled`.
- Added validation that `update_frequency=manual` cannot use
  `automation_status=scheduled`.
- Documented the explicit activation command in README and implementation
  breakdown docs.
- Added backend test coverage for valid activation and invalid state rejection.

Why it matters:

- Moving a real source from ready to scheduled is now a deliberate command, not
  a hand edit to JSON.
- This reduces the chance of half-enabled source states such as hourly refresh
  with `scheduled_ready`.
- It prepares the project for turning GDACS or future sources on through a
  normal operator workflow.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 62
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/set_source_schedule.py --help` showed the activation command
  contract.
- `scripts/run_scheduled_refresh.py --limit 1 --json` still returned no-due
  for the current manual GDACS source.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-27: Source Activation Preflight

Commit: `08ee01a Add source activation preflight`

What changed:

- Added a source activation preflight schema with checks, warnings, and
  blockers.
- Added `GET /v1/sources/{source_id}/activation-preflight`.
- Added `scripts/check_source_activation.py`.
- Checked enabled state, connector support, automation readiness, human review
  requirement, reliability tier, and latest refresh result.
- Added backend tests for ready and blocked activation preflights.
- Updated README and implementation breakdown docs.

Why it matters:

- Operators can now check whether a source is safe to activate before changing
  its schedule.
- The preflight is read-only, so it does not write registry files or call
  connectors.
- Sources without a completed refresh run are blocked, which keeps real
  scheduled fetching from being enabled before the connector has proven it can
  run manually.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 64
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_source_activation.py --help` showed the preflight command
  contract.
- `scripts/run_scheduled_refresh.py --limit 1 --json` still returned no-due
  for the current manual GDACS source.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-27: Activation Command Preflight Gate

Commit: `7b5ee0f Gate schedule activation with preflight`

What changed:

- Updated `scripts/set_source_schedule.py` to run activation preflight before
  enabling `automation_status=scheduled` with an hourly/daily/weekly
  frequency.
- The command now exits before writing `source_registry.json` when preflight
  has blockers.
- Documented that activation runs preflight before writing.
- Updated implementation breakdown docs.

Why it matters:

- The activation command can no longer bypass the safety check introduced in
  Phase 35.
- A source must first prove it has a completed refresh run before scheduled
  activation can be written through the operator command.
- This keeps real scheduled fetching from being enabled accidentally.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 64
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/set_source_schedule.py --source-id src_gdacs_rss --update-frequency daily --automation-status scheduled ...`
  exited before writing because activation preflight found no recorded refresh
  run for the current manual GDACS source.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-27: GDACS Incomplete Read Recovery

Commit: `c6902d6 Recover GDACS incomplete RSS reads`

What changed:

- Hardened the GDACS connector against live `IncompleteRead` failures observed
  during a controlled manual refresh.
- Kept partial response bytes when a live RSS read is interrupted.
- Decoded partial payloads with tolerant UTF-8 handling.
- Added recovery for complete `<item>` entries inside truncated RSS payloads.
- Added backend regression coverage for a complete RSS item delivered through
  `IncompleteRead`.
- Updated README and implementation breakdown docs.

Why it matters:

- A partially interrupted GDACS response no longer has to fail the entire
  refresh when usable complete RSS items were already downloaded.
- This is the kind of real connector hardening we want before scheduled
  activation.
- It moves GDACS closer to being safe for `scheduled/daily`, while still
  keeping activation gated by preflight.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 65
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.
- A follow-up live GDACS refresh could not be rerun in this turn because the
  network permission approval timed out twice.

## 2026-05-28: Source Activation Proof Command

Commit: `d0e39ab Add source activation proof command`

What changed:

- Added a source activation proof schema.
- Added a service helper that refreshes a source once and then runs activation
  preflight.
- Added `scripts/prove_source_activation.py`.
- Added human-readable and JSON command output.
- Honored source default query during proof refresh.
- Added backend test coverage with a fake GDACS fetcher.
- Updated README and implementation breakdown docs.

Why it matters:

- Operators now have one command for the full "prove this source can be
  scheduled" workflow.
- A source can only pass the proof if the refresh succeeds and the follow-up
  preflight is ready.
- This gives us the correct next live step once network approval is available:
  run the proof, then activate the schedule only if it passes.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 66
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/prove_source_activation.py --help` showed the proof command
  contract.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Source Activation Status Surface

Commit: `8116b0d Add source activation status surface`

What changed:

- Added `source_activation` to `GET /v1/system/status`.
- Aggregated activation preflight counts for sources marked `scheduled_ready`
  or `scheduled`.
- Exposed checked, ready, blocked, and warning counts plus source id lists.
- Marked runtime status degraded when a scheduled activation candidate is
  blocked by preflight.
- Added frontend system panel chips for activation readiness, blocked sources,
  and warning counts.
- Updated README and implementation breakdown docs.

Why it matters:

- Operators can now see whether source automation is genuinely ready from the
  main system status view.
- This keeps the next connector/agent work visible without triggering live
  network refreshes or writing runtime data.
- It reduces the chance of enabling a source schedule while hidden activation
  blockers still exist.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 66
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Accepted Candidate Event Promotion

Commit: `6ff271a Promote accepted candidates into event APIs`

What changed:

- Promoted accepted extraction candidates into the canonical event store.
- Kept rejected candidates out of canonical event APIs.
- Reused the canonical event store inside timeline bundle construction to
  avoid duplicating promoted candidate events.
- Added API coverage proving accepted candidates appear in `/v1/events`, event
  detail, and `/v1/events.geojson`.
- Added market matching coverage proving accepted candidate events can support
  prediction-market research.
- Updated README and implementation breakdown docs.

Why it matters:

- Candidate review now has real product effect: accepted items flow into the
  same event surfaces that maps, timeline, research, and market matching use.
- The source-review layer remains separate from the canonical event layer, so
  rejected or unreviewed data does not leak into primary analysis.
- This closes the first loop from raw source, to extracted candidate, to human
  decision, to canonical event usage.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 72
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Event Provenance Trace

Commit: `c64cafe Add event provenance trace`

What changed:

- Added `EventProvenance` to canonical `GeoEvent` responses.
- Preserved raw source id, source metadata, candidate decision status,
  decision reason, decision time, extraction confidence, and extraction notes
  when accepted candidates are promoted.
- Exposed promoted-event provenance fields in GeoJSON properties.
- Added a frontend event-card trace panel next to normal source links.
- Added backend coverage for provenance in event index, event detail, timeline,
  and GeoJSON responses.
- Updated README and implementation breakdown docs.

Why it matters:

- Promoted candidate events are now auditable after they enter the main event
  stream.
- Analysts can see not only what the event says, but where it came from and why
  it was allowed into canonical analysis.
- This prepares the system for live source connectors and LLM/agent-produced
  candidates without turning the product into a black box.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 72
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Market Evidence Provenance

Commit: `e1009db Add market evidence provenance`

What changed:

- Added provenance to `MarketEvidenceItem`.
- Copied canonical event provenance into Polymarket evidence ranking output.
- Added backend coverage proving accepted candidate provenance survives inside
  market analysis evidence.
- Added a compact frontend evidence trace chip showing candidate status and raw
  source id.
- Updated README and implementation breakdown docs.

Why it matters:

- Market analysis is now auditable at the evidence-card level.
- Users can inspect the source/review state of an accepted candidate without
  opening a separate event detail panel first.
- This keeps prediction-market research tied to raw-source lineage as the
  system moves toward live connectors and agent-generated candidates.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 73
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Research Evidence Provenance

Commit: `23e9cf4 Add research evidence provenance`

What changed:

- Added provenance to `ResearchEvidenceItem`.
- Added provenance to `ResearchReportEvidenceRow`.
- Mock Research Jobs now copy canonical event provenance into local evidence
  rows.
- Research Brief JSON and Markdown preserve candidate raw-source trace.
- Frontend Research Job evidence and Research Brief evidence cards show the
  same candidate status/raw source chip used by market evidence.
- Added backend coverage proving candidate provenance reaches both Research Job
  evidence and Research Brief evidence.
- Updated README and implementation breakdown docs.

Why it matters:

- Agent-style research output is now tied back to canonical event lineage when
  it uses local GEO evidence.
- A saved Research Brief can still explain where a promoted candidate came from
  after the original job is reopened.
- This keeps the future live/LLM research layer auditable instead of turning
  evidence rows into disconnected summaries.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 74
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Provenance-Aware Event Filters

Commit: `783f1b8 Add provenance-aware event filters`

What changed:

- Added store-level filters for `provenance_type`, `raw_id`, and
  `candidate_status`.
- Added the same filters to `GET /v1/events`.
- Added the same filters to `GET /v1/events.geojson`.
- Added provenance filter fields to `POST /v1/events/search_geo`.
- Added backend coverage for accepted-candidate, rejected-candidate,
  seed-sample, GeoJSON, and geo-search filter behavior.
- Updated README and implementation breakdown docs.

Why it matters:

- Event lineage is now queryable, not only visible inside individual event
  responses.
- Operators can directly inspect canonical events that came from accepted
  candidates or from a specific raw source.
- This gives future live connector and agent workflows a simple audit/search
  handle before a database-backed query layer exists.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 76
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Dashboard Provenance Filters

Commit: `4ff9db3 Add dashboard provenance filters`

What changed:

- Added dashboard lineage filter for all, seed sample, and extracted candidate
  events.
- Added dashboard candidate status filter for all, accepted, candidate, and
  rejected statuses.
- Added dashboard raw source id text filter.
- Added a reset action for provenance filters.
- Added event queue lineage chips showing seed/sample or candidate raw-source
  context.
- Updated README and implementation breakdown docs.

Why it matters:

- Operators can now inspect event lineage from the UI instead of hand-writing
  API calls.
- The map, timeline, event queue, and object layer can be narrowed to accepted
  candidate events or a specific raw source id.
- This makes the provenance work visible in the actual internal workflow.

Verification:

- `frontend`: `npm.cmd run build` passed.
- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 76
  tests.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Source-to-Event Audit View

Commit: `8cfa9a7 Add source-to-event audit view`

What changed:

- Added a dashboard `audit` tab.
- Added raw source audit cards built from the candidate queue.
- Each audit card now shows raw source, candidate status, canonical event
  promotion state, current market-match coverage, event type, location, object
  count, observation count, and extraction confidence.
- Added quick actions to apply provenance filters or open the canonical event
  detail.
- Updated README and implementation breakdown docs.

Why it matters:

- Operators can now inspect the raw source to candidate to canonical event
  chain in one place.
- Rejected or unaccepted candidates remain visible as not promoted, while
  accepted candidates show the full canonical promotion path.
- This makes source audit work concrete before moving deeper into live
  connector and agent-generated data.

Verification:

- `frontend`: `npm.cmd run build` passed.
- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 76
  tests.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Research Evidence Audit Link

Commit: `e5fec4f Connect audit view to research evidence`

What changed:

- Connected the internal Source Audit tab to recent Research Jobs.
- Connected the same audit tab to saved Research Brief evidence.
- Added a fifth `Research` step to each source audit flow.
- Added per-source research evidence counts and compact job/brief reference
  chips.
- Added a manual `Refresh evidence` action for the audit panel.
- Updated README and implementation breakdown docs.

Why it matters:

- Operators can now see whether a raw source stopped at candidate/canonical
  processing or actually reached the research evidence layer.
- This closes the visible lineage from raw source to candidate, canonical
  event, market match, and research brief.
- The evidence lookup is read-only, so it does not accidentally start agent or
  live-search runs.

Verification:

- `frontend`: `npm.cmd run build` passed.
- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 76
  tests.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Research Evidence Drilldown

Commit: `59f24bc Add research evidence drilldown`

What changed:

- Added per-source research evidence references in the internal Source Audit
  tab.
- Added an `Evidence` action on audit cards with research evidence.
- Added an expandable evidence detail panel showing source kind, job/brief id,
  source status, claim, summary, event id, signal direction, confidence,
  relevance, citation count, and saved-brief URL count.
- Updated audit action layout to support filter, detail, and evidence actions.
- Updated README and implementation breakdown docs.

Why it matters:

- Operators can now inspect the exact research claim a raw source supports
  without leaving the audit tab.
- This turns the research audit layer from a status marker into a usable
  traceability tool.
- It keeps the workflow read-only, so no agent or live-search run is triggered
  by opening the drilldown.

Verification:

- `frontend`: `npm.cmd run build` passed.
- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 76
  tests.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Evidence Citation Drilldown

Commit: `7d0a294 Add evidence citation drilldown`

What changed:

- Extended Source Audit evidence drilldown to include Research Job citations.
- Extended saved Research Brief drilldown to include report citations.
- Mapped each evidence row's `citation_ids` back to citation details.
- Added citation rows showing title, source name, source type, link, and
  snippet when available.
- Added source URL chips for evidence-level source URLs.
- Updated README and implementation breakdown docs.

Why it matters:

- Operators can now move from raw source to research claim to citation link
  inside one audit surface.
- This is a key step toward agent-generated research that remains inspectable
  by a human reviewer.
- The citation drilldown stays read-only and does not trigger live search or
  new agent work.

Verification:

- `frontend`: `npm.cmd run build` passed.
- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 76
  tests.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Source Freshness and Evidence Aging

Commit: `5784320 Add source evidence aging indicators`

What changed:

- Added raw-source freshness/age indicators to the Source Audit cards.
- Added research evidence freshness badges inside the evidence drilldown.
- Added citation-level age context when citation publication time is present.
- Added fresh/current/stale/unknown age states for audit evidence.
- Updated README and implementation breakdown docs.

Why it matters:

- Operators can now see whether a source or research claim may be too old to
  trust without re-checking timestamps manually.
- This prepares the product for later re-verification and refresh decisions
  without adding heavy review workflow yet.
- Missing timestamps remain visible as unknown age rather than hiding evidence.

Verification:

- `frontend`: `npm.cmd run build` passed.
- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 76
  tests.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Evidence Refresh Recommendation

Commit: `1eeae17 Add evidence refresh recommendations`

What changed:

- Added source-level recommendation badges to the Source Audit cards.
- Added research-evidence recommendation badges inside the evidence drilldown.
- Source recommendations now cover candidate review, rejected-source caution,
  source refresh, timestamp review, running research, monitoring, and normal
  use.
- Evidence recommendations now cover re-running research, manual verification,
  missing citation support, monitoring, and normal use.
- Updated README and implementation breakdown docs.

Why it matters:

- Operators can now move from seeing stale/unknown evidence to knowing the
  next reasonable action.
- This prepares the product for future refresh/research actions while keeping
  the current phase read-only.
- The UI can highlight risky evidence without automatically mutating data or
  triggering agent/web-search runs.

Verification:

- `frontend`: `npm.cmd run build` passed.
- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 76
  tests.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Recommendation Action Wiring

Commit: `36ab5d0 Wire recommendation actions`

What changed:

- Added an action button to each Source Audit card based on its current
  recommendation.
- Review actions now focus the candidate queue on the raw source and candidate
  status.
- Candidate queue rows now respect the active raw-source and candidate-status
  filters.
- Use/monitor actions open the canonical event detail when available.
- Research actions create a deterministic mock Research Job from the accepted
  source context and refresh audit evidence.
- Refresh actions reuse source-specific refresh when `source_id` metadata is
  present, or the existing batch refresh path when it is not.
- Added action success and error messages to the audit panel.
- Updated README and implementation breakdown docs.

Why it matters:

- Operators can now act on recommendations from the same audit surface instead
  of translating them into manual steps.
- The action wiring remains controlled: mock research only, existing refresh
  APIs only, and view-focus changes for review/open actions.
- This is the first bridge from passive audit recommendations to an operator
  workflow.

Verification:

- `frontend`: `npm.cmd run build` passed.
- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 76
  tests.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-28: Action Result Audit Trail

Commit: `8408304 Add recommendation action audit trail`

What changed:

- Added `AuditActionLogCreateRequest` and `AuditActionLogEntry` schemas.
- Added a JSON-backed audit action log store at
  `backend/app/data/raw/audit_action_logs.json`.
- Added `POST /v1/audit/actions` for completed or failed action records.
- Added `GET /v1/audit/actions` for recent action history.
- Added system-status runtime-file visibility for audit action logs.
- Wired Source Audit recommendation actions to write success or failure logs.
- Added recent action-log rows to the Source Audit panel.
- Added backend endpoint coverage for action log persistence and listing.
- Updated README and implementation breakdown docs.

Why it matters:

- Recommendation actions are now auditable across page refreshes.
- Operators can see which raw source triggered which action and whether it
  succeeded or failed.
- This gives the project a safer foundation before connecting heavier live
  agent or LLM workflows.

Verification:

- `frontend`: `npm.cmd run build` passed.
- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 77
  tests.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-29: Action Log Filtering and Detail View

Commit: `febf968 Add action log filters and detail view`

What changed:

- Added optional `raw_id`, `action`, and `status` filters to
  `GET /v1/audit/actions`.
- Extended backend endpoint coverage to verify mixed completed/failed action
  logs and filtered log retrieval.
- Added Source Audit action-log filters for raw source id, action type, and
  completion status.
- Made each action-log row expandable so operators can inspect event id, source
  id, research job id, recommendation label, error, and metadata.
- Changed action-log writes to reload the filtered log list, keeping the UI
  consistent with active filters.
- Updated README and implementation breakdown docs.

Why it matters:

- The audit trail is now usable for investigation instead of only showing a
  few recent records.
- Operators can isolate failed actions, one raw source, or one recommendation
  action before escalating to heavier agent or live API flows.
- The expanded detail view exposes trace ids without adding a heavier review
  workflow yet.

Verification:

- `frontend`: `npm.cmd run build` passed.
- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 77
  tests.
- `git diff --check` passed.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.

## 2026-05-29: Action Log Summary Metrics

Commit: `b794fee Add action log summary metrics`

What changed:

- Added `AuditActionLogSummary`.
- Added `GET /v1/audit/actions/summary` with the same `raw_id`, `action`, and
  `status` filters as the action-log list.
- Added backend coverage for total, completed, failed, raw-source, action,
  status, and latest-action summary fields.
- Added Source Audit summary tiles above recent action logs.
- Changed action-log writes to refresh both the filtered log list and the
  filtered summary metrics.
- Updated README and implementation breakdown docs.

Why it matters:

- Operators can now see whether the current filtered action trail has failures
  or activity concentration before expanding individual log rows.
- The Source Audit panel now has both detailed trace rows and compact status
  metrics for the same action history.
- This keeps recommendation actions more inspectable before heavier live agent
  or connector operations are added.

Verification:

- `backend`: `.venv\Scripts\python.exe -m pytest tests -q` passed with 77
  tests.
- `frontend`: `npm.cmd run build` passed.
- `git diff --check` passed with only Windows line-ending warnings.
- `scripts/check_sample_data.py` validated 30 events, 40 objects, and 78
  observations.
- `scripts/check_extraction_candidates.py` validated 13 raw sources and 13
  extraction candidates, including 1 accepted candidate and 13 clusters.
- `scripts/smoke_research_job.py --provider mock` completed a persisted mock
  research job with 2 findings, 3 evidence items, and 3 citations.
