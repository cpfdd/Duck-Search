from fastapi import APIRouter

from app.schemas import SystemStatus
from app.services.system_status import build_system_status


router = APIRouter()


@router.get("/system/status", response_model=SystemStatus)
def system_status() -> SystemStatus:
    return build_system_status()
