from fastapi import APIRouter, Query, status

from app.schemas import (
    AuditActionLogCreateRequest,
    AuditActionLogEntry,
    AuditActionLogSummary,
    AuditActionName,
    AuditActionStatus,
)
from app.services.audit_actions import (
    create_audit_action_log,
    list_audit_action_logs,
    summarize_audit_action_logs,
)


router = APIRouter()


@router.get("/audit/actions", response_model=list[AuditActionLogEntry])
def audit_actions_index(
    limit: int = Query(default=20, ge=1, le=100),
    raw_id: str | None = None,
    action: AuditActionName | None = None,
    status: AuditActionStatus | None = None,
) -> list[AuditActionLogEntry]:
    return list_audit_action_logs(limit=limit, raw_id=raw_id, action=action, status=status)


@router.get("/audit/actions/summary", response_model=AuditActionLogSummary)
def audit_actions_summary(
    raw_id: str | None = None,
    action: AuditActionName | None = None,
    status: AuditActionStatus | None = None,
) -> AuditActionLogSummary:
    return summarize_audit_action_logs(raw_id=raw_id, action=action, status=status)


@router.post(
    "/audit/actions",
    response_model=AuditActionLogEntry,
    status_code=status.HTTP_201_CREATED,
)
def audit_action_create(request: AuditActionLogCreateRequest) -> AuditActionLogEntry:
    return create_audit_action_log(request)
