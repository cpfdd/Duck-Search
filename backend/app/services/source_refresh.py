import hashlib
import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.schemas import (
    SourceActivationProof,
    RawSourceItem,
    SourceActivationPreflight,
    SourceActivationTargetFrequency,
    SourceRegistryItem,
    SourceRefreshBatchError,
    SourceRefreshBatchResult,
    SourceRefreshDryRunItem,
    SourceRefreshDryRunResult,
    SourceRefreshResult,
    SourceRefreshRun,
    SourceSeenRecord,
    SourceScheduledRefreshResult,
    SourceScheduleItem,
)
from app.services import sources as source_store
from app.services.connectors.gdacs import fetch_gdacs_raw_sources
from app.services.extractor import extract_source_candidates
from app.services.runtime_store import load_runtime_model_list, write_runtime_model_list


CONNECTOR_FETCHERS = {
    "gdacs_rss": fetch_gdacs_raw_sources,
}

SOURCE_REFRESH_RUNS_PATH = source_store.DATA_DIR / "raw" / "source_refresh_runs.json"


class SourceRefreshError(Exception):
    pass


class UnknownSourceError(SourceRefreshError):
    pass


class DisabledSourceError(SourceRefreshError):
    pass


class UnsupportedConnectorError(SourceRefreshError):
    pass


def _now_dt() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def _format_dt(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)
    except ValueError:
        return None


def _frequency_interval(value: str | None) -> timedelta | None:
    if value is None:
        return None
    normalized = value.strip().lower()
    if normalized in {"manual", "off", "disabled"}:
        return None
    if normalized == "hourly":
        return timedelta(hours=1)
    if normalized == "daily":
        return timedelta(days=1)
    if normalized == "weekly":
        return timedelta(days=7)
    return None


def list_source_refresh_runs(limit: int = 20) -> list[SourceRefreshRun]:
    runs = load_runtime_model_list(SOURCE_REFRESH_RUNS_PATH, SourceRefreshRun)
    return list(reversed(runs))[:limit]


def count_source_refresh_runs() -> int:
    return len(load_runtime_model_list(SOURCE_REFRESH_RUNS_PATH, SourceRefreshRun))


def enabled_source_ids() -> list[str]:
    return [
        item.source_id
        for item in source_store.load_source_registry()
        if item.enabled
    ]


def build_source_schedule_plan() -> list[SourceScheduleItem]:
    runs = load_runtime_model_list(SOURCE_REFRESH_RUNS_PATH, SourceRefreshRun)
    latest_run_by_source = latest_run_index(runs)
    return [
        build_source_schedule_item(source, latest_run_by_source.get(source.source_id), _now_dt())
        for source in source_store.load_source_registry()
    ]


def build_source_activation_preflight(
    source_id: str,
    update_frequency: SourceActivationTargetFrequency = "daily",
) -> SourceActivationPreflight:
    registry_item = next(
        (item for item in source_store.load_source_registry() if item.source_id == source_id),
        None,
    )
    if registry_item is None:
        raise UnknownSourceError(f"Unknown source: {source_id}")

    runs = load_runtime_model_list(SOURCE_REFRESH_RUNS_PATH, SourceRefreshRun)
    last_run = latest_run_index(runs).get(source_id)
    last_success = last_run.result if last_run and last_run.status == "completed" else None
    checks: list[str] = []
    warnings: list[str] = []
    blockers: list[str] = []

    if registry_item.enabled:
        checks.append("Source is enabled.")
    else:
        blockers.append("Source is disabled in the registry.")

    if registry_item.connector in CONNECTOR_FETCHERS:
        checks.append(f"Connector is supported: {registry_item.connector}.")
    else:
        blockers.append(f"Unsupported connector: {registry_item.connector}.")

    if registry_item.automation_status in {"scheduled_ready", "scheduled"}:
        checks.append(f"Automation status allows scheduling: {registry_item.automation_status}.")
    else:
        blockers.append(f"Automation status is not ready for scheduling: {registry_item.automation_status}.")

    if registry_item.update_frequency not in {None, "manual", update_frequency}:
        warnings.append(f"Current update_frequency is {registry_item.update_frequency}.")

    if registry_item.human_review_required:
        warnings.append("Human review is required for extracted events from this source.")
    if registry_item.reliability_tier in {"low", "unknown"}:
        warnings.append(f"Source reliability tier is {registry_item.reliability_tier}.")

    if last_run is None:
        blockers.append("No refresh run has been recorded for this source.")
    elif last_run.status != "completed":
        blockers.append(f"Latest refresh run failed: {last_run.error or 'unknown error'}.")
    elif last_success is None:
        blockers.append("Latest completed refresh run has no result payload.")
    else:
        checks.append(f"Latest refresh completed at {last_success.refreshed_at}.")

    ready = not blockers
    return SourceActivationPreflight(
        source_id=registry_item.source_id,
        name=registry_item.name,
        connector=registry_item.connector,
        current_update_frequency=registry_item.update_frequency,
        current_automation_status=registry_item.automation_status,
        requested_update_frequency=update_frequency,
        ready=ready,
        status="ready" if ready else "blocked",
        last_run_status=last_run.status if last_run else None,
        last_refreshed_at=last_success.refreshed_at if last_success else None,
        checks=checks,
        warnings=warnings,
        blockers=blockers,
    )


