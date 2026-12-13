import re
import time
from datetime import datetime
from typing import Any, TypedDict

from langgraph.graph import StateGraph, END

from app.brain import run_brain
from app.cache import query_cache
from app.database import get_connection
from app.llm_provider import get_llm_provider
from app.models import ChatResponse
from app.planner import parse_plan_request, plan_fest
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


def _has(text: str, words: list[str]) -> bool:
    """Whole-word match (plural allowed), so 'phone' does not fire inside other words."""
    return any(re.search(rf"\b{re.escape(w.strip())}s?\b", text) for w in words)


GREETING = r"^(hi+|he+l+o+|hey+|namaste|good (morning|afternoon|evening))\b"
TOPIC_WORDS = ["event", "stall", "food", "fee", "register", "venue", "where", "when", "schedule", "contact", "emergency", "medical", "lost"]


def _normalize_dates(text: str) -> str:
    """Turns '9th January', '9 Jan' and 'January 9th' into 'january 9'."""
    month = r"jan(?:uary)?"
    text = re.sub(rf"\b([789])(?:st|nd|rd|th)?\s+(?:of\s+)?{month}\b", r"january \1", text, flags=re.IGNORECASE)
    return re.sub(rf"\b{month}\s+([789])(?:st|nd|rd|th)\b", r"january \1", text, flags=re.IGNORECASE)


def _matched_events(text: str, known_events: list[str]) -> list[str]:
    low = text.lower()
    return [e for e in known_events if e.lower() in low or _has(low, [e.split("(")[0].strip().lower()])]


def _apply_context(message: str, context_event: str | None, known_events: list[str]) -> str:
    """Fills in the last event for follow-ups such as 'what is its fee?'."""
    if context_event not in known_events or _matched_events(message, known_events):
        return message
    replaced, count = re.subn(r"\b(this|that|the same) (event|one|competition)\b|\bit\b", lambda m: context_event, message, flags=re.IGNORECASE)
    if count:
        return replaced
    follow_up = r"^(and |what about |what is |what are |what.s )?(the |its )?(fees?|venue|timings?|rules|team size|registration|register|where|when)( is| for)?\s*\??$"
    if re.search(follow_up, message.strip(), flags=re.IGNORECASE):
        return f"{message.rstrip(' ?')} for {context_event}"
    return message


