# Data Sources Research Template

The first intern pass should produce a 50-source table. Do not connect every source immediately. The first MVP only needs a small verified set for the Red Sea demo.

## Fields

| Field | Description |
| --- | --- |
| `name` | Source or product name. |
| `url` | Landing page or feed URL. |
| `type` | `news`, `rss`, `gov`, `conflict`, `shipping`, `weather`, `prediction_market`, `social`. |
| `free` | Yes, no, limited, unknown. |
| `api_available` | Yes, no, unknown. |
| `update_frequency` | Realtime, hourly, daily, irregular. |
| `automation_status` | `manual_only`, `scheduled_ready`, `scheduled`, `paused`, or `blocked`. |
| `reliability_tier` | `high`, `medium`, `low`, or `unknown` based on source durability and structure. |
| `human_review_required` | Whether extracted events from this source should require review before promotion. |
| `automation_notes` | Operational reason for keeping the source manual, ready, scheduled, paused, or blocked. |
| `best_event_types` | Which MVP event types it helps with. |
| `access_difficulty` | Low, medium, high. |
| `notes` | Caveats, license, reliability notes. |

## Starter Categories

| Category | Examples to verify |
| --- | --- |
| Maritime security | UKMTO-style alerts, NAVAREA warnings, port authority notices. |
| Shipping and ports | Port notices, canal authorities, shipping trade wires. |
| Conflict | Public conflict event datasets, official military statements, local news. |
| Weather and disaster | National weather agencies, disaster response agencies, GDACS-style feeds. |
| General news | RSS feeds from regional outlets and wire services. |
| Prediction markets | Polymarket-style market questions, tags, and market metadata. |
| Social and OSINT | Public Telegram/X/OSINT accounts, only where access and terms are acceptable. |

## First Connector Recommendation

Start with low-risk public sources that are easy to cite and easy to review manually:

1. Maritime or government-style advisories for Red Sea events.
2. Port and canal notices for operational disruptions.
3. Weather/disaster agency feeds for hurricane, flood, and wildfire examples.
4. Public market-question data for matching only; do not build trading execution.

## Review Checklist

- Can we legally access and store the content?
- Is the timestamp clear?
- Does the source usually include a location?
- Is there a durable URL?
- Does the source report events or commentary?
- Can a human reviewer verify the extraction?
- Is the source safe to promote from `manual_only` to `scheduled_ready`?
- If it is `scheduled_ready`, has an operator intentionally set
  `update_frequency` to `hourly`, `daily`, or `weekly` before automation runs?
