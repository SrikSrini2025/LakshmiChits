# 🪔 Lakshmi Chits — Stock Intelligence Platform

A personal stock intelligence and fundamental analysis platform that runs locally in your browser. Features S&P 500 sector scanning with BUY/SELL/WATCH zone classification, watchlists, TradingView charts, technical indicators, and automated email alerts.

## ✨ Features

- **Dashboard** — Market overview, BUY/SELL signal counts, top signals across all sectors
- **Sector Scanner** — 11 GICS sectors, top 10 stocks each, with composite zone scoring
- **Stock Detail View** — TradingView candlestick chart, key metrics, technicals (RSI, MACD, S/R, Fibonacci), analyst ratings, fundamentals, news
- **Watchlists** — Multiple named watchlists (default: My Personal, For IRA, For Roth), add any ticker
- **News Feed** — Aggregated headlines across tracked stocks
- **Email Alerts** — Automated 9AM/3PM alerts via SendGrid with BUY/SELL zones and watchlist movers
- **Data Caching** — Firebase-backed with TTL (15min prices, 24h fundamentals, 30min news)

## 🚀 Quick Start

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables (Optional but recommended)

```bash
cp .env.example .env
# Edit .env with your SendGrid credentials (for alerts)
# And add FIREBASE_CREDENTIALS pointing to your Firebase Service Account JSON file/string.
```

### 3. Launch the App

**Windows:**
```bash
start.bat
```

**Mac/Linux:**
```bash
chmod +x start.sh
./start.sh
```

**Or directly:**
```bash
python -m backend.main
```

### 4. Open in Browser

Navigate to **http://localhost:8000** in Chrome.

## 📁 Project Structure

```
LakshmiChits/
├── backend/
│   ├── main.py              # FastAPI app entry point
│   ├── database.py          # Firebase Firestore setup & operations
│   ├── scheduler.py         # APScheduler for alerts
│   ├── routes/
│   │   ├── stocks.py        # Stock data endpoints
│   │   ├── watchlists.py    # Watchlist CRUD
│   │   ├── scanner.py       # Scanner engine endpoints
│   │   ├── alerts.py        # Email alert endpoints
│   │   └── settings.py      # App settings
│   └── services/
│       ├── yfinance_service.py   # Yahoo Finance data fetching
│       ├── technicals.py         # RSI, MACD, Fibonacci, S/R
│       ├── scanner_engine.py     # BUY/SELL/WATCH scoring
│       ├── email_service.py      # SendGrid email formatting
│       └── cache_service.py      # TTL-based caching
├── frontend/
│   └── dist/
│       ├── index.html        # Main SPA page
│       └── static/
│           ├── css/app.css   # Premium dark gold theme
│           └── js/
│               ├── api.js    # API client
│               └── app.js    # Application logic
├── requirements.txt
├── .env.example
├── start.bat / start.sh
└── README.md
```

## 🎨 Theme

Deep navy background with gold/saffron accents — inspired by Lakshmi's color palette. Clean, professional financial dashboard aesthetic.

## 📊 Data Source

All data from **Yahoo Finance** via the `yfinance` Python library. Internet connection required for live data and TradingView charts.

## ⚙️ Tech Stack

- **Backend:** Python FastAPI + Firebase Firestore + APScheduler
- **Frontend:** Vanilla HTML/CSS/JS (no build step needed)
- **Data:** yfinance + ta library for technicals
- **Charts:** TradingView embedded widget
- **Alerts:** SendGrid API