def run_source_activation_proof(
    *,
    source_id: str,
    update_frequency: SourceActivationTargetFrequency = "daily",
    limit: int = 5,
) -> SourceActivationProof:
    registry_item = next(
        (item for item in source_store.load_source_registry() if item.source_id == source_id),
        None,
    )
    if registry_item is None:
        raise UnknownSourceError(f"Unknown source: {source_id}")

    refresh_result = refresh_source(
        source_id=source_id,
        query=registry_item.default_query,
        limit=limit,
    )
    preflight = build_source_activation_preflight(
        source_id=source_id,
        update_frequency=update_frequency,
    )
    return SourceActivationProof(
        source_id=source_id,
        requested_update_frequency=update_frequency,
        ready=preflight.ready,
        refreshed_at=refresh_result.refreshed_at,
        refresh_result=refresh_result,
        preflight=preflight,
    )


def build_scheduled_refresh_dry_run(limit: int = 10) -> SourceRefreshDryRunResult:
    registry_by_source_id = {
        item.source_id: item
        for item in source_store.load_source_registry()
    }
    items = [
        build_scheduled_refresh_dry_run_item(schedule_item, registry_by_source_id, limit)
        for schedule_item in build_source_schedule_plan()
    ]
    due_count = sum(1 for item in items if item.would_refresh)
    return SourceRefreshDryRunResult(
        generated_at=_format_dt(_now_dt()),
        requested_limit=limit,
        due_count=due_count,
        skipped_count=len(items) - due_count,
        items=items,
    )


def execute_scheduled_refresh(limit: int = 10) -> SourceScheduledRefreshResult:
    dry_run = build_scheduled_refresh_dry_run(limit=limit)
    due_source_ids = [
        item.source_id
        for item in dry_run.items
        if item.would_refresh
    ]
    if not due_source_ids:
        return SourceScheduledRefreshResult(
            generated_at=_format_dt(_now_dt()),
            requested_limit=limit,
            due_count=dry_run.due_count,
            executed_count=0,
            skipped_count=dry_run.skipped_count,
            dry_run=dry_run,
            batch=None,
        )

    batch = refresh_sources_batch(source_ids=due_source_ids, limit=limit)
    return SourceScheduledRefreshResult(
        generated_at=_format_dt(_now_dt()),
        requested_limit=limit,
        due_count=dry_run.due_count,
        executed_count=batch.completed_count,
        skipped_count=dry_run.skipped_count,
        dry_run=dry_run,
        batch=batch,
    )


def build_scheduled_refresh_dry_run_item(
    schedule_item: SourceScheduleItem,
    registry_by_source_id: dict[str, SourceRegistryItem],
    limit: int,
) -> SourceRefreshDryRunItem:
    registry_item = registry_by_source_id.get(schedule_item.source_id)
    would_refresh = schedule_item.due and schedule_item.enabled
    if would_refresh:
        reason = "Source is due and would be refreshed by the scheduler."
    else:
        reason = schedule_item.message
    return SourceRefreshDryRunItem(
        source_id=schedule_item.source_id,
        name=schedule_item.name,
        connector=schedule_item.connector,
        update_frequency=schedule_item.update_frequency,
        automation_status=schedule_item.automation_status,
        human_review_required=schedule_item.human_review_required,
        schedule_status=schedule_item.schedule_status,
        would_refresh=would_refresh,
        query=registry_item.default_query if registry_item else None,
        requested_limit=limit,
        reason=reason,
    )


