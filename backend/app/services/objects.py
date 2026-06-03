import json
from functools import lru_cache
from pathlib import Path

from app.schemas import GeoEvent, GeoObject, ObjectObservation, TimelineBundle
from app.services.sources import list_accepted_candidates
from app.services.store import list_events


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
OBJECTS_PATH = DATA_DIR / "sample_objects.json"
OBSERVATIONS_PATH = DATA_DIR / "sample_observations.json"


@lru_cache(maxsize=1)
def load_objects() -> list[GeoObject]:
    with OBJECTS_PATH.open("r", encoding="utf-8") as handle:
        raw_objects = json.load(handle)
    return [GeoObject.model_validate(item) for item in raw_objects]


@lru_cache(maxsize=1)
def load_observations() -> list[ObjectObservation]:
    with OBSERVATIONS_PATH.open("r", encoding="utf-8") as handle:
        raw_observations = json.load(handle)
    return [ObjectObservation.model_validate(item) for item in raw_observations]


def get_object(object_id: str) -> GeoObject | None:
    return next((geo_object for geo_object in load_objects() if geo_object.object_id == object_id), None)


def list_observations(
    object_id: str | None = None,
    event_id: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
) -> list[ObjectObservation]:
    observations = load_observations()

    if object_id:
        observations = [
            observation for observation in observations if observation.object_id == object_id
        ]
    if event_id:
        observations = [
            observation for observation in observations if observation.event_id == event_id
        ]
    if start_time:
        observations = [
            observation for observation in observations if observation.observed_at >= start_time
        ]
    if end_time:
        observations = [
            observation for observation in observations if observation.observed_at <= end_time
        ]

    return sorted(observations, key=lambda observation: observation.observed_at)


def build_timeline_bundle(
    start_time: str | None = None,
    end_time: str | None = None,
) -> TimelineBundle:
    accepted_candidates = [
        candidate
        for candidate in list_accepted_candidates()
        if in_time_window(candidate.event.event_time, start_time, end_time)
    ]
    candidate_observations = [
        observation
        for candidate in accepted_candidates
        for observation in candidate.observations
        if in_time_window(observation.observed_at, start_time, end_time)
    ]
    candidate_object_ids = {observation.object_id for observation in candidate_observations}
    candidate_objects = [
        geo_object
        for candidate in accepted_candidates
        for geo_object in candidate.objects
        if geo_object.object_id in candidate_object_ids
    ]

    events = list_events(start_time=start_time, end_time=end_time, limit=500)
    event_ids = {event.event_id for event in events}
    observations = [
        observation
        for observation in list_observations(start_time=start_time, end_time=end_time)
        if observation.event_id in event_ids
    ] + candidate_observations
    object_ids = {observation.object_id for observation in observations}
    objects = deduplicate_objects([
        geo_object for geo_object in load_objects() if geo_object.object_id in object_ids
    ] + candidate_objects)
    events_with_links = attach_observation_links(events, observations)

    observed_times = [observation.observed_at for observation in observations]
    return TimelineBundle(
        start_time=min(observed_times) if observed_times else start_time,
        end_time=max(observed_times) if observed_times else end_time,
        events=sorted(events_with_links, key=lambda event: event.event_time, reverse=True),
        objects=objects,
        observations=observations,
        raw_sources=[candidate.raw_source for candidate in accepted_candidates],
    )


def attach_observation_links(
    events: list[GeoEvent],
    observations: list[ObjectObservation],
) -> list[GeoEvent]:
    object_ids_by_event: dict[str, set[str]] = {}
    observation_ids_by_event: dict[str, list[str]] = {}

    for observation in observations:
        object_ids_by_event.setdefault(observation.event_id, set()).add(observation.object_id)
        observation_ids_by_event.setdefault(observation.event_id, []).append(observation.observation_id)

    return [
        event.model_copy(
            update={
                "object_ids": sorted(object_ids_by_event.get(event.event_id, set())),
                "observation_ids": sorted(observation_ids_by_event.get(event.event_id, [])),
            }
        )
        for event in events
    ]


def in_time_window(value: str, start_time: str | None, end_time: str | None) -> bool:
    if start_time and value < start_time:
        return False
    if end_time and value > end_time:
        return False
    return True


def deduplicate_objects(objects: list[GeoObject]) -> list[GeoObject]:
    objects_by_id = {geo_object.object_id: geo_object for geo_object in objects}
    return sorted(objects_by_id.values(), key=lambda geo_object: geo_object.label.lower())
