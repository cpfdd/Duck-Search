import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlparse
from urllib.request import Request, urlopen

from app.models import SignalDirection
from app.schemas import (
    GeoEvent,
    MarketEvidenceItem,
    MarketOutcomeQuote,
    MarketResearchResult,
    PolymarketAnalysisResponse,
    PolymarketMarketSummary,
)
from app.services.matcher import match_events_to_market


GAMMA_API_BASE_URL = "https://gamma-api.polymarket.com"


class PolymarketURLParseError(ValueError):
    pass


class PolymarketAPIError(RuntimeError):
    pass


class PolymarketNotFoundError(PolymarketAPIError):
    pass


@dataclass(frozen=True)
class PolymarketTarget:
    url: str
    event_slug: str | None
    market_slug: str | None


JsonFetcher = Callable[[str], dict[str, Any]]


STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "before",
    "by",
    "for",
    "from",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "that",
    "the",
    "this",
    "to",
    "will",
    "with",
}

YES_PRESSURE_TERMS = {
    "attack",
    "closure",
    "clash",
    "delay",
    "delays",
    "disrupt",
    "disrupted",
    "disruption",
    "escalation",
    "explosion",
    "fall",
    "flood",
    "hurricane",
    "increase",
    "major",
    "rise",
    "strike",
    "worsen",
}

NO_PRESSURE_TERMS = {
    "ceasefire",
    "deal",
    "decrease",
    "resolve",
    "settlement",
    "truce",
}


def parse_polymarket_url(value: str) -> PolymarketTarget:
    candidate = value.strip()
    if candidate.startswith("polymarket.com/") or candidate.startswith("www.polymarket.com/"):
        candidate = f"https://{candidate}"

    parsed = urlparse(candidate)
    host = parsed.netloc.lower().split("@")[-1].split(":")[0]
    if parsed.scheme not in {"http", "https"} or not host.endswith("polymarket.com"):
        raise PolymarketURLParseError("Only Polymarket links are supported.")

    parts = [unquote(part) for part in parsed.path.split("/") if part]
    event_slug: str | None = None
    market_slug: str | None = None

    if "event" in parts:
        index = parts.index("event")
        if index + 1 < len(parts):
            event_slug = parts[index + 1]
        if index + 2 < len(parts):
            market_slug = parts[index + 2]

    if "market" in parts:
        index = parts.index("market")
        if index + 1 < len(parts):
            market_slug = parts[index + 1]

    if not event_slug and not market_slug:
        raise PolymarketURLParseError("Polymarket URL must include an event or market slug.")

    return PolymarketTarget(
        url=candidate,
        event_slug=_clean_slug(event_slug),
        market_slug=_clean_slug(market_slug),
    )


def build_polymarket_market_analysis(
    polymarket_url: str,
    events: list[GeoEvent],
    min_relevance_score: float = 0.22,
    fetch_json: JsonFetcher | None = None,
) -> PolymarketAnalysisResponse:
    target = parse_polymarket_url(polymarket_url)
    market = fetch_polymarket_market(target, fetch_json=fetch_json)
    evidence = rank_market_evidence(
        events=events,
        market=market,
        min_relevance_score=min_relevance_score,
    )
    result = build_market_result(market, evidence)
    return PolymarketAnalysisResponse(
        market=market,
        evidence=evidence,
        analysis=build_analysis_points(market, evidence, result),
        result=result,
        matched_event_ids=[item.event_id for item in evidence],
        generated_at=_utc_now(),
    )


def fetch_polymarket_market(
    target: PolymarketTarget,
    fetch_json: JsonFetcher | None = None,
) -> PolymarketMarketSummary:
    fetcher = fetch_json or _fetch_gamma_json
    event_data: dict[str, Any] | None = None
    market_data: dict[str, Any] | None = None

    if target.event_slug:
        event_data = fetcher(f"/events/slug/{quote(target.event_slug)}")
        market_data = _choose_market_from_event(event_data, target.market_slug)

    if not market_data and target.market_slug:
        market_data = fetcher(f"/markets/slug/{quote(target.market_slug)}")
        event_data = _first_dict(market_data.get("events")) or event_data

    if not market_data:
        raise PolymarketNotFoundError("No tradable market was found for this Polymarket link.")

    event_slug = target.event_slug or _string_or_none(event_data, "slug")
    return normalize_market_summary(
        market_data=market_data,
        event_data=event_data,
        fallback_url=target.url,
        event_slug=event_slug,
    )


