"""FastAPI Web Simulator UI, REST API, and Twilio TwiML webhook stub."""

from __future__ import annotations

from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel

from src.agents.graph import build_repair_agent_graph
from src.api.ui import HOME_HTML
from src.config import IVR_PROMPT
from src.db.mongo_repo import MongoRepo
from src.db.postgres_repo import PostgresRepo
from src.rag.faq_rag import FAQRAGService
from src.sim.run_batch_day import DAY_SCENARIOS
from src.sim.run_test_cases import run_all_test_cases

app = FastAPI(title="QuickFix Voice AI Repair Agent", version="1.0.0")

pg_repo = PostgresRepo()
mongo_repo = MongoRepo()
rag_service = FAQRAGService()
pg_repo.init_and_seed(reset=False)
agent_graph = build_repair_agent_graph(pg_repo, mongo_repo, rag_service)


class SimulateCallRequest(BaseModel):
    visit_id: str = "VIS-101"
    dtmf_input: str = "1"
    customer_reply: str = ""
    simulate_failure: bool = False


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return HOME_HTML


@app.post("/api/simulate-call")
def simulate_call(req: SimulateCallRequest):
    visits = pg_repo.list_visits()
    visit = next((v for v in visits if v["visit_id"] == req.visit_id), None)
    if not visit:
        return {"error": f"Visit {req.visit_id} not found"}
    return agent_graph.invoke(
        {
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
            "dtmf_input": req.dtmf_input,
            "customer_reply": req.customer_reply,
            "simulate_failure": req.simulate_failure,
        }
    )


@app.post("/api/run-test-cases")
def api_run_test_cases():
    return {"results": run_all_test_cases()}


@app.post("/api/reset-demo")
def api_reset_demo():
    pg_repo.init_and_seed(reset=True)
    mongo_repo.reset()
    return {"status": "reset", "schedule_count": 0}


@app.post("/api/run-full-day")
def api_run_full_day():
    pg_repo.init_and_seed(reset=True)
    mongo_repo.reset()
    for v in pg_repo.list_visits():
        dtmf, reply = DAY_SCENARIOS.get(v["visit_id"], ("1", ""))
        agent_graph.invoke(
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
    return {
        "schedule": pg_repo.get_tomorrows_schedule_by_technician("2026-12-29"),
        "handoffs": mongo_repo.find_human_handoff_cases(),
    }


@app.get("/api/schedule")
def api_schedule():
    return {
        "db_backend": pg_repo.backend_name,
        "schedule": pg_repo.get_tomorrows_schedule_by_technician("2026-12-29"),
    }


@app.post("/webhooks/twilio/voice", response_class=PlainTextResponse)
def twilio_voice_webhook(Digits: str = Form(default="")):
    """Minimal Twilio TwiML webhook adapter for outbound confirmation calls."""
    if not Digits:
        return (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Response><Gather numDigits="1" action="/webhooks/twilio/voice" method="POST">'
            f"<Say>{IVR_PROMPT}</Say></Gather>"
            "<Say>We did not receive any input. Goodbye.</Say></Response>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f"<Response><Say>Received option {Digits}. Thank you!</Say></Response>"
    )
