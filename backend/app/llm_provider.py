import json
from typing import Any, Optional
from app.config import settings

try:
    from langchain_groq import ChatGroq
    from langchain_core.messages import SystemMessage, HumanMessage
except ImportError:
    ChatGroq = None


class LLMProvider:
    """Provider-independent LLM interface so Groq can be swapped without rewriting app logic."""

    def __init__(self, api_key: str = "", model_name: str = "llama-3.3-70b-versatile"):
        self.api_key = (api_key or "").strip()
        self.model_name = model_name
        self._client = None
        if self.api_key and self.api_key != "your_groq_api_key_here" and ChatGroq is not None:
            self._client = ChatGroq(
                api_key=self.api_key,
                model=self.model_name,
                temperature=0.0,
                timeout=8.0,
                max_retries=1,
            )

    @property
    def is_configured(self) -> bool:
        return self._client is not None

    def extract_intent_json(self, user_message: str, known_events: list[str]) -> Optional[dict[str, Any]]:
        """Asks the LLM to classify intent and extract tool arguments into strict JSON."""
        if not self.is_configured:
            return None

        system_prompt = (
            "You are an intent-classification router for CHROMA 2027 (COLOURS 2027 at Aditya University). "
            "Classify the user's question into ONE of these exact intents: "
            "emergency_help, check_clashes, registration_info, find_venue, search_stalls, get_event_schedule, get_event_details, search_events, search_faqs. "
            f"Known confirmed event names: {known_events}. "
            "Respond ONLY with valid JSON containing keys: "
            '{"intent": "<intent>", "query": "<search term or null>", "category": "<Culturals|Sports|Creo|Fete|Food|Beverages|Entertainment or null>", '
            '"festival_date": "<date or day or null>", "event_a": "<first event or null>", "event_b": "<second event or null>"}.'
        )
        try:
            resp = self._client.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_message),
            ])
            raw = resp.content.strip()
            if raw.startswith("`"):
                raw = raw.strip("").replace("json", "", 1).strip()
            return json.loads(raw)
        except Exception:
            return None

    def polish_grounded_answer(self, user_message: str, verified_facts: str) -> Optional[str]:
        """Generates a clear natural-language explanation strictly bounded by retrieved facts."""
        if not self.is_configured:
            return None

        system_prompt = (
            "You are CHROMA 2027, the read-only digital companion for COLOURS 2027 at Aditya University. "
            "Summarize the VERIFIED FACTS below clearly and concisely for a student or visitor. "
            "NON-NEGOTIABLE RULES:\n"
            "1. Use ONLY the facts provided below. Never invent dates, times, venues, fees, stall numbers, contacts, or URLs.\n"
            "2. Preserve '[SAMPLE DEMO DATA]' tags and official URLs exactly.\n"
            "3. Never claim you can submit registrations or process payments."
        )
        try:
            resp = self._client.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"Visitor Question: {user_message}\n\nVERIFIED FACTS:\n{verified_facts}"),
            ])
            return resp.content.strip()
        except Exception:
            return None


def get_llm_provider() -> LLMProvider:
    return LLMProvider(api_key=settings.groq_api_key)
