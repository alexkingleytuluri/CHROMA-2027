import asyncio
import csv
from datetime import datetime
from io import StringIO
from typing import Any

import httpx

from app.cache import query_cache
from app.config import settings
from app.database import get_connection
from app.rag import rebuild_rag_index

SYNC_STATE: dict[str, Any] = {
    "active_csv_url": settings.google_sheet_events_csv_url,
    "active_table": "events",
    "last_attempt": None,
    "last_success": None,
    "last_status": "Idle (Using Verified Seed Dataset)",
    "background_running": False,
}


def _is_valid_url(url: str) -> bool:
    u = url.strip().lower()
    return u.startswith("http://") or u.startswith("https://")


def sync_csv_text_to_table(csv_text: str, target_table: str, source_label: str) -> dict[str, Any]:
    """
    Validates CSV rows and atomically updates SQLite ONLY with 'Confirmed' records.
    If validation fails, raises ValueError so the previous valid dataset is preserved.
    """
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    reader = csv.DictReader(StringIO(csv_text))
    if not reader.fieldnames:
        raise ValueError("CSV file is empty or missing headers.")

    headers = {h.strip() for h in reader.fieldnames if h}
    seen_ids: set[str] = set()
    valid_rows: list[tuple[Any, ...]] = []
    rejected_count = 0
    withdrawn: list[str] = []

    if target_table == "events":
        required = {"event_id", "event_name", "category", "description", "status"}
        if not required.issubset(headers):
            raise ValueError(f"Missing required columns for events: {sorted(required - headers)}")

        for raw in reader:
            row = {k.strip(): (v or "").strip() for k, v in raw.items() if k}
            eid = row.get("event_id", "")
            status = row.get("status", "")
            if eid and status.lower() == "pending":
                withdrawn.append(eid)
            if not eid or not row.get("event_name") or eid in seen_ids or status.lower() != "confirmed":
                rejected_count += 1
                continue
            seen_ids.add(eid)
            valid_rows.append((
                eid,
                row["event_name"],
                row.get("category") or "Culturals",
                row["description"],
                row.get("objectives") or "Official COLOURS 2027 event.",
                row.get("rules") or "Follow official COLOURS 2027 guidelines.",
                row.get("eligibility") or "Valid college ID mandatory.",
                row.get("participation_type") or "Individual",
                row.get("team_size") or "1 participant",
                "Confirmed",
                row.get("last_updated") or now_str,
                row.get("source") or source_label,
                row.get("updated_by") or "Faculty Organizer",
                0 if "google" in source_label.lower() else 1,
            ))

        if not valid_rows and not withdrawn:
            raise ValueError("No valid 'Confirmed' event rows found; keeping previous dataset.")

        conn = get_connection()
        try:
            for item in valid_rows:
                conn.execute(
                    """
                    INSERT INTO events (
                        event_id, event_name, category, description, objectives, rules,
                        eligibility, participation_type, team_size, status, last_updated,
                        source, updated_by, is_sample_data
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(event_id) DO UPDATE SET
                        event_name=excluded.event_name,
                        category=excluded.category,
                        description=excluded.description,
                        objectives=excluded.objectives,
                        rules=excluded.rules,
                        eligibility=excluded.eligibility,
                        participation_type=excluded.participation_type,
                        team_size=excluded.team_size,
                        status=excluded.status,
                        last_updated=excluded.last_updated,
                        source=excluded.source,
                        updated_by=excluded.updated_by,
                        is_sample_data=excluded.is_sample_data
                    """,
                    item,
                )
            conn.commit()
        finally:
            conn.close()

    elif target_table == "stalls":
        required = {"stall_id", "stall_number", "stall_name", "category", "listed_items", "status"}
        if not required.issubset(headers):
            raise ValueError(f"Missing required columns for stalls: {sorted(required - headers)}")

        for raw in reader:
            row = {k.strip(): (v or "").strip() for k, v in raw.items() if k}
            sid = row.get("stall_id", "")
            status = row.get("status", "")
            if sid and status.lower() == "pending":
                withdrawn.append(sid)
            if not sid or not row.get("stall_number") or not row.get("listed_items") or sid in seen_ids or status.lower() != "confirmed":
                rejected_count += 1
                continue
            seen_ids.add(sid)
            valid_rows.append((
                sid,
                row["stall_number"],
                row["stall_name"],
                row["category"],
                row["listed_items"],
                row.get("campus_zone") or "Central Fete Avenue",
                row.get("landmark") or "Main Fete Plaza",
                "Confirmed",
                row.get("last_updated") or now_str,
                row.get("source") or source_label,
                row.get("updated_by") or "Faculty Organizer",
                0 if "google" in source_label.lower() else 1,
            ))

        if not valid_rows and not withdrawn:
            raise ValueError("No valid 'Confirmed' stall rows found; keeping previous dataset.")

        conn = get_connection()
        try:
            for item in valid_rows:
                conn.execute(
                    """
                    INSERT INTO stalls (
                        stall_id, stall_number, stall_name, category, listed_items,
                        campus_zone, landmark, status, last_updated, source, updated_by, is_sample_data
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(stall_id) DO UPDATE SET
                        stall_number=excluded.stall_number,
                        stall_name=excluded.stall_name,
                        category=excluded.category,
                        listed_items=excluded.listed_items,
                        campus_zone=excluded.campus_zone,
                        landmark=excluded.landmark,
                        status=excluded.status,
                        last_updated=excluded.last_updated,
                        source=excluded.source,
                        updated_by=excluded.updated_by,
                        is_sample_data=excluded.is_sample_data
                    """,
                    item,
                )
            conn.commit()
        finally:
            conn.close()

    elif target_table == "faqs":
        required = {"faq_id", "question", "answer", "status"}
        if not required.issubset(headers):
            raise ValueError(f"Missing required columns for faqs: {sorted(required - headers)}")

        for raw in reader:
            row = {k.strip(): (v or "").strip() for k, v in raw.items() if k}
            fid = row.get("faq_id", "")
            status = row.get("status", "")
            if fid and status.lower() == "pending":
                withdrawn.append(fid)
            if not fid or not row.get("question") or not row.get("answer") or fid in seen_ids or status.lower() != "confirmed":
                rejected_count += 1
                continue
            seen_ids.add(fid)
            valid_rows.append((
                fid,
                row["question"],
                row["answer"],
                row.get("category") or "General",
                "Confirmed",
                row.get("last_updated") or now_str,
                row.get("source") or source_label,
                row.get("updated_by") or "Faculty Organizer",
                0 if "google" in source_label.lower() else 1,
            ))

        if not valid_rows and not withdrawn:
            raise ValueError("No valid 'Confirmed' FAQ rows found; keeping previous dataset.")

        conn = get_connection()
        try:
            for item in valid_rows:
                conn.execute(
                    """
                    INSERT INTO faqs (
                        faq_id, question, answer, category, status,
                        last_updated, source, updated_by, is_sample_data
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(faq_id) DO UPDATE SET
                        question=excluded.question,
                        answer=excluded.answer,
                        category=excluded.category,
                        status=excluded.status,
                        last_updated=excluded.last_updated,
                        source=excluded.source,
                        updated_by=excluded.updated_by,
                        is_sample_data=excluded.is_sample_data
                    """,
                    item,
                )
            conn.commit()
        finally:
            conn.close()
        rebuild_rag_index()
    else:
        raise ValueError(f"Unsupported sync target table: {target_table}")

    id_column = {"events": "event_id", "stalls": "stall_id", "faqs": "faq_id"}[target_table]
    conn = get_connection()
    conn.executemany(f"UPDATE {target_table} SET status = 'Pending' WHERE {id_column} = ?", [(i,) for i in withdrawn])
    conn.commit()
    conn.close()
    if target_table == "faqs":
        rebuild_rag_index()

    cleared_cache = query_cache.invalidate_all()
    conn = get_connection()
    conn.execute(
        "INSERT INTO sync_logs (timestamp, source_name, imported_count, rejected_count, status, details) VALUES (?, ?, ?, ?, ?, ?)",
        (
            now_str,
            source_label,
            len(valid_rows),
            rejected_count,
            "Success",
            f"Upserted {len(valid_rows)} Confirmed row(s), skipped {rejected_count} Pending/invalid row(s), invalidated {cleared_cache} cached queries.",
        ),
    )
    conn.commit()
    conn.close()

    SYNC_STATE["last_attempt"] = now_str
    SYNC_STATE["last_success"] = now_str
    SYNC_STATE["last_status"] = "Success"

    return {
        "ok": True,
        "timestamp": now_str,
        "imported_count": len(valid_rows),
        "rejected_count": rejected_count,
        "invalidated_cache_entries": cleared_cache,
    }


