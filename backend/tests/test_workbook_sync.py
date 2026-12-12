import csv
import io

from app.agent import run_chroma_agent
from app.database import get_connection, init_database
from app.workbook_sync import apply_workbook, clock, extract_sheet_id

init_database()


def tab(table):
    conn = get_connection()
    rows = [dict(r) for r in conn.execute(f"SELECT * FROM {table}")]
    conn.close()
    return rows


def csv_of(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def current(table, extra=None):
    rows = tab(table)
    for r in rows:
        r["data_type"] = "Sample" if r.get("is_sample_data") else "Official"
    return rows


def full(**overrides):
    texts = {t: csv_of(current(t)) for t in ["venues", "events", "schedules", "stalls", "registration", "faqs", "help_contacts"]}
    texts.update(overrides)
    return texts


def test_helpers():
    assert clock("9:30") == "09:30" and clock("2:15 PM") == "14:15" and clock("25:00") is None
    assert extract_sheet_id("https://docs.google.com/spreadsheets/d/abc_123-X/edit#gid=0") == "abc_123-X"


def test_round_trip_changes_nothing():
    before = {t: len([r for r in tab(t) if r["status"] == "Confirmed"]) for t in ["events", "schedules", "stalls"]}
    res = apply_workbook(full())
    assert res["ok"] and res["rejected_count"] == 0
    assert before == {t: len([r for r in tab(t) if r["status"] == "Confirmed"]) for t in before}


def test_edit_time_and_venue_reach_the_chat():
    sched = current("schedules")
    event = next(r for r in tab("events") if r["event_name"] == "Chess")
    mine = next(r for r in sched if r["event_id"] == event["event_id"])
    mine["start_time"], mine["end_time"] = "16:00", "17:30"
    for r in sched:
        r["data_type"] = "Official" if r is mine else r["data_type"]
    apply_workbook(full(schedules=csv_of(sched)))
    answer = run_chroma_agent("when does chess start?")
    assert any(c.get("start_time") == "16:00" for c in answer.cards)


def test_pending_and_deleted_rows_are_unpublished():
    stalls = current("stalls")
    stalls[0]["status"] = "Pending"
    deleted = stalls.pop(1)
    res = apply_workbook(full(stalls=csv_of(stalls)))
    assert res["unpublished_count"] >= 2
    live = {r["stall_id"] for r in tab("stalls") if r["status"] == "Confirmed"}
    assert deleted["stall_id"] not in live and stalls[0]["stall_id"] not in live


def test_mistakes_keep_old_version_and_are_reported():
    sched = current("schedules")
    keep = dict(sched[2])
    sched[2]["start_time"], sched[2]["end_time"] = "18:00", "17:00"
    sched[3]["event_id"] = "NOPE"
    res = apply_workbook(full(schedules=csv_of(sched)))
    assert res["rejected_count"] >= 2
    now = next(r for r in tab("schedules") if r["schedule_id"] == keep["schedule_id"])
    assert now["status"] == "Confirmed" and now["start_time"] == keep["start_time"]


def test_broken_tab_changes_nothing():
    before = tab("events")
    try:
        apply_workbook(full(events="wrong,header\n1,2\n"))
        assert False, "should have failed"
    except ValueError as exc:
        assert "missing column" in str(exc)
    assert tab("events") == before
