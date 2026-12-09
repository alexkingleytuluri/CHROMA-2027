"""The AI brain: the model chooses tools and words the reply. Facts always come from the tools."""
import json
import re
from typing import Any, Optional

from app.config import settings
from app.planner import plan_fest
from app.rag import search_rag_documents
from app.tools import (check_event_clashes, find_venue, get_event_schedule, get_registration_info,
                       search_events, search_stalls)


def _faqs(query: str) -> dict[str, Any]:
    res = search_rag_documents(query)
    return {"found": res["found"], "results": [{"answer": r["content"], "source": r["source"]} for r in res["results"]]}


def _spec(name: str, description: str, required: list[str], **props: Any) -> dict[str, Any]:
    return {"type": "function", "function": {"name": name, "description": description,
            "parameters": {"type": "object", "properties": props, "required": required}}}


TEXT = {"type": "string"}
TOOL_SPECS = [
    _spec("search_events", "List events with fees, team size and venue.", [], category={"type": "string", "enum": ["Culturals", "Sports", "Creo"]}, query=TEXT),
    _spec("get_event_schedule", "Timings by event name or date (2027-01-07 to 09).", [], event_name=TEXT, festival_date=TEXT),
    _spec("check_event_clashes", "Check whether two events overlap.", ["event_a", "event_b"], event_a=TEXT, event_b=TEXT),
    _spec("find_venue", "Venue of an event.", ["query"], query=TEXT),
    _spec("search_stalls", "Find stalls by item (biryani, ice cream, juice), stall number, or category Food, Beverages, Entertainment, Bazaar.", [], query=TEXT, category=TEXT),
    _spec("get_registration_info", "Fee and registration details of an event.", ["event_name"], event_name=TEXT),
    _spec("search_faqs", "General festival questions.", ["query"], query=TEXT),
    _spec("plan_fest", "Build a clash-free event plan. Call only once you know the group size and interests.", ["group_size", "interests"],
          group_size={"type": "integer"}, interests={"type": "array", "items": TEXT}, budget={"type": "integer"}),
]
TOOLS = {  # name: (function, card type)
    "search_events": (search_events, "event"), "get_event_schedule": (get_event_schedule, "schedule"),
    "check_event_clashes": (check_event_clashes, "clash"), "find_venue": (find_venue, "venue"),
    "search_stalls": (search_stalls, "stall"), "get_registration_info": (get_registration_info, "registration"),
    "search_faqs": (_faqs, "faq"), "plan_fest": (plan_fest, "plan"),
}

SYSTEM = """You are CHROMA, the friendly read-only guide to COLOURS 2027 at Aditya University, January 7-9, 2027.
- Get every fact from a tool. Never invent events, times, fees, venues, rules, prizes or phone numbers.
- If the tools have no answer, say it is not available yet and suggest the arena coordinator.
- If someone wants to participate but you don't know the group size or interests, ask in one short question.
- Cards with details appear under your reply, so answer in one or two short sentences without lists or tables.
- Schedules and stalls are sample data; say so when you mention them.
- You cannot register anyone or take payments. They use the Register button.
- Understand typos, casual wording and Telugu-English mixing, and reply in simple English."""


def _cards(name: str, out: dict[str, Any]) -> list[dict[str, Any]]:
    if name == "check_event_clashes":
        return [c for c in (out.get("event_a"), out.get("event_b")) if c]
    if name == "search_faqs":
        return []
    return out.get("results", [])[:8 if name == "search_stalls" else 40]


def _numbers(text: str) -> set[str]:
    return set(re.findall(r"\d{3,}|\d{1,2}:\d{2}", text.replace(",", "")))


def _build_model():
    key = settings.groq_api_key.strip()
    if not key or key == "your_groq_api_key_here":
        return None
    from langchain_groq import ChatGroq
    return ChatGroq(api_key=key, model=settings.groq_model, temperature=0.0, timeout=15.0, max_retries=1)


def run_brain(message: str, history: list[dict[str, str]], model: Any = None) -> Optional[dict[str, Any]]:
    """Returns a reply, or None so the caller falls back to the rule-based agent."""
    model = model or _build_model()
    if model is None:
        return None
    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

    messages: list[Any] = [SystemMessage(content=SYSTEM)]
    for turn in history[-6:]:
        kind = HumanMessage if turn.get("role") == "user" else AIMessage
        messages.append(kind(content=turn.get("text", "")[:500]))
    messages.append(HumanMessage(content=message))

    seen = " ".join([SYSTEM, message] + [t.get("text", "") for t in history])
    used, card_type, cards, trace = [], "none", [], []
    try:
        bound = model.bind_tools(TOOL_SPECS)
        for _ in range(4):
            reply = bound.invoke(messages)
            messages.append(reply)
            if not reply.tool_calls:
                break
            for call in reply.tool_calls:
                function, kind = TOOLS[call["name"]]
                out = function(**{k: v for k, v in call["args"].items() if v is not None})
                found = _cards(call["name"], out)
                if found:
                    cards, card_type = found, kind
                used.append(call["name"])
                trace.append(f"AI chose tool: {call['name']}({call['args']})")
                data = json.dumps(out, ensure_ascii=False, default=str)[:9000]
                seen += " " + data
                messages.append(ToolMessage(content=data, tool_call_id=call["id"]))
        answer = str(reply.content).strip()
    except Exception as exc:  # rate limit, timeout, bad key or bad tool arguments
        print(f"AI brain unavailable, using rules instead: {type(exc).__name__}: {exc}")
        return None

    # Guardrail: reject numbers (fees, rooms, phones, times) that no tool returned
    unsupported = _numbers(answer) - _numbers(seen)
    if not answer or unsupported:
        print(f"AI reply rejected, using rules instead: {unsupported or 'empty reply'}")
        return None
    return {"answer": answer, "cards": cards, "card_type": card_type, "tools": used,
            "trace": trace + [f"AI model {settings.groq_model} wrote the reply."]}
