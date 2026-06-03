import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

from app.services.source_refresh import UnknownSourceError, build_source_activation_preflight  # noqa: E402


def _display_preflight(preflight) -> None:
    print(f"Source activation preflight: {preflight.source_id}")
    print(f"Status: {preflight.status}")
    print(f"Ready: {preflight.ready}")
    print(f"Requested frequency: {preflight.requested_update_frequency}")
    print(f"Current frequency: {preflight.current_update_frequency}")
    print(f"Automation status: {preflight.current_automation_status}")
    print(f"Last run: {preflight.last_run_status or 'none'}")
    if preflight.last_refreshed_at:
        print(f"Last refreshed: {preflight.last_refreshed_at}")
    if preflight.checks:
        print("Checks:")
        for check in preflight.checks:
            print(f"- {check}")
    if preflight.warnings:
        print("Warnings:")
        for warning in preflight.warnings:
            print(f"- {warning}")
    if preflight.blockers:
        print("Blockers:")
        for blocker in preflight.blockers:
            print(f"- {blocker}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Check whether a source is ready for scheduled activation."
    )
    parser.add_argument("--source-id", required=True, help="Source registry id")
    parser.add_argument(
        "--update-frequency",
        choices=["hourly", "daily", "weekly"],
        default="daily",
        help="Target scheduled frequency to validate",
    )
    parser.add_argument("--json", action="store_true", help="Print the preflight result as JSON")
    args = parser.parse_args()

    try:
        preflight = build_source_activation_preflight(
            source_id=args.source_id,
            update_frequency=args.update_frequency,
        )
    except UnknownSourceError as exc:
        raise SystemExit(str(exc)) from exc

    if args.json:
        print(json.dumps(preflight.model_dump(mode="json"), indent=2, ensure_ascii=False))
    else:
        _display_preflight(preflight)

    if not preflight.ready:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
