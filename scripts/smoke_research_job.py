import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

from app.schemas import ResearchJobRequest  # noqa: E402
from app.services.llm import LLMProviderError, get_provider_preflight  # noqa: E402
from app.services.research_agent import create_research_job  # noqa: E402


DEFAULT_QUERY = "Will the Red Sea shipping crisis worsen this month?"


def _display_job(job) -> None:
    result = job.result
    print(f"Research job: {job.job_id}")
    print(f"Status: {job.status}")
    print(f"Provider: {job.request.provider}")

    if job.error:
        print(f"Error: {job.error}")

    if result is None:
        return

    print(f"Query: {result.query}")
    print(f"Signal: {result.signal_direction.value}")
    print(f"Confidence: {result.confidence:.2f}")
    print(f"Findings: {len(result.findings)}")
    print(f"Evidence: {len(result.evidence)}")
    print(f"Citations: {len(result.citations)}")

    if result.evidence:
        top_evidence = result.evidence[0]
        print(f"Top evidence: {top_evidence.claim}")
        if top_evidence.citation_ids:
            print(f"Top citation id: {top_evidence.citation_ids[0]}")


def _display_preflight(preflight) -> None:
    print("Provider preflight:")
    print(f"Provider: {preflight.provider}")
    print(f"Ready: {preflight.ready}")
    print(f"Status: {preflight.status}")
    print(f"Live enabled: {preflight.live_llm_enabled}")
    print(f"API key configured: {preflight.api_key_configured}")
    if preflight.model:
        print(f"Model: {preflight.model}")
    if preflight.api_base:
        print(f"API base: {preflight.api_base}")
    print(f"Message: {preflight.message}")
    if preflight.checks:
        print("Checks:")
        for check in preflight.checks:
            print(f"- {check}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run a smoke test against the Research Job workflow."
    )
    parser.add_argument(
        "--provider",
        choices=["mock", "openai"],
        default="mock",
        help="Research provider to smoke test. OpenAI requires --allow-live-openai.",
    )
    parser.add_argument("--query", default=DEFAULT_QUERY, help="Research query")
    parser.add_argument("--market-question", default=None, help="Optional market question")
    parser.add_argument("--polymarket-url", default=None, help="Optional Polymarket URL")
    parser.add_argument(
        "--max-evidence-items",
        type=int,
        default=3,
        help="Maximum evidence items to request",
    )
    parser.add_argument(
        "--allow-live-openai",
        action="store_true",
        help="Explicitly allow a live OpenAI API request when --provider openai is used.",
    )
    parser.add_argument(
        "--check-config",
        action="store_true",
        help="Print provider readiness without running a Research Job.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the full ResearchJob payload as JSON.",
    )
    args = parser.parse_args()

    preflight = get_provider_preflight(args.provider)
    if args.check_config:
        _display_preflight(preflight)
        raise SystemExit(0 if preflight.ready else 1)

    if args.provider == "openai" and not args.allow_live_openai:
        raise SystemExit(
            "Refusing to run a live OpenAI smoke test without --allow-live-openai. "
            "This avoids accidental paid API calls."
        )

    if args.provider == "openai":
        _display_preflight(preflight)
        print("")

    request = ResearchJobRequest(
        query=args.query,
        market_question=args.market_question,
        polymarket_url=args.polymarket_url,
        provider=args.provider,
        max_evidence_items=args.max_evidence_items,
        require_citations=args.provider == "openai",
        use_web_search=args.provider == "openai",
        search_context_size="low",
    )

    try:
        job = create_research_job(request)
    except LLMProviderError as exc:
        raise SystemExit(str(exc)) from exc

    if args.json:
        print(json.dumps(job.model_dump(mode="json"), indent=2, ensure_ascii=False))
    else:
        _display_job(job)

    if job.status != "completed":
        raise SystemExit(1)
    if job.result is None:
        raise SystemExit("Research job did not return a result")
    if args.provider == "openai" and not job.result.citations:
        raise SystemExit("OpenAI smoke test completed without citations")


if __name__ == "__main__":
    main()
