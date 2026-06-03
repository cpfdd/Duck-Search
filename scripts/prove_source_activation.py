import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

from app.services.source_refresh import (  # noqa: E402
    SourceRefreshError,
    run_source_activation_proof,
)


def _display_proof(proof) -> None:
    print(f"Source activation proof: {proof.source_id}")
    print(f"Ready: {proof.ready}")
    print(f"Requested frequency: {proof.requested_update_frequency}")
    print(f"Refreshed at: {proof.refreshed_at}")
    print(
        "Refresh: "
        f"{proof.refresh_result.fetched_count} fetched, "
        f"{proof.refresh_result.new_count} new, "
        f"{proof.refresh_result.updated_count} updated, "
        f"{proof.refresh_result.seen_count} seen, "
        f"{proof.refresh_result.generated_candidate_count} generated candidates"
    )
    if proof.preflight.checks:
        print("Checks:")
        for check in proof.preflight.checks:
            print(f"- {check}")
    if proof.preflight.warnings:
        print("Warnings:")
        for warning in proof.preflight.warnings:
            print(f"- {warning}")
    if proof.preflight.blockers:
        print("Blockers:")
        for blocker in proof.preflight.blockers:
            print(f"- {blocker}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Refresh a source once, then run activation preflight."
    )
    parser.add_argument("--source-id", default="src_gdacs_rss", help="Source registry id")
    parser.add_argument(
        "--update-frequency",
        choices=["hourly", "daily", "weekly"],
        default="daily",
        help="Target scheduled frequency to validate",
    )
    parser.add_argument("--limit", type=int, default=5, help="Maximum raw sources to fetch")
    parser.add_argument("--json", action="store_true", help="Print the activation proof as JSON")
    args = parser.parse_args()

    try:
        proof = run_source_activation_proof(
            source_id=args.source_id,
            update_frequency=args.update_frequency,
            limit=args.limit,
        )
    except SourceRefreshError as exc:
        raise SystemExit(str(exc)) from exc

    if args.json:
        print(json.dumps(proof.model_dump(mode="json"), indent=2, ensure_ascii=False))
    else:
        _display_proof(proof)

    if not proof.ready:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
