import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

from app.services.source_refresh import build_source_activation_preflight  # noqa: E402
from app.services.sources import SourceRegistryUpdateError, update_source_schedule_config  # noqa: E402


def _require_ready_preflight(source_id: str, update_frequency: str) -> None:
    preflight = build_source_activation_preflight(
        source_id=source_id,
        update_frequency=update_frequency,
    )
    if preflight.ready:
        return

    blockers = "\n".join(f"- {blocker}" for blocker in preflight.blockers)
    raise SystemExit(f"Activation preflight blocked {source_id}:\n{blockers}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Update a source registry entry's schedule activation state."
    )
    parser.add_argument("--source-id", required=True, help="Source registry id")
    parser.add_argument(
        "--update-frequency",
        required=True,
        choices=["manual", "hourly", "daily", "weekly"],
        help="Schedule frequency to store in source_registry.json",
    )
    parser.add_argument(
        "--automation-status",
        required=True,
        choices=["manual_only", "scheduled_ready", "scheduled", "paused", "blocked"],
        help="Automation readiness state to store with the source",
    )
    parser.add_argument("--notes", default=None, help="Optional automation note")
    args = parser.parse_args()

    if args.update_frequency != "manual" and args.automation_status == "scheduled":
        _require_ready_preflight(args.source_id, args.update_frequency)

    try:
        item = update_source_schedule_config(
            source_id=args.source_id,
            update_frequency=args.update_frequency,
            automation_status=args.automation_status,
            automation_notes=args.notes,
        )
    except SourceRegistryUpdateError as exc:
        raise SystemExit(str(exc)) from exc

    print(
        f"Updated {item.source_id}: "
        f"update_frequency={item.update_frequency}, "
        f"automation_status={item.automation_status}"
    )


if __name__ == "__main__":
    main()
