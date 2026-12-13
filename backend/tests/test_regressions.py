import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from app.agent import run_chroma_agent
from app.database import init_database
from app.main import app
from app.sheets_sync import sync_csv_text_to_table
from app.tools import get_event_details, search_stalls

init_database()


def numbers(query):
    return [int(s["stall_number"].split()[1]) for s in search_stalls(query)["results"]]


def test_sample_stalls():
    assert numbers("Which stalls sell biryani?") == [3, 42, 63, 88, 121]
    assert numbers("Where can I get ice cream?") == [2, 58, 66]
    assert numbers("What can I find at Stall 25?") == [25]
    assert numbers("Where is stall 999?") == []


def test_clash_is_a_real_answer_with_cards():
    r = run_chroma_agent("Do Spot Photography and 200m Running overlap on Day 1?")
    assert r.is_verified_answer and len(r.cards) == 2 and "sample timings" in r.answer


def test_unknown_events_are_not_swapped_for_other_events():
    r = run_chroma_agent("Do Quiz and Robo Race clash?")
    assert not r.is_verified_answer and "Spot Photography" not in r.answer


def test_phone_photography_is_not_an_emergency():
    assert run_chroma_agent("When does the phone photography contest start?").intent != "emergency_help"


def test_frontend_addresses_exist():
    client = TestClient(app)
    js = (Path(__file__).resolve().parents[2] / "frontend/src/api/client.js").read_text(encoding="utf-8")
    assert "/api/emergency-contacts" in js and "/api/faculty/sync-now" in js
    assert client.get("/api/emergency-contacts").json()["results"]


def test_pending_row_is_unpublished():
    header = "event_id,event_name,category,description,status\n"
    try:
        sync_csv_text_to_table(header + "EVT-31,Mehandi,Creo,x,Pending\n", "events", "test")
        assert not get_event_details("Mehandi")["found"]
    finally:
        from app.database import get_connection
        conn = get_connection()
        conn.execute("UPDATE events SET status = 'Confirmed' WHERE event_id = 'EVT-31'")
        conn.commit()
        conn.close()


def test_date_written_with_ordinal():
    for text in ["show me events on 9th january", "events on 9 Jan", "what is on January 9th"]:
        r = run_chroma_agent(text)
        assert r.intent == "get_event_schedule", text
        assert {c["event_date"] for c in r.cards} == {"2027-01-09"}


def test_greeting_is_just_a_greeting():
    r = run_chroma_agent("Helloo I am ALex")
    assert r.intent == "smalltalk" and r.cards == []


def test_follow_up_uses_last_event():
    first = run_chroma_agent("How do I register for Chess?")
    follow = run_chroma_agent("What are the rules for this event?", context_event=first.context_event)
    assert "Chess" in follow.answer and "not published" in follow.answer
    assert run_chroma_agent("where?", context_event="Chess").intent == "find_venue"


def test_answers_do_not_repeat_the_cards():
    r = run_chroma_agent("What sports events are available?")
    assert "\n" not in r.answer and len(r.answer) < 120


def test_bare_rules_question():
    assert "Chess" in run_chroma_agent("what are the rules?", context_event="Chess").answer
    assert run_chroma_agent("What are the rules for this event?").intent == "smalltalk"


def test_personal_details_are_not_answered_with_contacts():
    r = run_chroma_agent("My phone number is 9999999999, save it")
    assert r.intent == "smalltalk" and "don't store" in r.answer and r.cards == []


def test_medical_phone_number_still_reaches_help_desk():
    assert run_chroma_agent("Medical room phone number").intent == "emergency_help"


def test_colors_spelling_and_same_event_clash():
    assert run_chroma_agent("COLORS 2027 dates").cards
    from app.tools import check_event_clashes
    assert "same event" in check_event_clashes("Chess", "chess")["message"]


def test_chat_rate_limit_returns_429():
    from app.config import settings
    from app.main import _CHAT_HITS

    old = settings.chat_rate_limit_per_minute
    settings.chat_rate_limit_per_minute = 3
    _CHAT_HITS.clear()
    try:
        client = TestClient(app)
        codes = [client.post("/api/chat", json={"message": "hello"}).status_code for _ in range(4)]
        assert codes == [200, 200, 200, 429]
    finally:
        settings.chat_rate_limit_per_minute = old
        _CHAT_HITS.clear()


def test_database_summary_counts_only_confirmed_records():
    counts = TestClient(app).get("/api/database-summary").json()["confirmed_record_counts"]
    assert counts["events"] == 32  # the hidden Pending draft is not counted


def test_unrelated_question_is_not_matched_to_a_random_faq():
    assert not run_chroma_agent("Is there parking?").cards


def test_two_events_in_one_question_get_a_clash_check():
    r = run_chroma_agent("Chess and Kabaddi on Day 2")
    assert r.intent == "check_clashes"
    assert run_chroma_agent("Chess and Kabaddi fee").intent != "check_clashes"


def test_other_questions_after_plan_my_fest_are_answered_normally():
    first = run_chroma_agent("Plan my fest")
    history = [{"role": "user", "text": "Plan my fest"}, {"role": "assistant", "text": first.answer}]
    for question, intent in [
        ("What sports events are available?", "search_events"),
        ("Show me Culturals events", "search_events"),
        ("biryani stall", "search_stalls"),
        ("Do Spot Photography and Running overlap on Day 1?", "check_clashes"),
        ("Show me events scheduled on January 8.", "get_event_schedule"),
    ]:
        assert run_chroma_agent(question, history=history).intent == intent, question
    # ...while real planning replies still continue the plan
    for reply in ["4, sports", "just me", "dance and games", "3 of us budget 1000"]:
        assert run_chroma_agent(reply, history=history).intent == "plan_fest", reply
