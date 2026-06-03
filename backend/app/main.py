from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import audit, duck, events, markets, objects, research, sources, system


app = FastAPI(
    title="Duck-Search API",
    version="0.1.0",
    description=(
        "Structured geolocated event signals for prediction-market research "
        "and event-driven analysis."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "duck-search"}


app.include_router(events.router, prefix="/v1", tags=["events"])
app.include_router(duck.router, prefix="/v1", tags=["duck"])
app.include_router(audit.router, prefix="/v1", tags=["audit"])
app.include_router(markets.router, prefix="/v1", tags=["markets"])
app.include_router(objects.router, prefix="/v1", tags=["objects"])
app.include_router(research.router, prefix="/v1", tags=["research"])
app.include_router(sources.router, prefix="/v1", tags=["sources"])
app.include_router(system.router, prefix="/v1", tags=["system"])
