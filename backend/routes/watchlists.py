"""
Watchlist CRUD API endpoints.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.database import (
    get_watchlists,
    create_watchlist,
    delete_watchlist,
    get_watchlist_stocks,
    add_stock_to_watchlist,
    remove_stock_from_watchlist,
)
from backend.services.scanner_engine import scan_stock

router = APIRouter(prefix="/api/watchlists", tags=["watchlists"])


class WatchlistCreate(BaseModel):
    name: str


class StockAdd(BaseModel):
    ticker: str


@router.get("")
def list_watchlists():
    """Get all watchlists."""
    return get_watchlists()


@router.post("")
def create_new_watchlist(data: WatchlistCreate):
    """Create a new watchlist."""
    result = create_watchlist(data.name.strip())
    if result is None:
        raise HTTPException(status_code=400, detail="Watchlist name already exists")
    return result


@router.delete("/{watchlist_id}")
def delete_existing_watchlist(watchlist_id: int):
    """Delete a watchlist."""
    delete_watchlist(watchlist_id)
    return {"status": "deleted"}


@router.get("/{watchlist_id}/stocks")
def get_stocks_in_watchlist(watchlist_id: int):
    """Get all stocks in a watchlist with enriched data."""
    stocks = get_watchlist_stocks(watchlist_id)
    enriched = []
    for stock in stocks:
        ticker = stock["ticker"]
        try:
            scan_result = scan_stock(ticker)
            scan_result["added_at"] = stock["added_at"]
            enriched.append(scan_result)
        except Exception:
            enriched.append({
                "ticker": ticker,
                "company_name": ticker,
                "current_price": 0,
                "price_change": 0,
                "pe_trailing": None,
                "rsi": None,
                "analyst_consensus": "N/A",
                "zone": "WATCH",
                "added_at": stock["added_at"],
            })
    return enriched


@router.post("/{watchlist_id}/stocks")
def add_stock(watchlist_id: int, data: StockAdd):
    """Add a stock to a watchlist."""
    success = add_stock_to_watchlist(watchlist_id, data.ticker.strip())
    if not success:
        raise HTTPException(status_code=400, detail="Stock already in watchlist")
    return {"status": "added", "ticker": data.ticker.upper()}


@router.delete("/{watchlist_id}/stocks/{ticker}")
def remove_stock(watchlist_id: int, ticker: str):
    """Remove a stock from a watchlist."""
    remove_stock_from_watchlist(watchlist_id, ticker)
    return {"status": "removed"}
