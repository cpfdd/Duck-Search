import hashlib
import re
from dataclasses import dataclass

from app.models import EventCategory, EventStatus, GeoObjectType
from app.schemas import (
    ExtractedEventCandidate,
    GeoEvent,
    GeoObject,
    Geometry,
    ObjectObservation,
    RawSourceItem,
    Source,
)
from app.services.confidence import review_required
from app.services.geocoder import geocode_location_text


@dataclass(frozen=True)
class EventRule:
    category: EventCategory
    event_type: str
    event_subtype: str | None
    title_suffix: str
    object_type: GeoObjectType
    state_template: str
    keywords: tuple[str, ...]


EVENT_RULES = (
    EventRule(
        category=EventCategory.MARITIME,
        event_type="vessel_attack",
        event_subtype="small_craft_approach",
        title_suffix="maritime vessel threat",
        object_type=GeoObjectType.VESSEL,
        state_template="{label} exposed to reported maritime threat",
        keywords=("vessel", "merchant", "small craft", "attack", "approach", "explosion"),
    ),
    EventRule(
        category=EventCategory.MARITIME,
        event_type="shipping_disruption",
        event_subtype="port_congestion",
        title_suffix="shipping disruption",
        object_type=GeoObjectType.PORT,
        state_template="{label} affected by reported shipping disruption",
        keywords=("port", "terminal", "berth", "delay", "congestion", "diversion"),
    ),
    EventRule(
        category=EventCategory.DISASTER,
        event_type="flood",
        event_subtype=None,
        title_suffix="flood alert",
        object_type=GeoObjectType.WEATHER_SYSTEM,
        state_template="{label} associated with reported flood alert",
        keywords=("flood", "flooding", "rain", "inundation"),
    ),
    EventRule(
        category=EventCategory.DISASTER,
        event_type="hurricane",
        event_subtype="tropical_cyclone",
        title_suffix="tropical cyclone alert",
        object_type=GeoObjectType.WEATHER_SYSTEM,
        state_template="{label} associated with reported tropical cyclone alert",
        keywords=("tropical cyclone", "cyclone", "hurricane", "storm", "wind"),
    ),
    EventRule(
        category=EventCategory.DISASTER,
        event_type="wildfire",
        event_subtype=None,
        title_suffix="wildfire alert",
        object_type=GeoObjectType.WEATHER_SYSTEM,
        state_template="{label} associated with reported wildfire alert",
        keywords=("wildfire", "fire", "burned", "burning"),
    ),
    EventRule(
        category=EventCategory.DISASTER,
        event_type="earthquake",
        event_subtype=None,
        title_suffix="earthquake alert",
        object_type=GeoObjectType.UNKNOWN,
        state_template="{label} affected by reported earthquake alert",
        keywords=("earthquake", "magnitude", "depth", "seismic"),
    ),
    EventRule(
        category=EventCategory.DISASTER,
        event_type="volcano",
        event_subtype=None,
        title_suffix="volcano alert",
        object_type=GeoObjectType.UNKNOWN,
        state_template="{label} associated with reported volcano alert",
        keywords=("volcano", "volcanic", "eruption", "ash cloud"),
    ),
    EventRule(
        category=EventCategory.DISASTER,
        event_type="tsunami",
        event_subtype=None,
        title_suffix="tsunami alert",
        object_type=GeoObjectType.UNKNOWN,
        state_template="{label} associated with reported tsunami alert",
        keywords=("tsunami", "wave", "coastal warning"),
    ),
    EventRule(
        category=EventCategory.DISASTER,
        event_type="drought",
        event_subtype=None,
        title_suffix="drought alert",
        object_type=GeoObjectType.WEATHER_SYSTEM,
        state_template="{label} associated with reported drought alert",
        keywords=("drought", "dry spell", "water shortage"),
    ),
    EventRule(
        category=EventCategory.INFRASTRUCTURE,
        event_type="explosion",
        event_subtype="industrial_facility",
        title_suffix="infrastructure incident",
        object_type=GeoObjectType.FACILITY,
        state_template="{label} exposed to reported facility incident",
        keywords=("lng", "facility", "pipeline", "grid", "power", "explosion"),
    ),
)

