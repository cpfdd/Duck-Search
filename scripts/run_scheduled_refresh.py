import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

from app.services.source_refresh import execute_scheduled_refresh  # noqa: E402


def _display_result(result) -> None:
    print(
        f"Scheduled refresh: {result.executed_count}/{result.due_count} due sources executed, "
        f"{result.skipped_count} skipped."
    )
    if result.batch is None:
        print("No sources were due.")
        return

    print(
        f"Batch {result.batch.batch_id}: "
        f"{result.batch.completed_count}/{result.batch.requested_count} completed, "
        f"{result.batch.failed_count} failed in {result.batch.duration_ms}ms."
    )
    for source_result in result.batch.results:
        print(
            f"- {source_result.source_id}: {source_result.fetched_count} fetched, "
            f"{source_result.new_count} new, {source_result.updated_count} updated, "
            f"{source_result.seen_count} seen, "
            f"{source_result.generated_candidate_count} generated candidates"
        )
    for error in result.batch.errors:
        print(f"- {error.source_id}: {error.error_type}: {error.message}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run due scheduled source refreshes."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Maximum raw sources to retain per due source",
    )
    parser.add_argument("--json", action="store_true", help="Print the scheduled refresh result as JSON")
    args = parser.parse_args()

    result = execute_scheduled_refresh(limit=args.limit)
    if args.json:
        print(json.dumps(result.model_dump(mode="json"), indent=2, ensure_ascii=False))
    else:
        _display_result(result)

    if result.batch and result.batch.failed_count:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
