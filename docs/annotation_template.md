# Annotation Template

Use this template when reviewing a raw source before it becomes production
event data.

## Raw Source

| Field | Value |
| --- | --- |
| `raw_id` |  |
| `source_name` |  |
| `source_type` |  |
| `url` |  |
| `title` |  |
| `published_at` |  |
| `crawled_at` |  |
| `reviewer` |  |
| `reviewed_at` |  |

## Event Candidate

| Field | Value |
| --- | --- |
| `is_geo_event` | yes/no |
| `event_type` |  |
| `event_subtype` |  |
| `event_time` |  |
| `location_text` |  |
| `location_role` | incident site / affected asset / origin / destination / vague region |
| `country` |  |
| `admin_area` |  |
| `coordinates` | lon, lat |
| `location_precision_level` | exact_coordinate / poi / city / admin_region / country / vague_region / unknown |
| `event_confidence` | 0.00-1.00 |
| `event_confidence_reason` |  |
| `location_confidence` | 0.00-1.00 |
| `location_confidence_reason` |  |
| `human_review_required` | yes/no |

## Object Observations

| object label | object type | state | observed_at | location_text | source quote/evidence | confidence |
| --- | --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |  |

## Review Rules

- Keep raw source evidence intact. Do not rewrite the original claim as fact.
- Store persistent entity identity in `GeoObject`.
- Store time-varying state in `ObjectObservation`.
- If the source only gives a broad area, mark the location as `vague_region`.
- If event reality, timing, or location is uncertain, keep status `unverified`.
- High-risk domains require human review even when extraction confidence is high.