LOCATION_PATTERNS = (
    ("bab al-mandab", "Bab al-Mandab Strait", None, None, GeoObjectType.CORRIDOR),
    ("bab el-mandeb", "Bab al-Mandab Strait", None, None, GeoObjectType.CORRIDOR),
    ("red sea", "Red Sea", None, None, GeoObjectType.CORRIDOR),
    ("djibouti port", "Djibouti Port", "Djibouti", "Djibouti City", GeoObjectType.PORT),
    ("gulf coast lng facility", "Gulf Coast LNG facility", "United States", "Louisiana", GeoObjectType.ENERGY_ASSET),
    ("port of odessa", "Port of Odessa", "Ukraine", "Odesa", GeoObjectType.PORT),
    ("kharkiv", "Kharkiv", "Ukraine", "Kharkiv", GeoObjectType.CONFLICT_ZONE),
)


def extract_source_candidates(raw_sources: list[RawSourceItem]) -> list[ExtractedEventCandidate]:
    return [
        candidate
        for source in raw_sources
        if (candidate := extract_source_candidate(source)) is not None
    ]


def extract_source_candidate(raw_source: RawSourceItem) -> ExtractedEventCandidate | None:
    text = source_text(raw_source)
    if not text:
        return None

    rule = choose_event_rule(raw_source, text)
    location = choose_location(text)
    metadata_location = choose_metadata_location(raw_source)

    if location is not None:
        location_key, location_label, country, admin_area, location_object_type = location
        geocoded = geocode_location_text(location_key)
        if geocoded is None:
            return None
        lon = geocoded["lon"]
        lat = geocoded["lat"]
        location_precision = geocoded["precision"]
        location_note = f"Matched location '{location_label}' from raw text."
    elif metadata_location is not None:
        location_label, country, admin_area, location_object_type, lon, lat, location_precision = metadata_location
        location_key = location_label.lower()
        location_note = f"Matched location '{location_label}' from source metadata coordinates."
    else:
        return None

    event_time = raw_source.published_at or raw_source.crawled_at
    if event_time is None:
        return None

    event_id = stable_id("evt_candidate", raw_source.raw_id)
    location_confidence = location_confidence_for_precision(location_precision)
    extraction_confidence = score_extraction_confidence(text, rule, location_key)
    event_confidence = min(0.78, max(0.42, extraction_confidence - 0.05))
    title = raw_source.title or f"{location_label} {rule.title_suffix}"
    summary = summarize(text)
    source_url = raw_source.url or f"raw:{raw_source.raw_id}"

    event = GeoEvent(
        event_id=event_id,
        title=title,
        summary=summary,
        category=rule.category,
        event_type=rule.event_type,
        event_subtype=rule.event_subtype,
        event_time=event_time,
        report_time=raw_source.crawled_at or event_time,
        location_text=location_label,
        country=country,
        admin_area=admin_area,
        geometry=Geometry(type="Point", coordinates=[lon, lat]),
        uncertainty_radius_km=uncertainty_for_precision(location_precision),
        location_precision_level=location_precision,
        location_confidence=location_confidence,
        event_confidence=event_confidence,
        source_count=1,
        sources=[
            Source(
                source_name=raw_source.source_name,
                url=source_url,
                published_at=event_time,
                source_type=raw_source.source_type.value,
            )
        ],
        affected_objects=[object_slug(location_label)],
        related_markets=[],
        status=EventStatus.UNVERIFIED,
        human_review_required=review_required(event_confidence, high_risk_domain=True),
    )

    objects = build_objects(
        raw_source=raw_source,
        event=event,
        rule=rule,
        location_label=location_label,
        location_object_type=location_object_type,
    )
    observations = [
        build_observation(
            raw_source=raw_source,
            event=event,
            geo_object=geo_object,
            rule=rule,
            evidence_text=summary,
            observation_confidence=extraction_confidence,
        )
        for geo_object in objects
    ]

    return ExtractedEventCandidate(
        raw_source=raw_source,
        event=event.model_copy(
            update={
                "object_ids": sorted(geo_object.object_id for geo_object in objects),
                "observation_ids": sorted(observation.observation_id for observation in observations),
            }
        ),
        objects=objects,
        observations=observations,
        extraction_confidence=extraction_confidence,
        extraction_notes=[
            f"Matched {rule.event_type} by source metadata or keyword rule.",
            location_note,
            "Candidate requires human review before entering production event data.",
        ],
        human_review_required=True,
    )


