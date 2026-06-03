from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from app.models import (
    EventCategory,
    EventStatus,
    GeoObjectType,
    SignalDirection,
    SourceType,
)


class Geometry(BaseModel):
    type: Literal["Point", "LineString", "Polygon", "MultiPolygon"]
    coordinates: Any


class Source(BaseModel):
    source_name: str
    url: str
    published_at: str
    source_type: str = "news"


DuckPointVisibility = Literal["draft", "published", "hidden"]


class DuckNewsInput(BaseModel):
    news_id: str | None = None
    source_name: str = Field(min_length=1, max_length=160)
    url: str = Field(min_length=1, max_length=1000)
    published_at: str
    summary: str = Field(min_length=1, max_length=3000)


class DuckNewsItem(DuckNewsInput):
    news_id: str


class DuckPoint(BaseModel):
    point_id: str
    title: str = Field(min_length=1, max_length=220)
    description: str = Field(min_length=1, max_length=5000)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    status: EventStatus = EventStatus.UNVERIFIED
    visibility: DuckPointVisibility = "draft"
    event_time: str
    location_text: str | None = None
    point_type: str = Field(default="duck_sighting", min_length=1, max_length=80)
    news: list[DuckNewsItem] = Field(default_factory=list)
    created_at: str
    updated_at: str


class DuckPointCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=220)
    description: str = Field(min_length=1, max_length=5000)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    status: EventStatus = EventStatus.UNVERIFIED
    visibility: DuckPointVisibility = "draft"
    event_time: str
    location_text: str | None = None
    point_type: str = Field(default="duck_sighting", min_length=1, max_length=80)
    news: list[DuckNewsInput] = Field(min_length=1)


class DuckPointUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=220)
    description: str | None = Field(default=None, min_length=1, max_length=5000)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    status: EventStatus | None = None
    visibility: DuckPointVisibility | None = None
    event_time: str | None = None
    location_text: str | None = None
    point_type: str | None = Field(default=None, min_length=1, max_length=80)
    news: list[DuckNewsInput] | None = Field(default=None, min_length=1)


class DuckPointPositionUpdateRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class RelatedMarket(BaseModel):
    platform: str = "polymarket"
    market_id: str | None = None
    market_title: str
    relevance_score: float = Field(ge=0, le=1)
    signal_direction: SignalDirection = SignalDirection.UNCLEAR


class RawSourceItem(BaseModel):
    raw_id: str
    source_name: str
    source_type: SourceType = SourceType.NEWS
    url: str | None = None
    title: str | None = None
    body: str | None = None
    language: str = "en"
    published_at: str | None = None
    crawled_at: str | None = None
    raw_metadata: dict[str, Any] = Field(default_factory=dict)


class PublicClueSubmissionRequest(BaseModel):
    title: str | None = None
    description: str = Field(min_length=8, max_length=4000)
    location_text: str = Field(min_length=2, max_length=300)
    found_at: str
    image_url: str | None = None
    contact: str | None = None


class PublicClueSubmissionResponse(BaseModel):
    raw_id: str
    status: Literal["stored"] = "stored"
    message: str
    created_at: str


DuckSubmissionReviewStatus = Literal["pending_review", "converted", "rejected", "processed"]


class DuckSubmissionReviewRequest(BaseModel):
    review_status: DuckSubmissionReviewStatus
    review_note: str | None = Field(default=None, max_length=1000)
    related_point_id: str | None = Field(default=None, max_length=120)


FreshnessStatus = Literal["new", "updated", "seen", "unknown"]
SourceAutomationStatus = Literal["manual_only", "scheduled_ready", "scheduled", "paused", "blocked"]
SourceReliabilityTier = Literal["high", "medium", "low", "unknown"]


class SourceRegistryItem(BaseModel):
    source_id: str
    name: str
    source_type: SourceType = SourceType.OTHER
    connector: str
    url: str
    enabled: bool = True
    default_query: str | None = None
    update_frequency: str | None = None
    automation_status: SourceAutomationStatus = "manual_only"
    reliability_tier: SourceReliabilityTier = "unknown"
    human_review_required: bool = True
    automation_notes: str | None = None
    notes: str | None = None


class SourceRefreshRequest(BaseModel):
    source_id: str = "src_gdacs_rss"
    query: str | None = None
    limit: int = Field(default=10, ge=1, le=100)


