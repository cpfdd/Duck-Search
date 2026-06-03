import json
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from app.models import SignalDirection
from app.schemas import (
    ResearchProviderName,
    SourceActivationTargetFrequency,
    SystemSourceActivationDetail,
    SystemSourceActivationStatus,
    SystemDataStatus,
    SystemRecentResearchJob,
    SystemRuntimeFile,
    SystemSourceScheduleStatus,
    SystemStatus,
)
from app.services import audit_actions, research_agent, research_reports, source_refresh, sources
from app.services.llm import get_provider_preflight
from app.services.objects import load_objects, load_observations
from app.services.store import load_events


BACKEND_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
ACTIVATION_FREQUENCIES = {"hourly", "daily", "weekly"}


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _path_label(path: Path) -> str:
    try:
        return str(path.relative_to(BACKEND_ROOT)).replace("\\", "/")
    except ValueError:
        return str(path)


def _updated_at(path: Path) -> str:
    return datetime.fromtimestamp(path.stat().st_mtime, UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _json_item_count(path: Path) -> int | None:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, (list, dict)):
        return len(payload)
    return None


def _runtime_file_status(name: str, path: Path) -> SystemRuntimeFile:
    if not path.exists():
        return SystemRuntimeFile(name=name, path=_path_label(path), exists=False)

    stat = path.stat()
    return SystemRuntimeFile(
        name=name,
        path=_path_label(path),
        exists=True,
        size_bytes=stat.st_size,
        updated_at=_updated_at(path),
        item_count=_json_item_count(path),
    )


def _recent_research_jobs(limit: int = 5) -> list[SystemRecentResearchJob]:
    return [
        SystemRecentResearchJob(
            job_id=job.job_id,
            status=job.status,
            provider=job.request.provider,
            created_at=job.created_at,
            updated_at=job.updated_at,
            completed_at=job.completed_at,
            signal_direction=job.result.signal_direction if job.result else SignalDirection.UNCLEAR,
        )
        for job in research_agent.list_research_jobs(limit=limit)
    ]


def _source_schedule_status() -> SystemSourceScheduleStatus:
    schedule = source_refresh.build_source_schedule_plan()
    next_refresh_values = sorted(
        item.next_refresh_at
        for item in schedule
        if item.enabled and item.next_refresh_at
    )
    return SystemSourceScheduleStatus(
        total_count=len(schedule),
        enabled_count=sum(1 for item in schedule if item.enabled),
        due_count=sum(1 for item in schedule if item.due),
        manual_count=sum(1 for item in schedule if item.schedule_status == "manual"),
        scheduled_ready_count=sum(1 for item in schedule if item.automation_status == "scheduled_ready"),
        scheduled_count=sum(1 for item in schedule if item.automation_status == "scheduled"),
        review_required_count=sum(1 for item in schedule if item.human_review_required),
        disabled_count=sum(1 for item in schedule if item.schedule_status == "disabled"),
        unknown_frequency_count=sum(1 for item in schedule if item.schedule_status == "unknown_frequency"),
        failed_run_count=sum(1 for item in schedule if item.last_run_status == "failed"),
        next_refresh_at=next_refresh_values[0] if next_refresh_values else None,
    )


def _activation_target_frequency(value: str | None) -> SourceActivationTargetFrequency:
    normalized = (value or "").strip().lower()
    if normalized in ACTIVATION_FREQUENCIES:
        return cast(SourceActivationTargetFrequency, normalized)
    return "daily"


def _source_activation_status() -> SystemSourceActivationStatus:
    preflights = [
        source_refresh.build_source_activation_preflight(
            source_id=source.source_id,
            update_frequency=_activation_target_frequency(source.update_frequency),
        )
        for source in sources.load_source_registry()
        if source.automation_status in {"scheduled_ready", "scheduled"}
    ]
    details = [
        SystemSourceActivationDetail(
            source_id=item.source_id,
            name=item.name,
            connector=item.connector,
            current_update_frequency=item.current_update_frequency,
            requested_update_frequency=item.requested_update_frequency,
            ready=item.ready,
            status=item.status,
            blocker_count=len(item.blockers),
            warning_count=len(item.warnings),
            blockers=item.blockers,
            warnings=item.warnings,
            last_run_status=item.last_run_status,
            last_refreshed_at=item.last_refreshed_at,
        )
        for item in preflights
    ]
    return SystemSourceActivationStatus(
        checked_count=len(preflights),
        ready_count=sum(1 for item in preflights if item.ready),
        blocked_count=sum(1 for item in preflights if not item.ready),
        warning_count=sum(len(item.warnings) for item in preflights),
        ready_source_ids=[item.source_id for item in preflights if item.ready],
        blocked_source_ids=[item.source_id for item in preflights if not item.ready],
        warning_source_ids=[item.source_id for item in preflights if item.warnings],
        details=details,
    )


