# Implementation Breakdown

This document turns the intern MVP document into concrete engineering phases.

## Current State

The repository already has the mock API and dashboard loop:

- `GET /v1/events`
- `GET /v1/events/{event_id}`
- `GET /v1/events.geojson`
- `POST /v1/events/search_geo`
- `POST /v1/markets/match_events`
- React dashboard with map, object icons, market matching, and draggable timeline playback.

The next work should move from visual demo to data production.

## Target Data Flow

```text
RawSourceItem
  -> ExtractedEventCandidate
  -> GeoEvent
  -> ObjectObservation
  -> GeoObject
  -> MarketMapping
  -> API / Dashboard
```

The dashboard should eventually display object movement from `ObjectObservation`
records rather than inferring movement in the frontend.

## Phase 1: Data Contract

Goal: define the stable schema for source items, events, objects, observations,
and market mappings.

Deliverables:

- Backend schema classes for `RawSourceItem`, `GeoObject`, `ObjectObservation`,
  and timeline bundles.
- Updated schema documentation.
- Clear rule: entity identity lives in `GeoObject`; changing state lives in
  `ObjectObservation`.

Acceptance:

- Existing events still validate.
- New schemas can represent object state over time.
- Tests still pass.

## Phase 2: Observation Sample Data

Goal: generate the first object timeline dataset from the existing 30 demo events.

Deliverables:

- `backend/app/data/sample_objects.json`
- `backend/app/data/sample_observations.json`
- A script or service that derives object observations from `affected_objects`
  and event evidence text.

Acceptance:

- Each demo event links to at least one observation.
- Repeated objects share a stable `object_id`.
- Each observation includes `event_id`, `observed_at`, `state`, `geometry`,
  `confidence`, and `evidence_text`.

## Phase 3: Timeline API

Goal: expose objects and observations through backend endpoints.

Deliverables:

- `GET /v1/objects`
- `GET /v1/objects/{object_id}`
- `GET /v1/objects/{object_id}/observations`
- `GET /v1/timeline`

Acceptance:

- API docs show the new endpoints.
- Tests cover object and timeline endpoints.
- `/v1/timeline` returns events, objects, observations, and time range.

## Phase 4: Frontend Timeline Integration

Goal: make the frontend consume backend observations instead of deriving object
motion locally.

Deliverables:

- Map object positions driven by `ObjectObservation`.
- Timeline drag filters observations by time.
- Object popup shows current state, evidence text, confidence, and source.

Acceptance:

- Dragging the timeline changes active events and object states.
- Clicking an object explains which observation created the current state.
- The frontend no longer needs to invent object movement from event proximity.

## Phase 5: Annotation Workflow and Candidate Extraction

Goal: create a repeatable human review process and the first rule-assisted
source-to-candidate extraction path.

Deliverables:

- `docs/annotation_template.md`
- Demo raw source items.
- Rule-assisted extraction into `ExtractedEventCandidate`.
- API endpoints for raw sources and extraction candidates.
- Validation script for extraction candidates.

Acceptance:

- A reviewer can convert one source text into event and observation fields.
- Location roles are explicitly labeled.
- Confidence scores have written reasons.
- Candidate events retain raw source evidence.
- Candidate observations link back to candidate events and objects.

## Phase 6: Lightweight Candidate Promotion

Goal: avoid a heavy review system while still keeping extraction candidates out
of the timeline until they are explicitly accepted.

Deliverables:

- `candidate`, `accepted`, and `rejected` candidate states.
- A small candidate decision data file.
- Candidate queue endpoint with status.
- Decision endpoint for accepting or rejecting candidates.
- Timeline merge path for accepted candidates only.

Acceptance:

- `accepted` candidates enter `GET /v1/timeline`.
- `rejected` candidates remain visible in the queue but do not enter the map.
- The decision flow does not require a complex review UI.

## Phase 7: First Real Source Connector

Goal: ingest one public, low-risk, citation-friendly source.

Deliverables:

- Source registry row.
- Raw item fetcher.
- Raw item storage.
- Rule-assisted extraction into event and observation candidates.

Acceptance:

- One real URL can flow into `RawSourceItem`.
- The original evidence is retained.
- Accepted output can enter the same API/dashboard loop as demo data.
- Tests cover connector parsing without requiring live network access.
- Live fetch output is stored outside committed fixture data.

## Phase 8: Source Refresh Entry

Goal: make real-source refresh a repeatable operation instead of an ad hoc
script call.

Deliverables:

- A backend refresh service that dispatches configured connectors.
- `POST /v1/sources/refresh`.
- A generic `scripts/refresh_sources.py` command.
- A dashboard refresh control for the candidate queue.

Acceptance:

- One command can refresh GDACS data and update generated raw-source storage.
- The API can refresh the configured source and return refresh counts.
- The candidate queue can reload after source refresh.
- Tests cover refresh behavior without requiring live network access.

## Phase 9: Lightweight Deduplication and Freshness

Goal: keep repeat source refreshes readable before introducing a database or
full entity-resolution layer.

Deliverables:

- A local seen-state file for fetched raw source IDs.
- Stable content hashes for detecting repeated or changed raw source items.
- `new`, `updated`, `seen`, and `unknown` freshness labels on candidate queue
  items.
- Refresh counts broken down by freshness status.
- Dashboard freshness badges and fetch counts.

Acceptance:

- Refreshing the same source twice marks the second copy as `seen`.
- Changed content for a known raw source can be marked `updated`.
- The candidate queue exposes freshness metadata without changing the accept
  and reject flow.
- Live refresh output and seen-state files remain outside committed fixtures.

## Phase 10: Candidate Evidence Clustering

Goal: group multiple source candidates that appear to describe the same event
before building a heavier review or knowledge graph layer.

Deliverables:

- Candidate cluster schema.
- Deterministic cluster key based on event type, event date, location text, and
  coordinate bucket.
- `GET /v1/sources/candidates/clusters`.
- Candidate panel evidence group cards.
- Validation that every extracted candidate appears in a cluster.

Acceptance:

- Two raw sources describing the same event day, type, and location can appear
  in one evidence group.
- Cluster results expose raw IDs, source names, confidence averages, status
  counts, and freshness counts.
- Existing accept/reject behavior remains unchanged.
- The implementation stays JSON-backed and deterministic.

## Phase 11: Polymarket Research Page

