import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

from app.services.source_refresh import refresh_source  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch GDACS RSS alerts into RawSourceItem JSON.")
    parser.add_argument("--query", default=None, help="Optional local text filter")
    parser.add_argument("--limit", type=int, default=10, help="Maximum alerts to retain")
    args = parser.parse_args()

    result = refresh_source(
        source_id="src_gdacs_rss",
        query=args.query,
        limit=args.limit,
    )

    output_path = Path(result.output_path)
    print(
        f"Wrote {result.fetched_count} GDACS raw sources to "
        f"{output_path.relative_to(ROOT)} "
        f"({result.new_count} new, {result.updated_count} updated, {result.seen_count} seen)"
    )


if __name__ == "__main__":
    main()
