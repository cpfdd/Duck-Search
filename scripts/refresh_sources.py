import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

from app.services.source_refresh import refresh_source, refresh_sources_batch  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Refresh a configured source connector.")
    parser.add_argument("--source-id", default="src_gdacs_rss", help="Source registry id")
    parser.add_argument("--all-enabled", action="store_true", help="Refresh all enabled source registry entries")
    parser.add_argument("--query", default=None, help="Optional connector text filter")
    parser.add_argument("--limit", type=int, default=10, help="Maximum raw sources to retain")
    args = parser.parse_args()

    if args.all_enabled:
        batch = refresh_sources_batch(query=args.query, limit=args.limit)
        print(
            f"Refreshed {batch.completed_count}/{batch.requested_count} enabled sources "
            f"with {batch.failed_count} failed in {batch.duration_ms}ms."
        )
        for result in batch.results:
            print(
                f"- {result.source_id}: {result.fetched_count} fetched, "
                f"{result.new_count} new, {result.updated_count} updated, {result.seen_count} seen, "
                f"{result.generated_candidate_count} generated candidates"
            )
        for error in batch.errors:
            print(f"- {error.source_id}: {error.error_type}: {error.message}")
        return

    result = refresh_source(
        source_id=args.source_id,
        query=args.query,
        limit=args.limit,
    )

    output_path = Path(result.output_path)
    try:
        display_path = output_path.relative_to(ROOT)
    except ValueError:
        display_path = output_path

    print(
        f"Refreshed {result.source_id} via {result.connector}: "
        f"{result.fetched_count} fetched, "
        f"{result.new_count} new, "
        f"{result.updated_count} updated, "
        f"{result.seen_count} seen, "
        f"{result.generated_candidate_count} generated candidates, "
        f"{result.total_raw_source_count} total raw sources, "
        f"{result.total_candidate_count} total candidates. "
        f"Output: {display_path}"
    )


if __name__ == "__main__":
    main()