def _deterministic_intent_parser(message: str, known_events: list[str]) -> tuple[str, dict[str, Any]]:
    msg = re.sub(r"\bcolors\b", "colours", message.strip(), flags=re.IGNORECASE)
    msg = _normalize_dates(msg)
    low = msg.lower()

    if re.search(r"\b\d{10}\b", low) or re.search(r"\bmy (phone|mobile|email|e-mail|number|address|aadhaar|name is)\b", low):
        return "smalltalk", {"kind": "privacy"}

    short = len(low.split()) <= 6 and not _has(low, TOPIC_WORDS) and not _matched_events(low, known_events)
    if short and re.search(GREETING, low):
        return "smalltalk", {"kind": "greeting"}
    if short and _has(low, ["thank you", "thank", "bye"]):
        return "smalltalk", {"kind": "thanks"}
    if _has(low, ["who are you", "what can you do", "help me"]):
        return "smalltalk", {"kind": "about"}

    size, interests, _ = parse_plan_request(low)
    group_request = size is not None and bool(interests)
    open_request = (_has(low, ["participate", "take part", "suggest"]) or "my friends" in low) and not _matched_events(low, known_events)
    if low.startswith("plan") or group_request or (open_request and not _has(low, ["stall", "food"])):
        return "plan_fest", {"text": msg}

    if _has(low, ["cool drink", "cooldrink", "soft drink", "drink", "thirsty"]):
        return "search_stalls", {"query": None, "category": "Beverages"}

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

    if _has(low, ["emergency", "first aid", "medical", "doctor", "ambulance", "security", "lost", "help desk", "coordinator"]) or (_has(low, ["contact", "phone number"]) and not _has(low, ["my"])):
        return "emergency_help", {}

    if _has(low, ["overlap", "clash", "same time"]) or (len(matched_events) >= 2 and (_has(low, ["both", "participate", "and", "with", "or", "then"]) and not _has(low, ["fee", "fees", "cost", "price", "where", "venue", "location", "rules", "event", "events", "competition", "competitions"]))):
        ordered = sorted(matched_events, key=lambda e: low.find(e.split("(")[0].strip().lower()))
        return "check_clashes", {"event_a": ordered[0] if ordered else None, "event_b": ordered[1] if len(ordered) > 1 else None}

    if _has(low, ["prize", "parking", "accommodation"]):
        return "search_faqs", {"query": msg}

    if _has(low, ["stall", "food", "biryani", "ice cream", "kulfi", "beverage", "juice", "coffee", "snack", "dosa", "noodles", "chaat", "vr"]):
        return "search_stalls", {"query": msg}

    if matched_events and _has(low, ["rule", "eligibility", "team size", "about", "detail", "objective"]):
        return "event_info", {"names": matched_events, "asked": "rules" if _has(low, ["rule", "eligibility", "objective"]) else "details"}

    generic = r"\b(how|do|can|i|to|register|registration|for|an|a|the|event|events|what|is|are|fees?|rules|this|that)\b|\W"
    if not matched_events and not re.sub(generic, "", low):
        return "smalltalk", {"kind": "which_event"}

    if _has(low, ["register", "registration", "fee", "cost", "price", "deadline", "how do i join", "link"]):
        target_ev = matched_events[0].split("(")[0].strip() if matched_events else msg
        return "registration_info", {"event_name": target_ev}

    if _has(low, ["where", "venue", "location", "auditorium", "ground", "bhavan", "room", "landmark", "map"]):
        target_q = matched_events[0].split("(")[0].strip() if matched_events else msg
        return "find_venue", {"query": target_q}

    wants_time = _has(low, ["schedule", "timing", "when", "start", "january", "jan", "day 1", "day 2", "day 3"])
    if wants_time and (matched_events or festival_date or _has(low, ["schedule", "timing"])):
        return "get_event_schedule", {
            "event_name": matched_events[0].split("(")[0].strip() if matched_events else None,
            "festival_date": festival_date,
        }
    if wants_time:
        return "search_faqs", {"query": msg}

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

    intent, params = _deterministic_intent_parser(msg, known_events)

    llm = get_llm_provider()
    if intent == "search_faqs" and llm.is_configured and not state.get("simulate_llm_failure"):
        extracted = llm.extract_intent_json(msg, known_events)
        if extracted and extracted.get("intent"):
            intent = extracted["intent"]
            params = extracted
            traces.append(f"LangGraph Router (Groq LLM): Classified intent='{intent}' with params={extracted}.")
            return {**state, "intent": intent, "params": params, "trace": traces}

    traces.append(f"LangGraph Router (Fast-Path): Classified intent='{intent}' with params={params}.")
    return {**state, "intent": intent, "params": params, "trace": traces}


