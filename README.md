# AI/ML Intern Assignment: Voice AI Repair Agent

A multi-agent Voice AI system built with **LangGraph**, **LangChain**, **RAG**, **LangSmith**, **PostgreSQL**, and **MongoDB** for a home appliance repair service (10 visits booked for tomorrow, 3 technicians, 4 waiting-list customers).

---

## Architecture Overview

1. **Calling Agent (`src/agents/calling_agent.py`)**:
   - Prompts: *"Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."*
   - Handles `1` (confirm), `2` (cancel), `3` (reschedule), `no_answer`, `wrong_key` (e.g., `7`), and `do_not_call`, persisting every response to PostgreSQL (`call_responses`).
2. **Detail Agent (`src/agents/detail_agent.py`)**:
   - Follows up with confirmed/rescheduled customers in **Hindi, Hinglish, or English**.
   - Uses LangChain `with_structured_output(ExtractedDetails)` to extract `appliance_problem`, `address_landmark`, `preferred_time_slot`, `language`, `urgency`, and `intent_override` into structured JSON, plus safety/DNC/ambiguity guardrails.
3. **RAG Pipeline (`src/rag/faq_rag.py`)**:
   - Retrieves from `data/faq_pricelist.md` using LangChain `InMemoryVectorStore` + Gemini embeddings (with deterministic TF cosine fallback).
   - If the answer is not in the FAQ/price list (e.g., *"How much will the repair cost?"* for an uninspected fault), explicitly states it does not know and routes to a human.
4. **Decision Agent (`src/agents/decision_agent.py`)**:
   - Builds tomorrow's technician schedule in PostgreSQL (`final_schedule`).
   - Promotes waiting-list customers into freed slots, routes urgent/unclear/full-slot/out-of-scope cases to `human_handoff_node`, and records a **one-line reason** for every decision.

---

## Why PostgreSQL vs. MongoDB?

| Database | Data Stored | Why It Belongs Here |
|---|---|---|
| **PostgreSQL** | `customers`, `technicians`, `visits`, `waiting_list`, `call_responses`, `final_schedule` | Scheduling, customer opt-out (`do_not_call`), and waitlist promotion require **ACID transactions**, foreign-key integrity, and strict relational constraints. Crucially, `CONSTRAINT uq_technician_date_slot UNIQUE (technician_id, visit_date, time_slot)` guarantees **the same technician slot can never be booked twice**, even under concurrent calls. |
| **MongoDB** | `call_transcripts`, `extracted_details`, `agent_decision_logs` | Voice transcripts (variable turn lengths in Hindi/English), evolving extracted JSON payloads, and nested agent decision audit logs are **semi-structured documents** that benefit from schema flexibility and fast document queries (e.g., finding all `human_handoff` cases). |

> **Zero-Setup Fallback**: If local PostgreSQL or MongoDB is not running, the repositories automatically fall back to an embedded SQLite mirror (with the exact same `UNIQUE` constraint and SQL queries) and a local JSON document store (`outputs/`), so every script and test runs out of the box. To use real PostgreSQL & MongoDB, run `docker compose up -d`.

---

## Quick Setup

```powershell
# 1. Create & activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
Copy-Item .env.example .env
# Add your GEMINI_API_KEY and (optional) LANGCHAIN_API_KEY in .env

# 4. (Optional) Start real PostgreSQL & MongoDB via Docker
docker compose up -d
```

---

## Running Everything

### 1. Run All 8 Required Test Cases
```powershell
python -m src.sim.run_test_cases
```
Generates `outputs/test_cases_report.md` and `outputs/test_cases_report.json`.

### 2. Run Full 10-Visit + 4-Waitlist Tomorrow Simulation
```powershell
python -m src.sim.run_batch_day
```
Prints tomorrow's schedule by technician and MongoDB `human_handoff` query results, saving `outputs/full_day_summary.json`.

### 3. Interactive CLI or Web Simulator
```powershell
# Interactive CLI
python -m src.sim.interactive_cli

# FastAPI Web UI (http://localhost:8000)
uvicorn src.api.app:app --reload
```

### 4. Run Automated Pytest Suite
```powershell
pytest -v
```

---

## Deliverables Checklist

- **Flow Diagram**: [`docs/FLOW_DIAGRAM.md`](docs/FLOW_DIAGRAM.md)
- **One-Page Integration Design (No Code)**: [`docs/INTEGRATION_DESIGN.md`](docs/INTEGRATION_DESIGN.md)
- **PostgreSQL Schema & Demo Query**: [`db/postgres/schema.sql`](db/postgres/schema.sql), [`db/postgres/queries.sql`](db/postgres/queries.sql)
- **MongoDB Demo Queries**: [`db/mongo/queries.js`](db/mongo/queries.js)
- **10 Bilingual JSONL Fine-Tuning Samples**: [`data/finetune_samples.jsonl`](data/finetune_samples.jsonl)
- **LangSmith Traces (Public Links):**
  - Successful Trace: https://aws.smith.langchain.com/public/1878d869-141b-480e-9bee-8a3fa2dfb6b1/r
  - Failed Trace: https://aws.smith.langchain.com/public/9b9fec9a-66af-4fb4-bc0b-04287357f5b9/r
  - Setup & Reproduction Guide: [`docs/LANGSMITH_TRACES.md`](docs/LANGSMITH_TRACES.md)
- **3-Minute Demo Script**: [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md)