def extract_event_candidates(raw_text: str) -> list[dict]:
    """Compatibility wrapper for the original prototype call site."""
    raw_source = RawSourceItem(
        raw_id=stable_id("raw_inline", raw_text),
        source_name="inline",
        title=None,
        body=raw_text,
    )
    candidate = extract_source_candidate(raw_source)
    return [candidate.model_dump()] if candidate else []


def build_objects(
    raw_source: RawSourceItem,
    event: GeoEvent,
    rule: EventRule,
    location_label: str,
    location_object_type: GeoObjectType,
) -> list[GeoObject]:
    location_object = GeoObject(
        object_id=stable_id("obj_candidate", f"{raw_source.raw_id}:{location_label}"),
        label=location_label,
        object_type=location_object_type,
        aliases=[location_label, object_slug(location_label)],
        description=f"Candidate object extracted from {raw_source.raw_id}.",
        first_seen_at=event.event_time,
        last_seen_at=event.event_time,
        metadata={
            "raw_id": raw_source.raw_id,
            "extraction_stage": "rule_assisted_candidate",
        },
    )
    event_object_label = event_object_label_for_rule(rule, location_label)
    event_object = GeoObject(
        object_id=stable_id("obj_candidate", f"{raw_source.raw_id}:{event_object_label}"),
        label=event_object_label,
        object_type=rule.object_type,
        aliases=[event_object_label, object_slug(event_object_label)],
        description=f"Candidate affected object extracted from {raw_source.raw_id}.",
        first_seen_at=event.event_time,
        last_seen_at=event.event_time,
        metadata={
            "raw_id": raw_source.raw_id,
            "extraction_stage": "rule_assisted_candidate",
        },
    )

    if location_object.object_id == event_object.object_id:
        return [location_object]
    return [location_object, event_object]


def build_observation(
    raw_source: RawSourceItem,
    event: GeoEvent,
    geo_object: GeoObject,
    rule: EventRule,
    evidence_text: str,
    observation_confidence: float,
) -> ObjectObservation:
    return ObjectObservation(
        observation_id=stable_id("obs_candidate", f"{raw_source.raw_id}:{geo_object.object_id}"),
        object_id=geo_object.object_id,
        event_id=event.event_id,
        observed_at=event.event_time,
        state=rule.state_template.format(label=geo_object.label),
        location_text=event.location_text,
        geometry=event.geometry,
        location_confidence=event.location_confidence,
        observation_confidence=observation_confidence,
        evidence_text=evidence_text,
        source_ids=[raw_source.raw_id],
        metadata={
            "raw_id": raw_source.raw_id,
            "event_type": event.event_type,
            "extraction_stage": "rule_assisted_candidate",
        },
    )


def choose_event_rule(raw_source: RawSourceItem, text: str) -> EventRule:
    metadata_rule = choose_metadata_event_rule(raw_source)
    if metadata_rule is not None:
        return metadata_rule

    lower_text = text.lower()
    scored_rules = [
        (sum(1 for keyword in rule.keywords if keyword in lower_text), rule)
        for rule in EVENT_RULES
    ]
    scored_rules.sort(key=lambda item: item[0], reverse=True)
    score, rule = scored_rules[0]
    if score:
        return rule
    return EVENT_RULES[0]


