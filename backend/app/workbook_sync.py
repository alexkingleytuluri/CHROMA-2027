"""Syncs the faculty Google Sheet (one workbook, seven tabs) into SQLite.

Rules: only rows marked Confirmed are published. Pending rows, and rows deleted from the sheet, are
unpublished. A row with a mistake keeps its previous published version. If anything fatal happens
(sheet unreachable, a tab missing its headers) nothing changes and the last valid data stays live.
"""
import asyncio
import csv
import re
from datetime import datetime
from io import StringIO
from typing import Any, Optional
from urllib.parse import quote

import httpx

from app.cache import query_cache
from app.config import settings
from app.database import get_connection
from app.rag import rebuild_rag_index
from app.sheets_sync import SYNC_STATE, sync_from_google_sheet_url

DAYS = {"2027-01-07": "Day 1", "2027-01-08": "Day 2", "2027-01-09": "Day 3"}
NOT_YET = "Not published yet."
OFFICIAL_SITE = "https://colours.adityauniversity.in/"

# Order matters: venues and events are applied before the tabs that point to them
SPECS: dict[str, dict[str, Any]] = {
    "venues": {"tab": "Venues", "pk": "venue_id", "required": ["venue_id", "venue_name"],
               "cols": {"venue_name": None, "campus_zone": "Not yet provided", "landmark": "Landmark not yet provided", "map_url": ""}},
    "events": {"tab": "Events", "pk": "event_id", "required": ["event_id", "event_name", "category"],
               "cols": {"event_name": None, "category": None, "description": NOT_YET, "objectives": NOT_YET, "rules": NOT_YET,
                        "eligibility": NOT_YET, "participation_type": NOT_YET, "team_size": NOT_YET, "venue_id": ""}},
    "schedules": {"tab": "Schedule", "pk": "schedule_id", "required": ["schedule_id", "event_id", "start_time", "end_time"],
                  "cols": {"event_id": None, "festival_day": None, "event_date": None, "start_time": None, "end_time": None}},
    "stalls": {"tab": "Stalls", "pk": "stall_id", "required": ["stall_id", "stall_number", "listed_items"],
               "cols": {"stall_number": None, "stall_name": "Stall", "category": "Food", "listed_items": None,
                        "campus_zone": "Not yet provided", "landmark": "Exact spot not yet provided"}},
    "registration": {"tab": "Registration", "pk": "reg_id", "required": ["reg_id", "event_id"],
                     "cols": {"event_id": None, "procedure": f"Open the official website, choose the event and follow the steps.",
                              "checklist": NOT_YET, "deadline": NOT_YET, "fee": NOT_YET, "official_url": OFFICIAL_SITE}},
    "faqs": {"tab": "FAQs", "pk": "faq_id", "required": ["faq_id", "question", "answer"],
             "cols": {"question": None, "answer": None, "category": "General"}},
    "help_contacts": {"tab": "Help_Contacts", "pk": "contact_id", "required": ["contact_id", "service_name"],
                      "cols": {"service_name": None, "location": "Location awaiting confirmation",
                               "contact_details": "Number awaiting confirmation", "availability": "To be confirmed"}},
}


def _key(name: str) -> str:
    return re.sub(r"\s+", "_", (name or "").replace("﻿", "").strip().lower())


def clock(value: str) -> Optional[str]:
    m = re.fullmatch(r"(\d{1,2}):(\d{2})(?::\d{2})?\s*([ap]m)?", (value or "").strip().lower())
    if not m:
        return None
    hour, minute = int(m[1]), int(m[2])
    if m[3]:
        hour = hour % 12 + (12 if m[3] == "pm" else 0)
    return f"{hour:02d}:{minute:02d}" if hour < 24 and minute < 60 else None


def extract_sheet_id(value: str) -> str:
    value = (value or "").strip()
    found = re.search(r"/d/([A-Za-z0-9_-]+)", value)
    return found.group(1) if found else value


def _parse_tab(table: str, text: str) -> dict[str, Any]:
    spec = SPECS[table]
    reader = csv.DictReader(StringIO(text))
    headers = {_key(h) for h in (reader.fieldnames or []) if h}
    missing = [c for c in spec["required"] + ["status"] if c not in headers]
    if missing:
        raise ValueError(f"Tab '{spec['tab']}' is missing column(s): {', '.join(missing)}. Check the tab name and header row.")
    seen: set[str] = set()
    out: dict[str, Any] = {"valid": [], "pending": set(), "seen": seen, "rejected": [], "headers": headers}
    for number, raw in enumerate(reader, start=2):
        row = {_key(k): (v or "").strip() for k, v in raw.items() if k}
        if not any(row.values()):
            continue
        rid = row.get(spec["pk"], "")
        where = f"{spec['tab']} row {number}"
        if not rid:
            out["rejected"].append(f"{where}: missing {spec['pk']}")
            continue
        if rid in seen:
            out["rejected"].append(f"{where}: duplicate id {rid}")
            continue
        seen.add(rid)
        status = row.get("status", "").lower()
        if status == "pending":
            out["pending"].add(rid)
            continue
        if status != "confirmed":
            out["rejected"].append(f"{where}: Status must be Pending or Confirmed (got '{row.get('status', '')}')")
            continue
        blank = [c for c in spec["required"] if not row.get(c)]
        if blank:
            out["rejected"].append(f"{where}: empty {', '.join(blank)}")
            continue
        out["valid"].append(row)
    return out


