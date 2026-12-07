from contextlib import asynccontextmanager
from typing import Optional
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from app.agent import run_chroma_agent
from app.config import settings
from app.database import init_database, get_connection
from app.models import ChatRequest, ChatResponse
from app.rag import rebuild_rag_index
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


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    rebuild_rag_index()
    yield


app = FastAPI(
    title=f"{settings.app_name} API",
    description="Read-only Agentic AI backend for COLOURS 2027 (Aditya University)",
    version="0.3.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "[http://127.0.0.1:5173](http://127.0.0.1:5173)"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    return {"status": "ok", "service": settings.app_name, "mode": "read-only"}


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


@app.post("/api/chat", response_model=ChatResponse)
def chat_endpoint(payload: ChatRequest):
    return run_chroma_agent(
        user_message=payload.message,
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