Goal: turn the internal event engine into a user-facing market research
workflow where a Polymarket link can be analyzed against GEO event evidence.

Deliverables:

- Polymarket URL parser for event and market links.
- Polymarket Gamma API reader and market summary normalization.
- `POST /v1/markets/analyze_polymarket_link`.
- Market evidence ranking against stored GEO events.
- Market research result with implied market probability, GEO estimated
  probability, evidence, direction, confidence, and analysis notes.
- Default frontend research page for Polymarket links.
- Internal dashboard preserved at `/dashboard` or `#dashboard`.

Acceptance:

- Invalid non-Polymarket links are rejected.
- A mocked Gamma payload can produce a market analysis report in tests.
- The frontend can build with the new default research page.
- The internal dashboard remains reachable and keeps the candidate workflow.
- No automatic trading or buy/sell advice is introduced.

## Phase 12: Research Backend Foundation

Goal: prepare the backend for agent-style web research and LLM API calls
without turning on live external calls yet.

Deliverables:

- Research job schema with `pending`, `running`, `completed`, and `failed`
  states.
- Citation, evidence, finding, and research result schemas.
- `POST /v1/research/jobs`.
- `GET /v1/research/jobs`.
- `GET /v1/research/jobs/{job_id}`.
- Deterministic mock research provider that runs against stored GEO events.
- Provider configuration entry points for future `openai` and `gemini`
  integrations.
- Tests for job creation, job retrieval, input validation, and live-provider
  rejection.

Acceptance:

- A research request can return structured findings, evidence, citations, and
  limitations without live network access.
- Unsupported live providers fail clearly instead of making hidden API calls.
- The job API becomes the stable contract that Phase 13 can connect to real
  web search and LLM providers.

## Phase 13: OpenAI Live Research Provider

Goal: connect the Research Job API to a real cited web-research provider while
keeping live calls explicit and testable.

Deliverables:

- OpenAI provider configuration through environment variables and
  `backend/.env`.
- Responses API payload builder using the `web_search` tool.
- Structured JSON output request for summary, findings, evidence, and
  limitations.
- URL citation annotation normalization into `ResearchCitation`.
- Evidence-to-citation mapping through source URLs.
- Clear configuration errors when live research is disabled or the API key is
  missing.
- Tests using mocked OpenAI responses so local verification does not require
  network access or paid API calls.

Acceptance:

- `provider: "openai"` is rejected unless `GEO_LIVE_LLM_ENABLED=true`.
- `OPENAI_API_KEY` is required for live calls.
- Mocked OpenAI Responses API output can produce a completed `ResearchJob`.
- Each required evidence item maps to at least one citation.
- Existing mock provider behavior remains unchanged.

## Phase 14: Frontend Research Job Integration

Goal: expose the Research Job workflow in the Polymarket-facing page without
putting API keys or live provider details in the browser.

Deliverables:

- Research provider switch for mock vs OpenAI live.
- Run Research Job action after a Polymarket market analysis is available.
- Frontend types for research jobs, findings, evidence, and citations.
- Research summary, findings, evidence, citation links, and limitations panel.
- Clear frontend error display when OpenAI live mode is disabled or missing
  configuration.

Acceptance:

- The frontend calls `POST /v1/research/jobs` instead of calling LLM APIs
  directly.
- Live research remains an explicit user action.
- Citation links are visible and clickable.
- The Polymarket snapshot, GEO event evidence map, and internal dashboard keep
  working.

## Phase 15: Research Job Smoke Workflow

Goal: make Research Job verification repeatable from the command line before
running expensive or network-dependent live provider tests.

Deliverables:

- `scripts/smoke_research_job.py`.
- Default mock-provider smoke test that exercises the Research Job path without
  live network access.
- Explicit `--allow-live-openai` guard before any OpenAI provider request can
  be triggered.
- Concise terminal summary for job id, status, provider, signal, confidence,
  findings, evidence, and citation count.
- Optional JSON output for debugging full Research Job payloads.
- README commands for mock and live OpenAI smoke runs.

Acceptance:

- A developer can run the mock smoke test locally with no API key.
- OpenAI live smoke tests cannot run accidentally.
- Live smoke tests require both backend provider configuration and an explicit
  command-line flag.
- The smoke command exits nonzero if the job fails or an OpenAI live result has
  no citations.

## Phase 16: Research Job Persistence

Goal: retain Research Job requests and results across backend restarts without
introducing a database yet.

Deliverables:

- Local JSON-backed Research Job store.
- Ignored runtime storage at `backend/app/data/raw/research_jobs.json`.
- Persisted `running`, `completed`, and `failed` job states.
- Job detail and job list APIs that can reload jobs from disk.
- Test coverage proving a job can be created, written to disk, memory-cleared,
  and loaded again by API.

Acceptance:

- Research Jobs survive process restarts in local development.
- Runtime job output does not become committed fixture data.
- Existing mock and OpenAI provider behavior remains unchanged.
- The persistence layer stays simple enough to replace with a database later.

## Phase 17: Frontend Research History

Goal: let the Polymarket research page reopen persisted Research Job results.

Deliverables:

- Frontend Research Job request typing.
- Load recent Research Jobs from `GET /v1/research/jobs`.
- Compact recent-run list in the Research Job panel.
- Refresh action for reloading history.
- Click-to-open behavior that restores a selected job result.
- New runs inserted at the top of the local history list.

Acceptance:

- Users can see recent mock or OpenAI research runs after page load.
- Selecting a previous run restores its summary, findings, evidence,
  citations, and limitations.
- The history panel does not expose API keys or call LLM APIs directly.
- Existing market analysis, map, timeline, and Research Job run flow keep
  working.

## Phase 18: OpenAI Live Preflight and Error UX

Goal: make live provider readiness visible before attempting real API calls.

Deliverables:

- Provider preflight schema for mock/OpenAI/Gemini readiness.
- `GET /v1/research/providers/{provider}/preflight`.
- More actionable OpenAI configuration errors that point to `backend/.env`.
- `scripts/smoke_research_job.py --check-config` for no-cost readiness checks.
- Frontend provider status panel in the Research Job workflow.
- Live Research run button blocked when OpenAI preflight reports a known
  missing configuration.

Acceptance:

- Mock provider preflight reports ready without API keys.
- OpenAI preflight reports disabled or missing key without exposing secrets.
- The smoke script can check OpenAI config without `--allow-live-openai`.
- Live OpenAI smoke still requires `--allow-live-openai`.
- Frontend users can see provider readiness before running Research Jobs.

