# LangGraph Agent Flow Diagram

```mermaid
flowchart TD
    START([Start Call: Visit + Customer State]) --> CALL[calling_node<br/>IVR: Press 1 Confirm, 2 Cancel, 3 Reschedule]

    CALL -->|1: confirmed or 3: rescheduled| DETAIL[detail_node<br/>LangChain Structured Output: Hindi/English -> JSON]
    CALL -->|2: cancelled / no_answer / wrong_key / do_not_call| DECISION

    DETAIL -->|Has customer_question| RAG[rag_node<br/>Search faq_pricelist.md]
    DETAIL -->|No question| DECISION[decision_node<br/>Schedule, Waitlist Promotion, or Escalate]
    RAG --> DECISION

    DECISION -->|human_handoff == true<br/>Urgent / Unclear / Full Slot / Unknown FAQ| HANDOFF[human_handoff_node<br/>Create Escalation Ticket + Log to MongoDB]
    DECISION -->|Scheduled / Waitlist Promoted / DNC / Logged| END_NODE([End])
    HANDOFF --> END_NODE
```

## State & Routing Summary
- **Shared State (`CallAgentState`)**: Carries visit metadata, `dtmf_input`, `customer_reply`, `calling_outcome`, `extracted_details`, `rag_result`, `decision_result`, `human_handoff`, and full `transcript`.
- **Conditional Routing**:
  1. `calling_node` routes only `confirmed` / `rescheduled` calls to `detail_node`; `cancelled`, `no_answer`, `wrong_key`, and `do_not_call` jump directly to `decision_node`.
  2. `detail_node` routes customer questions (e.g., *"How much will the repair cost?"*) to `rag_node`.
  3. `decision_node` routes urgent hazards, ambiguous slots, full slots, and unanswered RAG questions to `human_handoff_node`.
