from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import init_database, get_connection


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    yield


app = FastAPI(
    title=f"{settings.app_name} API",
    description="Read-only Agentic AI backend for COLOURS 2027 (Aditya University)",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": settings.app_name,
        "mode": "read-only",
    }


@app.get("/api/database-summary")
def database_summary():
    conn = get_connection()
    tables = ["events", "venues", "schedules", "stalls", "registration", "faqs", "help_contacts"]
    counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
    last_sync = conn.execute("SELECT * FROM sync_logs ORDER BY id DESC LIMIT 1").fetchone()
    conn.close()
    return {
        "confirmed_record_counts": counts,
        "last_sync": dict(last_sync) if last_sync else None,
    }
