from enum import Enum


class EventCategory(str, Enum):
    CONFLICT = "conflict"
    MARITIME = "maritime"
    DISASTER = "disaster"
    INFRASTRUCTURE = "infrastructure"


class EventStatus(str, Enum):
    UNVERIFIED = "unverified"
    VERIFIED = "verified"
    DISPUTED = "disputed"
    FALSE = "false"


class SignalDirection(str, Enum):
    TOWARD_YES = "toward_yes"
    TOWARD_NO = "toward_no"
    MIXED = "mixed"
    UNCLEAR = "unclear"
    INFORMATIONAL_ONLY = "informational_only"


class GeoObjectType(str, Enum):
    VESSEL = "vessel"
    PORT = "port"
    CORRIDOR = "corridor"
    FACILITY = "facility"
    ENERGY_ASSET = "energy_asset"
    WEATHER_SYSTEM = "weather_system"
    CONFLICT_ZONE = "conflict_zone"
    LOGISTICS_NODE = "logistics_node"
    TRANSPORT_ROUTE = "transport_route"
    MARKET_TOPIC = "market_topic"
    SOURCE_ACTOR = "source_actor"
    UNKNOWN = "unknown"


class SourceType(str, Enum):
    NEWS = "news"
    RSS = "rss"
    GOV = "gov"
    SHIPPING = "shipping"
    WEATHER = "weather"
    CONFLICT = "conflict"
    PREDICTION_MARKET = "prediction_market"
    SOCIAL = "social"
    OTHER = "other"


EVENT_TYPES = {
    "missile_strike",
    "ground_clash",
    "airstrike",
    "vessel_attack",
    "port_closure",
    "shipping_disruption",
    "flood",
    "wildfire",
    "hurricane",
    "earthquake",
    "volcano",
    "tsunami",
    "drought",
    "explosion",
}

LOCATION_PRECISION_LEVELS = {
    "exact_coordinate",
    "poi",
    "city",
    "admin_region",
    "country",
    "vague_region",
    "unknown",
}

GEO_OBJECT_TYPES = {item.value for item in GeoObjectType}
SOURCE_TYPES = {item.value for item in SourceType}