## Phase 19: OpenAI Live Smoke Report

Goal: create an auditable, redacted operating path for the first real OpenAI
live smoke run.

Deliverables:

- `scripts/openai_live_smoke_report.py`.
- Preflight-first execution before any OpenAI API call can be attempted.
- Explicit `--allow-live-openai` guard for real live calls.
- Blocked report output when OpenAI is not configured or live execution is not
  explicitly allowed.
- Completed/failed report output for real live runs.
- Runtime report storage at
  `backend/app/data/raw/openai_live_smoke_reports.json`.
- Report summaries that include job id, status, signal, confidence, evidence
  count, citation count, and citation hosts without storing API keys.

Acceptance:

- Running the report tool without OpenAI config records a blocked report and
  exits nonzero.
- Running the report tool with ready config but without `--allow-live-openai`
  records a blocked report instead of making a paid API call.
- Running the report tool with ready config and `--allow-live-openai` attempts
  exactly one Research Job live call.
- Completed live reports require at least one citation.
- Runtime report files remain ignored by Git.

## Phase 20: Research Brief Output

Goal: turn completed Research Jobs into a stable product-facing report format.

Deliverables:

- `ResearchReport` schema with verdict, metrics, findings, evidence rows,
  citations, limitations, audit notes, and Markdown.
- Report builder service that derives a brief from a completed Research Job.
- `GET /v1/research/jobs/{job_id}/report`.
- `GET /v1/research/jobs/{job_id}/report.md`.
- Frontend Research Brief panel loaded from the report API after a Research Job
  completes or a historical job is reopened.
- Markdown link for quick report review/export.

Acceptance:

- Completed mock Research Jobs can produce structured report JSON.
- Report evidence rows preserve citation URLs from the Research Job result.
- Report Markdown includes summary, findings, evidence, citations,
  limitations, and audit notes.
- Incomplete or failed Research Jobs return a clear conflict response instead
  of pretending a report exists.
- Existing Research Job history, provider preflight, map, and timeline flows
  keep working.

## Phase 21: Saved Research Report Registry

Goal: let generated Research Briefs become durable research assets.

Deliverables:

- Local JSON-backed saved report registry at
  `backend/app/data/raw/research_reports.json`.
- `POST /v1/research/jobs/{job_id}/report/save`.
- `GET /v1/research/reports`.
- `GET /v1/research/reports/{report_id}`.
- `GET /v1/research/reports/{report_id}.md`.
- Frontend Save action for the current Research Brief.
- Frontend saved-brief list with refresh and click-to-open behavior.

Acceptance:

- Saving a completed Research Job report writes an ignored runtime report file.
- Saved report list returns lightweight metadata only.
- Saved report detail and Markdown endpoints can reopen the frozen brief.
- Saving the same job is idempotent by report id and moves it to the top of
  the frontend saved list.
- Existing generated report preview and Research Job history behavior remain
  unchanged.

## Phase 22: Lightweight Research Brief Review Status

Goal: give saved Research Briefs a simple operational status without building a
heavy review workflow.

Deliverables:

- `review_status`, `review_note`, and `reviewed_at` fields on saved reports.
- Review statuses: `draft`, `ready`, `needs_update`, and `archived`.
- `PATCH /v1/research/reports/{report_id}/review`.
- Saved report list metadata includes review status and review timestamp.
- Frontend status selector and optional review note for saved briefs.
- Resaving a report preserves existing review status and note.

Acceptance:

- Existing saved reports load with default `draft` status.
- Saved report review status can be updated and persisted.
- Report detail and list endpoints both expose the updated status.
- Unsaved generated report previews cannot be reviewed until saved.
- Existing save, reopen, Markdown, Research Job, and history flows remain
  unchanged.

## Phase 23: Saved Research Brief Filtering

Goal: make the saved Research Brief registry usable once it contains more than
a handful of reports.

Deliverables:

- `GET /v1/research/reports` filters for `review_status`, `provider`, and
  keyword `query`.
- Query matching across report title, query, verdict, summary, review note,
  and key findings.
- Backend test coverage for status/provider/query filters.
- Frontend saved-brief status filter.
- Frontend saved-brief provider filter.
- Frontend saved-brief keyword search and reset action.

Acceptance:

- Saved report list defaults to current behavior when no filters are supplied.
- Status and provider filters can be combined.
- Keyword search narrows saved reports without affecting Research Job history.
- Reset restores the full saved-brief list.
- Existing save, review, reopen, and Markdown flows remain unchanged.

## Phase 24: Runtime JSON Store Utility

Goal: remove duplicated local JSON persistence code before adding more
agent/report runtime state.

Deliverables:

- Shared runtime store helper for loading and writing lists of Pydantic models.
- Research Job persistence migrated to the shared helper.
- Saved Research Brief persistence migrated to the shared helper.
- Atomic temp-file write behavior kept in one place.
- Unit coverage for missing-file loads and write/read round trips.

Acceptance:

- Missing runtime files still load as empty lists.
- Research Jobs keep surviving backend restarts.
- Saved Research Briefs keep surviving backend restarts.
- Runtime output remains ignored by Git.
- The helper stays small enough to replace with SQLite/Postgres repositories
  later.

## Phase 25: Lightweight System Status

Goal: make local runtime health visible before adding heavier live data and
agent workflows.

Deliverables:

- `GET /v1/system/status` endpoint.
- System status schema for data counts, provider readiness, runtime files,
  recent Research Jobs, and warnings.
- Backend service that checks seed events, objects, observations, raw sources,
  candidates, saved reports, and runtime JSON files.
- Backend test coverage for the status endpoint.
- Frontend system status panel in the research workspace.
- README documentation for the status endpoint and service files.

Acceptance:

- The endpoint returns seed data and candidate counts without triggering live
  API calls.
- Mock, OpenAI, and Gemini provider readiness is visible without exposing API
  keys.
- Runtime JSON files show existence, size, updated time, and JSON item count.
- The frontend can refresh status manually.
- Existing research, saved report, map, and timeline flows remain unchanged.

## Phase 26: Source Refresh Run History

Goal: make source refresh attempts auditable before adding scheduled or
agent-driven data collection.

Deliverables:

- Local JSON-backed source refresh run history at
  `backend/app/data/raw/source_refresh_runs.json`.
