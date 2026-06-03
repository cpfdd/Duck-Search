import json
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from app.models import SignalDirection, SourceType
from app.schemas import (
    ResearchCitation,
    ResearchEvidenceItem,
    ResearchFinding,
    ResearchJobRequest,
    ResearchProviderPreflight,
    ResearchProviderName,
    ResearchResult,
)


class LLMProviderError(Exception):
    """Base error for research provider configuration and execution."""


class UnsupportedLLMProviderError(LLMProviderError):
    """Raised when a requested provider is not available in this phase."""


class LLMConfigurationError(LLMProviderError):
    """Raised when a live provider is requested without required config."""


class LLMProviderRequestError(LLMProviderError):
    """Raised when a live provider request fails."""


class LLMProviderResponseError(LLMProviderError):
    """Raised when a live provider response cannot be normalized."""


@dataclass(frozen=True)
class LLMSettings:
    live_llm_enabled: bool
    openai_api_key: str | None
    openai_model: str | None
    openai_api_base: str
    gemini_api_key: str | None
    gemini_model: str | None


class StructuredLLMProvider(Protocol):
    provider_name: str

    def generate_research_result(
        self,
        request: ResearchJobRequest,
        evidence: list[ResearchEvidenceItem],
    ) -> ResearchResult:
        ...


def _truthy(value: str | None) -> bool:
    return value is not None and value.lower() in {"1", "true", "yes", "on"}


def _clean_env(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def _load_local_env() -> None:
    env_path = Path(__file__).resolve().parents[2] / ".env"
    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def get_llm_settings() -> LLMSettings:
    _load_local_env()
    return LLMSettings(
        live_llm_enabled=_truthy(os.getenv("GEO_LIVE_LLM_ENABLED")),
        openai_api_key=_clean_env(os.getenv("OPENAI_API_KEY")),
        openai_model=_clean_env(os.getenv("GEO_OPENAI_MODEL")) or "gpt-5-mini",
        openai_api_base=_clean_env(os.getenv("GEO_OPENAI_API_BASE")) or "https://api.openai.com/v1",
        gemini_api_key=_clean_env(os.getenv("GEMINI_API_KEY")),
        gemini_model=_clean_env(os.getenv("GEO_GEMINI_MODEL")),
    )


def ensure_supported_provider(provider: str) -> LLMSettings:
    settings = get_llm_settings()
    if provider == "mock":
        return settings
    if provider == "openai":
        if not settings.live_llm_enabled:
            raise LLMConfigurationError(
                "OpenAI live research is disabled. Set GEO_LIVE_LLM_ENABLED=true in backend/.env "
                "before running provider='openai'."
            )
        if settings.openai_api_key is None:
            raise LLMConfigurationError(
                "OPENAI_API_KEY is required for provider='openai'. Set it in backend/.env."
            )
        return settings
    raise UnsupportedLLMProviderError(
        f"Provider '{provider}' is not implemented yet. Use provider='mock' or provider='openai'."
    )


def get_provider_preflight(provider: ResearchProviderName) -> ResearchProviderPreflight:
    settings = get_llm_settings()
    if provider == "mock":
        return ResearchProviderPreflight(
            provider=provider,
            ready=True,
            status="ready",
            live_llm_enabled=settings.live_llm_enabled,
            api_key_configured=bool(settings.openai_api_key),
            message="Mock research provider is ready and does not require live API configuration.",
            checks=["mock provider uses local deterministic data"],
        )

    if provider == "openai":
        live_check = (
            "GEO_LIVE_LLM_ENABLED=true is configured"
            if settings.live_llm_enabled
            else "GEO_LIVE_LLM_ENABLED=true is missing or false"
        )
        key_check = (
            "OPENAI_API_KEY is configured"
            if settings.openai_api_key
            else "OPENAI_API_KEY is missing"
        )
        checks = [live_check, key_check, f"GEO_OPENAI_MODEL={settings.openai_model}"]

        if not settings.live_llm_enabled:
            return ResearchProviderPreflight(
                provider=provider,
                ready=False,
                status="disabled",
                live_llm_enabled=False,
                api_key_configured=bool(settings.openai_api_key),
                model=settings.openai_model,
                api_base=settings.openai_api_base,
                message=(
                    "OpenAI live research is disabled. Set GEO_LIVE_LLM_ENABLED=true "
                    "in backend/.env before running provider='openai'."
                ),
                checks=checks,
            )

        if settings.openai_api_key is None:
            return ResearchProviderPreflight(
                provider=provider,
                ready=False,
                status="missing_api_key",
                live_llm_enabled=True,
                api_key_configured=False,
                model=settings.openai_model,
                api_base=settings.openai_api_base,
                message="OPENAI_API_KEY is required for provider='openai'. Set it in backend/.env.",
                checks=checks,
            )

        return ResearchProviderPreflight(
            provider=provider,
            ready=True,
            status="ready",
            live_llm_enabled=True,
            api_key_configured=True,
            model=settings.openai_model,
            api_base=settings.openai_api_base,
            message="OpenAI live research provider is configured and ready for an explicit live smoke run.",
            checks=checks,
        )

    return ResearchProviderPreflight(
        provider=provider,
        ready=False,
        status="unsupported",
        live_llm_enabled=settings.live_llm_enabled,
        api_key_configured=bool(settings.openai_api_key),
        message="Gemini provider is reserved for a later phase and is not implemented yet.",
        checks=["supported providers in this phase: mock, openai"],
    )


def ensure_supported_phase12_provider(provider: str) -> None:
    ensure_supported_provider(provider)


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _research_query(request: ResearchJobRequest) -> str:
    return " ".join(
        part
        for part in [request.market_question, request.query, request.polymarket_url]
        if part
    ).strip()


def _research_output_schema() -> dict:
    signal_values = [item.value for item in SignalDirection]
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["summary", "confidence", "signal_direction", "findings", "evidence", "limitations"],
        "properties": {
            "summary": {"type": "string"},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "signal_direction": {"type": "string", "enum": signal_values},
            "findings": {
                "type": "array",
                "maxItems": 6,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["title", "conclusion", "confidence", "signal_direction", "evidence_ids"],
                    "properties": {
                        "title": {"type": "string"},
                        "conclusion": {"type": "string"},
                        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                        "signal_direction": {"type": "string", "enum": signal_values},
                        "evidence_ids": {"type": "array", "items": {"type": "string"}},
                    },
                },
            },
            "evidence": {
                "type": "array",
                "maxItems": 20,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": [
                        "evidence_id",
                        "claim",
                        "summary",
                        "event_time",
                        "location_text",
                        "relevance_score",
                        "confidence",
                        "signal_direction",
                        "source_urls",
                    ],
                    "properties": {
                        "evidence_id": {"type": "string"},
                        "claim": {"type": "string"},
                        "summary": {"type": "string"},
                        "event_time": {"type": "string"},
                        "location_text": {"type": "string"},
                        "relevance_score": {"type": "number", "minimum": 0, "maximum": 1},
                        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                        "signal_direction": {"type": "string", "enum": signal_values},
                        "source_urls": {"type": "array", "items": {"type": "string"}},
                    },
                },
            },
            "limitations": {"type": "array", "items": {"type": "string"}},
        },
    }


