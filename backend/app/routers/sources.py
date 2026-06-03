from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Query

from app.schemas import (
    CandidateDecision,
    CandidateDecisionRequest,
    CandidateEvidenceCluster,
    CandidateQueueItem,
    ExtractedEventCandidate,
    PublicClueSubmissionRequest,
    PublicClueSubmissionResponse,
    RawSourceItem,
    SourceActivationPreflight,
    SourceActivationProof,
    SourceActivationProofRequest,
    SourceActivationTargetFrequency,
    SourceRefreshBatchRequest,
    SourceRefreshBatchResult,
    SourceRefreshDryRunResult,
    SourceRefreshRequest,
    SourceRefreshResult,
    SourceRefreshRun,
    SourceScheduledRefreshRequest,
    SourceScheduledRefreshResult,
    SourceRegistryItem,
    SourceScheduleItem,
    SourceScheduleUpdateRequest,
)
from app.services.source_refresh import (
    DisabledSourceError,
    SourceRefreshError,
    UnknownSourceError,
    UnsupportedConnectorError,
    build_source_activation_preflight,
    build_scheduled_refresh_dry_run,
    build_source_schedule_plan,
    execute_scheduled_refresh,
    list_source_refresh_runs,
    refresh_source,
    refresh_sources_batch,
    run_source_activation_proof,
)
from app.services.sources import (
    extract_candidate_from_source,
    get_raw_source,
    list_candidate_clusters,
    list_candidate_queue,
    list_extraction_candidates,
    load_raw_sources,
    load_source_registry,
    submit_public_clue,
    SourceRegistryUpdateError,
    update_source_schedule_config,
    upsert_candidate_decision,
)


router = APIRouter()


@router.get("/sources/raw", response_model=list[RawSourceItem])
def raw_sources_index() -> list[RawSourceItem]:
    return load_raw_sources()


@router.get("/sources/registry", response_model=list[SourceRegistryItem])
def source_registry_index() -> list[SourceRegistryItem]:
    return load_source_registry()


@router.get("/sources/{source_id}/activation-preflight", response_model=SourceActivationPreflight)
def source_activation_preflight_show(
    source_id: str,
    update_frequency: SourceActivationTargetFrequency = Query(default="daily"),
) -> SourceActivationPreflight:
    try:
        return build_source_activation_preflight(
            source_id=source_id,
            update_frequency=update_frequency,
        )
    except UnknownSourceError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/sources/{source_id}/activation-proof", response_model=SourceActivationProof)
def source_activation_proof_create(
    source_id: str,
    request: SourceActivationProofRequest,
) -> SourceActivationProof:
    try:
        return run_source_activation_proof(
            source_id=source_id,
            update_frequency=request.update_frequency,
            limit=request.limit,
        )
    except UnknownSourceError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (DisabledSourceError, UnsupportedConnectorError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SourceRefreshError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/sources/schedule", response_model=list[SourceScheduleItem])
def source_schedule_index() -> list[SourceScheduleItem]:
    return build_source_schedule_plan()


@router.patch("/sources/{source_id}/schedule", response_model=SourceRegistryItem)
def source_schedule_update(
    source_id: str,
    request: SourceScheduleUpdateRequest,
) -> SourceRegistryItem:
    if request.update_frequency != "manual" and request.automation_status == "scheduled":
        try:
            preflight = build_source_activation_preflight(
                source_id=source_id,
                update_frequency=request.update_frequency,
            )
        except UnknownSourceError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        if not preflight.ready:
            raise HTTPException(
                status_code=409,
                detail={
                    "message": f"Activation preflight blocked {source_id}.",
                    "blockers": preflight.blockers,
                },
            )

    try:
        return update_source_schedule_config(
            source_id=source_id,
            update_frequency=request.update_frequency,
            automation_status=request.automation_status,
            automation_notes=request.automation_notes,
        )
    except SourceRegistryUpdateError as exc:
        status_code = 404 if str(exc).startswith("Unknown source") else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc


@router.get("/sources/refresh/dry-run", response_model=SourceRefreshDryRunResult)
def source_refresh_dry_run(limit: int = Query(default=10, ge=1, le=100)) -> SourceRefreshDryRunResult:
    return build_scheduled_refresh_dry_run(limit=limit)


@router.post("/sources/refresh/scheduled", response_model=SourceScheduledRefreshResult)
def source_scheduled_refresh_create(request: SourceScheduledRefreshRequest) -> SourceScheduledRefreshResult:
    return execute_scheduled_refresh(limit=request.limit)


@router.post("/sources/refresh", response_model=SourceRefreshResult)
def source_refresh_create(request: SourceRefreshRequest) -> SourceRefreshResult:
    try:
        return refresh_source(
            source_id=request.source_id,
            query=request.query,
            limit=request.limit,
        )
    except UnknownSourceError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (DisabledSourceError, UnsupportedConnectorError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SourceRefreshError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/sources/refresh/batch", response_model=SourceRefreshBatchResult)
def source_refresh_batch_create(request: SourceRefreshBatchRequest) -> SourceRefreshBatchResult:
    return refresh_sources_batch(
        source_ids=request.source_ids,
        query=request.query,
        limit=request.limit,
    )


@router.get("/sources/refresh/runs", response_model=list[SourceRefreshRun])
def source_refresh_runs_index(limit: int = Query(default=20, ge=1, le=100)) -> list[SourceRefreshRun]:
    return list_source_refresh_runs(limit=limit)


@router.get("/sources/raw/{raw_id}", response_model=RawSourceItem)
def raw_sources_show(raw_id: str) -> RawSourceItem:
    raw_source = get_raw_source(raw_id)
    if raw_source is None:
        raise HTTPException(status_code=404, detail="Raw source not found")
    return raw_source


@router.get("/sources/candidates", response_model=list[ExtractedEventCandidate])
def extraction_candidates_index() -> list[ExtractedEventCandidate]:
    return list_extraction_candidates()


@router.get("/sources/candidates/queue", response_model=list[CandidateQueueItem])
def candidate_queue_index() -> list[CandidateQueueItem]:
    return list_candidate_queue()


@router.get("/sources/candidates/clusters", response_model=list[CandidateEvidenceCluster])
def candidate_cluster_index() -> list[CandidateEvidenceCluster]:
    return list_candidate_clusters()


@router.post("/sources/submit", response_model=PublicClueSubmissionResponse, status_code=201)
def public_clue_submit(request: PublicClueSubmissionRequest) -> PublicClueSubmissionResponse:
    raw_source = submit_public_clue(request)
    return PublicClueSubmissionResponse(
        raw_id=raw_source.raw_id,
        created_at=raw_source.crawled_at or raw_source.published_at or datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        message="线索已收录，等待人工审核。",
    )


@router.post("/sources/candidates/{raw_id}/decision", response_model=CandidateDecision)
def candidate_decision_update(
    raw_id: str,
    request: CandidateDecisionRequest,
) -> CandidateDecision:
    if get_raw_source(raw_id) is None:
        raise HTTPException(status_code=404, detail="Raw source not found")

    decision = CandidateDecision(
        raw_id=raw_id,
        status=request.status,
        reason=request.reason,
        decided_at=request.decided_at or datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    )
    return upsert_candidate_decision(decision)


@router.post("/sources/extract", response_model=ExtractedEventCandidate)
def source_extract(raw_source: RawSourceItem) -> ExtractedEventCandidate:
    candidate = extract_candidate_from_source(raw_source)
    if candidate is None:
        raise HTTPException(
            status_code=422,
            detail="Raw source did not contain enough location and event signal for extraction",
        )
    return candidate