class SourceRefreshBatchRequest(BaseModel):
    source_ids: list[str] = Field(default_factory=list)
    query: str | None = None
    limit: int = Field(default=10, ge=1, le=100)


class SourceScheduledRefreshRequest(BaseModel):
    limit: int = Field(default=10, ge=1, le=100)


ResearchProviderName = Literal["mock", "openai", "gemini"]
ResearchJobStatus = Literal["pending", "running", "completed", "failed"]
SearchContextSize = Literal["low", "medium", "high"]
ResearchProviderPreflightStatus = Literal["ready", "disabled", "missing_api_key", "unsupported"]
ResearchReportReviewStatus = Literal["draft", "ready", "needs_update", "archived"]


class SourceRefreshResult(BaseModel):
    source_id: str
    connector: str
    fetched_count: int = Field(ge=0)
    new_count: int = Field(ge=0)
    updated_count: int = Field(ge=0)
    seen_count: int = Field(ge=0)
    generated_candidate_count: int = Field(ge=0)
    total_raw_source_count: int = Field(ge=0)
    total_candidate_count: int = Field(ge=0)
    output_path: str
    refreshed_at: str
    raw_ids: list[str] = Field(default_factory=list)


SourceRefreshRunStatus = Literal["completed", "failed"]
SourceScheduleStatus = Literal["manual", "due", "not_due", "disabled", "unknown_frequency"]
SourceScheduleUpdateFrequency = Literal["manual", "hourly", "daily", "weekly"]
SourceActivationPreflightStatus = Literal["ready", "blocked"]
SourceActivationTargetFrequency = Literal["hourly", "daily", "weekly"]


class SourceRefreshRun(BaseModel):
    run_id: str
    source_id: str
    connector: str | None = None
    query: str | None = None
    requested_limit: int = Field(ge=1)
    status: SourceRefreshRunStatus
    started_at: str
    completed_at: str
    duration_ms: int = Field(ge=0)
    error: str | None = None
    result: SourceRefreshResult | None = None


class SourceRefreshBatchError(BaseModel):
    source_id: str
    error_type: str
    message: str


class SourceRefreshBatchResult(BaseModel):
    batch_id: str
    started_at: str
    completed_at: str
    duration_ms: int = Field(ge=0)
    requested_count: int = Field(ge=0)
    completed_count: int = Field(ge=0)
    failed_count: int = Field(ge=0)
    results: list[SourceRefreshResult] = Field(default_factory=list)
    errors: list[SourceRefreshBatchError] = Field(default_factory=list)


class SourceActivationPreflight(BaseModel):
    source_id: str
    name: str
    connector: str
    current_update_frequency: str | None = None
    current_automation_status: SourceAutomationStatus
    requested_update_frequency: SourceActivationTargetFrequency
    requested_automation_status: SourceAutomationStatus = "scheduled"
    ready: bool
    status: SourceActivationPreflightStatus
    last_run_status: SourceRefreshRunStatus | None = None
    last_refreshed_at: str | None = None
    checks: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)


class SourceActivationProof(BaseModel):
    source_id: str
    requested_update_frequency: SourceActivationTargetFrequency
    ready: bool
    refreshed_at: str
    refresh_result: SourceRefreshResult
    preflight: SourceActivationPreflight


class SourceActivationProofRequest(BaseModel):
    update_frequency: SourceActivationTargetFrequency = "daily"
    limit: int = Field(default=5, ge=1, le=100)


class SourceScheduleItem(BaseModel):
    source_id: str
    name: str
    connector: str
    enabled: bool
    update_frequency: str | None = None
    automation_status: SourceAutomationStatus = "manual_only"
    reliability_tier: SourceReliabilityTier = "unknown"
    human_review_required: bool = True
    automation_notes: str | None = None
    schedule_status: SourceScheduleStatus
    due: bool
    interval_seconds: int | None = Field(default=None, ge=1)
    last_run_status: SourceRefreshRunStatus | None = None
    last_refreshed_at: str | None = None
    last_error: str | None = None
    next_refresh_at: str | None = None
    message: str