def build_openai_responses_payload(request: ResearchJobRequest, settings: LLMSettings) -> dict:
    query = _research_query(request)
    tools = []
    if request.use_web_search:
        tools.append(
            {
                "type": "web_search",
                "search_context_size": request.search_context_size,
            }
        )

    return {
        "model": settings.openai_model,
        "tools": tools,
        "tool_choice": "auto" if tools else "none",
        "max_output_tokens": 1800,
        "input": [
            {
                "role": "system",
                "content": [
                    {
                        "type": "input_text",
                        "text": (
                            "You are a geopolitical event research analyst. "
                            "Use live web sources when available. Return only evidence-backed findings. "
                            "Every evidence item must include source_urls from cited web sources."
                        ),
                    }
                ],
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": (
                            f"Research input: {query}\n"
                            f"Return at most {request.max_evidence_items} evidence items. "
                            "Assess whether the available evidence points toward_yes, toward_no, mixed, "
                            "unclear, or informational_only for the research input."
                        ),
                    }
                ],
            },
        ],
        "text": {
            "format": {
                "type": "json_schema",
                "name": "geo_event_research_result",
                "strict": True,
                "schema": _research_output_schema(),
            }
        },
    }


def post_openai_responses(payload: dict, settings: LLMSettings, timeout_seconds: int = 45) -> dict:
    url = settings.openai_api_base.rstrip("/") + "/responses"
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=timeout_seconds) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise LLMProviderRequestError(f"OpenAI Responses API returned {exc.code}: {detail}") from exc
    except URLError as exc:
        raise LLMProviderRequestError(f"OpenAI Responses API request failed: {exc.reason}") from exc
    except TimeoutError as exc:
        raise LLMProviderRequestError("OpenAI Responses API request timed out") from exc