- Completed run records for successful refresh attempts.
- Failed run records for known refresh errors such as unknown sources or
  connector failures.
- `GET /v1/sources/refresh/runs`.
- System status count and runtime file entry for source refresh runs.
- Internal dashboard refresh history list in the Candidates panel.
- Backend test coverage for completed and failed refresh run records.

Acceptance:

- `POST /v1/sources/refresh` keeps returning the existing refresh result.
- Refresh attempts are listed newest first, including same-second runs.
- Runtime refresh history remains ignored by Git.
- Failed refresh attempts expose an error string without swallowing unexpected
  downstream processing bugs.
- Existing candidate queue, freshness, timeline, and source refresh behavior
  remain unchanged.

## Phase 27: Batch Source Refresh Entrypoint

Goal: let the app refresh all enabled source connectors through one controlled
operation before introducing scheduling.

Deliverables:

- `SourceRefreshBatchRequest`, `SourceRefreshBatchResult`, and batch error
  schemas.
- `POST /v1/sources/refresh/batch`.
- Service helper that refreshes all enabled sources by default, or a provided
  source id list.
- Batch summary with requested, completed, and failed counts.
- CLI support via `scripts/refresh_sources.py --all-enabled`.
- Internal dashboard Refresh all action wired to the batch endpoint.
- Backend test coverage for the enabled-source batch path.

Acceptance:

- Single-source `POST /v1/sources/refresh` behavior remains unchanged.
- Batch refresh uses each registry item default query unless a query override
  is provided.
- Known per-source refresh failures are returned in the batch response without
  stopping other sources.
- Individual refresh runs are still written to refresh history.
- Existing candidate queue, refresh history, timeline, and system status flows
  remain unchanged.

## Phase 28: Source Schedule Plan View

Goal: make source refresh timing explicit before adding a real scheduler.

Deliverables:

- Source schedule schema with status, due flag, interval, last refresh, next
  refresh, and message fields.
- `GET /v1/sources/schedule`.
- Schedule planning helper that interprets `manual`, `hourly`, `daily`, and
  `weekly` registry frequencies.
- Manual sources marked as manual and not due.
- Scheduled sources marked due when they have no successful refresh or their
  interval has elapsed.
- Internal dashboard schedule cards in the Candidates panel.
- Backend test coverage for manual and due scheduled sources.

Acceptance:

- Schedule planning does not perform any network fetches or background work.
- Current GDACS registry entry is visible as manual.
- Hourly/daily/weekly sources can be reasoned about from refresh history.
- Unsupported frequencies are visible as `unknown_frequency`.
- Existing refresh, batch refresh, run history, candidate queue, and timeline
  behavior remain unchanged.

## Phase 29: Scheduled Refresh Dry Run

Goal: preview scheduled ingestion decisions without performing any network
fetch or writing runtime refresh history.

Deliverables:

- Scheduled refresh dry-run schemas.
- `GET /v1/sources/refresh/dry-run`.
- Dry-run helper that reads the schedule plan and marks which sources would be
  refreshed now.
- Query and requested limit shown for each planned source refresh.
- Internal dashboard dry-run summary in the Candidates panel.
- Backend test coverage for skipped manual sources and due scheduled sources.

Acceptance:

- Dry-run does not call source connectors.
- Dry-run does not write source refresh run history.
- Manual sources are skipped.
- Due scheduled sources are marked `would_refresh=true`.
- Existing schedule, batch refresh, refresh history, candidate queue, and
  timeline behavior remain unchanged.

## Phase 30: Scheduled Refresh Execute

Goal: execute the scheduled ingestion plan without introducing a background
worker yet.

Deliverables:

- Scheduled refresh request and result schemas.
- `POST /v1/sources/refresh/scheduled`.
- Service helper that reuses the dry-run decision and refreshes only sources
  marked `would_refresh=true`.
- Explicit no-op response when no sources are due.
- Internal dashboard `Run due` action and scheduled execution summary.
- Backend test coverage for skipped manual sources and executed due sources.

Acceptance:

- Manual sources are skipped and do not call connectors.
- Empty due-source plans return `executed_count=0` and no batch result.
- Due scheduled sources are refreshed through the existing batch refresh path.
- Refresh run history is written only for actually executed sources.
- Existing manual refresh, batch refresh, dry-run, schedule, candidate queue,
  and timeline behavior remain unchanged.

## Phase 31: Scheduled Refresh Runner Script

Goal: make scheduled ingestion executable from a normal command-line runner
before adding any background worker.

Deliverables:

- `scripts/run_scheduled_refresh.py`.
- CLI option for per-source fetch `--limit`.
- Optional `--json` output for automation logs.
- Nonzero exit when any due source fails.
- README command for manual and scheduled execution.

Acceptance:

- The runner uses the same scheduled refresh service as the API.
- No-due runs exit successfully and do not call connectors.
- Failed due sources return a failing process exit code.
- Existing API, frontend, source refresh, dry-run, and schedule behavior remain
  unchanged.

## Phase 32: Source Schedule Health Status

Goal: expose ingestion schedule health in the lightweight system status view.

Deliverables:

- Source schedule status schema for `GET /v1/system/status`.
- System status service summary for total, enabled, due, manual, disabled,
  unknown-frequency, failed refresh, and next refresh values.
- System warnings for failed source refresh runs and unsupported frequencies.
- Frontend system status chips for source schedule health.
- Backend assertion coverage in the existing system status test.

Acceptance:

- System status reads the existing schedule planner and does not refresh
  sources.
- Current manual GDACS source appears as enabled/manual/not due.
- Frontend displays schedule health without requiring the internal dashboard.
- Existing source refresh, scheduled runner, dry-run, and research behavior
  remain unchanged.

## Phase 33: Source Automation Readiness

Goal: make real source activation state explicit before turning on automatic
network fetching.

Deliverables:

- Source registry automation metadata:
  `manual_only`, `scheduled_ready`, `scheduled`, `paused`, or `blocked`.
- Source reliability tier, human review requirement, and automation notes.
- GDACS registry entry marked `scheduled_ready` while keeping
  `update_frequency=manual`.
- Schedule and dry-run responses include automation status and review
  requirement.
- System status source schedule summary includes scheduled-ready, scheduled,
  and review-required counts.
- Frontend schedule cards show automation status.
- Documentation updates for data-source review and activation.

Acceptance:

