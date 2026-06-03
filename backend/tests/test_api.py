import pytest
from http.client import IncompleteRead
from fastapi.testclient import TestClient

from app.main import app
from app.schemas import (
    CandidateQueueItem,
    DuckNewsItem,
    DuckPoint,
    GeoObject,
    Geometry,
    ObjectObservation,
    RawSourceItem,
    ResearchJob,
    ResearchJobRequest,
    TimelineBundle,
)
from app.services.connectors.gdacs import GDACS_RSS_URL, parse_gdacs_rss
from app.services import duck_points as duck_point_store
from app.services.objects import build_timeline_bundle, load_objects, load_observations
from app.services.sources import (
    cluster_candidate_queue,
    extract_candidate_from_source,
    load_candidate_decisions,
    list_candidate_queue,
    list_extraction_candidates,
    load_raw_sources,
    load_source_registry,
)
from app.services.store import load_events, load_seed_events


client = TestClient(app)
DUCK_ADMIN_HEADERS = {"Authorization": "Bearer duck-search-admin"}


def build_duck_point(point_id: str, visibility: str) -> DuckPoint:
    return DuckPoint(
        point_id=point_id,
        title=f"{point_id} title",
        description="Public description",
        latitude=30.7,
        longitude=114.4,
        status="verified",
        visibility=visibility,
        event_time="2026-06-01T09:00:00Z",
        location_text="Wuhan riverbank",
        point_type="duck_sighting",
        news=[
            DuckNewsItem(
                news_id=f"news_{point_id}",
                source_name="Local desk",
                url="https://example.com/duck",
                published_at="2026-06-01T10:00:00Z",
                summary="Public summary",
            )
        ],
        created_at="2026-06-01T09:30:00Z",
        updated_at="2026-06-01T09:30:00Z",
    )


def use_test_duck_points_path(monkeypatch) -> None:
    path = duck_point_store.DATA_DIR / "raw" / "test_duck_points.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    monkeypatch.setattr(duck_point_store, "DUCK_POINTS_PATH", path)


def test_health_endpoint() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "duck-search",
    }


def test_system_status_endpoint_reports_counts_and_providers() -> None:
    response = client.get("/v1/system/status")

    assert response.status_code == 200
    payload = response.json()
    assert payload["service"] == "duck-search"
    assert payload["status"] in {"ok", "degraded"}
    assert payload["data"]["event_count"] == 31
    assert payload["data"]["object_count"] == 40
    assert payload["data"]["observation_count"] == 78
    assert payload["data"]["raw_source_count"] >= 3
    assert payload["data"]["candidate_count"] >= 3
    assert payload["source_schedule"]["total_count"] >= 1
    assert payload["source_schedule"]["enabled_count"] >= 1
    assert payload["source_schedule"]["manual_count"] >= 1
    assert payload["source_schedule"]["due_count"] == 0
    assert payload["source_schedule"]["scheduled_ready_count"] >= 1
    assert payload["source_schedule"]["review_required_count"] >= 1
    assert payload["source_activation"]["checked_count"] >= 1
    assert (
        payload["source_activation"]["ready_count"] + payload["source_activation"]["blocked_count"]
        == payload["source_activation"]["checked_count"]
    )
    assert isinstance(payload["source_activation"]["blocked_source_ids"], list)
    assert len(payload["source_activation"]["details"]) == payload["source_activation"]["checked_count"]
    activation_detail = payload["source_activation"]["details"][0]
    assert activation_detail["source_id"]
    assert activation_detail["blocker_count"] == len(activation_detail["blockers"])
    assert activation_detail["warning_count"] == len(activation_detail["warnings"])
    assert any(provider["provider"] == "mock" and provider["ready"] is True for provider in payload["providers"])
    assert any(item["name"] == "research_jobs" for item in payload["runtime_files"])


def test_events_index_returns_seed_and_accepted_candidate_data() -> None:
    response = client.get("/v1/events")

    assert response.status_code == 200
    events = response.json()
    assert len(events) == 31
    assert any(event["event_id"].startswith("evt_demo_") for event in events)
    promoted = next(event for event in events if event["event_id"].startswith("evt_candidate_"))
    assert promoted["provenance"]["raw_id"] == "raw_demo_20260521_0003"
    assert promoted["provenance"]["candidate_status"] == "accepted"


def test_events_index_can_filter_by_provenance() -> None:
    response = client.get(
        "/v1/events",
        params={
            "provenance_type": "extracted_candidate",
            "candidate_status": "accepted",
            "raw_id": "raw_demo_20260521_0003",
        },
    )

    assert response.status_code == 200
    events = response.json()
    assert len(events) == 1
    assert events[0]["event_id"].startswith("evt_candidate_")
    assert events[0]["provenance"]["raw_id"] == "raw_demo_20260521_0003"

    rejected_response = client.get("/v1/events", params={"candidate_status": "rejected"})
    seed_response = client.get("/v1/events", params={"provenance_type": "seed_sample"})

    assert rejected_response.status_code == 200
    assert rejected_response.json() == []
    assert seed_response.status_code == 200
    assert len(seed_response.json()) == 30


def test_event_detail_round_trips_from_index() -> None:
    events = client.get("/v1/events").json()
    event_id = events[0]["event_id"]

    response = client.get(f"/v1/events/{event_id}")

    assert response.status_code == 200
    assert response.json()["event_id"] == event_id


def test_events_geojson_returns_feature_collection() -> None:
    response = client.get("/v1/events.geojson")

    assert response.status_code == 200
    payload = response.json()
    assert payload["type"] == "FeatureCollection"
    assert len(payload["features"]) == 31
    assert payload["features"][0]["geometry"]["type"] == "Point"
    promoted_feature = next(
        feature
        for feature in payload["features"]
        if feature["properties"]["event_id"].startswith("evt_candidate_")
    )
    assert promoted_feature["properties"]["provenance_type"] == "extracted_candidate"
    assert promoted_feature["properties"]["raw_id"] == "raw_demo_20260521_0003"
    assert promoted_feature["properties"]["candidate_status"] == "accepted"


def test_events_geojson_and_geo_search_can_filter_by_provenance() -> None:
    geojson_response = client.get(
        "/v1/events.geojson",
        params={"provenance_type": "extracted_candidate"},
    )
    search_response = client.post(
        "/v1/events/search_geo",
        json={
            "geometry": {"type": "Point", "coordinates": [0, 0]},
            "raw_id": "raw_demo_20260521_0003",
            "candidate_status": "accepted",
        },
    )

    assert geojson_response.status_code == 200
    assert len(geojson_response.json()["features"]) == 1
    assert geojson_response.json()["features"][0]["properties"]["raw_id"] == "raw_demo_20260521_0003"
    assert search_response.status_code == 200
    search_events = search_response.json()
    assert len(search_events) == 1
    assert search_events[0]["provenance"]["raw_id"] == "raw_demo_20260521_0003"


def test_duck_public_points_only_return_published_items(monkeypatch) -> None:
    use_test_duck_points_path(monkeypatch)
    duck_point_store.write_duck_points([
        build_duck_point("duck_public", "published"),
        build_duck_point("duck_draft", "draft"),
    ])

    response = client.get("/v1/duck/points")

    assert response.status_code == 200
    points = response.json()
    assert [point["point_id"] for point in points] == ["duck_public"]
    assert points[0]["news"][0]["summary"] == "Public summary"


def test_duck_admin_requires_token(monkeypatch) -> None:
    use_test_duck_points_path(monkeypatch)
    duck_point_store.write_duck_points([build_duck_point("duck_public", "published")])

    response = client.get("/v1/duck/admin/points")
    authorized_response = client.get("/v1/duck/admin/points", headers=DUCK_ADMIN_HEADERS)

    assert response.status_code == 401
    assert authorized_response.status_code == 200
    assert len(authorized_response.json()) == 1


def test_duck_admin_can_create_edit_news_and_save_dragged_position(monkeypatch) -> None:
    use_test_duck_points_path(monkeypatch)
    duck_point_store.write_duck_points([])

    create_response = client.post(
        "/v1/duck/admin/points",
        headers=DUCK_ADMIN_HEADERS,
        json={
            "title": "New verified sighting",
            "description": "A field team verified a cluster of ducks.",
            "latitude": 30.7,
            "longitude": 114.4,
            "status": "verified",
            "visibility": "published",
            "event_time": "2026-06-01T09:00:00Z",
            "location_text": "Wuhan riverbank",
            "point_type": "duck_sighting",
            "news": [
                {
                    "source_name": "Local desk",
                    "url": "https://example.com/duck",
                    "published_at": "2026-06-01T10:00:00Z",
                    "summary": "Initial field confirmation.",
                }
            ],
        },
    )

    assert create_response.status_code == 201
    point_id = create_response.json()["point_id"]

    edit_response = client.patch(
        f"/v1/duck/admin/points/{point_id}",
        headers=DUCK_ADMIN_HEADERS,
        json={
            "news": [
                {
                    "news_id": create_response.json()["news"][0]["news_id"],
                    "source_name": "Local desk",
                    "url": "https://example.com/duck-updated",
                    "published_at": "2026-06-01T11:00:00Z",
                    "summary": "Updated field confirmation.",
                },
                {
                    "source_name": "Second source",
                    "url": "https://example.com/duck-second",
                    "published_at": "2026-06-01T11:30:00Z",
                    "summary": "Second confirmation source.",
                },
            ]
        },
    )
    position_response = client.patch(
        f"/v1/duck/admin/points/{point_id}/position",
        headers=DUCK_ADMIN_HEADERS,
        json={"latitude": 30.7123, "longitude": 114.4567},
    )
    events_response = client.get("/v1/duck/events")

    assert edit_response.status_code == 200
    assert len(edit_response.json()["news"]) == 2
    assert edit_response.json()["news"][0]["summary"] == "Updated field confirmation."
    assert position_response.status_code == 200
    assert position_response.json()["latitude"] == 30.7123
    duck_event = next(event for event in events_response.json() if event["event_id"] == point_id)
    assert duck_event["geometry"]["coordinates"] == [114.4567, 30.7123]


def test_market_match_returns_relevant_events() -> None:
    response = client.post(
        "/v1/markets/match_events",
        json={
            "platform": "polymarket",
            "market_question": "Will the Red Sea shipping crisis worsen this month?",
            "time_window_hours": 72,
            "min_relevance_score": 0.5,
        },
    )

    assert response.status_code == 200
    matched_events = response.json()["matched_events"]
    assert matched_events
    assert matched_events[0]["relevance_score"] >= 0.5


def test_market_match_can_use_accepted_candidate_events() -> None:
    response = client.post(
        "/v1/markets/match_events",
        json={
            "platform": "polymarket",
            "market_question": "Will oil and energy infrastructure disruption affect LNG supply?",
            "time_window_hours": 72,
            "min_relevance_score": 0.5,
        },
    )

    assert response.status_code == 200
    matched_events = response.json()["matched_events"]
    assert any(event["event_id"].startswith("evt_candidate_") for event in matched_events)


def test_polymarket_url_parser_extracts_event_slug() -> None:
    from app.services.polymarket import parse_polymarket_url

    target = parse_polymarket_url("https://polymarket.com/event/fed-decision-in-october")

    assert target.event_slug == "fed-decision-in-october"
    assert target.market_slug is None


