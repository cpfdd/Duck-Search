import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SAMPLE_PATH = ROOT / "backend" / "app" / "data" / "sample_events.json"
OBJECTS_PATH = ROOT / "backend" / "app" / "data" / "sample_objects.json"
OBSERVATIONS_PATH = ROOT / "backend" / "app" / "data" / "sample_observations.json"
REQUIRED_FIELDS = {
    "event_id",
    "title",
    "summary",
    "category",
    "event_type",
    "event_time",
    "report_time",
    "location_text",
    "geometry",
    "location_confidence",
    "event_confidence",
    "source_count",
    "sources",
    "status",
    "human_review_required",
}


def main() -> None:
    events = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))
    objects = json.loads(OBJECTS_PATH.read_text(encoding="utf-8"))
    observations = json.loads(OBSERVATIONS_PATH.read_text(encoding="utf-8"))
    event_ids = set()

    for index, event in enumerate(events, start=1):
        missing = REQUIRED_FIELDS - set(event)
        if missing:
            raise SystemExit(f"Event {index} missing fields: {sorted(missing)}")
        if event["event_id"] in event_ids:
            raise SystemExit(f"Duplicate event_id: {event['event_id']}")
        event_ids.add(event["event_id"])
        if event["geometry"]["type"] != "Point":
            raise SystemExit(f"{event['event_id']} is not a Point geometry")
        if len(event["geometry"]["coordinates"]) != 2:
            raise SystemExit(f"{event['event_id']} coordinates must be [lon, lat]")

    object_ids = set()
    for index, geo_object in enumerate(objects, start=1):
        if geo_object["object_id"] in object_ids:
            raise SystemExit(f"Duplicate object_id: {geo_object['object_id']}")
        object_ids.add(geo_object["object_id"])
        if not geo_object.get("label"):
            raise SystemExit(f"Object {index} missing label")
        if not geo_object.get("object_type"):
            raise SystemExit(f"Object {geo_object['object_id']} missing object_type")

    observed_event_ids = set()
    observation_ids = set()
    for index, observation in enumerate(observations, start=1):
        if observation["observation_id"] in observation_ids:
            raise SystemExit(f"Duplicate observation_id: {observation['observation_id']}")
        observation_ids.add(observation["observation_id"])
        if observation["object_id"] not in object_ids:
            raise SystemExit(f"Observation {index} references unknown object_id")
        if observation["event_id"] not in event_ids:
            raise SystemExit(f"Observation {index} references unknown event_id")
        if not observation.get("evidence_text"):
            raise SystemExit(f"Observation {observation['observation_id']} missing evidence_text")
        observed_event_ids.add(observation["event_id"])

    missing_observed_events = event_ids - observed_event_ids
    if missing_observed_events:
        raise SystemExit(f"Events without observations: {sorted(missing_observed_events)}")

    print(
        f"Validated {len(events)} sample events, "
        f"{len(objects)} objects, and {len(observations)} observations"
    )


if __name__ == "__main__":
    main()