def normalize_market_summary(
    market_data: dict[str, Any],
    event_data: dict[str, Any] | None,
    fallback_url: str,
    event_slug: str | None,
) -> PolymarketMarketSummary:
    outcomes = _json_list(market_data.get("outcomes"))
    prices = [_float_or_none(value) for value in _json_list(market_data.get("outcomePrices"))]
    quotes = [
        MarketOutcomeQuote(label=str(label), price=prices[index] if index < len(prices) else None)
        for index, label in enumerate(outcomes)
    ]

    yes_probability = _extract_yes_probability(quotes)
    question = (
        _string_or_none(market_data, "question")
        or _string_or_none(market_data, "title")
        or _string_or_none(event_data, "title")
        or "Untitled Polymarket market"
    )
    slug = _string_or_none(market_data, "slug")
    tags = _extract_tags(market_data, event_data)
    url = f"https://polymarket.com/event/{event_slug}" if event_slug else fallback_url

    return PolymarketMarketSummary(
        market_id=_string_or_none(market_data, "id"),
        condition_id=_string_or_none(market_data, "conditionId"),
        slug=slug,
        event_slug=event_slug,
        url=url,
        question=question,
        title=_string_or_none(event_data, "title") or _string_or_none(market_data, "groupItemTitle"),
        description=_string_or_none(market_data, "description") or _string_or_none(event_data, "description"),
        category=_string_or_none(market_data, "category") or _string_or_none(event_data, "category"),
        end_date=_string_or_none(market_data, "endDateIso")
        or _string_or_none(market_data, "endDate")
        or _string_or_none(event_data, "endDate"),
        active=_bool_or_none(market_data.get("active")),
        closed=_bool_or_none(market_data.get("closed")),
        volume=_float_or_none(market_data.get("volumeNum")) or _float_or_none(market_data.get("volume")),
        liquidity=_float_or_none(market_data.get("liquidityNum")) or _float_or_none(market_data.get("liquidity")),
        resolution_source=_string_or_none(market_data, "resolutionSource")
        or _string_or_none(event_data, "resolutionSource"),
        yes_probability=yes_probability,
        outcomes=quotes,
        tags=tags,
    )


def rank_market_evidence(
    events: list[GeoEvent],
    market: PolymarketMarketSummary,
    min_relevance_score: float,
) -> list[MarketEvidenceItem]:
    market_text = _market_text(market)
    keyword_matches = {
        item.event_id: item
        for item in match_events_to_market(
            events=events,
            market_question=market_text,
            tags=market.tags,
            min_relevance_score=min(0.5, min_relevance_score),
        )
    }
    evidence: list[MarketEvidenceItem] = []

    for event in events:
        lexical_score, lexical_direction, lexical_explanation = _score_event_against_market(event, market_text)
        keyword_match = keyword_matches.get(event.event_id)

        if keyword_match and keyword_match.relevance_score >= lexical_score:
            score = keyword_match.relevance_score
            direction = keyword_match.signal_direction
            explanation = keyword_match.explanation
        else:
            score = lexical_score
            direction = lexical_direction
            explanation = lexical_explanation

        if score < min_relevance_score:
            continue

        evidence.append(
            MarketEvidenceItem(
                event_id=event.event_id,
                title=event.title,
                summary=event.summary,
                event_type=event.event_type,
                category=event.category,
                location_text=event.location_text,
                event_time=event.event_time,
                event_confidence=event.event_confidence,
                location_confidence=event.location_confidence,
                relevance_score=round(min(score, 1.0), 2),
                signal_direction=direction,
                explanation=explanation,
                geometry=event.geometry,
                source_urls=[source.url for source in event.sources if source.url],
                provenance=event.provenance,
            )
        )

    return sorted(
        evidence,
        key=lambda item: (item.relevance_score, item.event_confidence, item.location_confidence),
        reverse=True,
    )[:8]


def build_market_result(
    market: PolymarketMarketSummary,
    evidence: list[MarketEvidenceItem],
) -> MarketResearchResult:
    if not evidence:
        return MarketResearchResult(
            label="证据不足",
            summary="当前 Polymarket 市场已读取成功，但 GEO 事件库没有匹配到足够强的可定位证据。",
            confidence=0.18,
            signal_direction=SignalDirection.UNCLEAR,
            estimated_probability=None,
            price_gap=None,
        )

    total_weight = sum(max(item.relevance_score, 0.01) * item.event_confidence for item in evidence)
    direction_score = 0.0
    for item in evidence:
        weight = max(item.relevance_score, 0.01) * item.event_confidence
        direction_score += weight * _direction_value(item.signal_direction)

    normalized_signal = direction_score / total_weight if total_weight else 0.0
    estimated_probability = _clamp(0.5 + normalized_signal * 0.28, 0.05, 0.95)
    confidence = _clamp(
        sum(item.relevance_score * item.event_confidence for item in evidence) / max(len(evidence), 1),
        0.05,
        0.92,
    )
    price_gap = None
    if market.yes_probability is not None:
        price_gap = round(estimated_probability - market.yes_probability, 3)

    if normalized_signal >= 0.22:
        direction = SignalDirection.TOWARD_YES
        label = "偏向 YES"
    elif normalized_signal <= -0.22:
        direction = SignalDirection.TOWARD_NO
        label = "偏向 NO"
    elif abs(normalized_signal) < 0.08:
        direction = SignalDirection.MIXED
        label = "分歧较小"
    else:
        direction = SignalDirection.UNCLEAR
        label = "方向不明确"

    gap_text = ""
    if price_gap is not None:
        gap_text = f" 与市场 YES 价格相差 {price_gap:+.1%}。"

    return MarketResearchResult(
        label=label,
        summary=(
            f"GEO 事件证据给出的研究概率约为 {estimated_probability:.0%}，"
            f"主要由 {evidence[0].location_text} 的 {evidence[0].event_type} 信号驱动。{gap_text}"
        ),
        confidence=round(confidence, 2),
        signal_direction=direction,
        estimated_probability=round(estimated_probability, 3),
        price_gap=price_gap,
    )