def test_polymarket_analysis_builds_report_from_gamma_payload() -> None:
    from app.services.polymarket import build_polymarket_market_analysis

    def fake_fetch_json(path: str):
        assert path == "/events/slug/red-sea-shipping-crisis"
        return {
            "id": "event-1",
            "slug": "red-sea-shipping-crisis",
            "title": "Red Sea shipping crisis",
            "description": "Research market for Red Sea shipping disruption.",
            "category": "Maritime",
            "endDate": "2026-06-30T00:00:00Z",
            "markets": [
                {
                    "id": "market-1",
                    "conditionId": "0xabc",
                    "slug": "will-red-sea-shipping-crisis-worsen",
                    "question": "Will the Red Sea shipping crisis worsen this month?",
                    "description": "Resolves yes if Red Sea commercial shipping disruption materially worsens.",
                    "category": "Maritime",
                    "endDateIso": "2026-06-30T00:00:00Z",
                    "active": True,
                    "closed": False,
                    "volumeNum": 125000,
                    "liquidityNum": 48000,
                    "outcomes": '["Yes","No"]',
                    "outcomePrices": '["0.41","0.59"]',
                }
            ],
        }

    report = build_polymarket_market_analysis(
        polymarket_url="https://polymarket.com/event/red-sea-shipping-crisis",
        events=load_events(),
        fetch_json=fake_fetch_json,
    )

    assert report.market.yes_probability == 0.41
    assert report.evidence
    assert report.evidence[0].event_id == "evt_demo_20260521_0001"
    assert report.result.estimated_probability is not None
    assert report.matched_event_ids[0] == report.evidence[0].event_id


def test_polymarket_analysis_evidence_carries_candidate_provenance() -> None:
    from app.services.polymarket import build_polymarket_market_analysis

    def fake_fetch_json(path: str):
        assert path == "/events/slug/lng-supply-disruption"
        return {
            "id": "event-lng",
            "slug": "lng-supply-disruption",
            "title": "LNG supply disruption",
            "description": "Research market for energy infrastructure disruption affecting LNG supply.",
            "category": "Energy",
            "endDate": "2026-06-30T00:00:00Z",
            "markets": [
                {
                    "id": "market-lng",
                    "conditionId": "0xlng",
                    "slug": "will-lng-supply-be-disrupted",
                    "question": "Will oil and energy infrastructure disruption affect LNG supply?",
                    "description": "Resolves yes if LNG exports face material disruption.",
                    "category": "Energy",
                    "endDateIso": "2026-06-30T00:00:00Z",
                    "active": True,
                    "closed": False,
                    "outcomes": '["Yes","No"]',
                    "outcomePrices": '["0.36","0.64"]',
                }
            ],
        }

    report = build_polymarket_market_analysis(
        polymarket_url="https://polymarket.com/event/lng-supply-disruption",
        events=load_events(),
        fetch_json=fake_fetch_json,
    )

    candidate_evidence = next(
        item
        for item in report.evidence
        if item.event_id.startswith("evt_candidate_")
    )

    assert candidate_evidence.provenance is not None
    assert candidate_evidence.provenance.raw_id == "raw_demo_20260521_0003"
    assert candidate_evidence.provenance.candidate_status == "accepted"
    assert candidate_evidence.provenance.decision_reason


def test_polymarket_analysis_endpoint_rejects_non_polymarket_url() -> None:
    response = client.post(
        "/v1/markets/analyze_polymarket_link",
        json={"polymarket_url": "https://example.com/event/red-sea-shipping-crisis"},
    )

    assert response.status_code == 422


def test_research_job_endpoint_runs_mock_research() -> None:
    response = client.post(
        "/v1/research/jobs",
        json={
            "query": "Will the Red Sea shipping crisis worsen this month?",
            "provider": "mock",
            "max_evidence_items": 3,
        },
    )

    assert response.status_code == 201
    job = response.json()
    assert job["job_id"].startswith("research_")
    assert job["status"] == "completed"
    assert job["result"]["provider"] == "mock"
    assert job["result"]["evidence"]
    assert len(job["result"]["evidence"]) <= 3
    assert job["result"]["citations"]
    assert job["result"]["limitations"]

    detail_response = client.get(f"/v1/research/jobs/{job['job_id']}")

    assert detail_response.status_code == 200
    assert detail_response.json()["job_id"] == job["job_id"]


def test_research_job_and_report_evidence_carry_candidate_provenance() -> None:
    response = client.post(
        "/v1/research/jobs",
        json={
            "market_question": "Will oil and energy infrastructure disruption affect LNG supply?",
            "provider": "mock",
            "max_evidence_items": 5,
        },
    )

    assert response.status_code == 201
    job = response.json()
    candidate_evidence = next(
        item
        for item in job["result"]["evidence"]
        if item["event_id"].startswith("evt_candidate_")
    )

    assert candidate_evidence["provenance"]["raw_id"] == "raw_demo_20260521_0003"
    assert candidate_evidence["provenance"]["candidate_status"] == "accepted"

    report_response = client.get(f"/v1/research/jobs/{job['job_id']}/report")

    assert report_response.status_code == 200
    report = report_response.json()
    candidate_row = next(
        item
        for item in report["evidence"]
        if item["event_id"] == candidate_evidence["event_id"]
    )
    assert candidate_row["provenance"]["raw_id"] == "raw_demo_20260521_0003"
    assert candidate_row["provenance"]["candidate_status"] == "accepted"
    assert "event provenance" in " ".join(report["audit_notes"])
    assert "raw_demo_20260521_0003" in report["markdown"]


def test_research_jobs_index_returns_created_jobs() -> None:
    create_response = client.post(
        "/v1/research/jobs",
        json={
            "market_question": "Will Red Sea shipping delays increase this month?",
            "provider": "mock",
            "max_evidence_items": 2,
        },
    )
    job_id = create_response.json()["job_id"]

    response = client.get("/v1/research/jobs", params={"limit": 5})

    assert response.status_code == 200
    assert any(item["job_id"] == job_id for item in response.json())


def test_research_job_report_returns_structured_brief() -> None:
    create_response = client.post(
        "/v1/research/jobs",
        json={
            "query": "Will the Red Sea shipping crisis worsen this month?",
            "provider": "mock",
            "max_evidence_items": 2,
        },
    )
    job_id = create_response.json()["job_id"]

    response = client.get(f"/v1/research/jobs/{job_id}/report")

    assert response.status_code == 200
    report = response.json()
    assert report["report_id"] == f"report_{job_id}"
    assert report["provider"] == "mock"
    assert report["verdict_label"] == "Evidence leans YES"
    assert report["metrics"]
    assert report["key_findings"]
    assert report["evidence"]
    assert report["evidence"][0]["source_urls"]
    assert "API keys are never included" in " ".join(report["audit_notes"])
    assert report["markdown"].startswith("# Research Brief:")


def test_research_job_report_markdown_returns_plain_text() -> None:
    create_response = client.post(
        "/v1/research/jobs",
        json={
            "market_question": "Will Red Sea shipping delays increase this month?",
            "provider": "mock",
            "max_evidence_items": 2,
        },
    )
    job_id = create_response.json()["job_id"]

    response = client.get(f"/v1/research/jobs/{job_id}/report.md")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert "# Research Brief:" in response.text
    assert "## Evidence" in response.text


def test_research_job_report_can_be_saved_and_reopened(monkeypatch) -> None:
    from pathlib import Path

    from app.services import research_reports as report_service

    research_reports_path = Path(__file__).resolve().parents[1] / ".tmp_research_reports.json"
    research_reports_path.unlink(missing_ok=True)
    monkeypatch.setattr(report_service, "RESEARCH_REPORTS_PATH", research_reports_path)
    report_service.reset_research_report_store()

    try:
        create_response = client.post(
            "/v1/research/jobs",
            json={
                "query": "Will the Red Sea shipping crisis worsen this month?",
                "provider": "mock",
                "max_evidence_items": 2,
            },
        )
        job_id = create_response.json()["job_id"]

        save_response = client.post(f"/v1/research/jobs/{job_id}/report/save")

        assert save_response.status_code == 201
        saved_report = save_response.json()
        assert saved_report["report_id"] == f"report_{job_id}"
        assert saved_report["saved_at"]
        assert research_reports_path.exists()

        list_response = client.get("/v1/research/reports", params={"limit": 5})
        assert list_response.status_code == 200
        assert list_response.json()[0]["report_id"] == saved_report["report_id"]
        assert list_response.json()[0]["evidence_count"] == len(saved_report["evidence"])
        assert list_response.json()[0]["review_status"] == "draft"

        review_response = client.patch(
            f"/v1/research/reports/{saved_report['report_id']}/review",
            json={
                "review_status": "ready",
                "review_note": "Looks usable for demo review.",
            },
        )

        assert review_response.status_code == 200
        reviewed_report = review_response.json()
        assert reviewed_report["review_status"] == "ready"
        assert reviewed_report["review_note"] == "Looks usable for demo review."
        assert reviewed_report["reviewed_at"]

        detail_response = client.get(f"/v1/research/reports/{saved_report['report_id']}")
        markdown_response = client.get(f"/v1/research/reports/{saved_report['report_id']}.md")
        reviewed_list_response = client.get("/v1/research/reports", params={"limit": 5})

        assert detail_response.status_code == 200
        assert detail_response.json()["job_id"] == job_id
        assert detail_response.json()["review_status"] == "ready"
        assert reviewed_list_response.json()[0]["review_status"] == "ready"
        ready_filter_response = client.get(
            "/v1/research/reports",
            params={"review_status": "ready", "provider": "mock", "query": "Red Sea"},
        )
        archived_filter_response = client.get(
            "/v1/research/reports",
            params={"review_status": "archived"},
        )
        assert ready_filter_response.status_code == 200
        assert ready_filter_response.json()[0]["report_id"] == saved_report["report_id"]
        assert archived_filter_response.status_code == 200
        assert archived_filter_response.json() == []
        assert markdown_response.status_code == 200
        assert saved_report["title"] in markdown_response.text
    finally:
        research_reports_path.unlink(missing_ok=True)
        report_service.reset_research_report_store()


def test_research_job_report_rejects_failed_job(monkeypatch) -> None:
    from pathlib import Path

    from app.services import research_agent as research_service

    research_jobs_path = Path(__file__).resolve().parents[1] / ".tmp_failed_research_jobs.json"
    research_jobs_path.unlink(missing_ok=True)
    monkeypatch.setattr(research_service, "RESEARCH_JOBS_PATH", research_jobs_path)
    research_service.reset_research_job_store()

    try:
        job = ResearchJob(
            job_id="research_failed_report",
            status="failed",
            request=ResearchJobRequest(query="Will Red Sea shipping risk rise?", provider="mock"),
            error="Synthetic failure for report test",
            created_at="2026-05-26T00:00:00Z",
            updated_at="2026-05-26T00:00:00Z",
            completed_at="2026-05-26T00:00:00Z",
        )
        research_service._upsert_research_job(job)

        response = client.get("/v1/research/jobs/research_failed_report/report")

        assert response.status_code == 409
        assert "completed" in response.json()["detail"]
    finally:
        research_jobs_path.unlink(missing_ok=True)
        research_service.reset_research_job_store()


def test_research_jobs_persist_to_local_json(monkeypatch) -> None:
    from pathlib import Path

    from app.services import research_agent as research_service

    research_jobs_path = Path(__file__).resolve().parents[1] / ".tmp_research_jobs.json"
    research_jobs_path.unlink(missing_ok=True)
    monkeypatch.setattr(research_service, "RESEARCH_JOBS_PATH", research_jobs_path)
    research_service.reset_research_job_store()

    try:
        create_response = client.post(
            "/v1/research/jobs",
            json={
                "query": "Will the Red Sea shipping crisis worsen this month?",
                "provider": "mock",
                "max_evidence_items": 2,
            },
        )

        assert create_response.status_code == 201
        job_id = create_response.json()["job_id"]
        assert research_jobs_path.exists()

        research_service.reset_research_job_store()
        detail_response = client.get(f"/v1/research/jobs/{job_id}")

        assert detail_response.status_code == 200
        assert detail_response.json()["job_id"] == job_id
        assert detail_response.json()["status"] == "completed"
    finally:
        research_jobs_path.unlink(missing_ok=True)
        research_service.reset_research_job_store()