- Automation readiness does not by itself trigger scheduled refreshes.
- GDACS remains manual/not due until its `update_frequency` is intentionally
  changed to `hourly`, `daily`, or `weekly`.
- Registry, schedule, dry-run, system status, and frontend views agree on the
  source automation state.
- Existing scheduled runner, refresh, candidate, and research behavior remain
  unchanged.

## Phase 34: Source Schedule Activation Command

Goal: make source schedule activation an explicit command instead of a manual
JSON edit.

Deliverables:

- Source registry update helper for changing `update_frequency`,
  `automation_status`, and optional automation notes.
- `scripts/set_source_schedule.py`.
- Validation that scheduled frequencies require `automation_status=scheduled`.
- README command for intentionally activating a ready source.
- Backend test coverage for schedule activation and invalid state rejection.

Acceptance:

- The command can promote `scheduled_ready` sources to `scheduled` with an
  hourly/daily/weekly frequency.
- Manual sources cannot be marked `scheduled` while `update_frequency=manual`.
- Scheduled frequencies cannot use `manual_only` or `scheduled_ready`.
- Updating the registry clears the source registry cache.
- Existing scheduled runner, dry-run, refresh, and frontend behavior remain
  unchanged.

## Phase 35: Source Activation Preflight

Goal: check whether a ready source can safely be activated before changing its
schedule.

Deliverables:

- Source activation preflight schema with checks, warnings, and blockers.
- `GET /v1/sources/{source_id}/activation-preflight`.
- `scripts/check_source_activation.py`.
- Preflight checks for enabled state, connector support, automation readiness,
  human review requirement, reliability tier, and latest refresh result.
- Backend test coverage for ready and blocked activation preflights.

Acceptance:

- Preflight is read-only and does not write source registry files.
- Preflight does not call source connectors or perform a refresh.
- Sources without a completed refresh run are blocked from activation.
- Sources with a completed refresh run and valid automation state can pass.
- Existing activation command, scheduled runner, dry-run, refresh, and frontend
  behavior remain unchanged.

## Phase 36: Activation Command Preflight Gate

Goal: prevent scheduled activation commands from bypassing source activation
preflight.

Deliverables:

- `scripts/set_source_schedule.py` runs activation preflight before enabling
  `automation_status=scheduled` with an hourly/daily/weekly frequency.
- The command exits before writing `source_registry.json` when preflight has
  blockers.
- README notes that activation performs preflight before writing.

Acceptance:

- Manual schedule updates do not require activation preflight.
- Scheduled activation requires preflight readiness.
- Failed preflight returns a nonzero process exit before registry writes.
- Existing preflight API, scheduled runner, source refresh, and frontend
  behavior remain unchanged.

## Phase 37: GDACS Incomplete Read Recovery

Goal: make the first real GDACS connector more tolerant of truncated RSS
responses observed during live refresh.

Deliverables:

- GDACS fetcher catches `IncompleteRead` and keeps the partial payload.
- XML decoding ignores incomplete trailing UTF-8 bytes.
- GDACS parser recovers complete `<item>` entries from truncated RSS payloads.
- Backend regression test for a complete RSS item delivered through
  `IncompleteRead`.

Acceptance:

- Complete GDACS RSS payloads still parse normally.
- Truncated payloads with at least one complete `<item>` can still produce raw
  sources.
- Truncated payloads without complete items still fail clearly.
- Existing source refresh, schedule, preflight, candidate extraction, and
  frontend behavior remain unchanged.

## Phase 38: Source Activation Proof Command

Goal: combine the required manual refresh proof and activation preflight into
one operator command.

Deliverables:

- Source activation proof schema.
- Service helper that refreshes a source once and then runs activation
  preflight.
- `scripts/prove_source_activation.py`.
- Human-readable and JSON command output.
- Backend test coverage with a fake GDACS fetcher.
- README command documentation.

Acceptance:

- The proof command records a normal source refresh run.
- Preflight runs after the refresh and can become ready based on the new run.
- Source default query is honored during the proof refresh.
- The command exits nonzero if refresh fails or preflight still has blockers.
- Existing refresh, preflight, scheduled runner, and frontend behavior remain
  unchanged.

## Phase 39: Source Activation Status Surface

Goal: make source activation readiness visible in the normal runtime status
surface without running a live connector refresh.

Deliverables:

- `SystemStatus.source_activation` aggregation.
- Counts for checked, ready, blocked, and warning activation preflights.
- Source id lists for ready, blocked, and warning states.
- Frontend system panel chips for activation readiness.
- Backend endpoint coverage for the new status block.
- README note describing the status surface.

Acceptance:

- System status does not perform network refreshes or write runtime data.
- Only sources marked `scheduled_ready` or `scheduled` are checked.
- Sources with activation blockers make system status degraded.
- Existing source schedule, refresh, preflight, proof command, and research
  behavior remain unchanged.

## Phase 40: Source Activation Diagnostics

Goal: make activation blockers and warnings visible without requiring
operators to call each source preflight endpoint manually.

Deliverables:

- Per-source activation diagnostic details in `SystemStatus.source_activation`.
- Blocker and warning counts for each checked source.
- Blocker and warning messages carried through to the system status payload.
- Frontend system panel list for the first activation diagnostics.
- Backend endpoint coverage for diagnostic shape consistency.

Acceptance:

- Diagnostics reuse existing activation preflight logic.
- Diagnostics do not call connectors, refresh sources, or write runtime files.
- Aggregate counts stay consistent with the per-source details.
- Existing system status, source activation proof, scheduled refresh, and
  research behavior remain unchanged.

## Phase 41: Source Activation Proof API

Goal: expose the activation proof workflow through the backend API so clients
can trigger a controlled refresh proof before enabling scheduled fetching.

Deliverables:

- `SourceActivationProofRequest` schema.
- `POST /v1/sources/{source_id}/activation-proof`.
- API error mapping for unknown, disabled, unsupported, and refresh-failed
  sources.
- Backend endpoint coverage with a fake GDACS fetcher.
- README endpoint and command documentation.

Acceptance:

- The endpoint records a normal refresh run through the existing refresh
  service.
- The endpoint returns the refresh result plus the follow-up preflight result.
- Unknown sources return 404 before refresh work starts.
- Disabled or unsupported sources return 400.
- Connector refresh failures return 502 with the explicit failure detail.
- Existing script proof, preflight, scheduled refresh, system status, and
  frontend behavior remain unchanged.

