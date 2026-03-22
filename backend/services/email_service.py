"""
Email alert service using SendGrid.
Sends BUY/SELL zone alerts and watchlist mover notifications.
"""
import os
from datetime import datetime
from dotenv import load_dotenv
from backend.database import get_settings, get_watchlists, get_watchlist_stocks, log_alert, get_last_zone, record_zone

load_dotenv()


def send_alert_email(buy_stocks: list, sell_stocks: list, watchlist_movers: list):
    """Send formatted HTML alert email via SendGrid."""
    settings = get_settings()
    if settings.get("alert_enabled", "true") != "true":
        print("Email alerts are disabled.")
        return False

    api_key = os.getenv("SENDGRID_API_KEY", "")
    from_email = os.getenv("ALERT_FROM_EMAIL", "")
    to_email = settings.get("alert_to_email", os.getenv("ALERT_TO_EMAIL", ""))

    if not api_key or api_key == "your_sendgrid_api_key":
        print("SendGrid API key not configured. Skipping email.")
        return False

    if not from_email or not to_email:
        print("Email addresses not configured. Skipping email.")
        return False

    now = datetime.now()
    period = "Morning" if now.hour < 12 else "Afternoon"
    subject = f"🪔 Lakshmi Chits Alert — {now.strftime('%Y-%m-%d')} {period}"

    html_content = _build_email_html(buy_stocks, sell_stocks, watchlist_movers, period)

    try:
        from sendgrid import SendGridAPIClient
        from sendgrid.helpers.mail import Mail

        message = Mail(
            from_email=from_email,
            to_emails=to_email,
            subject=subject,
            html_content=html_content,
        )
        sg = SendGridAPIClient(api_key)
        response = sg.send(message)
        print(f"Alert email sent. Status: {response.status_code}")
        log_alert("scheduled", f"Sent {period} alert. BUY: {len(buy_stocks)}, SELL: {len(sell_stocks)}")
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        log_alert("error", str(e))
        return False


def check_watchlist_movers() -> list:
    """Check if any watchlist stocks changed zone since last alert."""
    movers = []
    watchlists = get_watchlists()
    for wl in watchlists:
        stocks = get_watchlist_stocks(wl["id"])
        for stock in stocks:
            ticker = stock["ticker"]
            # Import here to avoid circular import
            from backend.services.scanner_engine import scan_stock
            try:
                scan_result = scan_stock(ticker)
                current_zone = scan_result.get("zone", "WATCH")
                last_zone = get_last_zone(ticker)

                if last_zone and last_zone != current_zone:
                    movers.append({
                        "ticker": ticker,
                        "watchlist": wl["name"],
                        "from_zone": last_zone,
                        "to_zone": current_zone,
                        "price": scan_result.get("current_price", 0),
                    })
                # Record current zone
                record_zone(ticker, current_zone)
            except Exception as e:
                print(f"Error checking mover {ticker}: {e}")
    return movers