def build_analysis_points(
    market: PolymarketMarketSummary,
    evidence: list[MarketEvidenceItem],
    result: MarketResearchResult,
) -> list[str]:
    points: list[str] = []

    if market.yes_probability is not None:
        points.append(f"Polymarket YES 隐含概率约 {market.yes_probability:.0%}。")
    if market.volume is not None:
        points.append(f"市场累计成交量约 {_compact_number(market.volume)}。")

    if not evidence:
        points.append("没有匹配到足够强的地理事件证据，结论应保持观察。")
        return points

    strongest = evidence[0]
    points.append(
        f"匹配到 {len(evidence)} 条可定位 GEO 证据，最高相关性为 {strongest.relevance_score:.0%}。"
    )
    points.append(
        f"最强证据发生在 {strongest.location_text}，事件置信度 {strongest.event_confidence:.0%}，"
        f"位置置信度 {strongest.location_confidence:.0%}。"
    )

    yes_count = sum(1 for item in evidence if item.signal_direction == SignalDirection.TOWARD_YES)
    no_count = sum(1 for item in evidence if item.signal_direction == SignalDirection.TOWARD_NO)
    if yes_count or no_count:
        points.append(f"方向性证据：{yes_count} 条偏 YES，{no_count} 条偏 NO，其余为混合或信息性信号。")
    points.append(result.summary)
    return points


def _fetch_gamma_json(path: str) -> dict[str, Any]:
    request = Request(
        f"{GAMMA_API_BASE_URL}{path}",
        headers={
            "Accept": "application/json",
            "User-Agent": "geo-event-engine/0.1",
        },
    )
    try:
        with urlopen(request, timeout=12) as response:
            raw = response.read().decode("utf-8")
    except HTTPError as error:
        if error.code == 404:
            raise PolymarketNotFoundError("Polymarket market or event was not found.") from error
        raise PolymarketAPIError(f"Polymarket API returned HTTP {error.code}.") from error
    except URLError as error:
        raise PolymarketAPIError("Polymarket API request failed.") from error

    payload = json.loads(raw)
    if not isinstance(payload, dict):
        raise PolymarketAPIError("Polymarket API returned an unexpected payload.")
    return payload


def _choose_market_from_event(
    event_data: dict[str, Any],
    market_slug: str | None,
) -> dict[str, Any] | None:
    markets = event_data.get("markets")
    if not isinstance(markets, list) or not markets:
        return None

    if market_slug:
        for market in markets:
            if isinstance(market, dict) and _clean_slug(_string_or_none(market, "slug")) == market_slug:
                return market

    market_options = [market for market in markets if isinstance(market, dict)]
    if not market_options:
        return None

    def market_sort_key(market: dict[str, Any]) -> tuple[int, float, float]:
        is_open = 1 if market.get("active") and not market.get("closed") else 0
        volume = _float_or_none(market.get("volumeNum")) or _float_or_none(market.get("volume")) or 0
        liquidity = _float_or_none(market.get("liquidityNum")) or _float_or_none(market.get("liquidity")) or 0
        return is_open, volume, liquidity

    return sorted(market_options, key=market_sort_key, reverse=True)[0]


