def review_required(event_confidence: float, high_risk_domain: bool = False) -> bool:
    if high_risk_domain:
        return True
    return event_confidence < 0.75


def public_release_allowed(event_confidence: float) -> bool:
    return event_confidence >= 0.6