class SourceRefreshDryRunItem(BaseModel):
    source_id: str
    name: str
    connector: str
    update_frequency: str | None = None
    automation_status: SourceAutomationStatus = "manual_only"
    human_review_required: bool = True
    schedule_status: SourceScheduleStatus
    would_refresh: bool
    query: str | None = None
    requested_limit: int = Field(ge=1)
    reason: str


class SourceRefreshDryRunResult(BaseModel):
    generated_at: str
    requested_limit: int = Field(ge=1)
    due_count: int = Field(ge=0)
    skipped_count: int = Field(ge=0)
    items: list[SourceRefreshDryRunItem] = Field(default_factory=list)


class SourceScheduledRefreshResult(BaseModel):
    generated_at: str
    requested_limit: int = Field(ge=1)
    due_count: int = Field(ge=0)
    executed_count: int = Field(ge=0)
    skipped_count: int = Field(ge=0)
    dry_run: SourceRefreshDryRunResult
    batch: SourceRefreshBatchResult | None = None


class SourceScheduleUpdateRequest(BaseModel):
    update_frequency: SourceScheduleUpdateFrequency
    automation_status: SourceAutomationStatus
    automation_notes: str | None = None


class SourceSeenRecord(BaseModel):
    raw_id: str
    source_id: str
    first_seen_at: str
    last_seen_at: str
    seen_count: int = Field(ge=1)
    content_hash: str


class ResearchProviderPreflight(BaseModel):
    provider: ResearchProviderName
    ready: bool
    status: ResearchProviderPreflightStatus
    live_llm_enabled: bool
    api_key_configured: bool
    model: str | None = None
    api_base: str | None = None
    message: str
    checks: list[str] = Field(default_factory=list)


class ResearchCitation(BaseModel):
    citation_id: str
    source_name: str
    url: str
    title: str | None = None
    source_type: SourceType = SourceType.OTHER
    published_at: str | None = None
    accessed_at: str
    snippet: str | None = None


class EventProvenance(BaseModel):
    provenance_type: Literal["seed_sample", "extracted_candidate"] = "seed_sample"
    raw_id: str | None = None
    source_name: str | None = None
    source_type: SourceType | None = None
    source_url: str | None = None
    published_at: str | None = None
    crawled_at: str | None = None
    candidate_status: str | None = None
    decision_reason: str | None = None
    decided_at: str | None = None
    extraction_confidence: float | None = Field(default=None, ge=0, le=1)
    extraction_notes: list[str] = Field(default_factory=list)


class ResearchEvidenceItem(BaseModel):
    evidence_id: str
    claim: str
    summary: str
    event_id: str | None = None
    event_time: str | None = None
    location_text: str | None = None
    relevance_score: float = Field(ge=0, le=1)
    confidence: float = Field(ge=0, le=1)
    signal_direction: SignalDirection = SignalDirection.UNCLEAR
    citation_ids: list[str] = Field(default_factory=list)
    provenance: EventProvenance | None = None


class ResearchFinding(BaseModel):
    finding_id: str
    title: str
    conclusion: str
    confidence: float = Field(ge=0, le=1)
    signal_direction: SignalDirection = SignalDirection.UNCLEAR
    evidence_ids: list[str] = Field(default_factory=list)


class ResearchResult(BaseModel):
    provider: ResearchProviderName = "mock"
    query: str
    summary: str
    confidence: float = Field(ge=0, le=1)
    signal_direction: SignalDirection = SignalDirection.UNCLEAR
    findings: list[ResearchFinding] = Field(default_factory=list)
    evidence: list[ResearchEvidenceItem] = Field(default_factory=list)
    citations: list[ResearchCitation] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    generated_at: str


class ResearchJobRequest(BaseModel):
    query: str | None = None
    market_question: str | None = None
    polymarket_url: str | None = None
    provider: ResearchProviderName = "mock"
    max_evidence_items: int = Field(default=5, ge=1, le=20)
    require_citations: bool = True
    use_web_search: bool = True
    search_context_size: SearchContextSize = "low"

    @model_validator(mode="after")
    def require_research_input(self) -> "ResearchJobRequest":
        if not any([self.query, self.market_question, self.polymarket_url]):
            raise ValueError("One of query, market_question, or polymarket_url is required")
        return self


