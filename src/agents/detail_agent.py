"""Task 2: Detail Agent.

Follows up with customers who confirm or reschedule.
Accepts free text or speech transcripts in Hindi, Hinglish, or English,
and converts them to structured JSON using LangChain structured output.
"""

from __future__ import annotations

import re
from typing import Any

from langchain_core.prompts import ChatPromptTemplate

from src.config import CANONICAL_SLOTS, get_llm
from src.db.mongo_repo import MongoRepo
from src.models import CallAgentState, ExtractedDetails

DETAIL_SYSTEM_PROMPT = """You are a bilingual (Hindi & English) Detail Extraction Agent for a home appliance repair service.
Extract structured details from the customer's reply into the ExtractedDetails schema.

Rules:
1. Understand English, Hindi (Devanagari), and Hinglish (Romanized Hindi).
2. Normalize `preferred_time_slot` to one of: '09:00-11:00', '11:00-13:00', '14:00-16:00', '16:00-18:00'.
   - Map phrases like '9 to 11', 'subah 9 se 11' -> '09:00-11:00'.
   - Map '11 to 1', '11 se 1' -> '11:00-13:00'.
   - Map '2 to 4', 'dopahar 2 se 4' -> '14:00-16:00'.
   - Map '4 to 6', 'shaam 4 se 6' -> '16:00-18:00'.
   - If vague (e.g. 'sometime after lunch, maybe', 'shaam ko kabhi'), set `is_ambiguous=true`,
     `preferred_time_slot='UNCLEAR: <original phrase>'`, and explain in `ambiguity_reason`.
3. Detect `urgency='urgent'` if there is a burning smell, smoke, sparks, electric shock, or gas leak
   (e.g., 'burning smell', 'jalne ki badboo', 'dhua', 'spark').
4. Detect `intent_override`:
   - 'do_not_call' if customer says 'do not call me again', 'stop calling', 'call mat karna'.
   - 'cancel' if customer reverses confirmation (e.g., 'Actually, I will not be home', 'ghar par nahi rahunga').
   - 'question' if customer asks a question (e.g., 'How much will the repair cost?') and copy it to `customer_question`.
5. Keep `appliance_problem` concise in English.
"""


def _deterministic_fallback(reply: str, booked_slot: str) -> ExtractedDetails:
    """Rule-based bilingual extractor used if LLM is unavailable or for deterministic guardrails."""
    low = reply.lower()

    # Detect language
    has_devanagari = bool(re.search(r"[\u0900-\u097F]", reply))
    hinglish_markers = ("nahi", "hai", "baje", "subah", "dopahar", "shaam", "paas", "samne", "jalne", "badboo", "karo")
    if has_devanagari:
        lang = "hi"
    elif any(w in low for w in hinglish_markers):
        lang = "hi-en"
    else:
        lang = "en"

    # DNC check
    if any(p in low for p in ("do not call", "don't call", "stop calling", "remove my number", "call mat")):
        return ExtractedDetails(language=lang, intent_override="do_not_call")

    # Contradiction / cancel check
    if any(p in low for p in ("will not be home", "won't be home", "not be at home", "not available", "ghar par nahi")):
        return ExtractedDetails(language=lang, intent_override="cancel")

    # Urgency check
    urgent = any(p in low for p in ("burning smell", "smoke", "spark", "jalne", "badboo", "dhua", "gas leak", "shock"))

    # Question check
    question = reply if ("?" in reply or any(p in low for p in ("how much", "cost", "price", "kitna", "charge"))) else None

    # Slot extraction
    slot = None
    ambiguous = False
    amb_reason = None

    slot_patterns = {
        "09:00-11:00": r"(9\s*(to|se|-)\s*11|09:00|9\s*am|morning\s*9)",
        "11:00-13:00": r"(11\s*(to|se|-)\s*1|11:00|11\s*am)",
        "14:00-16:00": r"(2\s*(to|se|-)\s*4|14:00|2\s*pm)",
        "16:00-18:00": r"(4\s*(to|se|-)\s*6|16:00|4\s*pm)",
    }
    for canonical, pat in slot_patterns.items():
        if re.search(pat, low):
            slot = canonical
            break

    if slot is None and any(p in low for p in ("after lunch", "maybe", "sometime", "kabhi", "around noon", "eveningish")):
        ambiguous = True
        slot = f"UNCLEAR: {reply.strip()}"
        amb_reason = "Customer gave a vague time preference instead of a 2-hour slot."
    elif slot is None and not question:
        slot = booked_slot

    return ExtractedDetails(
        appliance_problem=reply.strip() if not question else None,
        address_landmark=None,
        preferred_time_slot=slot,
        language=lang,
        urgency="urgent" if urgent else "normal",
        intent_override="question" if question else None,
        customer_question=question,
        is_ambiguous=ambiguous,
        ambiguity_reason=amb_reason,
    )


