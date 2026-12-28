# 8 Test Cases Execution Report

**Database Backend:** `sqlite-fallback` | **Log Store:** `mongodb`

| Case | Customer Behaviour | Calling Outcome | Final Action | Human Handoff | One-Line Reason | Status |
|---|---|---|---|---|---|---|
| 1 | Presses 7 (Wrong Key) | `wrong_key` | `mark_wrong_key` | No | Customer pressed an invalid key; saved wrong_key response and prompted valid input. | PASS |
| 2 | Does not answer | `no_answer` | `mark_no_answer` | No | Customer did not answer the call; saved no_answer response for retry. | PASS |
| 3 | Presses 1, then says 'Actually, I will not be home' | `confirmed` | `cancel_and_promote_waitlist` | No | Visit cancelled; freed 09:00-11:00 (TECH-01) and promoted Priya Nair (WL-01) from waiting list. | PASS |
| 4 | Says 'Come sometime after lunch, maybe' | `confirmed` | `human_handoff` | Yes | Unclear time slot ('UNCLEAR: Come sometime after lunch, maybe. Washing machine is leaking.'); routed to human agent for clarification. | PASS |
| 5 | Asks for a slot that is already full (11:00-13:00) | `rescheduled` | `human_handoff` | Yes | Requested slot 11:00-13:00 is full (3/3 technicians booked); offered ['09:00-11:00', '14:00-16:00', '16:00-18:00'] and routed to human. | PASS |
| 6 | Reports a burning smell from the appliance | `confirmed` | `human_handoff` | Yes | Urgent safety hazard (burning smell) reported; advised power-off and escalated to human. | PASS |
| 7 | Asks 'How much will the repair cost?' (unknown to agent) | `confirmed` | `human_handoff` | Yes | Repair cost/question not in FAQ price list; stated unknown and passed to a human agent. | PASS |
| 8 | Says 'Do not call me again' | `confirmed` | `mark_do_not_call` | No | Customer opted out ('Do not call me again'); marked DNC and halted all calls. | PASS |