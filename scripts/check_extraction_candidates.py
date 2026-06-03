from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

from app.services.sources import (  # noqa: E402
    list_accepted_candidates,
    list_candidate_clusters,
    list_candidate_queue,
    list_extraction_candidates,
    load_raw_sources,
)


def main() -> None:
    raw_sources = load_raw_sources()
    candidates = list_extraction_candidates()
    queue = list_candidate_queue()
    clusters = list_candidate_clusters()
    accepted_candidates = list_accepted_candidates()

    if not raw_sources:
        raise SystemExit("No raw sources found")
    if len(candidates) != len(raw_sources):
        raise SystemExit(
            f"Expected {len(raw_sources)} candidates, found {len(candidates)}"
        )

    raw_ids = {source.raw_id for source in raw_sources}
    statuses = {item.raw_id: item.status for item in queue}
    freshness_statuses = {item.raw_id: item.freshness_status for item in queue}
    if "accepted" not in statuses.values():
        raise SystemExit("No accepted candidates found")
    if "rejected" not in statuses.values():
        raise SystemExit("No rejected candidates found")
    if not clusters:
        raise SystemExit("No candidate clusters found")

    for candidate in candidates:
        if candidate.raw_source.raw_id not in raw_ids:
            raise SystemExit(f"Candidate references unknown raw source: {candidate.raw_source.raw_id}")
        if freshness_statuses[candidate.raw_source.raw_id] not in {"new", "updated", "seen", "unknown"}:
            raise SystemExit(f"{candidate.raw_source.raw_id} has invalid freshness status")

        event = candidate.event
        object_ids = {geo_object.object_id for geo_object in candidate.objects}
        observation_ids = {observation.observation_id for observation in candidate.observations}

        if not event.object_ids:
            raise SystemExit(f"{event.event_id} has no object_ids")
        if not event.observation_ids:
            raise SystemExit(f"{event.event_id} has no observation_ids")
        if set(event.object_ids) != object_ids:
            raise SystemExit(f"{event.event_id} object links do not match candidate objects")
        if set(event.observation_ids) != observation_ids:
            raise SystemExit(f"{event.event_id} observation links do not match candidate observations")

        for observation in candidate.observations:
            if observation.event_id != event.event_id:
                raise SystemExit(f"{observation.observation_id} references the wrong event")
            if observation.object_id not in object_ids:
                raise SystemExit(f"{observation.observation_id} references an unknown object")
            if candidate.raw_source.raw_id not in observation.source_ids:
                raise SystemExit(f"{observation.observation_id} does not retain raw source evidence")
            if not observation.evidence_text:
                raise SystemExit(f"{observation.observation_id} missing evidence text")

    for candidate in accepted_candidates:
        if statuses[candidate.raw_source.raw_id] != "accepted":
            raise SystemExit(f"{candidate.raw_source.raw_id} is not marked accepted")

    clustered_raw_ids = {
        raw_id
        for cluster in clusters
        for raw_id in cluster.raw_ids
    }
    if raw_ids - clustered_raw_ids:
        raise SystemExit("Some raw sources are missing from candidate clusters")

    print(
        f"Validated {len(raw_sources)} raw sources and "
        f"{len(candidates)} extraction candidates "
        f"({len(accepted_candidates)} accepted, {len(clusters)} clusters)"
    )


if __name__ == "__main__":
    main()
