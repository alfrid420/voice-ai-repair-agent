"""User-friendly, modern field-service dispatch console UI."""

HOME_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>QuickFix &middot; Voice AI Dispatch</title>
  <style>
    :root {
      --bg: #eef2f5;
      --card: #ffffff;
      --border: #dde3ea;
      --text: #111827;
      --muted: #6b7280;
      --teal: #0d9488;
      --teal-dark: #0f766e;
      --teal-soft: #f0fdfa;
      --green-bg: #dcfce7;
      --green-fg: #166534;
      --amber-bg: #fef3c7;
      --amber-fg: #92400e;
      --red-bg: #fee2e2;
      --red-fg: #991b1b;
      --blue-bg: #e0f2fe;
      --blue-fg: #075985;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
      font-size: 14px;
      line-height: 1.5;
    }
    .header {
      background: #ffffff;
      border-bottom: 1px solid var(--border);
      padding: 0 1.5rem;
      position: sticky;
      top: 0;
      z-index: 20;
    }
    .header-inner {
      max-width: 1140px;
      margin: 0 auto;
      height: 62px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
    }
    .logo { display: flex; align-items: center; gap: 0.65rem; font-weight: 700; font-size: 1rem; }
    .logo-mark {
      width: 30px;
      height: 30px;
      border-radius: 8px;
      background: var(--teal);
      color: #fff;
      display: grid;
      place-items: center;
      font-weight: 800;
      font-size: 0.9rem;
    }
    .tabs {
      display: flex;
      background: #f1f5f9;
      padding: 4px;
      border-radius: 9px;
      gap: 2px;
    }
    .tab {
      border: none;
      background: transparent;
      padding: 0.42rem 0.95rem;
      border-radius: 6px;
      font-size: 0.85rem;
      font-weight: 600;
      color: var(--muted);
      cursor: pointer;
    }
    .tab.active { background: #fff; color: var(--text); box-shadow: 0 1px 2px rgba(0,0,0,0.06); }
    .wrap { max-width: 1140px; margin: 1.5rem auto 3rem; padding: 0 1.5rem; }
    .layout { display: grid; grid-template-columns: 400px 1fr; gap: 1.25rem; align-items: start; }
    @media (max-width: 900px) { .layout { grid-template-columns: 1fr; } }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 1.35rem;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .card-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; gap: 0.5rem; flex-wrap: wrap; }
    .card-title { margin: 0; font-size: 1.02rem; font-weight: 700; }
    .sub-label { display: block; font-size: 0.78rem; font-weight: 600; color: #4b5563; margin: 1rem 0 0.35rem; text-transform: uppercase; letter-spacing: 0.03em; }
    select, textarea {
      width: 100%;
      padding: 0.6rem 0.75rem;
      border: 1px solid #cbd5e1;
      border-radius: 9px;
      font-size: 0.9rem;
      font-family: inherit;
      background: #fff;
      color: var(--text);
    }
    select:focus, textarea:focus { outline: none; border-color: var(--teal); box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.14); }
    .keypad {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 0.45rem;
    }
    .key-btn {
      padding: 0.55rem 0.4rem;
      border-radius: 9px;
      border: 1px solid var(--border);
      background: #f8fafc;
      cursor: pointer;
      text-align: center;
      transition: all 0.12s;
    }
    .key-btn strong { display: block; font-size: 0.95rem; color: var(--text); }
    .key-btn span { font-size: 0.73rem; color: var(--muted); }
    .key-btn:hover { border-color: var(--teal); background: var(--teal-soft); }
    .key-btn.selected { border-color: var(--teal); background: var(--teal); }
    .key-btn.selected strong, .key-btn.selected span { color: #fff; }
    .btn {
      border: 1px solid transparent;
      border-radius: 9px;
      padding: 0.62rem 1rem;
      font-size: 0.88rem;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.15s;
    }
    .btn-teal { background: var(--teal); color: #fff; }
    .btn-teal:hover { background: var(--teal-dark); }
    .btn-ghost { background: #fff; border-color: var(--border); color: var(--text); }
    .btn-ghost:hover { background: #f8fafc; }
    .scenario-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.4rem; margin-top: 0.35rem; }
    .sc-btn {
      text-align: left;
      padding: 0.45rem 0.65rem;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #f8fafc;
      font-size: 0.79rem;
      font-weight: 600;
      color: #374151;
      cursor: pointer;
    }
    .sc-btn:hover { border-color: var(--teal); color: var(--teal-dark); background: var(--teal-soft); }
    .outcome-banner {
      border-radius: 11px;
      padding: 1rem 1.1rem;
      margin-bottom: 1rem;
      border: 1px solid var(--border);
      background: #f8fafc;
    }
    .outcome-banner.ok { background: #f0fdf4; border-color: #bbf7d0; }
    .outcome-banner.warn { background: #fffbeb; border-color: #fde68a; }
    .outcome-banner.info { background: #f0f9ff; border-color: #bae6fd; }
    .pill {
      display: inline-block;
      padding: 0.2rem 0.65rem;
      border-radius: 999px;
      font-size: 0.74rem;
      font-weight: 700;
      text-transform: uppercase;
    }
    .p-green { background: var(--green-bg); color: var(--green-fg); }
    .p-amber { background: var(--amber-bg); color: var(--amber-fg); }
    .p-blue { background: var(--blue-bg); color: var(--blue-fg); }
    .p-red { background: var(--red-bg); color: var(--red-fg); }
    .reason-text { margin: 0.5rem 0 0; font-size: 0.94rem; font-weight: 600; color: var(--text); }
    .steps-strip { display: flex; gap: 0.4rem; flex-wrap: wrap; margin-bottom: 1rem; }
    .step-tag { font-size: 0.74rem; font-weight: 600; padding: 0.22rem 0.55rem; border-radius: 6px; background: #f1f5f9; color: #64748b; }
    .step-tag.on { background: #0f172a; color: #fff; }
    .step-tag.alert { background: #d97706; color: #fff; }
    .details-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.5rem; margin-bottom: 1rem; }
    @media (max-width: 640px) { .details-row { grid-template-columns: repeat(2, 1fr); } }
    .detail-box { background: #f8fafc; border: 1px solid var(--border); border-radius: 8px; padding: 0.55rem 0.7rem; }
    .detail-k { font-size: 0.7rem; color: var(--muted); text-transform: uppercase; font-weight: 600; }
    .detail-v { font-size: 0.85rem; font-weight: 600; margin-top: 0.15rem; word-break: break-word; }
    .chat { display: flex; flex-direction: column; gap: 0.5rem; }
    .bubble { padding: 0.65rem 0.9rem; border-radius: 12px; font-size: 0.88rem; max-width: 88%; }
    .b-agent { background: var(--teal-soft); border: 1px solid #99f6e4; align-self: flex-start; }
    .b-customer { background: #f1f5f9; border: 1px solid var(--border); align-self: flex-end; }
    .b-system { background: var(--amber-bg); border: 1px solid #fde68a; align-self: center; font-size: 0.8rem; }
    .b-who { font-size: 0.68rem; font-weight: 700; color: var(--muted); text-transform: uppercase; margin-bottom: 0.12rem; }
    .tech-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; margin-top: 0.75rem; }
    @media (max-width: 860px) { .tech-grid { grid-template-columns: 1fr; } }
    .tech-col { background: #f8fafc; border: 1px solid var(--border); border-radius: 12px; padding: 0.9rem; }
    .tech-head { font-weight: 700; font-size: 0.95rem; margin-bottom: 0.65rem; display: flex; justify-content: space-between; align-items: center; }
    .slot-card { background: #fff; border: 1px solid var(--border); border-radius: 9px; padding: 0.65rem 0.75rem; margin-bottom: 0.5rem; }
    .slot-card.open { background: transparent; border-style: dashed; color: var(--muted); }
    .slot-time { font-size: 0.75rem; font-weight: 700; color: var(--teal-dark); }
    .slot-cust { font-weight: 600; font-size: 0.88rem; margin-top: 0.15rem; }
    .slot-meta { font-size: 0.78rem; color: var(--muted); }
    table { width: 100%; border-collapse: collapse; font-size: 0.86rem; }
    th, td { text-align: left; padding: 0.7rem 0.75rem; border-bottom: 1px solid var(--border); vertical-align: top; }
    th { font-size: 0.75rem; color: var(--muted); text-transform: uppercase; background: #f8fafc; }
    .empty { color: var(--muted); text-align: center; padding: 2.5rem 1rem; }
    .hidden { display: none; }
    details { margin-top: 0.85rem; }
    summary { font-size: 0.8rem; color: var(--muted); cursor: pointer; font-weight: 600; }
    pre { background: #0f172a; color: #e2e8f0; padding: 0.85rem; border-radius: 8px; font-size: 0.78rem; overflow-x: auto; }
  </style>
</head>
<body>
  <header class="header">
    <div class="header-inner">
      <div class="logo">
        <div class="logo-mark">Q</div>
        <div>QuickFix Voice AI</div>
      </div>
      <div class="tabs">
        <button class="tab active" id="tab-sim" onclick="showTab('sim')">Call Simulator</button>
        <button class="tab" id="tab-sched" onclick="showTab('sched'); loadSchedule();">Technician Board</button>
        <button class="tab" id="tab-tests" onclick="showTab('tests'); runTests();">8 Test Cases</button>
      </div>
      <div style="display:flex; gap:0.5rem;">
        <button class="btn btn-teal" onclick="runFullDay()">Simulate Full Day (10 Visits)</button>
        <button class="btn btn-ghost" onclick="resetDemo()">Reset</button>
      </div>
    </div>
  </header>

  <div class="wrap">
    <!-- TAB 1: Call Simulator -->
    <div id="view-sim" class="layout">
      <div class="card">
        <h2 class="card-title">Place Confirmation Call</h2>

        <span class="sub-label">1. Select Customer Visit</span>
        <select id="visit_id">
          <option value="VIS-101">VIS-101 &middot; Rohan Sharma (AC, 09:00-11:00)</option>
          <option value="VIS-102">VIS-102 &middot; Sunita Devi [Hindi] (Washing Machine, 09:00-11:00)</option>
          <option value="VIS-103">VIS-103 &middot; Ananya Iyer (Refrigerator, 11:00-13:00)</option>
          <option value="VIS-106">VIS-106 &middot; Deepak Malhotra (Washing Machine, 14:00-16:00)</option>
          <option value="VIS-108">VIS-108 &middot; Ramesh Yadav [Hindi] (RO Purifier, 16:00-18:00)</option>
        </select>

        <span class="sub-label">2. Customer Keypad Press</span>
        <div class="keypad" id="keypad">
          <button type="button" class="key-btn selected" data-val="1" onclick="pickKey('1')"><strong>1</strong><span>Confirm</span></button>
          <button type="button" class="key-btn" data-val="2" onclick="pickKey('2')"><strong>2</strong><span>Cancel</span></button>
          <button type="button" class="key-btn" data-val="3" onclick="pickKey('3')"><strong>3</strong><span>Reschedule</span></button>
          <button type="button" class="key-btn" data-val="7" onclick="pickKey('7')"><strong>7</strong><span>Wrong Key</span></button>
          <button type="button" class="key-btn" data-val="no_answer" onclick="pickKey('no_answer')" style="grid-column: span 2;"><strong>No Answer</strong><span>Call Timed Out</span></button>
        </div>

        <span class="sub-label">3. Customer Spoken / Text Reply</span>
        <textarea id="customer_reply" rows="3" placeholder="Type in English, Hindi, or Hinglish..."></textarea>

        <button class="btn btn-teal" style="width:100%; margin-top:0.85rem;" onclick="runCall()">Start Call</button>

        <span class="sub-label">Quick Demo Scenarios</span>
        <div class="scenario-grid">
          <button type="button" class="sc-btn" onclick="preset('VIS-101','1','AC is not cooling near Metro Gate 2, 9 to 11 AM.')">Confirm (English)</button>
          <button type="button" class="sc-btn" onclick="preset('VIS-102','1','मेरी वाशिंग मशीन स्पिन नहीं कर रही, हनुमान मंदिर के पास, 9 से 11 बजे।')">Hindi Reply</button>
          <button type="button" class="sc-btn" onclick="preset('VIS-101','1','Actually, I will not be home tomorrow.')">Cancel Reversal</button>
          <button type="button" class="sc-btn" onclick="preset('VIS-106','1','Come sometime after lunch, maybe.')">Unclear Slot</button>
          <button type="button" class="sc-btn" onclick="preset('VIS-108','1','There is a burning smell from my appliance!')">Burning Smell</button>
          <button type="button" class="sc-btn" onclick="preset('VIS-103','1','How much will the repair cost?')">Unknown Cost (RAG)</button>
          <button type="button" class="sc-btn" onclick="preset('VIS-101','1','Do not call me again.')">Do Not Call</button>
          <button type="button" class="sc-btn" onclick="preset('VIS-101','7','')">Wrong Key (7)</button>
        </div>
      </div>

      <div class="card">
        <div class="card-head">
          <h2 class="card-title">Call Outcome &amp; Conversation</h2>
          <span id="live-badge" style="font-size:0.78rem; color:var(--muted);">Ready</span>
        </div>
        <div id="result-area">
          <div class="empty">Pick a keypad option or click any <b>Quick Demo Scenario</b> on the left to watch the AI agents handle the call.</div>
        </div>
      </div>
    </div>

    <!-- TAB 2: Technician Schedule Board -->
    <div id="view-sched" class="card hidden">
      <div class="card-head">
        <div>
          <h2 class="card-title">Tomorrow's Technician Dispatch Board (2026-12-29)</h2>
          <div style="font-size:0.82rem; color:var(--muted);" id="sched-sub">3 Technicians &middot; 4 Time Slots Each &middot; Double-booking blocked by PostgreSQL</div>
        </div>
        <button class="btn btn-ghost" onclick="loadSchedule()">Refresh Board</button>
      </div>
      <div id="board-area"><div class="empty">Loading technician schedule...</div></div>
    </div>

    <!-- TAB 3: 8 Test Cases -->
    <div id="view-tests" class="card hidden">
      <div class="card-head">
        <div>
          <h2 class="card-title">8 Required PDF Test Cases</h2>
          <div style="font-size:0.82rem; color:var(--muted);">Automated verification of edge cases, safety handoff, RAG, and DNC</div>
        </div>
        <button class="btn btn-teal" onclick="runTests()">Re-run All 8</button>
      </div>
      <div id="tests-area"><div class="empty">Click to run all 8 test cases...</div></div>
    </div>
  </div>

  <script>
    let selectedKey = '1';
    const TECHS = [
      { id: 'TECH-01', name: 'Rajesh Kumar', skills: 'AC, Fridge, Washer' },
      { id: 'TECH-02', name: 'Amit Verma', skills: 'Microwave, Washer, Geyser' },
      { id: 'TECH-03', name: 'Suresh Patel', skills: 'AC, Fridge, RO Purifier' }
    ];
    const SLOTS = ['09:00-11:00', '11:00-13:00', '14:00-16:00', '16:00-18:00'];

    function pickKey(val) {
      selectedKey = val;
      document.querySelectorAll('.key-btn').forEach(b => b.classList.toggle('selected', b.dataset.val === val));
    }

    function showTab(name) {
      for (const t of ['sim', 'sched', 'tests']) {
        document.getElementById('tab-' + t).classList.toggle('active', t === name);
        document.getElementById('view-' + t).classList.toggle('hidden', t !== name);
      }
    }

    function preset(visitId, key, reply) {
      document.getElementById('visit_id').value = visitId;
      pickKey(key);
      document.getElementById('customer_reply').value = reply;
      document.getElementById('live-badge').textContent = 'Ready — click Start Call';
    }

    function esc(s) {
      return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
    }

    function pillFor(action, handoff) {
      if (handoff || action === 'human_handoff') return '<span class="pill p-amber">Human Handoff</span>';
      if (action === 'schedule_visit' || action === 'reschedule_visit') return '<span class="pill p-green">' + action.replace('_', ' ') + '</span>';
      if (action === 'cancel_and_promote_waitlist') return '<span class="pill p-blue">Cancelled &amp; Waitlist Promoted</span>';
      return '<span class="pill p-red">' + (action || 'Logged').replace(/_/g, ' ') + '</span>';
    }

    async function runCall() {
      const area = document.getElementById('result-area');
      document.getElementById('live-badge').textContent = 'Running...';
      area.innerHTML = '<div class="empty">Running LangGraph agents...</div>';

      const res = await fetch('/api/simulate-call', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          visit_id: document.getElementById('visit_id').value,
          dtmf_input: selectedKey,
          customer_reply: document.getElementById('customer_reply').value
        })
      });
      const data = await res.json();
      const dec = data.decision_result || {};
      const ext = data.extracted_details || {};
      document.getElementById('live-badge').textContent = data.visit_id + ' complete';

      const bannerCls = data.human_handoff ? 'warn' : (dec.action === 'cancel_and_promote_waitlist' ? 'info' : 'ok');

      let html = `
        <div class="steps-strip">
          <span class="step-tag on">1. Calling</span>
          <span class="step-tag ${data.extracted_details ? 'on' : ''}">2. Detail (AI)</span>
          <span class="step-tag ${data.rag_result ? 'on' : ''}">3. RAG FAQ</span>
          <span class="step-tag on">4. Decision</span>
          <span class="step-tag ${data.human_handoff ? 'alert' : ''}">5. Human Handoff</span>
        </div>
        <div class="outcome-banner ${bannerCls}">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem; flex-wrap:wrap;">
            ${pillFor(dec.action, data.human_handoff)}
            <span style="font-size:0.8rem; color:var(--muted);">Keypad: <b>${esc(data.calling_outcome)}</b></span>
          </div>
          <p class="reason-text">${esc(dec.one_line_reason || '')}</p>
        </div>
      `;

      if (Object.keys(ext).length) {
        html += `
          <div class="details-row">
            <div class="detail-box"><div class="detail-k">Problem</div><div class="detail-v">${esc(ext.appliance_problem || '—')}</div></div>
            <div class="detail-box"><div class="detail-k">Time Slot</div><div class="detail-v">${esc(ext.preferred_time_slot || '—')}</div></div>
            <div class="detail-box"><div class="detail-k">Language</div><div class="detail-v">${esc(ext.language || '—')}</div></div>
            <div class="detail-box"><div class="detail-k">Urgency</div><div class="detail-v">${esc(ext.urgency || 'normal')}</div></div>
          </div>
        `;
      }

      html += '<div class="chat">';
      for (const turn of (data.transcript || [])) {
        const cls = turn.speaker === 'agent' ? 'b-agent' : (turn.speaker === 'customer' ? 'b-customer' : 'b-system');
        html += `<div class="bubble ${cls}"><div class="b-who">${esc(turn.speaker)}</div>${esc(turn.text)}</div>`;
      }
      html += '</div>';
      html += `<details><summary>Technical JSON Output</summary><pre>${esc(JSON.stringify(data, null, 2))}</pre></details>`;
      area.innerHTML = html;
    }

    async function loadSchedule() {
      const board = document.getElementById('board-area');
      board.innerHTML = '<div class="empty">Loading technician board...</div>';
      const res = await fetch('/api/schedule');
      const data = await res.json();
      const list = data.schedule || [];

      let html = '<div class="tech-grid">';
      for (const t of TECHS) {
        const techRows = list.filter(x => x.technician_id === t.id);
        html += `<div class="tech-col"><div class="tech-head"><span>${t.id} &middot; ${t.name}</span><span style="font-size:0.74rem;color:var(--muted);">${techRows.length}/4</span></div>`;
        for (const slot of SLOTS) {
          const item = techRows.find(x => x.time_slot === slot);
          if (item) {
            const pill = item.source === 'waitlist_promoted'
              ? '<span class="pill p-blue" style="font-size:0.65rem;">Waitlist Promoted</span>'
              : '<span class="pill p-green" style="font-size:0.65rem;">Confirmed</span>';
            html += `
              <div class="slot-card">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                  <span class="slot-time">${slot}</span>${pill}
                </div>
                <div class="slot-cust">${esc(item.customer_name)}</div>
                <div class="slot-meta">${esc(item.appliance)} &middot; ${esc(item.landmark || '')}</div>
              </div>`;
          } else {
            html += `<div class="slot-card open"><div class="slot-time" style="color:var(--muted);">${slot}</div><div class="slot-meta">Open slot</div></div>`;
          }
        }
        html += '</div>';
      }
      html += '</div>';
      board.innerHTML = html;
    }

    async function runFullDay() {
      showTab('sched');
      const board = document.getElementById('board-area');
      board.innerHTML = '<div class="empty">Simulating all 10 visits, 3 technicians &amp; 4 waiting-list customers...</div>';
      await fetch('/api/run-full-day', { method: 'POST' });
      await loadSchedule();
    }

    async function runTests() {
      const area = document.getElementById('tests-area');
      area.innerHTML = '<div class="empty">Running all 8 test cases...</div>';
      const res = await fetch('/api/run-test-cases', { method: 'POST' });
      const data = await res.json();
      const rows = (data.results || []).map(r => `
        <tr>
          <td><b>${r.case_id}</b></td>
          <td>${esc(r.name)}</td>
          <td>${pillFor(r.decision?.action, r.human_handoff)}</td>
          <td>${esc(r.decision?.one_line_reason || '')}</td>
          <td><span class="pill ${r.passed ? 'p-green' : 'p-red'}">${r.passed ? 'PASS' : 'FAIL'}</span></td>
        </tr>
      `).join('');
      area.innerHTML = `<table><thead><tr><th>#</th><th>Customer Behaviour</th><th>Action</th><th>One-Line Reason</th><th>Status</th></tr></thead><tbody>${rows}</tbody></table>`;
    }

    async function resetDemo() {
      await fetch('/api/reset-demo', { method: 'POST' });
      document.getElementById('live-badge').textContent = 'Reset';
      document.getElementById('result-area').innerHTML = '<div class="empty">Database reset cleanly to 10 pending visits and 4 waiting-list customers.</div>';
      if (!document.getElementById('view-sched').classList.contains('hidden')) loadSchedule();
    }
  </script>
</body>
</html>"""
