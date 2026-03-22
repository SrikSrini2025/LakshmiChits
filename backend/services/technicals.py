"""
Technical indicators computation using the ta library.
RSI, MACD, Fibonacci, Support/Resistance, Volume Profile.
"""
import pandas as pd
import ta


def compute_technicals(price_history: list, high_52w: float, low_52w: float) -> dict:
    """Compute all technical indicators from price history data."""
    if not price_history or len(price_history) < 30:
        return _empty_technicals()

    df = pd.DataFrame(price_history)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    rsi_data = _compute_rsi(df)
    macd_data = _compute_macd(df)
    support_resistance = _compute_support_resistance(df)
    fib_levels = _compute_fibonacci(high_52w, low_52w)
    volume_profile = _compute_volume_profile(df)

    # Overbought/Oversold flags
    current_rsi = rsi_data["current"]
    ob_os_flag = "neutral"
    if current_rsi and current_rsi > 70:
        ob_os_flag = "overbought"
    elif current_rsi and current_rsi < 30:
        ob_os_flag = "oversold"

    return {
        "rsi": rsi_data,
        "macd": macd_data,
        "support_resistance": support_resistance,
        "fibonacci": fib_levels,
        "volume_profile": volume_profile,
        "ob_os_flag": ob_os_flag,
    }


def _compute_rsi(df: pd.DataFrame) -> dict:
    """Compute 14-day RSI."""
    try:
        rsi_series = ta.momentum.RSIIndicator(close=df["close"], window=14).rsi()
        current = round(float(rsi_series.iloc[-1]), 2) if not rsi_series.empty and pd.notna(rsi_series.iloc[-1]) else None
        history = []
        for i, (idx, row) in enumerate(df.iterrows()):
            if i >= len(rsi_series):
                break
            val = rsi_series.iloc[i]
            if pd.notna(val):
                history.append({"date": row["date"].strftime("%Y-%m-%d"), "value": round(float(val), 2)})
        return {"current": current, "history": history[-60:]}  # Last 60 days
    except Exception:
        return {"current": None, "history": []}


def _compute_macd(df: pd.DataFrame) -> dict:
    """Compute MACD (12/26/9)."""
    try:
        macd_indicator = ta.trend.MACD(close=df["close"], window_slow=26, window_fast=12, window_sign=9)
        macd_line = macd_indicator.macd()
        signal_line = macd_indicator.macd_signal()
        histogram = macd_indicator.macd_diff()

        current_macd = round(float(macd_line.iloc[-1]), 4) if pd.notna(macd_line.iloc[-1]) else None
        current_signal = round(float(signal_line.iloc[-1]), 4) if pd.notna(signal_line.iloc[-1]) else None
        current_hist = round(float(histogram.iloc[-1]), 4) if pd.notna(histogram.iloc[-1]) else None

        # Signal: bullish if MACD > Signal, bearish otherwise
        signal = "neutral"
        if current_macd is not None and current_signal is not None:
            signal = "bullish" if current_macd > current_signal else "bearish"

        history = []
        for i in range(max(0, len(df) - 60), len(df)):
            date_str = df.iloc[i]["date"].strftime("%Y-%m-%d") if hasattr(df.iloc[i]["date"], "strftime") else str(df.iloc[i]["date"])
            m = round(float(macd_line.iloc[i]), 4) if pd.notna(macd_line.iloc[i]) else None
            s = round(float(signal_line.iloc[i]), 4) if pd.notna(signal_line.iloc[i]) else None
            h = round(float(histogram.iloc[i]), 4) if pd.notna(histogram.iloc[i]) else None
            if m is not None:
                history.append({"date": date_str, "macd": m, "signal": s, "histogram": h})

        return {
            "current_macd": current_macd,
            "current_signal": current_signal,
            "current_histogram": current_hist,
            "signal": signal,
            "history": history,
        }
    except Exception:
        return {"current_macd": None, "current_signal": None, "current_histogram": None, "signal": "neutral", "history": []}


def _compute_support_resistance(df: pd.DataFrame) -> dict:
    """Compute support and resistance levels using pivot points."""
    try:
        recent = df.tail(20)
        high = float(recent["high"].max())
        low = float(recent["low"].min())
        close = float(df.iloc[-1]["close"])

        pivot = (high + low + close) / 3
        r1 = 2 * pivot - low
        r2 = pivot + (high - low)
        s1 = 2 * pivot - high
        s2 = pivot - (high - low)

        return {
            "pivot": round(pivot, 2),
            "r1": round(r1, 2),
            "r2": round(r2, 2),
            "s1": round(s1, 2),
            "s2": round(s2, 2),
        }
    except Exception:
        return {"pivot": 0, "r1": 0, "r2": 0, "s1": 0, "s2": 0}


def _compute_fibonacci(high_52w: float, low_52w: float) -> dict:
    """Compute Fibonacci retracement levels from 52-week high/low."""
    if not high_52w or not low_52w or high_52w <= low_52w:
        return {"levels": []}

    diff = high_52w - low_52w
    levels = {
        "0%": round(high_52w, 2),
        "23.6%": round(high_52w - diff * 0.236, 2),
        "38.2%": round(high_52w - diff * 0.382, 2),
        "50%": round(high_52w - diff * 0.5, 2),
        "61.8%": round(high_52w - diff * 0.618, 2),
        "100%": round(low_52w, 2),
    }
    return {"levels": levels, "high": high_52w, "low": low_52w}


def _compute_volume_profile(df: pd.DataFrame) -> dict:
    """Compute volume profile: today's volume vs 30-day average."""
    try:
        today_vol = int(df.iloc[-1]["volume"])
        avg_30 = int(df.tail(30)["volume"].mean())
        relative = round(today_vol / avg_30, 2) if avg_30 > 0 else 0
        return {
            "today_volume": today_vol,
            "avg_30_volume": avg_30,
            "relative_volume": relative,
        }
    except Exception:
        return {"today_volume": 0, "avg_30_volume": 0, "relative_volume": 0}


def _empty_technicals() -> dict:
    return {
        "rsi": {"current": None, "history": []},
        "macd": {"current_macd": None, "current_signal": None, "current_histogram": None, "signal": "neutral", "history": []},
        "support_resistance": {"pivot": 0, "r1": 0, "r2": 0, "s1": 0, "s2": 0},
        "fibonacci": {"levels": []},
        "volume_profile": {"today_volume": 0, "avg_30_volume": 0, "relative_volume": 0},
        "ob_os_flag": "neutral",
    }
