"""
Lakshmi Chits — FastAPI Application Entry Point.
Serves the API and the static frontend.
"""
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from backend.database import init_db
from backend.scheduler import start_scheduler, stop_scheduler
from backend.routes import stocks, watchlists, scanner, alerts, settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    # Startup
    print("[Lakshmi Chits] Starting up...")
    init_db()
    start_scheduler()
    print("[Lakshmi Chits] Ready at http://localhost:8000")
    yield
    # Shutdown
    stop_scheduler()
    print("[Lakshmi Chits] Shutting down...")


app = FastAPI(
    title="Lakshmi Chits",
    description="Personal Stock Intelligence & Fundamental Analysis Platform",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS - allow frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(stocks.router)
app.include_router(watchlists.router)
app.include_router(scanner.router)
app.include_router(alerts.router)
app.include_router(settings.router)

# Serve static files (CSS, JS)
frontend_dist = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend", "dist")
static_dir = os.path.join(frontend_dist, "static")

if os.path.isdir(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


# Serve index.html for the root and all non-API routes (SPA fallback)
@app.get("/")
async def serve_root():
    return FileResponse(os.path.join(frontend_dist, "index.html"))


@app.get("/{full_path:path}")
async def serve_frontend(full_path: str):
    """Serve the SPA for all non-API routes."""
    # Check if it's a real file first
    file_path = os.path.join(frontend_dist, full_path)
    if os.path.isfile(file_path):
        return FileResponse(file_path)
    # Otherwise serve index.html (SPA routing)
    return FileResponse(os.path.join(frontend_dist, "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
