"""
Scanner engine API endpoints.
"""
from fastapi import APIRouter
from backend.services.scanner_engine import (
    get_sectors,
    scan_sector,
    get_dashboard_summary,
    SECTOR_UNIVERSE,
)
from backend.services.yfinance_service import fetch_market_indices

router = APIRouter(prefix="/api/scanner", tags=["scanner"])


@router.get("/sectors")
def list_sectors():
    """Get all available sectors."""
    return get_sectors()


@router.get("/sector/{sector}")
def scan_sector_stocks(sector: str, refresh: bool = False):
    """Get scanner results for a specific sector."""
    if sector not in SECTOR_UNIVERSE:
        return {"error": f"Unknown sector: {sector}", "stocks": []}
    stocks = scan_sector(sector, force_refresh=refresh)
    return {"sector": sector, "stocks": stocks}


@router.post("/refresh-all")
def refresh_all_sectors():
    """Force refresh all sector data."""
    results = {}
    for sector in SECTOR_UNIVERSE:
        stocks = scan_sector(sector, force_refresh=True)
        results[sector] = len(stocks)
    return {"status": "refreshed", "sectors": results}


@router.get("/summary")
def dashboard_summary():
    """Get dashboard summary with BUY/SELL counts and top signals."""
    summary = get_dashboard_summary()
    indices = fetch_market_indices()
    return {**summary, "market_indices": indices}
