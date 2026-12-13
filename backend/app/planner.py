"""Plan My Fest: picks events that suit a group's interests and budget without time overlaps."""
import re
from typing import Any, Optional

from app.tools import get_event_schedule, search_events

INTERESTS = {
    "dance": ["dance"],
    "music": ["singing", "instrumental"],
    "drama": ["skit", "charades"],
    "sports": ["running", "relay", "jumping", "football", "volleyball", "basketball", "kabaddi", "kho-kho", "throwball", "tennis", "badminton", "tennikoit"],
    "games": ["treasure", "charades", "chess", "kabaddi", "volleyball"],
    "art": ["painting", "rangoli", "mehandi"],
    "photography": ["photography", "movie"],
    "fashion": ["fashion"],
    "literature": ["sahityam"],
}


def team_limits(team_size: str) -> tuple[int, int]:
    numbers = [int(n) for n in re.findall(r"\d+", team_size)]
    return (numbers[0], numbers[-1]) if numbers else (1, 1)


def plan_fest(group_size: int, interests: list[str], budget: Optional[int] = None) -> dict[str, Any]:
    group_size = max(1, min(int(group_size), 50))
    wanted = [i for i in (x.lower().strip() for x in interests) if i in INTERESTS] or list(INTERESTS)
    events = {e["event_name"]: e for e in search_events()["results"]}
    slots = {s["event_name"]: s for s in get_event_schedule()["results"]}

    queues = []
    for interest in wanted:
        options = []
        for name, event in events.items():
            low, high = team_limits(event["team_size"])
            solo = event["team_size"].lower().startswith("solo")
            if name not in slots or not any(k in name.lower() for k in INTERESTS[interest]):
                continue
            if "women" in name.lower() or (not solo and group_size < low):
                continue
            fee = max(int(n) for n in re.findall(r"₹\s*(\d+)", event["registration_fee"]) or [0])
            entrants = group_size if solo else min(group_size, high)
            # Team events come first for a group, since friends can play together
            options.append((solo and group_size > 1, fee * entrants if solo else fee, name, entrants))
        queues.append(sorted(options))

    picked, total = [], 0
    while any(queues) and len(picked) < 4:
        for queue in queues:
            while queue and len(picked) < 4:
                _, cost, name, entrants = queue.pop(0)
                slot = slots[name]
                clash = any(p["event_date"] == slot["event_date"] and slot["start_time"] < p["end_time"] and p["start_time"] < slot["end_time"] for p in picked)
                if clash or any(p["event_name"] == name for p in picked) or (budget and total + cost > budget):
                    continue
                total += cost
                picked.append({**slot, "estimated_cost": cost, "entrants": entrants, "team_size": events[name]["team_size"]})
                break
    picked.sort(key=lambda p: (p["event_date"], p["start_time"]))

    if picked:
        limit = f" within your ₹{budget} budget" if budget else ""
        message = (f"Here is a plan for {group_size} with no time overlaps{limit}. Estimated total: ₹{total}. "
                   "Timings are samples, and fees assume solo fees are per person and team fees per team.")
        if any(p["entrants"] < group_size for p in picked):
            message += " Some team events take fewer people than your group, so the others can join another event."
    else:
        message = "I couldn't fit any event to that group, interest and budget. Try a higher budget or another interest."
    return {"found": bool(picked), "results": picked, "total": total, "message": message}


def parse_plan_request(text: str) -> tuple[Optional[int], list[str], Optional[int]]:
    low = text.lower()
    size = None
    if m := re.search(r"\b(?:me and|i and|with) (\d{1,2}) (?:of my )?friends", low):
        size = int(m.group(1)) + 1
    elif m := re.search(r"\b(\d{1,2}) (?:of us|friends|people|members|students)|\b(?:we are|we're|group of|team of) (\d{1,2})\b", low):
        size = int(m.group(1) or m.group(2))
    elif m := re.match(r"^\s*(\d{1,2})\s*,", low):  # a bare reply such as "4, games"
        size = int(m.group(1))
    elif re.search(r"\b(just me|only me|alone|solo|myself)\b", low):
        size = 1
    interests = [name for name, keys in INTERESTS.items() if re.search(rf"\b{name}\b", low) or any(re.search(rf"\b{k}\b", low) for k in keys)]
    interests += [alias for word, alias in {"sport": "sports", "singing": "music", "game": "games", "arts": "art"}.items()
                  if re.search(rf"\b{word}\b", low) and alias not in interests]
    budget = None
    spend_words = re.search(r"\bbudget\b|\bbetween\b|\bunder\b|\bwithin\b|₹|\brs\b|\brupees\b|\binr\b", low)
    if span := re.search(r"(\d{3,5})\s*(?:to|and|-|–)\s*(\d{3,5})", low):
        if spend_words:
            budget = max(int(span.group(1)), int(span.group(2)))  # "between 2500 to 3000" -> up to 3000
    if budget is None:
        money = re.search(
            r"(?:₹|\brs\.?|\binr|\bbudget(?:\s*(?:of|is|around|about|up to|upto|under|within|max|maximum|only))*|\b(?:under|within|upto|up to))\s*(?:₹|rs\.?)?\s*(\d{3,5})"
            r"|\b(\d{3,5})\s*(?:rupees|rs\b|budget)", low)
        budget = int(money.group(1) or money.group(2)) if money else None
    return size, interests, budget
