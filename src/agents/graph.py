"""LangGraph StateGraph connecting Calling, Detail, RAG, Decision, and Human Handoff."""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, StateGraph

from src.agents.calling_agent import run_calling_agent
from src.agents.decision_agent import run_decision_agent
from src.agents.detail_agent import run_detail_agent
from src.db.mongo_repo import MongoRepo
from src.db.postgres_repo import PostgresRepo
from src.models import CallAgentState
from src.rag.faq_rag import FAQRAGService


def build_repair_agent_graph(
    pg_repo: PostgresRepo,
    mongo_repo: MongoRepo,
    rag_service: FAQRAGService,
):
    """Compile and return the LangGraph workflow with conditional routing and human handoff."""

    def calling_node(state: CallAgentState) -> dict[str, Any]:
        return run_calling_agent(state, pg_repo)

    def detail_node(state: CallAgentState) -> dict[str, Any]:
        return run_detail_agent(state, mongo_repo)

    def rag_node(state: CallAgentState) -> dict[str, Any]:
        extracted = state.get("extracted_details") or {}
        question = extracted.get("customer_question") or state.get("customer_reply", "")
        rag_res = rag_service.answer_question(question)
        transcript = list(state.get("transcript") or [])
        if not rag_res.needs_human_handoff:
            transcript.append({"speaker": "agent", "text": rag_res.answer})
        return {
            "rag_result": rag_res.model_dump(),
            "transcript": transcript,
        }

    def decision_node(state: CallAgentState) -> dict[str, Any]:
        return run_decision_agent(state, pg_repo, mongo_repo)

    def human_handoff_node(state: CallAgentState) -> dict[str, Any]:
        transcript = list(state.get("transcript") or [])
        reason = state.get("handoff_reason") or "Escalated for human review."
        transcript.append(
            {
                "speaker": "system",
                "text": f"[HUMAN HANDOFF TICKET CREATED] Visit={state.get('visit_id')} | Reason={reason}",
            }
        )
        return {"transcript": transcript}

    def route_after_calling(state: CallAgentState) -> str:
        outcome = state.get("calling_outcome")
        if outcome in ("confirmed", "rescheduled"):
            return "detail_node"
        return "decision_node"

    def route_after_detail(state: CallAgentState) -> str:
        extracted = state.get("extracted_details") or {}
        if extracted.get("intent_override") == "question" or extracted.get("customer_question"):
            return "rag_node"
        return "decision_node"

    def route_after_decision(state: CallAgentState) -> str:
        if state.get("human_handoff"):
            return "human_handoff_node"
        return END

    graph = StateGraph(CallAgentState)
    graph.add_node("calling_node", calling_node)
    graph.add_node("detail_node", detail_node)
    graph.add_node("rag_node", rag_node)
    graph.add_node("decision_node", decision_node)
    graph.add_node("human_handoff_node", human_handoff_node)

    graph.set_entry_point("calling_node")
    graph.add_conditional_edges(
        "calling_node",
        route_after_calling,
        {"detail_node": "detail_node", "decision_node": "decision_node"},
    )
    graph.add_conditional_edges(
        "detail_node",
        route_after_detail,
        {"rag_node": "rag_node", "decision_node": "decision_node"},
    )
    graph.add_edge("rag_node", "decision_node")
    graph.add_conditional_edges(
        "decision_node",
        route_after_decision,
        {"human_handoff_node": "human_handoff_node", END: END},
    )
    graph.add_edge("human_handoff_node", END)

    return graph.compile()
