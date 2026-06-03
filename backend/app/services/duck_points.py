from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from app.models import EventCategory, EventStatus
from app.schemas import (
    DuckNewsInput,
    DuckNewsItem,
    DuckPoint,
    DuckPointCreateRequest,
    DuckPointPositionUpdateRequest,
    DuckPointUpdateRequest,
    EventProvenance,
    GeoEvent,
    Geometry,
    Source,
)
from app.services.runtime_store import load_runtime_model_list, write_runtime_model_list


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DUCK_POINTS_PATH = DATA_DIR / "duck_points.json"


class DuckPointNotFoundError(Exception):
    pass


def now_z() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_duck_points() -> list[DuckPoint]:
    return load_runtime_model_list(DUCK_POINTS_PATH, DuckPoint)


def write_duck_points(points: list[DuckPoint]) -> None:
    ordered_points = sorted(points, key=lambda point: (point.event_time, point.point_id), reverse=True)
    write_runtime_model_list(DUCK_POINTS_PATH, ordered_points)


def list_public_duck_points() -> list[DuckPoint]:
    return [
        point
        for point in load_duck_points()
        if point.visibility == "published"
    ]


def get_duck_point(point_id: str) -> DuckPoint | None:
    return next((point for point in load_duck_points() if point.point_id == point_id), None)


def create_duck_point(request: DuckPointCreateRequest) -> DuckPoint:
    created_at = now_z()
    point_id = f"duck_{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}_{uuid4().hex[:6]}"
    point = DuckPoint(
        point_id=point_id,
        title=request.title.strip(),
        description=request.description.strip(),
        latitude=request.latitude,
        longitude=request.longitude,
        status=request.status,
        visibility=request.visibility,
        event_time=request.event_time,
        location_text=normalize_optional_text(request.location_text),
        point_type=request.point_type.strip(),
        news=normalize_news_items(request.news, point_id),
        created_at=created_at,
        updated_at=created_at,
    )
    write_duck_points([*load_duck_points(), point])
    return point


def update_duck_point(point_id: str, request: DuckPointUpdateRequest) -> DuckPoint:
    points = load_duck_points()
    updated_point: DuckPoint | None = None
    update_payload = request.model_dump(exclude_unset=True)

    for index, point in enumerate(points):
        if point.point_id != point_id:
            continue

        if "title" in update_payload and update_payload["title"] is not None:
            update_payload["title"] = update_payload["title"].strip()
        if "description" in update_payload and update_payload["description"] is not None:
            update_payload["description"] = update_payload["description"].strip()
        if "location_text" in update_payload:
            update_payload["location_text"] = normalize_optional_text(update_payload["location_text"])
        if "point_type" in update_payload and update_payload["point_type"] is not None:
            update_payload["point_type"] = update_payload["point_type"].strip()
        if "news" in update_payload and update_payload["news"] is not None:
            news_inputs = [DuckNewsInput.model_validate(item) for item in update_payload["news"]]
            update_payload["news"] = normalize_news_items(news_inputs, point_id)

        updated_point = point.model_copy(
            update={
                **update_payload,
                "updated_at": now_z(),
            }
        )
        points[index] = updated_point
        break

    if updated_point is None:
        raise DuckPointNotFoundError(f"Unknown duck point: {point_id}")

    write_duck_points(points)
    return updated_point


def update_duck_point_position(
    point_id: str,
    request: DuckPointPositionUpdateRequest,
) -> DuckPoint:
    return update_duck_point(
        point_id,
        DuckPointUpdateRequest(latitude=request.latitude, longitude=request.longitude),
    )


def list_public_duck_events() -> list[GeoEvent]:
    return [duck_point_to_geo_event(point) for point in list_public_duck_points()]


def duck_point_to_geo_event(point: DuckPoint) -> GeoEvent:
    sources = [
        Source(
            source_name=news.source_name,
            url=news.url,
            published_at=news.published_at,
            source_type="news",
        )
        for news in point.news
    ]
    status = point.status if isinstance(point.status, EventStatus) else EventStatus(point.status)
    location_text = point.location_text or point.title

    return GeoEvent(
        event_id=point.point_id,
        title=point.title,
        summary=point.description,
        category=EventCategory.DISASTER,
        event_type=point.point_type,
        event_subtype=None,
        event_time=point.event_time,
        report_time=point.news[0].published_at if point.news else point.event_time,
        location_text=location_text,
        country="China",
        admin_area="Wuhan",
        geometry=Geometry(type="Point", coordinates=[point.longitude, point.latitude]),
        uncertainty_radius_km=uncertainty_radius_for(point),
        location_precision_level="exact_coordinate",
        location_confidence=confidence_for(status),
        event_confidence=confidence_for(status),
        source_count=len(sources),
        sources=sources,
        affected_objects=["duck_flock"],
        object_ids=[],
        observation_ids=[],
        related_markets=[],
        status=status,
        human_review_required=status != EventStatus.VERIFIED,
        provenance=EventProvenance(provenance_type="seed_sample"),
    )


def normalize_news_items(news_items: list[DuckNewsInput], point_id: str) -> list[DuckNewsItem]:
    normalized: list[DuckNewsItem] = []
    for index, item in enumerate(news_items):
        news_id = item.news_id or f"news_{point_id}_{index + 1:02d}_{uuid4().hex[:4]}"
        normalized.append(
            DuckNewsItem(
                news_id=news_id,
                source_name=item.source_name.strip(),
                url=item.url.strip(),
                published_at=item.published_at,
                summary=item.summary.strip(),
            )
        )
    return normalized


def normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def confidence_for(status: EventStatus) -> float:
    if status == EventStatus.VERIFIED:
        return 0.92
    if status == EventStatus.DISPUTED:
        return 0.48
    if status == EventStatus.FALSE:
        return 0.2
    return 0.72


def uncertainty_radius_for(point: DuckPoint) -> float:
    if point.point_type == "duck_origin":
        return 3.0
    if point.point_type == "suspected_area":
        return 2.5
    if point.point_type == "recovery_progress":
        return 12.0
    return 1.2
