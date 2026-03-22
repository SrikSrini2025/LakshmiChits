"""
Settings API endpoints.
"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from backend.database import get_settings, update_setting
from backend.services.cache_service import clear_all_cache

router = APIRouter(prefix="/api/settings", tags=["settings"])


class SettingsUpdate(BaseModel):
    alert_enabled: Optional[str] = None
    alert_morning_time: Optional[str] = None
    alert_afternoon_time: Optional[str] = None
    alert_to_email: Optional[str] = None
    default_sector: Optional[str] = None
    default_chart_timeframe: Optional[str] = None


@router.get("")
def read_settings():
    """Get all app settings."""
    return get_settings()


@router.put("")
def write_settings(data: SettingsUpdate):
    """Update app settings."""
    updates = data.model_dump(exclude_none=True)
    for key, value in updates.items():
        update_setting(key, str(value))
    return get_settings()


@router.post("/clear-cache")
def clear_cache():
    """Clear all cached stock data."""
    clear_all_cache()
    return {"status": "cache_cleared"}
