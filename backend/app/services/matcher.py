from app.models import SignalDirection
from app.schemas import GeoEvent, MatchedEvent


KEYWORD_RULES = [
    {
        "keywords": ["red sea", "shipping", "vessel", "houthi", "bab el-mandeb", "bab al-mandab", "yemen"],
        "event_types": ["vessel_attack", "shipping_disruption", "port_closure"],
        "direction": SignalDirection.TOWARD_YES,
        "explanation": "The event is directly connected to Red Sea maritime security or shipping disruption.",
    },
    {
        "keywords": ["ukraine", "russia", "ceasefire", "kharkiv", "odessa", "black sea"],
        "event_types": ["missile_strike", "airstrike", "ground_clash", "explosion"],
        "direction": SignalDirection.MIXED,
        "explanation": "The event relates to military intensity or negotiation context for a Russia-Ukraine market.",
    },
    {
        "keywords": ["hurricane", "storm", "flood", "wildfire", "disaster", "weather"],
        "event_types": ["hurricane", "flood", "wildfire"],
        "direction": SignalDirection.INFORMATIONAL_ONLY,
        "explanation": "The event is relevant to weather or disaster probability research.",
    },
    {
        "keywords": ["oil", "energy", "port", "supply chain", "infrastructure"],
        "event_types": ["explosion", "port_closure", "shipping_disruption"],
        "direction": SignalDirection.UNCLEAR,
        "explanation": "The event may affect energy, logistics, or infrastructure risk but needs analyst review.",
    },
]


def match_events_to_market(
    events: list[GeoEvent],
    market_question: str,
    tags: list[str],
    min_relevance_score: float,
) -> list[MatchedEvent]:
    query = " ".join([market_question, *tags]).lower()
    matched: list[MatchedEvent] = []

    for event in events:
        best_score = 0.0
        best_rule = None

        for rule in KEYWORD_RULES:
            keyword_hits = sum(1 for keyword in rule["keywords"] if keyword in query)
            type_hit = event.event_type in rule["event_types"]
            location_hit = event.location_text.lower() in query

            score = 0.0
            if keyword_hits:
                score += min(0.6, 0.2 * keyword_hits)
            if type_hit:
                score += 0.25
            if location_hit:
                score += 0.15
            if event.event_confidence >= 0.75:
                score += 0.05

            if score > best_score:
                best_score = min(score, 1.0)
                best_rule = rule

        if best_rule and best_score >= min_relevance_score:
            matched.append(
                MatchedEvent(
                    event_id=event.event_id,
                    title=event.title,
                    event_type=event.event_type,
                    location_text=event.location_text,
                    event_confidence=event.event_confidence,
                    location_confidence=event.location_confidence,
                    relevance_score=round(best_score, 2),
                    signal_direction=best_rule["direction"],
                    explanation=best_rule["explanation"],
                )
            )

    return sorted(matched, key=lambda event: event.relevance_score, reverse=True)

