# 3-Minute Demo Video Script

- **0:00 – 0:30 | Problem & Architecture**:
  - Introduce the QuickFix Home Appliance Repair scenario: 10 booked visits for tomorrow, 3 technicians, 4 waiting-list customers.
  - Show `docs/FLOW_DIAGRAM.md`: LangGraph connecting Calling Agent -> Detail Agent -> RAG -> Decision Agent -> Human Handoff.
- **0:30 – 1:30 | Live 8 Test Cases & Bilingual Extraction**:
  - Run `python -m src.sim.run_test_cases` in terminal (or click **Run All 8 Test Cases** in the FastAPI Web UI at `http://localhost:8000`).
  - Highlight Case 3 (presses 1, then *"Actually, I will not be home"* -> cancels & promotes waitlist), Case 5 (full slot check), Case 6 (*"burning smell"* -> urgent human handoff), Case 7 (RAG says it does not know repair cost & hands off), and Case 8 (*"Do not call me again"* -> DNC flag).
- **1:30 – 2:15 | Databases (PostgreSQL & MongoDB) + Full Day Run**:
  - Run `python -m src.sim.run_batch_day`.
  - Show `db/postgres/schema.sql` (`UNIQUE(technician_id, visit_date, time_slot)` preventing double-booking) and the SQL query listing tomorrow's schedule by technician.
  - Show MongoDB sample document and query finding `human_handoff` cases.
- **2:15 – 3:00 | LangSmith Traces, JSONL & Integration Design**:
  - Show the 10 bilingual JSONL examples in `data/finetune_samples.jsonl`.
  - Show the 1-page Integration Design (`docs/INTEGRATION_DESIGN.md`) and the 2 LangSmith traces (1 successful, 1 failed).
