import json
from functools import lru_cache
from pathlib import Path

from app.schemas import CandidateQueueItem, EventProvenance, GeoEvent


DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "sample_events.json"


@lru_cache(maxsize=1)
def load_seed_events() -> list[GeoEvent]:
    with DATA_PATH.open("r", encoding="utf-8") as handle:
        raw_events = json.load(handle)
    return [GeoEvent.model_validate(item) for item in raw_events]


def load_events() -> list[GeoEvent]:
    from app.services.sources import list_accepted_candidate_items

    return deduplicate_events([
        *load_seed_events(),
        *(promote_candidate_event(item) for item in list_accepted_candidate_items()),
    ])


def list_events(
    start_time: str | None = None,
    end_time: str | None = None,
    event_type: str | None = None,
    country: str | None = None,
    provenance_type: str | None = None,
    raw_id: str | None = None,
    candidate_status: str | None = None,
    min_confidence: float = 0,
    limit: int = 100,
) -> list[GeoEvent]:
    events = load_events()

    if start_time:
        events = [event for event in events if event.event_time >= start_time]
    if end_time:
        events = [event for event in events if event.event_time <= end_time]
    if event_type:
        event_type_lower = event_type.lower()
        events = [
            event
            for event in events
            if event.event_type.lower() == event_type_lower
            or event.category.value.lower() == event_type_lower
        ]
    if country:
        country_lower = country.lower()
        events = [
            event
            for event in events
            if event.country and event.country.lower() == country_lower
        ]
    if provenance_type:
        provenance_type_lower = provenance_type.lower()
        events = [
            event
            for event in events
            if event_provenance_type(event).lower() == provenance_type_lower
        ]
    if raw_id:
        events = [
            event
            for event in events
            if event.provenance and event.provenance.raw_id == raw_id
        ]
    if candidate_status:
        candidate_status_lower = candidate_status.lower()
        events = [
            event
            for event in events
            if event.provenance
            and event.provenance.candidate_status
            and event.provenance.candidate_status.lower() == candidate_status_lower
        ]
    if min_confidence:
        events = [
            event
            for event in events
            if event.event_confidence >= min_confidence
        ]

    return sorted(events, key=lambda event: event.event_time, reverse=True)[:limit]


def get_event(event_id: str) -> GeoEvent | None:
    return next((event for event in load_events() if event.event_id == event_id), None)


def event_provenance_type(event: GeoEvent) -> str:
    if event.provenance:
        return event.provenance.provenance_type
    return "seed_sample"


def deduplicate_events(events: list[GeoEvent]) -> list[GeoEvent]:
    events_by_id = {event.event_id: event for event in events}
    return list(events_by_id.values())


def promote_candidate_event(item: CandidateQueueItem) -> GeoEvent:
    candidate = item.candidate
    raw_source = candidate.raw_source
    provenance = EventProvenance(
        provenance_type="extracted_candidate",
        raw_id=raw_source.raw_id,
        source_name=raw_source.source_name,
        source_type=raw_source.source_type,
        source_url=raw_source.url,
        published_at=raw_source.published_at,
        crawled_at=raw_source.crawled_at,
        candidate_status=item.status,
        decision_reason=item.reason,
        decided_at=item.decided_at,
        extraction_confidence=candidate.extraction_confidence,
        extraction_notes=candidate.extraction_notes,
    )
    return candidate.event.model_copy(update={"provenance": provenance})
