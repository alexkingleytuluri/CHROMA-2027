import re
from typing import Any, Optional
from app.database import get_connection


def _normalize_query(text: str) -> str:
    cleaned = re.sub(r"\bcolors\b", "colours", text.strip(), flags=re.IGNORECASE)
    return cleaned


def _normalize_date_input(date_text: Optional[str]) -> Optional[str]:
    if not date_text:
        return None
    d = date_text.strip().lower()
    mapping = {
        "day 1": "2027-01-07",
        "jan 7": "2027-01-07",
        "january 7": "2027-01-07",
        "2027-01-07": "2027-01-07",
        "day 2": "2027-01-08",
        "jan 8": "2027-01-08",
        "january 8": "2027-01-08",
        "2027-01-08": "2027-01-08",
        "day 3": "2027-01-09",
        "jan 9": "2027-01-09",
        "january 9": "2027-01-09",
        "2027-01-09": "2027-01-09",
    }
    for key, iso_date in mapping.items():
        if key in d:
            return iso_date
    return date_text.strip()


def _extract_keywords(text: str) -> list[str]:
    stop = {
        "what", "which", "where", "when", "who", "how", "is", "are", "the", "for",
        "in", "on", "at", "to", "of", "and", "or", "a", "an", "do", "does", "can",
        "i", "me", "my", "show", "find", "tell", "about", "details", "event", "events",
        "competition", "competitions", "happening", "located", "venue", "venues",
        "register", "registration", "fee", "fees", "cost", "price", "join", "rules", "hall", "seminar", "room", "floor", "zone",
        "there", "any", "have", "has", "it", "its", "be", "will", "you", "your", "we", "our", "this", "that", "with", "if", "so", "some",
    }
    tokens = re.findall(r"[a-z0-9]+", _normalize_query(text).lower())
    return [t for t in tokens if len(t) > 1 and t not in stop]


def search_events(
    query: Optional[str] = None,
    category: Optional[str] = None,
    festival_date: Optional[str] = None,
) -> dict[str, Any]:
    """Tool 1: Search confirmed events by keyword, category, or date."""
    conn = get_connection()
    sql = """
        SELECT e.*,
               COALESCE(sv.venue_name, ev_v.venue_name) AS venue_name,
               COALESCE(sv.campus_zone, ev_v.campus_zone) AS campus_zone,
               s.festival_day, s.event_date, s.start_time, s.end_time
        FROM events e
        LEFT JOIN venues ev_v ON e.venue_id = ev_v.venue_id AND ev_v.status = 'Confirmed'
        LEFT JOIN schedules s ON e.event_id = s.event_id AND s.status = 'Confirmed'
        LEFT JOIN venues sv ON s.venue_id = sv.venue_id AND sv.status = 'Confirmed'
        WHERE e.status = 'Confirmed'
    """
    params: list[Any] = []

    if category:
        sql += " AND lower(e.category) = ?"
        params.append(category.strip().lower())

    norm_date = _normalize_date_input(festival_date)
    if norm_date:
        sql += " AND (s.event_date = ? OR lower(s.festival_day) = ?)"
        params.extend([norm_date, norm_date.lower()])

    if query:
        keywords = _extract_keywords(query)
        generic_terms = {"all", "colours", "2027", "fest", "games", "arena", "arenas"}
        filtered_kw = [k for k in keywords if k not in generic_terms]
        if filtered_kw:
            clauses = " OR ".join(
                ["lower(e.event_name) LIKE ? OR lower(e.category) LIKE ? OR lower(e.description) LIKE ?" for _ in filtered_kw]
            )
            for kw in filtered_kw:
                lk = f"%{kw}%"
                params.extend([lk, lk, lk])
            sql += f" AND ({clauses})"

    sql += " ORDER BY e.event_id ASC"
    rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    conn.close()

    return {
        "tool": "search_events",
        "found": len(rows) > 0,
        "count": len(rows),
        "results": rows,
        "message": f"Found {len(rows)} confirmed event(s)." if rows else "No confirmed events matched your search criteria.",
    }