class ResearchJob(BaseModel):
    job_id: str
    status: ResearchJobStatus
    request: ResearchJobRequest
    result: ResearchResult | None = None
    error: str | None = None
    created_at: str
    updated_at: str
    completed_at: str | None = None


class ResearchReportMetric(BaseModel):
    label: str
    value: str


class ResearchReportEvidenceRow(BaseModel):
    evidence_id: str
    claim: str
    summary: str
    signal_direction: SignalDirection = SignalDirection.UNCLEAR
    confidence: float = Field(ge=0, le=1)
    relevance_score: float = Field(ge=0, le=1)
    event_id: str | None = None
    event_time: str | None = None
    location_text: str | None = None
    citation_ids: list[str] = Field(default_factory=list)
    source_urls: list[str] = Field(default_factory=list)
    provenance: EventProvenance | None = None


class ResearchReport(BaseModel):
    report_id: str
    job_id: str
    provider: ResearchProviderName
    title: str
    query: str
    verdict_label: str
    signal_direction: SignalDirection = SignalDirection.UNCLEAR
    confidence: float = Field(ge=0, le=1)
    summary: str
    metrics: list[ResearchReportMetric] = Field(default_factory=list)
    key_findings: list[str] = Field(default_factory=list)
    evidence: list[ResearchReportEvidenceRow] = Field(default_factory=list)
    citations: list[ResearchCitation] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    audit_notes: list[str] = Field(default_factory=list)
    markdown: str
    generated_at: str
    saved_at: str | None = None
    review_status: ResearchReportReviewStatus = "draft"
    review_note: str | None = None
    reviewed_at: str | None = None


class ResearchReportListItem(BaseModel):
    report_id: str
    job_id: str
    provider: ResearchProviderName
    title: str
    query: str
    verdict_label: str
    signal_direction: SignalDirection = SignalDirection.UNCLEAR
    confidence: float = Field(ge=0, le=1)
    evidence_count: int = Field(ge=0)
    citation_count: int = Field(ge=0)
    generated_at: str
    saved_at: str | None = None
    review_status: ResearchReportReviewStatus = "draft"
    reviewed_at: str | None = None


class ResearchReportReviewUpdateRequest(BaseModel):
    review_status: ResearchReportReviewStatus
    review_note: str | None = None


AuditActionName = Literal["review", "use", "monitor", "refresh", "research"]
AuditActionStatus = Literal["completed", "failed"]


class AuditActionLogCreateRequest(BaseModel):
    raw_id: str
    action: AuditActionName
    recommendation_label: str
    status: AuditActionStatus
    result_message: str | None = None
    error: str | None = None
    event_id: str | None = None
    source_id: str | None = None
    research_job_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class AuditActionLogEntry(AuditActionLogCreateRequest):
    action_id: str
    created_at: str


class AuditActionLogSummary(BaseModel):
    total_count: int = Field(ge=0)
    completed_count: int = Field(ge=0)
    failed_count: int = Field(ge=0)
    raw_source_count: int = Field(ge=0)
    action_counts: dict[str, int] = Field(default_factory=dict)
    status_counts: dict[str, int] = Field(default_factory=dict)
    latest_action_at: str | None = None


class SystemRuntimeFile(BaseModel):
    name: str
    path: str
    exists: bool
    size_bytes: int | None = Field(default=None, ge=0)
    updated_at: str | None = None
    item_count: int | None = Field(default=None, ge=0)


class SystemDataStatus(BaseModel):
    event_count: int = Field(ge=0)
    object_count: int = Field(ge=0)
    observation_count: int = Field(ge=0)
    raw_source_count: int = Field(ge=0)
    candidate_count: int = Field(ge=0)
    accepted_candidate_count: int = Field(ge=0)
    candidate_cluster_count: int = Field(ge=0)
    source_refresh_run_count: int = Field(ge=0)
    research_job_count: int = Field(ge=0)
    saved_report_count: int = Field(ge=0)


class SystemSourceScheduleStatus(BaseModel):
    total_count: int = Field(ge=0)
    enabled_count: int = Field(ge=0)
    due_count: int = Field(ge=0)
    manual_count: int = Field(ge=0)
    scheduled_ready_count: int = Field(ge=0)
    scheduled_count: int = Field(ge=0)
    review_required_count: int = Field(ge=0)
    disabled_count: int = Field(ge=0)
    unknown_frequency_count: int = Field(ge=0)
    failed_run_count: int = Field(ge=0)
    next_refresh_at: str | None = None


