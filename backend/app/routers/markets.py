from fastapi import APIRouter, HTTPException

from app.schemas import (
    MarketMatchRequest,
    MarketMatchResponse,
    PolymarketAnalysisResponse,
    PolymarketAnalyzeRequest,
)
from app.services.matcher import match_events_to_market
from app.services.polymarket import (
    PolymarketAPIError,
    PolymarketNotFoundError,
    PolymarketURLParseError,
    build_polymarket_market_analysis,
)
from app.services.store import list_events


router = APIRouter()


@router.post("/markets/match_events", response_model=MarketMatchResponse)
def match_market_events(request: MarketMatchRequest) -> MarketMatchResponse:
    events = list_events(limit=500)
    matched_events = match_events_to_market(
        events=events,
        market_question=request.market_question,
        tags=request.tags,
        min_relevance_score=request.min_relevance_score,
    )
    return MarketMatchResponse(
        market_question=request.market_question,
        matched_events=matched_events,
    )


@router.post("/markets/analyze_polymarket_link", response_model=PolymarketAnalysisResponse)
def analyze_polymarket_link(request: PolymarketAnalyzeRequest) -> PolymarketAnalysisResponse:
    events = list_events(limit=500)
    try:
        return build_polymarket_market_analysis(
            polymarket_url=request.polymarket_url,
            events=events,
            min_relevance_score=request.min_relevance_score,
        )
    except PolymarketURLParseError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except PolymarketNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except PolymarketAPIError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