def get_event_details(event_name_or_id: str) -> dict[str, Any]:
    """Tool 2: Retrieve full confirmed details, fees, venue, and team size for an event."""
    conn = get_connection()
    q = _normalize_query(event_name_or_id).lower()
    row = conn.execute(
        """
        SELECT e.*,
               COALESCE(sv.venue_name, ev_v.venue_name) AS venue_name,
               COALESCE(sv.campus_zone, ev_v.campus_zone) AS campus_zone,
               COALESCE(sv.landmark, ev_v.landmark) AS landmark,
               COALESCE(sv.map_url, ev_v.map_url) AS map_url,
               s.festival_day, s.event_date, s.start_time, s.end_time,
               r.deadline, r.fee, r.official_url
        FROM events e
        LEFT JOIN venues ev_v ON e.venue_id = ev_v.venue_id AND ev_v.status = 'Confirmed'
        LEFT JOIN schedules s ON e.event_id = s.event_id AND s.status = 'Confirmed'
        LEFT JOIN venues sv ON s.venue_id = sv.venue_id AND sv.status = 'Confirmed'
        LEFT JOIN registration r ON e.event_id = r.event_id AND r.status = 'Confirmed'
        WHERE e.status = 'Confirmed'
          AND (lower(e.event_id) = ? OR lower(e.event_name) LIKE ?)
        LIMIT 1
        """,
        (q, f"%{q}%"),
    ).fetchone()
    conn.close()

    if not row:
        return {
            "tool": "get_event_details",
            "found": False,
            "result": None,
            "message": f"Verified details for '{event_name_or_id}' are not available or not yet confirmed.",
        }

    return {
        "tool": "get_event_details",
        "found": True,
        "result": dict(row),
        "message": "Confirmed event details retrieved.",
    }


def get_event_schedule(
    event_name: Optional[str] = None,
    festival_date: Optional[str] = None,
    venue_name: Optional[str] = None,
) -> dict[str, Any]:
    """Tool 3: Retrieve confirmed schedules filtered by event, date, or venue."""
    conn = get_connection()
    sql = """
        SELECT s.*, e.event_name, e.category, v.venue_name, v.campus_zone, v.landmark
        FROM schedules s
        JOIN events e ON s.event_id = e.event_id AND e.status = 'Confirmed'
        JOIN venues v ON s.venue_id = v.venue_id AND v.status = 'Confirmed'
        WHERE s.status = 'Confirmed'
    """
    params: list[Any] = []

    if event_name:
        sql += " AND lower(e.event_name) LIKE ?"
        params.append(f"%{_normalize_query(event_name).lower()}%")

    norm_date = _normalize_date_input(festival_date)
    if norm_date:
        sql += " AND (s.event_date = ? OR lower(s.festival_day) = ?)"
        params.extend([norm_date, norm_date.lower()])

    if venue_name:
        sql += " AND lower(v.venue_name) LIKE ?"
        params.append(f"%{venue_name.strip().lower()}%")

    sql += " ORDER BY s.event_date ASC, s.start_time ASC"
    rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    conn.close()

    return {
        "tool": "get_event_schedule",
        "found": len(rows) > 0,
        "count": len(rows),
        "results": rows,
        "note": "Schedules reflect demo/confirmed timings and do not confirm live event start status.",
    }


def _time_to_minutes(hhmm: str) -> int:
    parts = hhmm.strip().split(":")
    return int(parts[0]) * 60 + int(parts[1])


