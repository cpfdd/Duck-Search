import hashlib
import json
import re
from collections.abc import Iterable
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

from app.schemas import (
    CandidateDecision,
    CandidateEvidenceCluster,
    CandidateQueueItem,
    ExtractedEventCandidate,
    FreshnessStatus,
    PublicClueSubmissionRequest,
    RawSourceItem,
    SourceAutomationStatus,
    SourceRegistryItem,
)
from app.services.extractor import extract_source_candidate, extract_source_candidates
from app.services.runtime_store import load_runtime_model_list, write_runtime_model_list


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
RAW_SOURCES_PATH = DATA_DIR / "raw_sources.json"
GENERATED_RAW_SOURCES_PATH = DATA_DIR / "raw" / "gdacs_raw_sources.json"
PUBLIC_SUBMISSIONS_PATH = DATA_DIR / "raw" / "citizen_submissions.json"
SOURCE_SEEN_STATE_PATH = DATA_DIR / "raw" / "source_seen_state.json"
DECISIONS_PATH = DATA_DIR / "candidate_decisions.json"
SOURCE_REGISTRY_PATH = DATA_DIR / "source_registry.json"
ALLOWED_UPDATE_FREQUENCIES = {"manual", "hourly", "daily", "weekly"}


class SourceRegistryUpdateError(Exception):
    pass


class PublicSubmissionNotFoundError(Exception):
    pass


@lru_cache(maxsize=1)
def load_raw_sources() -> list[RawSourceItem]:
    raw_sources = load_raw_source_file(RAW_SOURCES_PATH)
    if GENERATED_RAW_SOURCES_PATH.exists():
        raw_sources.extend(load_raw_source_file(GENERATED_RAW_SOURCES_PATH))
    if PUBLIC_SUBMISSIONS_PATH.exists():
        raw_sources.extend(load_runtime_model_list(PUBLIC_SUBMISSIONS_PATH, RawSourceItem))
    return deduplicate_raw_sources(raw_sources)


@lru_cache(maxsize=1)
def load_source_registry() -> list[SourceRegistryItem]:
    with SOURCE_REGISTRY_PATH.open("r", encoding="utf-8") as handle:
        source_registry = json.load(handle)
    return [SourceRegistryItem.model_validate(item) for item in source_registry]


