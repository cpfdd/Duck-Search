from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from app.schemas import (
    AuditActionLogCreateRequest,
    AuditActionLogEntry,
    AuditActionLogSummary,
    AuditActionName,
    AuditActionStatus,
)
from app.services.runtime_store import load_runtime_model_list, write_runtime_model_list


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
AUDIT_ACTION_LOG_PATH = DATA_DIR / "raw" / "audit_action_logs.json"
AUDIT_ACTION_NAMES: tuple[AuditActionName, ...] = ("review", "use", "monitor", "refresh", "research")
AUDIT_ACTION_STATUSES: tuple[AuditActionStatus, ...] = ("completed", "failed")


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _filter_audit_action_logs(
    logs: list[AuditActionLogEntry],
    raw_id: str | None = None,
    action: AuditActionName | None = None,
    status: AuditActionStatus | None = None,
) -> list[AuditActionLogEntry]:
    if raw_id:
        raw_id_query = raw_id.lower()
        logs = [item for item in logs if raw_id_query in item.raw_id.lower()]
    if action:
        logs = [item for item in logs if item.action == action]
    if status:
        logs = [item for item in logs if item.status == status]
    return logs


def list_audit_action_logs(
    limit: int = 20,
    raw_id: str | None = None,
    action: AuditActionName | None = None,
    status: AuditActionStatus | None = None,
) -> list[AuditActionLogEntry]:
    logs = load_runtime_model_list(AUDIT_ACTION_LOG_PATH, AuditActionLogEntry)
    logs = _filter_audit_action_logs(logs, raw_id=raw_id, action=action, status=status)
    return sorted(logs, key=lambda item: item.created_at, reverse=True)[:limit]


def summarize_audit_action_logs(
    raw_id: str | None = None,
    action: AuditActionName | None = None,
    status: AuditActionStatus | None = None,
) -> AuditActionLogSummary:
    logs = load_runtime_model_list(AUDIT_ACTION_LOG_PATH, AuditActionLogEntry)
    logs = _filter_audit_action_logs(logs, raw_id=raw_id, action=action, status=status)
    action_counts = {name: 0 for name in AUDIT_ACTION_NAMES}
    status_counts = {name: 0 for name in AUDIT_ACTION_STATUSES}
    for item in logs:
        action_counts[item.action] = action_counts.get(item.action, 0) + 1
        status_counts[item.status] = status_counts.get(item.status, 0) + 1
    return AuditActionLogSummary(
        total_count=len(logs),
        completed_count=status_counts["completed"],
        failed_count=status_counts["failed"],
        raw_source_count=len({item.raw_id for item in logs}),
        action_counts=action_counts,
        status_counts=status_counts,
        latest_action_at=max((item.created_at for item in logs), default=None),
    )


def count_audit_action_logs() -> int:
    return len(load_runtime_model_list(AUDIT_ACTION_LOG_PATH, AuditActionLogEntry))


def create_audit_action_log(request: AuditActionLogCreateRequest) -> AuditActionLogEntry:
    logs = load_runtime_model_list(AUDIT_ACTION_LOG_PATH, AuditActionLogEntry)
    entry = AuditActionLogEntry(
        **request.model_dump(),
        action_id=f"audit_action_{uuid4().hex[:12]}",
        created_at=_now(),
    )
    logs.append(entry)
    write_runtime_model_list(AUDIT_ACTION_LOG_PATH, sorted(logs, key=lambda item: item.created_at))
    return entry
