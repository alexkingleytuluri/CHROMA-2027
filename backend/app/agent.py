import re
import time
from datetime import datetime
from typing import Any, TypedDict

from langgraph.graph import StateGraph, END

from app.cache import query_cache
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
    msg = re.sub(r"\bcolors\b", "colours", message.strip(), flags=re.IGNORECASE)
    low = msg.lower()

    category = None
    for cat in ["Culturals", "Sports", "Creo", "Fete", "Food", "Beverages", "Entertainment"]:
        if cat.lower() in low:
            category = cat
            break

    festival_date = None
    for d_token in ["january 7", "jan 7", "day 1", "2027-01-07", "january 8", "jan 8", "day 2", "2027-01-08", "january 9", "jan 9", "day 3", "2027-01-09"]:
        if d_token in low:
            festival_date = d_token
            break

    matched_events = []
    for ev in known_events:
        base_ev = ev.split("(")[0].strip().lower()
        if ev.lower() in low or (len(base_ev) > 3 and base_ev in low):
            if ev not in matched_events:
                matched_events.append(ev)

    if any(k in low for k in ["emergency", "first aid", "medical", "security", "lost", "women", "help desk", "coordinator", "phone", "contact"]):
        return "emergency_help", {}

    if any(k in low for k in ["overlap", "clash", "same time", "both", "can i participate in"]):
        ev_a = matched_events[0] if len(matched_events) >= 1 else "Spot Photography"
        ev_b = matched_events[1] if len(matched_events) >= 2 else "Running"
        return "check_clashes", {"event_a": ev_a, "event_b": ev_b}

    if any(k in low for k in ["register", "registration", "fee", "fees", "cost", "price", "deadline", "how do i join", "link"]):
        target_ev = matched_events[0] if matched_events else msg
        return "registration_info", {"event_name": target_ev}

    if any(k in low for k in ["where", "venue", "location", "auditorium", "ground", "bhavan", "room", "landmark", "map"]):
        target_q = matched_events[0] if matched_events else msg
        return "find_venue", {"query": target_q}

    if any(k in low for k in ["stall", "food", "biryani", "beverage", "coffee", "snack", "gaming", "vr", "fete"]):
        return "search_stalls", {
            "query": None if category in {"Food", "Beverages", "Entertainment", "Fete"} else msg,
            "category": category if category in {"Food", "Beverages", "Entertainment"} else None,
        }

    if any(k in low for k in ["schedule", "timing", "when", "january", "jan ", "day 1", "day 2", "day 3"]):
        return "get_event_schedule", {
            "event_name": matched_events[0] if matched_events else None,
            "festival_date": festival_date,
        }

    if any(k in low for k in ["eligibility", "team size", "objective", "details about"]):
        target_ev = matched_events[0] if matched_events else msg
        return "get_event_details", {"event_name": target_ev}

    if matched_events or any(k in low for k in ["event", "events", "sport", "cultural", "creo", "competition", "dance", "singing", "kabaddi", "chess"]):
        return "search_events", {
            "query": None if (category or festival_date) else msg,
            "category": category if category in {"Culturals", "Sports", "Creo"} else None,
            "festival_date": festival_date,
        }

    return "search_faqs", {"query": msg}


