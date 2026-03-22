"""
Stock data API endpoints.
"""
from fastapi import APIRouter, HTTPException
from backend.services.cache_service import get_from_cache, save_to_cache, get_cache_age
from backend.services.yfinance_service import (
    fetch_stock_info,
    fetch_fundamentals,
    fetch_price_history,
    fetch_analyst_data,
    fetch_news,
)
from backend.services.technicals import compute_technicals

router = APIRouter(prefix="/api/stocks", tags=["stocks"])


@router.get("/{ticker}")
def get_stock_detail(ticker: str):
    """Get full stock detail data for the detail view."""
    ticker = ticker.upper()

    # Try cached info
    info = get_from_cache(ticker, "info")
    if not info:
        info = fetch_stock_info(ticker)
        save_to_cache(ticker, "info", info)

    # Fundamentals
    fundamentals = get_from_cache(ticker, "fundamentals")
    if not fundamentals:
        fundamentals = fetch_fundamentals(ticker)
        save_to_cache(ticker, "fundamentals", fundamentals)

    # Price history
    price_history = get_from_cache(ticker, "price")
    if not price_history:
        price_history = fetch_price_history(ticker)
        save_to_cache(ticker, "price", price_history)

    # Technicals
    technicals = get_from_cache(ticker, "technicals")
    if not technicals:
        technicals = compute_technicals(
            price_history,
            info.get("fifty_two_week_high", 0),
            info.get("fifty_two_week_low", 0),
        )
        save_to_cache(ticker, "technicals", technicals)

    # Analyst data
    analyst = get_from_cache(ticker, "analyst")
    if not analyst:
        analyst = fetch_analyst_data(ticker)
        save_to_cache(ticker, "analyst", analyst)

    # News
    news = get_from_cache(ticker, "news")
    if not news:
        news = fetch_news(ticker)
        save_to_cache(ticker, "news", news)

    # Determine exchange prefix for TradingView
    exchange = info.get("exchange", "")
    tv_exchange = _map_exchange(exchange)

    return {
        "info": info,
        "fundamentals": fundamentals,
        "technicals": technicals,
        "analyst": analyst,
        "news": news,
        "tradingview_symbol": f"{tv_exchange}:{ticker}" if tv_exchange else ticker,
        "last_updated": {
            "info": get_cache_age(ticker, "info"),
            "fundamentals": get_cache_age(ticker, "fundamentals"),
            "technicals": get_cache_age(ticker, "technicals"),
            "news": get_cache_age(ticker, "news"),
        },
    }


@router.post("/{ticker}/refresh")
def refresh_stock(ticker: str):
    """Force refresh all data for a stock."""
    ticker = ticker.upper()

    info = fetch_stock_info(ticker)
    save_to_cache(ticker, "info", info)

    fundamentals = fetch_fundamentals(ticker)
    save_to_cache(ticker, "fundamentals", fundamentals)

    price_history = fetch_price_history(ticker)
    save_to_cache(ticker, "price", price_history)

    technicals = compute_technicals(
        price_history,
        info.get("fifty_two_week_high", 0),
        info.get("fifty_two_week_low", 0),
    )
    save_to_cache(ticker, "technicals", technicals)

    analyst = fetch_analyst_data(ticker)
    save_to_cache(ticker, "analyst", analyst)

    news = fetch_news(ticker)
    save_to_cache(ticker, "news", news)

    return {"status": "refreshed", "ticker": ticker}


def _map_exchange(exchange: str) -> str:
    """Map yfinance exchange to TradingView exchange prefix."""
    mapping = {
        "NMS": "NASDAQ",
        "NYQ": "NYSE",
        "NGM": "NASDAQ",
        "NCM": "NASDAQ",
        "PCX": "AMEX",
        "ASE": "AMEX",
        "BTS": "NYSE",
        "NYSE": "NYSE",
        "NASDAQ": "NASDAQ",
    }
    return mapping.get(exchange, "NYSE")