def build_system_status() -> SystemStatus:
    events = load_events()
    objects = load_objects()
    observations = load_observations()
    raw_sources = sources.load_raw_sources()
    candidate_queue = sources.list_candidate_queue()
    candidate_clusters = sources.list_candidate_clusters()
    provider_names: list[ResearchProviderName] = ["mock", "openai", "gemini"]
    provider_statuses = [get_provider_preflight(provider) for provider in provider_names]
    schedule_status = _source_schedule_status()
    activation_status = _source_activation_status()

    data = SystemDataStatus(
        event_count=len(events),
        object_count=len(objects),
        observation_count=len(observations),
        raw_source_count=len(raw_sources),
        candidate_count=len(candidate_queue),
        accepted_candidate_count=sum(1 for item in candidate_queue if item.status == "accepted"),
        candidate_cluster_count=len(candidate_clusters),
        source_refresh_run_count=source_refresh.count_source_refresh_runs(),
        research_job_count=research_agent.count_research_jobs(),
        saved_report_count=research_reports.count_saved_research_reports(),
    )
    runtime_files = [
        _runtime_file_status("research_jobs", research_agent.RESEARCH_JOBS_PATH),
        _runtime_file_status("research_reports", research_reports.RESEARCH_REPORTS_PATH),
        _runtime_file_status("gdacs_raw_sources", sources.GENERATED_RAW_SOURCES_PATH),
        _runtime_file_status("source_seen_state", sources.SOURCE_SEEN_STATE_PATH),
        _runtime_file_status("source_refresh_runs", source_refresh.SOURCE_REFRESH_RUNS_PATH),
        _runtime_file_status("audit_action_logs", audit_actions.AUDIT_ACTION_LOG_PATH),
        _runtime_file_status("candidate_decisions", sources.DECISIONS_PATH),
        _runtime_file_status("openai_live_smoke_reports", DATA_DIR / "raw" / "openai_live_smoke_reports.json"),
    ]
    data_degraded = False
    warnings: list[str] = []
    if data.event_count == 0:
        data_degraded = True
        warnings.append("No seed events are loaded.")
    if data.object_count == 0 or data.observation_count == 0:
        data_degraded = True
        warnings.append("Object timeline seed data is incomplete.")
    if data.raw_source_count == 0 or data.candidate_count == 0:
        data_degraded = True
        warnings.append("No raw sources or extraction candidates are loaded.")
    openai_status = next((provider for provider in provider_statuses if provider.provider == "openai"), None)
    if openai_status and not openai_status.ready:
        warnings.append(f"OpenAI live provider is not ready: {openai_status.status}.")
    if schedule_status.failed_run_count:
        warnings.append(f"{schedule_status.failed_run_count} source refresh run failed recently.")
    if schedule_status.unknown_frequency_count:
        warnings.append(f"{schedule_status.unknown_frequency_count} source has an unsupported refresh frequency.")
    if activation_status.blocked_count:
        data_degraded = True
        warnings.append(f"{activation_status.blocked_count} source activation preflight is blocked.")
    if activation_status.warning_count:
        warnings.append(f"{activation_status.warning_count} source activation preflight warning(s) need review.")

    return SystemStatus(
        status="degraded" if data_degraded else "ok",
        generated_at=_now(),
        data=data,
        source_schedule=schedule_status,
        source_activation=activation_status,
        providers=provider_statuses,
        runtime_files=runtime_files,
        recent_research_jobs=_recent_research_jobs(),
        warnings=warnings,
    )
