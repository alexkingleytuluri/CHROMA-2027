import re
from typing import Any, Optional
from app.database import get_connection


def _normalize_query(text: str) -> str:
    """Normalizes spelling aliases (COLORS -> COLOURS) and trims whitespace."""
    cleaned = re.sub(r"\bcolors\b", "colours", text.strip(), flags=re.IGNORECASE)
    return cleaned


def _normalize_date_input(date_text: Optional[str]) -> Optional[str]:
    """Maps common day/date expressions to YYYY-MM-DD for COLOURS 2027."""
    if not date_text:
        return None
    d = date_text.strip().lower()
    mapping = {
        "day 1": "2027-01-07",
        "jan 7": "2027-01-07",
        "january 7": "2027-01-07",
        "7th jan": "2027-01-07",
        "7 january": "2027-01-07",
        "2027-01-07": "2027-01-07",
        "day 2": "2027-01-08",
        "jan 8": "2027-01-08",
        "january 8": "2027-01-08",
        "8th jan": "2027-01-08",
        "8 january": "2027-01-08",
        "2027-01-08": "2027-01-08",
        "day 3": "2027-01-09",
        "jan 9": "2027-01-09",
        "january 9": "2027-01-09",
        "9th jan": "2027-01-09",
        "9 january": "2027-01-09",
        "2027-01-09": "2027-01-09",
    }
    for key, iso_date in mapping.items():
        if key in d:
            return iso_date
    return date_text.strip()


def search_events(
    query: Optional[str] = None,
    category: Optional[str] = None,
    festival_date: Optional[str] = None,
) -> dict[str, Any]:
    """Tool 1: Search confirmed events by keyword, category, or date."""
    conn = get_connection()
    sql = """
        SELECT e.*, s.festival_day, s.event_date, s.start_time, s.end_time,
               v.venue_name, v.campus_zone
        FROM events e
        LEFT JOIN schedules s ON e.event_id = s.event_id AND s.status = 'Confirmed'
        LEFT JOIN venues v ON s.venue_id = v.venue_id AND v.status = 'Confirmed'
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
        norm_q = _normalize_query(query).lower()
        generic_terms = {"all", "events", "colours", "colours 2027", "fest", "show all"}
        if norm_q not in generic_terms:
            like_q = f"%{norm_q}%"
            sql += """
                AND (lower(e.event_name) LIKE ?
                     OR lower(e.category) LIKE ?
                     OR lower(e.description) LIKE ?)
            """
            params.extend([like_q, like_q, like_q])

    sql += " ORDER BY s.event_date ASC, s.start_time ASC, e.event_name ASC"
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
    """Tool 2: Retrieve full confirmed details, rules, eligibility, and team size for an event."""
    conn = get_connection()
    q = _normalize_query(event_name_or_id).lower()
    row = conn.execute(
        """
        SELECT e.*, s.festival_day, s.event_date, s.start_time, s.end_time,
               v.venue_name, v.campus_zone, v.landmark, v.map_url,
               r.deadline, r.fee, r.official_url
        FROM events e
        LEFT JOIN schedules s ON e.event_id = s.event_id AND s.status = 'Confirmed'
        LEFT JOIN venues v ON s.venue_id = v.venue_id AND v.status = 'Confirmed'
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
        "note": "Schedules reflect officially confirmed timings and do not confirm live event start status.",
    }


def _time_to_minutes(hhmm: str) -> int:
    parts = hhmm.strip().split(":")
    return int(parts[0]) * 60 + int(parts[1])


def check_event_clashes(event_a: str, event_b: str) -> dict[str, Any]:
    """
    Tool 4: Multi-event clash check.
    Retrieves two confirmed schedules, compares dates and time intervals,
    and returns a read-only warning without deciding for the participant
    or inventing travel/walking times.
    """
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
            "message": f"Schedule information is incomplete or unconfirmed for: {', '.join(missing)}. A clash conclusion cannot be made.",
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
            f"are on {rec_a['festival_day']} ({rec_a['event_date']}) without overlapping hours. "
            f"Note: Please verify venue locations yourself, as non-overlapping schedules do not guarantee travel time between venues."
        )
    else:
        warning_msg = (
            f"No Scheduled Time Overlap: '{rec_a['event_name']}' is scheduled on {rec_a['festival_day']} ({rec_a['event_date']}) "
            f"and '{rec_b['event_name']}' is scheduled on {rec_b['festival_day']} ({rec_b['event_date']})."
        )

    return {
        "tool": "check_event_clashes",
        "status": "compared",
        "has_clash": overlap,
        "event_a": rec_a,
        "event_b": rec_b,
        "message": warning_msg,
    }


