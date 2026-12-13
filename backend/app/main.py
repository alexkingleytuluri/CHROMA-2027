import asyncio
import time
from contextlib import asynccontextmanager
from typing import Optional

from collections import defaultdict, deque

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.agent import run_chroma_agent
from app.cache import query_cache
from app.config import settings
from app.database import init_database, get_connection
from app.models import ChatRequest, ChatResponse
from app.rag import rebuild_rag_index
from app.workbook_sync import periodic_sync_worker, sync_workbook
from app.sheets_sync import (
    SYNC_STATE,
    sync_csv_text_to_table,
    sync_from_google_sheet_url,
)
from app.tools import (
    search_events,
    get_event_details,
    get_event_schedule,
    check_event_clashes,
    find_venue,
    search_stalls,
    get_registration_info,
    search_faqs,
    get_emergency_contacts,
)

APP_START_TIME = time.time()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    rebuild_rag_index()
    sync_task = asyncio.create_task(periodic_sync_worker())
    yield
    sync_task.cancel()


app = FastAPI(
    title=f"{settings.app_name} API",
    description="Read-only Agentic AI backend for COLOURS 2027 (Aditya University)",
    version="0.4.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def verify_faculty_pin(x_faculty_pin: Optional[str] = Header(default=None)) -> str:
    if not settings.faculty_diagnostics_pin or not x_faculty_pin or x_faculty_pin.strip() != settings.faculty_diagnostics_pin:
        raise HTTPException(status_code=401, detail="Unauthorized: Invalid Faculty/Dean Diagnostics PIN.")
    return x_faculty_pin


class SheetSyncRequest(BaseModel):
    csv_url: str = ""
    target_table: str = "events"
    demo_csv_payload: str = ""


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": settings.app_name,
        "mode": "read-only",
        "uptime_seconds": round(time.time() - APP_START_TIME, 1),
    }


@app.get("/api/database-summary")
def database_summary():
    conn = get_connection()
    tables = ["events", "venues", "schedules", "stalls", "registration", "faqs", "help_contacts"]
    counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t} WHERE status = 'Confirmed'").fetchone()[0] for t in tables}
    last_sync = conn.execute("SELECT * FROM sync_logs ORDER BY id DESC LIMIT 1").fetchone()
    conn.close()
    return {
        "confirmed_record_counts": counts,
        "last_sync": dict(last_sync) if last_sync else None,
    }


_CHAT_HITS: dict[str, deque] = defaultdict(deque)


def enforce_chat_rate_limit(request: Request) -> None:
    """Simple sliding-window limit per visitor address (one minute)."""
    limit = settings.chat_rate_limit_per_minute
    if limit <= 0:
        return
    who = request.client.host if request.client else "unknown"
    now = time.time()
    hits = _CHAT_HITS[who]
    while hits and now - hits[0] > 60:
        hits.popleft()
    if len(hits) >= limit:
        raise HTTPException(status_code=429, detail="Too many messages. Please wait a moment and try again.")
    hits.append(now)


@app.post("/api/chat", response_model=ChatResponse, dependencies=[Depends(enforce_chat_rate_limit)])
def chat_endpoint(payload: ChatRequest):
    return run_chroma_agent(
        user_message=payload.message,
        context_event=payload.context_event,
        history=payload.history,
        simulate_llm_failure=payload.simulate_llm_failure,
    )


@app.get("/api/emergency-contacts")
def api_emergency_contacts():
    return get_emergency_contacts()


@app.get("/api/tools/events")
def api_search_events(
    query: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    festival_date: Optional[str] = Query(default=None),
):
    return search_events(query=query, category=category, festival_date=festival_date)


@app.get("/api/tools/events/{event_name}")
def api_event_details(event_name: str):
    return get_event_details(event_name)


@app.get("/api/tools/schedule")
def api_event_schedule(
    event_name: Optional[str] = Query(default=None),
    festival_date: Optional[str] = Query(default=None),
    venue_name: Optional[str] = Query(default=None),
):
    return get_event_schedule(event_name=event_name, festival_date=festival_date, venue_name=venue_name)


