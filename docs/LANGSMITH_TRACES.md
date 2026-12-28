# LangSmith Tracing Guide (Successful & Failed Traces)

## Captured Public Traces
- **Successful Trace (LangGraph Run):** https://aws.smith.langchain.com/public/1878d869-141b-480e-9bee-8a3fa2dfb6b1/r
- **Failed Trace (`detail_node` RuntimeError):** https://aws.smith.langchain.com/public/9b9fec9a-66af-4fb4-bc0b-04287357f5b9/r

---

LangSmith tracing is automatically enabled whenever these environment variables are set in `.env`:

```env
LANGCHAIN_TRACING_V2=true
LANGCHAIN_ENDPOINT=https://api.smith.langchain.com
LANGCHAIN_API_KEY=<your_langsmith_api_key>
LANGCHAIN_PROJECT=voice-ai-repair-agent
```

## 1. Generating One Successful Trace
Run any standard scenario (e.g., all 8 test cases or a single Hindi/English confirmation):

```powershell
.\.venv\Scripts\python.exe -m src.sim.run_test_cases
```

In LangSmith under project `voice-ai-repair-agent`, open any `LangGraph` run (for example Case 3 or Case 7):
- **Root Span**: `LangGraph` (`status: success`)
- **Child Spans**: `calling_node` -> `detail_node` (`ChatGoogleGenerativeAI` structured output call) -> `rag_node` (for Case 7) -> `decision_node` -> `human_handoff_node`.
- **Shareable URL**: Click **Share** in the LangSmith trace UI and paste the public trace link into your submission.

## 2. Generating One Failed Trace
To produce a clean, reproducible **failed trace** in LangSmith (as required by the assignment), run the graph with `simulate_failure=True`:

```powershell
.\.venv\Scripts\python.exe -c "from src.db.postgres_repo import PostgresRepo; from src.db.mongo_repo import MongoRepo; from src.rag.faq_rag import FAQRAGService; from src.agents.graph import build_repair_agent_graph; pg=PostgresRepo(); pg.init_and_seed(); mg=MongoRepo(); g=build_repair_agent_graph(pg, mg, FAQRAGService()); g.invoke({'visit_id':'VIS-101','customer_id':'CUST-01','customer_name':'Rohan Sharma','phone':'+91-9811111001','appliance_type':'AC','visit_date':'2026-12-29','booked_slot':'09:00-11:00','assigned_technician_id':'TECH-01','existing_landmark':'Near Metro Gate 2','dtmf_input':'1','customer_reply':'AC not cooling','simulate_failure':True})"
```

This raises `RuntimeError: Simulated DetailAgent failure for LangSmith error-trace demonstration.` inside `detail_node`, recording:
- **Root Span**: `LangGraph` (`status: error`)
- **Completed Span**: `calling_node` (`status: success`)
- **Failed Span**: `detail_node` (`status: error`, stack trace captured in LangSmith).
