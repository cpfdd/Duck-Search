import os
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status

from app.schemas import (
    DuckPoint,
    DuckPointCreateRequest,
    DuckPointPositionUpdateRequest,
    DuckSubmissionReviewRequest,
    DuckPointUpdateRequest,
    GeoEvent,
    RawSourceItem,
)
from app.services.duck_points import (
    DuckPointNotFoundError,
    create_duck_point,
    get_duck_point,
    list_public_duck_events,
    list_public_duck_points,
    load_duck_points,
    update_duck_point,
    update_duck_point_position,
)
from app.services.sources import (
    PublicSubmissionNotFoundError,
    list_public_clue_submissions,
    update_public_clue_submission_review,
)


router = APIRouter()


def require_duck_admin_token(
    authorization: Annotated[str | None, Header()] = None,
) -> None:
    expected_token = os.getenv("DUCK_ADMIN_TOKEN", "duck-search-admin").strip()
    provided_token = parse_authorization_token(authorization)

    if not expected_token or provided_token != expected_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Duck admin token is missing or invalid",
        )


def parse_authorization_token(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    if value.lower().startswith("bearer "):
        return value[7:].strip()
    return value


@router.get("/duck/points", response_model=list[DuckPoint])
def duck_points_index() -> list[DuckPoint]:
    return list_public_duck_points()


@router.get("/duck/events", response_model=list[GeoEvent])
def duck_events_index() -> list[GeoEvent]:
    return list_public_duck_events()


@router.get("/duck/admin/session")
def duck_admin_session(_: None = Depends(require_duck_admin_token)) -> dict[str, str]:
    return {"status": "ok"}


@router.get("/duck/admin/points", response_model=list[DuckPoint])
def duck_admin_points_index(_: None = Depends(require_duck_admin_token)) -> list[DuckPoint]:
    return load_duck_points()


@router.get("/duck/admin/submissions", response_model=list[RawSourceItem])
def duck_admin_submissions_index(_: None = Depends(require_duck_admin_token)) -> list[RawSourceItem]:
    return list_public_clue_submissions()


@router.patch("/duck/admin/submissions/{raw_id}", response_model=RawSourceItem)
def duck_admin_submission_update(
    raw_id: str,
    request: DuckSubmissionReviewRequest,
    _: None = Depends(require_duck_admin_token),
) -> RawSourceItem:
    try:
        return update_public_clue_submission_review(
            raw_id,
            review_status=request.review_status,
            review_note=request.review_note,
            related_point_id=request.related_point_id,
        )
    except PublicSubmissionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/duck/admin/points/{point_id}", response_model=DuckPoint)
def duck_admin_points_show(
    point_id: str,
    _: None = Depends(require_duck_admin_token),
) -> DuckPoint:
    point = get_duck_point(point_id)
    if point is None:
        raise HTTPException(status_code=404, detail="Duck point not found")
    return point


@router.post("/duck/admin/points", response_model=DuckPoint, status_code=201)
def duck_admin_points_create(
    request: DuckPointCreateRequest,
    _: None = Depends(require_duck_admin_token),
) -> DuckPoint:
    return create_duck_point(request)


@router.patch("/duck/admin/points/{point_id}", response_model=DuckPoint)
def duck_admin_points_update(
    point_id: str,
    request: DuckPointUpdateRequest,
    _: None = Depends(require_duck_admin_token),
) -> DuckPoint:
    try:
        return update_duck_point(point_id, request)
    except DuckPointNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/duck/admin/points/{point_id}/position", response_model=DuckPoint)
def duck_admin_points_position_update(
    point_id: str,
    request: DuckPointPositionUpdateRequest,
    _: None = Depends(require_duck_admin_token),
) -> DuckPoint:
    try:
        return update_duck_point_position(point_id, request)
    except DuckPointNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