def node_route_intent(state: AgentState) -> AgentState:
    traces = list(state.get("trace", []))
    msg = state["user_message"]
    known_events = _get_confirmed_event_names()

    if any(k in msg.lower() for k in ["emergency", "first aid", "medical", "security", "lost", "help desk", "coordinator"]):
        traces.append("Safety & Coordinator Bypass: Matched verified contact/coordinator directory.")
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
        ev_b = params.get("event_b") or "Running"
        out = check_event_clashes(ev_a, ev_b)
        traces.append(f"Tool Executed: check_event_clashes('{ev_a}', '{ev_b}') -> status={out['status']}, has_clash={out['has_clash']}.")
        return {**state, "tool_used": "check_event_clashes()", "retrieval_source": "SQLite (schedules + events)", "tool_output": out, "card_type": "clash", "trace": traces}

    if intent == "registration_info":
        ev_name = params.get("event_name") or params.get("query") or msg
        out = get_registration_info(ev_name)
        traces.append(f"Tool Executed: get_registration_info('{ev_name}') -> found={out['found']} ({len(out.get('results', []))} record(s)).")
        return {**state, "tool_used": "get_registration_info()", "retrieval_source": "SQLite (registration + events)", "tool_output": out, "card_type": "registration", "trace": traces}

    if intent == "find_venue":
        q = params.get("query") or msg
        out = find_venue(q)
        traces.append(f"Tool Executed: find_venue('{q}') -> {out['count']} venue record(s).")
        return {**state, "tool_used": "find_venue()", "retrieval_source": "SQLite (venues + events)", "tool_output": out, "card_type": "venue", "trace": traces}

    if intent == "search_stalls":
        q = params.get("query")
        cat = params.get("category")
        out = search_stalls(query=q, category=cat)
        traces.append(f"Tool Executed: search_stalls(query={q}, category={cat}) -> {out['count']} stall(s).")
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
        return {**state, "tool_used": "search_events()", "retrieval_source": "SQLite (events + venues)", "tool_output": out, "card_type": "event", "trace": traces}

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
            "To avoid sharing unconfirmed details, please check https://colours.adityauniversity.in/ or contact the Arena Faculty Coordinators."
        )
        return {
            **state,
            "answer": safe_msg,
            "cards": [],
            "sources": ["Official Portal Fallback"],
            "is_verified_answer": False,
            "trace": traces,
        }

    cards: list[dict[str, Any]] = []
    sources: list[str] = []
    summary_lines: list[str] = []

    if intent == "emergency_help":
        cards = out["results"]
        sources = list({c["source"] for c in cards})
        summary_lines.append("Here are the verified COLOURS 2027 Arena Faculty Coordinators and campus support contacts:")
        for c in cards:
            summary_lines.append(f"- {c['service_name']}: {c['contact_details']} ({c['location']})")

    elif intent == "check_clashes":
        cards = [x for x in [out.get("event_a"), out.get("event_b")] if x]
        sources = list({c["source"] for c in cards})
        summary_lines.append(out["message"])

    elif intent == "registration_info":
        cards = out.get("results") or [out["result"]]
        sources = list({c["source"] for c in cards})
        summary_lines.append(f"Official registration details ({len(cards)} matching event option(s)):")
        for rec in cards:
            summary_lines.append(
                f"- {rec['event_name']} ({rec['category']}): Participation: {rec['team_size']} | Fee: {rec['fee']} | Venue: {rec.get('venue_name', 'Check portal')} | Register at: {rec['official_url']}"
            )
        summary_lines.append(f"({out['policy_notice']})")

    elif intent == "find_venue":
        cards = out["results"]
        sources = list({c["source"] for c in cards})
        summary_lines.append(f"Verified campus venue details ({len(cards)} match(es)):")
        for v in cards:
            ev_label = f" — Hosts: {v['event_name']} ({v.get('registration_fee', '')})" if v.get("event_name") else ""
            summary_lines.append(f"- {v['venue_name']}{ev_label} | {v['landmark']}")

    elif intent == "search_stalls":
        cards = out["results"]
        sources = list({c["source"] for c in cards})
        summary_lines.append(f"Found {len(cards)} stall(s) in the static festival directory:")
        for s in cards:
            summary_lines.append(f"- {s['stall_number']} ({s['stall_name']} - {s['category']}): {s['listed_items']} | {s['landmark']}")

    elif intent == "get_event_schedule":
        cards = out["results"]
        sources = list({c["source"] for c in cards})
        summary_lines.append("Schedule slots:")
        for s in cards:
            summary_lines.append(f"- {s['event_name']} ({s['category']}): {s['festival_day']} ({s['event_date']}) {s['start_time']}-{s['end_time']} at {s['venue_name']}")

    elif intent in {"search_events", "get_event_details"}:
        cards = [out["result"]] if intent == "get_event_details" else out["results"]
        sources = list({c["source"] for c in cards})
        summary_lines.append(f"Confirmed COLOURS 2027 events ({len(cards)} found):")
        for e in cards:
            v_txt = f" | Venue: {e['venue_name']}" if e.get("venue_name") else ""
            summary_lines.append(
                f"- {e['event_name']} [{e['category']}] — {e['team_size']} | Fee: {e.get('registration_fee', 'Check Portal')}{v_txt}"
            )

    else:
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

    if simulate_llm_failure:
        latency = round((time.perf_counter() - t0) * 1000, 2)
        static_cards = [
            {"title": "Official COLOURS 2027 Website", "detail": "View all 32 events, room numbers, fees, and registrations.", "url": "https://colours.adityauniversity.in/"},
            {"title": "Arena Faculty Coordinators", "detail": "Culturals: Dr. N Ram Babu (8473917384) | Sports: Dr. N Ravi (9912393905) | Creo: Dr. B Srinivas (9866732745) | Fete: Mr. J D Venkatesh (7036266661)", "url": "https://colours.adityauniversity.in/"},
        ]
        _log_query(user_message, "static_fallback", "static_fallback_cards", "Static Fallback", "Fallback", latency, 0)
        return ChatResponse(
            answer="The AI assistant is temporarily unavailable. Please use the verified COLOURS 2027 resources below:",
            intent="static_fallback",
            tool_used="static_fallback_cards",
            retrieval_source="Static Fallback Registry",
            card_type="static_fallback",
            cards=static_cards,
            sources=["colours.adityauniversity.in"],
            is_verified_answer=True,
            is_fallback=True,
            latency_ms=latency,
            trace=["Resilience Guardrail: AI provider failure simulated -> Served static fallback cards."],
        )

    cached_resp = query_cache.get(user_message)
    if cached_resp is not None:
        latency = round((time.perf_counter() - t0) * 1000, 2)
        cached_copy = cached_resp.model_copy(
            update={
                "latency_ms": latency,
                "trace": ["Cache Hit: Served verified response from cache (<2ms, zero LLM calls)."] + cached_resp.trace,
            }
        )
        _log_query(user_message, cached_copy.intent, cached_copy.tool_used, cached_copy.retrieval_source, "Answered", latency, 1)
        return cached_copy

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

    resp = ChatResponse(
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

    if final["is_verified_answer"]:
        query_cache.set(user_message, resp)

    _log_query(user_message, resp.intent, resp.tool_used, resp.retrieval_source, status, latency, 0)
    return resp


def _log_query(query_text: str, intent: str, tool_used: str, retrieval_source: str, status: str, latency_ms: float, cache_hit: int) -> None:
    conn = get_connection()
    conn.execute(
        "INSERT INTO query_logs (timestamp, query_text, detected_intent, tool_used, retrieval_source, status, latency_ms, cache_hit) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), query_text, intent, tool_used, retrieval_source, status, latency_ms, cache_hit),
    )
    conn.commit()
    conn.close()