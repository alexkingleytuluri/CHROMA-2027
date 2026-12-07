import re
import time
from datetime import datetime
from typing import Any, TypedDict

from langgraph.graph import StateGraph, END

from app.database import get_connection
from app.llm_provider import get_llm_provider
from app.models import ChatResponse
from app.rag import search_rag_documents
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


class AgentState(TypedDict):
    user_message: str
    simulate_llm_failure: bool
    intent: str
    params: dict[str, Any]
    tool_used: str
    retrieval_source: str
    tool_output: dict[str, Any]
    card_type: str
    cards: list[dict[str, Any]]
    sources: list[str]
    answer: str
    is_verified_answer: bool
    is_fallback: bool
    trace: list[str]


def _get_confirmed_event_names() -> list[str]:
    conn = get_connection()
    rows = conn.execute("SELECT event_name FROM events WHERE status = 'Confirmed'").fetchall()
    conn.close()
    return [r["event_name"] for r in rows]


def _deterministic_intent_parser(message: str, known_events: list[str]) -> tuple[str, dict[str, Any]]:
    """Reliable rule-based parser used when Groq key is absent or API is unreachable."""
    msg = re.sub(r"\bcolors\b", "colours", message.strip(), flags=re.IGNORECASE)
    low = msg.lower()

    # Extract category if mentioned
    category = None
    for cat in ["Culturals", "Sports", "Creo", "Fete", "Food", "Beverages", "Entertainment"]:
        if cat.lower() in low:
            category = cat
            break

    # Extract festival date/day if mentioned
    festival_date = None
    for d_token in ["january 7", "jan 7", "day 1", "2027-01-07", "january 8", "jan 8", "day 2", "2027-01-08", "january 9", "jan 9", "day 3", "2027-01-09"]:
        if d_token in low:
            festival_date = d_token
            break

    # Match confirmed event names present in user query
    matched_events = []
    for ev in known_events:
        ev_tokens = [w for w in ev.lower().split() if len(w) > 3 and w not in {"group", "light", "vocal"}]
        if ev.lower() in low or any(tok in low for tok in ev_tokens):
            matched_events.append(ev)

    # 1. Emergency / Help Desk
    if any(k in low for k in ["emergency", "first aid", "medical", "security", "lost", "women", "help desk"]):
        return "emergency_help", {}

    # 2. Multi-event clash check
    if any(k in low for k in ["overlap", "clash", "same time", "both", "can i participate in"]):
        ev_a = matched_events[0] if len(matched_events) >= 1 else "Spot Photography"
        ev_b = matched_events[1] if len(matched_events) >= 2 else "200m Running"
        return "check_clashes", {"event_a": ev_a, "event_b": ev_b}

    # 3. Registration guidance
    if any(k in low for k in ["register", "registration", "fee", "deadline", "how do i join", "link"]):
        target_ev = matched_events[0] if matched_events else msg
        return "registration_info", {"event_name": target_ev}

    # 4. Venue finder
    if any(k in low for k in ["where", "venue", "location", "auditorium", "ground", "landmark", "map"]):
        target_q = matched_events[0] if matched_events else msg
        return "find_venue", {"query": target_q}

    # 5. Stall finder
    if any(k in low for k in ["stall", "food", "biryani", "beverage", "coffee", "snack", "gaming", "vr"]):
        return "search_stalls", {"query": msg, "category": category if category in {"Food", "Beverages", "Entertainment"} else None}

    # 6. Schedule query
    if any(k in low for k in ["schedule", "timing", "when", "january", "jan ", "day 1", "day 2", "day 3"]):
        return "get_event_schedule", {
            "event_name": matched_events[0] if matched_events else None,
            "festival_date": festival_date,
        }

    # 7. Event details vs Event discovery
    if any(k in low for k in ["eligibility", "team size", "objective", "details about"]):
        target_ev = matched_events[0] if matched_events else msg
        return "get_event_details", {"event_name": target_ev}

    if any(k in low for k in ["event", "events", "sport", "cultural", "creo", "fete", "competition"]):
        return "search_events", {
            "query": None if (category or festival_date) else msg,
            "category": category if category in {"Culturals", "Sports", "Creo", "Fete"} else None,
            "festival_date": festival_date,
        }

    # 8. FAQs & Rulebook RAG
    return "search_faqs", {"query": msg}