def find_venue(query: str) -> dict[str, Any]:
    """Tool 5: Search verified venues by event name, venue name, or campus zone."""
    conn = get_connection()
    q = _normalize_query(query).lower()
    rows = conn.execute(
        """
        SELECT DISTINCT v.*, e.event_name, s.festival_day, s.event_date, s.start_time, s.end_time
        FROM venues v
        LEFT JOIN schedules s ON v.venue_id = s.venue_id AND s.status = 'Confirmed'
        LEFT JOIN events e ON s.event_id = e.event_id AND e.status = 'Confirmed'
        WHERE v.status = 'Confirmed'
          AND (lower(v.venue_name) LIKE ?
               OR lower(v.campus_zone) LIKE ?
               OR lower(e.event_name) LIKE ?)
        """,
        (f"%{q}%", f"%{q}%", f"%{q}%"),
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


def search_stalls(query: Optional[str] = None, category: Optional[str] = None) -> dict[str, Any]:
    """Tool 6: Search static stall directory by stall number, name, category, or listed items."""
    conn = get_connection()
    params: list[Any] = []
    sql = "SELECT * FROM stalls WHERE status = 'Confirmed'"

    if category:
        sql += " AND lower(category) = ?"
        params.append(category.strip().lower())

    if query:
        q = _normalize_query(query).lower()
        # Exact stall number match first (e.g., "stall 1" should not match "stall 12")
        num_match = re.search(r"\bstall\s*#?\s*(\d+)\b", q)
        if num_match:
            exact_stall = f"stall {num_match.group(1)}"
            exact_rows = conn.execute(
                "SELECT * FROM stalls WHERE status = 'Confirmed' AND lower(stall_number) = ?",
                (exact_stall,),
            ).fetchall()
            if exact_rows:
                conn.close()
                results = [dict(r) for r in exact_rows]
                return {
                    "tool": "search_stalls",
                    "found": True,
                    "count": len(results),
                    "results": results,
                    "note": "Static organizer-provided stall directory (no live inventory or stock tracking).",
                }

        stop_words = {"which", "stalls", "stall", "have", "sell", "find", "where", "is", "the", "for", "what", "can", "i", "get", "at", "items", "show", "all", "are", "there"}
        keywords = [w for w in re.findall(r"\w+", q) if len(w) > 1 and w not in stop_words]
        if keywords:
            clauses = " OR ".join(
                ["lower(stall_number) = ? OR lower(stall_name) LIKE ? OR lower(category) LIKE ? OR lower(listed_items) LIKE ? OR lower(campus_zone) LIKE ?" for _ in keywords]
            )
            for kw in keywords:
                lk = f"%{kw}%"
                params.extend([kw, lk, lk, lk, lk])
            sql += f" AND ({clauses})"

    sql += " ORDER BY stall_id ASC"
    rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    conn.close()

    return {
        "tool": "search_stalls",
        "found": len(rows) > 0,
        "count": len(rows),
        "results": rows,
        "note": "Static organizer-provided stall directory (no live inventory or stock tracking).",
    }


def get_registration_info(event_name: str) -> dict[str, Any]:
    """Tool 7: Retrieve confirmed registration checklist, rules, fees, and official URL (read-only)."""
    conn = get_connection()
    q = _normalize_query(event_name).lower()
    row = conn.execute(
        """
        SELECT r.*, e.event_name, e.category, e.eligibility, e.participation_type, e.team_size
        FROM registration r
        JOIN events e ON r.event_id = e.event_id AND e.status = 'Confirmed'
        WHERE r.status = 'Confirmed'
          AND (lower(e.event_name) LIKE ? OR lower(e.event_id) = ?)
        LIMIT 1
        """,
        (f"%{q}%", q),
    ).fetchone()
    conn.close()

    if not row:
        return {
            "tool": "get_registration_info",
            "found": False,
            "result": None,
            "message": f"Confirmed registration instructions for '{event_name}' are not available yet. Please check https://colours.adityauniversity.in/.",
        }

    return {
        "tool": "get_registration_info",
        "found": True,
        "result": dict(row),
        "policy_notice": "CHROMA is read-only and does not submit registrations or process payments.",
    }


def search_faqs(query: str) -> dict[str, Any]:
    """Tool 8: Structured search over confirmed FAQs."""
    conn = get_connection()
    q = _normalize_query(query).lower()
    keywords = [w for w in re.findall(r"\w+", q) if len(w) > 2 and w not in {"what", "are", "the", "for", "how", "can", "does"}]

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
    """Deterministic retrieval of approved emergency and help desk contacts."""
    conn = get_connection()
    rows = [dict(r) for r in conn.execute("SELECT * FROM help_contacts WHERE status = 'Confirmed'").fetchall()]
    conn.close()
    return {
        "tool": "get_emergency_contacts",
        "found": len(rows) > 0,
        "count": len(rows),
        "results": rows,
    }