def source_schedule_metadata(source: SourceRegistryItem) -> dict[str, object]:
    return {
        "automation_status": source.automation_status,
        "reliability_tier": source.reliability_tier,
        "human_review_required": source.human_review_required,
        "automation_notes": source.automation_notes,
    }


def latest_run_index(runs: list[SourceRefreshRun]) -> dict[str, SourceRefreshRun]:
    latest: dict[str, SourceRefreshRun] = {}
    for run in runs:
        latest[run.source_id] = run
    return latest


def build_source_schedule_item(
    source: SourceRegistryItem,
    last_run: SourceRefreshRun | None,
    now: datetime,
) -> SourceScheduleItem:
    last_success = last_run.result if last_run and last_run.status == "completed" else None
    last_refreshed_at = last_success.refreshed_at if last_success else None
    last_refreshed_dt = _parse_dt(last_refreshed_at)
    interval = _frequency_interval(source.update_frequency)

    if not source.enabled:
        return SourceScheduleItem(
            source_id=source.source_id,
            name=source.name,
            connector=source.connector,
            enabled=False,
            update_frequency=source.update_frequency,
            **source_schedule_metadata(source),
            schedule_status="disabled",
            due=False,
            last_run_status=last_run.status if last_run else None,
            last_refreshed_at=last_refreshed_at,
            last_error=last_run.error if last_run and last_run.status == "failed" else None,
            message="Source is disabled in the registry.",
        )

    if interval is None:
        normalized_frequency = (source.update_frequency or "manual").strip().lower()
        status = "manual" if normalized_frequency in {"manual", ""} else "unknown_frequency"
        message = (
            "Manual source; refresh only when explicitly requested."
            if status == "manual"
            else f"Unsupported update_frequency '{source.update_frequency}'."
        )
        return SourceScheduleItem(
            source_id=source.source_id,
            name=source.name,
            connector=source.connector,
            enabled=True,
            update_frequency=source.update_frequency,
            **source_schedule_metadata(source),
            schedule_status=status,
            due=False,
            last_run_status=last_run.status if last_run else None,
            last_refreshed_at=last_refreshed_at,
            last_error=last_run.error if last_run and last_run.status == "failed" else None,
            message=message,
        )

    if last_refreshed_dt is None:
        return SourceScheduleItem(
            source_id=source.source_id,
            name=source.name,
            connector=source.connector,
            enabled=True,
            update_frequency=source.update_frequency,
            **source_schedule_metadata(source),
            schedule_status="due",
            due=True,
            interval_seconds=int(interval.total_seconds()),
            last_run_status=last_run.status if last_run else None,
            last_error=last_run.error if last_run and last_run.status == "failed" else None,
            next_refresh_at=_format_dt(now),
            message="Scheduled source has no completed refresh yet.",
        )

    next_refresh = last_refreshed_dt + interval
    due = now >= next_refresh
    return SourceScheduleItem(
        source_id=source.source_id,
        name=source.name,
        connector=source.connector,
        enabled=True,
        update_frequency=source.update_frequency,
        **source_schedule_metadata(source),
        schedule_status="due" if due else "not_due",
        due=due,
        interval_seconds=int(interval.total_seconds()),
        last_run_status=last_run.status if last_run else None,
        last_refreshed_at=last_refreshed_at,
        last_error=last_run.error if last_run and last_run.status == "failed" else None,
        next_refresh_at=_format_dt(next_refresh),
        message="Refresh is due." if due else "Refresh is not due yet.",
    )


def _append_source_refresh_run(run: SourceRefreshRun) -> SourceRefreshRun:
    runs = load_runtime_model_list(SOURCE_REFRESH_RUNS_PATH, SourceRefreshRun)
    runs.append(run)
    runs = sorted(runs, key=lambda item: item.started_at)[-100:]
    write_runtime_model_list(SOURCE_REFRESH_RUNS_PATH, runs)
    return run


