import sys
from pathlib import Path

# Ensure backend/ is on Python path for pytest
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.database import init_database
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

init_database()


def test_event_discovery_and_pending_exclusion():
    sports = search_events(category="Sports")
    assert sports["found"] is True
    assert any("200m Running" in e["event_name"] for e in sports["results"])

    # EVT-06 is marked 'Pending' and must NEVER be returned
    pending = search_events(query="Drone")
    assert pending["found"] is False


def test_schedule_by_date():
    jan8 = get_event_schedule(festival_date="January 8")
    assert jan8["found"] is True
    assert jan8["results"][0]["event_date"] == "2027-01-08"


def test_multi_event_clash_detection():
    # Day 1: 200m Running (09:30-11:30) and Spot Photography (10:30-13:30) overlap!
    clash = check_event_clashes("Spot Photography", "200m Running")
    assert clash["status"] == "compared"
    assert clash["has_clash"] is True
    assert "Clash Warning" in clash["message"]

    # Day 1: Western Group Dance (14:00-17:00) and 200m Running (09:30-11:30) do not overlap
    no_clash = check_event_clashes("Western Group Dance", "200m Running")
    assert no_clash["status"] == "compared"
    assert no_clash["has_clash"] is False
    assert "do not guarantee travel time" in no_clash["message"]

    # Missing/unconfirmed event returns incomplete_data safely
    unknown = check_event_clashes("Spot Photography", "Robotics")
    assert unknown["status"] == "incomplete_data"
    assert unknown["has_clash"] is None


def test_venue_finder():
    res = find_venue("Western Group Dance")
    assert res["found"] is True
    assert "Main Open-Air Auditorium" in res["results"][0]["venue_name"]


def test_stall_finder_exact_and_category():
    food = search_stalls(category="Food")
    assert food["found"] is True
    assert food["count"] >= 2

    stall1 = search_stalls(query="Stall 1")
    assert stall1["found"] is True
    assert stall1["results"][0]["stall_number"] == "Stall 1"


def test_registration_read_only_guidance():
    reg = get_registration_info("Vocal Singing")
    assert reg["found"] is True
    assert "colours.adityauniversity.in" in reg["result"]["official_url"]
    assert "does not submit registrations" in reg["policy_notice"]


def test_faq_and_emergency_contacts():
    faqs = search_faqs("rules")
    assert faqs["found"] is True

    emg = get_emergency_contacts()
    assert emg["found"] is True
    assert emg["count"] == 4
