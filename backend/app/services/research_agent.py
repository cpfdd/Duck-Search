from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4

from app.models import SignalDirection, SourceType
from app.schemas import (
    GeoEvent,
    ResearchCitation,
    ResearchEvidenceItem,
    ResearchFinding,
    ResearchJob,
    ResearchJobRequest,
    ResearchResult,
)
from app.services.llm import ensure_supported_provider, run_openai_research
from app.services.matcher import match_events_to_market
from app.services.runtime_store import load_runtime_model_list, write_runtime_model_list
from app.services.store import list_events


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
RESEARCH_JOBS_PATH = DATA_DIR / "raw" / "research_jobs.json"
_RESEARCH_JOBS: dict[str, ResearchJob] = {}
_RESEARCH_JOBS_LOADED = False


class ResearchJobNotFoundError(Exception):
    """Raised when a research job id does not exist in the local job store."""


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def reset_research_job_store() -> None:
    global _RESEARCH_JOBS_LOADED
    _RESEARCH_JOBS.clear()
    _RESEARCH_JOBS_LOADED = False


def _load_research_jobs_from_disk() -> list[ResearchJob]:
    return load_runtime_model_list(RESEARCH_JOBS_PATH, ResearchJob)


def _ensure_research_jobs_loaded() -> None:
    global _RESEARCH_JOBS_LOADED
    if _RESEARCH_JOBS_LOADED:
        return

    _RESEARCH_JOBS.clear()
    for job in _load_research_jobs_from_disk():
        _RESEARCH_JOBS[job.job_id] = job
    _RESEARCH_JOBS_LOADED = True


def _persist_research_jobs() -> None:
    jobs = sorted(_RESEARCH_JOBS.values(), key=lambda job: job.created_at)
    write_runtime_model_list(RESEARCH_JOBS_PATH, jobs)


def _upsert_research_job(job: ResearchJob) -> ResearchJob:
    _ensure_research_jobs_loaded()
    _RESEARCH_JOBS[job.job_id] = job
    _persist_research_jobs()
    return job


def _query_text(request: ResearchJobRequest) -> str:
    parts = [request.market_question, request.query]
    if request.polymarket_url:
        parts.append(_slug_text(request.polymarket_url))
    return " ".join(part for part in parts if part).strip()


def _slug_text(url: str) -> str:
    parsed = urlparse(url)
    path = parsed.path.strip("/")
    if not path:
        return url
    return path.replace("/", " ").replace("-", " ").replace("_", " ")


def _source_type(value: str) -> SourceType:
    try:
        return SourceType(value)
    except ValueError:
        return SourceType.OTHER


def _matched_events(request: ResearchJobRequest, events: list[GeoEvent]) -> list[GeoEvent]:
    query = _query_text(request)
    matches = match_events_to_market(
        events=events,
        market_question=query,
        tags=[],
        min_relevance_score=0.2,
    )
    event_by_id = {event.event_id: event for event in events}
    return [
        event_by_id[match.event_id]
        for match in matches[: request.max_evidence_items]
        if match.event_id in event_by_id
    ]


def _build_citations(event: GeoEvent, accessed_at: str) -> list[ResearchCitation]:
    citations: list[ResearchCitation] = []
    for index, source in enumerate(event.sources, start=1):
        citations.append(
            ResearchCitation(
                citation_id=f"cite_{event.event_id}_{index}",
                source_name=source.source_name,
                url=source.url,
                title=event.title,
                source_type=_source_type(source.source_type),
                published_at=source.published_at,
                accessed_at=accessed_at,
                snippet=event.summary,
            )
        )
    return citations


def _direction_from_related_market(event: GeoEvent, query: str) -> SignalDirection:
    query_lower = query.lower()
    for related_market in event.related_markets:
        title = related_market.market_title.lower()
        if title in query_lower or any(token in query_lower for token in title.split()[:4]):
            return related_market.signal_direction
    if event.related_markets:
        return event.related_markets[0].signal_direction
    return SignalDirection.UNCLEAR


