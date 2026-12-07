import csv
import sqlite3
from datetime import datetime
from pathlib import Path
from app.config import DB_PATH, SAMPLE_DATA_DIR


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_database() -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript(
        '''
        CREATE TABLE IF NOT EXISTS events (
            event_id TEXT PRIMARY KEY,
            event_name TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            objectives TEXT NOT NULL,
            rules TEXT NOT NULL,
            eligibility TEXT NOT NULL,
            participation_type TEXT NOT NULL,
            team_size TEXT NOT NULL,
            status TEXT NOT NULL,
            last_updated TEXT NOT NULL,
            source TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            is_sample_data INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS venues (
            venue_id TEXT PRIMARY KEY,
            venue_name TEXT NOT NULL,
            campus_zone TEXT NOT NULL,
            landmark TEXT NOT NULL,
            map_url TEXT NOT NULL,
            status TEXT NOT NULL,
            last_updated TEXT NOT NULL,
            source TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            is_sample_data INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS schedules (
            schedule_id TEXT PRIMARY KEY,
            event_id TEXT NOT NULL,
            festival_day TEXT NOT NULL,
            event_date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            venue_id TEXT NOT NULL,
            status TEXT NOT NULL,
            last_updated TEXT NOT NULL,
            source TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            is_sample_data INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (event_id) REFERENCES events(event_id),
            FOREIGN KEY (venue_id) REFERENCES venues(venue_id)
        );

        CREATE TABLE IF NOT EXISTS stalls (
            stall_id TEXT PRIMARY KEY,
            stall_number TEXT NOT NULL,
            stall_name TEXT NOT NULL,
            category TEXT NOT NULL,
            listed_items TEXT NOT NULL,
            campus_zone TEXT NOT NULL,
            landmark TEXT NOT NULL,
            status TEXT NOT NULL,
            last_updated TEXT NOT NULL,
            source TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            is_sample_data INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS registration (
            reg_id TEXT PRIMARY KEY,
            event_id TEXT NOT NULL,
            procedure TEXT NOT NULL,
            deadline TEXT NOT NULL,
            fee TEXT NOT NULL,
            required_documents TEXT NOT NULL,
            checklist TEXT NOT NULL,
            official_url TEXT NOT NULL,
            status TEXT NOT NULL,
            last_updated TEXT NOT NULL,
            source TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            is_sample_data INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (event_id) REFERENCES events(event_id)
        );

        CREATE TABLE IF NOT EXISTS faqs (
            faq_id TEXT PRIMARY KEY,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            category TEXT NOT NULL,
            status TEXT NOT NULL,
            last_updated TEXT NOT NULL,
            source TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            is_sample_data INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS help_contacts (
            contact_id TEXT PRIMARY KEY,
            service_name TEXT NOT NULL,
            location TEXT NOT NULL,
            contact_details TEXT NOT NULL,
            availability TEXT NOT NULL,
            status TEXT NOT NULL,
            last_updated TEXT NOT NULL,
            source TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            is_sample_data INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS query_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            query_text TEXT NOT NULL,
            detected_intent TEXT NOT NULL,
            tool_used TEXT NOT NULL,
            retrieval_source TEXT NOT NULL,
            status TEXT NOT NULL,
            latency_ms REAL NOT NULL,
            cache_hit INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS sync_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            source_name TEXT NOT NULL,
            imported_count INTEGER NOT NULL,
            rejected_count INTEGER NOT NULL,
            status TEXT NOT NULL,
            details TEXT NOT NULL
        );
        '''
    )
    conn.commit()
    conn.close()
    seed_sample_data_if_empty()


def _load_confirmed_csv(csv_path: Path) -> tuple[list[dict], int]:
    confirmed_rows = []
    rejected_count = 0
    with open(csv_path, mode="r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("status", "").strip().lower() == "confirmed":
                confirmed_rows.append({k: v.strip() for k, v in row.items()})
            else:
                rejected_count += 1
    return confirmed_rows, rejected_count


def seed_sample_data_if_empty() -> None:
    conn = get_connection()
    cur = conn.cursor()
    existing_events = cur.execute("SELECT COUNT(*) FROM events").fetchone()[0]
    if existing_events > 0:
        conn.close()
        return

    total_imported = 0
    total_rejected = 0

    table_files = [
        ("events", "events_sample.csv", ["event_id", "event_name", "category", "description", "objectives", "rules", "eligibility", "participation_type", "team_size", "status", "last_updated", "source", "updated_by"]),
        ("venues", "venues_sample.csv", ["venue_id", "venue_name", "campus_zone", "landmark", "map_url", "status", "last_updated", "source", "updated_by"]),
        ("schedules", "schedule_sample.csv", ["schedule_id", "event_id", "festival_day", "event_date", "start_time", "end_time", "venue_id", "status", "last_updated", "source", "updated_by"]),
        ("stalls", "stalls_sample.csv", ["stall_id", "stall_number", "stall_name", "category", "listed_items", "campus_zone", "landmark", "status", "last_updated", "source", "updated_by"]),
        ("registration", "registration_sample.csv", ["reg_id", "event_id", "procedure", "deadline", "fee", "required_documents", "checklist", "official_url", "status", "last_updated", "source", "updated_by"]),
        ("faqs", "faqs_sample.csv", ["faq_id", "question", "answer", "category", "status", "last_updated", "source", "updated_by"]),
        ("help_contacts", "help_contacts_sample.csv", ["contact_id", "service_name", "location", "contact_details", "availability", "status", "last_updated", "source", "updated_by"]),
    ]

    for table_name, filename, cols in table_files:
        rows, rejected = _load_confirmed_csv(SAMPLE_DATA_DIR / filename)
        total_rejected += rejected
        placeholders = ", ".join(["?"] * (len(cols) + 1))
        col_names = ", ".join(cols + ["is_sample_data"])
        for r in rows:
            values = [r[c] for c in cols] + [1]
            cur.execute(f"INSERT INTO {table_name} ({col_names}) VALUES ({placeholders})", values)
            total_imported += 1

    cur.execute(
        "INSERT INTO sync_logs (timestamp, source_name, imported_count, rejected_count, status, details) VALUES (?, ?, ?, ?, ?, ?)",
        (
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "Initial Sample CSV Seed",
            total_imported,
            total_rejected,
            "Success",
            f"Imported {total_imported} Confirmed sample records; excluded {total_rejected} Pending draft row(s).",
        ),
    )
    conn.commit()
    conn.close()