def node_execute_tool(state: AgentState) -> AgentState:
    intent = state["intent"]
    params = state.get("params", {})
    msg = state["user_message"]
    traces = list(state.get("trace", []))

    if intent == "smalltalk":
        replies = {
            "greeting": "Hello! I can help with COLOURS 2027 events, fees, venues, stalls and contacts. What would you like to know?",
            "thanks": "You're welcome. Enjoy COLOURS 2027!",
            "about": "I'm CHROMA, a read-only guide to COLOURS 2027. Try: 'sports events', 'fee for chess', 'where can I get biryani?'",
            "privacy": "I don't store personal details, so please don't share them here. Use the Register button to continue on the official website.",
            "which_event": "Which event do you mean? For example: 'register for Chess'.",
        }
        return {**state, "tool_used": "none", "retrieval_source": "none", "tool_output": {"found": True, "reply": replies[params["kind"]]}, "card_type": "none", "trace": traces}

    if intent == "plan_fest":
        size, interests, budget = parse_plan_request(params["text"])
        if size is None or not interests:
            limit = f", budget up to ₹{budget}" if budget else ""
            if size is not None:
                question = f"Happy to plan it! Got it: {size} of you{limit}. What do you enjoy (dance, music, sports, art, games)?"
            elif interests:
                question = f"Happy to plan it! Nice choice. How many of you are there{', and any budget' if not budget else ''}?"
            else:
                question = "Happy to plan it! How many of you are there, what do you enjoy (dance, music, sports, art, games), and any budget?"
            return {**state, "tool_used": "none", "tool_output": {"found": True, "reply": question}, "card_type": "none", "trace": traces}
        out = plan_fest(size, interests, budget)
        traces.append(f"Tool Executed: plan_fest({size}, {interests}, {budget}) -> {len(out['results'])} event(s).")
        return {**state, "tool_used": "plan_fest()", "retrieval_source": "SQLite (events + schedules)", "tool_output": out, "card_type": "plan", "trace": traces}

    if intent == "event_info":
        rows = [r for r in search_events()["results"] if r["event_name"] in params["names"]]
        out = {"found": bool(rows), "results": rows, "asked": params.get("asked")}
        traces.append(f"Tool Executed: search_events() -> {len(rows)} named event(s).")
        return {**state, "tool_used": "search_events()", "retrieval_source": "SQLite (events)", "tool_output": out, "card_type": "event", "trace": traces}

    if intent == "emergency_help":
        out = get_emergency_contacts()
        traces.append(f"Tool Executed: get_emergency_contacts() -> {out['count']} verified contacts.")
        return {**state, "tool_used": "get_emergency_contacts()", "retrieval_source": "SQLite (help_contacts)", "tool_output": out, "card_type": "emergency", "trace": traces}

    if intent == "check_clashes":
        ev_a = params.get("event_a")
        ev_b = params.get("event_b")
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

    if intent == "plan_fest":
        cards = out.get("results", [])
        summary_lines.append(out.get("reply") or out["message"])

    elif intent == "smalltalk":
        summary_lines.append(out["reply"])

    elif intent == "emergency_help":
        cards = out["results"]
        summary_lines.append("Here are the coordinators and support contacts. Medical and security numbers are still awaiting confirmation.")

    elif intent == "check_clashes":
        cards = [x for x in [out.get("event_a"), out.get("event_b")] if x]
        a, b = cards
        sample = " (These are sample timings, not the official schedule.)" if a.get("is_sample_data") or b.get("is_sample_data") else ""
        if out["has_clash"]:
            summary_lines.append(f"Yes, {a['event_name']} and {b['event_name']} overlap on {a['festival_day']}.{sample}")
        else:
            summary_lines.append(f"No, the scheduled times of {a['event_name']} and {b['event_name']} do not overlap. Allow for travel between venues.{sample}")

    elif intent == "registration_info":
        cards = out.get("results") or [out["result"]]
        if len(cards) == 1:
            c = cards[0]
            summary_lines.append(f"{c['event_name']}: the fee is {c['fee']} ({c['team_size']}). Tap Register to continue on the official website.")
        else:
            summary_lines.append(f"I found {len(cards)} matching events. Pick yours and tap Register.")

    elif intent == "find_venue":
        cards = out["results"]
        names = list(dict.fromkeys(v["venue_name"] for v in cards))
        if len(names) == 1:
            summary_lines.append(f"The venue is {names[0]}.")
        else:
            summary_lines.append(f"I found {len(names)} venues: " + "; ".join(names) + ".")

    elif intent == "search_stalls":
        cards = out["results"]
        numbers = ", ".join(c["stall_number"].replace("Stall ", "") for c in cards[:15])
        more = f" and {len(cards) - 15} more" if len(cards) > 15 else ""
        summary_lines.append(f"{len(cards)} stall(s) match (sample data). Stall numbers: {numbers}{more}.")
        cards = cards[:8]

    elif intent == "get_event_schedule":
        cards = out["results"]
        note = " These are sample timings, not the official schedule." if any(c.get("is_sample_data") for c in cards) else ""
        summary_lines.append(f"I have timings for {len(cards)} event(s) matching your question.{note}")

    elif intent == "event_info":
        cards = out["results"]
        label = " / ".join(c["event_name"] for c in cards)
        if out["asked"] == "rules":
            summary_lines.append(f"Detailed rules and eligibility for {label} are not published in my data yet. Please check the event page or ask the arena coordinator.")
        else:
            summary_lines.append(f"Here are the details for {label}.")

    elif intent in {"search_events", "get_event_details"}:
        cards = [out["result"]] if intent == "get_event_details" else out["results"]
        kinds = list(dict.fromkeys(c["category"] for c in cards))
        label = f"{kinds[0]} " if len(kinds) == 1 else ""
        summary_lines.append(f"There are {len(cards)} {label}event(s). Tap Register on the one you like.")

    else:
        rag_hits = out.get("rag_results", [])
        if rag_hits:
            top = rag_hits[0]
            text = top["content"].split(" \u2014 ", 1)[-1]
            cards = [{"question": top["doc_type"], "answer": text, "source": top["source"], "last_updated": top["last_updated"]}]
        else:
            cards = out.get("sql_results", [])[:1]
        summary_lines.append(cards[0]["answer"])

    sources = list({c["source"] for c in cards if c.get("source")})

    grounded_text = "\n".join(summary_lines)

    llm = get_llm_provider()
    if intent == "search_faqs" and llm.is_configured and not state.get("simulate_llm_failure"):
        polished = llm.polish_grounded_answer(state["user_message"], grounded_text)
        if polished:
            grounded_text = polished
            traces.append("LLM Grounded Response: Groq synthesized FAQ/PDF rulebook response strictly from retrieved context.")
        else:
            traces.append("LLM Fallback: Groq unavailable -> Returned verified deterministic response.")
    else:
        traces.append("Deterministic Grounded Response: Delivered verified structured records directly (<20ms).")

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


