import sys
from pathlib import Path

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
    res = search_events(category="Sports")
    assert res["found"] is True
    names = [e["event_name"] for e in res["results"]]
    assert "Running" in names
    assert "Kabaddi" in names
    assert "Chess" in names

    all_events = search_events()
    all_names = [e["event_name"] for e in all_events["results"]]
    assert "Unconfirmed Drone Light Show" not in all_names
    assert len(all_names) == 32


def test_schedule_by_date():
    res = get_event_schedule(festival_date="January 8")
    assert res["found"] is True
    names = [s["event_name"] for s in res["results"]]
    assert "Singing (Solo)" in names


def test_multi_event_clash_detection():
    clash = check_event_clashes("Spot Photography", "Running")
    assert clash["status"] == "compared"
    assert clash["has_clash"] is True
    assert "Clash Warning" in clash["message"]

    no_clash = check_event_clashes("Running", "Dance Duet")
    assert no_clash["status"] == "compared"
    assert no_clash["has_clash"] is False


def test_venue_finder():
    res = find_venue("Dance")
    assert res["found"] is True
    venues = [v["venue_name"] for v in res["results"]]
    assert any("Ratan Tata Bhavan" in v for v in venues)
    assert any("Visweswaraya Bhavan" in v for v in venues)


def test_stall_finder_exact_and_category():
    exact = search_stalls(query="Stall 1")
    assert exact["count"] == 1
    assert exact["results"][0]["stall_number"] == "Stall 1"

    food = search_stalls(category="Food")
    assert food["count"] >= 2


def test_registration_read_only_guidance():
    reg = get_registration_info("Kabaddi")
    assert reg["found"] is True
    assert "Male: ₹1000/- | Female: ₹700/-" in reg["result"]["fee"]
    assert "colours.adityauniversity.in" in reg["result"]["official_url"]


def test_faq_and_emergency_contacts():
    faq = search_faqs("flea market")
    assert faq["found"] is True
    contacts = get_emergency_contacts()
    assert contacts["found"] is True
    assert contacts["count"] >= 4