@app.get("/api/tools/clash-check")
def api_clash_check(event_a: str = Query(...), event_b: str = Query(...)):
    return check_event_clashes(event_a=event_a, event_b=event_b)


@app.get("/api/tools/venues")
def api_find_venue(query: str = Query(...)):
    return find_venue(query=query)


@app.get("/api/tools/stalls")
def api_search_stalls(
    query: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
):
    return search_stalls(query=query, category=category)


@app.get("/api/tools/registration")
def api_registration_info(event_name: str = Query(...)):
    return get_registration_info(event_name=event_name)


@app.get("/api/tools/faqs")
def api_search_faqs(query: str = Query(...)):
    return search_faqs(query=query)


# ---------------------------------------------------------
# AUTHENTICATED FACULTY & DEAN DIAGNOSTICS ENDPOINTS
# ---------------------------------------------------------
@app.post("/api/faculty/verify-pin")
def faculty_verify_pin(_: str = Depends(verify_faculty_pin)):
    return {"authenticated": True, "role": "Authorized Faculty / Dean Diagnostics"}


@app.get("/api/faculty/analytics")
def faculty_analytics(_: str = Depends(verify_faculty_pin)):
    conn = get_connection()
    total_queries = conn.execute("SELECT COUNT(*) FROM query_logs").fetchone()[0]
    answered_queries = conn.execute("SELECT COUNT(*) FROM query_logs WHERE status = 'Answered'").fetchone()[0]
    unanswered_queries = conn.execute("SELECT COUNT(*) FROM query_logs WHERE status = 'Unanswered'").fetchone()[0]
    cache_hits = conn.execute("SELECT COALESCE(SUM(cache_hit), 0) FROM query_logs").fetchone()[0]
    avg_latency = conn.execute("SELECT COALESCE(AVG(latency_ms), 0) FROM query_logs").fetchone()[0]

    intent_rows = conn.execute(
        "SELECT detected_intent AS intent, COUNT(*) AS count FROM query_logs GROUP BY detected_intent ORDER BY count DESC"
    ).fetchall()

    unanswered_rows = conn.execute(
        "SELECT timestamp, query_text, detected_intent FROM query_logs WHERE status = 'Unanswered' ORDER BY id DESC LIMIT 15"
    ).fetchall()

    sync_rows = conn.execute(
        "SELECT * FROM sync_logs ORDER BY id DESC LIMIT 10"
    ).fetchall()
    conn.close()

    return {
        "privacy_notice": "Anonymous aggregated counts only. Zero student PII stored.",
        "metrics": {
            "total_queries": total_queries,
            "answered_queries": answered_queries,
            "unanswered_queries": unanswered_queries,
            "cache_hit_rate_pct": round((cache_hits / total_queries) * 100, 1) if total_queries else 0.0,
            "avg_latency_ms": round(float(avg_latency), 1),
            "active_cache_entries": query_cache.size(),
        },
        "intent_breakdown": [dict(r) for r in intent_rows],
        "unanswered_questions": [dict(r) for r in unanswered_rows],
        "sync_state": {**SYNC_STATE, "google_sheet_configured": bool(settings.google_sheet_id.strip())},
        "sync_logs": [dict(r) for r in sync_rows],
    }


@app.post("/api/faculty/sync-now")
async def faculty_sync_now(payload: SheetSyncRequest, _: str = Depends(verify_faculty_pin)):
    if payload.demo_csv_payload.strip():
        try:
            res = sync_csv_text_to_table(
                payload.demo_csv_payload,
                payload.target_table,
                f"Faculty Sheet Update ({payload.target_table})",
            )
            return res
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    if payload.target_table == "workbook":
        sheet = settings.google_sheet_id.strip() or payload.csv_url.strip()
        if not sheet:
            return {"ok": False, "error": "GOOGLE_SHEET_ID is not set in backend/.env."}
        return await sync_workbook(sheet)

    if payload.csv_url.strip():
        return await sync_from_google_sheet_url(payload.csv_url, payload.target_table)

    return {"ok": False, "error": "Provide a published Google Sheet CSV URL or use the 1-click Faculty Sheet Demo Update."}