def _apply_safety_guardrails(details: ExtractedDetails, reply: str) -> ExtractedDetails:
    """Ensure critical safety, DNC, contradiction, and ambiguity signals are never missed."""
    low = reply.lower()
    if any(p in low for p in ("do not call", "don't call", "stop calling", "call mat")):
        details.intent_override = "do_not_call"
    if any(p in low for p in ("will not be home", "won't be home", "not be at home", "ghar par nahi")):
        details.intent_override = "cancel"
    if any(p in low for p in ("burning smell", "smoke", "spark", "jalne", "badboo", "dhua", "gas leak")):
        details.urgency = "urgent"
    if details.preferred_time_slot and details.preferred_time_slot not in CANONICAL_SLOTS:
        if not details.preferred_time_slot.startswith("UNCLEAR:"):
            details.preferred_time_slot = f"UNCLEAR: {details.preferred_time_slot}"
        details.is_ambiguous = True
        details.ambiguity_reason = details.ambiguity_reason or "Non-standard or vague time slot."
    if ("?" in reply or any(p in low for p in ("how much", "cost", "price", "kitna"))) and not details.customer_question:
        details.customer_question = reply
        if details.intent_override is None:
            details.intent_override = "question"
    return details


def run_detail_agent(state: CallAgentState, mongo_repo: MongoRepo) -> dict[str, Any]:
    """Extract structured JSON from customer's Hindi/English reply and log to MongoDB."""
    if state.get("simulate_failure"):
        raise RuntimeError("Simulated DetailAgent failure for LangSmith error-trace demonstration.")

    reply = (state.get("customer_reply") or "").strip()
    transcript = list(state.get("transcript") or [])
    if reply:
        transcript.append({"speaker": "customer", "text": reply})

    if not reply:
        extracted = ExtractedDetails(
            preferred_time_slot=state.get("booked_slot"),
            address_landmark=state.get("existing_landmark"),
        )
    else:
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", DETAIL_SYSTEM_PROMPT),
                (
                    "human",
                    "Booked slot: {booked_slot}\nExisting landmark: {existing_landmark}\nCustomer reply: {reply}",
                ),
            ]
        )
        try:
            llm = get_llm(temperature=0.0).with_structured_output(ExtractedDetails)
            extracted = (prompt | llm).invoke(
                {
                    "booked_slot": state.get("booked_slot", ""),
                    "existing_landmark": state.get("existing_landmark", ""),
                    "reply": reply,
                }
            )
            extracted = _apply_safety_guardrails(extracted, reply)
        except Exception:
            extracted = _deterministic_fallback(reply, state.get("booked_slot", ""))

    extracted_dict = extracted.model_dump()
    mongo_repo.save_extracted_json(
        visit_id=state["visit_id"],
        customer_id=state["customer_id"],
        extracted=extracted_dict,
    )

    return {
        "extracted_details": extracted_dict,
        "transcript": transcript,
    }