## Phase 42: Frontend Source Activation Proof Action

Goal: let operators run the source activation proof workflow from the system
status panel instead of switching to command-line scripts.

Deliverables:

- Frontend source activation proof response type.
- `Run proof` action on source activation diagnostic rows.
- Request flow for `POST /v1/sources/{source_id}/activation-proof`.
- Busy and error states for proof execution.
- Compact proof result summary showing fetched, new, seen, and generated
  candidate counts.
- System status refresh after a successful proof.
- README note describing the frontend action.

Acceptance:

- Clicking `Run proof` calls the backend proof API with the source's requested
  activation frequency.
- The UI makes it clear when proof execution is in progress.
- API failures are shown directly.
- The UI shows proof readiness and refresh counts after success.
- Existing research, report, map, timeline, system status, and source schedule
  behavior remain unchanged.

## Phase 43: Guarded Source Schedule Activation

Goal: let operators activate a source schedule from the API and frontend only
after the existing activation preflight passes.

Deliverables:

- Source schedule update request schema.
- `PATCH /v1/sources/{source_id}/schedule`.
- Backend preflight gate before writing scheduled hourly/daily/weekly source
  activation.
- Backend tests for successful activation and blocked activation.
- Frontend schedule activation request flow after successful proof.
- Busy, error, and success states for schedule activation.
- README endpoint and frontend workflow notes.

Acceptance:

- Scheduled activation cannot write the registry when preflight is blocked.
- Successful activation writes `update_frequency`, `automation_status`, and
  optional notes to the source registry.
- Manual or invalid combinations still use the existing registry validation.
- Frontend only exposes schedule activation after a ready proof result.
- System status refreshes after successful activation.
- Existing proof, preflight, scheduled refresh, research, report, map, and
  timeline behavior remain unchanged.

## Phase 44: Frontend Scheduled Refresh Dry Run

Goal: make scheduled refresh planning visible from the main system panel before
operators run refresh execution.

Deliverables:

- Main system panel `Dry run` action.
- Frontend request flow for `GET /v1/sources/refresh/dry-run`.
- Busy and error states for dry-run planning.
- Compact dry-run summary showing due and skipped counts.
- First scheduled-source plan rows showing whether each source would refresh.
- README note describing the read-only operator flow.

Acceptance:

- The action only calls the dry-run endpoint and does not execute refreshes.
- Due and skipped counts are visible after a successful dry run.
- API failures are shown directly.
- Existing proof, schedule activation, system status, research, report, map,
  and timeline behavior remain unchanged.

## Phase 45: Frontend Scheduled Refresh Execution

Goal: let operators execute due scheduled source refreshes from the main system
panel after reviewing the dry-run plan.

Deliverables:

- Main system panel `Run due refresh` action inside the dry-run result.
- Frontend request flow for `POST /v1/sources/refresh/scheduled`.
- Busy and error states for scheduled refresh execution.
- Execution summary showing executed, skipped, failed, and generated candidate
  counts.
- System status refresh after execution.
- README note describing the operator flow.

Acceptance:

- The action is only presented after a dry-run result exists.
- The action is disabled when the dry-run has no due sources.
- Successful execution updates the displayed dry-run result from the response.
- API failures are shown directly.
- Existing dry-run, proof, schedule activation, system status, research,
  report, map, and timeline behavior remain unchanged.

## Phase 46: Frontend Source Refresh Runs

Goal: expose recent source refresh history from the main system panel so
operators can inspect success and failure records after scheduled execution.

Deliverables:

- Main system panel `Runs` action.
- Frontend request flow for `GET /v1/sources/refresh/runs?limit=5`.
- Busy and error states for loading refresh runs.
- Recent refresh run list with source id, status, counts, errors, and time.
- Automatic refresh run reload after scheduled refresh execution.
- README note describing the recent-runs view.

Acceptance:

- The action is read-only and does not execute refreshes.
- Failed runs are visually distinct from completed runs.
- Successful scheduled refresh execution updates the recent-runs list.
- API failures are shown directly.
- Existing dry-run, scheduled execution, proof, schedule activation, system
  status, research, report, map, and timeline behavior remain unchanged.

## Phase 47: Accepted Candidate Event Promotion

Goal: make accepted extraction candidates behave like canonical events across
the main product surfaces while keeping rejected candidates out of the event
stream.

Deliverables:

- Event store promotion of accepted candidate events.
- Deduplication between seed events and promoted candidate events.
- Timeline bundle updated to reuse the canonical event store for promoted
  candidates.
- API coverage for accepted candidates in `/v1/events`, event detail, and
  `/v1/events.geojson`.
- Market matching coverage proving accepted candidate events can support
  prediction-market research.
- README note describing the promotion behavior.

Acceptance:

- Accepted candidates appear in canonical event APIs.
- Rejected candidates do not enter canonical event APIs.
- Timeline playback still includes accepted candidate objects, observations,
  and raw source context.
- Market matching can use a promoted candidate when its event type and market
  question align.
- Existing source review, refresh, research, report, map, and timeline behavior
  remain unchanged.

## Phase 48: Event Provenance Trace

Goal: expose where a canonical event came from so accepted candidates are
auditable after they enter the main event stream.

Deliverables:

- `EventProvenance` schema attached to `GeoEvent`.
- Promotion metadata for accepted candidates, including raw source id, source
  metadata, candidate status, decision reason, decision time, extraction
  confidence, and extraction notes.
- GeoJSON properties for promoted-event provenance.
- Frontend event card trace panel.
- Backend tests for event index, detail, timeline, and GeoJSON provenance.
- README note describing the trace behavior.

Acceptance:

- Promoted accepted candidates retain raw-source and review-decision context in
  canonical event responses.
- Rejected candidates remain absent from canonical event responses.
- GeoJSON includes enough provenance properties for map inspection.
- The frontend can show the trace without a separate candidate lookup.
- Existing source review, refresh, research, report, map, and timeline behavior
  remain unchanged.

## Phase 49: Market Evidence Provenance

Goal: make market-analysis evidence auditable without forcing users to open the
full event detail first.

Deliverables:

- `MarketEvidenceItem` provenance field.
- Polymarket evidence ranking copies each matched event's provenance into the
  evidence item.
- Backend test proving a promoted candidate keeps raw-source and decision trace
  metadata inside market analysis evidence.
- Frontend evidence list trace chip showing candidate status and raw source id.
- README note describing market evidence provenance.

