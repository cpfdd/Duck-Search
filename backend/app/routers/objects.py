from fastapi import APIRouter, HTTPException, Query

from app.schemas import GeoObject, ObjectObservation, TimelineBundle
from app.services.objects import (
    build_timeline_bundle,
    get_object,
    list_observations,
    load_objects,
)


router = APIRouter()


@router.get("/objects", response_model=list[GeoObject])
def objects_index(
    object_type: str | None = None,
    query: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[GeoObject]:
    objects = load_objects()

    if object_type:
        object_type_lower = object_type.lower()
        objects = [
            geo_object
            for geo_object in objects
            if geo_object.object_type.value.lower() == object_type_lower
        ]

    if query:
        query_lower = query.lower()
        objects = [
            geo_object
            for geo_object in objects
            if query_lower in geo_object.label.lower()
            or any(query_lower in alias.lower() for alias in geo_object.aliases)
        ]

    return sorted(objects, key=lambda geo_object: geo_object.label.lower())[:limit]


@router.get("/objects/{object_id}", response_model=GeoObject)
def objects_show(object_id: str) -> GeoObject:
    geo_object = get_object(object_id)
    if geo_object is None:
        raise HTTPException(status_code=404, detail="Object not found")
    return geo_object


@router.get("/objects/{object_id}/observations", response_model=list[ObjectObservation])
def object_observations_index(
    object_id: str,
    start_time: str | None = None,
    end_time: str | None = None,
) -> list[ObjectObservation]:
    if get_object(object_id) is None:
        raise HTTPException(status_code=404, detail="Object not found")
    return list_observations(
        object_id=object_id,
        start_time=start_time,
        end_time=end_time,
    )


@router.get("/timeline", response_model=TimelineBundle)
def timeline_show(
    start_time: str | None = None,
    end_time: str | None = None,
) -> TimelineBundle:
    return build_timeline_bundle(start_time=start_time, end_time=end_time)
