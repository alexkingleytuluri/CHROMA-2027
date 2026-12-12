# CHROMA 2027 — Intelligent Digital Companion for COLOURS 2027

**CHROMA 2027** is a standalone, read-only Agentic AI prototype built for **COLOURS 2027** (January 7–9, 2027) at **Aditya University, Surampalem**. It answers student and visitor questions about festival events, schedules, multi-event clashes, campus venues, food/activity stalls, registration rules, and emergency contacts strictly from verified organizer records.

> **Prototype Notice:** Events, fees, venues and coordinators were typed from screenshots of the official website (8 Dec 2026). Schedules and stalls are sample data. This is a local demonstration, not a live deployment.

## Architecture & Governance Guardrails
* **Frontend (`frontend/`):** React 18, Vite, and Tailwind CSS interface with quick-reply chips, structured result cards, a permanent deterministic **Emergency & Help Desk** bar, and an AI-outage fallback toggle.
* **Backend (`backend/`):** FastAPI + LangGraph 3-node agent (`route_intent` -> `execute_tool` -> `validate_and_respond`) backed by SQLite (`chroma_colours2027.db`) and ChromaDB (`backend/chroma_data/`) for approved PDF rulebook & FAQ retrieval.
* **Provider-Independent LLM (`backend/app/llm_provider.py`):** Uses Groq (`openai/gpt-oss-120b`) when `GROQ_API_KEY` is configured, with automatic deterministic fallback if the key is absent, rate-limited, or unreachable.
* **Read-Only & Privacy Policy:** Never collects student PII, never submits registrations or payments, excludes `Pending` drafts, and retains the last valid SQLite dataset if a Google Sheets sync fails.

## Local Execution
1. **Backend:** `backend\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --app-dir backend` (`http://127.0.0.1:8000/docs`)
2. **Frontend:** `cd frontend && npm run dev` (`http://localhost:5173`)
3. **Tests:** `backend\.venv\Scripts\python.exe -m pytest backend\tests -v`

## Authenticated Faculty & Dean Diagnostics
Click **Faculty & Dean** in the header and unlock with the PIN you set as `FACULTY_DIAGNOSTICS_PIN` in `backend/.env` (diagnostics stay locked until you set one) to inspect live LangGraph execution traces, trigger Google Sheets 60s synchronization with cache invalidation, and review anonymous query analytics.
## Faculty Google Sheet (live updates)

1. Create the sheet from the current data: `cd backend`, then `.venv\Scripts\python.exe make_faculty_workbook.py` (needs `pip install openpyxl`). Upload the `.xlsx` to Google Drive and open it with Google Sheets.
2. Share it: faculty as **Editors**, and "Anyone with the link" as **Viewer** (the server reads it without a login, so keep personal data out of the sheet).
3. Copy the sheet ID (the long text between `/d/` and `/edit` in its address) into `backend/.env` as `GOOGLE_SHEET_ID=...`, then restart the backend.
4. The backend syncs about every 60 seconds. Only rows with Status `Confirmed` go live; `Pending` and deleted rows are hidden. A row with a mistake keeps its previous version, and the Faculty panel lists the problem. If Google is unreachable, the last good data stays live.
5. Faculty panel -> "Sync Google Sheet now" syncs immediately.

For production, replace the public-view link with a Google service account.
