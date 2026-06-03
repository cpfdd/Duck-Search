from datetime import UTC, datetime
from pathlib import Path

from app.models import SignalDirection
from app.schemas import (
    ResearchCitation,
    ResearchJob,
    ResearchProviderName,
    ResearchReport,
    ResearchReportEvidenceRow,
    ResearchReportListItem,
    ResearchReportMetric,
    ResearchReportReviewStatus,
    ResearchReportReviewUpdateRequest,
)
from app.services.runtime_store import load_runtime_model_list, write_runtime_model_list


class ResearchReportUnavailableError(Exception):
    """Raised when a Research Job cannot be turned into a report yet."""


class ResearchReportNotFoundError(Exception):
    """Raised when a saved report id does not exist in the local report store."""


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
RESEARCH_REPORTS_PATH = DATA_DIR / "raw" / "research_reports.json"
_SAVED_REPORTS: dict[str, ResearchReport] = {}
_SAVED_REPORTS_LOADED = False


_VERDICT_LABELS = {
    SignalDirection.TOWARD_YES: "Evidence leans YES",
    SignalDirection.TOWARD_NO: "Evidence leans NO",
    SignalDirection.MIXED: "Evidence is mixed",
    SignalDirection.UNCLEAR: "Evidence is unclear",
    SignalDirection.INFORMATIONAL_ONLY: "Informational only",
}


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def reset_research_report_store() -> None:
    global _SAVED_REPORTS_LOADED
    _SAVED_REPORTS.clear()
    _SAVED_REPORTS_LOADED = False


def _load_reports_from_disk() -> list[ResearchReport]:
    return load_runtime_model_list(RESEARCH_REPORTS_PATH, ResearchReport)


def _ensure_reports_loaded() -> None:
    global _SAVED_REPORTS_LOADED
    if _SAVED_REPORTS_LOADED:
        return

    _SAVED_REPORTS.clear()
    for report in _load_reports_from_disk():
        _SAVED_REPORTS[report.report_id] = report
    _SAVED_REPORTS_LOADED = True


def _persist_reports() -> None:
    reports = sorted(
        _SAVED_REPORTS.values(),
        key=lambda report: report.saved_at or report.generated_at,
    )
    write_runtime_model_list(RESEARCH_REPORTS_PATH, reports)


def _upsert_saved_report(report: ResearchReport) -> ResearchReport:
    _ensure_reports_loaded()
    _SAVED_REPORTS[report.report_id] = report
    _persist_reports()
    return report


def _preserve_saved_review_state(report: ResearchReport) -> ResearchReport:
    _ensure_reports_loaded()
    saved_report = _SAVED_REPORTS.get(report.report_id)
    if saved_report is None:
        return report
    return report.model_copy(
        update={
            "review_status": saved_report.review_status,
            "review_note": saved_report.review_note,
            "reviewed_at": saved_report.reviewed_at,
        }
    )


def _shorten(value: str, limit: int = 92) -> str:
    compact = " ".join(value.split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1].rstrip() + "..."


def _query_from_job(job: ResearchJob) -> str:
    if job.result and job.result.query:
        return job.result.query
    return " ".join(
        part
        for part in [
            job.request.market_question,
            job.request.query,
            job.request.polymarket_url,
        ]
        if part
    ).strip()


def _citation_urls(citation_ids: list[str], citations: list[ResearchCitation]) -> list[str]:
    citation_by_id = {citation.citation_id: citation for citation in citations}
    return [
        citation_by_id[citation_id].url
        for citation_id in citation_ids
        if citation_id in citation_by_id
    ]


def _build_evidence_rows(job: ResearchJob) -> list[ResearchReportEvidenceRow]:
    if job.result is None:
        return []

    return [
        ResearchReportEvidenceRow(
            evidence_id=item.evidence_id,
            claim=item.claim,
            summary=item.summary,
            signal_direction=item.signal_direction,
            confidence=item.confidence,
            relevance_score=item.relevance_score,
            event_id=item.event_id,
            event_time=item.event_time,
            location_text=item.location_text,
            citation_ids=item.citation_ids,
            source_urls=_citation_urls(item.citation_ids, job.result.citations),
            provenance=item.provenance,
        )
        for item in job.result.evidence
    ]


def _build_metrics(job: ResearchJob) -> list[ResearchReportMetric]:
    result = job.result
    if result is None:
        return []

    return [
        ResearchReportMetric(label="Provider", value=result.provider),
        ResearchReportMetric(label="Signal", value=result.signal_direction.value),
        ResearchReportMetric(label="Confidence", value=f"{result.confidence:.0%}"),
        ResearchReportMetric(label="Findings", value=str(len(result.findings))),
        ResearchReportMetric(label="Evidence", value=str(len(result.evidence))),
        ResearchReportMetric(label="Citations", value=str(len(result.citations))),
    ]


def _build_key_findings(job: ResearchJob) -> list[str]:
    if job.result is None:
        return []
    return [
        f"{finding.title}: {finding.conclusion}"
        for finding in job.result.findings
        if finding.title and finding.conclusion
    ]


def _build_audit_notes(job: ResearchJob) -> list[str]:
    notes = [
        f"Research Job status: {job.status}.",
        f"Research provider: {job.request.provider}.",
        "Report generated from stored Research Job output; API keys are never included.",
    ]
    if job.request.provider == "mock":
        notes.append("Mock provider uses local stored GEO event data only.")
    if job.request.provider == "openai":
        notes.append("OpenAI provider output must include URL citations when citations are required.")
    if job.result and any(item.provenance for item in job.result.evidence):
        notes.append("One or more evidence rows include event provenance from the canonical event store.")
    return notes


def _bullet_list(items: list[str]) -> str:
    if not items:
        return "- None"
    return "\n".join(f"- {item}" for item in items)


