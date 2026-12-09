from typing import Any, Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=500, description="Visitor question about COLOURS 2027")
    context_event: Optional[str] = Field(default=None, max_length=100, description="Event discussed last, for follow-up questions")
    history: list[dict[str, str]] = Field(default_factory=list, max_length=12, description="Recent turns")
    simulate_llm_failure: bool = Field(default=False, description="Demo toggle to test AI outage static fallback")


class ChatResponse(BaseModel):
    context_event: Optional[str] = None
    answer: str
    intent: str
    tool_used: str
    retrieval_source: str
    card_type: str
    cards: list[dict[str, Any]] = []
    sources: list[str] = []
    is_verified_answer: bool = True
    is_fallback: bool = False
    latency_ms: float = 0.0
    trace: list[str] = []
