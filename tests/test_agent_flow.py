"""Pytest suite verifying all 8 test cases, double-booking prevention, RAG handoff, and DB queries."""

from __future__ import annotations

import json
from pathlib import Path

from src.config import PROJECT_ROOT
from src.db.postgres_repo import PostgresRepo
from src.rag.faq_rag import FAQRAGService
from src.sim.run_test_cases import run_all_test_cases


def test_all_eight_cases_pass() -> None:
    results = run_all_test_cases()
    assert len(results) == 8
    for r in results:
        assert r["passed"], f"Case {r['case_id']} ({r['name']}) failed: {r['decision']}"


def test_prevent_double_booking_same_technician_slot() -> None:
    pg = PostgresRepo(
        force_sqlite=True,
        sqlite_path=PROJECT_ROOT / "outputs" / "test_cases_isolated.db",
    )
    pg.init_and_seed(reset=True)
    first = pg.book_final_slot(
        visit_date="2026-12-29",
        time_slot="09:00-11:00",
        technician_id="TECH-01",
        customer_id="CUST-01",
        source="booked",
        decision_reason="Initial booking",
        visit_id="VIS-101",
    )
    second = pg.book_final_slot(
        visit_date="2026-12-29",
        time_slot="09:00-11:00",
        technician_id="TECH-01",
        customer_id="CUST-02",
        source="booked",
        decision_reason="Duplicate attempt",
        visit_id="VIS-102",
    )
    duplicate_visit = pg.book_final_slot(
        visit_date="2026-12-29",
        time_slot="09:00-11:00",
        technician_id="TECH-02",
        customer_id="CUST-01",
        source="booked",
        decision_reason="Duplicate same visit_id",
        visit_id="VIS-101",
    )
    pg.close()
    assert first is True
    assert second is False
    assert duplicate_visit is False


def test_rag_unknown_cost_hands_off_to_human() -> None:
    rag = FAQRAGService()
    res = rag.answer_question("How much will the repair cost for my compressor?")
    assert res.answered is False
    assert res.needs_human_handoff is True


def test_finetune_jsonl_has_10_valid_samples() -> None:
    jsonl_path = PROJECT_ROOT / "data" / "finetune_samples.jsonl"
    lines = [ln.strip() for ln in jsonl_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 10
    for ln in lines:
        obj = json.loads(ln)
        assert "messages" in obj and len(obj["messages"]) == 3
        assistant_json = json.loads(obj["messages"][2]["content"])
        assert "language" in assistant_json and "urgency" in assistant_json
