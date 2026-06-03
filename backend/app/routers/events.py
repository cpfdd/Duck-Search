from fastapi import APIRouter, HTTPException, Query

from app.schemas import GeoEvent, GeoSearchRequest
from app.services.store import get_event, list_events


router = APIRouter()


@router.get("/events", response_model=list[GeoEvent])
def events_index(
    start_time: str | None = None,
    end_time: str | None = None,
    event_type: str | None = None,
    country: str | None = None,
    provenance_type: str | None = None,
    raw_id: str | None = None,
    candidate_status: str | None = None,
    min_confidence: float = Query(default=0, ge=0, le=1),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[GeoEvent]:
    return list_events(
        start_time=start_time,
        end_time=end_time,
        event_type=event_type,
        country=country,
        provenance_type=provenance_type,
        raw_id=raw_id,
        candidate_status=candidate_status,
        min_confidence=min_confidence,
        limit=limit,
    )


@router.post("/events/search_geo", response_model=list[GeoEvent])
def events_search_geo(request: GeoSearchRequest) -> list[GeoEvent]:
    # The first mock keeps geo search simple and filters by type/confidence.
    # Polygon containment should move into PostGIS in the database-backed pass.
    events = list_events(
        start_time=request.start_time,
        end_time=request.end_time,
        provenance_type=request.provenance_type,
        raw_id=request.raw_id,
        candidate_status=request.candidate_status,
        min_confidence=request.min_confidence,
        limit=500,
    )
    if request.event_types:
        allowed = {event_type.lower() for event_type in request.event_types}
        events = [event for event in events if event.event_type.lower() in allowed]
    return events


@router.get("/events.geojson")
def events_geojson(
    event_type: str | None = None,
    provenance_type: str | None = None,
    raw_id: str | None = None,
    candidate_status: str | None = None,
    min_confidence: float = Query(default=0, ge=0, le=1),
) -> dict:
    events = list_events(
        event_type=event_type,
        provenance_type=provenance_type,
        raw_id=raw_id,
        candidate_status=candidate_status,
        min_confidence=min_confidence,
        limit=500,
    )

    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": event.geometry.model_dump(),
                "properties": {
                    "event_id": event.event_id,
                    "title": event.title,
                    "category": event.category.value,
                    "event_type": event.event_type,
                    "event_time": event.event_time,
                    "location_text": event.location_text,
                    "country": event.country,
                    "event_confidence": event.event_confidence,
                    "location_confidence": event.location_confidence,
                    "uncertainty_radius_km": event.uncertainty_radius_km,
                    "status": event.status.value,
                    "human_review_required": event.human_review_required,
                    "provenance_type": event.provenance.provenance_type if event.provenance else None,
                    "raw_id": event.provenance.raw_id if event.provenance else None,
                    "source_name": event.provenance.source_name if event.provenance else None,
                    "candidate_status": event.provenance.candidate_status if event.provenance else None,
                    "decided_at": event.provenance.decided_at if event.provenance else None,
                },
            }
            for event in events
        ],
    }


@router.get("/events/{event_id}", response_model=GeoEvent)
def events_show(event_id: str) -> GeoEvent:
    event = get_event(event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return event
