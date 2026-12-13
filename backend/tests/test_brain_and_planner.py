from langchain_core.messages import AIMessage

from app.agent import run_chroma_agent
from app.brain import run_brain
from app.database import init_database
from app.planner import parse_plan_request, plan_fest

init_database()


class FakeModel:
    def __init__(self, *replies):
        self.replies = list(replies)

    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def call(name, args):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": "1"}])


def test_ai_uses_real_tool_results():
    res = run_brain("cool drinks", [], FakeModel(call("search_stalls", {"category": "Beverages"}), AIMessage(content="Here are drink stalls (sample).")))
    assert res["card_type"] == "stall" and res["cards"]


def test_invented_fee_is_rejected():
    assert run_brain("chess fee?", [], FakeModel(AIMessage(content="The fee is 950 rupees."))) is None


def test_ai_failure_falls_back():
    assert run_brain("hello", [], FakeModel(TimeoutError())) is None


def test_plan_respects_budget_and_has_no_overlaps():
    plan = plan_fest(4, ["dance", "games"], 1500)
    assert plan["found"] and plan["total"] <= 1500
    slots = [(p["event_date"], p["start_time"]) for p in plan["results"]]
    assert len(slots) == len(set(slots))


def test_parse_request():
    assert parse_plan_request("me and 3 friends like dance and games, budget 1500") == (4, ["dance", "games"], 1500)


def test_planning_conversation_without_ai():
    ask = "Me and my friends wanted to participate in an event"
    first = run_chroma_agent(ask)
    assert first.answer.startswith("Happy to plan")
    history = [{"role": "user", "text": ask}, {"role": "assistant", "text": first.answer}]
    second = run_chroma_agent("4 of us, dance and games, budget 1500", history=history)
    assert second.card_type == "plan" and second.cards


def test_cool_drinks_without_ai():
    assert run_chroma_agent("Cool drinks").card_type == "stall"


def test_event_name_from_nowhere_is_rejected():
    # The visitor and the tools never mentioned Chess, so the AI must not either
    assert run_brain("what is on January 8?", [], FakeModel(AIMessage(content="Chess and Kabaddi are on that day."))) is None


def test_event_name_asked_by_visitor_is_allowed():
    res = run_brain("tell me about chess", [], FakeModel(AIMessage(content="Chess is a solo event.")))
    assert res and "Chess" in res["answer"]


def test_model_only_gets_slim_data():
    from app.brain import _plain, _slim
    from app.tools import search_events

    out = search_events(category="Sports")
    slim = str(_slim(out))
    assert "Not published yet" not in slim and "updated_by" not in slim and "source" not in slim
    assert "Running" in slim  # the facts it needs are still there
    assert _plain("**Total** ₹2,700\n* one\n- two") == "Total ₹2,700\none\ntwo"


def test_planner_conversation_never_calls_the_ai(monkeypatch):
    import app.agent as agent

    def boom(*a, **k):
        raise AssertionError("AI must not be used for the planner conversation")

    monkeypatch.setattr(agent, "run_brain", boom)
    first = run_chroma_agent("Plan my fest")
    assert first.answer.startswith("Happy to plan")
    history = [{"role": "user", "text": "Plan my fest"}, {"role": "assistant", "text": first.answer}]
    second = run_chroma_agent("4, sports", history=history)
    assert second.card_type == "plan" and second.cards
    assert "three events" not in second.answer


def test_budget_ranges_and_wordings():
    assert parse_plan_request("group of 6 and budget is between 2500 to 3000") == (6, [], 3000)
    assert parse_plan_request("we are 3, dance, under 1200") == (3, ["dance"], 1200)
    assert parse_plan_request("4 of us, sports, budget of 1500")[2] == 1500


def test_planner_only_asks_for_what_is_missing_and_keeps_the_budget():
    def say(text, history):
        r = run_chroma_agent(text, history=history)
        return r, history + [{"role": "user", "text": text}, {"role": "assistant", "text": r.answer}]

    r, h = say("Plan my fest", [])
    r, h = say("group of 6 and budget is between 2500 to 3000", h)
    assert "Got it: 6 of you" in r.answer and "3000" in r.answer
    r, h = say("dance", h)
    assert r.card_type == "plan" and r.cards
    assert "within your ₹3000 budget" in r.answer
    total = int(r.answer.split("Estimated total: ₹")[1].split(".")[0])
    assert total <= 3000


def test_bare_size_and_interest_reply_is_a_plan_even_without_context():
    r = run_chroma_agent("4, games")
    assert r.intent == "plan_fest" and r.card_type == "plan"
    assert run_chroma_agent("2 sports events please").intent != "plan_fest"