def _check_row(table: str, row: dict[str, str], known: dict[str, set[str]]) -> Optional[str]:
    if table == "venues" and row.get("map_url") and not re.match(r"^https?://\S+$", row["map_url"]):
        return "map_url must start with http:// or https://"
    if table == "registration" and row.get("official_url") and not re.match(r"^https?://\S+$", row["official_url"]):
        return "official_url must start with http:// or https://"
    if table == "events" and row.get("venue_id") and row["venue_id"] not in known["venues"]:
        return f"venue_id {row['venue_id']} is not a confirmed venue"
    if table in {"schedules", "registration"} and row["event_id"] not in known["events"]:
        return f"event_id {row['event_id']} is not a confirmed event"
    if table == "schedules":
        start, end = clock(row["start_time"]), clock(row["end_time"])
        if not start or not end:
            return "times must look like 09:30"
        if end <= start:
            return "end_time must be after start_time"
        date = row.get("event_date", "")
        if date not in DAYS:
            day = re.fullmatch(r"day\s*([123])", row.get("festival_day", "").lower())
            date = f"2027-01-0{6 + int(day[1])}" if day else ""
        if date not in DAYS:
            return "event_date must be 2027-01-07, 2027-01-08 or 2027-01-09"
        row["event_date"], row["festival_day"], row["start_time"], row["end_time"] = date, DAYS[date], start, end
    return None


def apply_workbook(csv_by_table: dict[str, str], source_label: str = "Google Sheet") -> dict[str, Any]:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_connection()
    try:
        parsed = {t: _parse_tab(t, csv_by_table[t]) for t in SPECS if t in csv_by_table}
        if not parsed:
            raise ValueError("No tabs were provided.")

        def confirmed_in_db(table: str) -> set[str]:
            pk = SPECS[table]["pk"]
            return {r[0] for r in conn.execute(f"SELECT {pk} FROM {table} WHERE status = 'Confirmed'")}

        # Check each tab in order, so later tabs can be checked against the venues and events that will exist
        known = {"venues": confirmed_in_db("venues"), "events": confirmed_in_db("events")}
        for name, tab in parsed.items():
            tab["valid"], bad = _split_checked(name, tab["valid"], known)
            tab["rejected"] += bad
            if name in known:
                ok_ids = {r[SPECS[name]["pk"]] for r in tab["valid"]}
                # a row with a mistake keeps its previous published version
                known[name] = ok_ids | (((tab["seen"] - tab["pending"]) - ok_ids) & confirmed_in_db(name))

        for name, tab in parsed.items():
            if not tab["valid"] and not tab["pending"]:
                raise ValueError(f"Tab '{SPECS[name]['tab']}' has no valid Confirmed rows, so nothing was changed.")

        counts: dict[str, str] = {}
        imported = unpublished = 0
        rejected: list[str] = []
        for name, tab in parsed.items():
            spec, pk = SPECS[name], SPECS[name]["pk"]
            table_cols = {r[1] for r in conn.execute(f"PRAGMA table_info({name})")}
            meta = [c for c in ("last_updated", "source", "updated_by", "is_sample_data") if c in table_cols]
            for row in tab["valid"]:
                values: dict[str, Any] = {pk: row[pk], "status": "Confirmed"}
                update = ["status"]
                for col, default in spec["cols"].items():
                    if col in row or col in tab["headers"]:
                        values[col] = row.get(col) or default
                        update.append(col)
                    else:
                        values[col] = default
                if name == "schedules":
                    values["venue_id"] = _event_venue(conn, row["event_id"]) or ""
                    if not values["venue_id"]:
                        rejected.append(f"Schedule {row[pk]}: its event has no venue_id in the Events tab")
                        continue
                for col, default in spec["cols"].items():
                    if values.get(col) is None:
                        values[col] = row.get(col, "")
                if "last_updated" in meta:
                    values["last_updated"] = row.get("last_updated") or now
                if "source" in meta:
                    values["source"] = row.get("source") or source_label
                if "updated_by" in meta:
                    values["updated_by"] = row.get("updated_by") or "Faculty (Google Sheet)"
                if "is_sample_data" in meta:
                    values["is_sample_data"] = 1 if row.get("data_type", "").lower() == "sample" else 0
                update += meta
                if name == "schedules":
                    update += ["venue_id"]
                columns = list(values)
                conn.execute(
                    f"INSERT INTO {name} ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)}) "
                    f"ON CONFLICT({pk}) DO UPDATE SET {', '.join(f'{c}=excluded.{c}' for c in update)}",
                    [values[c] for c in columns],
                )
                imported += 1
            # Unpublish rows marked Pending and rows deleted from the sheet
            gone = tab["pending"] | (confirmed_in_db(name) - tab["seen"])
            for rid in gone:
                conn.execute(f"UPDATE {name} SET status = 'Pending' WHERE {pk} = ? AND status = 'Confirmed'", (rid,))
            unpublished += len(gone)
            rejected += tab["rejected"]
            counts[name] = f"{len(tab['valid'])} live, {len(gone)} unpublished, {len(tab['rejected'])} rejected"

        # One source of truth: fee comes from Registration, venue from Events
        conn.execute("""UPDATE events SET registration_fee = (SELECT r.fee FROM registration r WHERE r.event_id = events.event_id
                        AND r.status = 'Confirmed' ORDER BY r.reg_id LIMIT 1)
                        WHERE EXISTS (SELECT 1 FROM registration r WHERE r.event_id = events.event_id AND r.status = 'Confirmed')""")
        conn.execute("""UPDATE schedules SET venue_id = (SELECT e.venue_id FROM events e WHERE e.event_id = schedules.event_id)
                        WHERE EXISTS (SELECT 1 FROM events e WHERE e.event_id = schedules.event_id AND IFNULL(e.venue_id, '') != '')""")
        details = "; ".join(f"{k}: {v}" for k, v in counts.items())
        if rejected:
            details += " | Problems: " + " / ".join(rejected[:6]) + (f" (+{len(rejected) - 6} more)" if len(rejected) > 6 else "")
        conn.execute(
            "INSERT INTO sync_logs (timestamp, source_name, imported_count, rejected_count, status, details) VALUES (?, ?, ?, ?, ?, ?)",
            (now, source_label, imported, len(rejected), "Success", details),
        )
        conn.commit()
    except Exception as exc:
        conn.rollback()
        conn.close()
        raise exc
    conn.close()

    if "faqs" in parsed:
        rebuild_rag_index()
    cleared = query_cache.invalidate_all()
    SYNC_STATE.update({"last_attempt": now, "last_success": now, "last_status": "Success", "last_problems": rejected[:6]})
    return {"ok": True, "timestamp": now, "imported_count": imported, "rejected_count": len(rejected),
            "unpublished_count": unpublished, "invalidated_cache_entries": cleared, "problems": rejected[:6], "details": details}