async def sync_from_google_sheet_url(csv_url: str, target_table: str = "events") -> dict[str, Any]:
    """Fetches a published Google Sheet CSV URL and validates/imports Confirmed rows."""
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    SYNC_STATE["last_attempt"] = now_str

    try:
        if not _is_valid_url(csv_url):
            raise ValueError("Invalid URL: must start with http:// or https://")

        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(csv_url.strip())
            resp.raise_for_status()

        SYNC_STATE["active_csv_url"] = csv_url.strip()
        SYNC_STATE["active_table"] = target_table
        return sync_csv_text_to_table(resp.text, target_table, f"Google Sheet ({target_table})")

    except Exception as exc:
        SYNC_STATE["last_status"] = f"Failed (Previous Data Retained): {exc}"
        conn = get_connection()
        conn.execute(
            "INSERT INTO sync_logs (timestamp, source_name, imported_count, rejected_count, status, details) VALUES (?, ?, ?, ?, ?, ?)",
            (now_str, f"Google Sheet ({target_table})", 0, 0, "Failed (Retained Prior Data)", str(exc)),
        )
        conn.commit()
        conn.close()
        return {"ok": False, "timestamp": now_str, "error": str(exc)}


async def periodic_sync_worker() -> None:
    """Background task running every SYNC_INTERVAL_SECONDS (default 60s) when a Sheet URL is configured."""
    SYNC_STATE["background_running"] = True
    while True:
        await asyncio.sleep(settings.sync_interval_seconds)
        url = SYNC_STATE.get("active_csv_url", "").strip()
        if url:
            await sync_from_google_sheet_url(url, SYNC_STATE.get("active_table", "events"))