def _build_refresh_run(
    *,
    run_id: str,
    source_id: str,
    connector: str | None,
    query: str | None,
    limit: int,
    started: datetime,
    completed: datetime,
    result: SourceRefreshResult | None,
    error: str | None,
) -> SourceRefreshRun:
    return SourceRefreshRun(
        run_id=run_id,
        source_id=source_id,
        connector=connector,
        query=query,
        requested_limit=limit,
        status="completed" if result else "failed",
        started_at=_format_dt(started),
        completed_at=_format_dt(completed),
        duration_ms=max(0, int((completed - started).total_seconds() * 1000)),
        error=error,
        result=result,
    )


def refresh_source(
    source_id: str = "src_gdacs_rss",
    query: str | None = None,
    limit: int = 10,
) -> SourceRefreshResult:
    run_id = f"refresh_{uuid4().hex[:12]}"
    started = _now_dt()
    connector: str | None = None

    try:
        registry_item = next(
            (item for item in source_store.load_source_registry() if item.source_id == source_id),
            None,
        )
        if registry_item is None:
            raise UnknownSourceError(f"Unknown source: {source_id}")
        if not registry_item.enabled:
            raise DisabledSourceError(f"Source is disabled: {source_id}")

        connector = registry_item.connector
        fetcher = CONNECTOR_FETCHERS.get(registry_item.connector)
        if fetcher is None:
            raise UnsupportedConnectorError(f"Unsupported connector: {registry_item.connector}")

        refreshed_at = _format_dt(started)
        try:
            fetched_sources = fetcher(limit=limit, query=query, crawled_at=refreshed_at)
        except Exception as exc:
            raise SourceRefreshError(f"Source refresh failed: {exc}") from exc
    except SourceRefreshError as exc:
        completed = _now_dt()
        _append_source_refresh_run(
            _build_refresh_run(
                run_id=run_id,
                source_id=source_id,
                connector=connector,
                query=query,
                limit=limit,
                started=started,
                completed=completed,
                result=None,
                error=str(exc),
            )
        )
        raise

    raw_sources = enrich_sources_with_freshness(
        raw_sources=fetched_sources,
        source_id=registry_item.source_id,
        refreshed_at=refreshed_at,
    )
    write_generated_raw_sources(raw_sources)
    clear_source_caches()

    all_raw_sources = source_store.load_raw_sources()
    generated_candidates = extract_source_candidates(raw_sources)
    all_candidates = source_store.list_extraction_candidates()
    freshness_counts = count_freshness(raw_sources)

    result = SourceRefreshResult(
        source_id=registry_item.source_id,
        connector=registry_item.connector,
        fetched_count=len(raw_sources),
        new_count=freshness_counts["new"],
        updated_count=freshness_counts["updated"],
        seen_count=freshness_counts["seen"],
        generated_candidate_count=len(generated_candidates),
        total_raw_source_count=len(all_raw_sources),
        total_candidate_count=len(all_candidates),
        output_path=str(source_store.GENERATED_RAW_SOURCES_PATH),
        refreshed_at=refreshed_at,
        raw_ids=[source.raw_id for source in raw_sources],
    )
    completed = _now_dt()
    _append_source_refresh_run(
        _build_refresh_run(
            run_id=run_id,
            source_id=source_id,
            connector=registry_item.connector,
            query=query,
            limit=limit,
            started=started,
            completed=completed,
            result=result,
            error=None,
        )
    )
    return result


def refresh_sources_batch(
    *,
    source_ids: list[str] | None = None,
    query: str | None = None,
    limit: int = 10,
) -> SourceRefreshBatchResult:
    batch_id = f"refresh_batch_{uuid4().hex[:12]}"
    started = _now_dt()
    registry_by_source_id = {
        item.source_id: item
        for item in source_store.load_source_registry()
    }
    targets = source_ids if source_ids else enabled_source_ids()
    results: list[SourceRefreshResult] = []
    errors: list[SourceRefreshBatchError] = []

    for source_id in targets:
        registry_item = registry_by_source_id.get(source_id)
        refresh_query = query
        if refresh_query is None and registry_item is not None:
            refresh_query = registry_item.default_query
        try:
            results.append(
                refresh_source(
                    source_id=source_id,
                    query=refresh_query,
                    limit=limit,
                )
            )
        except SourceRefreshError as exc:
            errors.append(
                SourceRefreshBatchError(
                    source_id=source_id,
                    error_type=type(exc).__name__,
                    message=str(exc),
                )
            )

    completed = _now_dt()
    return SourceRefreshBatchResult(
        batch_id=batch_id,
        started_at=_format_dt(started),
        completed_at=_format_dt(completed),
        duration_ms=max(0, int((completed - started).total_seconds() * 1000)),
        requested_count=len(targets),
        completed_count=len(results),
        failed_count=len(errors),
        results=results,
        errors=errors,
    )


