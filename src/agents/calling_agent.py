"""Task 1: Calling Agent.

Places the outbound confirmation call with the required prompt:
"Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."
Replies appropriately to 1, 2, 3, wrong_key, and no_answer, and persists every response.
"""

from __future__ import annotations

from typing import Any

from src.config import IVR_PROMPT
from src.db.postgres_repo import PostgresRepo
from src.models import CallAgentState


def run_calling_agent(state: CallAgentState, pg_repo: PostgresRepo) -> dict[str, Any]:
    """Execute the Calling Agent node and record the DTMF/call outcome."""
    dtmf = (state.get("dtmf_input") or "").strip().lower()
    visit_id = state["visit_id"]
    customer_id = state["customer_id"]
    customer_name = state.get("customer_name", "Customer")

    transcript = list(state.get("transcript") or [])
    transcript.append(
        {
            "speaker": "agent",
            "text": f"Hello {customer_name}, this is QuickFix Appliance Repair calling about your visit tomorrow ({state.get('visit_date')}, {state.get('booked_slot')}). {IVR_PROMPT}",
        }
    )

    if dtmf == "1":
        outcome = "confirmed"
        reply = (
            "Thank you for confirming tomorrow's visit. "
            "Could you please tell me your appliance problem, address landmark, and preferred time slot?"
        )
        transcript.append({"speaker": "customer", "text": "[Pressed 1 - Confirm]"})
    elif dtmf == "2":
        outcome = "cancelled"
        reply = (
            "Your visit for tomorrow has been cancelled as requested. "
            "We will free up this slot for another customer. Thank you!"
        )
        transcript.append({"speaker": "customer", "text": "[Pressed 2 - Cancel]"})
    elif dtmf == "3":
        outcome = "rescheduled"
        reply = (
            "No problem, we can reschedule your visit. "
            "Please share your appliance problem, address landmark, and your new preferred time slot."
        )
        transcript.append({"speaker": "customer", "text": "[Pressed 3 - Reschedule]"})
    elif dtmf in ("", "no_answer", "timeout", "none"):
        outcome = "no_answer"
        reply = "Customer did not answer the call. Response saved as no_answer for follow-up."
        transcript.append({"speaker": "system", "text": "[No answer / Call timed out]"})
    elif dtmf == "do_not_call":
        outcome = "do_not_call"
        reply = "Understood. We have added your number to our Do Not Call list and will not contact you again."
        transcript.append({"speaker": "customer", "text": "Do not call me again"})
    else:
        outcome = "wrong_key"
        reply = (
            f"Sorry, '{dtmf}' is not a valid option. "
            "Please press 1 to confirm tomorrow's visit, 2 to cancel, or 3 to reschedule."
        )
        transcript.append({"speaker": "customer", "text": f"[Pressed {dtmf} - Invalid Key]"})

    transcript.append({"speaker": "agent", "text": reply})

    # Save every response (including no_answer and wrong_key) in PostgreSQL
    pg_repo.record_call_response(
        visit_id=visit_id,
        customer_id=customer_id,
        dtmf_key=dtmf or "no_answer",
        outcome=outcome,
        agent_reply=reply,
    )
    pg_repo.update_visit_status(visit_id=visit_id, status=outcome)

    return {
        "calling_outcome": outcome,
        "calling_message": reply,
        "transcript": transcript,
    }