def _build_email_html(buy_stocks: list, sell_stocks: list, watchlist_movers: list, period: str) -> str:
    """Build the HTML email content."""
    html = f"""
    <html>
    <head>
        <style>
            body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #1a1a2e; color: #e0e0e0; padding: 20px; }}
            .container {{ max-width: 700px; margin: 0 auto; background: #16213e; border-radius: 12px; padding: 24px; }}
            h1 {{ color: #ffd700; text-align: center; }}
            h2 {{ color: #daa520; border-bottom: 1px solid #333; padding-bottom: 8px; }}
            table {{ width: 100%; border-collapse: collapse; margin: 12px 0; }}
            th {{ background: #0f3460; color: #ffd700; padding: 10px; text-align: left; font-size: 13px; }}
            td {{ padding: 8px 10px; border-bottom: 1px solid #2a2a4a; font-size: 13px; }}
            .buy-row {{ background: rgba(0, 200, 83, 0.08); }}
            .sell-row {{ background: rgba(255, 82, 82, 0.08); }}
            .badge {{ display: inline-block; padding: 3px 10px; border-radius: 12px; font-weight: bold; font-size: 11px; }}
            .buy-badge {{ background: #00c853; color: #000; }}
            .sell-badge {{ background: #ff5252; color: #fff; }}
            .watch-badge {{ background: #ffab00; color: #000; }}
            .footer {{ text-align: center; margin-top: 24px; color: #666; font-size: 12px; }}
            .arrow {{ font-size: 16px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🪔 Lakshmi Chits — {period} Alert</h1>
            <p style="text-align:center; color:#aaa;">{datetime.now().strftime('%B %d, %Y %I:%M %p')}</p>
    """

    # BUY Zone Section
    if buy_stocks:
        html += '<h2>🟢 BUY Zone Stocks</h2>'
        html += '<table><tr><th>Ticker</th><th>Sector</th><th>Price</th><th>RSI</th><th>Reason</th></tr>'
        for s in buy_stocks:
            reason = _get_buy_reason(s)
            html += f'<tr class="buy-row"><td><strong>{s.get("ticker", "")}</strong></td>'
            html += f'<td>{s.get("sector", "N/A")}</td>'
            html += f'<td>${s.get("current_price", 0):,.2f}</td>'
            html += f'<td>{s.get("rsi", "N/A")}</td>'
            html += f'<td>{reason}</td></tr>'
        html += '</table>'
    else:
        html += '<h2>🟢 BUY Zone Stocks</h2><p style="color:#888;">No stocks in the BUY zone right now.</p>'

    # SELL Zone Section
    if sell_stocks:
        html += '<h2>🔴 SELL Zone Stocks</h2>'
        html += '<table><tr><th>Ticker</th><th>Sector</th><th>Price</th><th>RSI</th><th>Reason</th></tr>'
        for s in sell_stocks:
            reason = _get_sell_reason(s)
            html += f'<tr class="sell-row"><td><strong>{s.get("ticker", "")}</strong></td>'
            html += f'<td>{s.get("sector", "N/A")}</td>'
            html += f'<td>${s.get("current_price", 0):,.2f}</td>'
            html += f'<td>{s.get("rsi", "N/A")}</td>'
            html += f'<td>{reason}</td></tr>'
        html += '</table>'
    else:
        html += '<h2>🔴 SELL Zone Stocks</h2><p style="color:#888;">No stocks in the SELL zone right now.</p>'

    # Watchlist Movers
    if watchlist_movers:
        html += '<h2>📊 Watchlist Movers</h2>'
        html += '<table><tr><th>Ticker</th><th>Watchlist</th><th>Zone Change</th><th>Price</th></tr>'
        for m in watchlist_movers:
            from_badge = f'<span class="badge {m["from_zone"].lower()}-badge">{m["from_zone"]}</span>'
            to_badge = f'<span class="badge {m["to_zone"].lower()}-badge">{m["to_zone"]}</span>'
            html += f'<tr><td><strong>{m["ticker"]}</strong></td>'
            html += f'<td>{m["watchlist"]}</td>'
            html += f'<td>{from_badge} <span class="arrow">→</span> {to_badge}</td>'
            html += f'<td>${m.get("price", 0):,.2f}</td></tr>'
        html += '</table>'

    html += """
            <div class="footer">
                <p>Sent by Lakshmi Chits | Running locally on your machine</p>
            </div>
        </div>
    </body>
    </html>
    """
    return html


def _get_buy_reason(stock: dict) -> str:
    reasons = []
    roe = stock.get("roe")
    if roe and roe > 0.15:
        reasons.append(f"ROE {roe:.0%}")
    if stock.get("free_cash_flow") and stock["free_cash_flow"] > 0:
        reasons.append("FCF+")
    rsi = stock.get("rsi")
    if rsi and 40 <= rsi <= 70:
        reasons.append(f"RSI OK ({rsi})")
    if stock.get("analyst_consensus") in ["Buy", "Strong Buy"]:
        reasons.append(stock["analyst_consensus"])
    return ", ".join(reasons) if reasons else "Composite signal"


def _get_sell_reason(stock: dict) -> str:
    reasons = []
    if stock.get("free_cash_flow") and stock["free_cash_flow"] < 0:
        reasons.append("FCF-")
    de = stock.get("debt_to_equity")
    if de and de > 200:
        reasons.append(f"High D/E ({de:.0f})")
    rsi = stock.get("rsi")
    if rsi and rsi > 70:
        reasons.append(f"Overbought ({rsi})")
    elif rsi and rsi < 30:
        reasons.append(f"Oversold ({rsi})")
    if stock.get("analyst_consensus") in ["Sell", "Strong Sell"]:
        reasons.append(stock["analyst_consensus"])
    return ", ".join(reasons) if reasons else "Composite signal"
