"""
APScheduler configuration for automated alerts and cache refresh.
"""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from backend.database import get_settings
from backend.services.scanner_engine import SECTOR_UNIVERSE, scan_sector
from backend.services.email_service import send_alert_email, check_watchlist_movers

scheduler = BackgroundScheduler()


def alert_job():
    """Run the alert scan and send email."""
    print("Running scheduled alert job...")
    settings = get_settings()
    if settings.get("alert_enabled", "true") != "true":
        print("Alerts disabled. Skipping.")
        return

    buy_stocks = []
    sell_stocks = []
    for sector in SECTOR_UNIVERSE:
        try:
            stocks = scan_sector(sector)
            for s in stocks:
                if s["zone"] == "BUY":
                    buy_stocks.append(s)
                elif s["zone"] == "SELL":
                    sell_stocks.append(s)
        except Exception as e:
            print(f"Error scanning sector {sector}: {e}")

    movers = check_watchlist_movers()
    send_alert_email(buy_stocks, sell_stocks, movers)


def start_scheduler():
    """Start the background scheduler with alert jobs."""
    settings = get_settings()

    morning_time = settings.get("alert_morning_time", "09:00")
    afternoon_time = settings.get("alert_afternoon_time", "15:00")

    morning_h, morning_m = morning_time.split(":")
    afternoon_h, afternoon_m = afternoon_time.split(":")

    # Morning alert
    scheduler.add_job(
        alert_job,
        CronTrigger(hour=int(morning_h), minute=int(morning_m)),
        id="morning_alert",
        replace_existing=True,
    )

    # Afternoon alert
    scheduler.add_job(
        alert_job,
        CronTrigger(hour=int(afternoon_h), minute=int(afternoon_m)),
        id="afternoon_alert",
        replace_existing=True,
    )

    scheduler.start()
    print(f"Scheduler started. Alerts at {morning_time} and {afternoon_time}.")


def stop_scheduler():
    """Stop the scheduler."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
