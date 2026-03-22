"""
Firebase Firestore setup and operations for Lakshmi Chits.
"""
import os
import json
from datetime import datetime
import firebase_admin
from firebase_admin import credentials, firestore
from dotenv import load_dotenv

load_dotenv()

db = None

def get_db():
    return db

def init_db():
    """Initialize Firebase Admin and seed default data."""
    global db
    if not firebase_admin._apps:
        cred_path = os.getenv("FIREBASE_CREDENTIALS")
        if cred_path:
            try:
                if cred_path.strip().startswith("{"):
                    cred_dict = json.loads(cred_path)
                    cred = credentials.Certificate(cred_dict)
                else:
                    if not os.path.exists(cred_path):
                        print(f"WARNING: FIREBASE_CREDENTIALS path '{cred_path}' does not exist.")
                        return
                    cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred)
            except Exception as e:
                print(f"ERROR initializing Firebase: {e}")
                return
        else:
            print("WARNING: FIREBASE_CREDENTIALS not found in environment.")
            return
            
    db = firestore.client()

    # Seed default watchlists
    watchlists_ref = db.collection("watchlists")
    default_watchlists = ["My Personal", "For IRA", "For Roth"]
    existing_docs = watchlists_ref.stream()
    existing_names = [doc.to_dict().get("name") for doc in existing_docs]
    
    for name in default_watchlists:
        if name not in existing_names:
            watchlists_ref.add({
                "name": name,
                "created_at": datetime.now().isoformat(),
                "stocks": []
            })

    # Seed default settings
    settings_ref = db.collection("settings").document("app_settings")
    settings_doc = settings_ref.get()
    default_settings = {
        "alert_enabled": "true",
        "alert_morning_time": "09:00",
        "alert_afternoon_time": "15:00",
        "default_sector": "Technology",
        "default_chart_timeframe": "1D",
    }
    
    if not settings_doc.exists:
        settings_ref.set(default_settings)
    else:
        current = settings_doc.to_dict() or {}
        updates = {k: v for k, v in default_settings.items() if k not in current}
        if updates:
            settings_ref.update(updates)


# --- Watchlist operations ---

def get_watchlists():
    if not db: return []
    docs = db.collection("watchlists").order_by("created_at").stream()
    result = []
    for doc in docs:
        data = doc.to_dict()
        result.append({
            "id": doc.id,
            "name": data.get("name"),
            "created_at": data.get("created_at"),
            "stock_count": len(data.get("stocks", [])),
        })
    return result

def create_watchlist(name: str):
    if not db: return None
    watchlists_ref = db.collection("watchlists")
    # Check if name exists
    existing = watchlists_ref.where("name", "==", name).limit(1).get()
    if existing:
        return None
        
    created_at = datetime.now().isoformat()
    _, doc_ref = watchlists_ref.add({
        "name": name,
        "created_at": created_at,
        "stocks": []
    })
    return {"id": doc_ref.id, "name": name, "created_at": created_at}

def delete_watchlist(watchlist_id: str):
    if not db: return
    db.collection("watchlists").document(watchlist_id).delete()

def get_watchlist_stocks(watchlist_id: str):
    if not db: return []
    doc = db.collection("watchlists").document(watchlist_id).get()
    if doc.exists:
        stocks = doc.to_dict().get("stocks", [])
        # Sort by added_at descending
        return sorted(stocks, key=lambda x: x.get("added_at", ""), reverse=True)
    return []

def add_stock_to_watchlist(watchlist_id: str, ticker: str):
    if not db: return False
    doc_ref = db.collection("watchlists").document(watchlist_id)
    doc = doc_ref.get()
    
    if doc.exists:
        data = doc.to_dict()
        stocks = data.get("stocks", [])
        ticker = ticker.upper()
        
        # Check if already exists
        if any(s.get("ticker") == ticker for s in stocks):
            return False
            
        stocks.append({
            "ticker": ticker,
            "added_at": datetime.now().isoformat()
        })
        doc_ref.update({"stocks": stocks})
        return True
    return False

def remove_stock_from_watchlist(watchlist_id: str, ticker: str):
    if not db: return
    doc_ref = db.collection("watchlists").document(watchlist_id)
    doc = doc_ref.get()
    
    if doc.exists:
        data = doc.to_dict()
        stocks = data.get("stocks", [])
        ticker = ticker.upper()
        
        new_stocks = [s for s in stocks if s.get("ticker") != ticker]
        doc_ref.update({"stocks": new_stocks})


# --- Settings operations ---

def get_settings():
    if not db: return {}
    doc = db.collection("settings").document("app_settings").get()
    return doc.to_dict() if doc.exists else {}

def update_setting(key: str, value: str):
    if not db: return
    db.collection("settings").document("app_settings").set({
        key: value,
        "updated_at": datetime.now().isoformat()
    }, merge=True)


# --- Cache operations ---

def get_cached_data(ticker: str, data_type: str):
    if not db: return None
    doc_id = f"{ticker.upper()}_{data_type}"
    doc = db.collection("stock_cache").document(doc_id).get()
    if doc.exists:
        data = doc.to_dict()
        return {"data": json.loads(data.get("data")), "updated_at": data.get("updated_at")}
    return None

def set_cached_data(ticker: str, data_type: str, data: dict):
    if not db: return
    doc_id = f"{ticker.upper()}_{data_type}"
    db.collection("stock_cache").document(doc_id).set({
        "ticker": ticker.upper(),
        "data_type": data_type,
        "data": json.dumps(data, default=str),
        "updated_at": datetime.now().isoformat()
    })

def clear_cache():
    if not db: return
    # Firestore does not have a "delete all documents" operation, must delete individually
    # For a cache, we can just delete the docs.
    docs = db.collection("stock_cache").stream()
    batch = db.batch()
    count = 0
    for doc in docs:
        batch.delete(doc.reference)
        count += 1
        if count >= 400: # Batch limit is 500
            batch.commit()
            batch = db.batch()
            count = 0
    if count > 0:
        batch.commit()


# --- Zone history ---

def record_zone(ticker: str, zone: str):
    if not db: return
    # Create arbitrary document to keep history
    db.collection("zone_history").add({
        "ticker": ticker.upper(),
        "zone": zone,
        "recorded_at": datetime.now().isoformat()
    })

def get_last_zone(ticker: str):
    if not db: return None
    docs = db.collection("zone_history")\
        .where("ticker", "==", ticker.upper())\
        .order_by("recorded_at", direction=firestore.Query.DESCENDING)\
        .limit(1).stream()
    
    for doc in docs:
        return doc.to_dict().get("zone")
    return None


# --- Alert log ---

def log_alert(alert_type: str, details: str):
    if not db: return
    db.collection("alert_log").add({
        "alert_type": alert_type,
        "details": details,
        "sent_at": datetime.now().isoformat()
    })
