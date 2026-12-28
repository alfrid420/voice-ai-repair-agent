"""Pydantic schemas and LangGraph state definitions."""

from typing import Any, Literal, Optional
from typing_extensions import TypedDict
from pydantic import BaseModel, Field


class ExtractedDetails(BaseModel):
    """Structured JSON extracted from Hindi/English/Hinglish customer reply."""

    appliance_problem: Optional[str] = Field(
        default=None,
        description="Concise description of the appliance issue in English.",
    )
    address_landmark: Optional[str] = Field(
        default=None,
        description="Address or nearby landmark mentioned by the customer.",
    )
    preferred_time_slot: Optional[str] = Field(
        default=None,
        description=(
            "One of '09:00-11:00', '11:00-13:00', '14:00-16:00', '16:00-18:00'. "
            "If vague like 'after lunch maybe', prefix with 'UNCLEAR: '."
        ),
    )
    language: Literal["en", "hi", "hi-en"] = Field(
        default="en",
        description="Detected language: en (English), hi (Hindi), hi-en (Hinglish).",
    )
    urgency: Literal["normal", "urgent"] = Field(
        default="normal",
        description="Set to 'urgent' for burning smell, smoke, sparks, gas leak, or shock.",
    )
    intent_override: Optional[
        Literal["cancel", "do_not_call", "reschedule", "question"]
    ] = Field(
        default=None,
        description=(
            "Set if customer reverses earlier choice (e.g., 'Actually I will not be home' -> cancel), "
            "opts out ('Do not call me again' -> do_not_call), asks to reschedule, or asks a FAQ/price question."
        ),
    )
    customer_question: Optional[str] = Field(
        default=None,
        description="Exact question asked by the customer, if any (e.g. repair cost question).",
    )
    is_ambiguous: bool = Field(
        default=False,
        description="True if time slot or details are too vague to schedule automatically.",
    )
    ambiguity_reason: Optional[str] = Field(
        default=None,
        description="Short reason why the input is ambiguous.",
    )


class RAGResult(BaseModel):
    """Result from the FAQ & Price List RAG pipeline."""

    answered: bool = Field(
        description="True only if the FAQ/price list directly contains the answer."
    )
    answer: str = Field(
        description="Grounded answer, or polite statement that the info is unavailable and will be passed to a human."
    )
    needs_human_handoff: bool = Field(
        description="True when the answer is not in the FAQ/price list."
    )
    matched_sources: list[str] = Field(default_factory=list)


class DecisionResult(BaseModel):
    """Final scheduling & routing decision with a one-line reason."""

    action: Literal[
        "schedule_visit",
        "reschedule_visit",
        "cancel_and_promote_waitlist",
        "human_handoff",
        "mark_no_answer",
        "mark_wrong_key",
        "mark_do_not_call",
    ]
    assigned_technician_id: Optional[str] = None
    assigned_slot: Optional[str] = None
    promoted_waitlist_id: Optional[str] = None
    promoted_customer_name: Optional[str] = None
    one_line_reason: str


class TranscriptTurn(TypedDict):
    speaker: Literal["agent", "customer", "system"]
    text: str


class CallAgentState(TypedDict, total=False):
    """Shared state passed across LangGraph nodes."""

    # Input / Visit context
    visit_id: str
    customer_id: str
    customer_name: str
    phone: str
    appliance_type: str
    visit_date: str
    booked_slot: str
    assigned_technician_id: str
    existing_landmark: str
    language_pref: str

    # Simulated / live interaction inputs
    dtmf_input: str  # '1', '2', '3', '7', 'no_answer', etc.
    customer_reply: str  # Free text / speech transcript in Hindi or English
    simulate_failure: bool  # Optional flag for LangSmith failed-trace demo

    # Calling agent outputs
    calling_outcome: str  # confirmed | cancelled | rescheduled | no_answer | wrong_key | do_not_call
    calling_message: str

    # Detail agent outputs
    extracted_details: dict[str, Any]

    # RAG outputs
    rag_result: dict[str, Any]

    # Decision & Handoff outputs
    decision_result: dict[str, Any]
    human_handoff: bool
    handoff_reason: Optional[str]

    # Conversation transcript
    transcript: list[TranscriptTurn]