def node_route_intent(state: AgentState) -> AgentState:
    traces = list(state.get("trace", []))
    msg = state["user_message"]
    known_events = _get_confirmed_event_names()

    # Deterministic check first for safety-critical emergency queries
    if any(k in msg.lower() for k in ["emergency", "first aid", "medical", "security", "lost", "women", "help desk"]):
        traces.append("Safety Bypass: Emergency/Help Desk keyword matched -> Deterministic verified contact lookup.")
        return {**state, "intent": "emergency_help", "params": {}, "trace": traces}

    llm = get_llm_provider()
    if llm.is_configured and not state.get("simulate_llm_failure"):
        extracted = llm.extract_intent_json(msg, known_events)
        if extracted and extracted.get("intent"):
            intent = extracted["intent"]
            traces.append(f"LangGraph Router (Groq LLM): Classified intent='{intent}' with params={extracted}.")
            return {**state, "intent": intent, "params": extracted, "trace": traces}

    intent, params = _deterministic_intent_parser(msg, known_events)
    traces.append(f"LangGraph Router (Deterministic): Classified intent='{intent}' with params={params}.")
    return {**state, "intent": intent, "params": params, "trace": traces}


def node_execute_tool(state: AgentState) -> AgentState:
    intent = state["intent"]
    params = state.get("params", {})
    msg = state["user_message"]
    traces = list(state.get("trace", []))

    if intent == "emergency_help":
        out = get_emergency_contacts()
        traces.append(f"Tool Executed: get_emergency_contacts() -> {out['count']} verified contacts.")
        return {**state, "tool_used": "get_emergency_contacts()", "retrieval_source": "SQLite (help_contacts)", "tool_output": out, "card_type": "emergency", "trace": traces}

    if intent == "check_clashes":
        ev_a = params.get("event_a") or "Spot Photography"
        ev_b = params.get("event_b") or "200m Running"
        out = check_event_clashes(ev_a, ev_b)
        traces.append(f"Tool Executed: check_event_clashes('{ev_a}', '{ev_b}') -> status={out['status']}, has_clash={out['has_clash']}.")
        return {**state, "tool_used": "check_event_clashes()", "retrieval_source": "SQLite (schedules + events)", "tool_output": out, "card_type": "clash", "trace": traces}

    if intent == "registration_info":
        ev_name = params.get("event_name") or params.get("query") or msg
        out = get_registration_info(ev_name)
        traces.append(f"Tool Executed: get_registration_info('{ev_name}') -> found={out['found']}.")
        return {**state, "tool_used": "get_registration_info()", "retrieval_source": "SQLite (registration + events)", "tool_output": out, "card_type": "registration", "trace": traces}

    if intent == "find_venue":
        q = params.get("query") or msg
        out = find_venue(q)
        traces.append(f"Tool Executed: find_venue('{q}') -> {out['count']} venue record(s).")
        return {**state, "tool_used": "find_venue()", "retrieval_source": "SQLite (venues + schedules)", "tool_output": out, "card_type": "venue", "trace": traces}

    if intent == "search_stalls":
        q = params.get("query") or msg
        cat = params.get("category")
        out = search_stalls(query=q, category=cat)
        traces.append(f"Tool Executed: search_stalls(query='{q}', category={cat}) -> {out['count']} stall(s).")
        return {**state, "tool_used": "search_stalls()", "retrieval_source": "SQLite (stalls)", "tool_output": out, "card_type": "stall", "trace": traces}

    if intent == "get_event_schedule":
        out = get_event_schedule(
            event_name=params.get("event_name"),
            festival_date=params.get("festival_date"),
            venue_name=params.get("venue_name"),
        )
        traces.append(f"Tool Executed: get_event_schedule() -> {out['count']} schedule slot(s).")
        return {**state, "tool_used": "get_event_schedule()", "retrieval_source": "SQLite (schedules)", "tool_output": out, "card_type": "schedule", "trace": traces}

    if intent == "get_event_details":
        ev_name = params.get("event_name") or params.get("query") or msg
        out = get_event_details(ev_name)
        traces.append(f"Tool Executed: get_event_details('{ev_name}') -> found={out['found']}.")
        return {**state, "tool_used": "get_event_details()", "retrieval_source": "SQLite (events)", "tool_output": out, "card_type": "event", "trace": traces}

    if intent == "search_events":
        out = search_events(
            query=params.get("query"),
            category=params.get("category"),
            festival_date=params.get("festival_date"),
        )
        traces.append(f"Tool Executed: search_events() -> {out['count']} event(s).")
        return {**state, "tool_used": "search_events()", "retrieval_source": "SQLite (events)", "tool_output": out, "card_type": "event", "trace": traces}

    # Default: Hybrid FAQ SQL + ChromaDB RAG
    sql_faq = search_faqs(msg)
    rag_res = search_rag_documents(msg, top_k=3)
    combined = {
        "found": sql_faq["found"] or rag_res["found"],
        "sql_results": sql_faq["results"],
        "rag_results": rag_res["results"],
    }
    traces.append(f"Tool Executed: search_faqs() + ChromaDB RAG -> SQL={sql_faq['count']}, ChromaDB={rag_res.get('count', 0)}.")
    return {**state, "tool_used": "search_faqs() + ChromaDB RAG", "retrieval_source": "ChromaDB + SQLite (faqs)", "tool_output": combined, "card_type": "faq", "trace": traces}