Acceptance:

- Polymarket analysis evidence includes provenance for promoted candidate
  events.
- Seed/sample events can continue to omit provenance.
- The evidence list remains compact and readable on the market workspace.
- Existing event detail, GeoJSON, timeline, research, report, source review,
  and refresh behavior remain unchanged.

## Phase 50: Research Evidence Provenance

Goal: keep Research Job and Research Brief evidence tied to canonical event
lineage when local GEO events are used as evidence.

Deliverables:

- `ResearchEvidenceItem` provenance field.
- `ResearchReportEvidenceRow` provenance field.
- Mock research evidence copies matched event provenance.
- Research Brief generation preserves provenance in JSON and Markdown output.
- Frontend research evidence and brief evidence cards show candidate status and
  raw source id.
- Backend test proving candidate provenance reaches both Research Job evidence
  and Research Brief evidence.
- README note describing research evidence provenance.

Acceptance:

- Mock Research Jobs include provenance for evidence generated from promoted
  accepted candidates.
- Research Brief JSON and Markdown preserve the same raw-source trace.
- OpenAI/live-provider evidence can continue to omit provenance when no local
  event lineage is available.
- Existing market analysis, event detail, GeoJSON, timeline, source review, and
  refresh behavior remain unchanged.

## Phase 51: Provenance-Aware Event Filters

Goal: make canonical event lineage queryable, not only visible in individual
event responses.

Deliverables:

- Store-level filters for `provenance_type`, `raw_id`, and `candidate_status`.
- `GET /v1/events` query parameters for provenance filtering.
- `GET /v1/events.geojson` query parameters for provenance filtering.
- `POST /v1/events/search_geo` body fields for provenance filtering.
- Backend coverage for accepted-candidate, rejected-candidate, seed-sample,
  GeoJSON, and geo-search filter behavior.
- README note describing provenance filters.

Acceptance:

- Accepted candidate events can be queried by provenance type, raw source id,
  and candidate status.
- Rejected candidate status does not return canonical events.
- Seed/sample events remain queryable as `seed_sample` even though they do not
  carry explicit provenance objects.
- Existing event detail, market analysis, research, report, timeline, source
  review, and refresh behavior remain unchanged.

## Phase 52: Frontend Provenance Filters

Goal: expose provenance-aware event filtering in the internal dashboard so
operators can inspect lineage without hand-writing API calls.

Deliverables:

- Dashboard lineage filter for all, seed sample, and extracted candidate
  events.
- Dashboard candidate status filter for all, accepted, candidate, and rejected
  statuses.
- Dashboard raw source id text filter.
- Reset action for provenance filters.
- Event queue lineage chip showing seed/sample or candidate raw-source context.
- README note describing the UI filter entrypoint.

Acceptance:

- Map, timeline, event queue, detail selection, and object layer all follow the
  provenance filters consistently.
- Accepted candidate events can be isolated from the UI.
- Seed/sample events can be isolated from the UI.
- Raw source id search can isolate the promoted candidate event.
- Existing category/type filters, candidate review, market match, source
  refresh, and timeline playback behavior remain unchanged.

## Phase 53: Source-to-Event Audit View

Goal: show the raw source to candidate to canonical event chain in one internal
dashboard view.

Deliverables:

- New dashboard `audit` tab.
- Raw source audit cards built from the candidate queue.
- Per-source status showing raw source, candidate, canonical promotion, and
  current market-match coverage.
- Object, observation, location, event type, and extraction confidence summary
  for each raw source.
- Quick actions to apply provenance filters or open the canonical event detail.
- README note describing the audit view.

Acceptance:

- Accepted candidates show a complete raw to candidate to canonical chain.
- Rejected and unaccepted candidates remain visible as not present in canonical
  event surfaces.
- Running market match can mark which audit rows currently support market
  evidence.
- Audit actions reuse the existing provenance filters and detail view.
- Existing provenance filters, candidate review, market match, source refresh,
  map, and timeline behavior remain unchanged.

## Phase 54: Research Evidence Audit Link

Goal: extend source audit from canonical event promotion into the research
evidence layer.

Deliverables:

- Audit tab loads recent Research Jobs from `GET /v1/research/jobs`.
- Audit tab loads saved Research Brief details from `GET /v1/research/reports`
  and `GET /v1/research/reports/{report_id}`.
- Raw source audit cards show whether their provenance appears in recent
  Research Job evidence.
- Raw source audit cards show whether their provenance appears in saved
  Research Brief evidence.
- Audit flow now includes a fifth Research step.
- Manual evidence refresh action for the audit panel.
- README note describing research-evidence audit linkage.

Acceptance:

- Sources with research evidence are marked as reaching the Research layer.
- Sources without recent job or saved brief evidence remain visible with a
  clear no-evidence state.
- Research evidence lookups are read-only and do not start new agent runs.
- Existing source audit, candidate review, provenance filters, market match,
  source refresh, map, and timeline behavior remain unchanged.

## Phase 55: Research Evidence Drilldown

Goal: let operators inspect the exact research evidence attached to each raw
source from the audit view.

Deliverables:

- Per-source research evidence references derived from recent Research Jobs and
  saved Research Briefs.
- Expand/collapse evidence drilldown action on each source audit card.
- Evidence rows showing source kind, source id, review/job status, claim,
  summary, event id, signal direction, confidence, relevance, citation count,
  and saved-brief source URL count.
- Audit action layout updated for filter, event detail, and evidence drilldown
  actions.
- README note describing the drilldown behavior.

Acceptance:

- A source with job or brief evidence can be expanded without leaving the audit
  tab.
- The expanded rows show enough evidence context to understand what claim the
  source supports.
- A source without research evidence keeps the drilldown action disabled.
- The drilldown uses already-loaded read-only research evidence and does not
  start new agent runs.
- Existing source audit, provenance filters, market match, research job,
  report, map, and timeline behavior remain unchanged.

## Phase 56: Evidence Citation Drilldown

Goal: let operators inspect citation and source URL details for each research
evidence item in the source audit view.

Deliverables:

- Frontend Research Job type includes result citations.
- Frontend saved Research Brief type includes report citations.
- Evidence drilldown maps `citation_ids` back to citation details.
- Citation rows show citation title, source name, source type, URL, and
  snippet when available.
- Saved-brief source URLs are surfaced as compact source URL chips.
- README note describing citation-level audit behavior.