def test_research_provider_preflight_reports_mock_ready(monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    response = client.get("/v1/research/providers/mock/preflight")

    assert response.status_code == 200
    payload = response.json()
    assert payload["provider"] == "mock"
    assert payload["ready"] is True
    assert payload["status"] == "ready"
    assert payload["api_key_configured"] is False


def test_audit_action_log_endpoint_persists_entries(monkeypatch) -> None:
    from pathlib import Path

    from app.services import audit_actions as audit_service

    audit_log_path = Path(__file__).resolve().parents[1] / ".tmp_audit_action_logs.json"
    audit_log_path.unlink(missing_ok=True)
    monkeypatch.setattr(audit_service, "AUDIT_ACTION_LOG_PATH", audit_log_path)

    try:
        create_response = client.post(
            "/v1/audit/actions",
            json={
                "raw_id": "raw_demo_20260521_0003",
                "action": "research",
                "recommendation_label": "Run research",
                "status": "completed",
                "result_message": "Created mock research job",
                "event_id": "evt_candidate_demo",
                "research_job_id": "research_test",
            },
        )

        assert create_response.status_code == 201
        created = create_response.json()
        assert created["action_id"].startswith("audit_action_")
        assert created["raw_id"] == "raw_demo_20260521_0003"
        assert created["action"] == "research"
        assert created["status"] == "completed"
        assert audit_log_path.exists()

        failed_response = client.post(
            "/v1/audit/actions",
            json={
                "raw_id": "raw_demo_20260521_0001",
                "action": "refresh",
                "recommendation_label": "Refresh source",
                "status": "failed",
                "error": "Synthetic refresh failure",
            },
        )
        assert failed_response.status_code == 201

        list_response = client.get("/v1/audit/actions", params={"limit": 5})

        assert list_response.status_code == 200
        logs = list_response.json()
        assert {item["action"] for item in logs} == {"research", "refresh"}

        filtered_response = client.get(
            "/v1/audit/actions",
            params={"action": "research", "status": "completed", "raw_id": "0003"},
        )

        assert filtered_response.status_code == 200
        filtered_logs = filtered_response.json()
        assert len(filtered_logs) == 1
        assert filtered_logs[0]["action_id"] == created["action_id"]
        assert filtered_logs[0]["research_job_id"] == "research_test"

        summary_response = client.get("/v1/audit/actions/summary")
        filtered_summary_response = client.get(
            "/v1/audit/actions/summary",
            params={"action": "research", "status": "completed", "raw_id": "0003"},
        )

        assert summary_response.status_code == 200
        summary = summary_response.json()
        assert summary["total_count"] == 2
        assert summary["completed_count"] == 1
        assert summary["failed_count"] == 1
        assert summary["raw_source_count"] == 2
        assert summary["action_counts"]["research"] == 1
        assert summary["action_counts"]["refresh"] == 1
        assert summary["status_counts"]["completed"] == 1
        assert summary["status_counts"]["failed"] == 1
        assert summary["latest_action_at"]

        assert filtered_summary_response.status_code == 200
        filtered_summary = filtered_summary_response.json()
        assert filtered_summary["total_count"] == 1
        assert filtered_summary["completed_count"] == 1
        assert filtered_summary["failed_count"] == 0
        assert filtered_summary["raw_source_count"] == 1
        assert filtered_summary["action_counts"]["research"] == 1
        assert filtered_summary["action_counts"]["refresh"] == 0
    finally:
        audit_log_path.unlink(missing_ok=True)


def test_research_provider_preflight_reports_openai_disabled(monkeypatch) -> None:
    monkeypatch.setenv("GEO_LIVE_LLM_ENABLED", "false")
    monkeypatch.setenv("OPENAI_API_KEY", "")

    response = client.get("/v1/research/providers/openai/preflight")

    assert response.status_code == 200
    payload = response.json()
    assert payload["provider"] == "openai"
    assert payload["ready"] is False
    assert payload["status"] == "disabled"
    assert payload["api_key_configured"] is False
    assert "backend/.env" in payload["message"]


def test_research_provider_preflight_reports_missing_openai_key(monkeypatch) -> None:
    monkeypatch.setenv("GEO_LIVE_LLM_ENABLED", "true")
    monkeypatch.setenv("OPENAI_API_KEY", "")

    response = client.get("/v1/research/providers/openai/preflight")

    assert response.status_code == 200
    payload = response.json()
    assert payload["ready"] is False
    assert payload["status"] == "missing_api_key"
    assert payload["live_llm_enabled"] is True
    assert "OPENAI_API_KEY" in payload["message"]


def test_research_job_requires_input() -> None:
    response = client.post("/v1/research/jobs", json={"provider": "mock"})

    assert response.status_code == 422


def test_research_job_rejects_openai_when_live_research_disabled(monkeypatch) -> None:
    monkeypatch.setenv("GEO_LIVE_LLM_ENABLED", "false")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    response = client.post(
        "/v1/research/jobs",
        json={
            "query": "Will Red Sea shipping risk rise?",
            "provider": "openai",
        },
    )

    assert response.status_code == 400
    assert "disabled" in response.json()["detail"]


def test_research_job_rejects_openai_without_api_key(monkeypatch) -> None:
    monkeypatch.setenv("GEO_LIVE_LLM_ENABLED", "true")
    monkeypatch.setenv("OPENAI_API_KEY", "")

    response = client.post(
        "/v1/research/jobs",
        json={
            "query": "Will Red Sea shipping risk rise?",
            "provider": "openai",
        },
    )

    assert response.status_code == 400
    assert "OPENAI_API_KEY" in response.json()["detail"]


def test_research_job_rejects_unimplemented_gemini_provider() -> None:
    response = client.post(
        "/v1/research/jobs",
        json={
            "query": "Will Red Sea shipping risk rise?",
            "provider": "gemini",
        },
    )

    assert response.status_code == 400
    assert "not implemented" in response.json()["detail"]


def test_openai_research_job_normalizes_mocked_responses_payload(monkeypatch) -> None:
    import json

    from app.services import llm as llm_service

    cited_url = "https://example.com/red-sea-security-update"

    def fake_post_openai_responses(payload, settings, timeout_seconds=45):
        assert settings.openai_model == "gpt-5-mini"
        assert payload["model"] == "gpt-5-mini"
        assert payload["tools"] == [{"type": "web_search", "search_context_size": "low"}]
        assert payload["text"]["format"]["type"] == "json_schema"
        return {
            "output": [
                {
                    "type": "web_search_call",
                    "id": "ws_1",
                    "status": "completed",
                },
                {
                    "type": "message",
                    "content": [
                        {
                            "type": "output_text",
                            "text": json.dumps(
                                {
                                    "summary": "Live cited evidence points to elevated Red Sea shipping risk.",
                                    "confidence": 0.74,
                                    "signal_direction": "toward_yes",
                                    "findings": [
                                        {
                                            "title": "Security pressure remains elevated",
                                            "conclusion": "Recent cited reporting supports continued disruption risk.",
                                            "confidence": 0.74,
                                            "signal_direction": "toward_yes",
                                            "evidence_ids": ["evidence_live_1"],
                                        }
                                    ],
                                    "evidence": [
                                        {
                                            "evidence_id": "evidence_live_1",
                                            "claim": "Red Sea shipping risk remains elevated.",
                                            "summary": "A cited source reports continued maritime security concerns.",
                                            "event_time": "2026-05-25T00:00:00Z",
                                            "location_text": "Red Sea",
                                            "relevance_score": 0.88,
                                            "confidence": 0.74,
                                            "signal_direction": "toward_yes",
                                            "source_urls": [cited_url],
                                        }
                                    ],
                                    "limitations": ["Single mocked source for test coverage."],
                                }
                            ),
                            "annotations": [
                                {
                                    "type": "url_citation",
                                    "url": cited_url,
                                    "title": "Red Sea security update",
                                }
                            ],
                        }
                    ],
                },
            ]
        }

    monkeypatch.setenv("GEO_LIVE_LLM_ENABLED", "true")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("GEO_OPENAI_MODEL", "gpt-5-mini")
    monkeypatch.setattr(llm_service, "post_openai_responses", fake_post_openai_responses)

    response = client.post(
        "/v1/research/jobs",
        json={
            "query": "Will the Red Sea shipping crisis worsen this month?",
            "provider": "openai",
            "max_evidence_items": 2,
        },
    )

    assert response.status_code == 201
    job = response.json()
    assert job["status"] == "completed"
    assert job["result"]["provider"] == "openai"
    assert job["result"]["citations"][0]["url"] == cited_url
    assert job["result"]["evidence"][0]["citation_ids"] == ["cite_openai_1"]


def test_missing_research_job_returns_404() -> None:
    response = client.get("/v1/research/jobs/research_missing")

    assert response.status_code == 404


def test_timeline_schema_can_represent_object_observation() -> None:
    geo_object = GeoObject(
        object_id="obj_demo_red_sea_corridor",
        label="Red Sea shipping corridor",
        object_type="corridor",
        aliases=["red_sea_corridor"],
        first_seen_at="2026-05-21T08:30:00Z",
        last_seen_at="2026-05-21T08:30:00Z",
    )
    observation = ObjectObservation(
        observation_id="obs_demo_0001",
        object_id=geo_object.object_id,
        event_id="evt_demo_20260521_0001",
        observed_at="2026-05-21T08:30:00Z",
        state="shipping risk elevated near corridor",
        location_text="near Bab el-Mandeb",
        geometry=Geometry(type="Point", coordinates=[43.3386, 12.6235]),
        location_confidence=0.73,
        observation_confidence=0.82,
        evidence_text="A vessel reported a nearby explosion and continued under its own power.",
        source_ids=["https://example.com/demo/red-sea-001"],
    )
    bundle = TimelineBundle(objects=[geo_object], observations=[observation])

    assert bundle.objects[0].object_id == observation.object_id
    assert bundle.observations[0].event_id == "evt_demo_20260521_0001"


def test_sample_objects_and_observations_cover_seed_events() -> None:
    events = load_seed_events()
    objects = load_objects()
    observations = load_observations()
    observed_event_ids = {observation.event_id for observation in observations}
    object_ids = {geo_object.object_id for geo_object in objects}

    assert len(objects) == 40
    assert len(observations) == 78
    assert {event.event_id for event in events} <= observed_event_ids
    assert all(observation.object_id in object_ids for observation in observations)
    assert all(observation.evidence_text for observation in observations)


def test_timeline_bundle_attaches_object_and_observation_links() -> None:
    bundle = build_timeline_bundle()

    assert len(bundle.events) == 31
    assert len(bundle.objects) == 41
    assert len(bundle.observations) == 79
    assert len(bundle.raw_sources) == 1
    assert bundle.start_time == "2026-05-19T08:25:00Z"
    assert bundle.end_time == "2026-05-21T10:55:00Z"
    assert all(event.object_ids for event in bundle.events)
    assert all(event.observation_ids for event in bundle.events)


def test_objects_endpoint_returns_sample_objects() -> None:
    response = client.get("/v1/objects")

    assert response.status_code == 200
    objects = response.json()
    assert len(objects) == 40
    assert objects[0]["object_id"].startswith("obj_demo_")


def test_objects_endpoint_filters_by_type_and_query() -> None:
    response = client.get("/v1/objects", params={"object_type": "corridor", "query": "red"})

    assert response.status_code == 200
    objects = response.json()
    assert objects
    assert all(item["object_type"] == "corridor" for item in objects)
    assert any("Red Sea" in item["label"] for item in objects)


def test_object_detail_and_observations_round_trip() -> None:
    objects = client.get("/v1/objects").json()
    object_id = objects[0]["object_id"]

    detail_response = client.get(f"/v1/objects/{object_id}")
    observations_response = client.get(f"/v1/objects/{object_id}/observations")

    assert detail_response.status_code == 200
    assert detail_response.json()["object_id"] == object_id
    assert observations_response.status_code == 200
    assert observations_response.json()
    assert all(item["object_id"] == object_id for item in observations_response.json())


def test_missing_object_returns_404() -> None:
    response = client.get("/v1/objects/obj_demo_missing")

    assert response.status_code == 404


def test_timeline_endpoint_returns_events_objects_and_observations() -> None:
    response = client.get("/v1/timeline")

    assert response.status_code == 200
    payload = response.json()
    assert payload["start_time"] == "2026-05-19T08:25:00Z"
    assert payload["end_time"] == "2026-05-21T10:55:00Z"
    assert len(payload["events"]) == 31
    assert len(payload["objects"]) == 41
    assert len(payload["observations"]) == 79
    assert payload["raw_sources"][0]["raw_id"] == "raw_demo_20260521_0003"
    assert payload["events"][0]["object_ids"]
    assert payload["events"][0]["observation_ids"]


def test_timeline_endpoint_filters_by_time_range() -> None:
    response = client.get(
        "/v1/timeline",
        params={
            "start_time": "2026-05-21T00:00:00Z",
            "end_time": "2026-05-21T08:30:00Z",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["events"]
    assert payload["observations"]
    assert all(
        "2026-05-21T00:00:00Z" <= observation["observed_at"] <= "2026-05-21T08:30:00Z"
        for observation in payload["observations"]
    )


def test_raw_sources_load_and_extract_to_candidates() -> None:
    raw_sources = load_raw_sources()
    candidates = list_extraction_candidates()

    assert len(raw_sources) >= 3
    assert len(candidates) >= 3
    assert {"raw_demo_20260521_0001", "raw_demo_20260521_0002", "raw_demo_20260521_0003"} <= {
        source.raw_id for source in raw_sources
    }
    assert all(candidate.raw_source.raw_id for candidate in candidates)
    assert all(candidate.event.object_ids for candidate in candidates)
    assert all(candidate.event.observation_ids for candidate in candidates)
    assert all(candidate.human_review_required for candidate in candidates)


def test_extraction_candidate_preserves_event_object_observation_links() -> None:
    candidate = list_extraction_candidates()[0]
    object_ids = {geo_object.object_id for geo_object in candidate.objects}
    observation_ids = {observation.observation_id for observation in candidate.observations}

    assert set(candidate.event.object_ids) == object_ids
    assert set(candidate.event.observation_ids) == observation_ids
    assert {observation.event_id for observation in candidate.observations} == {candidate.event.event_id}
    assert all(candidate.raw_source.raw_id in observation.source_ids for observation in candidate.observations)


def test_raw_sources_endpoint_returns_reviewable_items() -> None:
    response = client.get("/v1/sources/raw")

    assert response.status_code == 200
    sources = response.json()
    assert len(sources) >= 3
    assert any(source["raw_id"].startswith("raw_demo_") for source in sources)


def test_public_clue_submission_endpoint_persists_runtime_source(monkeypatch) -> None:
    from pathlib import Path

    from app.services import sources as source_service

    submission_path = Path(__file__).resolve().parents[1] / ".tmp_public_submissions.json"
    submission_path.unlink(missing_ok=True)
    monkeypatch.setattr(source_service, "PUBLIC_SUBMISSIONS_PATH", submission_path)
    source_service.load_raw_sources.cache_clear()

    try:
        response = client.post(
            "/v1/sources/submit",
            json={
                "title": "江边发现一群浅色麻鸭",
                "description": "傍晚在岸边回水湾看到十几只浅色鸭子，靠近芦苇荡活动。",
                "location_text": "武汉长江新区岸边回水湾",
                "found_at": "2026-05-30T10:15:00Z",
                "image_url": "https://example.com/duck-clue.jpg",
                "contact": "test-wechat",
            },
        )

        assert response.status_code == 201
        payload = response.json()
        assert payload["status"] == "stored"
        assert payload["raw_id"].startswith("raw_public_")
        assert submission_path.exists()

        raw_sources_response = client.get("/v1/sources/raw")
        assert raw_sources_response.status_code == 200
        created_source = next(item for item in raw_sources_response.json() if item["raw_id"] == payload["raw_id"])
        assert created_source["source_name"] == "公众线索提交"
        assert created_source["source_type"] == "social"
        assert created_source["raw_metadata"]["submission_channel"] == "public_form"
        assert created_source["raw_metadata"]["review_status"] == "pending_review"
    finally:
        submission_path.unlink(missing_ok=True)
        source_service.load_raw_sources.cache_clear()


def test_duck_admin_submission_review_requires_auth_and_updates_status(monkeypatch) -> None:
    from pathlib import Path

    from app.schemas import PublicClueSubmissionRequest
    from app.services import sources as source_service

    submission_path = Path(__file__).resolve().parents[1] / ".tmp_duck_admin_submissions.json"
    submission_path.unlink(missing_ok=True)
    monkeypatch.setattr(source_service, "PUBLIC_SUBMISSIONS_PATH", submission_path)
    source_service.load_raw_sources.cache_clear()

    try:
        submitted_source = source_service.submit_public_clue(
            PublicClueSubmissionRequest(
                title="后台审核测试线索",
                description="傍晚在岸边回水湾看到十几只浅色鸭子，靠近芦苇荡活动。",
                location_text="武汉长江新区岸边回水湾",
                found_at="2026-05-30T10:15:00Z",
                image_url="https://example.com/duck-clue.jpg",
                contact="test-wechat",
            )
        )

        no_auth_response = client.get("/v1/duck/admin/submissions")
        assert no_auth_response.status_code == 401

        response = client.get(
            "/v1/duck/admin/submissions",
            headers={"Authorization": "Bearer duck-search-admin"},
        )
        assert response.status_code == 200
        submissions = response.json()
        assert submissions[0]["raw_id"] == submitted_source.raw_id
        assert submissions[0]["raw_metadata"]["review_status"] == "pending_review"

        update_response = client.patch(
            f"/v1/duck/admin/submissions/{submitted_source.raw_id}",
            headers={"Authorization": "Bearer duck-search-admin"},
            json={
                "review_status": "converted",
                "review_note": "已转成点位草稿",
                "related_point_id": "duck_test_point",
            },
        )
        assert update_response.status_code == 200
        updated_submission = update_response.json()
        assert updated_submission["raw_metadata"]["review_status"] == "converted"
        assert updated_submission["raw_metadata"]["review_note"] == "已转成点位草稿"
        assert updated_submission["raw_metadata"]["related_point_id"] == "duck_test_point"
    finally:
        submission_path.unlink(missing_ok=True)
        source_service.load_raw_sources.cache_clear()


def test_extraction_candidates_endpoint_returns_candidate_bundle() -> None:
    response = client.get("/v1/sources/candidates")

    assert response.status_code == 200
    candidates = response.json()
    assert len(candidates) >= 3
    assert candidates[0]["event"]["event_id"].startswith("evt_candidate_")
    assert candidates[0]["observations"][0]["source_ids"] == [candidates[0]["raw_source"]["raw_id"]]


def test_source_extract_endpoint_accepts_single_raw_source() -> None:
    raw_source = RawSourceItem(
        raw_id="raw_test_single_source",
        source_name="Test Source",
        source_type="shipping",
        url="https://example.com/test/single",
        title="Djibouti Port reports fresh terminal congestion",
        body="Djibouti Port reported berth delay and container terminal congestion at 09:15 UTC.",
        published_at="2026-05-22T09:15:00Z",
        crawled_at="2026-05-22T09:25:00Z",
    )

    response = client.post("/v1/sources/extract", json=raw_source.model_dump(mode="json"))

    assert response.status_code == 200
    candidate = response.json()
    assert candidate["event"]["event_type"] == "shipping_disruption"
    assert candidate["event"]["location_text"] == "Djibouti Port"
    assert candidate["human_review_required"] is True


def test_candidate_queue_exposes_lightweight_statuses() -> None:
    queue = list_candidate_queue()
    statuses = {item.raw_id: item.status for item in queue}

    assert statuses["raw_demo_20260521_0001"] == "candidate"
    assert statuses["raw_demo_20260521_0002"] == "rejected"
    assert statuses["raw_demo_20260521_0003"] == "accepted"


def test_candidate_queue_endpoint_returns_status_and_candidate() -> None:
    response = client.get("/v1/sources/candidates/queue")

    assert response.status_code == 200
    queue = response.json()
    assert len(queue) >= 3
    assert {"candidate", "accepted", "rejected"} <= {item["status"] for item in queue}
    assert all(item["candidate"]["event"]["event_id"].startswith("evt_candidate_") for item in queue)
    assert all(item["freshness_status"] in {"new", "updated", "seen", "unknown"} for item in queue)


def test_candidate_cluster_groups_related_sources() -> None:
    raw_sources = [
        RawSourceItem(
            raw_id="raw_test_cluster_a",
            source_name="Test Port Bulletin",
            source_type="shipping",
            url="https://example.com/test/cluster-a",
            title="Djibouti Port reports fresh terminal congestion",
            body="Djibouti Port reported container terminal congestion at 09:15 UTC.",
            published_at="2026-05-22T09:15:00Z",
            crawled_at="2026-05-22T09:25:00Z",
        ),
        RawSourceItem(
            raw_id="raw_test_cluster_b",
            source_name="Test Logistics Wire",
            source_type="shipping",
            url="https://example.com/test/cluster-b",
            title="Djibouti Port berth delay worsens",
            body="Operators said Djibouti Port berth delay and congestion continued at 10:00 UTC.",
            published_at="2026-05-22T10:00:00Z",
            crawled_at="2026-05-22T10:12:00Z",
        ),
    ]
    candidates = [extract_candidate_from_source(raw_source) for raw_source in raw_sources]
    assert all(candidate is not None for candidate in candidates)
    queue_items = [
        CandidateQueueItem(
            raw_id=candidate.raw_source.raw_id,
            status="candidate",
            freshness_status="new",
            candidate=candidate,
        )
        for candidate in candidates
        if candidate is not None
    ]

    clusters = cluster_candidate_queue(queue_items)

    assert len(clusters) == 1
    assert clusters[0].candidate_count == 2
    assert clusters[0].event_type == "shipping_disruption"
    assert clusters[0].location_text == "Djibouti Port"
    assert clusters[0].raw_ids == ["raw_test_cluster_a", "raw_test_cluster_b"]
    assert clusters[0].status_counts == {"candidate": 2}
    assert clusters[0].freshness_counts == {"new": 2}


def test_candidate_clusters_endpoint_returns_evidence_groups() -> None:
    response = client.get("/v1/sources/candidates/clusters")

    assert response.status_code == 200
    clusters = response.json()
    assert clusters
    assert all(item["cluster_id"].startswith("cluster_") for item in clusters)
    assert all(item["candidate_count"] >= 1 for item in clusters)
    assert all(item["representative"]["candidate"]["event"]["event_id"].startswith("evt_candidate_") for item in clusters)


def test_accepted_candidate_enters_timeline() -> None:
    response = client.get("/v1/timeline")

    assert response.status_code == 200
    payload = response.json()
    event_ids = {event["event_id"] for event in payload["events"]}
    rejected_raw_id = "raw_demo_20260521_0002"
    accepted_raw_id = "raw_demo_20260521_0003"

    assert any(source["raw_id"] == accepted_raw_id for source in payload["raw_sources"])
    assert not any(source["raw_id"] == rejected_raw_id for source in payload["raw_sources"])
    assert any(event_id.startswith("evt_candidate_") for event_id in event_ids)
    promoted = next(event for event in payload["events"] if event["event_id"].startswith("evt_candidate_"))
    assert promoted["provenance"]["raw_id"] == accepted_raw_id
    assert promoted["provenance"]["decision_reason"]


def test_accepted_candidate_enters_event_api_surfaces() -> None:
    events_response = client.get("/v1/events")

    assert events_response.status_code == 200
    promoted = next(
        event
        for event in events_response.json()
        if event["event_id"].startswith("evt_candidate_")
    )

    detail_response = client.get(f"/v1/events/{promoted['event_id']}")
    geojson_response = client.get("/v1/events.geojson")

    assert promoted["title"] == "Explosion reported at Gulf Coast LNG facility"
    provenance = promoted["provenance"]
    assert provenance["provenance_type"] == "extracted_candidate"
    assert provenance["raw_id"] == "raw_demo_20260521_0003"
    assert provenance["source_name"] == "Demo Energy Infrastructure Wire"
    assert provenance["source_type"] == "news"
    assert provenance["source_url"] == "https://example.com/demo/raw/gulf-coast-lng"
    assert provenance["published_at"] == "2026-05-21T10:55:00Z"
    assert provenance["crawled_at"] == "2026-05-21T11:10:00Z"
    assert provenance["candidate_status"] == "accepted"
    assert provenance["decision_reason"] == "Demo acceptance: candidate is structured enough to prove timeline promotion."
    assert provenance["decided_at"] == "2026-05-23T00:00:00Z"
    assert provenance["extraction_confidence"] >= 0.75
    assert "Matched location 'Gulf Coast LNG facility' from raw text." in provenance["extraction_notes"]
    assert detail_response.status_code == 200
    assert detail_response.json()["event_id"] == promoted["event_id"]
    assert detail_response.json()["provenance"]["raw_id"] == "raw_demo_20260521_0003"
    assert geojson_response.status_code == 200
    assert any(
        feature["properties"]["event_id"] == promoted["event_id"]
        for feature in geojson_response.json()["features"]
    )


def test_candidate_decision_endpoint_updates_decision_file(monkeypatch) -> None:
    from pathlib import Path

    from app.services import sources as source_service

    decisions_path = Path(__file__).resolve().parents[1] / ".tmp_candidate_decisions.json"
    decisions_path.write_text("[]\n", encoding="utf-8")
    monkeypatch.setattr(source_service, "DECISIONS_PATH", decisions_path)
    load_candidate_decisions.cache_clear()

    try:
        response = client.post(
            "/v1/sources/candidates/raw_demo_20260521_0001/decision",
            json={
                "status": "accepted",
                "reason": "Enough for demo promotion",
                "decided_at": "2026-05-23T01:00:00Z",
            },
        )

        assert response.status_code == 200
        assert response.json()["status"] == "accepted"
        assert load_candidate_decisions()[0].raw_id == "raw_demo_20260521_0001"

        load_candidate_decisions.cache_clear()
    finally:
        decisions_path.unlink(missing_ok=True)
        load_candidate_decisions.cache_clear()


def test_source_registry_contains_gdacs_connector() -> None:
    registry = load_source_registry()

    assert registry
    assert registry[0].source_id == "src_gdacs_rss"
    assert registry[0].connector == "gdacs_rss"
    assert registry[0].source_type == "rss"
    assert registry[0].automation_status == "scheduled_ready"
    assert registry[0].reliability_tier == "medium"
    assert registry[0].human_review_required is True


def test_source_registry_endpoint_returns_connectors() -> None:
    response = client.get("/v1/sources/registry")

    assert response.status_code == 200
    registry = response.json()
    assert registry[0]["source_id"] == "src_gdacs_rss"
    assert registry[0]["automation_status"] == "scheduled_ready"
    assert registry[0]["reliability_tier"] == "medium"


def test_source_schedule_config_update_requires_explicit_scheduled_status(monkeypatch) -> None:
    import json
    from pathlib import Path

    from app.services import sources as source_service

    registry_path = Path(__file__).resolve().parents[1] / ".tmp_source_schedule_config_registry.json"
    registry_path.unlink(missing_ok=True)
    registry_path.write_text(
        json.dumps(
            [
                {
                    "source_id": "src_config_test",
                    "name": "Config Test Source",
                    "source_type": "rss",
                    "connector": "gdacs_rss",
                    "url": "https://example.com/rss.xml",
                    "enabled": True,
                    "update_frequency": "manual",
                    "automation_status": "scheduled_ready",
                }
            ],
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(source_service, "SOURCE_REGISTRY_PATH", registry_path)
    source_service.load_source_registry.cache_clear()

    try:
        updated = source_service.update_source_schedule_config(
            source_id="src_config_test",
            update_frequency="daily",
            automation_status="scheduled",
            automation_notes="Operator enabled daily schedule.",
        )

        assert updated.update_frequency == "daily"
        assert updated.automation_status == "scheduled"
        assert updated.automation_notes == "Operator enabled daily schedule."
        saved = json.loads(registry_path.read_text(encoding="utf-8"))
        assert saved[0]["update_frequency"] == "daily"
        assert saved[0]["automation_status"] == "scheduled"

        with pytest.raises(source_service.SourceRegistryUpdateError):
            source_service.update_source_schedule_config(
                source_id="src_config_test",
                update_frequency="hourly",
                automation_status="scheduled_ready",
            )
        with pytest.raises(source_service.SourceRegistryUpdateError):
            source_service.update_source_schedule_config(
                source_id="src_config_test",
                update_frequency="manual",
                automation_status="scheduled",
            )
    finally:
        registry_path.unlink(missing_ok=True)
        source_service.load_source_registry.cache_clear()


def test_source_schedule_update_endpoint_activates_ready_source(monkeypatch) -> None:
    import json
    from pathlib import Path

    from app.services import source_refresh as refresh_service
    from app.services import sources as source_service

    registry_path = Path(__file__).resolve().parents[1] / ".tmp_schedule_update_ready_registry.json"
    refresh_runs_path = Path(__file__).resolve().parents[1] / ".tmp_schedule_update_ready_runs.json"
    registry_path.unlink(missing_ok=True)
    refresh_runs_path.unlink(missing_ok=True)
    registry_path.write_text(
        json.dumps(
            [
                {
                    "source_id": "src_schedule_update_ready",
                    "name": "Schedule Update Ready Source",
                    "source_type": "rss",
                    "connector": "gdacs_rss",
                    "url": "https://example.com/rss.xml",
                    "enabled": True,
                    "update_frequency": "manual",
                    "automation_status": "scheduled_ready",
                    "reliability_tier": "medium",
                    "human_review_required": True,
                }
            ],
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    refresh_runs_path.write_text(
        json.dumps(
            [
                {
                    "run_id": "refresh_schedule_update_ready",
                    "source_id": "src_schedule_update_ready",
                    "connector": "gdacs_rss",
                    "query": None,
                    "requested_limit": 1,
                    "status": "completed",
                    "started_at": "2026-05-27T00:00:00Z",
                    "completed_at": "2026-05-27T00:00:01Z",
                    "duration_ms": 1000,
                    "error": None,
                    "result": {
                        "source_id": "src_schedule_update_ready",
                        "connector": "gdacs_rss",
                        "fetched_count": 1,
                        "new_count": 1,
                        "updated_count": 0,
                        "seen_count": 0,
                        "generated_candidate_count": 1,
                        "total_raw_source_count": 1,
                        "total_candidate_count": 1,
                        "output_path": "ignored",
                        "refreshed_at": "2026-05-27T00:00:00Z",
                        "raw_ids": ["raw_schedule_update_ready"],
                    },
                }
            ],
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(source_service, "SOURCE_REGISTRY_PATH", registry_path)
    monkeypatch.setattr(refresh_service, "SOURCE_REFRESH_RUNS_PATH", refresh_runs_path)
    source_service.load_source_registry.cache_clear()

    try:
        response = client.patch(
            "/v1/sources/src_schedule_update_ready/schedule",
            json={
                "update_frequency": "daily",
                "automation_status": "scheduled",
                "automation_notes": "Operator enabled daily schedule from the frontend.",
            },
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["update_frequency"] == "daily"
        assert payload["automation_status"] == "scheduled"
        assert payload["automation_notes"] == "Operator enabled daily schedule from the frontend."
        saved = json.loads(registry_path.read_text(encoding="utf-8"))
        assert saved[0]["update_frequency"] == "daily"
        assert saved[0]["automation_status"] == "scheduled"
    finally:
        registry_path.unlink(missing_ok=True)
        refresh_runs_path.unlink(missing_ok=True)
        source_service.load_source_registry.cache_clear()


def test_source_schedule_update_endpoint_blocks_activation_without_ready_preflight(monkeypatch) -> None:
    import json
    from pathlib import Path

    from app.services import source_refresh as refresh_service
    from app.services import sources as source_service

    registry_path = Path(__file__).resolve().parents[1] / ".tmp_schedule_update_blocked_registry.json"
    refresh_runs_path = Path(__file__).resolve().parents[1] / ".tmp_schedule_update_blocked_runs.json"
    registry_path.unlink(missing_ok=True)
    refresh_runs_path.unlink(missing_ok=True)
    registry_path.write_text(
        json.dumps(
            [
                {
                    "source_id": "src_schedule_update_blocked",
                    "name": "Schedule Update Blocked Source",
                    "source_type": "rss",
                    "connector": "gdacs_rss",
                    "url": "https://example.com/rss.xml",
                    "enabled": True,
                    "update_frequency": "manual",
                    "automation_status": "scheduled_ready",
                    "reliability_tier": "medium",
                    "human_review_required": True,
                }
            ],
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    refresh_runs_path.write_text("[]\n", encoding="utf-8")
    monkeypatch.setattr(source_service, "SOURCE_REGISTRY_PATH", registry_path)
    monkeypatch.setattr(refresh_service, "SOURCE_REFRESH_RUNS_PATH", refresh_runs_path)
    source_service.load_source_registry.cache_clear()

    try:
        response = client.patch(
            "/v1/sources/src_schedule_update_blocked/schedule",
            json={
                "update_frequency": "daily",
                "automation_status": "scheduled",
                "automation_notes": "Should not be written.",
            },
        )

        assert response.status_code == 409
        detail = response.json()["detail"]
        assert "blocked" in detail["message"]
        assert "No refresh run has been recorded" in detail["blockers"][0]
        saved = json.loads(registry_path.read_text(encoding="utf-8"))
        assert saved[0]["update_frequency"] == "manual"
        assert saved[0]["automation_status"] == "scheduled_ready"
        assert "automation_notes" not in saved[0]
    finally:
        registry_path.unlink(missing_ok=True)
        refresh_runs_path.unlink(missing_ok=True)
        source_service.load_source_registry.cache_clear()


def test_source_activation_preflight_ready_after_completed_refresh(monkeypatch) -> None:
    import json
    from pathlib import Path

    from app.services import source_refresh as refresh_service
    from app.services import sources as source_service

    registry_path = Path(__file__).resolve().parents[1] / ".tmp_activation_ready_registry.json"
    refresh_runs_path = Path(__file__).resolve().parents[1] / ".tmp_activation_ready_runs.json"
    registry_path.unlink(missing_ok=True)
    refresh_runs_path.unlink(missing_ok=True)
    registry_path.write_text(
        json.dumps(
            [
                {
                    "source_id": "src_activation_ready",
                    "name": "Activation Ready Source",
                    "source_type": "rss",
                    "connector": "gdacs_rss",
                    "url": "https://example.com/rss.xml",
                    "enabled": True,
                    "update_frequency": "manual",
                    "automation_status": "scheduled_ready",
                    "reliability_tier": "medium",
                    "human_review_required": True,
                }
            ],
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    refresh_runs_path.write_text(
        json.dumps(
            [
                {
                    "run_id": "refresh_activation_ready",
                    "source_id": "src_activation_ready",
                    "connector": "gdacs_rss",
                    "query": None,
                    "requested_limit": 1,
                    "status": "completed",
                    "started_at": "2026-05-27T00:00:00Z",
                    "completed_at": "2026-05-27T00:00:01Z",
                    "duration_ms": 1000,
                    "error": None,
                    "result": {
                        "source_id": "src_activation_ready",
                        "connector": "gdacs_rss",
                        "fetched_count": 1,
                        "new_count": 1,
                        "updated_count": 0,
                        "seen_count": 0,
                        "generated_candidate_count": 1,
                        "total_raw_source_count": 1,
                        "total_candidate_count": 1,
                        "output_path": "ignored",
                        "refreshed_at": "2026-05-27T00:00:00Z",
                        "raw_ids": ["raw_activation_ready"],
                    },
                }
            ],
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(source_service, "SOURCE_REGISTRY_PATH", registry_path)
    monkeypatch.setattr(refresh_service, "SOURCE_REFRESH_RUNS_PATH", refresh_runs_path)
    source_service.load_source_registry.cache_clear()

    try:
        response = client.get(
            "/v1/sources/src_activation_ready/activation-preflight",
            params={"update_frequency": "daily"},
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["ready"] is True
        assert payload["status"] == "ready"
        assert payload["current_automation_status"] == "scheduled_ready"
        assert payload["requested_update_frequency"] == "daily"
        assert payload["last_run_status"] == "completed"
        assert payload["last_refreshed_at"] == "2026-05-27T00:00:00Z"
        assert payload["blockers"] == []
        assert any("Human review" in warning for warning in payload["warnings"])
    finally:
        registry_path.unlink(missing_ok=True)
        refresh_runs_path.unlink(missing_ok=True)
        source_service.load_source_registry.cache_clear()


def test_source_activation_preflight_blocks_without_refresh(monkeypatch) -> None:
    import json
    from pathlib import Path

    from app.services import source_refresh as refresh_service
    from app.services import sources as source_service

    registry_path = Path(__file__).resolve().parents[1] / ".tmp_activation_blocked_registry.json"
    refresh_runs_path = Path(__file__).resolve().parents[1] / ".tmp_activation_blocked_runs.json"
    registry_path.unlink(missing_ok=True)
    refresh_runs_path.unlink(missing_ok=True)
    registry_path.write_text(
        json.dumps(
            [
                {
                    "source_id": "src_activation_blocked",
                    "name": "Activation Blocked Source",
                    "source_type": "rss",
                    "connector": "gdacs_rss",
                    "url": "https://example.com/rss.xml",
                    "enabled": True,
                    "update_frequency": "manual",
                    "automation_status": "scheduled_ready",
                }
            ],
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    refresh_runs_path.write_text("[]\n", encoding="utf-8")
    monkeypatch.setattr(source_service, "SOURCE_REGISTRY_PATH", registry_path)
    monkeypatch.setattr(refresh_service, "SOURCE_REFRESH_RUNS_PATH", refresh_runs_path)
    source_service.load_source_registry.cache_clear()

    try:
        response = client.get(
            "/v1/sources/src_activation_blocked/activation-preflight",
            params={"update_frequency": "daily"},
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["ready"] is False
        assert payload["status"] == "blocked"
        assert "No refresh run has been recorded" in payload["blockers"][0]
    finally:
        registry_path.unlink(missing_ok=True)
        refresh_runs_path.unlink(missing_ok=True)
        source_service.load_source_registry.cache_clear()


def test_source_activation_proof_refreshes_then_preflights_ready(monkeypatch) -> None:
    import json
    from pathlib import Path

    from app.services import source_refresh as refresh_service
    from app.services import sources as source_service

    registry_path = Path(__file__).resolve().parents[1] / ".tmp_activation_proof_registry.json"
    generated_path = Path(__file__).resolve().parents[1] / ".tmp_activation_proof_raw_sources.json"
    seen_state_path = Path(__file__).resolve().parents[1] / ".tmp_activation_proof_seen_state.json"
    refresh_runs_path = Path(__file__).resolve().parents[1] / ".tmp_activation_proof_runs.json"
    registry_path.unlink(missing_ok=True)
    generated_path.unlink(missing_ok=True)
    seen_state_path.unlink(missing_ok=True)
    refresh_runs_path.unlink(missing_ok=True)
    registry_path.write_text(
        json.dumps(
            [
                {
                    "source_id": "src_activation_proof",
                    "name": "Activation Proof Source",
                    "source_type": "rss",
                    "connector": "gdacs_rss",
                    "url": "https://example.com/rss.xml",
                    "enabled": True,
                    "default_query": "earthquake",
                    "update_frequency": "manual",
                    "automation_status": "scheduled_ready",
                    "reliability_tier": "medium",
                    "human_review_required": True,
                }
            ],
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    refresh_runs_path.write_text("[]\n", encoding="utf-8")

    def fake_fetcher(limit: int, query: str | None = None, crawled_at: str | None = None):
        assert limit == 1
        assert query == "earthquake"
        return parse_gdacs_rss(
            """<?xml version="1.0" encoding="utf-8"?>
            <rss version="2.0" xmlns:geo="http://www.w3.org/2003/01/geo/wgs84_pos#">
              <channel>
                <item>
                  <title>Green earthquake (Magnitude 5.8M, Depth:10km) in Gulf of Aden.</title>
                  <description>An earthquake occurred in Gulf of Aden with Magnitude 5.8M.</description>
                  <link>https://www.gdacs.org/report.aspx?eventtype=EQ&amp;eventid=1546000</link>
                  <pubDate>Wed, 27 May 2026 06:00:52 GMT</pubDate>
                  <guid>EQ1546000</guid>
                  <geo:Point><geo:lat>12.4</geo:lat><geo:long>48.1</geo:long></geo:Point>
                </item>
              </channel>
            </rss>
            """,
            limit=limit,
            query=query,
            crawled_at=crawled_at,
        )

    monkeypatch.setattr(source_service, "SOURCE_REGISTRY_PATH", registry_path)
    monkeypatch.setattr(source_service, "GENERATED_RAW_SOURCES_PATH", generated_path)
    monkeypatch.setattr(source_service, "SOURCE_SEEN_STATE_PATH", seen_state_path)
    monkeypatch.setattr(refresh_service, "SOURCE_REFRESH_RUNS_PATH", refresh_runs_path)
    monkeypatch.setitem(refresh_service.CONNECTOR_FETCHERS, "gdacs_rss", fake_fetcher)
    source_service.load_source_registry.cache_clear()
    source_service.load_raw_sources.cache_clear()

    try:
        proof = refresh_service.run_source_activation_proof(
            source_id="src_activation_proof",
            update_frequency="daily",
            limit=1,
        )

        assert proof.ready is True
        assert proof.refresh_result.raw_ids == ["raw_gdacs_eq1546000"]
        assert proof.preflight.ready is True
        assert proof.preflight.last_run_status == "completed"
        assert proof.preflight.last_refreshed_at == proof.refresh_result.refreshed_at
        assert proof.preflight.blockers == []
    finally:
        registry_path.unlink(missing_ok=True)
        generated_path.unlink(missing_ok=True)
        seen_state_path.unlink(missing_ok=True)
        refresh_runs_path.unlink(missing_ok=True)
        source_service.load_source_registry.cache_clear()
        source_service.load_raw_sources.cache_clear()


def test_source_activation_proof_endpoint_refreshes_then_preflights_ready(monkeypatch) -> None:
    import json
    from pathlib import Path

    from app.services import source_refresh as refresh_service
    from app.services import sources as source_service

    registry_path = Path(__file__).resolve().parents[1] / ".tmp_activation_proof_api_registry.json"
    generated_path = Path(__file__).resolve().parents[1] / ".tmp_activation_proof_api_raw_sources.json"
    seen_state_path = Path(__file__).resolve().parents[1] / ".tmp_activation_proof_api_seen_state.json"
    refresh_runs_path = Path(__file__).resolve().parents[1] / ".tmp_activation_proof_api_runs.json"
    registry_path.unlink(missing_ok=True)
    generated_path.unlink(missing_ok=True)
    seen_state_path.unlink(missing_ok=True)
    refresh_runs_path.unlink(missing_ok=True)
    registry_path.write_text(
        json.dumps(
            [
                {
                    "source_id": "src_activation_proof_api",
                    "name": "Activation Proof API Source",
                    "source_type": "rss",
                    "connector": "gdacs_rss",
                    "url": "https://example.com/rss.xml",
                    "enabled": True,
                    "default_query": "earthquake",
                    "update_frequency": "manual",
                    "automation_status": "scheduled_ready",
                    "reliability_tier": "medium",
                    "human_review_required": True,
                }
            ],
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    refresh_runs_path.write_text("[]\n", encoding="utf-8")

    def fake_fetcher(limit: int, query: str | None = None, crawled_at: str | None = None):
        assert limit == 1
        assert query == "earthquake"
        return parse_gdacs_rss(
            """<?xml version="1.0" encoding="utf-8"?>
            <rss version="2.0" xmlns:geo="http://www.w3.org/2003/01/geo/wgs84_pos#">
              <channel>
                <item>
                  <title>Green earthquake (Magnitude 5.6M, Depth:10km) in Gulf of Aden.</title>
                  <description>An earthquake occurred in Gulf of Aden with Magnitude 5.6M.</description>
                  <link>https://www.gdacs.org/report.aspx?eventtype=EQ&amp;eventid=1547000</link>
                  <pubDate>Thu, 28 May 2026 06:00:52 GMT</pubDate>
                  <guid>EQ1547000</guid>
                  <geo:Point><geo:lat>12.5</geo:lat><geo:long>48.2</geo:long></geo:Point>
                </item>
              </channel>
            </rss>
            """,
            limit=limit,
            query=query,
            crawled_at=crawled_at,
        )

    monkeypatch.setattr(source_service, "SOURCE_REGISTRY_PATH", registry_path)
    monkeypatch.setattr(source_service, "GENERATED_RAW_SOURCES_PATH", generated_path)
    monkeypatch.setattr(source_service, "SOURCE_SEEN_STATE_PATH", seen_state_path)
    monkeypatch.setattr(refresh_service, "SOURCE_REFRESH_RUNS_PATH", refresh_runs_path)
    monkeypatch.setitem(refresh_service.CONNECTOR_FETCHERS, "gdacs_rss", fake_fetcher)
    source_service.load_source_registry.cache_clear()
    source_service.load_raw_sources.cache_clear()

    try:
        response = client.post(
            "/v1/sources/src_activation_proof_api/activation-proof",
            json={"update_frequency": "daily", "limit": 1},
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["ready"] is True
        assert payload["requested_update_frequency"] == "daily"
        assert payload["refresh_result"]["raw_ids"] == ["raw_gdacs_eq1547000"]
        assert payload["preflight"]["ready"] is True
        assert payload["preflight"]["last_run_status"] == "completed"
        assert payload["preflight"]["last_refreshed_at"] == payload["refresh_result"]["refreshed_at"]
    finally:
        registry_path.unlink(missing_ok=True)
        generated_path.unlink(missing_ok=True)
        seen_state_path.unlink(missing_ok=True)
        refresh_runs_path.unlink(missing_ok=True)
        source_service.load_source_registry.cache_clear()
        source_service.load_raw_sources.cache_clear()


def test_source_activation_proof_endpoint_rejects_unknown_source() -> None:
    response = client.post(
        "/v1/sources/src_missing/activation-proof",
        json={"update_frequency": "daily", "limit": 1},
    )

    assert response.status_code == 404
    assert "Unknown source" in response.json()["detail"]


def test_source_schedule_endpoint_reports_manual_source() -> None:
    response = client.get("/v1/sources/schedule")

    assert response.status_code == 200
    schedule = response.json()
    gdacs_schedule = next(item for item in schedule if item["source_id"] == "src_gdacs_rss")
    assert gdacs_schedule["schedule_status"] == "manual"
    assert gdacs_schedule["automation_status"] == "scheduled_ready"
    assert gdacs_schedule["due"] is False
    assert gdacs_schedule["next_refresh_at"] is None


def test_source_refresh_dry_run_skips_manual_source() -> None:
    response = client.get("/v1/sources/refresh/dry-run", params={"limit": 5})

    assert response.status_code == 200
    payload = response.json()
    gdacs_item = next(item for item in payload["items"] if item["source_id"] == "src_gdacs_rss")
    assert payload["requested_limit"] == 5
    assert gdacs_item["schedule_status"] == "manual"
    assert gdacs_item["automation_status"] == "scheduled_ready"
    assert gdacs_item["would_refresh"] is False
    assert gdacs_item["requested_limit"] == 5


def test_source_schedule_endpoint_marks_scheduled_source_due(monkeypatch) -> None:
    import json
    from pathlib import Path

    from app.services import source_refresh as refresh_service
    from app.services import sources as source_service

    registry_path = Path(__file__).resolve().parents[1] / ".tmp_source_registry.json"
    refresh_runs_path = Path(__file__).resolve().parents[1] / ".tmp_schedule_refresh_runs.json"
    registry_path.unlink(missing_ok=True)
    refresh_runs_path.unlink(missing_ok=True)
    registry_path.write_text(
        json.dumps(
            [
                {
                    "source_id": "src_hourly_test",
                    "name": "Hourly Test Source",
                    "source_type": "rss",
                    "connector": "gdacs_rss",
                    "url": "https://example.com/rss.xml",
                    "enabled": True,
                    "update_frequency": "hourly",
                }
            ],
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    refresh_runs_path.write_text(
        json.dumps(
            [
                {
                    "run_id": "refresh_old_hourly",
                    "source_id": "src_hourly_test",
                    "connector": "gdacs_rss",
                    "query": None,
                    "requested_limit": 1,
                    "status": "completed",
                    "started_at": "2000-01-01T00:00:00Z",
                    "completed_at": "2000-01-01T00:00:00Z",
                    "duration_ms": 0,
                    "error": None,
                    "result": {
                        "source_id": "src_hourly_test",
                        "connector": "gdacs_rss",
                        "fetched_count": 0,
                        "new_count": 0,
                        "updated_count": 0,
                        "seen_count": 0,
                        "generated_candidate_count": 0,
                        "total_raw_source_count": 0,
                        "total_candidate_count": 0,
                        "output_path": "ignored",
                        "refreshed_at": "2000-01-01T00:00:00Z",
                        "raw_ids": [],
                    },
                }
            ],
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(source_service, "SOURCE_REGISTRY_PATH", registry_path)
    monkeypatch.setattr(refresh_service, "SOURCE_REFRESH_RUNS_PATH", refresh_runs_path)
    source_service.load_source_registry.cache_clear()

    try:
        response = client.get("/v1/sources/schedule")

        assert response.status_code == 200
        schedule_item = response.json()[0]
        assert schedule_item["source_id"] == "src_hourly_test"
        assert schedule_item["schedule_status"] == "due"
        assert schedule_item["due"] is True
        assert schedule_item["interval_seconds"] == 3600
        assert schedule_item["last_refreshed_at"] == "2000-01-01T00:00:00Z"
    finally:
        registry_path.unlink(missing_ok=True)
        refresh_runs_path.unlink(missing_ok=True)
        source_service.load_source_registry.cache_clear()


def test_source_refresh_dry_run_marks_due_source_would_refresh(monkeypatch) -> None:
    import json
    from pathlib import Path

    from app.services import source_refresh as refresh_service
    from app.services import sources as source_service

    registry_path = Path(__file__).resolve().parents[1] / ".tmp_dry_run_source_registry.json"
    refresh_runs_path = Path(__file__).resolve().parents[1] / ".tmp_dry_run_refresh_runs.json"
    registry_path.unlink(missing_ok=True)
    refresh_runs_path.unlink(missing_ok=True)
    registry_path.write_text(
        json.dumps(
            [
                {
                    "source_id": "src_hourly_due",
                    "name": "Hourly Due Source",
                    "source_type": "rss",
                    "connector": "gdacs_rss",
                    "url": "https://example.com/rss.xml",
                    "enabled": True,
                    "default_query": "flood",
                    "update_frequency": "hourly",
                }
            ],
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    refresh_runs_path.write_text("[]\n", encoding="utf-8")
    monkeypatch.setattr(source_service, "SOURCE_REGISTRY_PATH", registry_path)
    monkeypatch.setattr(refresh_service, "SOURCE_REFRESH_RUNS_PATH", refresh_runs_path)
    source_service.load_source_registry.cache_clear()

    try:
        response = client.get("/v1/sources/refresh/dry-run", params={"limit": 7})

        assert response.status_code == 200
        payload = response.json()
        assert payload["due_count"] == 1
        assert payload["skipped_count"] == 0
        item = payload["items"][0]
        assert item["source_id"] == "src_hourly_due"
        assert item["would_refresh"] is True
        assert item["query"] == "flood"
        assert item["requested_limit"] == 7
    finally:
        registry_path.unlink(missing_ok=True)
        refresh_runs_path.unlink(missing_ok=True)
        source_service.load_source_registry.cache_clear()


def test_scheduled_refresh_endpoint_skips_manual_sources(monkeypatch) -> None:
    import json
    from pathlib import Path

    from app.services import source_refresh as refresh_service
    from app.services import sources as source_service

    registry_path = Path(__file__).resolve().parents[1] / ".tmp_scheduled_manual_registry.json"
    refresh_runs_path = Path(__file__).resolve().parents[1] / ".tmp_scheduled_manual_runs.json"
    registry_path.unlink(missing_ok=True)
    refresh_runs_path.unlink(missing_ok=True)
    registry_path.write_text(
        json.dumps(
            [
                {
                    "source_id": "src_manual_test",
                    "name": "Manual Test Source",
                    "source_type": "rss",
                    "connector": "gdacs_rss",
                    "url": "https://example.com/rss.xml",
                    "enabled": True,
                    "update_frequency": "manual",
                }
            ],
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    refresh_runs_path.write_text("[]\n", encoding="utf-8")
    monkeypatch.setattr(source_service, "SOURCE_REGISTRY_PATH", registry_path)
    monkeypatch.setattr(refresh_service, "SOURCE_REFRESH_RUNS_PATH", refresh_runs_path)
    source_service.load_source_registry.cache_clear()

    try:
        response = client.post("/v1/sources/refresh/scheduled", json={"limit": 5})

        assert response.status_code == 200
        payload = response.json()
        assert payload["requested_limit"] == 5
        assert payload["due_count"] == 0
        assert payload["executed_count"] == 0
        assert payload["skipped_count"] == 1
        assert payload["batch"] is None
        assert payload["dry_run"]["items"][0]["source_id"] == "src_manual_test"
        assert payload["dry_run"]["items"][0]["would_refresh"] is False

        runs_response = client.get("/v1/sources/refresh/runs")
        assert runs_response.status_code == 200
        assert runs_response.json() == []
    finally:
        registry_path.unlink(missing_ok=True)
        refresh_runs_path.unlink(missing_ok=True)
        source_service.load_source_registry.cache_clear()


def test_scheduled_refresh_endpoint_refreshes_due_sources(monkeypatch) -> None:
    import json
    from pathlib import Path

    from app.services import source_refresh as refresh_service
    from app.services import sources as source_service

    registry_path = Path(__file__).resolve().parents[1] / ".tmp_scheduled_due_registry.json"
    generated_path = Path(__file__).resolve().parents[1] / ".tmp_scheduled_gdacs_raw_sources.json"
    seen_state_path = Path(__file__).resolve().parents[1] / ".tmp_scheduled_source_seen_state.json"
    refresh_runs_path = Path(__file__).resolve().parents[1] / ".tmp_scheduled_refresh_runs.json"
    registry_path.unlink(missing_ok=True)
    generated_path.unlink(missing_ok=True)
    seen_state_path.unlink(missing_ok=True)
    refresh_runs_path.unlink(missing_ok=True)
    registry_path.write_text(
        json.dumps(
            [
                {
                    "source_id": "src_hourly_due",
                    "name": "Hourly Due Source",
                    "source_type": "rss",
                    "connector": "gdacs_rss",
                    "url": "https://example.com/rss.xml",
                    "enabled": True,
                    "default_query": "earthquake",
                    "update_frequency": "hourly",
                }
            ],
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    refresh_runs_path.write_text("[]\n", encoding="utf-8")

    def fake_fetcher(limit: int, query: str | None = None, crawled_at: str | None = None):
        assert limit == 1
        assert query == "earthquake"
        return parse_gdacs_rss(
            """<?xml version="1.0" encoding="utf-8"?>
            <rss version="2.0" xmlns:geo="http://www.w3.org/2003/01/geo/wgs84_pos#">
              <channel>
                <item>
                  <title>Green earthquake (Magnitude 5.9M, Depth:8km) in Gulf of Aden.</title>
                  <description>An earthquake occurred in Gulf of Aden with Magnitude 5.9M.</description>
                  <link>https://www.gdacs.org/report.aspx?eventtype=EQ&amp;eventid=1544000</link>
                  <pubDate>Mon, 25 May 2026 06:00:52 GMT</pubDate>
                  <guid>EQ1544000</guid>
                  <geo:Point><geo:lat>12.1</geo:lat><geo:long>48.3</geo:long></geo:Point>
                </item>
              </channel>
            </rss>
            """,
            limit=limit,
            query=query,
            crawled_at=crawled_at,
        )

    monkeypatch.setattr(source_service, "SOURCE_REGISTRY_PATH", registry_path)
    monkeypatch.setattr(source_service, "GENERATED_RAW_SOURCES_PATH", generated_path)
    monkeypatch.setattr(source_service, "SOURCE_SEEN_STATE_PATH", seen_state_path)
    monkeypatch.setattr(refresh_service, "SOURCE_REFRESH_RUNS_PATH", refresh_runs_path)
    monkeypatch.setitem(refresh_service.CONNECTOR_FETCHERS, "gdacs_rss", fake_fetcher)
    source_service.load_source_registry.cache_clear()
    source_service.load_raw_sources.cache_clear()

    try:
        response = client.post("/v1/sources/refresh/scheduled", json={"limit": 1})

        assert response.status_code == 200
        payload = response.json()
        assert payload["due_count"] == 1
        assert payload["executed_count"] == 1
        assert payload["skipped_count"] == 0
        assert payload["dry_run"]["items"][0]["query"] == "earthquake"
        assert payload["batch"]["requested_count"] == 1
        assert payload["batch"]["completed_count"] == 1
        assert payload["batch"]["failed_count"] == 0
        assert payload["batch"]["results"][0]["raw_ids"] == ["raw_gdacs_eq1544000"]

        runs_response = client.get("/v1/sources/refresh/runs")
        assert runs_response.status_code == 200
        runs = runs_response.json()
        assert len(runs) == 1
        assert runs[0]["source_id"] == "src_hourly_due"
        assert runs[0]["status"] == "completed"

        schedule_response = client.get("/v1/sources/schedule")
        assert schedule_response.status_code == 200
        assert schedule_response.json()[0]["schedule_status"] == "not_due"
    finally:
        registry_path.unlink(missing_ok=True)
        generated_path.unlink(missing_ok=True)
        seen_state_path.unlink(missing_ok=True)
        refresh_runs_path.unlink(missing_ok=True)
        source_service.load_source_registry.cache_clear()
        source_service.load_raw_sources.cache_clear()


def test_source_refresh_endpoint_writes_generated_sources(monkeypatch) -> None:
    from pathlib import Path

    from app.services import source_refresh as refresh_service
    from app.services import sources as source_service

    generated_path = Path(__file__).resolve().parents[1] / ".tmp_gdacs_raw_sources.json"
    seen_state_path = Path(__file__).resolve().parents[1] / ".tmp_source_seen_state.json"
    refresh_runs_path = Path(__file__).resolve().parents[1] / ".tmp_source_refresh_runs.json"
    generated_path.unlink(missing_ok=True)
    seen_state_path.unlink(missing_ok=True)
    refresh_runs_path.unlink(missing_ok=True)

    def fake_fetcher(limit: int, query: str | None = None, crawled_at: str | None = None):
        assert limit == 1
        assert query == "earthquake"
        return parse_gdacs_rss(
            """<?xml version="1.0" encoding="utf-8"?>
            <rss version="2.0" xmlns:geo="http://www.w3.org/2003/01/geo/wgs84_pos#">
              <channel>
                <item>
                  <title>Green earthquake (Magnitude 5.7M, Depth:10km) in Southeast Indian Ridge.</title>
                  <description>An earthquake occurred in Southeast Indian Ridge with Magnitude 5.7M.</description>
                  <link>https://www.gdacs.org/report.aspx?eventtype=EQ&amp;eventid=1542046</link>
                  <pubDate>Sat, 23 May 2026 06:00:52 GMT</pubDate>
                  <guid>EQ1542046</guid>
                  <geo:Point><geo:lat>-47.488</geo:lat><geo:long>99.9967</geo:long></geo:Point>
                </item>
              </channel>
            </rss>
            """,
            limit=limit,
            query=query,
            crawled_at=crawled_at,
        )

    monkeypatch.setattr(source_service, "GENERATED_RAW_SOURCES_PATH", generated_path)
    monkeypatch.setattr(source_service, "SOURCE_SEEN_STATE_PATH", seen_state_path)
    monkeypatch.setattr(refresh_service, "SOURCE_REFRESH_RUNS_PATH", refresh_runs_path)
    monkeypatch.setitem(refresh_service.CONNECTOR_FETCHERS, "gdacs_rss", fake_fetcher)
    source_service.load_raw_sources.cache_clear()

    try:
        response = client.post(
            "/v1/sources/refresh",
            json={
                "source_id": "src_gdacs_rss",
                "query": "earthquake",
                "limit": 1,
            },
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["source_id"] == "src_gdacs_rss"
        assert payload["fetched_count"] == 1
        assert payload["new_count"] == 1
        assert payload["updated_count"] == 0
        assert payload["seen_count"] == 0
        assert payload["generated_candidate_count"] == 1
        assert payload["total_raw_source_count"] >= 4
        assert payload["total_candidate_count"] >= 4
        assert payload["raw_ids"] == ["raw_gdacs_eq1542046"]
        assert generated_path.exists()
        assert seen_state_path.exists()

        source_service.load_raw_sources.cache_clear()
        raw_sources = {source.raw_id: source for source in load_raw_sources()}
        gdacs_source = raw_sources["raw_gdacs_eq1542046"]
        assert gdacs_source.raw_metadata["freshness_status"] == "new"
        assert gdacs_source.raw_metadata["seen_count"] == 1

        second_response = client.post(
            "/v1/sources/refresh",
            json={
                "source_id": "src_gdacs_rss",
                "query": "earthquake",
                "limit": 1,
            },
        )
        assert second_response.status_code == 200
        second_payload = second_response.json()
        assert second_payload["new_count"] == 0
        assert second_payload["updated_count"] == 0
        assert second_payload["seen_count"] == 1

        runs_response = client.get("/v1/sources/refresh/runs", params={"limit": 5})
        assert runs_response.status_code == 200
        runs = runs_response.json()
        assert len(runs) == 2
        assert runs[0]["status"] == "completed"
        assert runs[0]["source_id"] == "src_gdacs_rss"
        assert runs[0]["query"] == "earthquake"
        assert runs[0]["requested_limit"] == 1
        assert runs[0]["result"]["seen_count"] == 1
        assert runs[1]["result"]["new_count"] == 1

        queue_response = client.get("/v1/sources/candidates/queue")
        queue = queue_response.json()
        gdacs_queue_item = next(item for item in queue if item["raw_id"] == "raw_gdacs_eq1542046")
        assert gdacs_queue_item["freshness_status"] == "seen"
        assert gdacs_queue_item["first_seen_at"]
        assert gdacs_queue_item["last_seen_at"]
        assert gdacs_queue_item["seen_count"] == 2
    finally:
        generated_path.unlink(missing_ok=True)
        seen_state_path.unlink(missing_ok=True)
        refresh_runs_path.unlink(missing_ok=True)
        source_service.load_raw_sources.cache_clear()


def test_source_refresh_batch_endpoint_refreshes_enabled_sources(monkeypatch) -> None:
    from pathlib import Path

    from app.services import source_refresh as refresh_service
    from app.services import sources as source_service

    generated_path = Path(__file__).resolve().parents[1] / ".tmp_batch_gdacs_raw_sources.json"
    seen_state_path = Path(__file__).resolve().parents[1] / ".tmp_batch_source_seen_state.json"
    refresh_runs_path = Path(__file__).resolve().parents[1] / ".tmp_batch_source_refresh_runs.json"
    generated_path.unlink(missing_ok=True)
    seen_state_path.unlink(missing_ok=True)
    refresh_runs_path.unlink(missing_ok=True)

    def fake_fetcher(limit: int, query: str | None = None, crawled_at: str | None = None):
        assert limit == 1
        assert query is None
        return parse_gdacs_rss(
            """<?xml version="1.0" encoding="utf-8"?>
            <rss version="2.0" xmlns:geo="http://www.w3.org/2003/01/geo/wgs84_pos#">
              <channel>
                <item>
                  <title>Orange earthquake (Magnitude 6.1M, Depth:12km) in Central Mid-Atlantic Ridge.</title>
                  <description>An earthquake occurred in Central Mid-Atlantic Ridge with Magnitude 6.1M.</description>
                  <link>https://www.gdacs.org/report.aspx?eventtype=EQ&amp;eventid=1543000</link>
                  <pubDate>Sun, 24 May 2026 06:00:52 GMT</pubDate>
                  <guid>EQ1543000</guid>
                  <geo:Point><geo:lat>2.1</geo:lat><geo:long>-32.2</geo:long></geo:Point>
                </item>
              </channel>
            </rss>
            """,
            limit=limit,
            query=query,
            crawled_at=crawled_at,
        )

    monkeypatch.setattr(source_service, "GENERATED_RAW_SOURCES_PATH", generated_path)
    monkeypatch.setattr(source_service, "SOURCE_SEEN_STATE_PATH", seen_state_path)
    monkeypatch.setattr(refresh_service, "SOURCE_REFRESH_RUNS_PATH", refresh_runs_path)
    monkeypatch.setitem(refresh_service.CONNECTOR_FETCHERS, "gdacs_rss", fake_fetcher)
    source_service.load_raw_sources.cache_clear()

    try:
        response = client.post("/v1/sources/refresh/batch", json={"limit": 1})

        assert response.status_code == 200
        payload = response.json()
        assert payload["requested_count"] == 1
        assert payload["completed_count"] == 1
        assert payload["failed_count"] == 0
        assert payload["results"][0]["source_id"] == "src_gdacs_rss"
        assert payload["results"][0]["fetched_count"] == 1
        assert payload["errors"] == []

        runs_response = client.get("/v1/sources/refresh/runs")
        assert runs_response.status_code == 200
        runs = runs_response.json()
        assert runs[0]["status"] == "completed"
        assert runs[0]["result"]["raw_ids"] == ["raw_gdacs_eq1543000"]
    finally:
        generated_path.unlink(missing_ok=True)
        seen_state_path.unlink(missing_ok=True)
        refresh_runs_path.unlink(missing_ok=True)
        source_service.load_raw_sources.cache_clear()


def test_source_refresh_endpoint_rejects_unknown_source(monkeypatch) -> None:
    from pathlib import Path

    from app.services import source_refresh as refresh_service

    refresh_runs_path = Path(__file__).resolve().parents[1] / ".tmp_failed_source_refresh_runs.json"
    refresh_runs_path.unlink(missing_ok=True)
    monkeypatch.setattr(refresh_service, "SOURCE_REFRESH_RUNS_PATH", refresh_runs_path)

    try:
        response = client.post(
            "/v1/sources/refresh",
            json={
                "source_id": "src_missing",
                "limit": 1,
            },
        )

        assert response.status_code == 404

        runs_response = client.get("/v1/sources/refresh/runs")
        assert runs_response.status_code == 200
        runs = runs_response.json()
        assert runs[0]["status"] == "failed"
        assert runs[0]["source_id"] == "src_missing"
        assert "Unknown source" in runs[0]["error"]
    finally:
        refresh_runs_path.unlink(missing_ok=True)


def test_gdacs_connector_maps_rss_items_to_raw_sources() -> None:
    xml = """<?xml version="1.0" encoding="utf-8"?>
    <rss version="2.0"
      xmlns:geo="http://www.w3.org/2003/01/geo/wgs84_pos#"
      xmlns:gdacs="http://www.gdacs.org">
      <channel>
        <item>
          <title>Green earthquake (Magnitude 5.7M, Depth:10km) in Southeast Indian Ridge 23/05/2026 05:41 UTC, [unknown].</title>
          <description>On 5/23/2026 5:41:34 AM, an earthquake occurred in Southeast Indian Ridge potentially affecting [unknown].</description>
          <link>https://www.gdacs.org/report.aspx?eventtype=EQ&amp;eventid=1542046</link>
          <pubDate>Sat, 23 May 2026 06:00:52 GMT</pubDate>
          <gdacs:fromdate>Sat, 23 May 2026 05:41:34 GMT</gdacs:fromdate>
          <gdacs:todate>Sat, 23 May 2026 05:41:34 GMT</gdacs:todate>
          <guid isPermaLink="false">EQ1542046</guid>
          <geo:Point>
            <geo:lat>-47.488</geo:lat>
            <geo:long>99.9967</geo:long>
          </geo:Point>
        </item>
      </channel>
    </rss>
    """

    raw_sources = parse_gdacs_rss(xml, crawled_at="2026-05-23T00:00:00Z")

    assert len(raw_sources) == 1
    assert raw_sources[0].raw_id == "raw_gdacs_eq1542046"
    assert raw_sources[0].source_name == "GDACS"
    assert raw_sources[0].source_type == "rss"
    assert raw_sources[0].url == "https://www.gdacs.org/report.aspx?eventtype=EQ&eventid=1542046"
    assert raw_sources[0].published_at == "2026-05-23T06:00:52Z"
    assert raw_sources[0].raw_metadata["gdacs_event_type"] == "EQ"
    assert raw_sources[0].raw_metadata["lat"] == -47.488
    assert raw_sources[0].raw_metadata["lon"] == 99.9967


def test_gdacs_connector_recovers_complete_items_from_incomplete_read(monkeypatch) -> None:
    from app.services.connectors import gdacs as gdacs_connector

    partial_xml = b"""<?xml version="1.0" encoding="utf-8"?>
    <rss version="2.0" xmlns:geo="http://www.w3.org/2003/01/geo/wgs84_pos#">
      <channel>
        <item>
          <title>Green earthquake (Magnitude 5.8M, Depth:10km) in Gulf of Aden.</title>
          <description>An earthquake occurred in Gulf of Aden with Magnitude 5.8M.</description>
          <link>https://www.gdacs.org/report.aspx?eventtype=EQ&amp;eventid=1545000</link>
          <pubDate>Wed, 27 May 2026 06:00:52 GMT</pubDate>
          <guid>EQ1545000</guid>
          <geo:Point><geo:lat>12.4</geo:lat><geo:long>48.1</geo:long></geo:Point>
        </item>
    """

    class FakeResponse:
        def read(self):
            raise IncompleteRead(partial_xml, 25)

        def close(self):
            pass

    monkeypatch.setattr(gdacs_connector, "urlopen", lambda request, timeout: FakeResponse())

    raw_sources = gdacs_connector.fetch_gdacs_raw_sources(
        limit=1,
        crawled_at="2026-05-27T00:00:00Z",
    )

    assert len(raw_sources) == 1
    assert raw_sources[0].raw_id == "raw_gdacs_eq1545000"
    assert raw_sources[0].crawled_at == "2026-05-27T00:00:00Z"


def test_gdacs_raw_source_can_extract_candidate_from_coordinates() -> None:
    raw_source = parse_gdacs_rss(
        """<?xml version="1.0" encoding="utf-8"?>
        <rss version="2.0" xmlns:geo="http://www.w3.org/2003/01/geo/wgs84_pos#">
          <channel>
            <item>
              <title>Green earthquake (Magnitude 5.7M, Depth:10km) in Southeast Indian Ridge.</title>
              <description>An earthquake occurred in Southeast Indian Ridge with Magnitude 5.7M.</description>
              <link>https://www.gdacs.org/report.aspx?eventtype=EQ&amp;eventid=1542046</link>
              <pubDate>Sat, 23 May 2026 06:00:52 GMT</pubDate>
              <guid>EQ1542046</guid>
              <geo:Point><geo:lat>-47.488</geo:lat><geo:long>99.9967</geo:long></geo:Point>
            </item>
          </channel>
        </rss>
        """,
        crawled_at="2026-05-23T00:00:00Z",
    )[0]

    response = client.post("/v1/sources/extract", json=raw_source.model_dump(mode="json"))

    assert response.status_code == 200
    candidate = response.json()
    assert candidate["event"]["event_type"] == "earthquake"
    assert candidate["event"]["location_text"] == "GDACS earthquake epicenter"
    assert candidate["event"]["geometry"]["coordinates"] == [99.9967, -47.488]
    assert candidate["event"]["location_precision_level"] == "exact_coordinate"


def test_gdacs_connector_constant_points_to_public_rss() -> None:
    assert GDACS_RSS_URL == "https://www.gdacs.org/xml/rss.xml"