def _build_markdown(
    *,
    title: str,
    query: str,
    verdict: str,
    job: ResearchJob,
    evidence_rows: list[ResearchReportEvidenceRow],
    key_findings: list[str],
    audit_notes: list[str],
) -> str:
    result = job.result
    if result is None:
        raise ResearchReportUnavailableError("Research Job has no result to render.")

    evidence_lines = [
        (
            f"- {item.claim} "
            f"({item.signal_direction.value}, confidence {item.confidence:.0%})"
            f"{_provenance_suffix(item)}"
        )
        for item in evidence_rows
    ]
    citation_lines = [
        f"- [{citation.source_name}]({citation.url})"
        for citation in result.citations
    ]

    return "\n\n".join(
        [
            f"# {title}",
            f"Query: {query}",
            f"Verdict: {verdict}",
            f"Confidence: {result.confidence:.0%}",
            "## Summary\n" + result.summary,
            "## Key Findings\n" + _bullet_list(key_findings),
            "## Evidence\n" + _bullet_list(evidence_lines),
            "## Citations\n" + _bullet_list(citation_lines),
            "## Limitations\n" + _bullet_list(result.limitations),
            "## Audit Notes\n" + _bullet_list(audit_notes),
        ]
    )


def _provenance_suffix(item: ResearchReportEvidenceRow) -> str:
    if item.provenance is None:
        return ""
    parts = [
        item.provenance.candidate_status or item.provenance.provenance_type,
        item.provenance.raw_id,
    ]
    label = " / ".join(part for part in parts if part)
    return f" [{label}]" if label else ""


def build_research_report(job: ResearchJob) -> ResearchReport:
    if job.status != "completed" or job.result is None:
        raise ResearchReportUnavailableError("Research Job must be completed before a report can be generated.")

    query = _query_from_job(job) or "Untitled research query"
    title = f"Research Brief: {_shorten(query)}"
    verdict = _VERDICT_LABELS.get(job.result.signal_direction, "Evidence is unclear")
    evidence_rows = _build_evidence_rows(job)
    key_findings = _build_key_findings(job)
    audit_notes = _build_audit_notes(job)
    markdown = _build_markdown(
        title=title,
        query=query,
        verdict=verdict,
        job=job,
        evidence_rows=evidence_rows,
        key_findings=key_findings,
        audit_notes=audit_notes,
    )

    return ResearchReport(
        report_id=f"report_{job.job_id}",
        job_id=job.job_id,
        provider=job.result.provider,
        title=title,
        query=query,
        verdict_label=verdict,
        signal_direction=job.result.signal_direction,
        confidence=job.result.confidence,
        summary=job.result.summary,
        metrics=_build_metrics(job),
        key_findings=key_findings,
        evidence=evidence_rows,
        citations=job.result.citations,
        limitations=job.result.limitations,
        audit_notes=audit_notes,
        markdown=markdown,
        generated_at=job.result.generated_at,
    )


def save_research_report(report: ResearchReport) -> ResearchReport:
    return _upsert_saved_report(
        _preserve_saved_review_state(report).model_copy(update={"saved_at": _now()})
    )


def save_research_report_for_job(job: ResearchJob) -> ResearchReport:
    return save_research_report(build_research_report(job))


def get_saved_research_report(report_id: str) -> ResearchReport:
    _ensure_reports_loaded()
    report = _SAVED_REPORTS.get(report_id)
    if report is None:
        raise ResearchReportNotFoundError(report_id)
    return report


def _list_item(report: ResearchReport) -> ResearchReportListItem:
    return ResearchReportListItem(
        report_id=report.report_id,
        job_id=report.job_id,
        provider=report.provider,
        title=report.title,
        query=report.query,
        verdict_label=report.verdict_label,
        signal_direction=report.signal_direction,
        confidence=report.confidence,
        evidence_count=len(report.evidence),
        citation_count=len(report.citations),
        generated_at=report.generated_at,
        saved_at=report.saved_at,
        review_status=report.review_status,
        reviewed_at=report.reviewed_at,
    )


def _report_matches_query(report: ResearchReport, query: str | None) -> bool:
    if not query:
        return True
    normalized_query = query.strip().lower()
    if not normalized_query:
        return True
    searchable_text = " ".join(
        [
            report.title,
            report.query,
            report.verdict_label,
            report.summary,
            report.review_note or "",
            " ".join(report.key_findings),
        ]
    ).lower()
    return normalized_query in searchable_text


def list_saved_research_reports(
    limit: int = 20,
    review_status: ResearchReportReviewStatus | None = None,
    provider: ResearchProviderName | None = None,
    query: str | None = None,
) -> list[ResearchReportListItem]:
    _ensure_reports_loaded()
    reports = [
        report
        for report in _SAVED_REPORTS.values()
        if (review_status is None or report.review_status == review_status)
        and (provider is None or report.provider == provider)
        and _report_matches_query(report, query)
    ]
    reports = sorted(reports, key=lambda report: report.saved_at or report.generated_at, reverse=True)
    return [_list_item(report) for report in reports[:limit]]


def count_saved_research_reports() -> int:
    _ensure_reports_loaded()
    return len(_SAVED_REPORTS)


def update_saved_research_report_review(
    report_id: str,
    request: ResearchReportReviewUpdateRequest,
) -> ResearchReport:
    _ensure_reports_loaded()
    report = _SAVED_REPORTS.get(report_id)
    if report is None:
        raise ResearchReportNotFoundError(report_id)

    updated = report.model_copy(
        update={
            "review_status": request.review_status,
            "review_note": request.review_note,
            "reviewed_at": _now(),
        }
    )
    return _upsert_saved_report(updated)