class SystemSourceActivationDetail(BaseModel):
    source_id: str
    name: str
    connector: str
    current_update_frequency: str | None = None
    requested_update_frequency: SourceActivationTargetFrequency
    ready: bool
    status: SourceActivationPreflightStatus
    blocker_count: int = Field(ge=0)
    warning_count: int = Field(ge=0)
    blockers: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    last_run_status: SourceRefreshRunStatus | None = None
    last_refreshed_at: str | None = None


class SystemSourceActivationStatus(BaseModel):
    checked_count: int = Field(ge=0)
    ready_count: int = Field(ge=0)
    blocked_count: int = Field(ge=0)
    warning_count: int = Field(ge=0)
    ready_source_ids: list[str] = Field(default_factory=list)
    blocked_source_ids: list[str] = Field(default_factory=list)
    warning_source_ids: list[str] = Field(default_factory=list)
    details: list[SystemSourceActivationDetail] = Field(default_factory=list)


class SystemRecentResearchJob(BaseModel):
    job_id: str
    status: ResearchJobStatus
    provider: ResearchProviderName
    created_at: str
    updated_at: str
    completed_at: str | None = None
    signal_direction: SignalDirection = SignalDirection.UNCLEAR


class SystemStatus(BaseModel):
    service: str = "duck-search"
    status: Literal["ok", "degraded"]
    generated_at: str
    data: SystemDataStatus
    source_schedule: SystemSourceScheduleStatus
    source_activation: SystemSourceActivationStatus
    providers: list[ResearchProviderPreflight] = Field(default_factory=list)
    runtime_files: list[SystemRuntimeFile] = Field(default_factory=list)
    recent_research_jobs: list[SystemRecentResearchJob] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class GeoObject(BaseModel):
    object_id: str
    label: str
    object_type: GeoObjectType = GeoObjectType.UNKNOWN
    aliases: list[str] = Field(default_factory=list)
    description: str | None = None
    first_seen_at: str | None = None
    last_seen_at: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ObjectObservation(BaseModel):
    observation_id: str
    object_id: str
    event_id: str
    observed_at: str
    state: str
    location_text: str | None = None
    geometry: Geometry | None = None
    location_confidence: float = Field(default=0, ge=0, le=1)
    observation_confidence: float = Field(default=0, ge=0, le=1)
    evidence_text: str
    source_ids: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class GeoEvent(BaseModel):
    event_id: str
    title: str
    summary: str
    category: EventCategory
    event_type: str
    event_subtype: str | None = None
    event_time: str
    report_time: str
    location_text: str
    country: str | None = None
    admin_area: str | None = None
    geometry: Geometry
    uncertainty_radius_km: float | None = None
    location_precision_level: str = "unknown"
    location_confidence: float = Field(ge=0, le=1)
    event_confidence: float = Field(ge=0, le=1)
    source_count: int = Field(ge=0)
    sources: list[Source] = Field(default_factory=list)
    affected_objects: list[str] = Field(default_factory=list)
    object_ids: list[str] = Field(default_factory=list)
    observation_ids: list[str] = Field(default_factory=list)
    related_markets: list[RelatedMarket] = Field(default_factory=list)
    status: EventStatus = EventStatus.UNVERIFIED
    human_review_required: bool = True
    provenance: EventProvenance | None = None


class TimelineBundle(BaseModel):
    start_time: str | None = None
    end_time: str | None = None
    events: list[GeoEvent] = Field(default_factory=list)
    objects: list[GeoObject] = Field(default_factory=list)
    observations: list[ObjectObservation] = Field(default_factory=list)
    raw_sources: list[RawSourceItem] = Field(default_factory=list)


class ExtractedEventCandidate(BaseModel):
    raw_source: RawSourceItem
    event: GeoEvent
    objects: list[GeoObject] = Field(default_factory=list)
    observations: list[ObjectObservation] = Field(default_factory=list)
    extraction_confidence: float = Field(ge=0, le=1)
    extraction_notes: list[str] = Field(default_factory=list)
    human_review_required: bool = True


CandidateStatus = Literal["candidate", "accepted", "rejected"]


