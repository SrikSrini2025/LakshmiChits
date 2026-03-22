"""
Yahoo Finance data fetching service.
All stock data retrieval logic using yfinance.
"""
import yfinance as yf
import pandas as pd
from datetime import datetime


def fetch_stock_info(ticker: str) -> dict:
    """Fetch basic stock info and key metrics."""
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        return {
            "ticker": ticker.upper(),
            "company_name": info.get("longName", info.get("shortName", ticker)),
            "sector": info.get("sector", "N/A"),
            "industry": info.get("industry", "N/A"),
            "current_price": info.get("currentPrice", info.get("regularMarketPrice", 0)),
            "previous_close": info.get("previousClose", 0),
            "market_cap": info.get("marketCap", 0),
            "fifty_two_week_high": info.get("fiftyTwoWeekHigh", 0),
            "fifty_two_week_low": info.get("fiftyTwoWeekLow", 0),
            "beta": info.get("beta", 0),
            "volume": info.get("volume", 0),
            "avg_volume": info.get("averageVolume", 0),
            "eps_trailing": info.get("trailingEps", None),
            "eps_forward": info.get("forwardEps", None),
            "pe_trailing": info.get("trailingPE", None),
            "pe_forward": info.get("forwardPE", None),
            "roe": info.get("returnOnEquity", None),
            "debt_to_equity": info.get("debtToEquity", None),
            "free_cash_flow": info.get("freeCashflow", None),
            "dividend_yield": info.get("dividendYield", None),
            "price_change": _calc_change(
                info.get("currentPrice", info.get("regularMarketPrice", 0)),
                info.get("previousClose", 0),
            ),
            "exchange": info.get("exchange", ""),
            "quote_type": info.get("quoteType", ""),
        }
    except Exception as e:
        print(f"Error fetching info for {ticker}: {e}")
        return _empty_info(ticker)


def _calc_change(current, previous):
    """Calculate percentage change."""
    if previous and previous > 0:
        return round(((current - previous) / previous) * 100, 2)
    return 0


def _empty_info(ticker: str) -> dict:
    return {
        "ticker": ticker.upper(),
        "company_name": ticker,
        "sector": "N/A",
        "industry": "N/A",
        "current_price": 0,
        "previous_close": 0,
        "market_cap": 0,
        "fifty_two_week_high": 0,
        "fifty_two_week_low": 0,
        "beta": 0,
        "volume": 0,
        "avg_volume": 0,
        "eps_trailing": None,
        "eps_forward": None,
        "pe_trailing": None,
        "pe_forward": None,
        "roe": None,
        "debt_to_equity": None,
        "free_cash_flow": None,
        "dividend_yield": None,
        "price_change": 0,
        "exchange": "",
        "quote_type": "",
    }


def fetch_fundamentals(ticker: str) -> dict:
    """Fetch income statement, balance sheet, and cash flow data."""
    try:
        stock = yf.Ticker(ticker)

        # Income Statement (quarterly)
        income_q = stock.quarterly_income_stmt
        income_data = _df_to_dict(income_q, [
            "Total Revenue", "Net Income", "Basic EPS", "Operating Income", "Gross Profit"
        ])

        # Balance Sheet (quarterly)
        balance_q = stock.quarterly_balance_sheet
        balance_data = _df_to_dict(balance_q, [
            "Total Assets", "Total Liabilities Net Minority Interest",
            "Stockholders Equity", "Total Debt"
        ])

        # Cash Flow (quarterly)
        cashflow_q = stock.quarterly_cashflow
        cashflow_data = _df_to_dict(cashflow_q, [
            "Operating Cash Flow", "Free Cash Flow", "Capital Expenditure"
        ])

        return {
            "income_statement": income_data,
            "balance_sheet": balance_data,
            "cash_flow": cashflow_data,
        }
    except Exception as e:
        print(f"Error fetching fundamentals for {ticker}: {e}")
        return {"income_statement": [], "balance_sheet": [], "cash_flow": []}


def _df_to_dict(df: pd.DataFrame, rows_of_interest: list) -> list:
    """Convert financial DataFrame to a list of quarterly dicts."""
    if df is None or df.empty:
        return []
    result = []
    # Take last 4 quarters
    cols = df.columns[:4]
    for col in cols:
        quarter_data = {"period": col.strftime("%Y-%m-%d") if hasattr(col, "strftime") else str(col)}
        for row_name in rows_of_interest:
            try:
                val = df.loc[row_name, col] if row_name in df.index else None
                if pd.notna(val):
                    quarter_data[row_name] = float(val)
                else:
                    quarter_data[row_name] = None
            except (KeyError, TypeError):
                quarter_data[row_name] = None
        result.append(quarter_data)
    return result


