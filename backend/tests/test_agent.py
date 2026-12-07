import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.database import init_database
from app.rag import rebuild_rag_index
from app.agent import run_chroma_agent

init_database()
rebuild_rag_index()


def test_demo_scenarios_end_to_end():
    # Demo 1: Event Discovery
    r1 = run_chroma_agent("What sports events are available?")
    assert r1.is_verified_answer is True
    assert "200m Running" in r1.answer

    # Demo 2: Event Schedule
    r2 = run_chroma_agent("Show me events scheduled on January 8.")
    assert r2.is_verified_answer is True
    assert "Classical & Light Vocal Singing" in r2.answer

    # Demo 3: Multi-Event Clash Detection
    r3 = run_chroma_agent("Do Spot Photography and 200m Running overlap on Day 1?")
    assert r3.intent == "check_clashes"
    assert "overlap" in r3.answer.lower()

    # Demo 4: Venue Finder
    r4 = run_chroma_agent("Where is the dance competition happening?")
    assert r4.intent == "find_venue"
    assert "Main Open-Air Auditorium" in r4.answer

    # Demo 5: Basic Stall Finder
    r5 = run_chroma_agent("Which stalls have food items?")
    assert r5.intent == "search_stalls"
    assert "Stall 1" in r5.answer

    # Demo 6: Registration Guidance
    r6 = run_chroma_agent("How do I register for the singing competition?")
    assert r6.intent == "registration_info"
    assert "colours.adityauniversity.in" in r6.answer

    # Demo 7: FAQ and PDF Rulebook RAG
    r7 = run_chroma_agent("What are the rules for physical college ID and prohibited items?")
    assert r7.is_verified_answer is True
    assert len(r7.cards) >= 1

    # Demo 8: Safe Anti-Hallucination Fallback on Unknown Query
    r8 = run_chroma_agent("What is the ticket price for helicopter rides?")
    assert r8.is_verified_answer is False
    assert "not currently available" in r8.answer.lower()

    # Demo 10: AI Service Failure Static Fallback
    r10 = run_chroma_agent("What sports events are available?", simulate_llm_failure=True)
    assert r10.is_fallback is True
    assert r10.card_type == "static_fallback"
    assert len(r10.cards) == 3