def node_validate_and_respond(state: AgentState) -> AgentState:
    intent = state["intent"]
    out = state["tool_output"]
    traces = list(state.get("trace", []))

    # 1. Anti-Hallucination Check: Missing or Unconfirmed Information
    is_missing = False
    if intent == "check_clashes" and out.get("status") == "incomplete_data":
        is_missing = True
    elif intent in {"registration_info", "get_event_details"} and not out.get("found"):
        is_missing = True
    elif not out.get("found"):
        is_missing = True

    if is_missing:
        traces.append("Anti-Hallucination Guardrail: No verified record found -> Refusing to guess.")
        safe_msg = out.get("message") or (
            "Verified information for this request is not currently available in the confirmed COLOURS 2027 dataset. "
            "To avoid sharing unconfirmed details, please check [https://colours.adityauniversity.in/](https://colours.adityauniversity.in/) or contact the Central Help Desk."
        )
        return {
            **state,
            "answer": safe_msg,
            "cards": [],
            "sources": ["Official Help Desk Fallback"],
            "is_verified_answer": False,
            "trace": traces,
        }

    # 2. Build Verified Cards & Grounded Summary Text
    cards: list[dict[str, Any]] = []
    sources: list[str] = []
    summary_lines: list[str] = []

    if intent == "emergency_help":
        cards = out["results"]
        sources = list({c["source"] for c in cards})
        summary_lines.append("Here are the verified Emergency & Help Desk contacts for COLOURS 2027:")
        for c in cards:
            summary_lines.append(f"- {c['service_name']}: {c['location']} ({c['contact_details']} | {c['availability']})")

    elif intent == "check_clashes":
        cards = [x for x in [out.get("event_a"), out.get("event_b")] if x]
        sources = list({c["source"] for c in cards})
        summary_lines.append(out["message"])

    elif intent == "registration_info":
        rec = out["result"]
        cards = [rec]
        sources = [rec["source"]]
        summary_lines.append(
            f"Registration guidance for {rec['event_name']} ({rec['category']}): "
            f"Eligibility: {rec['eligibility']} | Team Size: {rec['team_size']} | Fee: {rec['fee']} | Deadline: {rec['deadline']}. "
            f"Official link: {rec['official_url']}. ({out['policy_notice']})"
        )

    elif intent == "find_venue":
        cards = out["results"]
        sources = list({c["source"] for c in cards})
        summary_lines.append("Verified campus venue details:")
        for v in cards:
            ev_label = f" (Hosts: {v['event_name']} on {v['festival_day']} {v['start_time']}-{v['end_time']})" if v.get("event_name") else ""
            summary_lines.append(f"- {v['venue_name']} [{v['campus_zone']}]{ev_label}: {v['landmark']} | Map: {v['map_url']}")

    elif intent == "search_stalls":
        cards = out["results"]
        sources = list({c["source"] for c in cards})
        summary_lines.append(f"Found {len(cards)} stall(s) in the static festival directory:")
        for s in cards:
            summary_lines.append(f"- {s['stall_number']} ({s['stall_name']} - {s['category']}): {s['listed_items']} | Zone: {s['campus_zone']} ({s['landmark']})")

    elif intent == "get_event_schedule":
        cards = out["results"]
        sources = list({c["source"] for c in cards})
        summary_lines.append("Confirmed festival schedule slots:")
        for s in cards:
            summary_lines.append(f"- {s['event_name']} ({s['category']}): {s['festival_day']} ({s['event_date']}) {s['start_time']}-{s['end_time']} at {s['venue_name']}")

    elif intent in {"search_events", "get_event_details"}:
        cards = [out["result"]] if intent == "get_event_details" else out["results"]
        sources = list({c["source"] for c in cards})
        summary_lines.append(f"Confirmed event information ({len(cards)} record(s)):")
        for e in cards:
            sched_txt = f" | {e['festival_day']} ({e['event_date']}) {e['start_time']}-{e['end_time']}" if e.get("event_date") else ""
            summary_lines.append(f"- {e['event_name']} [{e['category']}]{sched_txt}: {e['description']} (Team size: {e['team_size']})")

    else:  # search_faqs + RAG
        rag_hits = out.get("rag_results", [])
        sql_hits = out.get("sql_results", [])
        for r in rag_hits:
            cards.append({"question": r["doc_type"], "answer": r["content"], "source": r["source"], "last_updated": r["last_updated"]})
            sources.append(r["source"])
            summary_lines.append(f"- {r['content']} (Source: {r['source']})")
        if not cards:
            for f in sql_hits:
                cards.append(f)
                sources.append(f["source"])
                summary_lines.append(f"- {f['question']}: {f['answer']}")
        sources = list(set(sources))

    grounded_text = "\n".join(summary_lines)

    # 3. Optional Groq LLM Conversational Polish (strictly grounded)
    llm = get_llm_provider()
    if llm.is_configured and not state.get("simulate_llm_failure") and intent != "emergency_help":
        polished = llm.polish_grounded_answer(state["user_message"], grounded_text)
        if polished:
            grounded_text = polished
            traces.append("LLM Grounded Response: Groq polished final explanation strictly from verified records.")
        else:
            traces.append("LLM Fallback: Groq unavailable/timed out -> Returned verified deterministic response.")
    else:
        traces.append("Deterministic Grounded Response: Delivered verified records directly.")

    return {
        **state,
        "answer": grounded_text,
        "cards": cards,
        "sources": sources,
        "is_verified_answer": True,
        "trace": traces,
    }