def fetch_price_history(ticker: str, period: str = "1y", interval: str = "1d") -> list:
    """Fetch historical price data for technical analysis."""
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period=period, interval=interval)
        if hist.empty:
            return []
        records = []
        for idx, row in hist.iterrows():
            records.append({
                "date": idx.strftime("%Y-%m-%d"),
                "open": round(float(row["Open"]), 2),
                "high": round(float(row["High"]), 2),
                "low": round(float(row["Low"]), 2),
                "close": round(float(row["Close"]), 2),
                "volume": int(row["Volume"]),
            })
        return records
    except Exception as e:
        print(f"Error fetching price history for {ticker}: {e}")
        return []


def fetch_analyst_data(ticker: str) -> dict:
    """Fetch analyst recommendations and price targets."""
    try:
        stock = yf.Ticker(ticker)
        info = stock.info

        # Price targets
        target_low = info.get("targetLowPrice", None)
        target_mean = info.get("targetMeanPrice", None)
        target_high = info.get("targetHighPrice", None)
        num_analysts = info.get("numberOfAnalystOpinions", 0)

        # Recommendation
        recommendation = info.get("recommendationKey", "hold")
        recommendation_mean = info.get("recommendationMean", 3.0)

        # Map recommendation to standard labels
        rec_map = {
            "strong_buy": "Strong Buy",
            "buy": "Buy",
            "hold": "Hold",
            "sell": "Sell",
            "strong_sell": "Strong Sell",
        }
        consensus = rec_map.get(recommendation, "Hold")

        return {
            "consensus": consensus,
            "recommendation_key": recommendation,
            "recommendation_mean": recommendation_mean,
            "target_low": target_low,
            "target_mean": target_mean,
            "target_high": target_high,
            "num_analysts": num_analysts,
        }
    except Exception as e:
        print(f"Error fetching analyst data for {ticker}: {e}")
        return {
            "consensus": "N/A",
            "recommendation_key": "none",
            "recommendation_mean": None,
            "target_low": None,
            "target_mean": None,
            "target_high": None,
            "num_analysts": 0,
        }


def fetch_analyst_recommendations(ticker: str) -> list:
    """Fetch individual analyst upgrades/downgrades for a stock."""
    try:
        stock = yf.Ticker(ticker)
        upgrades = stock.upgrades_downgrades
        if upgrades is None or upgrades.empty:
            return []

        results = []
        # Take the most recent 20 actions
        recent = upgrades.head(20)
        for idx, row in recent.iterrows():
            date_str = idx.strftime("%Y-%m-%d") if hasattr(idx, "strftime") else str(idx)
            results.append({
                "date": date_str,
                "firm": str(row.get("Firm", "Unknown")),
                "to_grade": str(row.get("ToGrade", "N/A")),
                "from_grade": str(row.get("FromGrade", "")),
                "action": str(row.get("Action", "init")),
            })
        return results
    except Exception as e:
        print(f"Error fetching analyst recommendations for {ticker}: {e}")
        return []


def fetch_news(ticker: str) -> list:
    """Fetch latest news headlines for a stock."""
    try:
        stock = yf.Ticker(ticker)
        news_items = stock.news
        if not news_items:
            return []

        result = []
        for item in news_items[:5]:
            content = item.get("content", {})
            published = content.get("pubDate", "")
            time_ago = _time_ago(published) if published else "Unknown"

            result.append({
                "title": content.get("title", "No title"),
                "source": content.get("provider", {}).get("displayName", "Unknown"),
                "link": content.get("canonicalUrl", {}).get("url", "#"),
                "published": published,
                "time_ago": time_ago,
            })
        return result
    except Exception as e:
        print(f"Error fetching news for {ticker}: {e}")
        return []


def _time_ago(date_str: str) -> str:
    """Convert a date string to a 'time ago' format."""
    try:
        dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        now = datetime.now(dt.tzinfo)
        diff = now - dt
        minutes = int(diff.total_seconds() / 60)
        if minutes < 1:
            return "Just now"
        elif minutes < 60:
            return f"{minutes}m ago"
        elif minutes < 1440:
            return f"{minutes // 60}h ago"
        else:
            return f"{minutes // 1440}d ago"
    except Exception:
        return "Unknown"


def fetch_market_indices() -> list:
    """Fetch S&P 500, NASDAQ, and DOW performance for dashboard."""
    indices = [
        {"symbol": "^GSPC", "name": "S&P 500"},
        {"symbol": "^IXIC", "name": "NASDAQ"},
        {"symbol": "^DJI", "name": "DOW Jones"},
    ]
    result = []
    for idx_info in indices:
        try:
            ticker = yf.Ticker(idx_info["symbol"])
            info = ticker.info
            price = info.get("regularMarketPrice", info.get("previousClose", 0))
            prev = info.get("previousClose", 0)
            change = _calc_change(price, prev) if prev else 0
            result.append({
                "symbol": idx_info["symbol"],
                "name": idx_info["name"],
                "price": round(price, 2) if price else 0,
                "change": change,
            })
        except Exception:
            result.append({
                "symbol": idx_info["symbol"],
                "name": idx_info["name"],
                "price": 0,
                "change": 0,
            })
    return result
