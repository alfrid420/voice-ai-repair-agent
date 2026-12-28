// MongoDB Demo Queries for repair_service_logs

// 1. Show one saved document from agent_decision_logs
db.agent_decision_logs.findOne({}, { _id: 0 });

// 2. Find all cases sent to a human (human_handoff)
db.agent_decision_logs.find(
  { decision: "human_handoff" },
  {
    _id: 0,
    visit_id: 1,
    customer_id: 1,
    handoff_reason: 1,
    urgency: 1,
    one_line_reason: 1,
    created_at: 1
  }
).sort({ created_at: -1 });
