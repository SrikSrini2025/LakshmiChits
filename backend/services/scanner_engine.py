"""
Scanner engine: computes BUY/SELL/WATCH zone scores for stocks.
"""
from backend.services.cache_service import get_from_cache, save_to_cache
from backend.services.yfinance_service import fetch_stock_info, fetch_price_history, fetch_analyst_data
from backend.services.technicals import compute_technicals

# S&P 500 top 10 stocks by market cap per GICS sector
SECTOR_UNIVERSE = {
    "Technology": ["AAPL", "MSFT", "NVDA", "AVGO", "ORCL", "AMD", "QCOM", "TXN", "AMAT", "MU"],
    "Healthcare": ["UNH", "LLY", "JNJ", "ABBV", "MRK", "TMO", "ABT", "DHR", "BMY", "ISRG"],
    "Financials": ["BRK-B", "JPM", "V", "MA", "BAC", "WFC", "GS", "MS", "BLK", "SCHW"],
    "Consumer Discretionary": ["AMZN", "TSLA", "HD", "MCD", "NKE", "SBUX", "TJX", "BKNG", "LOW", "CMG"],
    "Consumer Staples": ["WMT", "PG", "KO", "PEP", "COST", "PM", "MO", "CL", "MDLZ", "KMB"],
    "Industrials": ["CAT", "DE", "HON", "UPS", "RTX", "LMT", "GE", "MMM", "FDX", "EMR"],
    "Energy": ["XOM", "CVX", "COP", "SLB", "EOG", "MPC", "PSX", "VLO", "OXY", "HES"],
    "Utilities": ["NEE", "DUK", "SO", "D", "AEP", "EXC", "SRE", "PEG", "ED", "ETR"],
    "Real Estate": ["PLD", "AMT", "EQIX", "CCI", "PSA", "O", "WELL", "AVB", "EQR", "DLR"],
    "Materials": ["LIN", "APD", "SHW", "FCX", "NEM", "ECL", "DD", "NUE", "VMC", "MLM"],
    "Communication Services": ["GOOGL", "META", "NFLX", "DIS", "CMCSA", "T", "VZ", "TMUS", "CHTR", "PARA"],
}


def get_sectors():
    """Return list of all sectors."""
    return list(SECTOR_UNIVERSE.keys())


def get_sector_tickers(sector: str):
    """Return tickers for a given sector."""
    return SECTOR_UNIVERSE.get(sector, [])


def compute_zone(info: dict, technicals: dict, analyst: dict) -> str:
    """
    Compute BUY/SELL/WATCH zone based on composite scoring.

    BUY: Strong fundamentals + not overbought + analyst buy
    SELL: Weak fundamentals + overbought/deteriorating + analyst sell
    WATCH: Mixed or insufficient signals
    """
    buy_score = 0
    sell_score = 0

    # --- Fundamental Signals ---
    roe = info.get("roe")
    if roe is not None:
        if roe > 0.15:
            buy_score += 2
        elif roe < 0.05:
            sell_score += 1

    fcf = info.get("free_cash_flow")
    if fcf is not None:
        if fcf > 0:
            buy_score += 1
        else:
            sell_score += 2

    de = info.get("debt_to_equity")
    if de is not None:
        if de < 100:
            buy_score += 1
        elif de > 200:
            sell_score += 1

    # --- Technical Signals ---
    rsi = technicals.get("rsi", {}).get("current")
    if rsi is not None:
        if 40 <= rsi <= 70:
            buy_score += 2
        elif rsi > 70:
            sell_score += 2
        elif rsi < 30:
            sell_score += 1  # Oversold can mean deteriorating

    macd_signal = technicals.get("macd", {}).get("signal", "neutral")
    if macd_signal == "bullish":
        buy_score += 1
    elif macd_signal == "bearish":
        sell_score += 1

    # --- Analyst Signals ---
    consensus = analyst.get("consensus", "Hold")
    if consensus in ["Strong Buy", "Buy"]:
        buy_score += 2
    elif consensus in ["Strong Sell", "Sell"]:
        sell_score += 2

    # --- Zone Decision ---
    if buy_score >= 5 and sell_score < 3:
        return "BUY"
    elif sell_score >= 4:
        return "SELL"
    else:
        return "WATCH"


def scan_stock(ticker: str, force_refresh: bool = False) -> dict:
    """Scan a single stock and return enriched data with zone classification."""
    # Try cache first
    if not force_refresh:
        cached = get_from_cache(ticker, "scan_result")
        if cached:
            return cached

    # Fetch fresh data
    info = fetch_stock_info(ticker)
    price_history = fetch_price_history(ticker)
    analyst = fetch_analyst_data(ticker)
    technicals = compute_technicals(
        price_history,
        info.get("fifty_two_week_high", 0),
        info.get("fifty_two_week_low", 0),
    )

    zone = compute_zone(info, technicals, analyst)

    result = {
        "ticker": info["ticker"],
        "company_name": info["company_name"],
        "current_price": info["current_price"],
        "price_change": info["price_change"],
        "market_cap": info["market_cap"],
        "sector": info["sector"],
        "pe_trailing": info["pe_trailing"],
        "eps_trailing": info["eps_trailing"],
        "roe": info["roe"],
        "debt_to_equity": info["debt_to_equity"],
        "free_cash_flow": info["free_cash_flow"],
        "rsi": technicals["rsi"]["current"],
        "macd_signal": technicals["macd"]["signal"],
        "analyst_consensus": analyst["consensus"],
        "zone": zone,
        "ob_os_flag": technicals["ob_os_flag"],
    }

    # Cache the scan result
    save_to_cache(ticker, "scan_result", result)
    # Also cache individual pieces for the detail view
    save_to_cache(ticker, "info", info)
    save_to_cache(ticker, "technicals", technicals)
    save_to_cache(ticker, "analyst", analyst)
    save_to_cache(ticker, "price", price_history[-60:] if len(price_history) > 60 else price_history)

    return result


def scan_sector(sector: str, force_refresh: bool = False) -> list:
    """Scan all stocks in a sector."""
    tickers = get_sector_tickers(sector)
    results = []
    for ticker in tickers:
        try:
            result = scan_stock(ticker, force_refresh)
            results.append(result)
        except Exception as e:
            print(f"Error scanning {ticker}: {e}")
            results.append({
                "ticker": ticker,
                "company_name": ticker,
                "current_price": 0,
                "price_change": 0,
                "market_cap": 0,
                "sector": sector,
                "pe_trailing": None,
                "eps_trailing": None,
                "roe": None,
                "debt_to_equity": None,
                "free_cash_flow": None,
                "rsi": None,
                "macd_signal": "neutral",
                "analyst_consensus": "N/A",
                "zone": "WATCH",
                "ob_os_flag": "neutral",
            })
    return results


def get_dashboard_summary(force_refresh: bool = False) -> dict:
    """Get dashboard summary: BUY/SELL counts & top signals across all sectors."""
    all_stocks = []
    for sector in SECTOR_UNIVERSE:
        stocks = scan_sector(sector, force_refresh)
        all_stocks.extend(stocks)

    buy_stocks = [s for s in all_stocks if s["zone"] == "BUY"]
    sell_stocks = [s for s in all_stocks if s["zone"] == "SELL"]

    return {
        "total_tracked": len(all_stocks),
        "total_buy": len(buy_stocks),
        "total_sell": len(sell_stocks),
        "top_buy": sorted(buy_stocks, key=lambda x: x.get("rsi") or 50)[:5],
        "top_sell": sorted(sell_stocks, key=lambda x: -(x.get("rsi") or 50))[:5],
    }