def _score_event_against_market(
    event: GeoEvent,
    market_text: str,
) -> tuple[float, SignalDirection, str]:
    query_tokens = _tokens(market_text)
    event_text = " ".join(
        [
            event.title,
            event.summary,
            event.category.value,
            event.event_type,
            event.event_subtype or "",
            event.location_text,
            event.country or "",
            event.admin_area or "",
            " ".join(event.affected_objects),
            " ".join(market.market_title for market in event.related_markets),
        ]
    )
    event_tokens = _tokens(event_text)
    overlap = query_tokens & event_tokens

    score = 0.0
    if overlap:
        score += min(0.48, len(overlap) * 0.08)

    location_tokens = _tokens(" ".join([event.location_text, event.country or "", event.admin_area or ""]))
    if location_tokens & query_tokens:
        score += 0.2

    if event.category.value in query_tokens or event.event_type.replace("_", " ") in market_text:
        score += 0.14

    for related_market in event.related_markets:
        related_tokens = _tokens(related_market.market_title)
        related_overlap = related_tokens & query_tokens
        if len(related_overlap) >= 3:
            score += min(0.34, related_market.relevance_score * 0.36)

    if event.event_confidence >= 0.75:
        score += 0.05

    if not score:
        return 0.0, SignalDirection.UNCLEAR, "No meaningful market/evidence overlap was detected."

    direction = _infer_direction(event, query_tokens)
    explanation = _explanation_for_overlap(overlap, direction)
    return min(score, 1.0), direction, explanation


def _infer_direction(event: GeoEvent, query_tokens: set[str]) -> SignalDirection:
    for related_market in event.related_markets:
        related_tokens = _tokens(related_market.market_title)
        if len(related_tokens & query_tokens) >= 3:
            return related_market.signal_direction

    yes_pressure = bool(query_tokens & YES_PRESSURE_TERMS)
    no_pressure = bool(query_tokens & NO_PRESSURE_TERMS)

    if no_pressure and event.category.value == "conflict":
        return SignalDirection.TOWARD_NO
    if yes_pressure and event.category.value in {"conflict", "maritime", "disaster", "infrastructure"}:
        return SignalDirection.TOWARD_YES
    if event.category.value in {"disaster", "maritime"}:
        return SignalDirection.INFORMATIONAL_ONLY
    return SignalDirection.UNCLEAR


def _explanation_for_overlap(overlap: set[str], direction: SignalDirection) -> str:
    if overlap:
        shared = ", ".join(sorted(overlap)[:6])
        return f"Shares market terms ({shared}) and maps to {direction.value}."
    return f"Event type and geography loosely map to {direction.value}."


def _market_text(market: PolymarketMarketSummary) -> str:
    return " ".join(
        [
            market.question,
            market.title or "",
            market.description or "",
            market.category or "",
            " ".join(market.tags),
            " ".join(outcome.label for outcome in market.outcomes),
        ]
    ).lower()


def _tokens(value: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9]+", value.lower().replace("_", " "))
        if len(token) > 2 and token not in STOPWORDS
    }


def _json_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return []
        return parsed if isinstance(parsed, list) else []
    return []


def _extract_yes_probability(quotes: list[MarketOutcomeQuote]) -> float | None:
    for quote_item in quotes:
        if quote_item.label.strip().lower() == "yes":
            return quote_item.price
    if len(quotes) == 2:
        return quotes[0].price
    return None


def _extract_tags(market_data: dict[str, Any], event_data: dict[str, Any] | None) -> list[str]:
    tags: list[str] = []
    for container in [market_data, event_data or {}]:
        for key in ["category", "subcategory"]:
            value = _string_or_none(container, key)
            if value:
                tags.append(value)
        raw_tags = container.get("tags")
        if isinstance(raw_tags, list):
            for item in raw_tags:
                if isinstance(item, dict):
                    label = _string_or_none(item, "label") or _string_or_none(item, "slug")
                    if label:
                        tags.append(label)
                elif isinstance(item, str):
                    tags.append(item)

    seen: set[str] = set()
    unique_tags: list[str] = []
    for tag in tags:
        normalized = tag.strip()
        key = normalized.lower()
        if normalized and key not in seen:
            unique_tags.append(normalized)
            seen.add(key)
    return unique_tags[:12]


def _first_dict(value: Any) -> dict[str, Any] | None:
    if isinstance(value, list):
        for item in value:
            if isinstance(item, dict):
                return item
    return None


def _string_or_none(container: dict[str, Any] | None, key: str) -> str | None:
    if not container:
        return None
    value = container.get(key)
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _float_or_none(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _bool_or_none(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    return None


def _clean_slug(value: str | None) -> str | None:
    if not value:
        return None
    return value.strip().strip("/")


def _direction_value(direction: SignalDirection) -> float:
    if direction == SignalDirection.TOWARD_YES:
        return 1.0
    if direction == SignalDirection.TOWARD_NO:
        return -1.0
    if direction == SignalDirection.MIXED:
        return 0.0
    if direction == SignalDirection.INFORMATIONAL_ONLY:
        return 0.25
    return 0.0


def _clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def _compact_number(value: float) -> str:
    if value >= 1_000_000:
        return f"${value / 1_000_000:.1f}M"
    if value >= 1_000:
        return f"${value / 1_000:.1f}K"
    return f"${value:.0f}"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