def _build_evidence(
    request: ResearchJobRequest,
    events: list[GeoEvent],
    accessed_at: str,
) -> tuple[list[ResearchEvidenceItem], list[ResearchCitation]]:
    query = _query_text(request)
    matched_events = _matched_events(request, events)
    evidence: list[ResearchEvidenceItem] = []
    citations: list[ResearchCitation] = []

    for event in matched_events:
        event_citations = _build_citations(event, accessed_at)
        citations.extend(event_citations)
        relevance = max(
            [market.relevance_score for market in event.related_markets],
            default=event.event_confidence,
        )
        evidence.append(
            ResearchEvidenceItem(
                evidence_id=f"evidence_{event.event_id}",
                claim=f"{event.title} at {event.location_text}",
                summary=event.summary,
                event_id=event.event_id,
                event_time=event.event_time,
                location_text=event.location_text,
                relevance_score=round(min(relevance, 1.0), 2),
                confidence=round((event.event_confidence + event.location_confidence) / 2, 2),
                signal_direction=_direction_from_related_market(event, query),
                citation_ids=[citation.citation_id for citation in event_citations],
                provenance=event.provenance,
            )
        )

    return evidence, citations


def _dominant_signal(evidence: list[ResearchEvidenceItem]) -> SignalDirection:
    if not evidence:
        return SignalDirection.UNCLEAR

    counts: dict[SignalDirection, int] = {}
    for item in evidence:
        counts[item.signal_direction] = counts.get(item.signal_direction, 0) + 1

    ranked = sorted(counts.items(), key=lambda pair: pair[1], reverse=True)
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        return SignalDirection.MIXED
    return ranked[0][0]


def _average_confidence(evidence: list[ResearchEvidenceItem]) -> float:
    if not evidence:
        return 0.0
    return round(sum(item.confidence for item in evidence) / len(evidence), 2)


def run_mock_research(request: ResearchJobRequest) -> ResearchResult:
    accessed_at = _now()
    query = _query_text(request)
    events = list_events(limit=500)
    evidence, citations = _build_evidence(request, events, accessed_at)
    signal_direction = _dominant_signal(evidence)
    confidence = _average_confidence(evidence)

    findings = [
        ResearchFinding(
            finding_id="finding_evidence_coverage",
            title="Stored GEO evidence coverage",
            conclusion=(
                f"Matched {len(evidence)} stored GEO event(s) to the research input. "
                "This run did not use live web search."
            ),
            confidence=confidence,
            signal_direction=signal_direction,
            evidence_ids=[item.evidence_id for item in evidence],
        )
    ]

    if evidence:
        findings.append(
            ResearchFinding(
                finding_id="finding_top_signal",
                title="Directional signal",
                conclusion=(
                    f"The strongest current signal is {signal_direction.value}, "
                    f"led by {evidence[0].claim}."
                ),
                confidence=evidence[0].confidence,
                signal_direction=signal_direction,
                evidence_ids=[evidence[0].evidence_id],
            )
        )

    return ResearchResult(
        provider="mock",
        query=query,
        summary=(
            "Deterministic Phase 12 mock research completed against stored GEO events. "
            "Live web search and external LLM calls are intentionally disabled in this phase."
        ),
        confidence=confidence,
        signal_direction=signal_direction,
        findings=findings,
        evidence=evidence,
        citations=citations,
        limitations=[
            "This result only uses local stored event data.",
            "No live web search, paid API call, or independent source retrieval was performed.",
            "Phase 13 should replace this mock provider with live cited retrieval.",
        ],
        generated_at=accessed_at,
    )


def create_research_job(request: ResearchJobRequest) -> ResearchJob:
    ensure_supported_provider(request.provider)
    _ensure_research_jobs_loaded()

    created_at = _now()
    job = ResearchJob(
        job_id=f"research_{uuid4().hex[:12]}",
        status="running",
        request=request,
        created_at=created_at,
        updated_at=created_at,
    )
    _upsert_research_job(job)

    try:
        if request.provider == "openai":
            result = run_openai_research(request)
        else:
            result = run_mock_research(request)
        completed_at = _now()
        job = job.model_copy(
            update={
                "status": "completed",
                "result": result,
                "updated_at": completed_at,
                "completed_at": completed_at,
            }
        )
    except Exception as exc:
        failed_at = _now()
        job = job.model_copy(
            update={
                "status": "failed",
                "error": str(exc),
                "updated_at": failed_at,
                "completed_at": failed_at,
            }
        )

    return _upsert_research_job(job)


def get_research_job(job_id: str) -> ResearchJob:
    _ensure_research_jobs_loaded()
    job = _RESEARCH_JOBS.get(job_id)
    if job is None:
        raise ResearchJobNotFoundError(job_id)
    return job


def list_research_jobs(limit: int = 20) -> list[ResearchJob]:
    _ensure_research_jobs_loaded()
    jobs = sorted(_RESEARCH_JOBS.values(), key=lambda job: job.created_at, reverse=True)
    return jobs[:limit]


def count_research_jobs() -> int:
    _ensure_research_jobs_loaded()
    return len(_RESEARCH_JOBS)