class CandidateDecision(BaseModel):
    raw_id: str
    status: CandidateStatus = "candidate"
    reason: str | None = None
    decided_at: str | None = None


class CandidateDecisionRequest(BaseModel):
    status: Literal["accepted", "rejected"]
    reason: str | None = None
    decided_at: str | None = None


class CandidateQueueItem(BaseModel):
    raw_id: str
    status: CandidateStatus = "candidate"
    reason: str | None = None
    decided_at: str | None = None
    freshness_status: FreshnessStatus = "unknown"
    first_seen_at: str | None = None
    last_seen_at: str | None = None
    seen_count: int = Field(default=0, ge=0)
    candidate: ExtractedEventCandidate


class CandidateEvidenceCluster(BaseModel):
    cluster_id: str
    cluster_key: str
    event_type: str
    location_text: str
    event_date: str
    candidate_count: int = Field(ge=1)
    raw_ids: list[str] = Field(default_factory=list)
    source_names: list[str] = Field(default_factory=list)
    status_counts: dict[str, int] = Field(default_factory=dict)
    freshness_counts: dict[str, int] = Field(default_factory=dict)
    first_event_time: str
    last_event_time: str
    average_event_confidence: float = Field(ge=0, le=1)
    average_location_confidence: float = Field(ge=0, le=1)
    representative: CandidateQueueItem


class GeoSearchRequest(BaseModel):
    geometry: Geometry
    start_time: str | None = None
    end_time: str | None = None
    event_types: list[str] = Field(default_factory=list)
    provenance_type: str | None = None
    raw_id: str | None = None
    candidate_status: str | None = None
    min_confidence: float = Field(default=0, ge=0, le=1)


class MarketMatchRequest(BaseModel):
    platform: str = "polymarket"
    market_id: str | None = None
    market_question: str
    tags: list[str] = Field(default_factory=list)
    time_window_hours: int = Field(default=72, ge=1)
    min_relevance_score: float = Field(default=0.5, ge=0, le=1)


class MatchedEvent(BaseModel):
    event_id: str
    title: str
    event_type: str
    location_text: str
    event_confidence: float
    location_confidence: float
    relevance_score: float
    signal_direction: SignalDirection
    explanation: str


class MarketMatchResponse(BaseModel):
    market_question: str
    matched_events: list[MatchedEvent]


class PolymarketAnalyzeRequest(BaseModel):
    polymarket_url: str
    min_relevance_score: float = Field(default=0.22, ge=0, le=1)


class MarketOutcomeQuote(BaseModel):
    label: str
    price: float | None = Field(default=None, ge=0, le=1)


class PolymarketMarketSummary(BaseModel):
    platform: str = "polymarket"
    market_id: str | None = None
    condition_id: str | None = None
    slug: str | None = None
    event_slug: str | None = None
    url: str
    question: str
    title: str | None = None
    description: str | None = None
    category: str | None = None
    end_date: str | None = None
    active: bool | None = None
    closed: bool | None = None
    volume: float | None = None
    liquidity: float | None = None
    resolution_source: str | None = None
    yes_probability: float | None = Field(default=None, ge=0, le=1)
    outcomes: list[MarketOutcomeQuote] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class MarketEvidenceItem(BaseModel):
    event_id: str
    title: str
    summary: str
    event_type: str
    category: EventCategory
    location_text: str
    event_time: str
    event_confidence: float = Field(ge=0, le=1)
    location_confidence: float = Field(ge=0, le=1)
    relevance_score: float = Field(ge=0, le=1)
    signal_direction: SignalDirection
    explanation: str
    geometry: Geometry
    source_urls: list[str] = Field(default_factory=list)
    provenance: EventProvenance | None = None


class MarketResearchResult(BaseModel):
    label: str
    summary: str
    confidence: float = Field(ge=0, le=1)
    signal_direction: SignalDirection
    estimated_probability: float | None = Field(default=None, ge=0, le=1)
    price_gap: float | None = None


class PolymarketAnalysisResponse(BaseModel):
    market: PolymarketMarketSummary
    evidence: list[MarketEvidenceItem]
    analysis: list[str] = Field(default_factory=list)
    result: MarketResearchResult
    matched_event_ids: list[str] = Field(default_factory=list)
    generated_at: str