def check_event_clashes(event_a: str, event_b: str) -> dict[str, Any]:
    """Tool 4: Multi-event read-only clash checker."""
    if event_a and event_b and event_a.strip().lower() == event_b.strip().lower():
        return {"tool": "check_event_clashes", "status": "incomplete_data", "has_clash": None, "event_a": None, "event_b": None,
                "message": "Those are the same event. Please give two different events."}
    if not event_a or not event_b:
        return {"tool": "check_event_clashes", "status": "incomplete_data", "has_clash": None, "event_a": None, "event_b": None,
                "message": "I could not identify two events from the festival list. Please give both exact event names."}
    sched_a = get_event_schedule(event_name=event_a)
    sched_b = get_event_schedule(event_name=event_b)

    if not sched_a["found"] or not sched_b["found"]:
        missing = []
        if not sched_a["found"]:
            missing.append(event_a)
        if not sched_b["found"]:
            missing.append(event_b)
        return {
            "tool": "check_event_clashes",
            "status": "incomplete_data",
            "has_clash": None,
            "event_a": sched_a["results"][0] if sched_a["found"] else None,
            "event_b": sched_b["results"][0] if sched_b["found"] else None,
            "message": f"Schedule timing is not yet published on colours.adityauniversity.in for: {', '.join(missing)}. A clash conclusion cannot be made until official timings are released.",
        }

    rec_a = sched_a["results"][0]
    rec_b = sched_b["results"][0]

    same_date = rec_a["event_date"] == rec_b["event_date"]
    overlap = False
    if same_date:
        start_a, end_a = _time_to_minutes(rec_a["start_time"]), _time_to_minutes(rec_a["end_time"])
        start_b, end_b = _time_to_minutes(rec_b["start_time"]), _time_to_minutes(rec_b["end_time"])
        overlap = (start_a < end_b) and (start_b < end_a)

    if overlap:
        warning_msg = (
            f"Read-Only Clash Warning: '{rec_a['event_name']}' ({rec_a['start_time']}-{rec_a['end_time']}) "
            f"and '{rec_b['event_name']}' ({rec_b['start_time']}-{rec_b['end_time']}) overlap on "
            f"{rec_a['festival_day']} ({rec_a['event_date']})."
        )
    elif same_date:
        warning_msg = (
            f"No Scheduled Time Overlap: '{rec_a['event_name']}' ({rec_a['start_time']}-{rec_a['end_time']} at {rec_a['venue_name']}) "
            f"and '{rec_b['event_name']}' ({rec_b['start_time']}-{rec_b['end_time']} at {rec_b['venue_name']}) "
            f"are on {rec_a['festival_day']} ({rec_a['event_date']}) without overlapping hours."
        )
    else:
        warning_msg = (
            f"No Scheduled Time Overlap: '{rec_a['event_name']}' is on {rec_a['festival_day']} ({rec_a['event_date']}) "
            f"and '{rec_b['event_name']}' is on {rec_b['festival_day']} ({rec_b['event_date']})."
        )

    if rec_a.get("is_sample_data") or rec_b.get("is_sample_data"):
        warning_msg += " Note: these are sample timings, not the official schedule."

    return {
        "tool": "check_event_clashes",
        "found": True,
        "status": "compared",
        "has_clash": overlap,
        "event_a": rec_a,
        "event_b": rec_b,
        "message": warning_msg,
    }


def find_venue(query: str) -> dict[str, Any]:
    """Tool 5: Search verified venues and room numbers by event name, Bhavan, ground, or zone."""
    conn = get_connection()
    keywords = _extract_keywords(query)
    if not keywords:
        keywords = [_normalize_query(query).lower()]

    clauses = " OR ".join(
        [
            "lower(v.venue_name) LIKE ? OR lower(v.campus_zone) LIKE ? OR lower(v.landmark) LIKE ? OR lower(e.event_name) LIKE ?"
            for _ in keywords
        ]
    )
    params: list[Any] = []
    for kw in keywords:
        lk = f"%{kw}%"
        params.extend([lk, lk, lk, lk])

    rows = conn.execute(
        f"""
        SELECT DISTINCT v.*, e.event_name, e.registration_fee, e.team_size,
               s.festival_day, s.event_date, s.start_time, s.end_time
        FROM venues v
        LEFT JOIN events e ON e.venue_id = v.venue_id AND e.status = 'Confirmed'
        LEFT JOIN schedules s ON e.event_id = s.event_id AND s.status = 'Confirmed'
        WHERE v.status = 'Confirmed'
          AND ({clauses})
        ORDER BY v.venue_id ASC, e.event_id ASC
        """,
        params,
    ).fetchall()
    conn.close()

    results = [dict(r) for r in rows]
    return {
        "tool": "find_venue",
        "found": len(results) > 0,
        "count": len(results),
        "results": results,
        "message": f"Found {len(results)} verified venue record(s)." if results else f"No verified venue found for '{query}'.",
    }


def _words(text: str) -> set[str]:
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z0-9]+", text.lower())}


