# Integration Design (One-Page Architecture)

> **Scope:** Plug-in architecture connecting the Voice AI Agent to an existing Home Appliance Repair Booking Platform (no code).

```mermaid
flowchart LR
    subgraph Platform["Existing Booking Platform"]
        BP_API["Booking Core API"]
        BP_DB[("Existing Bookings")]
        WAIT_Q["Waiting List Queue"]
        OPS["Human Ops Dashboard"]
    end

    subgraph Telephony["Telephony Gateway (Twilio / Exotel)"]
        DIAL["Outbound Dialer + TTS/STT"]
        WH_IN["DTMF & Audio Webhooks"]
    end

    subgraph VoiceAI["Voice AI Orchestrator (LangGraph + FastAPI)"]
        ORCH["Calling -> Detail -> RAG -> Decision"]
        DLQ["Retry & Dead-Letter Queue"]
    end

    subgraph Storage["Dual-Database Layer"]
        PG[("PostgreSQL<br/>customers, visits, technicians,<br/>waiting_list, call_responses, final_schedule")]
        MG[("MongoDB<br/>call_transcripts, extracted_details,<br/>agent_decision_logs")]
    end

    BP_API -->|"1. GET /api/v1/visits?date=tomorrow"| ORCH
    ORCH -->|"2. POST /calls/outbound"| DIAL
    DIAL -->|"3. POST /webhooks/voice/gather & status"| WH_IN
    WH_IN --> ORCH
    ORCH <-->|"4. Read/Write transactional state + UNIQUE slot lock"| PG
    ORCH -->|"5. Append transcripts, JSON, logs"| MG
    ORCH -->|"6. POST /webhooks/booking-updated (confirm/cancel/waitlist)"| BP_API
    ORCH -->|"7. POST /api/v1/escalations (urgent/unclear/RAG miss)"| OPS
    WH_IN -.->|"Timeout / 5xx"| DLQ
    DLQ -.->|"Backoff retry -> Human fallback"| OPS
```

## 1. APIs
- **Booking Platform -> Voice AI**: `GET /api/v1/visits?date=tomorrow&status=pending_confirmation` fetches tomorrow's 10 visits, 3 technicians, and 4 waiting-list entries.
- **Voice AI -> Booking Platform**:
  - `POST /api/v1/schedule/commit` — atomically commits confirmed/rescheduled/waitlist-promoted slots.
  - `POST /api/v1/customers/{id}/dnc` — immediately sets `do_not_call = true` across all future campaigns.
  - `POST /api/v1/escalations` — creates a priority human-handoff ticket with transcript, extracted JSON, and one-line reason.

## 2. Webhooks
- **Telephony -> Voice AI**:
  - `POST /webhooks/voice/status` — receives `answered`, `no-answer`, `busy`, `failed` events; triggers `no_answer` persistence.
  - `POST /webhooks/voice/gather` — receives DTMF digits (`1`, `2`, `3`, `7`) and speech-to-text transcripts (Hindi/English).
- **Voice AI -> Booking Platform**:
  - `POST /webhooks/platform/slot-freed` — notifies platform when a cancellation frees a slot and triggers waiting-list promotion.

## 3. Database Tables
- **PostgreSQL (ACID / Relational)**: `customers` (`do_not_call`), `technicians`, `visits`, `waiting_list`, `call_responses`, `final_schedule` with `UNIQUE (technician_id, visit_date, time_slot)` to **guarantee zero double-booking**.
- **MongoDB (Flexible Document Store)**: `call_transcripts`, `extracted_details`, `agent_decision_logs` for schema-evolving bilingual transcripts, raw extracted JSON, and audit logs.

## 4. Failure Handling
- **Webhook Idempotency**: Every telephony webhook carries `CallSid + EventId`; duplicate deliveries are ignored via an idempotency key.
- **Telephony & LLM Retries**: Exponential backoff (3 attempts: 2s, 4s, 8s) on transient 5xx/timeouts; if LLM extraction fails, deterministic safety/DNC guardrails still run and route ambiguous cases to a human.
- **No-Answer & Wrong-Key**: Persisted in `call_responses`; `no_answer` is queued for 1 automated retry after 30 minutes before human follow-up.
- **Dead-Letter Queue (DLQ)**: Unprocessable events land in DLQ and alert Ops so no customer visit is silently dropped.
