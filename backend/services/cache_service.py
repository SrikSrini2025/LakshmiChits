"""
Cache service with TTL-based expiration for stock data.
"""
from datetime import datetime, timedelta
from backend.database import get_cached_data, set_cached_data, clear_cache as db_clear_cache

# TTL rules in minutes
TTL_RULES = {
    "price": 15,
    "technicals": 15,
    "fundamentals": 1440,  # 24 hours
    "analyst": 1440,
    "news": 30,
    "info": 1440,
}


def is_cache_valid(ticker: str, data_type: str) -> bool:
    """Check if cached data exists and is still within TTL."""
    cached = get_cached_data(ticker, data_type)
    if not cached:
        return False
    updated_at = datetime.fromisoformat(cached["updated_at"])
    ttl_minutes = TTL_RULES.get(data_type, 60)
    return datetime.now() - updated_at < timedelta(minutes=ttl_minutes)


def get_from_cache(ticker: str, data_type: str):
    """Get data from cache if valid, else return None."""
    if is_cache_valid(ticker, data_type):
        cached = get_cached_data(ticker, data_type)
        return cached["data"] if cached else None
    return None


def save_to_cache(ticker: str, data_type: str, data: dict):
    """Save data to cache."""
    set_cached_data(ticker, data_type, data)


def get_cache_age(ticker: str, data_type: str) -> str:
    """Get human-readable cache age."""
    cached = get_cached_data(ticker, data_type)
    if not cached:
        return "Never"
    updated_at = datetime.fromisoformat(cached["updated_at"])
    diff = datetime.now() - updated_at
    minutes = int(diff.total_seconds() / 60)
    if minutes < 1:
        return "Just now"
    elif minutes < 60:
        return f"{minutes}m ago"
    elif minutes < 1440:
        return f"{minutes // 60}h ago"
    else:
        return f"{minutes // 1440}d ago"


def clear_all_cache():
    """Clear all cached data."""
    db_clear_cache()