Acceptance:

- A research evidence row with citation ids shows clickable citation links in
  the audit drilldown.
- Saved brief evidence with source URLs exposes those URLs without requiring a
  report reopen.
- Missing citation details still leave the evidence row usable.
- Citation drilldown is read-only and does not start new agent or web-search
  runs.
- Existing source audit, evidence drilldown, provenance filters, research job,
  report, map, and timeline behavior remain unchanged.

## Phase 57: Source Freshness and Evidence Aging

Goal: make evidence recency visible before adding heavier automated
re-verification behavior.

Deliverables:

- Source audit cards show raw-source age from `published_at`, `crawled_at`, or
  source seen timestamps.
- Research evidence rows show freshness status derived from provenance or
  citation timestamps.
- Citation rows show citation-level age context when publication time exists.
- Freshness badges distinguish fresh, current, stale, and unknown age.
- README note describing source/evidence aging behavior.

Acceptance:

- A raw source with a usable timestamp shows a clear age badge and timestamp
  reason in the audit view.
- Research evidence with provenance timestamps shows its own age badge in the
  evidence drilldown.
- Citation publication times are visible as citation age context.
- Missing or invalid timestamps produce an unknown-age state instead of hiding
  the evidence row.
- Existing source audit, citation drilldown, provenance filters, research job,
  report, map, and timeline behavior remain unchanged.

## Phase 58: Evidence Refresh Recommendation

Goal: convert source and evidence aging signals into explicit operator-facing
next-action recommendations without automatically changing data.

Deliverables:

- Source audit cards show a recommendation badge and explanation.
- Source recommendations cover candidate review, rejected-source caution,
  source refresh, timestamp review, research run, monitoring, and normal use.
- Research evidence rows show a recommendation badge and explanation.
- Evidence recommendations cover re-running research, manual verification,
  missing citation support, monitoring, and normal use.
- README note describing read-only recommendation behavior.

Acceptance:

- Candidate rows recommend human review before canonical use.
- Stale sources recommend source refresh or re-search.
- Accepted sources without research evidence recommend running research.
- Stale evidence recommends re-running research.
- Evidence without citations or source URLs recommends verification before
  use.
- Recommendation display is read-only and does not start refreshes, agent runs,
  or web-search calls.
- Existing source audit, evidence aging, citation drilldown, provenance
  filters, research job, report, map, and timeline behavior remain unchanged.

## Phase 59: Recommendation Action Wiring

Goal: turn source-level audit recommendations into controlled operator actions
using existing app surfaces and APIs.

Deliverables:

- Source audit cards include a recommendation action button.
- Review recommendations focus the candidate queue on the raw source and status.
- Candidate queue rows now respect the active raw-source and candidate-status
  filters.
- Use/monitor recommendations open the canonical event detail when available.
- Research recommendations create a mock Research Job from the accepted source
  context and refresh the audit evidence view.
- Refresh recommendations call source-specific refresh when `source_id`
  metadata exists, or the existing batch refresh path when it does not.
- Action success and failure messages are displayed in the audit panel.
- README note describing controlled recommendation actions.

Acceptance:

- Recommendation action buttons do not call live LLM or web-search providers.
- Research actions use the deterministic mock provider.
- Refresh actions reuse existing source refresh endpoints.
- Review/open actions only change dashboard focus.
- Existing source audit, evidence recommendations, evidence aging, citation
  drilldown, provenance filters, research job, report, map, and timeline
  behavior remain unchanged.

## Phase 60: Action Result Audit Trail

Goal: persist controlled recommendation actions so operator activity remains
traceable across page refreshes.

Deliverables:

- `AuditActionLogCreateRequest` and `AuditActionLogEntry` schemas.
- JSON-backed audit action log store at
  `backend/app/data/raw/audit_action_logs.json`.
- `POST /v1/audit/actions` for completed or failed action records.
- `GET /v1/audit/actions` for recent action history.
- System status runtime-file visibility for audit action logs.
- Source Audit panel loads recent action logs.
- Recommendation actions write success or failure records after execution.
- Backend endpoint coverage for action log persistence and listing.
- README note and endpoint list entries for audit actions.

Acceptance:

- Review/open/monitor actions record completed logs.
- Mock research actions record completed logs with the research job id.
- Refresh actions record completed logs with source id when available.
- Failed research or refresh actions record failed logs with an error message.
- Action logs are local runtime data and remain ignored by Git.
- Existing recommendation actions, evidence drilldown, source refresh,
  research job, report, map, and timeline behavior remain unchanged.

## Phase 61: Action Log Filtering and Detail View

Goal: make persisted recommendation action history searchable and inspectable
inside the operator dashboard.

Deliverables:

- `GET /v1/audit/actions` supports optional `raw_id`, `action`, and `status`
  filters.
- Backend coverage verifies mixed completed/failed logs and filtered action
  history.
- Source Audit panel includes raw-source, action, and status filters for recent
  action logs.
- Action log rows expand to show related event, source, research job, error,
  recommendation, and metadata fields.
- Action log writes refresh the filtered log list instead of bypassing active
  filters.
- README note describing action-log filtering and detail inspection.

Acceptance:

- Operators can isolate one raw source's action history.
- Operators can quickly inspect failed actions or a specific action type.
- Expanded rows expose ids needed to trace an action back to event/source/
  research artifacts.
- Reset clears all action-log filters and collapses expanded details.
- Existing recommendation actions, audit evidence, source refresh, research
  job, report, map, and timeline behavior remain unchanged.

## Phase 62: Action Log Summary Metrics

Goal: let operators understand the current action trail at a glance without
opening every log row.

Deliverables:

- `AuditActionLogSummary` schema.
- `GET /v1/audit/actions/summary` with the same optional `raw_id`, `action`,
  and `status` filters as the log list.
- Backend coverage for total, completed, failed, raw-source, action, status,
  and latest-action counts.
- Source Audit panel summary tiles that follow the active action-log filters.
- Action-log writes refresh both the filtered list and summary.
- README note and endpoint list entry for action summary metrics.

Acceptance:

- Operators can see whether the filtered action trail has failures without
  expanding log rows.
- Summary metrics stay consistent with active action-log filters.
- New action writes update the summary without bypassing active filters.
- Existing action-log filtering, detail expansion, recommendation actions,
  audit evidence, source refresh, research job, report, map, and timeline
  behavior remain unchanged.
