from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import PlainTextResponse

from app.schemas import (
    ResearchJob,
    ResearchJobRequest,
    ResearchProviderName,
    ResearchProviderPreflight,
    ResearchReport,
    ResearchReportListItem,
    ResearchReportReviewStatus,
    ResearchReportReviewUpdateRequest,
)
from app.services.llm import LLMConfigurationError, UnsupportedLLMProviderError, get_provider_preflight
from app.services.research_agent import (
    ResearchJobNotFoundError,
    create_research_job,
    get_research_job,
    list_research_jobs,
)
from app.services.research_reports import (
    ResearchReportNotFoundError,
    ResearchReportUnavailableError,
    build_research_report,
    get_saved_research_report,
    list_saved_research_reports,
    save_research_report_for_job,
    update_saved_research_report_review,
)


router = APIRouter()


@router.get("/research/providers/{provider}/preflight", response_model=ResearchProviderPreflight)
def research_provider_preflight(provider: ResearchProviderName) -> ResearchProviderPreflight:
    return get_provider_preflight(provider)


@router.post(
    "/research/jobs",
    response_model=ResearchJob,
    status_code=status.HTTP_201_CREATED,
)
def research_job_create(request: ResearchJobRequest) -> ResearchJob:
    try:
        return create_research_job(request)
    except (LLMConfigurationError, UnsupportedLLMProviderError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/research/jobs", response_model=list[ResearchJob])
def research_jobs_index(limit: int = Query(default=20, ge=1, le=100)) -> list[ResearchJob]:
    return list_research_jobs(limit=limit)


@router.get("/research/jobs/{job_id}", response_model=ResearchJob)
def research_jobs_show(job_id: str) -> ResearchJob:
    try:
        return get_research_job(job_id)
    except ResearchJobNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Research job not found") from exc


@router.get("/research/jobs/{job_id}/report", response_model=ResearchReport)
def research_job_report(job_id: str) -> ResearchReport:
    try:
        return build_research_report(get_research_job(job_id))
    except ResearchJobNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Research job not found") from exc
    except ResearchReportUnavailableError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post(
    "/research/jobs/{job_id}/report/save",
    response_model=ResearchReport,
    status_code=status.HTTP_201_CREATED,
)
def research_job_report_save(job_id: str) -> ResearchReport:
    try:
        return save_research_report_for_job(get_research_job(job_id))
    except ResearchJobNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Research job not found") from exc
    except ResearchReportUnavailableError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/research/jobs/{job_id}/report.md", response_class=PlainTextResponse)
def research_job_report_markdown(job_id: str) -> str:
    try:
        return build_research_report(get_research_job(job_id)).markdown
    except ResearchJobNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Research job not found") from exc
    except ResearchReportUnavailableError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/research/reports", response_model=list[ResearchReportListItem])
def research_reports_index(
    limit: int = Query(default=20, ge=1, le=100),
    review_status: ResearchReportReviewStatus | None = None,
    provider: ResearchProviderName | None = None,
    query: str | None = Query(default=None, min_length=1, max_length=200),
) -> list[ResearchReportListItem]:
    return list_saved_research_reports(
        limit=limit,
        review_status=review_status,
        provider=provider,
        query=query,
    )


@router.get("/research/reports/{report_id}.md", response_class=PlainTextResponse)
def research_reports_markdown(report_id: str) -> str:
    try:
        return get_saved_research_report(report_id).markdown
    except ResearchReportNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Research report not found") from exc


@router.get("/research/reports/{report_id}", response_model=ResearchReport)
def research_reports_show(report_id: str) -> ResearchReport:
    try:
        return get_saved_research_report(report_id)
    except ResearchReportNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Research report not found") from exc


@router.patch("/research/reports/{report_id}/review", response_model=ResearchReport)
def research_reports_review_update(
    report_id: str,
    request: ResearchReportReviewUpdateRequest,
) -> ResearchReport:
    try:
        return update_saved_research_report_review(report_id, request)
    except ResearchReportNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Research report not found") from exc