def choose_metadata_event_rule(raw_source: RawSourceItem) -> EventRule | None:
    gdacs_event_type = str(raw_source.raw_metadata.get("gdacs_event_type") or "").upper()
    event_type_by_gdacs_type = {
        "EQ": "earthquake",
        "FL": "flood",
        "TC": "hurricane",
        "WF": "wildfire",
        "VO": "volcano",
        "TS": "tsunami",
        "DR": "drought",
    }
    event_type = event_type_by_gdacs_type.get(gdacs_event_type)
    if event_type is None:
        return None
    return next((rule for rule in EVENT_RULES if rule.event_type == event_type), None)


def choose_location(text: str) -> tuple[str, str, str | None, str | None, GeoObjectType] | None:
    lower_text = text.lower()
    return next((location for location in LOCATION_PATTERNS if location[0] in lower_text), None)


def choose_metadata_location(
    raw_source: RawSourceItem,
) -> tuple[str, str | None, str | None, GeoObjectType, float, float, str] | None:
    lon = raw_source.raw_metadata.get("lon")
    lat = raw_source.raw_metadata.get("lat")
    if not isinstance(lon, (int, float)) or not isinstance(lat, (int, float)):
        return None

    event_type = str(raw_source.raw_metadata.get("gdacs_event_type") or "").upper()
    label = metadata_location_label(raw_source, event_type)
    object_type = GeoObjectType.WEATHER_SYSTEM if event_type in {"FL", "TC", "WF"} else GeoObjectType.UNKNOWN
    return (label, None, None, object_type, float(lon), float(lat), "exact_coordinate")


def metadata_location_label(raw_source: RawSourceItem, event_type: str) -> str:
    if event_type == "EQ":
        return "GDACS earthquake epicenter"
    if event_type == "FL":
        return "GDACS flood alert area"
    if event_type == "TC":
        return "GDACS tropical cyclone alert"
    if event_type == "WF":
        return "GDACS wildfire alert area"
    return "GDACS alert location"


def event_object_label_for_rule(rule: EventRule, location_label: str) -> str:
    if rule.object_type == GeoObjectType.VESSEL:
        return "Merchant vessel"
    if rule.object_type == GeoObjectType.PORT:
        return location_label
    if rule.object_type == GeoObjectType.FACILITY:
        return location_label
    if rule.object_type == GeoObjectType.WEATHER_SYSTEM:
        return "Weather system"
    if rule.object_type == GeoObjectType.UNKNOWN:
        return location_label
    return location_label


def score_extraction_confidence(text: str, rule: EventRule, location_key: str) -> float:
    lower_text = text.lower()
    keyword_hits = sum(1 for keyword in rule.keywords if keyword in lower_text)
    has_location = location_key in lower_text
    has_time_signal = bool(re.search(r"\b\d{1,2}:\d{2}\b|\b\d{4}-\d{2}-\d{2}\b", lower_text))
    score = 0.42 + min(keyword_hits, 4) * 0.07
    if has_location:
        score += 0.14
    if has_time_signal:
        score += 0.04
    return round(min(score, 0.86), 2)


def location_confidence_for_precision(precision: str) -> float:
    return {
        "exact_coordinate": 0.9,
        "poi": 0.82,
        "city": 0.72,
        "vague_region": 0.58,
    }.get(precision, 0.5)


def uncertainty_for_precision(precision: str) -> float:
    return {
        "exact_coordinate": 8,
        "poi": 12,
        "city": 30,
        "vague_region": 90,
    }.get(precision, 120)


def summarize(text: str) -> str:
    return normalize_whitespace(text)[:420]


def source_text(raw_source: RawSourceItem) -> str:
    return normalize_whitespace(" ".join(item for item in [raw_source.title, raw_source.body] if item))


def object_slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return slug or "unknown"


def stable_id(prefix: str, value: str) -> str:
    digest = hashlib.sha1(value.encode("utf-8")).hexdigest()[:12]
    return f"{prefix}_{digest}"


def normalize_whitespace(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()
