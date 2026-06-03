import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "backend" / "app" / "data"
EVENTS_PATH = DATA_DIR / "sample_events.json"
OBJECTS_PATH = DATA_DIR / "sample_objects.json"
OBSERVATIONS_PATH = DATA_DIR / "sample_observations.json"


def main() -> None:
    events = json.loads(EVENTS_PATH.read_text(encoding="utf-8"))
    objects_by_id: dict[str, dict[str, Any]] = {}
    observations: list[dict[str, Any]] = []
    object_event_ids: dict[str, set[str]] = defaultdict(set)
    object_categories: dict[str, set[str]] = defaultdict(set)
    object_event_types: dict[str, set[str]] = defaultdict(set)

    for event in sorted(events, key=lambda item: item["event_time"]):
        affected_objects = event.get("affected_objects") or []
        for index, raw_label in enumerate(affected_objects, start=1):
            object_id = object_id_for(raw_label)
            label = humanize(raw_label)
            object_type = classify_object_type(raw_label, event)

            existing = objects_by_id.get(object_id)
            if existing is None:
                objects_by_id[object_id] = {
                    "object_id": object_id,
                    "label": label,
                    "object_type": object_type,
                    "aliases": sorted({raw_label, label}),
                    "description": (
                        f"MVP demo object derived from affected_objects label '{raw_label}'."
                    ),
                    "first_seen_at": event["event_time"],
                    "last_seen_at": event["event_time"],
                    "metadata": {
                        "derived_from": "sample_events.affected_objects",
                        "source_event_count": 0,
                        "categories": [],
                        "event_types": [],
                    },
                }
            else:
                existing["first_seen_at"] = min(existing["first_seen_at"], event["event_time"])
                existing["last_seen_at"] = max(existing["last_seen_at"], event["event_time"])
                existing["aliases"] = sorted(set(existing["aliases"]) | {raw_label, label})

            object_event_ids[object_id].add(event["event_id"])
            object_categories[object_id].add(event["category"])
            object_event_types[object_id].add(event["event_type"])

            observations.append(
                {
                    "observation_id": observation_id_for(event["event_id"], index),
                    "object_id": object_id,
                    "event_id": event["event_id"],
                    "observed_at": event["event_time"],
                    "state": observation_state(label, event),
                    "location_text": event["location_text"],
                    "geometry": event["geometry"],
                    "location_confidence": event["location_confidence"],
                    "observation_confidence": round(
                        min(1.0, (event["event_confidence"] + event["location_confidence"]) / 2),
                        3,
                    ),
                    "evidence_text": event["summary"],
                    "source_ids": [source["url"] for source in event.get("sources", []) if source.get("url")],
                    "metadata": {
                        "event_type": event["event_type"],
                        "event_category": event["category"],
                        "event_title": event["title"],
                        "location_precision_level": event.get("location_precision_level", "unknown"),
                    },
                }
            )

    objects = []
    for object_id, geo_object in sorted(objects_by_id.items()):
        geo_object["metadata"]["source_event_count"] = len(object_event_ids[object_id])
        geo_object["metadata"]["categories"] = sorted(object_categories[object_id])
        geo_object["metadata"]["event_types"] = sorted(object_event_types[object_id])
        objects.append(geo_object)

    OBJECTS_PATH.write_text(json.dumps(objects, indent=2) + "\n", encoding="utf-8")
    OBSERVATIONS_PATH.write_text(json.dumps(observations, indent=2) + "\n", encoding="utf-8")
    print(f"Generated {len(objects)} objects and {len(observations)} observations")


def object_id_for(raw_label: str) -> str:
    return f"obj_demo_{slugify(raw_label)}"


def observation_id_for(event_id: str, index: int) -> str:
    return f"{event_id.replace('evt_', 'obs_')}_{index:02d}"


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return slug or "unknown"


def humanize(value: str) -> str:
    return " ".join(part.upper() if part in {"lng", "us"} else part.capitalize() for part in value.split("_"))


def classify_object_type(raw_label: str, event: dict[str, Any]) -> str:
    label = raw_label.lower()

    if any(term in label for term in ["vessel", "tanker"]):
        return "vessel"
    if any(term in label for term in ["corridor", "strait", "red_sea", "gulf_of_aden", "black_sea", "suez", "canal"]):
        return "corridor"
    if any(term in label for term in ["port", "terminal", "berth", "anchorage"]):
        return "port"
    if any(term in label for term in ["lng", "energy", "power", "oil", "grid"]):
        return "energy_asset"
    if any(term in label for term in ["weather", "hurricane", "flood", "wildfire", "coastal", "wildland"]):
        return "weather_system"
    if any(term in label for term in ["conflict", "frontline", "border"]):
        return "conflict_zone"
    if any(term in label for term in ["logistics", "supply_chain", "warehouse", "mining", "grain", "exports", "copper"]):
        return "logistics_node"
    if any(term in label for term in ["road", "rail", "route", "shipping"]):
        return "transport_route"
    if any(term in label for term in ["facility", "infrastructure", "industrial"]):
        return "facility"
    if "insurance" in label:
        return "market_topic"
    return "unknown"


def observation_state(label: str, event: dict[str, Any]) -> str:
    event_type = event["event_type"]
    if event_type == "vessel_attack":
        return f"{label} exposed to reported vessel attack risk"
    if event_type == "port_closure":
        return f"{label} affected by reported port or terminal disruption"
    if event_type == "shipping_disruption":
        return f"{label} affected by reported shipping disruption"
    if event_type == "missile_strike":
        return f"{label} exposed to reported strike or explosion risk"
    if event_type == "ground_clash":
        return f"{label} affected by reported ground clash activity"
    if event_type == "airstrike":
        return f"{label} exposed to reported airstrike risk"
    if event_type == "flood":
        return f"{label} affected by reported flood conditions"
    if event_type == "wildfire":
        return f"{label} affected by reported wildfire conditions"
    if event_type == "hurricane":
        return f"{label} affected by reported tropical weather risk"
    if event_type == "explosion":
        return f"{label} exposed to reported explosion or facility incident"
    return f"{label} observed in event context"


if __name__ == "__main__":
    main()
