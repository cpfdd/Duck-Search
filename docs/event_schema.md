# Event Object Schema

The MVP standardizes every detected real-world event into a `GeoEvent` object.

The next data-contract layer separates event facts from entity state:

```text
GeoEvent = what happened
GeoObject = the persistent thing involved
ObjectObservation = what was observed about that thing at a specific time
RawSourceItem = the original evidence that produced the event/observation
ExtractedEventCandidate = reviewable source-to-event candidate bundle
```

This keeps object identity stable while allowing its location, state, and
evidence to change over time.

## Required Fields

| Field | Type | Notes |
| --- | --- | --- |
| `event_id` | string | Stable event ID, such as `evt_demo_20260521_0001`. |
| `title` | string | Short canonical title. |
| `summary` | string | Analyst-readable event summary. |
| `category` | enum | `conflict`, `maritime`, `disaster`, `infrastructure`. |
| `event_type` | enum | One of the MVP event types below. |
| `event_time` | string | ISO timestamp for event occurrence. |
| `report_time` | string | ISO timestamp for first report or crawl. |
| `location_text` | string | Original or normalized location phrase. |
| `geometry` | GeoJSON | Point first, polygon/line later. |
| `location_confidence` | float | 0 to 1 confidence that the location is correct. |
| `event_confidence` | float | 0 to 1 confidence that the event happened. |
| `source_count` | integer | Number of sources supporting the event. |
| `sources` | array | Source name, URL, published time, source type. |
| `affected_objects` | array | Legacy MVP object labels such as `shipping`, `port`, or `energy`. |
| `object_ids` | array | Stable normalized objects linked to this event. |
| `observation_ids` | array | Object observation records produced by this event. |
| `status` | enum | `unverified`, `verified`, `disputed`, `false`. |
| `human_review_required` | boolean | Whether an analyst must review before release. |

## MVP Event Types

| Category | Event type | Example |
| --- | --- | --- |
| `conflict` | `missile_strike` | Missile or UAV strike. |
| `conflict` | `ground_clash` | Ground fighting or front-line movement. |
| `conflict` | `airstrike` | Airstrike report. |
| `maritime` | `vessel_attack` | Vessel attack or suspicious approach. |
| `maritime` | `port_closure` | Port closure or partial terminal disruption. |
| `maritime` | `shipping_disruption` | Route, convoy, canal, or security disruption. |
| `disaster` | `flood` | Flooding affecting people, assets, or logistics. |
| `disaster` | `wildfire` | Wildfire affecting infrastructure or settlements. |
| `disaster` | `hurricane` | Hurricane watch, warning, landfall, or track shift. |
| `infrastructure` | `explosion` | Facility, port, energy, or industrial explosion. |

## Location Precision

Use `location_precision_level` to avoid fake precision.

| Level | Meaning |
| --- | --- |
| `exact_coordinate` | Explicit coordinates from a source. |
| `poi` | Clear point of interest, such as a port or airport. |
| `city` | City-level location. |
| `admin_region` | Province, state, oblast, or governorate. |
| `country` | Country-level only. |
| `vague_region` | Area phrase such as `southern Red Sea`. |
| `unknown` | Not geocoded. |

## Confidence Rules

- `event_confidence < 0.6`: keep internal only.
- `0.6 <= event_confidence < 0.75`: show internally and require human review.
- `event_confidence >= 0.75`: eligible for API output, still marked by status.
- War, military, or high-risk security events should default to human review.
- `event_confidence` and `location_confidence` must stay separate.

## Source Roles

The extraction layer must distinguish:

| Role | Meaning | Map point? |
| --- | --- | --- |
| `event_location` | Where the event happened. | Yes |
| `reporting_location` | Where source organization is based. | No |
| `actor_location` | Where an actor is from. | Usually no |
| `affected_location` | Area affected by the event. | Sometimes |
| `reference_location` | Historical or comparison location. | No |

## Raw Source Item

Raw source items keep the original evidence before extraction.

| Field | Type | Notes |
| --- | --- | --- |
| `raw_id` | string | Stable raw item ID. |
| `source_name` | string | Publisher, feed, agency, or platform. |
| `source_type` | string | `news`, `rss`, `gov`, `shipping`, `weather`, etc. |
| `url` | string/null | Durable source URL where possible. |
| `title` | string/null | Original title. |
| `body` | string/null | Original or extracted text body. |
| `language` | string | ISO-style language tag when known. |
| `published_at` | string/null | Source publication time. |
| `crawled_at` | string/null | Time the engine fetched/stored it. |
| `raw_metadata` | object | Source-specific metadata. |

## Geo Object

Objects represent persistent entities or affected assets. They should stay
small. Changing facts belong in observations.

| Field | Type | Notes |
| --- | --- | --- |
| `object_id` | string | Stable object ID. |
| `label` | string | Canonical display name. |
| `object_type` | enum | `vessel`, `port`, `corridor`, `facility`, `weather_system`, etc. |
| `aliases` | array | Alternate names and extracted variants. |
| `description` | string/null | Short analyst-readable note. |
| `first_seen_at` | string/null | First observation time. |
| `last_seen_at` | string/null | Latest observation time. |
| `metadata` | object | Optional domain-specific attributes. |

## Object Observation

Observations represent a time-specific state of an object. This is the data
that should drive timeline playback.

| Field | Type | Notes |
| --- | --- | --- |
| `observation_id` | string | Stable observation ID. |
| `object_id` | string | Linked `GeoObject`. |
| `event_id` | string | Event that produced this observation. |
| `observed_at` | string | Time this state applies to. |
| `state` | string | Concise state such as `port closed`, `risk elevated`, or `route delayed`. |
| `location_text` | string/null | Location phrase for the observation. |
| `geometry` | GeoJSON/null | Observation location or affected geometry. |
| `location_confidence` | float | Confidence in the observation location. |
| `observation_confidence` | float | Confidence in this state observation. |
| `evidence_text` | string | Short source text supporting the observation. |
| `source_ids` | array | Raw source IDs or source URLs supporting the observation. |
| `metadata` | object | Optional domain-specific attributes. |

## Extracted Event Candidate

Candidates are not production events. They are reviewable bundles produced by
the extraction layer.

| Field | Type | Notes |
| --- | --- | --- |
| `raw_source` | RawSourceItem | Original evidence item. |
| `event` | GeoEvent | Candidate structured event. |
| `objects` | array | Candidate objects linked by `object_ids`. |
| `observations` | array | Candidate observations linked by `observation_ids`. |
| `extraction_confidence` | float | Confidence in the extraction, separate from event reality. |
| `extraction_notes` | array | Rule or model notes useful for human review. |
| `human_review_required` | boolean | Defaults to true for candidate output. |

## Candidate Decision

Candidate decisions are intentionally lightweight. They are a small gate between
extraction output and the timeline.

| Field | Type | Notes |
| --- | --- | --- |
| `raw_id` | string | Raw source being decided. |
| `status` | enum | `candidate`, `accepted`, or `rejected`. |
| `reason` | string/null | Short reason for accept/reject. |
| `decided_at` | string/null | ISO timestamp for the decision. |

Only `accepted` candidates are merged into `GET /v1/timeline`. `rejected`
candidates remain available in the candidate queue but do not affect the map.

## Design Rule

Do not store every changing attribute directly on `GeoObject`.

Use:

```text
GeoObject: identity
ObjectObservation: time-varying state
GeoEvent: incident or change that produced the observation
RawSourceItem: evidence
```
