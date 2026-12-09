"""AuditGuard Web UI matching the Streamlit workbench design, served at GET / for Vercel."""

INDEX_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AuditGuard: Continuous Audit &amp; Compliance Engine</title>
  <style>
    :root {
      --bg: #F8FAFC;
      --surface: #F1F5F9;
      --card: #FFFFFF;
      --text: #0F172A;
      --text-sec: #475569;
      --accent: #1D4ED8;
      --border: #CBD5E1;
      --btn: #475569;
      --btn-hover: #334155;
      --critical: #DC2626;
      --high: #EA580C;
      --moderate: #D97706;
      --low: #64748B;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
      line-height: 1.45;
    }
    .layout {
      display: grid;
      grid-template-columns: 290px 1fr;
      min-height: 100vh;
    }
    @media (max-width: 900px) {
      .layout { grid-template-columns: 1fr; }
      .sidebar { border-right: none; border-bottom: 1px solid var(--border); }
    }
    .sidebar {
      background: var(--surface);
      border-right: 1px solid var(--border);
      padding: 1.4rem 1.15rem 2rem;
    }
    .sidebar h2 {
      margin: 0 0 0.65rem;
      font-size: 1.1rem;
      font-weight: 700;
      color: var(--text);
    }
    .sidebar hr {
      border: none;
      border-top: 1px solid var(--border);
      margin: 1rem 0;
    }
    .side-label {
      display: block;
      font-size: 0.84rem;
      font-weight: 600;
      color: var(--text);
      margin: 0.65rem 0 0.3rem;
    }
    .side-caption {
      font-size: 0.8rem;
      color: var(--text-sec);
      margin: 0.3rem 0;
    }
    .policy-box {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 0.65rem 0.75rem;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.76rem;
      color: var(--text);
      white-space: pre-wrap;
    }
    .main {
      padding: 1.6rem 2rem 3rem;
      max-width: 1360px;
      width: 100%;
    }
    .masthead {
      padding: 0.15rem 0 1rem;
      margin-bottom: 1.1rem;
      border-bottom: 1px solid var(--border);
    }
    .eyebrow {
      font-size: 0.75rem;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--accent);
      margin-bottom: 0.25rem;
    }
    h1 { margin: 0; font-size: 1.85rem; font-weight: 700; color: var(--text); line-height: 1.2; }
    .subtitle { margin: 0.3rem 0 0; color: var(--text-sec); font-size: 0.95rem; }
    .radio-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 1.1rem;
      margin-bottom: 0.9rem;
      font-size: 0.92rem;
      font-weight: 600;
    }
    .radio-row label { display: inline-flex; align-items: center; gap: 0.4rem; cursor: pointer; }
    .upload-box {
      background: var(--card);
      border: 1px dashed var(--border);
      border-radius: 8px;
      padding: 0.85rem 1rem;
      margin-bottom: 1rem;
      display: none;
      align-items: center;
      gap: 1rem;
      flex-wrap: wrap;
    }
    details.expander {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 8px;
      margin-bottom: 1.15rem;
    }
    details.expander summary {
      background: var(--surface);
      padding: 0.65rem 0.9rem;
      font-weight: 600;
      font-size: 0.92rem;
      color: var(--text);
      cursor: pointer;
      border-radius: 8px;
    }
    details.expander[open] summary {
      border-bottom: 1px solid var(--border);
      border-radius: 8px 8px 0 0;
    }
    .expander-body { padding: 0.85rem 0.95rem; }
    .kpis-4 {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 0.9rem;
      margin-bottom: 1.1rem;
    }
    @media (max-width: 1050px) { .kpis-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    @media (max-width: 560px) { .kpis-4 { grid-template-columns: 1fr; } }
    .metric-card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 0.85rem 1rem;
    }
    .metric-label { font-size: 0.88rem; font-weight: 600; color: var(--text-sec); }
    .metric-val {
      font-size: 1.75rem;
      font-weight: 700;
      color: var(--text);
      margin-top: 0.2rem;
      font-variant-numeric: tabular-nums;
      letter-spacing: -0.01em;
    }
    h3.section-title {
      margin: 1rem 0 0.65rem;
      font-size: 1.2rem;
      font-weight: 700;
      color: var(--text);
    }
    .tabs {
      display: flex;
      gap: 1.5rem;
      border-bottom: 1px solid var(--border);
      margin: 1.25rem 0 1rem;
      flex-wrap: wrap;
    }
    .tab-btn {
      background: transparent !important;
      border: none !important;
      border-bottom: 2px solid transparent !important;
      border-radius: 0 !important;
      color: #334155 !important;
      font-weight: 600 !important;
      padding: 0.55rem 0.1rem !important;
      cursor: pointer;
      font-size: 0.94rem;
    }
    .tab-btn.active {
      color: var(--accent) !important;
      border-bottom-color: var(--accent) !important;
      font-weight: 700 !important;
    }
    .tab-panel { display: none; }
    .tab-panel.active { display: block; }
    button, .btn {
      background: var(--btn);
      color: #FFFFFF;
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 0.48rem 0.9rem;
      font-size: 0.86rem;
      font-weight: 600;
      cursor: pointer;
    }
    button:hover, .btn:hover { background: var(--btn-hover); }
    input[type="text"], input[type="date"], select, textarea {
      width: 100%;
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 0.45rem 0.6rem;
      background: var(--card);
      color: var(--text);
      font-size: 0.88rem;
      font-family: inherit;
    }
    .filters {
      display: grid;
      grid-template-columns: 1fr 1fr auto;
      gap: 0.85rem;
      align-items: end;
      margin-bottom: 0.8rem;
    }
    @media (max-width: 720px) { .filters { grid-template-columns: 1fr; } }
    .table-wrap {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 8px;
      overflow-x: auto;
    }
    table { width: 100%; border-collapse: collapse; font-size: 0.85rem; }
    th, td {
      text-align: left;
      padding: 0.55rem 0.7rem;
      border-bottom: 1px solid #E2E8F0;
      white-space: nowrap;
    }
    th { background: var(--surface); font-weight: 700; color: var(--text); }
    .progress-wrap {
      display: flex;
      align-items: center;
      gap: 0.45rem;
      min-width: 110px;
    }
    .progress-track {
      flex: 1;
      height: 8px;
      background: #E2E8F0;
      border-radius: 999px;
      overflow: hidden;
    }
    .progress-fill { height: 100%; background: var(--btn); }
    .grid-2 {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 1rem;
      margin-bottom: 1rem;
    }
    @media (max-width: 820px) { .grid-2 { grid-template-columns: 1fr; } }
    .panel {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 1rem 1.1rem;
      margin-bottom: 1rem;
    }
    .panel h4 { margin: 0 0 0.8rem; font-size: 1rem; font-weight: 700; color: var(--text); }
    .bar-row {
      display: grid;
      grid-template-columns: 145px 1fr 78px;
      align-items: center;
      gap: 0.6rem;
      margin-bottom: 0.6rem;
      font-size: 0.86rem;
      font-weight: 600;
    }
    .bar-track { background: var(--surface); border-radius: 6px; height: 18px; overflow: hidden; }
    .bar-fill { height: 100%; border-radius: 6px; }
    .badge {
      display: inline-block;
      padding: 0.14rem 0.5rem;
      border-radius: 999px;
      font-size: 0.75rem;
      font-weight: 700;
      color: #FFFFFF;
    }
    .b-Critical { background: var(--critical); }
    .b-High { background: var(--high); }
    .b-Moderate { background: var(--moderate); }
    .b-Low { background: var(--low); }
    .finding-box {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 0.9rem 1rem;
      margin-top: 0.75rem;
      white-space: pre-wrap;
      font-size: 0.88rem;
    }
    .btn-row { display: flex; flex-wrap: wrap; gap: 0.6rem; margin: 0.8rem 0; }
    .msg-ok {
      background: #ECFDF3;
      border: 1px solid #059669;
      color: #065F46;
      padding: 0.55rem 0.8rem;
      border-radius: 6px;
      font-size: 0.86rem;
      font-weight: 600;
      margin: 0.6rem 0;
    }
  </style>
