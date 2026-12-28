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
    is_hi = (state.get("language_pref") or "en").lower() == "hi"

    transcript = list(state.get("transcript") or [])
    if is_hi:
        greeting = (
            f"नमस्ते {customer_name}, मैं QuickFix अप्लायंस रिपेयर से आपकी कल ({state.get('visit_date')}, {state.get('booked_slot')}) "
            f"की विजिट के बारे में कॉल कर रहा हूँ। कल की विजिट कन्फर्म करने के लिए 1 दबाएँ, कैंसिल करने के लिए 2 दबाएँ, और रीशेड्यूल करने के लिए 3 दबाएँ।"
        )
    else:
        greeting = (
            f"Hello {customer_name}, this is QuickFix Appliance Repair calling about your visit tomorrow "
            f"({state.get('visit_date')}, {state.get('booked_slot')}). {IVR_PROMPT}"
        )
    transcript.append({"speaker": "agent", "text": greeting})

    if dtmf == "1":
        outcome = "confirmed"
        reply = (
            "कल की विजिट कन्फर्म करने के लिए धन्यवाद। कृपया अपने अप्लायंस की समस्या, पास का लैंडमार्क और पसंदीदा समय स्लॉट बताएं।"
            if is_hi
            else "Thank you for confirming tomorrow's visit. Could you please tell me your appliance problem, address landmark, and preferred time slot?"
        )
        transcript.append({"speaker": "customer", "text": "[1 दबाया - कन्फर्म]" if is_hi else "[Pressed 1 - Confirm]"})
    elif dtmf == "2":
        outcome = "cancelled"
        reply = (
            "आपके अनुरोध पर कल की विजिट कैंसिल कर दी गई है। हम यह स्लॉट दूसरे ग्राहक को दे देंगे। धन्यवाद!"
            if is_hi
            else "Your visit for tomorrow has been cancelled as requested. We will free up this slot for another customer. Thank you!"
        )
        transcript.append({"speaker": "customer", "text": "[2 दबाया - कैंसिल]" if is_hi else "[Pressed 2 - Cancel]"})
    elif dtmf == "3":
        outcome = "rescheduled"
        reply = (
            "कोई बात नहीं, हम आपकी विजिट रीशेड्यूल कर सकते हैं। कृपया अपने अप्लायंस की समस्या, पास का लैंडमार्क और नया पसंदीदा समय स्लॉट बताएं।"
            if is_hi
            else "No problem, we can reschedule your visit. Please share your appliance problem, address landmark, and your new preferred time slot."
        )
        transcript.append({"speaker": "customer", "text": "[3 दबाया - रीशेड्यूल]" if is_hi else "[Pressed 3 - Reschedule]"})
    elif dtmf in ("", "no_answer", "timeout", "none"):
        outcome = "no_answer"
        reply = (
            "ग्राहक ने कॉल का जवाब नहीं दिया। फॉलो-अप के लिए no_answer के रूप में सेव किया गया।"
            if is_hi
            else "Customer did not answer the call. Response saved as no_answer for follow-up."
        )
        transcript.append({"speaker": "system", "text": "[No answer / Call timed out]"})
    elif dtmf == "do_not_call":
        outcome = "do_not_call"
        reply = (
            "समझ गया। हमने आपका नंबर 'Do Not Call' सूची में जोड़ दिया है और हम आपको दोबारा कॉल नहीं करेंगे।"
            if is_hi
            else "Understood. We have added your number to our Do Not Call list and will not contact you again."
        )
        transcript.append({"speaker": "customer", "text": "Do not call me again"})
    else:
        outcome = "wrong_key"
        reply = (
            f"माफ़ कीजिए, '{dtmf}' सही विकल्प नहीं है। कृपया कन्फर्म करने के लिए 1, कैंसिल करने के लिए 2, या रीशेड्यूल करने के लिए 3 दबाएँ।"
            if is_hi
            else f"Sorry, '{dtmf}' is not a valid option. Please press 1 to confirm tomorrow's visit, 2 to cancel, or 3 to reschedule."
        )
        transcript.append({"speaker": "customer", "text": f"[{dtmf} दबाया - गलत बटन]" if is_hi else f"[Pressed {dtmf} - Invalid Key]"})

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