def _is_planner_reply(history: list[dict[str, str]], message: str) -> bool:
    """True only when the visitor is answering the planner's question (group size, interests, budget)."""
    if len(history) < 2 or not history[-1].get("text", "").startswith("Happy to plan"):
        return False
    low = message.lower()
    size, interests, budget = parse_plan_request(re.sub(r"^\s*(\d{1,2})\s*[,;-]?\s*(?!\d)", r"\1 of us, ", low))
    if size is not None or budget is not None:
        return True
    words = low.split()
    asks_something = "?" in low or _has(low, ["event", "events", "show", "what", "which", "where", "when", "who", "how", "stall", "stalls"])
    return bool(interests) and len(words) <= 5 and not asks_something


def run_chroma_agent(user_message: str, simulate_llm_failure: bool = False, context_event: str | None = None,
                     history: list[dict[str, str]] | None = None) -> ChatResponse:
    t0 = time.perf_counter()
    history = history or []
    user_message = re.sub(r"\bcolou?rs\b", "COLOURS", user_message, flags=re.IGNORECASE)
    known = _get_confirmed_event_names()
    user_message = _apply_context(user_message, context_event, known)
    mentioned = _matched_events(user_message, known)
    next_context = mentioned[0] if len(mentioned) == 1 else context_event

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

    intent_by_rules, rule_params = _deterministic_intent_parser(user_message, known)
    # The planner conversation is deterministic: instant, and its totals always match the cards
    answering_planner = _is_planner_reply(history, user_message)
    skip_ai = (intent_by_rules in ("emergency_help", "plan_fest") or rule_params.get("kind") == "privacy"
               or answering_planner)
    if not simulate_llm_failure and not skip_ai:
        ai = run_brain(user_message, history)
        if ai:
            latency = round((time.perf_counter() - t0) * 1000, 2)
            tool = " + ".join(ai["tools"]) or "none"
            _log_query(user_message, "ai_agent", tool, "AI agent", "Answered", latency, 0)
            return ChatResponse(
                context_event=next_context, answer=ai["answer"], intent="ai_agent", tool_used=tool,
                retrieval_source="AI agent with verified tools", card_type=ai["card_type"], cards=ai["cards"],
                latency_ms=latency, trace=ai["trace"],
            )

    # Without AI: join a reply to the planner's question with the original request
    if answering_planner:
        reply = re.sub(r"^\s*(\d{1,2})\s*[,;-]?\s*(?!\d)", r"\1 of us, ", user_message)  # "4, sports" -> "4 of us, sports"
        earlier, i = [], len(history) - 1  # every earlier answer in this planning chat
        while i >= 1 and history[i].get("text", "").startswith("Happy to plan"):
            earlier.insert(0, history[i - 1].get("text", ""))
            i -= 2
        user_message = f"plan: {' '.join(earlier)} {reply}"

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
        return cached_copy.model_copy(update={"context_event": next_context})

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
        context_event=next_context,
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