</head>
<body>
  <div class="layout">
    <aside class="sidebar">
      <h2>Settings</h2>
      <div class="side-caption">Backend: Serverless API · Policy T&amp;E-2026.1</div>

      <label class="side-label" for="contamRange">Contamination / Anomaly Sensitivity: <span id="contamVal">0.05</span></label>
      <input id="contamRange" type="range" min="0.01" max="0.20" step="0.01" value="0.05" style="width:100%;" />

      <hr />
      <label class="side-label" for="reviewerInput">Reviewer / operator</label>
      <input id="reviewerInput" type="text" value="Demo Auditor" />

      <div style="margin-top:0.85rem;">
        <button id="btnDownloadSample" type="button" style="width:100%;">Download Sample CSV</button>
      </div>

      <hr />
      <h2>Policy (reference)</h2>
      <div class="policy-box">Policy Version: T&amp;E-2026.1
- TNE-001 (High): Meal cap: $50 per meal.
- TNE-002 (High): Hotel cap: $250 per night.
- TNE-003 (Critical): Alcohol: strictly prohibited on expense claims.
- TNE-004 (High): Hardware purchases require pre-approval.
- TNE-005 (High): Client entertainment must be pre-approved for amounts exceeding $300.</div>
      <div class="side-caption" style="margin-top:0.5rem;">Active ruleset: T&amp;E-2026.1</div>
    </aside>

    <main class="main">
      <div class="masthead">
        <div class="eyebrow">Internal Audit Workbench · Policy T&amp;E-2026.1</div>
        <h1>AuditGuard</h1>
        <p class="subtitle">Continuous Transaction Audit &amp; Compliance Review</p>
      </div>

      <div class="radio-row">
        <span>Data Source:</span>
        <label><input type="radio" name="dataSource" value="demo" checked /> Synthetic Demo Data</label>
        <label><input type="radio" name="dataSource" value="csv" /> Upload Transaction CSV</label>
        <span id="statusText" class="side-caption"></span>
      </div>

      <div id="uploadBox" class="upload-box">
        <strong style="font-size:0.88rem;">Upload transaction CSV (max 25 MB):</strong>
        <input id="csvInput" type="file" accept=".csv" />
      </div>

      <details class="expander">
        <summary>Data quality report</summary>
        <div class="expander-body">
          <div class="kpis-4" style="margin-bottom:0;">
            <div class="metric-card"><div class="metric-label">Source Rows</div><div id="qSource" class="metric-val">—</div></div>
            <div class="metric-card"><div class="metric-label">Valid Rows</div><div id="qValid" class="metric-val">—</div></div>
            <div class="metric-card"><div class="metric-label">Invalid Dates / Amounts</div><div id="qInvalid" class="metric-val">0</div></div>
            <div class="metric-card"><div class="metric-label">Duplicate Transaction Rows</div><div id="qDupes" class="metric-val">0</div></div>
          </div>
        </div>
      </details>

      <div class="kpis-4">
        <div class="metric-card"><div class="metric-label">Total Transactions</div><div id="kpiTotal" class="metric-val">—</div></div>
        <div class="metric-card"><div class="metric-label">Flagged Transactions</div><div id="kpiFlagged" class="metric-val">—</div></div>
        <div class="metric-card"><div class="metric-label">Isolation Anomalies</div><div id="kpiAnom" class="metric-val">—</div></div>
        <div class="metric-card"><div class="metric-label">Amount at Risk</div><div id="kpiRiskAmt" class="metric-val">—</div></div>
      </div>

      <h3 class="section-title">Audit Summary</h3>
      <div class="kpis-4">
        <div class="metric-card"><div class="metric-label">Weekend Claims</div><div id="kpiWeekend" class="metric-val">—</div></div>
        <div class="metric-card"><div class="metric-label">Pending / Rejected</div><div id="kpiPending" class="metric-val">—</div></div>
        <div class="metric-card"><div class="metric-label">Large Transactions</div><div id="kpiLarge" class="metric-val">—</div></div>
        <div class="metric-card"><div class="metric-label">Critical Risk</div><div id="kpiCritical" class="metric-val">—</div></div>
      </div>

      <div class="tabs">
        <button class="tab-btn active" type="button" data-tab="tab-tx">Transactions</button>
        <button class="tab-btn" type="button" data-tab="tab-anom">Anomaly Analysis</button>
        <button class="tab-btn" type="button" data-tab="tab-find">Audit Findings &amp; Export</button>
        <button class="tab-btn" type="button" data-tab="tab-cases">Cases &amp; Evidence</button>
      </div>

      <section id="tab-tx" class="tab-panel active">
        <h3 class="section-title" style="margin-top:0;">Prioritised Review Queue</h3>
        <div class="filters">
          <div>
            <label class="side-label" style="margin-top:0;">Risk level</label>
            <select id="filterLevel">
              <option value="ALL">All Levels (Critical, High, Moderate, Low)</option>
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Moderate">Moderate</option>
              <option value="Low">Low</option>
            </select>
          </div>
          <div>
            <label class="side-label" style="margin-top:0;">Department</label>
            <select id="filterDept"><option value="ALL">All Departments</option></select>
          </div>
          <label style="display:inline-flex;align-items:center;gap:0.4rem;font-weight:600;font-size:0.88rem;padding-bottom:0.45rem;">
            <input id="filterFlagged" type="checkbox" checked /> Flagged only
          </label>
        </div>
        <div class="side-caption" style="margin-bottom:0.6rem;">Policy version: T&amp;E-2026.1. Monitoring alerts and policy breaches are labelled separately.</div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Transaction_ID</th><th>Employee_ID</th><th>Department</th><th>Date</th>
                <th>Category</th><th>Amount_USD</th><th>Merchant</th><th>Approval_Status</th>
                <th>Risk score</th><th>Risk level</th><th>Policy breaches</th><th>Risk drivers</th>
              </tr>
            </thead>
            <tbody id="txBody"></tbody>
          </table>
        </div>
      </section>

      <section id="tab-anom" class="tab-panel">
        <h3 class="section-title" style="margin-top:0;">Risk &amp; Anomaly Overview</h3>
        <div class="grid-2">
          <div class="panel">
            <h4>Transactions by Risk Level</h4>
            <div id="chartLevels"></div>
          </div>
          <div class="panel">
            <h4>Flagged Spending by Category ($)</h4>
            <div id="chartCategories"></div>
          </div>
        </div>
        <h3 class="section-title">Rule Flags Breakdown</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Transaction_ID</th><th>risk_level</th><th>risk_score</th><th>risk_drivers</th>
                <th>Category</th><th>Amount_USD</th><th>Merchant</th><th>Approval_Status</th><th>policy_rule_ids</th>
              </tr>
            </thead>
            <tbody id="flagsBody"></tbody>
          </table>
        </div>
      </section>

      <section id="tab-find" class="tab-panel">
        <h3 class="section-title" style="margin-top:0;">Generate Findings &amp; Export</h3>
        <label class="side-label" style="margin-top:0;">Flagged Transaction</label>
        <select id="findingSelect" style="max-width:340px;margin-bottom:0.85rem;"></select>
        <div class="kpis-4">
          <div class="metric-card"><div class="metric-label">Amount</div><div id="fAmt" class="metric-val">—</div></div>
          <div class="metric-card"><div class="metric-label">Risk Score</div><div id="fScore" class="metric-val">—</div></div>
          <div class="metric-card"><div class="metric-label">Category</div><div id="fCat" class="metric-val">—</div></div>
          <div class="metric-card"><div class="metric-label">Approval</div><div id="fApp" class="metric-val">—</div></div>
        </div>
        <div id="fDetails" class="side-caption" style="font-size:0.88rem;color:var(--text);"></div>
        <div class="btn-row">
          <button id="btnGenOne" type="button">Generate Audit Finding</button>
          <button id="btnGenAll" type="button">Generate Findings for All Flagged</button>
          <button id="btnResetFindings" type="button">Reset Findings</button>
          <button id="btnExportMd" type="button">Export Audit Workpaper (Markdown)</button>
          <button id="btnExportCsv" type="button">Export Findings (CSV)</button>
        </div>
        <div id="findingsList"></div>
      </section>

      <section id="tab-cases" class="tab-panel">
        <h3 class="section-title" style="margin-top:0;">Persistent Cases &amp; Evidence</h3>
        <div class="side-caption" style="margin-bottom:0.8rem;">Cases retain an immutable transaction snapshot, policy version, custody history, and evidence integrity hash.</div>
        <div class="btn-row" style="align-items:center;">
          <select id="caseTxSelect" style="max-width:320px;"></select>
          <button id="btnCreateCase" type="button">Create / Open Case</button>
        </div>
        <div id="caseMsg"></div>
        <div class="table-wrap" style="margin-top:0.75rem;">
          <table>
            <thead>
              <tr>
                <th>case_id</th><th>transaction_id</th><th>risk_level</th><th>risk_score</th>
                <th>status</th><th>assigned_to</th><th>due_date</th><th>policy_rule_ids</th>
              </tr>
            </thead>
            <tbody id="casesBody"></tbody>
          </table>
        </div>
      </section>
    </main>
  </div>

  <script>
    let allTx = [];
    let flaggedTx = [];
    let findings = [];

    function esc(v) {
      return String(v ?? "").replace(/[&<>"']/g, s => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
      }[s]));
    }

    function generateDemoPayload(n = 200) {
      const depts = ["Sales", "Technology", "Operations", "Finance", "Risk"];
      const cats = ["Meal", "Travel", "Client Entertainment", "Software Subscription", "Hardware"];
      const merchants = ["Delta Airlines", "Hilton", "Starbucks", "Amazon", "Local Taxi", "VendorX", "Acme Tech"];
      const statuses = ["Approved", "Approved", "Approved", "Approved", "Pending", "Rejected"];
      const rows = [];
      const base = new Date("2026-01-01T00:00:00Z").getTime();
      for (let i = 0; i < n; i++) {
        const cat = cats[i % cats.length];
        let amt = cat === "Meal" ? 25 + (i % 7) * 14 : cat === "Hardware" ? 850 + (i % 5) * 420 : 110 + (i % 9) * 58;
        if (i === 11 || i === 99) amt = 7850 + (i * 13);
        if (i === 42) amt = 250;
        const d = new Date(base + (i % 340) * 86400000).toISOString().slice(0, 10);
        rows.push({
          Transaction_ID: "TX" + (100000 + i),
          Employee_ID: "E" + (1000 + (i % 45)),
          Department: depts[i % depts.length],
          Date: d,
          Category: cat,
          Amount_USD: Number(amt.toFixed(2)),
          Merchant: merchants[i % merchants.length],
          Approval_Status: statuses[i % statuses.length],
          Description: i === 24 ? "Client dinner with wine" : (cat + " expense")
        });
      }
      return rows;
    }

    function parseCsv(text) {
      const lines = text.trim().split(/\\r?\\n/).filter(Boolean);
      if (lines.length < 2) return [];
      const headers = lines[0].split(",").map(h => h.trim().replace(/^"|"$/g, ""));
      return lines.slice(1).map(line => {
        const vals = line.split(",").map(v => v.trim().replace(/^"|"$/g, ""));
        const obj = {};
        headers.forEach((h, idx) => { obj[h] = vals[idx] ?? ""; });
        return obj;
      });
    }

    function renderBars(containerId, items, colorFn, fmtFn) {
      const el = document.getElementById(containerId);
      const max = Math.max(1, ...items.map(i => i.value));
      el.innerHTML = items.map(i => {
        const pct = Math.round((i.value / max) * 100);
        return `<div class="bar-row">
          <div>${esc(i.label)}</div>
          <div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:${colorFn(i.label)}"></div></div>
          <div style="text-align:right;font-variant-numeric:tabular-nums;">${esc(fmtFn(i.value))}</div>
        </div>`;
      }).join("");
    }

    function renderQueue() {
      const lvl = document.getElementById("filterLevel").value;
      const dept = document.getElementById("filterDept").value;
      const onlyFlagged = document.getElementById("filterFlagged").checked;
      const rows = allTx.filter(t =>
        (lvl === "ALL" || t.risk_level === lvl) &&
        (dept === "ALL" || t.Department === dept) &&
        (!onlyFlagged || t.is_flagged)
      ).sort((a, b) => b.risk_score - a.risk_score);

      document.getElementById("txBody").innerHTML = rows.map(t => `
        <tr>
          <td><strong>${esc(t.Transaction_ID)}</strong></td>
          <td>${esc(t.Employee_ID)}</td>
          <td>${esc(t.Department)}</td>
          <td>${esc(t.Date)}</td>
          <td>${esc(t.Category)}</td>
          <td>$${Number(t.Amount_USD).toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
          <td>${esc(t.Merchant)}</td>
          <td>${esc(t.Approval_Status)}</td>
          <td>
            <div class="progress-wrap">
              <div class="progress-track"><div class="progress-fill" style="width:${Math.min(100, t.risk_score)}%"></div></div>
              <span><strong>${esc(t.risk_score)}</strong></span>
            </div>
          </td>
          <td><span class="badge b-${esc(t.risk_level)}">${esc(t.risk_level)}</span></td>
          <td>${esc(t.policy_breaches)}</td>
          <td>${esc(t.risk_drivers || "")}</td>
        </tr>
      `).join("");
    }

    function renderSelectedFindingCard() {
      const txId = document.getElementById("findingSelect").value;
      const t = flaggedTx.find(x => x.Transaction_ID === txId);
      if (!t) return;
      document.getElementById("fAmt").textContent = "$" + Number(t.Amount_USD).toLocaleString(undefined, { minimumFractionDigits: 2 });
      document.getElementById("fScore").textContent = `${t.risk_score}/100 (${t.risk_level})`;
      document.getElementById("fCat").textContent = t.Category;
      document.getElementById("fApp").textContent = t.Approval_Status;
      document.getElementById("fDetails").innerHTML =
        `<strong>Employee:</strong> ${esc(t.Employee_ID)} · <strong>Department:</strong> ${esc(t.Department)} · <strong>Date:</strong> ${esc(t.Date)} · <strong>Merchant:</strong> ${esc(t.Merchant)}` +
        (t.policy_rule_ids ? `<br/><strong>Policy Breaches:</strong> ${esc(t.policy_rule_ids)} — ${esc(t.policy_reasons)}` : "") +
        (t.risk_drivers ? `<br/><strong>Risk Drivers:</strong> ${esc(t.risk_drivers)}` : "");
    }

    function build5C(t) {
      const criteria = t.policy_citations || "Expense policy limit or approval requirement breached.";
      return [
        "## Criteria\\n" + criteria,
        "## Condition\\nTransaction " + t.Transaction_ID + " charged $" + Number(t.Amount_USD).toFixed(2) + " for " + t.Category + " at " + t.Merchant + " (Approval: " + t.Approval_Status + ").",
        "## Cause\\nLack of manager approval or vendor pre-approval; possible user misunderstanding of policy.",
        "## Consequence\\nPotential unauthorized spending of $" + Number(t.Amount_USD).toFixed(2) + ", reputational and regulatory risk if repetitive or large.",
        "## Corrective Action\\nRequire manager review/approval; enforce pre-approval controls and staff policy training."
      ].join("\\n\\n");
    }

    function renderFindings() {
      const box = document.getElementById("findingsList");
      box.innerHTML = findings.map(f => `
        <div class="finding-box"><strong>Transaction ${esc(f.Transaction_ID)}</strong><br/>${esc(f.finding_text)}</div>
      `).join("");
    }

    function downloadText(filename, content, mime) {
      const blob = new Blob([content], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    }

    async function loadCases() {
      try {
        const resp = await fetch("/api/v1/cases");
        if (!resp.ok) return;
        const data = await resp.json();
        document.getElementById("casesBody").innerHTML = (data.cases || []).map(c => `
          <tr>
            <td><strong>${esc(c.case_id)}</strong></td>
            <td>${esc(c.transaction_id)}</td>
            <td><span class="badge b-${esc(c.risk_level)}">${esc(c.risk_level)}</span></td>
            <td>${esc(c.risk_score)}</td>
            <td>${esc(c.status)}</td>
            <td>${esc(c.assigned_to || "Unassigned")}</td>
            <td>${esc(c.due_date)}</td>
            <td>${esc(c.policy_rule_ids)}</td>
          </tr>
        `).join("");
      } catch (_) {}
    }

    async function runAnalysis(transactions) {
      const contam = Number(document.getElementById("contamRange").value || 0.05);
      document.getElementById("statusText").textContent = "Running analysis...";
      try {
        const resp = await fetch("/api/v1/analyze", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ transactions, contamination: contam })
        });
        const data = await resp.json();
        if (!resp.ok) {
          document.getElementById("statusText").textContent = "Error: " + (data.detail?.message || data.detail || resp.statusText);
          return;
        }
        allTx = data.transactions || [];
        flaggedTx = allTx.filter(t => t.is_flagged).sort((a, b) => b.risk_score - a.risk_score);
        const s = data.summary;

        document.getElementById("qSource").textContent = s.total;
        document.getElementById("qValid").textContent = s.total;
        document.getElementById("kpiTotal").textContent = s.total;
        document.getElementById("kpiFlagged").textContent = s.flagged;
        document.getElementById("kpiAnom").textContent = s.isolation_anomalies ?? 0;
        document.getElementById("kpiRiskAmt").textContent = "$" + Number(s.amount_at_risk).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        document.getElementById("kpiWeekend").textContent = s.weekend_claims ?? 0;
        document.getElementById("kpiPending").textContent = s.pending_or_rejected ?? 0;
        document.getElementById("kpiLarge").textContent = s.large_amounts ?? 0;
        document.getElementById("kpiCritical").textContent = s.critical ?? 0;

        const depts = [...new Set(allTx.map(t => t.Department))].sort();
        const deptSel = document.getElementById("filterDept");
        deptSel.innerHTML = `<option value="ALL">All Departments</option>` + depts.map(d => `<option value="${esc(d)}">${esc(d)}</option>`).join("");

        renderQueue();

        const levels = ["Critical", "High", "Moderate", "Low"];
        const levelColors = { Critical: "#DC2626", High: "#EA580C", Moderate: "#D97706", Low: "#64748B" };
        const counts = Object.fromEntries(levels.map(l => [l, 0]));
        const catTotals = {};
        allTx.forEach(t => {
          counts[t.risk_level] = (counts[t.risk_level] || 0) + 1;
          if (t.is_flagged) catTotals[t.Category] = (catTotals[t.Category] || 0) + Number(t.Amount_USD || 0);
        });
        renderBars("chartLevels", levels.map(l => ({ label: l, value: counts[l] || 0 })), l => levelColors[l], v => v);
        const catItems = Object.entries(catTotals).sort((a, b) => b[1] - a[1]).map(([label, value]) => ({ label, value }));
        renderBars("chartCategories", catItems.length ? catItems : [{ label: "None", value: 0 }], () => "#475569", v => "$" + Math.round(v).toLocaleString());

        document.getElementById("flagsBody").innerHTML = flaggedTx.map(t => `
          <tr>
            <td><strong>${esc(t.Transaction_ID)}</strong></td>
            <td><span class="badge b-${esc(t.risk_level)}">${esc(t.risk_level)}</span></td>
            <td>${esc(t.risk_score)}</td>
            <td>${esc(t.risk_drivers || "")}</td>
            <td>${esc(t.Category)}</td>
            <td>$${Number(t.Amount_USD).toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
            <td>${esc(t.Merchant)}</td>
            <td>${esc(t.Approval_Status)}</td>
            <td>${esc(t.policy_rule_ids || "")}</td>
          </tr>
        `).join("");

        const opts = flaggedTx.map(t => `<option value="${esc(t.Transaction_ID)}">${esc(t.Transaction_ID)} (${esc(t.risk_level)} · ${esc(t.risk_score)})</option>`).join("");
        document.getElementById("findingSelect").innerHTML = opts;
        document.getElementById("caseTxSelect").innerHTML = opts;
        renderSelectedFindingCard();
        document.getElementById("statusText").textContent = `Loaded ${s.total} transactions (${s.flagged} flagged)`;
      } catch (err) {
        document.getElementById("statusText").textContent = "Request failed: " + err.message;
      }
    }

    document.querySelectorAll(".tab-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
        document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
        btn.classList.add("active");
        document.getElementById(btn.dataset.tab).classList.add("active");
        if (btn.dataset.tab === "tab-cases") loadCases();
      });
    });

    document.querySelectorAll('input[name="dataSource"]').forEach(r => {
      r.addEventListener("change", () => {
        const isCsv = document.querySelector('input[name="dataSource"]:checked').value === "csv";
        document.getElementById("uploadBox").style.display = isCsv ? "flex" : "none";
        if (!isCsv) runAnalysis(generateDemoPayload(200));
      });
    });

    document.getElementById("contamRange").addEventListener("input", e => {
      document.getElementById("contamVal").textContent = Number(e.target.value).toFixed(2);
    });
    document.getElementById("contamRange").addEventListener("change", () => {
      if (allTx.length) runAnalysis(allTx);
    });

    ["filterLevel", "filterDept", "filterFlagged"].forEach(id => {
      document.getElementById(id).addEventListener("change", renderQueue);
    });

    document.getElementById("findingSelect").addEventListener("change", renderSelectedFindingCard);

    document.getElementById("btnGenOne").addEventListener("click", () => {
      const txId = document.getElementById("findingSelect").value;
      const t = flaggedTx.find(x => x.Transaction_ID === txId);
      if (!t) return;
      const idx = findings.findIndex(f => f.Transaction_ID === txId);
      const entry = { Transaction_ID: txId, finding_text: build5C(t) };
      if (idx >= 0) findings[idx] = entry; else findings.push(entry);
      renderFindings();
    });

    document.getElementById("btnGenAll").addEventListener("click", () => {
      flaggedTx.forEach(t => {
        if (!findings.some(f => f.Transaction_ID === t.Transaction_ID)) {
          findings.push({ Transaction_ID: t.Transaction_ID, finding_text: build5C(t) });
        }
      });
      renderFindings();
    });

    document.getElementById("btnResetFindings").addEventListener("click", () => {
      findings = [];
      renderFindings();
    });

    document.getElementById("btnExportMd").addEventListener("click", () => {
      const md = "# AuditGuard Audit Workpaper\\n\\n" + findings.map(f => `## Transaction ${f.Transaction_ID}\\n\\n${f.finding_text}\\n\\n---`).join("\\n\\n");
      downloadText("auditguard_workpaper.md", md, "text/markdown");
    });

    document.getElementById("btnExportCsv").addEventListener("click", () => {
      const rows = [["Transaction_ID", "finding_text"], ...findings.map(f => [f.Transaction_ID, f.finding_text.replace(/"/g, '""')])];
      const csv = rows.map(r => r.map(c => `"${c}"`).join(",")).join("\\n");
      downloadText("auditguard_findings.csv", csv, "text/csv");
    });

    document.getElementById("btnDownloadSample").addEventListener("click", () => {
      const sample = generateDemoPayload(20);
      const headers = Object.keys(sample[0]);
      const csv = [headers.join(","), ...sample.map(r => headers.map(h => `"${String(r[h]).replace(/"/g, '""')}"`).join(","))].join("\\n");
      downloadText("sample_transactions.csv", csv, "text/csv");
    });

    document.getElementById("btnCreateCase").addEventListener("click", async () => {
      const txId = document.getElementById("caseTxSelect").value;
      const t = flaggedTx.find(x => x.Transaction_ID === txId);
      if (!t) return;
      const actor = document.getElementById("reviewerInput").value || "Demo Auditor";
      const resp = await fetch("/api/v1/cases", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ transaction: t, actor })
      });
      const data = await resp.json();
      document.getElementById("caseMsg").innerHTML = resp.ok
        ? `<div class="msg-ok">Case ${esc(data.case_id)} is available for review.</div>`
        : `<div class="side-caption">Could not create case: ${esc(data.detail || resp.statusText)}</div>`;
      loadCases();
    });

    document.getElementById("csvInput").addEventListener("change", async e => {
      const file = e.target.files[0];
      if (!file) return;
      const rows = parseCsv(await file.text());
      if (!rows.length) {
        document.getElementById("statusText").textContent = "CSV has no data rows.";
        return;
      }
      runAnalysis(rows);
    });

    runAnalysis(generateDemoPayload(200));
  </script>
</body>
</html>
"""
