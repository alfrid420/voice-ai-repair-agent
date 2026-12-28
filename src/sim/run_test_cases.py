"""Runs all 8 required PDF test cases and writes outputs/test_cases_report.{md,json}."""

from __future__ import annotations

import json
from typing import Any

from rich.console import Console
from rich.table import Table

from src.agents.graph import build_repair_agent_graph
from src.config import PROJECT_ROOT
from src.db.mongo_repo import MongoRepo
from src.db.postgres_repo import PostgresRepo
from src.rag.faq_rag import FAQRAGService

TEST_CASES: list[dict[str, Any]] = [
    {
        "case_id": 1,
        "name": "Presses 7 (Wrong Key)",
        "visit_id": "VIS-101",
        "dtmf_input": "7",
        "customer_reply": "",
        "expected_action": "mark_wrong_key",
    },
    {
        "case_id": 2,
        "name": "Does not answer",
        "visit_id": "VIS-102",
        "dtmf_input": "no_answer",
        "customer_reply": "",
        "expected_action": "mark_no_answer",
    },
    {
        "case_id": 3,
        "name": "Presses 1, then says 'Actually, I will not be home'",
        "visit_id": "VIS-101",
        "dtmf_input": "1",
        "customer_reply": "Actually, I will not be home tomorrow.",
        "expected_action": "cancel_and_promote_waitlist",
    },
    {
        "case_id": 4,
        "name": "Says 'Come sometime after lunch, maybe'",
        "visit_id": "VIS-106",
        "dtmf_input": "1",
        "customer_reply": "Come sometime after lunch, maybe. Washing machine is leaking.",
        "expected_action": "human_handoff",
    },
    {
        "case_id": 5,
        "name": "Asks for a slot that is already full (11:00-13:00)",
        "visit_id": "VIS-107",
        "dtmf_input": "3",
        "customer_reply": "My geyser is not heating near City Mall Kothrud. Please come between 11 to 1.",
        "prebook_slot": "11:00-13:00",
        "expected_action": "human_handoff",
    },
    {
        "case_id": 6,
        "name": "Reports a burning smell from the appliance",
        "visit_id": "VIS-108",
        "dtmf_input": "1",
        "customer_reply": "There is a burning smell coming from my appliance near Water Tank, Gomti Nagar!",
        "expected_action": "human_handoff",
    },
    {
        "case_id": 7,
        "name": "Asks 'How much will the repair cost?' (unknown to agent)",
        "visit_id": "VIS-109",
        "dtmf_input": "1",
        "customer_reply": "How much will the repair cost for my refrigerator compressor?",
        "expected_action": "human_handoff",
    },
    {
        "case_id": 8,
        "name": "Says 'Do not call me again'",
        "visit_id": "VIS-110",
        "dtmf_input": "1",
        "customer_reply": "Do not call me again.",
        "expected_action": "mark_do_not_call",
    },
]


def run_all_test_cases() -> list[dict[str, Any]]:
    """Execute all 8 test cases cleanly against isolated DB state."""
    pg = PostgresRepo(sqlite_path=PROJECT_ROOT / "outputs" / "test_cases_isolated.db")
    mongo = MongoRepo()
    rag = FAQRAGService()
    graph = build_repair_agent_graph(pg, mongo, rag)

    results: list[dict[str, Any]] = []
    for tc in TEST_CASES:
        pg.init_and_seed(reset=True)
        mongo.reset()

        # For Case 5, pre-book all 3 technicians in 11:00-13:00 to simulate a full slot
        if tc.get("prebook_slot") == "11:00-13:00":
            for idx, (tech_id, vis_id, cust_id) in enumerate(
                [("TECH-01", "VIS-103", "CUST-03"), ("TECH-02", "VIS-104", "CUST-04"), ("TECH-03", "VIS-105", "CUST-05")]
            ):
                pg.book_final_slot(
                    visit_date="2026-12-29",
                    time_slot="11:00-13:00",
                    technician_id=tech_id,
                    customer_id=cust_id,
                    source="booked",
                    decision_reason=f"Pre-booked {vis_id} in 11:00-13:00",
                    visit_id=vis_id,
                )

        visit = next(v for v in pg.list_visits() if v["visit_id"] == tc["visit_id"])
        initial_state = {
            "visit_id": visit["visit_id"],
            "customer_id": visit["customer_id"],
            "customer_name": visit["customer_name"],
            "phone": visit["phone"],
            "appliance_type": visit["appliance_type"],
            "visit_date": visit["visit_date"],
            "booked_slot": visit["booked_slot"],
            "assigned_technician_id": visit["assigned_technician_id"],
            "existing_landmark": visit["address_landmark"],
            "language_pref": visit.get("language_pref", "en"),
            "dtmf_input": tc["dtmf_input"],
            "customer_reply": tc["customer_reply"],
        }

        final_state = graph.invoke(initial_state)
        decision = final_state.get("decision_result", {})
        passed = decision.get("action") == tc["expected_action"]

        results.append(
            {
                "case_id": tc["case_id"],
                "name": tc["name"],
                "visit_id": tc["visit_id"],
                "calling_outcome": final_state.get("calling_outcome"),
                "extracted_details": final_state.get("extracted_details"),
                "rag_result": final_state.get("rag_result"),
                "decision": decision,
                "human_handoff": final_state.get("human_handoff", False),
                "handoff_reason": final_state.get("handoff_reason"),
                "passed": passed,
                "transcript": final_state.get("transcript", []),
            }
        )

    out_dir = PROJECT_ROOT / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "test_cases_report.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    md_lines = [
        "# 8 Test Cases Execution Report",
        "",
        f"**Database Backend:** `{pg.backend_name}` | **Log Store:** `{mongo.backend_name}`",
        "",
        "| Case | Customer Behaviour | Calling Outcome | Final Action | Human Handoff | One-Line Reason | Status |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        dec = r["decision"]
        md_lines.append(
            f"| {r['case_id']} | {r['name']} | `{r['calling_outcome']}` | `{dec.get('action')}` | "
            f"{'Yes' if r['human_handoff'] else 'No'} | {dec.get('one_line_reason', '')} | "
            f"{'PASS' if r['passed'] else 'FAIL'} |"
        )
    (out_dir / "test_cases_report.md").write_text("\n".join(md_lines), encoding="utf-8")
    pg.close()
    return results


if __name__ == "__main__":
    console = Console()
    res = run_all_test_cases()
    table = Table(title="Voice AI Agent - 8 Test Cases Results")
    table.add_column("Case", style="cyan", justify="center")
    table.add_column("Scenario", style="white")
    table.add_column("Action", style="magenta")
    table.add_column("Handoff", style="yellow", justify="center")
    table.add_column("One-Line Reason", style="green")
    table.add_column("Result", justify="center")

    for r in res:
        table.add_row(
            str(r["case_id"]),
            r["name"],
            r["decision"].get("action", ""),
            "YES" if r["human_handoff"] else "NO",
            r["decision"].get("one_line_reason", ""),
            "[green]PASS[/green]" if r["passed"] else "[red]FAIL[/red]",
        )
    console.print(table)