def _extract_output_text(response: dict) -> str:
    for item in response.get("output", []):
        if item.get("type") != "message":
            continue
        for content in item.get("content", []):
            if content.get("type") in {"output_text", "text"} and content.get("text"):
                return content["text"]
    if response.get("output_text"):
        return response["output_text"]
    raise LLMProviderResponseError("OpenAI response did not contain output text.")


def _extract_url_citations(response: dict, accessed_at: str) -> list[ResearchCitation]:
    citations: list[ResearchCitation] = []
    seen_urls: set[str] = set()

    for item in response.get("output", []):
        if item.get("type") != "message":
            continue
        for content in item.get("content", []):
            for annotation in content.get("annotations", []):
                if annotation.get("type") != "url_citation":
                    continue
                url = annotation.get("url")
                if not url or url in seen_urls:
                    continue
                seen_urls.add(url)
                title = annotation.get("title")
                hostname = urlparse(url).hostname or "OpenAI web citation"
                citations.append(
                    ResearchCitation(
                        citation_id=f"cite_openai_{len(citations) + 1}",
                        source_name=title or hostname,
                        url=url,
                        title=title,
                        source_type=SourceType.NEWS,
                        accessed_at=accessed_at,
                    )
                )

    return citations


def _signal_direction(value: str) -> SignalDirection:
    try:
        return SignalDirection(value)
    except ValueError:
        return SignalDirection.UNCLEAR


def _citation_ids_for_urls(source_urls: list[str], citations: list[ResearchCitation]) -> list[str]:
    citation_by_url = {citation.url: citation.citation_id for citation in citations}
    return [citation_by_url[url] for url in source_urls if url in citation_by_url]


def build_research_result_from_openai_response(
    request: ResearchJobRequest,
    response: dict,
    accessed_at: str | None = None,
) -> ResearchResult:
    accessed_at = accessed_at or _now()
    output_text = _extract_output_text(response)
    try:
        payload = json.loads(output_text)
    except json.JSONDecodeError as exc:
        raise LLMProviderResponseError("OpenAI response text was not valid JSON.") from exc

    citations = _extract_url_citations(response, accessed_at)
    if request.require_citations and not citations:
        raise LLMProviderResponseError("OpenAI response did not include required URL citations.")

    evidence: list[ResearchEvidenceItem] = []
    for index, item in enumerate(payload.get("evidence", [])[: request.max_evidence_items], start=1):
        source_urls = [url for url in item.get("source_urls", []) if isinstance(url, str)]
        citation_ids = _citation_ids_for_urls(source_urls, citations)
        if request.require_citations and not citation_ids:
            raise LLMProviderResponseError(
                f"Evidence item '{item.get('evidence_id', index)}' did not map to a URL citation."
            )
        evidence.append(
            ResearchEvidenceItem(
                evidence_id=item.get("evidence_id") or f"evidence_openai_{index}",
                claim=item.get("claim") or "OpenAI-cited research claim",
                summary=item.get("summary") or "",
                event_time=item.get("event_time") or None,
                location_text=item.get("location_text") or None,
                relevance_score=float(item.get("relevance_score", 0)),
                confidence=float(item.get("confidence", 0)),
                signal_direction=_signal_direction(item.get("signal_direction", "unclear")),
                citation_ids=citation_ids,
            )
        )

    findings = [
        ResearchFinding(
            finding_id=f"finding_openai_{index}",
            title=item.get("title") or f"Finding {index}",
            conclusion=item.get("conclusion") or "",
            confidence=float(item.get("confidence", 0)),
            signal_direction=_signal_direction(item.get("signal_direction", "unclear")),
            evidence_ids=[value for value in item.get("evidence_ids", []) if isinstance(value, str)],
        )
        for index, item in enumerate(payload.get("findings", []), start=1)
    ]

    return ResearchResult(
        provider="openai",
        query=_research_query(request),
        summary=payload.get("summary") or "",
        confidence=float(payload.get("confidence", 0)),
        signal_direction=_signal_direction(payload.get("signal_direction", "unclear")),
        findings=findings,
        evidence=evidence,
        citations=citations,
        limitations=[item for item in payload.get("limitations", []) if isinstance(item, str)],
        generated_at=accessed_at,
    )


def run_openai_research(request: ResearchJobRequest) -> ResearchResult:
    settings = ensure_supported_provider("openai")
    payload = build_openai_responses_payload(request, settings)
    response = post_openai_responses(payload, settings)
    return build_research_result_from_openai_response(request, response)