def enrich_sources_with_freshness(
    raw_sources: list[RawSourceItem],
    source_id: str,
    refreshed_at: str,
) -> list[RawSourceItem]:
    seen_records = load_source_seen_state()
    enriched_sources: list[RawSourceItem] = []

    for raw_source in raw_sources:
        content_hash = raw_source_content_hash(raw_source)
        previous = seen_records.get(raw_source.raw_id)
        if previous is None:
            freshness_status = "new"
            first_seen_at = refreshed_at
            seen_count = 1
        else:
            freshness_status = "updated" if previous.content_hash != content_hash else "seen"
            first_seen_at = previous.first_seen_at
            seen_count = previous.seen_count + 1

        seen_records[raw_source.raw_id] = SourceSeenRecord(
            raw_id=raw_source.raw_id,
            source_id=source_id,
            first_seen_at=first_seen_at,
            last_seen_at=refreshed_at,
            seen_count=seen_count,
            content_hash=content_hash,
        )
        enriched_sources.append(
            raw_source.model_copy(
                update={
                    "raw_metadata": {
                        **raw_source.raw_metadata,
                        "source_id": source_id,
                        "freshness_status": freshness_status,
                        "first_seen_at": first_seen_at,
                        "last_seen_at": refreshed_at,
                        "seen_count": seen_count,
                        "content_hash": content_hash,
                    }
                }
            )
        )

    write_source_seen_state(seen_records)
    return enriched_sources


def load_source_seen_state() -> dict[str, SourceSeenRecord]:
    if not source_store.SOURCE_SEEN_STATE_PATH.exists():
        return {}
    with source_store.SOURCE_SEEN_STATE_PATH.open("r", encoding="utf-8") as handle:
        records = json.load(handle)

    seen_records: dict[str, SourceSeenRecord] = {}
    for item in records:
        record = SourceSeenRecord.model_validate(item)
        seen_records[record.raw_id] = record
    return seen_records


def write_source_seen_state(seen_records: dict[str, SourceSeenRecord]) -> None:
    source_store.SOURCE_SEEN_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    ordered_records = sorted(seen_records.values(), key=lambda record: record.raw_id)
    source_store.SOURCE_SEEN_STATE_PATH.write_text(
        json.dumps([record.model_dump(mode="json") for record in ordered_records], indent=2) + "\n",
        encoding="utf-8",
    )


def raw_source_content_hash(raw_source: RawSourceItem) -> str:
    stable_payload = {
        "source_name": raw_source.source_name,
        "url": raw_source.url,
        "title": raw_source.title,
        "body": raw_source.body,
        "published_at": raw_source.published_at,
        "metadata": {
            key: value
            for key, value in sorted(raw_source.raw_metadata.items())
            if key not in {
                "content_hash",
                "first_seen_at",
                "freshness_status",
                "last_seen_at",
                "seen_count",
                "source_id",
            }
        },
    }
    encoded = json.dumps(stable_payload, sort_keys=True, ensure_ascii=True).encode("utf-8")
    return hashlib.sha1(encoded).hexdigest()


def count_freshness(raw_sources: list[RawSourceItem]) -> dict[str, int]:
    counts = {"new": 0, "updated": 0, "seen": 0}
    for raw_source in raw_sources:
        status = raw_source.raw_metadata.get("freshness_status")
        if status in counts:
            counts[status] += 1
    return counts


def write_generated_raw_sources(raw_sources: list[RawSourceItem]) -> None:
    source_store.GENERATED_RAW_SOURCES_PATH.parent.mkdir(parents=True, exist_ok=True)
    source_store.GENERATED_RAW_SOURCES_PATH.write_text(
        json.dumps([source.model_dump(mode="json") for source in raw_sources], indent=2) + "\n",
        encoding="utf-8",
    )


def clear_source_caches() -> None:
    source_store.load_raw_sources.cache_clear()
    source_store.load_candidate_decisions.cache_clear()
