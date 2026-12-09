# CHROMA 2027 — Intelligent Digital Companion for COLOURS 2027

**CHROMA 2027** is a standalone, read-only Agentic AI prototype built for **COLOURS 2027** (January 7–9, 2027) at **Aditya University, Surampalem**. It answers student and visitor questions about festival events, schedules, multi-event clashes, campus venues, food/activity stalls, registration rules, and emergency contacts strictly from verified organizer records.

> **Prototype Notice:** Events, fees, venues and coordinators were typed from screenshots of the official website (8 Dec 2026). Schedules and stalls are sample data. This is a local demonstration, not a live deployment.

## Architecture & Governance Guardrails
* **Frontend (`frontend/`):** React 18, Vite, and Tailwind CSS interface with quick-reply chips, structured result cards, a permanent deterministic **Emergency & Help Desk** bar, and an AI-outage fallback toggle.
* **Backend (`backend/`):** FastAPI + LangGraph 3-node agent (`route_intent` -> `execute_tool` -> `validate_and_respond`) backed by SQLite (`chroma_colours2027.db`) and ChromaDB (`backend/chroma_data/`) for approved PDF rulebook & FAQ retrieval.
* **Provider-Independent LLM (`backend/app/llm_provider.py`):** Uses Groq (`llama-3.3-70b-versatile`) when `GROQ_API_KEY` is configured, with automatic deterministic fallback if the key is absent, rate-limited, or unreachable.
* **Read-Only & Privacy Policy:** Never collects student PII, never submits registrations or payments, excludes `Pending` drafts, and retains the last valid SQLite dataset if a Google Sheets sync fails.

## Local Execution
1. **Backend:** `backend\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --app-dir backend` (`http://127.0.0.1:8000/docs`)
2. **Frontend:** `cd frontend && npm run dev` (`http://localhost:5173`)
3. **Tests:** `backend\.venv\Scripts\python.exe -m pytest backend\tests -v`

## Authenticated Faculty & Dean Diagnostics
Click **Faculty & Dean** in the header and unlock with the PIN you set as `FACULTY_DIAGNOSTICS_PIN` in `backend/.env` (diagnostics stay locked until you set one) to inspect live LangGraph execution traces, trigger Google Sheets 60s synchronization with cache invalidation, and review anonymous query analytics.