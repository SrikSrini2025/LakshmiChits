"""
Email alert API endpoints.
"""
from fastapi import APIRouter
from backend.services.scanner_engine import SECTOR_UNIVERSE, scan_sector
from backend.services.email_service import send_alert_email, check_watchlist_movers

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.post("/send-now")
def send_manual_alert():
    """Manually trigger an alert email."""
    buy_stocks = []
    sell_stocks = []
    for sector in SECTOR_UNIVERSE:
        stocks = scan_sector(sector)
        for s in stocks:
            if s["zone"] == "BUY":
                buy_stocks.append(s)
            elif s["zone"] == "SELL":
                sell_stocks.append(s)

    movers = check_watchlist_movers()
    success = send_alert_email(buy_stocks, sell_stocks, movers)
    return {
        "status": "sent" if success else "skipped",
        "buy_count": len(buy_stocks),
        "sell_count": len(sell_stocks),
        "movers_count": len(movers),
    }
