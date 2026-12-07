# CHROMA 2027 — Intelligent Digital Companion for COLOURS 2027

A read-only, grounded Agentic AI festival assistant proposed for **COLOURS 2027** (January 7–9, 2027) at **Aditya University, Surampalem, Andhra Pradesh**.

## Core Principles
- **Read-Only Assistant:** Provides verified event, schedule, venue, stall, and registration guidance without submitting registrations or handling payments.
- **Privacy-First:** Collects zero student personal information (PII).
- **Faculty-Controlled Data:** Organizers manage approved information via Google Sheets (Confirmed vs. Pending).
- **Anti-Hallucination & Resilience:** Grounded in SQLite + ChromaDB RAG with static fallback cards if the AI provider is unavailable.

## Tech Stack
- **Frontend:** React, Vite, Tailwind CSS
- **Backend:** Python 3.12, FastAPI, LangGraph
- **Data & RAG:** SQLite, ChromaDB, Google Sheets API
