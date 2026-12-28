"""Full 10-visit + 3-technician + 4-waitlist simulation for tomorrow (2026-12-29)."""

from __future__ import annotations

import json
from rich.console import Console
from rich.table import Table

from src.agents.graph import build_repair_agent_graph
from src.config import PROJECT_ROOT
from src.db.mongo_repo import MongoRepo
from src.db.postgres_repo import PostgresRepo
from src.rag.faq_rag import FAQRAGService

DAY_SCENARIOS = {
    "VIS-101": ("1", "AC is not cooling near Metro Gate 2 Indiranagar, 9 to 11 AM."),
    "VIS-102": ("1", "मेरी वाशिंग मशीन स्पिन नहीं कर रही, हनुमान मंदिर लक्ष्मी नगर, सुबह 9 से 11।"),
    "VIS-103": ("1", "Fridge thanda nahi ho raha, Reliance Fresh Koramangala, 11 to 1."),
    "VIS-104": ("2", ""),  # Cancels -> frees 11:00-13:00 (TECH-02) -> promotes waitlist!
    "VIS-105": ("1", "AC water leakage near Apollo Pharmacy HSR Layout, 11 to 1."),
    "VIS-106": ("1", "Come sometime after lunch, maybe."),  # Ambiguous -> human handoff
    "VIS-107": ("3", "Geyser not heating near City Mall Kothrud, 4 to 6 PM."),  # Reschedule
    "VIS-108": ("1", "RO purifier se jalne ki badboo aa rahi hai!"),  # Urgent -> human handoff
    "VIS-109": ("no_answer", ""),  # No answer
    "VIS-110": ("7", ""),  # Wrong key
}


def run_full_day() -> None:
    console = Console()
    pg = PostgresRepo()
    mongo = MongoRepo()
    rag = FAQRAGService()

    pg.init_and_seed(reset=True)
    mongo.reset()
    graph = build_repair_agent_graph(pg, mongo, rag)

    visits = pg.list_visits()
    for v in visits:
        dtmf, reply = DAY_SCENARIOS.get(v["visit_id"], ("1", ""))
        graph.invoke(
            {
                "visit_id": v["visit_id"],
                "customer_id": v["customer_id"],
                "customer_name": v["customer_name"],
                "phone": v["phone"],
                "appliance_type": v["appliance_type"],
                "visit_date": v["visit_date"],
                "booked_slot": v["booked_slot"],
                "assigned_technician_id": v["assigned_technician_id"],
                "existing_landmark": v["address_landmark"],
                "language_pref": v.get("language_pref", "en"),
                "dtmf_input": dtmf,
                "customer_reply": reply,
            }
        )

    schedule = pg.get_tomorrows_schedule_by_technician("2026-12-29")
    handoffs = mongo.find_human_handoff_cases()
    sample_doc = mongo.get_sample_document()

    sched_table = Table(title="Tomorrow's Final Schedule by Technician (2026-12-29)")
    for col in ("Tech ID", "Technician", "Slot", "Customer", "Appliance", "Source", "Reason"):
        sched_table.add_column(col)
    for row in schedule:
        sched_table.add_row(
            row["technician_id"],
            row["technician_name"],
            row["time_slot"],
            row["customer_name"],
            row["appliance"],
            row["source"],
            row["decision_reason"],
        )
    console.print(sched_table)

    console.print("\n[bold yellow]MongoDB Query - Cases Sent to Human:[/bold yellow]")
    console.print_json(data=handoffs)

    out_dir = PROJECT_ROOT / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "full_day_summary.json").write_text(
        json.dumps(
            {
                "db_backend": pg.backend_name,
                "mongo_backend": mongo.backend_name,
                "schedule_by_technician": schedule,
                "mongo_sample_document": sample_doc,
                "mongo_human_handoff_cases": handoffs,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    pg.close()


if __name__ == "__main__":
    run_full_day()
