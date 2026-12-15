"""
SigForge — Email Signature Platform
Backend: FastAPI + SQLite + SMTP2GO integration
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pathlib import Path

from app.database import engine, Base
from app.routers import signatures, rules, send, admin

# Create tables on startup
Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Seed default templates if DB is empty
    from app.seed import seed_defaults
    seed_defaults()
    yield


app = FastAPI(
    title="SigForge",
    description="Email Signature Platform — like INKY / Crosswehere, built for Gmail + SMTP2GO",
    version="0.1.0",
    lifespan=lifespan,
)

# Static files (CSS, JS)
app.mount("/static", StaticFiles(directory=str(Path(__file__).parent / "app" / "static")), name="static")

# Jinja2 templates for the admin UI

# API routers
app.include_router(signatures.router, prefix="/api/signatures", tags=["Signatures"])
app.include_router(rules.router, prefix="/api/rules", tags=["Rules"])
app.include_router(send.router, prefix="/api/send", tags=["Send"])
app.include_router(admin.router, prefix="/api/admin", tags=["Admin"])


@app.get("/", response_class=HTMLResponse)
async def dashboard():
    """Serve the admin dashboard (static HTML, no Jinja2 parsing needed)."""
    html_path = Path(__file__).parent / "app" / "static" / "dashboard.html"
    return HTMLResponse(content=html_path.read_text())


@app.get("/health")
async def health():
    return {"status": "ok", "service": "sigforge"}