def update_source_schedule_config(
    *,
    source_id: str,
    update_frequency: str,
    automation_status: SourceAutomationStatus,
    automation_notes: str | None = None,
) -> SourceRegistryItem:
    normalized_frequency = update_frequency.strip().lower()
    if normalized_frequency not in ALLOWED_UPDATE_FREQUENCIES:
        raise SourceRegistryUpdateError(f"Unsupported update_frequency: {update_frequency}")

    if normalized_frequency != "manual" and automation_status != "scheduled":
        raise SourceRegistryUpdateError("Scheduled frequencies require automation_status=scheduled")
    if normalized_frequency == "manual" and automation_status == "scheduled":
        raise SourceRegistryUpdateError("Manual frequency cannot use automation_status=scheduled")

    raw_registry = json.loads(SOURCE_REGISTRY_PATH.read_text(encoding="utf-8"))
    updated_item: SourceRegistryItem | None = None
    for index, raw_item in enumerate(raw_registry):
        item = SourceRegistryItem.model_validate(raw_item)
        if item.source_id != source_id:
            continue
        updated_item = item.model_copy(
            update={
                "update_frequency": normalized_frequency,
                "automation_status": automation_status,
                "automation_notes": automation_notes if automation_notes is not None else item.automation_notes,
            }
        )
        raw_registry[index] = updated_item.model_dump(mode="json")
        break

    if updated_item is None:
        raise SourceRegistryUpdateError(f"Unknown source: {source_id}")

    SOURCE_REGISTRY_PATH.write_text(
        json.dumps(raw_registry, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )
    load_source_registry.cache_clear()
    return updated_item


@lru_cache(maxsize=1)
def load_candidate_decisions() -> list[CandidateDecision]:
    if not DECISIONS_PATH.exists():
        return []

    with DECISIONS_PATH.open("r", encoding="utf-8") as handle:
        raw_decisions = json.load(handle)
    return [CandidateDecision.model_validate(item) for item in raw_decisions]


def get_raw_source(raw_id: str) -> RawSourceItem | None:
    return next((source for source in load_raw_sources() if source.raw_id == raw_id), None)


def list_extraction_candidates() -> list[ExtractedEventCandidate]:
    return extract_source_candidates(load_raw_sources())


def get_candidate_decision(raw_id: str) -> CandidateDecision:
    return next(
        (decision for decision in load_candidate_decisions() if decision.raw_id == raw_id),
        CandidateDecision(raw_id=raw_id),
    )


def list_candidate_queue() -> list[CandidateQueueItem]:
    return [
        CandidateQueueItem(
            raw_id=candidate.raw_source.raw_id,
            status=(decision := get_candidate_decision(candidate.raw_source.raw_id)).status,
            reason=decision.reason,
            decided_at=decision.decided_at,
            freshness_status=freshness_status(candidate.raw_source),
            first_seen_at=metadata_string(candidate.raw_source, "first_seen_at"),
            last_seen_at=metadata_string(candidate.raw_source, "last_seen_at"),
            seen_count=metadata_int(candidate.raw_source, "seen_count"),
            candidate=candidate,
        )
        for candidate in list_extraction_candidates()
    ]


def list_accepted_candidates() -> list[ExtractedEventCandidate]:
    return [item.candidate for item in list_accepted_candidate_items()]


def list_accepted_candidate_items() -> list[CandidateQueueItem]:
    return [
        item
        for item in list_candidate_queue()
        if item.status == "accepted"
    ]


def list_candidate_clusters() -> list[CandidateEvidenceCluster]:
    return cluster_candidate_queue(list_candidate_queue())


def cluster_candidate_queue(queue_items: list[CandidateQueueItem]) -> list[CandidateEvidenceCluster]:
    queue_items_by_key: dict[str, list[CandidateQueueItem]] = {}
    for item in queue_items:
        queue_items_by_key.setdefault(candidate_cluster_key(item.candidate), []).append(item)

    clusters = [
        build_candidate_cluster(cluster_key, items)
        for cluster_key, items in queue_items_by_key.items()
    ]
    return sorted(
        clusters,
        key=lambda cluster: (cluster.candidate_count, cluster.last_event_time),
        reverse=True,
    )


def build_candidate_cluster(
    cluster_key: str,
    items: list[CandidateQueueItem],
) -> CandidateEvidenceCluster:
    representative = max(items, key=representative_rank)
    event = representative.candidate.event
    event_times = sorted(item.candidate.event.event_time for item in items)

    return CandidateEvidenceCluster(
        cluster_id=f"cluster_{hashlib.sha1(cluster_key.encode('utf-8')).hexdigest()[:12]}",
        cluster_key=cluster_key,
        event_type=event.event_type,
        location_text=event.location_text,
        event_date=event.event_time[:10] if len(event.event_time) >= 10 else "unknown",
        candidate_count=len(items),
        raw_ids=sorted(item.raw_id for item in items),
        source_names=sorted({item.candidate.raw_source.source_name for item in items}),
        status_counts=count_values(item.status for item in items),
        freshness_counts=count_values(item.freshness_status for item in items),
        first_event_time=event_times[0],
        last_event_time=event_times[-1],
        average_event_confidence=average(item.candidate.event.event_confidence for item in items),
        average_location_confidence=average(item.candidate.event.location_confidence for item in items),
        representative=representative,
    )


def candidate_cluster_key(candidate: ExtractedEventCandidate) -> str:
    event = candidate.event
    event_date = event.event_time[:10] if len(event.event_time) >= 10 else "unknown"
    location_key = normalize_cluster_text(event.location_text)
    coordinate_key = coordinate_cluster_key(candidate)
    return "|".join([event.event_type, event_date, location_key, coordinate_key])


def coordinate_cluster_key(candidate: ExtractedEventCandidate) -> str:
    geometry = candidate.event.geometry
    coordinates = geometry.coordinates if geometry.type == "Point" else None
    if not isinstance(coordinates, list) or len(coordinates) < 2:
        return "no_coord"
    lon, lat = coordinates[:2]
    if not isinstance(lon, (int, float)) or not isinstance(lat, (int, float)):
        return "no_coord"
    if candidate.event.location_precision_level == "exact_coordinate":
        return f"{round(float(lat), 1)}:{round(float(lon), 1)}"
    return f"{round(float(lat), 0)}:{round(float(lon), 0)}"


def representative_rank(item: CandidateQueueItem) -> tuple[int, float, float, str]:
    status_rank = {"accepted": 2, "candidate": 1, "rejected": 0}.get(item.status, 0)
    return (
        status_rank,
        item.candidate.event.event_confidence,
        item.candidate.extraction_confidence,
        item.candidate.event.event_time,
    )


def normalize_cluster_text(value: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return normalized or "unknown_location"


def count_values(values: Iterable[object]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        key = str(value)
        counts[key] = counts.get(key, 0) + 1
    return counts


def average(values: Iterable[float]) -> float:
    numbers = [float(value) for value in values]
    return round(sum(numbers) / len(numbers), 2) if numbers else 0


def upsert_candidate_decision(decision: CandidateDecision) -> CandidateDecision:
    if get_raw_source(decision.raw_id) is None:
        raise ValueError(f"Unknown raw source: {decision.raw_id}")

    decisions_by_raw_id = {
        item.raw_id: item
        for item in load_candidate_decisions()
    }
    decisions_by_raw_id[decision.raw_id] = decision
    decisions = sorted(decisions_by_raw_id.values(), key=lambda item: item.raw_id)
    DECISIONS_PATH.write_text(
        json.dumps([item.model_dump(mode="json") for item in decisions], indent=2) + "\n",
        encoding="utf-8",
    )
    load_candidate_decisions.cache_clear()
    return decision


def submit_public_clue(request: PublicClueSubmissionRequest) -> RawSourceItem:
    created_at = datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    existing_items = load_runtime_model_list(PUBLIC_SUBMISSIONS_PATH, RawSourceItem)
    raw_id = f"raw_public_{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}_{len(existing_items) + 1:03d}"
    title = request.title.strip() if request.title and request.title.strip() else f"公众上报线索：{request.location_text.strip()}"
    body_parts = [
        f"位置：{request.location_text.strip()}",
        f"发现时间：{request.found_at}",
        f"描述：{request.description.strip()}",
    ]
    if request.image_url and request.image_url.strip():
        body_parts.append(f"图片链接：{request.image_url.strip()}")
    if request.contact and request.contact.strip():
        body_parts.append(f"联系方式：{request.contact.strip()}")

    raw_source = RawSourceItem(
        raw_id=raw_id,
        source_name="公众线索提交",
        source_type="social",
        url=request.image_url.strip() if request.image_url and request.image_url.strip() else None,
        title=title,
        body="\n".join(body_parts),
        language="zh",
        published_at=request.found_at,
        crawled_at=created_at,
        raw_metadata={
            "submission_channel": "public_form",
            "location_text": request.location_text.strip(),
            "contact": request.contact.strip() if request.contact and request.contact.strip() else None,
            "image_url": request.image_url.strip() if request.image_url and request.image_url.strip() else None,
            "review_status": "pending_review",
            "freshness_status": "new",
            "first_seen_at": created_at,
            "last_seen_at": created_at,
            "seen_count": 1,
        },
    )
    write_runtime_model_list(PUBLIC_SUBMISSIONS_PATH, [*existing_items, raw_source])
    load_raw_sources.cache_clear()
    return raw_source


def list_public_clue_submissions() -> list[RawSourceItem]:
    submissions = load_runtime_model_list(PUBLIC_SUBMISSIONS_PATH, RawSourceItem)
    return sorted(
        submissions,
        key=lambda item: item.crawled_at or item.published_at or item.raw_id,
        reverse=True,
    )


def update_public_clue_submission_review(
    raw_id: str,
    *,
    review_status: str,
    review_note: str | None = None,
    related_point_id: str | None = None,
) -> RawSourceItem:
    submissions = load_runtime_model_list(PUBLIC_SUBMISSIONS_PATH, RawSourceItem)
    updated_submission: RawSourceItem | None = None
    reviewed_at = datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    for index, submission in enumerate(submissions):
        if submission.raw_id != raw_id:
            continue

        metadata = {
            **submission.raw_metadata,
            "review_status": review_status,
            "reviewed_at": reviewed_at,
        }
        if review_note is not None:
            metadata["review_note"] = review_note.strip() or None
        if related_point_id is not None:
            metadata["related_point_id"] = related_point_id.strip() or None

        updated_submission = submission.model_copy(update={"raw_metadata": metadata})
        submissions[index] = updated_submission
        break

    if updated_submission is None:
        raise PublicSubmissionNotFoundError(f"Unknown public submission: {raw_id}")

    write_runtime_model_list(PUBLIC_SUBMISSIONS_PATH, submissions)
    load_raw_sources.cache_clear()
    return updated_submission


def extract_candidate_from_source(raw_source: RawSourceItem) -> ExtractedEventCandidate | None:
    return extract_source_candidate(raw_source)


def load_raw_source_file(path: Path) -> list[RawSourceItem]:
    with path.open("r", encoding="utf-8") as handle:
        raw_sources = json.load(handle)
    return [RawSourceItem.model_validate(item) for item in raw_sources]


def deduplicate_raw_sources(raw_sources: list[RawSourceItem]) -> list[RawSourceItem]:
    raw_sources_by_id: dict[str, RawSourceItem] = {}
    for source in raw_sources:
        current = raw_sources_by_id.get(source.raw_id)
        if current is None or source_recency_key(source) >= source_recency_key(current):
            raw_sources_by_id[source.raw_id] = source
    return sorted(raw_sources_by_id.values(), key=lambda source: source.raw_id)


def source_recency_key(source: RawSourceItem) -> str:
    return (
        metadata_string(source, "last_seen_at")
        or source.crawled_at
        or source.published_at
        or ""
    )


def freshness_status(source: RawSourceItem) -> FreshnessStatus:
    value = metadata_string(source, "freshness_status") or "unknown"
    if value == "new":
        return "new"
    if value == "updated":
        return "updated"
    if value == "seen":
        return "seen"
    return "unknown"


def metadata_string(source: RawSourceItem, key: str) -> str | None:
    value = source.raw_metadata.get(key)
    return value if isinstance(value, str) and value else None


def metadata_int(source: RawSourceItem, key: str) -> int:
    value = source.raw_metadata.get(key)
    return value if isinstance(value, int) and value >= 0 else 0