def _split_checked(name: str, rows: list[dict[str, str]], known: dict[str, set[str]]):
    good, bad = [], []
    for row in rows:
        problem = _check_row(name, row, known)
        (bad if problem else good).append(f"{SPECS[name]['tab']} {row[SPECS[name]['pk']]}: {problem}" if problem else row)
    return good, bad


def _event_venue(conn, event_id: str) -> str:
    found = conn.execute("SELECT venue_id FROM events WHERE event_id = ?", (event_id,)).fetchone()
    return (found[0] if found else "") or ""


async def fetch_workbook(sheet_id: str) -> dict[str, str]:
    texts: dict[str, str] = {}
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        for table, spec in SPECS.items():
            url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv&sheet={quote(spec['tab'])}"
            resp = await client.get(url)
            resp.raise_for_status()
            if resp.text.lstrip().lower().startswith(("<!doctype", "<html")):
                raise ValueError("Cannot read the sheet. Share it as 'Anyone with the link can view'.")
            texts[table] = resp.text
    return texts


async def sync_workbook(sheet: str) -> dict[str, Any]:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    SYNC_STATE["last_attempt"] = now
    try:
        return apply_workbook(await fetch_workbook(extract_sheet_id(sheet)), "Google Sheet (Faculty)")
    except Exception as exc:
        message = str(exc) or type(exc).__name__
        SYNC_STATE["last_status"] = f"Failed (previous data kept): {message}"
        conn = get_connection()
        conn.execute("INSERT INTO sync_logs (timestamp, source_name, imported_count, rejected_count, status, details) VALUES (?, ?, 0, 0, ?, ?)",
                     (now, "Google Sheet (Faculty)", "Failed (Retained Prior Data)", message))
        conn.commit()
        conn.close()
        return {"ok": False, "timestamp": now, "error": message}


async def periodic_sync_worker() -> None:
    """Every SYNC_INTERVAL_SECONDS: sync the workbook if GOOGLE_SHEET_ID is set, else the old single-tab URL."""
    SYNC_STATE["background_running"] = True
    await asyncio.sleep(3)
    while True:
        if settings.google_sheet_id.strip():
            await sync_workbook(settings.google_sheet_id)
        elif SYNC_STATE.get("active_csv_url", "").strip():
            await sync_from_google_sheet_url(SYNC_STATE["active_csv_url"], SYNC_STATE.get("active_table", "events"))
        await asyncio.sleep(settings.sync_interval_seconds)
