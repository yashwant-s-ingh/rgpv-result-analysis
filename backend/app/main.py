"""FastAPI application entrypoint for RGPV Student Result Analysis System."""
from contextlib import asynccontextmanager
import threading

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api import analytics, auth, masters, reports, results, students
from app.database.seed import bootstrap_reference_data, init_db
from app.database.session import SessionLocal
from app.utils.config import IS_VERCEL, get_settings

settings = get_settings()
_init_lock = threading.Lock()
_initialized = False


def ensure_db_ready() -> None:
    """Thread-safe one-time schema & reference bootstrap (works on both Uvicorn & serverless)."""
    global _initialized
    if _initialized:
        return
    with _init_lock:
        if _initialized:
            return
        init_db()
        db = SessionLocal()
        try:
            bootstrap_reference_data(db)
        finally:
            db.close()
        _initialized = True


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_db_ready()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Production-ready academic analytics API for RGPV-affiliated engineering colleges. "
        "Supports real authentication & RBAC, configurable grading schemes, flexible Excel/CSV uploads, "
        "deduplicated backlog tracking, PDF/Excel reporting, and optional Scikit-learn decision support."
    ),
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def _ensure_initialized_middleware(request: Request, call_next):
    ensure_db_ready()
    return await call_next(request)


app.include_router(auth.router, prefix="/api")
app.include_router(students.router, prefix="/api")
app.include_router(masters.router, prefix="/api")
app.include_router(results.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(reports.router, prefix="/api")


@app.get("/api/health", tags=["System"])
def health_check():
    db_url = settings.normalized_database_url
    db_type = "postgresql" if db_url.startswith("postgresql") else "sqlite"
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": "2.0.0",
        "database_engine": db_type,
        "runtime": "vercel" if IS_VERCEL else "standard",
        "ephemeral_storage_warning": IS_VERCEL and db_type == "sqlite",
    }