def search_stalls(query: Optional[str] = None, category: Optional[str] = None) -> dict[str, Any]:
    """Tool 6: Search the static stall directory by number, category or whole words in the item list."""
    conn = get_connection()
    rows = [dict(r) for r in conn.execute("SELECT * FROM stalls WHERE status = 'Confirmed'").fetchall()]
    conn.close()
    rows.sort(key=lambda r: int(re.sub(r"\D", "", r["stall_number"]) or 0))

    q = _normalize_query(query or "").lower()
    number = re.search(r"\bstall\s*(?:no\.?|number)?\s*#?\s*(\d+)\b", q)
    if number:
        rows = [r for r in rows if r["stall_number"].lower() == f"stall {number.group(1)}"]
    else:
        stop = _words("which what where who is are the a an any for of in at to do does can i me we have has having sell selling "
                      "serve serving offer offering get buy eat find show list all there stall item some please available colours 2027 fete near")
        terms = _words(q) - stop
        for name in ("food", "beverage", "entertainment", "bazaar"):
            if name in terms:
                category = category or {"beverage": "Beverages"}.get(name, name.title())
                terms.discard(name)
        if category:
            rows = [r for r in rows if r["category"].lower() == category.strip().lower()]
        if terms:
            rows = [r for r in rows if terms <= _words(f"{r['stall_name']} {r['listed_items']}")]

    return {
        "tool": "search_stalls",
        "found": len(rows) > 0,
        "count": len(rows),
        "results": rows,
        "note": "Static stall directory (no live inventory or stock tracking).",
    }


def get_registration_info(event_name: str) -> dict[str, Any]:
    """Tool 7: Retrieve confirmed registration fees, team size, venue, checklist, and official URL."""
    conn = get_connection()
    keywords = _extract_keywords(event_name)
    if not keywords:
        keywords = [_normalize_query(event_name).lower()]

    clauses = " OR ".join(["lower(e.event_name) LIKE ? OR lower(e.event_id) = ?" for _ in keywords])
    params: list[Any] = []
    for kw in keywords:
        params.extend([f"%{kw}%", kw])

    rows = conn.execute(
        f"""
        SELECT r.*, e.event_name, e.category, e.eligibility, e.participation_type, e.team_size,
               v.venue_name
        FROM registration r
        JOIN events e ON r.event_id = e.event_id AND e.status = 'Confirmed'
        LEFT JOIN venues v ON e.venue_id = v.venue_id
        WHERE r.status = 'Confirmed'
          AND ({clauses})
        ORDER BY e.event_id ASC
        """,
        params,
    ).fetchall()
    conn.close()

    if not rows:
        return {
            "tool": "get_registration_info",
            "found": False,
            "result": None,
            "results": [],
            "message": f"Confirmed registration instructions for '{event_name}' are not currently available. Please check https://colours.adityauniversity.in/.",
        }

    results = [dict(r) for r in rows]
    return {
        "tool": "get_registration_info",
        "found": True,
        "result": results[0],
        "results": results,
        "policy_notice": "CHROMA is read-only and does not submit registrations or process payments.",
    }


def search_faqs(query: str) -> dict[str, Any]:
    """Tool 8: Structured search over confirmed FAQs."""
    conn = get_connection()
    keywords = _extract_keywords(query)

    if not keywords:
        rows = conn.execute("SELECT * FROM faqs WHERE status = 'Confirmed'").fetchall()
    else:
        clauses = " OR ".join(["lower(question) LIKE ? OR lower(answer) LIKE ? OR lower(category) LIKE ?" for _ in keywords])
        params: list[Any] = []
        for kw in keywords:
            lk = f"%{kw}%"
            params.extend([lk, lk, lk])
        rows = conn.execute(f"SELECT * FROM faqs WHERE status = 'Confirmed' AND ({clauses})", params).fetchall()

    conn.close()
    results = [dict(r) for r in rows]
    return {
        "tool": "search_faqs",
        "found": len(results) > 0,
        "count": len(results),
        "results": results,
    }


def get_emergency_contacts() -> dict[str, Any]:
    """Deterministic retrieval of approved Arena Faculty Coordinators and emergency/help desk contacts."""
    conn = get_connection()
    rows = [dict(r) for r in conn.execute("SELECT * FROM help_contacts WHERE status = 'Confirmed'").fetchall()]
    conn.close()
    return {
        "tool": "get_emergency_contacts",
        "found": len(rows) > 0,
        "count": len(rows),
        "results": rows,
    }
