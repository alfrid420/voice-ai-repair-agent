"""Interactive CLI simulator for live testing and 3-minute demo walkthrough."""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel

from src.agents.graph import build_repair_agent_graph
from src.config import IVR_PROMPT
from src.db.mongo_repo import MongoRepo
from src.db.postgres_repo import PostgresRepo
from src.rag.faq_rag import FAQRAGService


def main() -> None:
    console = Console()
    pg = PostgresRepo()
    mongo = MongoRepo()
    rag = FAQRAGService()
    pg.init_and_seed(reset=True)
    mongo.reset()
    graph = build_repair_agent_graph(pg, mongo, rag)

    console.print(
        Panel.fit(
            "[bold cyan]QuickFix Voice AI Repair Agent - Interactive Simulator[/bold cyan]\n"
            f"DB: {pg.backend_name} | Logs: {mongo.backend_name}",
            border_style="cyan",
        )
    )

    visits = pg.list_visits()
    for v in visits[:3]:
        console.print(f"\n[bold]Calling {v['customer_name']} ({v['phone']}) for {v['visit_id']} ({v['appliance_type']}, {v['booked_slot']})[/bold]")
        console.print(f"[green]Agent:[/green] {IVR_PROMPT}")
        dtmf = console.input("[yellow]Enter key (1/2/3/7 or Enter for no_answer): [/yellow]").strip() or "no_answer"

        reply = ""
        if dtmf in ("1", "3"):
            reply = console.input("[yellow]Customer reply (English or Hindi): [/yellow]").strip()

        result = graph.invoke(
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
                "dtmf_input": dtmf,
                "customer_reply": reply,
            }
        )
        console.print("[cyan]Decision:[/cyan]", result.get("decision_result"))
        if result.get("human_handoff"):
            console.print(f"[red]HUMAN HANDOFF:[/red] {result.get('handoff_reason')}")

        cont = console.input("\nContinue to next customer? (y/n): ").strip().lower()
        if cont != "y":
            break

    pg.close()


if __name__ == "__main__":
    main()
