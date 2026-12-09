import sys
from pathlib import Path
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.config import settings
settings.faculty_diagnostics_pin = "test-pin"
from app.main import app
from app.agent import run_chroma_agent
from app.cache import query_cache
from app.database import get_connection
from app.sheets_sync import sync_csv_text_to_table

client = TestClient(app)


def test_faculty_endpoint_requires_pin():
    unauth = client.get("/api/faculty/analytics")
    assert unauth.status_code == 401

    wrong_pin = client.get("/api/faculty/analytics", headers={"X-Faculty-Pin": "wrong"})
    assert wrong_pin.status_code == 401

    valid = client.get("/api/faculty/analytics", headers={"X-Faculty-Pin": "test-pin"})
    assert valid.status_code == 200
    assert "metrics" in valid.json()


def test_scenario_9_faculty_sheet_sync_and_cache_invalidation():
    try:
        before = run_chroma_agent("What sports events are available?")
        assert before.is_verified_answer is True

        csv_update = (
            "event_id,event_name,category,description,objectives,rules,eligibility,participation_type,team_size,status,last_updated,source,updated_by\n"
            "EVT-99,Inter-University Basketball Cup,Sports,[SAMPLE DEMO DATA] 5v5 knockout basketball tournament.,Promote team athletics.,FIBA rules apply.,College team with bonafide.,Team,5 to 10 members,Confirmed,2026-12-07 21:30,Google Sheet (Live Sync),Dr. N Ravi\n"
            "EVT-100,Unapproved Secret Concert,Culturals,Should remain hidden.,Test,Test,Test,Individual,1,Pending,2026-12-07 21:30,Google Sheet (Live Sync),Draft\n"
        )
        res = sync_csv_text_to_table(csv_update, "events", "Google Sheet (events)")
        assert res["ok"] is True
        assert res["imported_count"] == 1
        assert res["rejected_count"] == 1
        assert res["invalidated_cache_entries"] >= 1

        after = run_chroma_agent("What sports events are available?")
        names = [c["event_name"] for c in after.cards]
        assert "Inter-University Basketball Cup" in names
        assert "Unapproved Secret Concert" not in names
    finally:
        conn = get_connection()
        conn.execute("DELETE FROM events WHERE event_id = 'EVT-99'")
        conn.commit()
        conn.close()
        query_cache.invalidate_all()