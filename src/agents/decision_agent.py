"""Task 3: Decision Agent.

Builds tomorrow's technician schedule, fills freed slots from the waiting list,
routes unclear/urgent/out-of-scope cases to a human, and gives a one-line reason.
"""

from __future__ import annotations

from typing import Any

from src.config import CANONICAL_SLOTS
from src.db.mongo_repo import MongoRepo
from src.db.postgres_repo import PostgresRepo
from src.models import CallAgentState, DecisionResult


def run_decision_agent(
    state: CallAgentState, pg_repo: PostgresRepo, mongo_repo: MongoRepo
) -> dict[str, Any]:
    """Decide scheduling, waitlist promotion, or human handoff with a one-line reason."""
    visit_id = state["visit_id"]
    customer_id = state["customer_id"]
    visit_date = state["visit_date"]
    booked_slot = state["booked_slot"]
    assigned_tech_id = state.get("assigned_technician_id", "TECH-01")
    appliance_type = state.get("appliance_type", "")
    calling_outcome = state.get("calling_outcome", "")
    extracted = state.get("extracted_details") or {}
    rag = state.get("rag_result") or {}
    transcript = list(state.get("transcript") or [])

    intent_override = extracted.get("intent_override")
    urgency = extracted.get("urgency", "normal")
    is_ambiguous = bool(extracted.get("is_ambiguous", False))
    pref_slot = extracted.get("preferred_time_slot")
    problem = extracted.get("appliance_problem")
    landmark = extracted.get("address_landmark") or state.get("existing_landmark")
    is_hi = (state.get("language_pref") or "").lower() == "hi" or extracted.get("language") in ("hi", "hi-en")

    human_handoff = False
    handoff_reason = None

    # 1. Do Not Call opt-out (highest compliance priority)
    if calling_outcome == "do_not_call" or intent_override == "do_not_call":
        pg_repo.mark_do_not_call(customer_id, visit_id)
        decision = DecisionResult(
            action="mark_do_not_call",
            one_line_reason="Customer opted out ('Do not call me again'); marked DNC and halted all calls.",
        )
        transcript.append(
            {
                "speaker": "agent",
                "text": (
                    "समझ गया। हमने आपका नंबर कॉल सूची से हटा दिया है और हम आपको दोबारा कॉल नहीं करेंगे।"
                    if is_hi
                    else "Understood. We have removed you from our call list and will not call again."
                ),
            }
        )

    # 2. Urgent safety hazard (e.g. burning smell) -> immediate human handoff
    elif urgency == "urgent":
        human_handoff = True
        handoff_reason = "Urgent safety hazard reported (e.g., burning smell)."
        pg_repo.update_visit_status(visit_id, "human_handoff", appliance_problem=problem, address_landmark=landmark)
        decision = DecisionResult(
            action="human_handoff",
            one_line_reason="Urgent safety hazard (burning smell) reported; advised power-off and escalated to human.",
        )
        transcript.append(
            {
                "speaker": "agent",
                "text": (
                    "सुरक्षा चेतावनी: कृपया तुरंत अप्लायंस की बिजली बंद कर दें। मैं आपको अभी हमारे विशेषज्ञ से जोड़ रहा हूँ।"
                    if is_hi
                    else "Safety alert: Please switch off the appliance power immediately. Connecting you to a human specialist right now."
                ),
            }
        )

    # 3. RAG could not answer question from FAQ/price list -> human handoff
    elif rag.get("needs_human_handoff"):
        human_handoff = True
        handoff_reason = "Customer question not covered in FAQ/price list."
        pg_repo.update_visit_status(visit_id, "human_handoff", appliance_problem=problem, address_landmark=landmark)
        decision = DecisionResult(
            action="human_handoff",
            one_line_reason="Repair cost/question not in FAQ price list; stated unknown and passed to a human agent.",
        )
        rag_msg = (
            "इस समस्या का सटीक रिपेयर खर्च हमारी प्राइस लिस्ट में नहीं है (केवल ₹299 विज़िटिंग शुल्क और सामान्य सर्विस रेट सूचीबद्ध हैं)। मैं आपका सवाल हमारे कस्टमर सपोर्ट एजेंट को भेज रहा हूँ।"
            if is_hi
            else rag.get("answer", "Passing your question to a human specialist.")
        )
        transcript.append({"speaker": "agent", "text": rag_msg})

    # 4. No answer
    elif calling_outcome == "no_answer":
        decision = DecisionResult(
            action="mark_no_answer",
            one_line_reason="Customer did not answer the call; saved no_answer response for retry.",
        )

    # 5. Wrong key
    elif calling_outcome == "wrong_key":
        decision = DecisionResult(
            action="mark_wrong_key",
            one_line_reason="Customer pressed an invalid key; saved wrong_key response and prompted valid input.",
        )

    # 6. Cancellation (explicit press 2 OR reversal like 'Actually, I will not be home')
    elif calling_outcome == "cancelled" or intent_override == "cancel":
        pg_repo.update_visit_status(visit_id, "cancelled", appliance_problem=problem, address_landmark=landmark)
        promoted = pg_repo.promote_from_waitlist(visit_date, booked_slot, assigned_tech_id)
        if promoted:
            decision = DecisionResult(
                action="cancel_and_promote_waitlist",
                assigned_technician_id=assigned_tech_id,
                assigned_slot=booked_slot,
                promoted_waitlist_id=promoted["wait_id"],
                promoted_customer_name=promoted["customer_name"],
                one_line_reason=(
                    f"Visit cancelled; freed {booked_slot} ({assigned_tech_id}) and promoted "
                    f"{promoted['customer_name']} ({promoted['wait_id']}) from waiting list."
                ),
            )
            transcript.append(
                {
                    "speaker": "agent",
                    "text": (
                        f"ठीक है, हमने आपकी विजिट कैंसिल कर दी है और {booked_slot} का स्लॉट वेटिंग लिस्ट के ग्राहक को दे दिया है।"
                        if is_hi
                        else f"Got it, we have cancelled your visit and offered the {booked_slot} slot to a waiting-list customer."
                    ),
                }
            )
        else:
            decision = DecisionResult(
                action="cancel_and_promote_waitlist",
                one_line_reason=f"Visit cancelled; freed {booked_slot} ({assigned_tech_id}), no eligible waitlist customer left.",
            )

    # 7. Ambiguous / unclear details -> human handoff
    elif is_ambiguous or (pref_slot and pref_slot not in CANONICAL_SLOTS):
        human_handoff = True
        handoff_reason = extracted.get("ambiguity_reason") or "Unclear preferred time slot."
        pg_repo.update_visit_status(visit_id, "human_handoff", appliance_problem=problem, address_landmark=landmark)
        decision = DecisionResult(
            action="human_handoff",
            one_line_reason=f"Unclear time slot ('{pref_slot}'); routed to human agent for clarification.",
        )
        transcript.append(
            {
                "speaker": "agent",
                "text": (
                    "आपका पसंदीदा समय स्पष्ट नहीं है। सही 2-घंटे का स्लॉट तय करने के लिए मैं आपको हमारे कोऑर्डिनेटर से जोड़ रहा हूँ।"
                    if is_hi
                    else "Your preferred time is a bit unclear. I am connecting you to a human coordinator to finalize an exact 2-hour slot."
                ),
            }
        )

    # 8. Confirmed or Rescheduled -> check existing booking, slot capacity & book without double-booking
    else:
        target_slot = pref_slot if pref_slot in CANONICAL_SLOTS else booked_slot
        existing = pg_repo.get_existing_booking_for_visit(visit_id)
        if existing and existing["time_slot"] == target_slot:
            tech_id = existing["technician_id"]
            tech_name = existing["technician_name"]
            reason = f"Already confirmed in {target_slot} with {tech_id} ({tech_name})."
            decision = DecisionResult(
                action="schedule_visit",
                assigned_technician_id=tech_id,
                assigned_slot=target_slot,
                one_line_reason=reason,
            )
            transcript.append(
                {
                    "speaker": "agent",
                    "text": (
                        f"सब तैयार है! टेक्नीशियन {tech_name} ({tech_id}) कल {target_slot} के लिए पहले से शेड्यूल हैं।"
                        if is_hi
                        else f"All set! Technician {tech_name} ({tech_id}) is already scheduled for tomorrow {target_slot}."
                    ),
                }
            )
        else:
            free_tech = pg_repo.find_free_technician(
                visit_date=visit_date,
                time_slot=target_slot,
                appliance_type=appliance_type,
                preferred_tech_id=assigned_tech_id if target_slot == booked_slot else None,
            )

            if free_tech is None:
                available_slots = pg_repo.get_available_slots(visit_date)
                human_handoff = True
                handoff_reason = f"Requested slot {target_slot} is full across all 3 technicians."
                pg_repo.update_visit_status(visit_id, "human_handoff", appliance_problem=problem, address_landmark=landmark)
                decision = DecisionResult(
                    action="human_handoff",
                    one_line_reason=(
                        f"Requested slot {target_slot} is full (3/3 technicians booked); "
                        f"offered {available_slots} and routed to human."
                    ),
                )
                transcript.append(
                    {
                        "speaker": "agent",
                        "text": (
                            f"माफ़ कीजिए, {target_slot} स्लॉट पूरी तरह बुक है। उपलब्ध स्लॉट {', '.join(available_slots) or 'कोई नहीं'} हैं। मैं आपको कोऑर्डिनेटर से जोड़ रहा हूँ।"
                            if is_hi
                            else f"Sorry, {target_slot} is completely full. Available slots are {', '.join(available_slots) or 'none'}. Passing to a human coordinator to assist."
                        ),
                    }
                )
            else:
                tech_id = free_tech["technician_id"]
                is_reschedule = calling_outcome == "rescheduled" or target_slot != booked_slot
                action_name = "reschedule_visit" if is_reschedule else "schedule_visit"
                reason = (
                    f"{'Rescheduled' if is_reschedule else 'Confirmed'} visit in {target_slot} with {tech_id} ({free_tech['name']})."
                )
                booked_ok = pg_repo.book_final_slot(
                    visit_date=visit_date,
                    time_slot=target_slot,
                    technician_id=tech_id,
                    customer_id=customer_id,
                    source="booked",
                    decision_reason=reason,
                    visit_id=visit_id,
                )
                if not booked_ok:
                    human_handoff = True
                    handoff_reason = f"Database slot conflict on {tech_id} at {target_slot}."
                    decision = DecisionResult(
                        action="human_handoff",
                        one_line_reason=f"Slot conflict prevented double-booking {tech_id} at {target_slot}; routed to human.",
                    )
                else:
                    pg_repo.update_visit_status(
                        visit_id=visit_id,
                        status="rescheduled" if is_reschedule else "confirmed",
                        appliance_problem=problem,
                        address_landmark=landmark,
                        booked_slot=target_slot,
                        assigned_technician_id=tech_id,
                    )
                    # If customer moved out of their original booked_slot, promote waitlist into the freed slot
                    if target_slot != booked_slot:
                        promoted = pg_repo.promote_from_waitlist(visit_date, booked_slot, assigned_tech_id)
                        if promoted:
                            reason += f" Freed {booked_slot} filled by {promoted['customer_name']}."
                    decision = DecisionResult(
                        action=action_name,
                        assigned_technician_id=tech_id,
                        assigned_slot=target_slot,
                        one_line_reason=reason,
                    )
                    transcript.append(
                        {
                            "speaker": "agent",
                            "text": (
                                f"सब तैयार है! टेक्नीशियन {free_tech['name']} ({tech_id}) कल {target_slot} बजे आएंगे।"
                                if is_hi
                                else f"All set! Technician {free_tech['name']} ({tech_id}) is scheduled for tomorrow {target_slot}."
                            ),
                        }
                    )

    decision_dict = decision.model_dump()
    mongo_repo.save_call_transcript(visit_id, customer_id, transcript, calling_outcome)
    mongo_repo.save_decision_log(
        {
            "visit_id": visit_id,
            "customer_id": customer_id,
            "decision": decision.action,
            "urgency": urgency,
            "human_handoff": human_handoff,
            "handoff_reason": handoff_reason,
            "one_line_reason": decision.one_line_reason,
            "details": decision_dict,
        }
    )

    return {
        "decision_result": decision_dict,
        "human_handoff": human_handoff,
        "handoff_reason": handoff_reason,
        "transcript": transcript,
    }
