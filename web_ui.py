"""Clean, zero-dependency HTML/CSS/JS dashboard served at GET / for Vercel."""

INDEX_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AuditGuard — Continuous Transaction Audit &amp; Compliance</title>
  <style>
    :root {
      --bg: #F8FAFC;
      --surface: #F1F5F9;
      --card: #FFFFFF;
      --text: #0F172A;
      --muted: #475569;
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
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      line-height: 1.45;
    }
    .container { max-width: 1280px; margin: 0 auto; padding: 1.5rem 1.25rem 3rem; }
    .masthead {
      border-bottom: 1px solid var(--border);
      padding-bottom: 1rem;
      margin-bottom: 1.25rem;
      display: flex;
      justify-content: space-between;
      align-items: flex-end;
      flex-wrap: wrap;
      gap: 1rem;
    }
    .eyebrow {
      font-size: 0.75rem;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: #1D4ED8;
      margin-bottom: 0.25rem;
    }
    h1 { margin: 0; font-size: 1.85rem; font-weight: 700; color: var(--text); }
    .subtitle { margin: 0.25rem 0 0; color: var(--muted); font-size: 0.95rem; }
    .toolbar {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 0.9rem 1rem;
      margin-bottom: 1.25rem;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.75rem;
    }
    button, .btn {
      background: var(--btn);
      color: #FFFFFF;
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 0.5rem 0.95rem;
      font-size: 0.88rem;
      font-weight: 600;
      cursor: pointer;
      text-decoration: none;
      display: inline-block;
    }
    button:hover, .btn:hover { background: var(--btn-hover); }
    input[type="file"], select, input[type="text"] {
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 0.45rem 0.6rem;
      background: var(--card);
      color: var(--text);
      font-size: 0.88rem;
    }
    .kpis {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
      gap: 0.9rem;
      margin-bottom: 1.25rem;
    }
    .kpi {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 0.9rem 1rem;
    }
    .kpi-label { font-size: 0.85rem; font-weight: 600; color: var(--muted); }
    .kpi-val {
      font-size: 1.7rem;
      font-weight: 700;
      color: var(--text);
      margin-top: 0.2rem;
      font-variant-numeric: tabular-nums;
    }
    .grid-2 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
      gap: 1rem;
      margin-bottom: 1.25rem;
    }
    .panel {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 1rem 1.1rem;
      margin-bottom: 1.25rem;
    }
    .panel h2 {
      margin: 0 0 0.85rem;
      font-size: 1.05rem;
      font-weight: 700;
      color: var(--text);
    }
    .bar-row {
      display: grid;
      grid-template-columns: 140px 1fr 80px;
      align-items: center;
      gap: 0.6rem;
      margin-bottom: 0.55rem;
      font-size: 0.88rem;
      font-weight: 600;
    }
    .bar-track {
      background: var(--surface);
      border-radius: 6px;
      height: 16px;
      overflow: hidden;
    }
    .bar-fill { height: 100%; border-radius: 6px; }
    .table-wrap { overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; font-size: 0.86rem; }
    th, td {
      text-align: left;
      padding: 0.55rem 0.65rem;
      border-bottom: 1px solid #E2E8F0;
      white-space: nowrap;
    }
    th { background: var(--surface); font-weight: 700; color: var(--text); }
    .badge {
      display: inline-block;
      padding: 0.15rem 0.5rem;
      border-radius: 999px;
      font-size: 0.75rem;
      font-weight: 700;
      color: #FFFFFF;
    }
    .b-Critical { background: var(--critical); }
    .b-High { background: var(--high); }
    .b-Moderate { background: var(--moderate); }
    .b-Low { background: var(--low); }
    .status-msg { font-size: 0.88rem; color: var(--muted); font-weight: 600; }
    .finding-box {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 0.9rem 1rem;
      margin-top: 0.75rem;
      white-space: pre-wrap;
      font-size: 0.88rem;
    }
  </style>
