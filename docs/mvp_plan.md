# Four-Week MVP Plan

## Week 1: Research and Data Preparation

Goal: turn the concept into tables and sample objects.

Deliverables:

- Competitor table v1.
- Data source table v1.
- Event type enum v1.
- Annotation template v1.
- 30 seed events in `backend/app/data/sample_events.json`.

Acceptance:

- At least one demo scenario is locked.
- Every sample event has coordinates, confidence scores, and at least one source.
- The sample file validates as JSON.

## Week 2: Manual Annotation and Data Rules

Goal: form the first reviewed test set.

Deliverables:

- 100 manually reviewed event samples.
- Event Object JSON schema.
- Location-role rules.
- Confidence scoring rules.

Acceptance:

- Events separate `event_confidence` from `location_confidence`.
- Ambiguous locations use radius or vague precision instead of fake exact points.
- High-risk conflict events require review by default.

## Week 3: Backend API Prototype

Goal: run the API from hand-reviewed data before adding automation.

Deliverables:

- FastAPI project.
- `GET /v1/events`.
- `GET /v1/events/{event_id}`.
- `GET /v1/events.geojson`.
- `POST /v1/events/search_geo`.
- First database decision: JSON only, PostgreSQL/PostGIS, or staged migration.

Acceptance:

- Browser can open API docs.
- API can filter by event type, country, and confidence.
- GeoJSON can feed the frontend map.

## Week 4: Dashboard and Market Match Demo

Goal: produce a closed-loop demo.

Deliverables:

- Internal map page.
- Event detail card.
- Market question matching endpoint.
- Red Sea demo script.

Acceptance:

- User enters a market question.
- System returns relevant events with relevance score and non-trading explanation.
- Map displays event points and uncertainty.
- The demo clearly avoids automatic trading and profit claims.