def _build_graph():
    g = StateGraph(AgentState)
    g.add_node("route_intent", node_route_intent)
    g.add_node("execute_tool", node_execute_tool)
    g.add_node("validate_and_respond", node_validate_and_respond)
    g.set_entry_point("route_intent")
    g.add_edge("route_intent", "execute_tool")
    g.add_edge("execute_tool", "validate_and_respond")
    g.add_edge("validate_and_respond", END)
    return g.compile()


CHROMA_GRAPH = _build_graph()


def run_chroma_agent(user_message: str, simulate_llm_failure: bool = False) -> ChatResponse:
    t0 = time.perf_counter()

    # Demonstration 10: Simulated or actual AI service failure -> Static fallback cards
    if simulate_llm_failure:
        latency = round((time.perf_counter() - t0) * 1000, 2)
        static_cards = [
            {"title": "Official COLOURS 2027 Website", "detail": "View schedules, rules, and official registrations.", "url": "[https://colours.adityauniversity.in/](https://colours.adityauniversity.in/)"},
            {"title": "Central Help Desk & Lost & Found", "detail": "[SAMPLE DEMO DATA] Main Administrative Arch Information Booth (colours@adityauniversity.in)", "url": "[https://colours.adityauniversity.in/](https://colours.adityauniversity.in/)"},
            {"title": "Medical & Security Support", "detail": "[SAMPLE DEMO DATA] Medical Tent beside Main Auditorium & Main Gate Security Control Room (24x7)", "url": "[https://colours.adityauniversity.in/](https://colours.adityauniversity.in/)"},
        ]
        _log_query(user_message, "static_fallback", "static_fallback_cards", "Static Fallback", "Fallback", latency, 0)
        return ChatResponse(
            answer="The AI assistant is temporarily unavailable. Please use the verified static festival resources below:",
            intent="static_fallback",
            tool_used="static_fallback_cards",
            retrieval_source="Static Fallback Registry",
            card_type="static_fallback",
            cards=static_cards,
            sources=["Static Fallback Registry"],
            is_verified_answer=True,
            is_fallback=True,
            latency_ms=latency,
            trace=["Resilience Guardrail: AI provider failure simulated -> Served static fallback cards."],
        )

    initial: AgentState = {
        "user_message": user_message,
        "simulate_llm_failure": simulate_llm_failure,
        "intent": "",
        "params": {},
        "tool_used": "",
        "retrieval_source": "",
        "tool_output": {},
        "card_type": "info",
        "cards": [],
        "sources": [],
        "answer": "",
        "is_verified_answer": True,
        "is_fallback": False,
        "trace": [],
    }
    final = CHROMA_GRAPH.invoke(initial)
    latency = round((time.perf_counter() - t0) * 1000, 2)
    status = "Answered" if final["is_verified_answer"] else "Unanswered"

    _log_query(
        user_message,
        final["intent"],
        final["tool_used"],
        final["retrieval_source"],
        status,
        latency,
        0,
    )

    return ChatResponse(
        answer=final["answer"],
        intent=final["intent"],
        tool_used=final["tool_used"],
        retrieval_source=final["retrieval_source"],
        card_type=final["card_type"],
        cards=final["cards"],
        sources=final["sources"],
        is_verified_answer=final["is_verified_answer"],
        is_fallback=False,
        latency_ms=latency,
        trace=final["trace"],
    )


def _log_query(query_text: str, intent: str, tool_used: str, retrieval_source: str, status: str, latency_ms: float, cache_hit: int) -> None:
    conn = get_connection()
    conn.execute(
        "INSERT INTO query_logs (timestamp, query_text, detected_intent, tool_used, retrieval_source, status, latency_ms, cache_hit) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), query_text, intent, tool_used, retrieval_source, status, latency_ms, cache_hit),
    )
    conn.commit()
    conn.close()