</head>
<body>
  <div class="container">
    <header class="masthead">
      <div>
        <div class="eyebrow">Internal Audit Workbench · Policy T&amp;E-2026.1</div>
        <h1>AuditGuard</h1>
        <p class="subtitle">Continuous Transaction Audit &amp; Compliance Review</p>
      </div>
      <div>
        <a class="btn" href="/docs" target="_blank" rel="noopener">API Docs</a>
      </div>
    </header>

    <div class="toolbar">
      <button id="btnDemo" type="button">Run Synthetic Demo Data</button>
      <label style="font-weight:600;font-size:0.88rem;">Upload CSV:
        <input id="csvInput" type="file" accept=".csv" />
      </label>
      <span id="statusText" class="status-msg">Ready</span>
    </div>

    <section class="kpis">
      <div class="kpi"><div class="kpi-label">Total Transactions</div><div id="kpiTotal" class="kpi-val">—</div></div>
      <div class="kpi"><div class="kpi-label">Flagged Transactions</div><div id="kpiFlagged" class="kpi-val">—</div></div>
      <div class="kpi"><div class="kpi-label">Amount at Risk</div><div id="kpiRiskAmt" class="kpi-val">—</div></div>
      <div class="kpi"><div class="kpi-label">Policy Breaches</div><div id="kpiBreaches" class="kpi-val">—</div></div>
      <div class="kpi"><div class="kpi-label">Critical Risk</div><div id="kpiCritical" class="kpi-val">—</div></div>
    </section>

    <section class="grid-2">
      <div class="panel">
        <h2>Transactions by Risk Level</h2>
        <div id="chartLevels"></div>
      </div>
      <div class="panel">
        <h2>Flagged Spending by Category ($)</h2>
        <div id="chartCategories"></div>
      </div>
    </section>

    <section class="panel">
      <h2>Prioritised Review Queue (Flagged Transactions)</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Transaction</th>
              <th>Date</th>
              <th>Department</th>
              <th>Category</th>
              <th>Merchant</th>
              <th>Amount</th>
              <th>Approval</th>
              <th>Score</th>
              <th>Level</th>
              <th>Drivers</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody id="txBody"></tbody>
        </table>
      </div>
    </section>

    <section class="panel">
      <h2>5-C Audit Finding Draft</h2>
      <div id="findingOutput" class="finding-box">Click "Draft Finding" on any flagged transaction above to generate a 5-C audit finding.</div>
    </section>
  </div>

  <script>
    const statusEl = document.getElementById("statusText");
    let currentRows = [];

    function esc(v) {
      return String(v ?? "").replace(/[&<>"']/g, s => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
      }[s]));
    }

    function generateDemoPayload(n = 80) {
      const depts = ["Sales", "Technology", "Operations", "Finance", "Risk"];
      const cats = ["Meal", "Travel", "Hardware", "Client Entertainment", "Software Subscription"];
      const merchants = ["Starbucks", "Hilton", "Delta Airlines", "VendorX", "Acme Tech", "Local Taxi"];
      const statuses = ["Approved", "Approved", "Approved", "Pending", "Rejected"];
      const rows = [];
      const base = new Date("2026-01-01T00:00:00Z").getTime();
      for (let i = 0; i < n; i++) {
        const cat = cats[i % cats.length];
        let amt = cat === "Meal" ? 35 + (i % 7) * 18 : cat === "Hardware" ? 900 + (i % 5) * 450 : 120 + (i % 9) * 65;
        if (i === 5) amt = 6400;
        if (i === 17) amt = 250;
        const d = new Date(base + (i * 3) * 86400000).toISOString().slice(0, 10);
        rows.push({
          Transaction_ID: "TX" + (100000 + i),
          Employee_ID: "E" + (1000 + (i % 18)),
          Department: depts[i % depts.length],
          Date: d,
          Category: cat,
          Amount_USD: Number(amt.toFixed(2)),
          Merchant: merchants[i % merchants.length],
          Approval_Status: statuses[i % statuses.length],
          Description: i === 12 ? "Client dinner with wine" : (cat + " expense")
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

    async function runAnalysis(transactions) {
      statusEl.textContent = "Analyzing transactions...";
      try {
        const resp = await fetch("/api/v1/analyze", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ transactions, contamination: 0.05 })
        });
        const data = await resp.json();
        if (!resp.ok) {
          statusEl.textContent = "Error: " + (data.detail?.message || data.detail || resp.statusText);
          return;
        }
        const s = data.summary;
        document.getElementById("kpiTotal").textContent = s.total;
        document.getElementById("kpiFlagged").textContent = s.flagged;
        document.getElementById("kpiRiskAmt").textContent = "$" + Number(s.amount_at_risk).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        document.getElementById("kpiBreaches").textContent = s.policy_breaches;
        document.getElementById("kpiCritical").textContent = s.critical;

        const levels = ["Critical", "High", "Moderate", "Low"];
        const levelColors = { Critical: "#DC2626", High: "#EA580C", Moderate: "#D97706", Low: "#64748B" };
        const counts = Object.fromEntries(levels.map(l => [l, 0]));
        const catTotals = {};
        data.transactions.forEach(t => {
          counts[t.risk_level] = (counts[t.risk_level] || 0) + 1;
          if (t.is_flagged) {
            catTotals[t.Category] = (catTotals[t.Category] || 0) + Number(t.Amount_USD || 0);
          }
        });
        renderBars("chartLevels", levels.map(l => ({ label: l, value: counts[l] || 0 })), l => levelColors[l], v => v);
        const catItems = Object.entries(catTotals).sort((a, b) => b[1] - a[1]).map(([label, value]) => ({ label, value }));
        renderBars("chartCategories", catItems.length ? catItems : [{ label: "None", value: 0 }], () => "#475569", v => "$" + Math.round(v).toLocaleString());

        currentRows = data.transactions.filter(t => t.is_flagged).sort((a, b) => b.risk_score - a.risk_score);
        document.getElementById("txBody").innerHTML = currentRows.map((t, idx) => `
          <tr>
            <td><strong>${esc(t.Transaction_ID)}</strong></td>
            <td>${esc(t.Date)}</td>
            <td>${esc(t.Department)}</td>
            <td>${esc(t.Category)}</td>
            <td>${esc(t.Merchant)}</td>
            <td>$${Number(t.Amount_USD).toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
            <td>${esc(t.Approval_Status)}</td>
            <td><strong>${esc(t.risk_score)}</strong></td>
            <td><span class="badge b-${esc(t.risk_level)}">${esc(t.risk_level)}</span></td>
            <td>${esc(t.risk_drivers || t.policy_reasons || "")}</td>
            <td><button type="button" onclick="draftFinding(${idx})">Draft Finding</button></td>
          </tr>
        `).join("");
        statusEl.textContent = `Loaded ${s.total} transactions (${s.flagged} flagged)`;
      } catch (err) {
        statusEl.textContent = "Request failed: " + err.message;
      }
    }

    window.draftFinding = function(idx) {
      const t = currentRows[idx];
      if (!t) return;
      const criteria = t.policy_citations || "Corporate expense control policy.";
      const text = [
        "Transaction: " + t.Transaction_ID + " (" + t.risk_level + " — Score " + t.risk_score + "/100)",
        "",
        "1. Criteria: " + criteria,
        "2. Condition: $" + Number(t.Amount_USD).toFixed(2) + " claimed for " + t.Category + " at " + t.Merchant + " (Approval: " + t.Approval_Status + ").",
        "3. Cause: " + (t.risk_drivers || "Missing pre-approval or threshold breach."),
        "4. Consequence: Potential unauthorized spend of $" + Number(t.Amount_USD).toFixed(2) + " and control non-compliance.",
        "5. Corrective Action: Require manager sign-off, itemized receipt verification, and enforce automated pre-approval controls."
      ].join("\\n");
      document.getElementById("findingOutput").textContent = text;
    };

    document.getElementById("btnDemo").addEventListener("click", () => runAnalysis(generateDemoPayload()));
    document.getElementById("csvInput").addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const text = await file.text();
      const rows = parseCsv(text);
      if (!rows.length) {
        statusEl.textContent = "CSV has no data rows.";
        return;
      }
      runAnalysis(rows);
    });

    runAnalysis(generateDemoPayload());
  </script>
</body>
</html>
"""
