import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
import sys
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
DEFAULT_REPORT_PATH = BACKEND / "app" / "data" / "raw" / "openai_live_smoke_reports.json"
sys.path.insert(0, str(BACKEND))

from app.schemas import ResearchJobRequest  # noqa: E402
from app.services.llm import get_provider_preflight  # noqa: E402
from app.services.research_agent import create_research_job  # noqa: E402


DEFAULT_QUERY = "Will the Red Sea shipping crisis worsen this month?"


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _report_id(created_at: str) -> str:
    compact_time = created_at.replace("-", "").replace(":", "").replace("Z", "")
    return f"openai_live_smoke_{compact_time}"


def _hostnames(urls: list[str]) -> list[str]:
    hosts: list[str] = []
    seen: set[str] = set()
    for url in urls:
        host = urlparse(url).hostname
        if host and host not in seen:
            seen.add(host)
            hosts.append(host)
    return hosts


def _result_summary(job) -> dict | None:
    if job.result is None:
        return None

    citation_urls = [citation.url for citation in job.result.citations]
    return {
        "provider": job.result.provider,
        "signal_direction": job.result.signal_direction.value,
        "confidence": job.result.confidence,
        "finding_count": len(job.result.findings),
        "evidence_count": len(job.result.evidence),
        "citation_count": len(job.result.citations),
        "citation_hosts": _hostnames(citation_urls),
        "generated_at": job.result.generated_at,
    }


def _load_reports(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, list):
        raise ValueError(f"Expected a JSON list in {path}")
    return payload


def _append_report(path: Path, report: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    reports = _load_reports(path)
    reports.append(report)
    tmp_path = path.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(reports, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp_path.replace(path)


def _print_report(report: dict) -> None:
    print(f"Report: {report['report_id']}")
    print(f"Status: {report['status']}")
    print(f"Live call attempted: {report['live_call_attempted']}")
    print(f"Preflight ready: {report['preflight']['ready']}")
    print(f"Preflight status: {report['preflight']['status']}")
    print(f"Message: {report['message']}")
    if report.get("job_id"):
        print(f"Research job: {report['job_id']}")
        print(f"Research job status: {report['job_status']}")
    if report.get("result_summary"):
        result = report["result_summary"]
        print(f"Signal: {result['signal_direction']}")
        print(f"Confidence: {result['confidence']:.2f}")
        print(f"Evidence: {result['evidence_count']}")
        print(f"Citations: {result['citation_count']}")


def build_blocked_report(request: ResearchJobRequest, preflight, message: str) -> dict:
    created_at = _now()
    return {
        "report_id": _report_id(created_at),
        "created_at": created_at,
        "provider": "openai",
        "status": "blocked",
        "live_call_attempted": False,
        "query": request.query,
        "market_question": request.market_question,
        "polymarket_url": request.polymarket_url,
        "preflight": preflight.model_dump(mode="json"),
        "job_id": None,
        "job_status": None,
        "result_summary": None,
        "message": message,
    }


def build_job_report(request: ResearchJobRequest, preflight) -> dict:
    created_at = _now()
    job = create_research_job(request)
    status = "completed" if job.status == "completed" else "failed"
    message = "OpenAI live smoke completed." if status == "completed" else (job.error or "OpenAI live smoke failed.")
    return {
        "report_id": _report_id(created_at),
        "created_at": created_at,
        "provider": "openai",
        "status": status,
        "live_call_attempted": True,
        "query": request.query,
        "market_question": request.market_question,
        "polymarket_url": request.polymarket_url,
        "preflight": preflight.model_dump(mode="json"),
        "job_id": job.job_id,
        "job_status": job.status,
        "result_summary": _result_summary(job),
        "message": message,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run or stage an OpenAI live smoke test and save a redacted report."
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
        help="Actually run a live OpenAI API call after preflight passes.",
    )
    parser.add_argument(
        "--report-path",
        type=Path,
        default=DEFAULT_REPORT_PATH,
        help="Path for the appended JSON smoke report.",
    )
    parser.add_argument("--json", action="store_true", help="Print full report JSON.")
    args = parser.parse_args()

    request = ResearchJobRequest(
        query=args.query,
        market_question=args.market_question,
        polymarket_url=args.polymarket_url,
        provider="openai",
        max_evidence_items=args.max_evidence_items,
        require_citations=True,
        use_web_search=True,
        search_context_size="low",
    )
    preflight = get_provider_preflight("openai")

    if not preflight.ready:
        report = build_blocked_report(
            request,
            preflight,
            "OpenAI live smoke was not run because provider preflight is not ready.",
        )
    elif not args.allow_live_openai:
        report = build_blocked_report(
            request,
            preflight,
            "OpenAI provider is ready, but --allow-live-openai was not passed.",
        )
    else:
        report = build_job_report(request, preflight)

    _append_report(args.report_path, report)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        _print_report(report)
        print(f"Saved report: {args.report_path}")

    if report["status"] != "completed":
        raise SystemExit(1)
    if report["result_summary"] is None or report["result_summary"]["citation_count"] == 0:
        raise SystemExit("OpenAI live smoke completed without citations")


if __name__ == "__main__":
    main()
