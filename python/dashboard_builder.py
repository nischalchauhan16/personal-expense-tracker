"""Build the interactive, minimal canadaspends-styled Expense & Budget Manager web app.

Generates docs/dashboard_preview.html and docs/index.html with embedded verified
data from data/processed/* plus full client-side management (add/edit/delete
transactions, inline re-categorisation, live budget editing, CSV import/export,
quarantine inspection, and localStorage persistence).
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Personal Expense &amp; Budget Manager — Project No. 9</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,600;0,6..72,700;1,6..72,400&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    :root {
      --canvas: #FAF9F5;
      --surface: #FFFFFF;
      --surface-muted: #F4F2EC;
      --ink: #272727;
      --ink-muted: #4A5565;
      --border: #E5E7EB;
      --border-strong: #CBD5E1;
      --accent-red: #932F2F;
      --accent-red-soft: #FDF2F2;
      --teal: #335B6B;
      --teal-soft: #EFF6F8;
      --slate: #364153;
      --neutral: #A9A79F;
      --soft-blue: #BEDBFF;
      --warn: #B45309;
      --warn-soft: #FEF3C7;
      --radius: 4px;
      --font-sans: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
      --font-serif: 'Newsreader', Georgia, serif;
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }

    body {
      background: var(--canvas);
      color: var(--ink);
      font-family: var(--font-serif);
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
    }

    /* Sticky Editorial Masthead */
    .masthead {
      position: sticky;
      top: 0;
      z-index: 40;
      background: var(--surface);
      border-bottom: 1px solid var(--border);
    }
    .masthead-inner {
      max-width: 1180px;
      margin: 0 auto;
      padding: 12px 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      flex-wrap: wrap;
    }
    .brand-group { display: flex; flex-direction: column; gap: 2px; }
    .eyebrow {
      font-family: var(--font-sans);
      font-size: 0.68rem;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--accent-red);
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .status-dot {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      color: var(--teal);
      font-weight: 600;
      letter-spacing: 0.02em;
      text-transform: none;
    }
    .status-dot::before {
      content: "";
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: var(--teal);
    }
    .brand-title {
      font-family: var(--font-sans);
      font-size: 1.2rem;
      font-weight: 700;
      letter-spacing: -0.02em;
      color: var(--ink);
    }

    .actions-bar {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }

    /* Buttons */
    .btn {
      font-family: var(--font-sans);
      font-size: 0.8rem;
      font-weight: 600;
      padding: 7px 13px;
      border-radius: var(--radius);
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      cursor: pointer;
      transition: border-color 0.15s, background 0.15s, color 0.15s;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .btn:hover { border-color: var(--ink); background: var(--canvas); }
    .btn-primary {
      background: var(--ink);
      color: var(--surface);
      border-color: var(--ink);
    }
    .btn-primary:hover { background: #141414; border-color: #141414; }
    .btn-accent {
      background: var(--accent-red);
      color: var(--surface);
      border-color: var(--accent-red);
    }
    .btn-accent:hover { background: #7A2525; border-color: #7A2525; }
    .btn-sm { padding: 4px 9px; font-size: 0.74rem; }
    .btn-ghost { border-color: transparent; background: transparent; color: var(--ink-muted); }
    .btn-ghost:hover { background: var(--surface-muted); color: var(--ink); border-color: transparent; }

    /* Navigation Tabs */
    .nav-strip {
      max-width: 1180px;
      margin: 0 auto;
      padding: 0 24px;
      display: flex;
      gap: 4px;
      border-top: 1px solid var(--border);
      overflow-x: auto;
    }
    .tab-btn {
      font-family: var(--font-sans);
      font-size: 0.82rem;
      font-weight: 600;
      color: var(--ink-muted);
      background: transparent;
      border: none;
      border-bottom: 2px solid transparent;
      padding: 10px 14px;
      cursor: pointer;
      white-space: nowrap;
      display: inline-flex;
      align-items: center;
      gap: 7px;
    }
    .tab-btn:hover { color: var(--ink); }
    .tab-btn.active {
      color: var(--ink);
      border-bottom-color: var(--accent-red);
    }
    .tab-pill {
      font-size: 0.68rem;
      font-weight: 700;
      padding: 1px 6px;
      border-radius: 3px;
      background: var(--surface-muted);
      color: var(--ink-muted);
    }
    .tab-pill.alert { background: var(--accent-red-soft); color: var(--accent-red); }

    /* Main Container */
    .container {
      max-width: 1180px;
      margin: 0 auto;
      padding: 22px 24px 72px;
    }
    .view-section { display: none; }
    .view-section.active { display: block; }

    /* Filter Row */
    .filter-row {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      align-items: flex-end;
      padding: 14px 16px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      margin-bottom: 18px;
    }
    .field { display: flex; flex-direction: column; gap: 4px; min-width: 150px; }
    .field.grow { flex: 1; min-width: 200px; }
    .field label {
      font-family: var(--font-sans);
      font-size: 0.72rem;
      font-weight: 600;
      color: var(--ink-muted);
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }
    select, input[type="text"], input[type="number"], input[type="date"], textarea {
      font-family: var(--font-sans);
      font-size: 0.85rem;
      padding: 7px 10px;
      border: 1px solid var(--border);
      border-radius: var(--radius);
      background: var(--canvas);
      color: var(--ink);
      outline: none;
      width: 100%;
    }
    select:focus, input:focus, textarea:focus {
      border-color: var(--teal);
      background: var(--surface);
    }

    /* Cards & Typography */
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 18px 20px;
    }
    .panel-header {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 14px;
    }
    .panel-title {
      font-family: var(--font-sans);
      font-size: 1rem;
      font-weight: 700;
      color: var(--ink);
      letter-spacing: -0.01em;
    }
    .panel-sub {
      font-size: 0.86rem;
      color: var(--ink-muted);
      margin-top: 2px;
    }

    /* KPI Row */
    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 14px;
      margin-bottom: 18px;
    }
    .kpi-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-top: 3px solid var(--teal);
      border-radius: var(--radius);
      padding: 15px 18px;
    }
    .kpi-card.danger { border-top-color: var(--accent-red); cursor: pointer; }
    .kpi-card.danger:hover { background: #FFFDFC; border-color: var(--border-strong); border-top-color: var(--accent-red); }
    .kpi-label {
      font-family: var(--font-sans);
      font-size: 0.72rem;
      font-weight: 700;
      color: var(--ink-muted);
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }
    .kpi-value {
      font-family: var(--font-serif);
      font-size: 1.8rem;
      font-weight: 700;
      color: var(--ink);
      margin: 5px 0 4px;
      line-height: 1.15;
      font-variant-numeric: tabular-nums;
    }
    .kpi-value.accent { color: var(--accent-red); }
    .kpi-note {
      font-family: var(--font-sans);
      font-size: 0.76rem;
      color: var(--ink-muted);
    }
    .mini-bar-track {
      height: 5px;
      background: var(--surface-muted);
      border-radius: 2px;
      margin-top: 8px;
      overflow: hidden;
    }
    .mini-bar-fill {
      height: 100%;
      background: var(--teal);
      transition: width 0.25s ease;
    }
    .mini-bar-fill.over { background: var(--accent-red); }

    /* Charts Grid */
    .charts-grid {
      display: grid;
      grid-template-columns: 1.02fr 1.35fr;
      gap: 16px;
      margin-bottom: 18px;
    }
    .pie-wrap {
      display: flex;
      align-items: center;
      gap: 20px;
      flex-wrap: wrap;
    }
    .donut-box { position: relative; width: 200px; height: 200px; flex-shrink: 0; }
    .donut-center {
      position: absolute;
      inset: 0;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      pointer-events: none;
      text-align: center;
    }
    .donut-center-label {
      font-family: var(--font-sans);
      font-size: 0.66rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--ink-muted);
    }
    .donut-center-val {
      font-family: var(--font-serif);
      font-size: 1.05rem;
      font-weight: 700;
      color: var(--ink);
    }
    .legend {
      flex: 1;
      min-width: 200px;
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .legend-item {
      font-family: var(--font-sans);
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 0.8rem;
      padding: 5px 8px;
      border-radius: var(--radius);
      cursor: pointer;
      border: 1px solid transparent;
    }
    .legend-item:hover { background: var(--canvas); border-color: var(--border); }
    .legend-item.active { background: #EFF6FF; border-color: var(--soft-blue); font-weight: 600; }
    .swatch {
      width: 9px;
      height: 9px;
      border-radius: 2px;
      display: inline-block;
      margin-right: 8px;
    }

    /* Budget Utilisation Horizontal Bars (canadaspends report bar style) */
    .util-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px 24px;
    }
    .util-row {
      padding: 8px 10px;
      border-radius: var(--radius);
      border: 1px solid var(--border);
      background: var(--canvas);
    }
    .util-top {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      font-family: var(--font-sans);
      font-size: 0.82rem;
      margin-bottom: 6px;
    }
    .util-name { font-weight: 600; color: var(--ink); }
    .util-nums { font-size: 0.76rem; color: var(--ink-muted); font-variant-numeric: tabular-nums; }
    .util-track {
      height: 8px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 2px;
      overflow: hidden;
    }
    .util-fill { height: 100%; background: var(--teal); transition: width 0.25s ease; }
    .util-fill.warn { background: var(--warn); }
    .util-fill.breach { background: var(--accent-red); }

    /* Dark Analytical Stage (from DESIGN.md) */
    .dark-stage {
      background: var(--ink);
      color: var(--surface);
      border-radius: var(--radius);
      padding: 20px 22px;
      margin: 18px 0;
    }
    .dark-stage .panel-title { color: var(--surface); }
    .dark-stage .panel-sub { color: #D1D5DB; }

    /* Tables */
    .table-wrap { overflow-x: auto; }
    table {
      width: 100%;
      border-collapse: collapse;
      font-family: var(--font-sans);
      font-size: 0.82rem;
    }
    th, td {
      text-align: left;
      padding: 9px 10px;
      border-bottom: 1px solid var(--border);
      vertical-align: middle;
    }
    th {
      font-size: 0.71rem;
      font-weight: 700;
      color: var(--ink-muted);
      text-transform: uppercase;
      letter-spacing: 0.04em;
      user-select: none;
    }
    th.sortable { cursor: pointer; }
    th.sortable:hover { color: var(--ink); }
    tbody tr:hover { background: var(--canvas); }
    .dark-stage th { color: #9CA3AF; border-bottom-color: #3F3F46; }
    .dark-stage td { border-bottom-color: #3F3F46; color: #F3F4F6; }
    .dark-stage tbody tr:hover { background: #323232; }
    .num { text-align: right; font-variant-numeric: tabular-nums; }

    /* Badges */
    .badge {
      display: inline-block;
      padding: 2px 7px;
      border-radius: var(--radius);
      font-family: var(--font-sans);
      font-size: 0.68rem;
      font-weight: 700;
      letter-spacing: 0.03em;
      text-transform: uppercase;
    }
    .badge-breach { background: var(--accent-red-soft); color: var(--accent-red); border: 1px solid #E5B4B4; }
    .badge-warning { background: var(--warn-soft); color: var(--warn); border: 1px solid #FCD34D; }
    .badge-ok { background: var(--teal-soft); color: var(--teal); border: 1px solid #B7D1DC; }
    .badge-none { background: var(--surface-muted); color: var(--ink-muted); border: 1px solid var(--border); }

    .dark-stage .badge-breach { background: rgba(147,47,47,0.3); color: #FCA5A5; border-color: var(--accent-red); }
    .dark-stage .badge-warning { background: rgba(180,83,9,0.28); color: #FCD34D; border-color: #D97706; }
    .dark-stage .badge-ok { background: rgba(51,91,107,0.35); color: #BAE6FD; border-color: var(--teal); }
    .dark-stage .badge-none { background: rgba(255,255,255,0.08); color: #D1D5DB; border-color: #52525B; }

    .inline-select {
      padding: 4px 6px;
      font-size: 0.78rem;
      width: auto;
      min-width: 130px;
      background: var(--surface);
    }
    .inline-select.uncat {
      border-color: #E5B4B4;
      background: var(--accent-red-soft);
      color: var(--accent-red);
      font-weight: 600;
    }

    .budget-input {
      width: 120px;
      text-align: right;
      padding: 5px 8px;
      font-variant-numeric: tabular-nums;
    }

    /* Empty & Helper States */
    .empty-state {
      padding: 30px 20px;
      text-align: center;
      border: 1px dashed var(--border-strong);
      border-radius: var(--radius);
      color: var(--ink-muted);
      background: var(--canvas);
      font-family: var(--font-sans);
      font-size: 0.86rem;
    }
    .source-note {
      font-family: var(--font-sans);
      font-size: 0.74rem;
      color: var(--ink-muted);
      margin-top: 12px;
    }

    /* Pagination */
    .pager {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-top: 14px;
      font-family: var(--font-sans);
      font-size: 0.78rem;
      color: var(--ink-muted);
      flex-wrap: wrap;
      gap: 10px;
    }

    /* Tooltip */
    .chart-tooltip {
      position: fixed;
      z-index: 90;
      pointer-events: none;
      background: var(--ink);
      color: var(--surface);
      padding: 7px 11px;
      border-radius: var(--radius);
      font-family: var(--font-sans);
      font-size: 0.76rem;
      line-height: 1.4;
      display: none;
      border: 1px solid #3F3F46;
    }

    /* Modal */
    .modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(23, 23, 23, 0.45);
      z-index: 80;
      display: none;
      align-items: center;
      justify-content: center;
      padding: 20px;
    }
    .modal-backdrop.open { display: flex; }
    .modal {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      width: 100%;
      max-width: 520px;
      padding: 22px 24px;
    }
    .modal-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 14px;
      padding-bottom: 10px;
      border-bottom: 1px solid var(--border);
    }
    .form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
    .form-full { grid-column: 1 / -1; }
    .modal-foot {
      display: flex;
      justify-content: flex-end;
      gap: 8px;
      margin-top: 18px;
      padding-top: 12px;
      border-top: 1px solid var(--border);
    }
    .auto-cat-hint {
      font-family: var(--font-sans);
      font-size: 0.74rem;
      color: var(--teal);
      margin-top: 4px;
    }

    /* Toast */
    .toast {
      position: fixed;
      bottom: 20px;
      right: 20px;
      z-index: 100;
      background: var(--ink);
      color: var(--surface);
      font-family: var(--font-sans);
      font-size: 0.82rem;
      font-weight: 500;
      padding: 10px 16px;
      border-radius: var(--radius);
      display: none;
      border-left: 3px solid var(--soft-blue);
    }

    .pill-toggle {
      font-family: var(--font-sans);
      font-size: 0.76rem;
      font-weight: 600;
      padding: 6px 11px;
      border-radius: var(--radius);
      border: 1px solid var(--border);
      background: var(--canvas);
      color: var(--ink-muted);
      cursor: pointer;
    }
    .pill-toggle.active {
      background: var(--accent-red-soft);
      border-color: #E5B4B4;
      color: var(--accent-red);
    }

    .seg-group {
      display: inline-flex;
      border: 1px solid var(--border);
      border-radius: var(--radius);
      overflow: hidden;
    }
    .seg-btn {
      font-family: var(--font-sans);
      font-size: 0.73rem;
      font-weight: 600;
      padding: 4px 10px;
      border: none;
      background: var(--canvas);
      color: var(--ink-muted);
      cursor: pointer;
    }
    .seg-btn.active { background: var(--ink); color: var(--surface); }

    @media (max-width: 900px) {
      .kpi-grid { grid-template-columns: repeat(2, 1fr); }
      .charts-grid { grid-template-columns: 1fr; }
      .util-grid { grid-template-columns: 1fr; }
    }
    @media (max-width: 560px) {
      .kpi-grid { grid-template-columns: 1fr; }
      .form-grid { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>

  <!-- Masthead -->
  <header class="masthead">
    <div class="masthead-inner">
      <div class="brand-group">
        <div class="eyebrow">
          <span>Project No. 9 · Finance &amp; PL/SQL Analytics</span>
          <span class="status-dot" id="reconStatusPill">Reconciled · 0.00 Variance</span>
        </div>
        <div class="brand-title">Personal Expense &amp; Budget Manager</div>
      </div>
      <div class="actions-bar">
        <button class="btn btn-primary" id="openAddModalBtn" type="button">+ Add Transaction</button>
        <button class="btn" id="openImportModalBtn" type="button">Import CSV</button>
        <button class="btn" id="exportCsvBtn" type="button">Export CSV</button>
        <button class="btn btn-ghost" id="resetDataBtn" type="button" title="Restore original sample dataset">Reset Sample</button>
      </div>
    </div>
    <nav class="nav-strip" role="tablist">
      <button class="tab-btn active" data-tab="overview" type="button">Overview Dashboard</button>
      <button class="tab-btn" data-tab="transactions" type="button">
        Transactions Ledger <span class="tab-pill" id="tabTxnCount">0</span>
      </button>
      <button class="tab-btn" data-tab="budgets" type="button">
        Budget Manager <span class="tab-pill alert" id="tabBreachCount">0</span>
      </button>
      <button class="tab-btn" data-tab="quality" type="button">
        Data Quality &amp; Quarantine <span class="tab-pill" id="tabQuarCount">0</span>
      </button>
    </nav>
  </header>

  <main class="container">

    <!-- ================= TAB 1: OVERVIEW DASHBOARD ================= -->
    <section class="view-section active" id="tab-overview">
      <div class="filter-row">
        <div class="field">
          <label for="monthFilter">Month</label>
          <select id="monthFilter"><option value="ALL">All Months</option></select>
        </div>
        <div class="field">
          <label for="catFilter">Category</label>
          <select id="catFilter"><option value="ALL">All Categories</option></select>
        </div>
        <div class="field">
          <label for="typeFilter">Transaction Type</label>
          <select id="typeFilter">
            <option value="ALL">All (Expense + Refund)</option>
            <option value="EXPENSE">Expenses Only</option>
            <option value="REFUND">Refunds Only</option>
          </select>
        </div>
        <div class="field grow">
          <label for="overviewSearch">Search Merchant / ID</label>
          <input type="text" id="overviewSearch" placeholder="e.g. SWIGGY, AMAZON, TXN-2026..." />
        </div>
        <button class="btn" id="resetFiltersBtn" type="button">Clear Filters</button>
      </div>

      <!-- KPI Cards -->
      <div class="kpi-grid">
        <div class="card kpi-card">
          <div class="kpi-label">Total Net Spend</div>
          <div class="kpi-value" id="kpiSpend">—</div>
          <div class="kpi-note" id="kpiSpendNote">—</div>
        </div>
        <div class="card kpi-card">
          <div class="kpi-label">Configured Budget</div>
          <div class="kpi-value" id="kpiBudget">—</div>
          <div class="kpi-note" id="kpiBudgetNote">Active category-month limit</div>
        </div>
        <div class="card kpi-card">
          <div class="kpi-label">Budget Utilisation</div>
          <div class="kpi-value" id="kpiUtil">—</div>
          <div class="kpi-note" id="kpiRefundNote">—</div>
          <div class="mini-bar-track"><div class="mini-bar-fill" id="kpiUtilBar" style="width:0%"></div></div>
        </div>
        <div class="card kpi-card danger" id="kpiBreachCard" title="Click to open Budget Manager">
          <div class="kpi-label">PL/SQL Budget Breaches</div>
          <div class="kpi-value accent" id="kpiBreach">—</div>
          <div class="kpi-note" id="kpiUncatNote">—</div>
        </div>
      </div>

      <!-- Charts Row -->
      <div class="charts-grid">
        <div class="card">
          <div class="panel-header">
            <div>
              <div class="panel-title">Category Spend Breakdown</div>
              <div class="panel-sub">Click any slice or legend row to drill down.</div>
            </div>
          </div>
          <div class="pie-wrap" id="pieContainer"></div>
          <div class="source-note">Source: FACT_TRANSACTIONS × DIM_CATEGORY · Uncategorised explicitly retained.</div>
        </div>

        <div class="card">
          <div class="panel-header">
            <div>
              <div class="panel-title">Monthly Spending Trend</div>
              <div class="panel-sub">Net monthly spend vs configured budget. Hover points for details.</div>
            </div>
            <div class="seg-group">
              <button class="seg-btn active" data-chart-mode="line" type="button">Line</button>
              <button class="seg-btn" data-chart-mode="bar" type="button">Bar</button>
            </div>
          </div>
          <div id="trendContainer"></div>
          <div class="source-note">Month-end boundary dates (e.g. Jan 31, Feb 28, Mar 31) map strictly without UTC shift.</div>
        </div>
      </div>

      <!-- Category Budget Utilisation Bars -->
      <div class="card">
        <div class="panel-header">
          <div>
            <div class="panel-title">Category Budget Utilisation</div>
            <div class="panel-sub">Live spend vs configured limit for the selected scope.</div>
          </div>
          <button class="btn btn-sm" id="jumpBudgetsBtn" type="button">Manage Budgets →</button>
        </div>
        <div class="util-grid" id="utilGrid"></div>
      </div>

      <!-- Dark Analytical Stage -->
      <div class="dark-stage">
        <div class="panel-header">
          <div>
            <div class="panel-title">PL/SQL Budget Breach Status Monitor</div>
            <div class="panel-sub">Live evaluation mirroring Oracle procedure <code>PR_CHECK_MONTHLY_BUDGETS</code>. Click a row to inspect transactions.</div>
          </div>
        </div>
        <div class="table-wrap" id="breachTableWrap"></div>
      </div>

      <!-- Preview Drill-Down Ledger -->
      <div class="card">
        <div class="panel-header">
          <div>
            <div class="panel-title">Filtered Transaction Drill-Down</div>
            <div class="panel-sub" id="overviewLedgerSub">—</div>
          </div>
          <button class="btn btn-sm" id="viewAllTxnsBtn" type="button">Open Full Ledger →</button>
        </div>
        <div class="table-wrap" id="overviewLedgerWrap"></div>
      </div>
    </section>

    <!-- ================= TAB 2: FULL TRANSACTIONS LEDGER ================= -->
    <section class="view-section" id="tab-transactions">
      <div class="filter-row">
        <div class="field">
          <label for="ledgerMonth">Month</label>
          <select id="ledgerMonth"><option value="ALL">All Months</option></select>
        </div>
        <div class="field">
          <label for="ledgerCat">Category</label>
          <select id="ledgerCat"><option value="ALL">All Categories</option></select>
        </div>
        <div class="field">
          <label for="ledgerType">Type</label>
          <select id="ledgerType">
            <option value="ALL">All</option>
            <option value="EXPENSE">EXPENSE</option>
            <option value="REFUND">REFUND</option>
          </select>
        </div>
        <div class="field grow">
          <label for="ledgerSearch">Search Description / ID / Source Ref</label>
          <input type="text" id="ledgerSearch" placeholder="Filter rows..." />
        </div>
        <button class="pill-toggle" id="uncatOnlyBtn" type="button">Uncategorised Only</button>
      </div>

      <div class="card">
        <div class="panel-header">
          <div>
            <div class="panel-title">Manage Transactions &amp; Re-Categorise</div>
            <div class="panel-sub">Change any transaction's category inline (great for resolving <code>Uncategorised</code> merchants) or remove test entries.</div>
          </div>
          <button class="btn btn-primary btn-sm" id="ledgerAddBtn" type="button">+ Add Transaction</button>
        </div>
        <div class="table-wrap" id="fullLedgerWrap"></div>
        <div class="pager" id="ledgerPager"></div>
      </div>
    </section>

    <!-- ================= TAB 3: BUDGET MANAGER ================= -->
    <section class="view-section" id="tab-budgets">
      <div class="filter-row">
        <div class="field">
          <label for="budgetMonthSelect">Editing Month</label>
          <select id="budgetMonthSelect"></select>
        </div>
        <div style="display:flex; gap:8px; align-items:center; margin-left:auto;">
          <button class="btn" id="applyAllMonthsBtn" type="button">Apply These Limits to All Months</button>
        </div>
      </div>

      <div class="card">
        <div class="panel-header">
          <div>
            <div class="panel-title">Monthly Category Budgets &amp; Live PL/SQL Breach Check</div>
            <div class="panel-sub">Adjust any budget below to immediately recalculate utilisation %, variance, and breach flags across the dashboard.</div>
          </div>
        </div>
        <div class="table-wrap" id="budgetManagerWrap"></div>
        <div class="source-note">PL/SQL Thresholds: <strong>BREACH</strong> (&gt; 100% of budget) · <strong>WARNING</strong> (85%–100%) · <strong>WITHIN_BUDGET</strong> (&lt; 85%).</div>
      </div>
    </section>

    <!-- ================= TAB 4: DATA QUALITY & IMPORT ================= -->
    <section class="view-section" id="tab-quality">
      <div class="kpi-grid">
        <div class="card kpi-card">
          <div class="kpi-label">Validated Transactions</div>
          <div class="kpi-value" id="dqValidCnt">—</div>
          <div class="kpi-note">Active in star schema</div>
        </div>
        <div class="card kpi-card danger">
          <div class="kpi-label">Quarantined Rows</div>
          <div class="kpi-value accent" id="dqQuarCnt">—</div>
          <div class="kpi-note">Isolated, never silently dropped</div>
        </div>
        <div class="card kpi-card">
          <div class="kpi-label">Retained Refunds</div>
          <div class="kpi-value" id="dqRefundCnt">—</div>
          <div class="kpi-note" id="dqRefundAmt">—</div>
        </div>
        <div class="card kpi-card">
          <div class="kpi-label">Uncategorised Retained</div>
          <div class="kpi-value" id="dqUncatCnt">—</div>
          <div class="kpi-note">Resolve in Transactions Ledger</div>
        </div>
      </div>

      <div class="card" style="margin-bottom: 18px;">
        <div class="panel-header">
          <div>
            <div class="panel-title">Monthly Source-to-Dashboard Reconciliation</div>
            <div class="panel-sub">Verifies Net Spend = Gross Expense − Retained Refunds for every calendar month.</div>
          </div>
          <button class="btn btn-sm" id="qualityImportBtn" type="button">Import Another CSV</button>
        </div>
        <div class="table-wrap" id="reconTableWrap"></div>
      </div>

      <div class="card">
        <div class="panel-header">
          <div>
            <div class="panel-title">Quarantined Records Audit Log</div>
            <div class="panel-sub">Rows rejected during CSV ingestion due to duplicate IDs, invalid dates (e.g. Feb 30), or invalid/zero amounts.</div>
          </div>
        </div>
        <div class="table-wrap" id="quarantineTableWrap"></div>
      </div>
    </section>

  </main>

  <!-- Floating Chart Tooltip -->
  <div class="chart-tooltip" id="chartTooltip"></div>

  <!-- Add Transaction Modal -->
  <div class="modal-backdrop" id="addModal">
    <div class="modal" role="dialog" aria-modal="true" aria-labelledby="addModalTitle">
      <div class="modal-head">
        <div class="panel-title" id="addModalTitle">Add New Transaction</div>
        <button class="btn btn-sm btn-ghost" id="closeAddModalBtn" type="button">✕</button>
      </div>
      <form id="addTxnForm">
        <div class="form-grid">
          <div class="field">
            <label for="txnDateInput">Transaction Date</label>
            <input type="date" id="txnDateInput" required />
          </div>
          <div class="field">
            <label for="txnTypeInput">Transaction Type</label>
            <select id="txnTypeInput">
              <option value="EXPENSE">EXPENSE (+ Outflow)</option>
              <option value="REFUND">REFUND (- Offset)</option>
            </select>
          </div>
          <div class="field form-full">
            <label for="txnDescInput">Merchant / Description</label>
            <input type="text" id="txnDescInput" placeholder="e.g. SWIGGY DINNER, UBER RIDE, LOCAL SHOP..." required />
            <div class="auto-cat-hint" id="autoCatHint">Auto-category preview: Uncategorised</div>
          </div>
          <div class="field">
            <label for="txnAmtInput">Amount (INR)</label>
            <input type="number" id="txnAmtInput" step="0.01" min="0.01" placeholder="450.00" required />
          </div>
          <div class="field">
            <label for="txnCatInput">Category</label>
            <select id="txnCatInput"></select>
          </div>
        </div>
        <div class="modal-foot">
          <button class="btn" id="cancelAddModalBtn" type="button">Cancel</button>
          <button class="btn btn-primary" type="submit">Save Transaction</button>
        </div>
      </form>
    </div>
  </div>

  <!-- Import CSV Modal -->
  <div class="modal-backdrop" id="importModal">
    <div class="modal" role="dialog" aria-modal="true" aria-labelledby="importModalTitle">
      <div class="modal-head">
        <div class="panel-title" id="importModalTitle">Import Expense CSV</div>
        <button class="btn btn-sm btn-ghost" id="closeImportModalBtn" type="button">✕</button>
      </div>
      <div style="display:flex; flex-direction:column; gap:12px;">
        <p style="font-family:var(--font-sans); font-size:0.82rem; color:var(--ink-muted);">
          Upload or paste CSV rows with columns: <code>transaction_id, transaction_date, description, amount, transaction_type</code>.
          Validates mixed dates, preserves refunds, tags unmapped rows as <code>Uncategorised</code>, and quarantines invalid rows.
        </p>
        <div class="field">
          <label for="csvFileInput">Choose .CSV File</label>
          <input type="file" id="csvFileInput" accept=".csv,text/csv" />
        </div>
        <div class="field">
          <label for="csvPasteInput">Or Paste CSV Rows</label>
          <textarea id="csvPasteInput" rows="6" placeholder="transaction_id,transaction_date,description,amount,transaction_type&#10;TXN-NEW-01,2026-06-30,ZOMATO LATE ORDER,640.00,expense&#10;TXN-NEW-02,30/06/2026,UNKNOWN KIOSK 55,310.00,expense&#10;TXN-NEW-03,2026-02-30,BAD DATE ROW,200.00,expense"></textarea>
        </div>
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
          <button class="btn btn-sm" id="loadSampleCsvBtn" type="button">Load Test-Case Snippet</button>
          <label style="font-family:var(--font-sans); font-size:0.78rem; display:flex; align-items:center; gap:6px; color:var(--ink-muted);">
            <input type="checkbox" id="replaceModeChk" /> Replace existing transactions
          </label>
        </div>
      </div>
      <div class="modal-foot">
        <button class="btn" id="cancelImportModalBtn" type="button">Cancel</button>
        <button class="btn btn-primary" id="runImportBtn" type="button">Process &amp; Import CSV</button>
      </div>
    </div>
  </div>

  <div class="toast" id="toast"></div>

  <script>
    const INITIAL_DATA = __PAYLOAD_JSON__;
    const STORAGE_KEY = 'p9_expense_manager_v1';

    const CATEGORY_KEYWORDS = [
      ['Groceries', ['BIGBASKET', 'DMART', 'BLINKIT', 'RELIANCE SMART', 'GROCERY', 'SUPERMARKET']],
      ['Dining & Food', ['SWIGGY', 'ZOMATO', 'STARBUCKS', 'CAFE', 'DINNER', 'RESTAURANT']],
      ['Transport', ['UBER', 'OLA', 'METRO RAIL', 'FUEL', 'HPCL', 'PETROL']],
      ['Utilities', ['BESCOM', 'ELECTRICITY', 'AIRTEL', 'BROADBAND', 'GAS', 'INDANE', 'JIO']],
      ['Shopping', ['AMAZON', 'FLIPKART', 'MYNTRA', 'DECATHLON', 'APPAREL', 'RETAIL']],
      ['Healthcare', ['APOLLO', 'PHARMACY', '1MG', 'MEDICINE', 'CLINIC', 'HEALTH']],
      ['Entertainment', ['PVR', 'CINEMA', 'BOOKMYSHOW', 'EVENT', 'BOWLING']],
      ['Subscriptions', ['NETFLIX', 'SPOTIFY', 'YOUTUBE', 'ICLOUD', 'SUBSCRIPTION']]
    ];

    const PALETTE = ['#335B6B', '#364153', '#5B7C8A', '#7A6F66', '#4A6B78', '#64748B', '#475569', '#8C887E'];
    const fmtINR = (n) => '₹' + Number(n || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

    // Load or initialize persistent application state
    function loadState() {
      try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (raw) {
          const parsed = JSON.parse(raw);
          if (parsed && Array.isArray(parsed.transactions) && Array.isArray(parsed.budgets)) {
            return parsed;
          }
        }
      } catch (e) {}
      return structuredClone(INITIAL_DATA);
    }

    let STATE = loadState();
    let ACTIVE_TAB = 'overview';
    let CHART_MODE = 'line';
    let LEDGER_PAGE = 1;
    let LEDGER_SORT = { col: 'full_date', dir: 'desc' };
    let UNCAT_ONLY = false;
    let MANUAL_CATEGORY_TOUCHED = false;

    function saveState() {
      try { localStorage.setItem(STORAGE_KEY, JSON.stringify(STATE)); } catch (e) {}
    }

    function showToast(msg) {
      const t = document.getElementById('toast');
      t.textContent = msg;
      t.style.display = 'block';
      clearTimeout(window.__toastTimer);
      window.__toastTimer = setTimeout(() => { t.style.display = 'none'; }, 2800);
    }

    function autoCategorise(desc) {
      const upper = String(desc || '').trim().toUpperCase();
      for (const [cat, kws] of CATEGORY_KEYWORDS) {
        if (kws.some(k => upper.includes(k))) return cat;
      }
      return 'Uncategorised';
    }

    function getAllMonths() {
      const s = new Set(STATE.months || []);
      STATE.transactions.forEach(t => s.add(t.year_month));
      STATE.budgets.forEach(b => s.add(b.year_month));
      return [...s].sort();
    }

    // Live PL/SQL-equivalent budget evaluation engine
    function evaluateBudgets() {
      const months = getAllMonths();
      const budgetMap = new Map();
      STATE.budgets.forEach(b => {
        budgetMap.set(`${b.year_month}::${b.category_name}`, Number(b.budget_amount || 0));
      });

      const spendMap = new Map();
      STATE.transactions.forEach(t => {
        const key = `${t.year_month}::${t.category_name}`;
        spendMap.set(key, (spendMap.get(key) || 0) + Number(t.net_amount || 0));
      });

      const results = [];
      months.forEach(ym => {
        STATE.categories.forEach(cat => {
          const key = `${ym}::${cat}`;
          const actual = Number((spendMap.get(key) || 0).toFixed(2));
          const limit = Number((budgetMap.get(key) || 0).toFixed(2));
          if (actual === 0 && limit === 0) return;
          const variance = Number((actual - limit).toFixed(2));
          const util = limit > 0 ? Number(((actual / limit) * 100).toFixed(2)) : 0;
          const breachFlag = (limit > 0 && actual > limit) ? 'Y' : 'N';
          let status = 'WITHIN_BUDGET';
          if (limit <= 0) status = 'NO_BUDGET';
          else if (actual > limit) status = 'BREACH';
          else if (util >= 85) status = 'WARNING';
          results.push({
            year_month: ym,
            category_name: cat,
            actual_net_spend: actual,
            budget_amount: limit,
            variance_amount: variance,
            utilisation_pct: util,
            breach_flag: breachFlag,
            status_label: status
          });
        });
      });
      return results;
    }

    function populateDropdowns() {
      const months = getAllMonths();
      const syncSelect = (id, opts, allLabel) => {
        const el = document.getElementById(id);
        const prev = el.value;
        el.innerHTML = allLabel ? `<option value="ALL">${allLabel}</option>` : '';
        opts.forEach(o => {
          const op = document.createElement('option');
          op.value = o; op.textContent = o;
          el.appendChild(op);
        });
        if ([...el.options].some(o => o.value === prev)) el.value = prev;
      };

      syncSelect('monthFilter', months, 'All Months (Jan–Jun 2026)');
      syncSelect('catFilter', STATE.categories, 'All Categories');
      syncSelect('ledgerMonth', months, 'All Months');
      syncSelect('ledgerCat', STATE.categories, 'All Categories');
      syncSelect('budgetMonthSelect', months, null);
      syncSelect('txnCatInput', STATE.categories, null);
    }

    function renderAll() {
      populateDropdowns();
      const evaluatedBudgets = evaluateBudgets();
      const totalBreaches = evaluatedBudgets.filter(b => b.breach_flag === 'Y').length;

      document.getElementById('tabTxnCount').textContent = STATE.transactions.length;
      document.getElementById('tabBreachCount').textContent = totalBreaches;
      document.getElementById('tabQuarCount').textContent = (STATE.quarantined || []).length;

      renderOverview(evaluatedBudgets);
      renderFullLedger();
      renderBudgetManager(evaluatedBudgets);
      renderDataQuality();
    }

    function renderOverview(evaluatedBudgets) {
      const mVal = document.getElementById('monthFilter').value;
      const cVal = document.getElementById('catFilter').value;
      const tVal = document.getElementById('typeFilter').value;
      const qVal = document.getElementById('overviewSearch').value.trim().toUpperCase();

      const txns = STATE.transactions.filter(t =>
        (mVal === 'ALL' || t.year_month === mVal) &&
        (cVal === 'ALL' || t.category_name === cVal) &&
        (tVal === 'ALL' || t.transaction_type === tVal) &&
        (!qVal || t.description_clean.toUpperCase().includes(qVal) || t.transaction_id.toUpperCase().includes(qVal))
      );

      const scopedBudgets = evaluatedBudgets.filter(b =>
        (mVal === 'ALL' || b.year_month === mVal) &&
        (cVal === 'ALL' || b.category_name === cVal)
      );

      const netSpend = txns.reduce((s, t) => s + Number(t.net_amount), 0);
      const refundTotal = txns.filter(t => t.transaction_type === 'REFUND').reduce((s, t) => s + Number(t.gross_amount), 0);
      const uncatCount = txns.filter(t => t.category_name === 'Uncategorised').length;
      const totalBudget = scopedBudgets.reduce((s, b) => s + b.budget_amount, 0);
      const breachCount = scopedBudgets.filter(b => b.breach_flag === 'Y').length;
      const utilPct = totalBudget > 0 ? (netSpend / totalBudget) * 100 : 0;

      document.getElementById('kpiSpend').textContent = fmtINR(netSpend);
      document.getElementById('kpiSpendNote').textContent = `${txns.length} transactions in view`;
      document.getElementById('kpiBudget').textContent = totalBudget > 0 ? fmtINR(totalBudget) : 'N/A';
      document.getElementById('kpiUtil').textContent = totalBudget > 0 ? utilPct.toFixed(1) + '%' : '—';
      document.getElementById('kpiRefundNote').textContent = `Retained refunds: -${fmtINR(refundTotal)}`;

      const bar = document.getElementById('kpiUtilBar');
      bar.style.width = `${Math.min(100, Math.max(0, utilPct))}%`;
      bar.className = 'mini-bar-fill' + (utilPct > 100 ? ' over' : '');

      document.getElementById('kpiBreach').textContent = breachCount;
      document.getElementById('kpiUncatNote').textContent = `${uncatCount} Uncategorised retained`;

      renderPie(txns, cVal, netSpend);
      renderTrend(cVal, tVal, evaluatedBudgets);
      renderUtilBars(txns, scopedBudgets);
      renderBreachStage(scopedBudgets);
      renderOverviewLedger(txns);
    }

    function showTooltip(evt, html) {
      const tip = document.getElementById('chartTooltip');
      tip.innerHTML = html;
      tip.style.display = 'block';
      tip.style.left = (evt.clientX + 12) + 'px';
      tip.style.top = (evt.clientY - 10) + 'px';
    }
    function hideTooltip() {
      document.getElementById('chartTooltip').style.display = 'none';
    }

    function renderPie(txns, activeCat, netSpend) {
      const wrap = document.getElementById('pieContainer');
      if (txns.length === 0) {
        wrap.innerHTML = '<div class="empty-state" style="width:100%">No transactions match the selected filters.</div>';
        return;
      }
      const byCat = {};
      txns.forEach(t => {
        byCat[t.category_name] = (byCat[t.category_name] || 0) + Number(t.net_amount);
      });
      const entries = Object.entries(byCat).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]);
      const total = entries.reduce((s, [, v]) => s + v, 0);
      if (total <= 0) {
        wrap.innerHTML = '<div class="empty-state" style="width:100%">Selected filter contains only negative refund offsets.</div>';
        return;
      }

      let angle = -Math.PI / 2;
      const cx = 100, cy = 100, rOut = 90, rIn = 52;
      let paths = '';
      let legendHtml = '';

      entries.forEach(([name, val], i) => {
        const slice = (val / total) * Math.PI * 2;
        const pct = ((val / total) * 100).toFixed(1);
        const color = name === 'Uncategorised' ? '#932F2F' : PALETTE[i % PALETTE.length];
        const isSingle = entries.length === 1;

        if (isSingle) {
          paths += `<circle cx="${cx}" cy="${cy}" r="${(rOut + rIn) / 2}" fill="none" stroke="${color}" stroke-width="${rOut - rIn}" data-cat="${name}" data-val="${val}" data-pct="${pct}" style="cursor:pointer"/>`;
        } else {
          const a1 = angle, a2 = angle + slice;
          const x1 = cx + rOut * Math.cos(a1), y1 = cy + rOut * Math.sin(a1);
          const x2 = cx + rOut * Math.cos(a2), y2 = cy + rOut * Math.sin(a2);
          const x3 = cx + rIn * Math.cos(a2), y3 = cy + rIn * Math.sin(a2);
          const x4 = cx + rIn * Math.cos(a1), y4 = cy + rIn * Math.sin(a1);
          const large = slice > Math.PI ? 1 : 0;
          const opacity = (activeCat !== 'ALL' && activeCat !== name) ? '0.42' : '1';
          paths += `<path d="M ${x1.toFixed(2)} ${y1.toFixed(2)} A ${rOut} ${rOut} 0 ${large} 1 ${x2.toFixed(2)} ${y2.toFixed(2)} L ${x3.toFixed(2)} ${y3.toFixed(2)} A ${rIn} ${rIn} 0 ${large} 0 ${x4.toFixed(2)} ${y4.toFixed(2)} Z" fill="${color}" stroke="#FFFFFF" stroke-width="1.5" opacity="${opacity}" style="cursor:pointer;transition:opacity .15s" data-cat="${name}" data-val="${val}" data-pct="${pct}" />`;
          angle += slice;
        }

        legendHtml += `
          <div class="legend-item ${activeCat === name ? 'active' : ''}" data-cat="${name}">
            <span><span class="swatch" style="background:${color}"></span>${name}</span>
            <span style="font-variant-numeric:tabular-nums"><strong>${pct}%</strong> · ${fmtINR(val)}</span>
          </div>`;
      });

      wrap.innerHTML = `
        <div class="donut-box">
          <svg width="200" height="200" viewBox="0 0 200 200">${paths}</svg>
          <div class="donut-center">
            <div class="donut-center-label">${activeCat === 'ALL' ? 'Net Spend' : activeCat}</div>
            <div class="donut-center-val">${fmtINR(netSpend)}</div>
          </div>
        </div>
        <div class="legend">${legendHtml}</div>`;

      wrap.querySelectorAll('[data-cat]').forEach(el => {
        el.addEventListener('click', () => {
          const clicked = el.getAttribute('data-cat');
          const sel = document.getElementById('catFilter');
          sel.value = (sel.value === clicked) ? 'ALL' : clicked;
          hideTooltip();
          renderOverview(evaluateBudgets());
        });
        if (el.tagName === 'path' || el.tagName === 'circle') {
          el.addEventListener('mousemove', (e) => {
            showTooltip(e, `<strong>${el.dataset.cat}</strong><br/>Net Spend: ${fmtINR(el.dataset.val)} (${el.dataset.pct}%)`);
          });
          el.addEventListener('mouseleave', hideTooltip);
        }
      });
    }

    function renderTrend(cVal, tVal, evaluatedBudgets) {
      const wrap = document.getElementById('trendContainer');
      const months = getAllMonths();
      if (months.length === 0) {
        wrap.innerHTML = '<div class="empty-state">No months available.</div>';
        return;
      }

      const series = months.map(m => {
        const mTxns = STATE.transactions.filter(t => t.year_month === m && (cVal === 'ALL' || t.category_name === cVal) && (tVal === 'ALL' || t.transaction_type === tVal));
        const gross = mTxns.filter(t => t.transaction_type === 'EXPENSE').reduce((s, t) => s + Number(t.gross_amount), 0);
        const refunds = mTxns.filter(t => t.transaction_type === 'REFUND').reduce((s, t) => s + Number(t.gross_amount), 0);
        const net = mTxns.reduce((s, t) => s + Number(t.net_amount), 0);
        const budget = evaluatedBudgets.filter(b => b.year_month === m && (cVal === 'ALL' || b.category_name === cVal)).reduce((s, b) => s + b.budget_amount, 0);
        return { m, gross, refunds, net, budget };
      });

      const maxVal = Math.max(500, ...series.map(s => Math.max(s.net, s.budget))) * 1.15;
      const W = 560, H = 230, padL = 56, padR = 24, padT = 22, padB = 34;
      const plotW = W - padL - padR, plotH = H - padT - padB;
      const xPos = (i) => months.length === 1 ? padL + plotW / 2 : padL + (i / (months.length - 1)) * plotW;
      const yPos = (v) => padT + plotH - (Math.max(0, v) / maxVal) * plotH;

      let grid = '';
      for (let g = 0; g <= 4; g++) {
        const val = (maxVal / 4) * g;
        const y = yPos(val);
        grid += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#E5E7EB" stroke-width="1" />`;
        grid += `<text x="${padL - 8}" y="${y + 3}" text-anchor="end" font-family="Plus Jakarta Sans" font-size="10" fill="#4A5565">${val >= 1000 ? Math.round(val / 1000) + 'k' : Math.round(val)}</text>`;
      }

      let bodySvg = '';
      if (CHART_MODE === 'line') {
        const spendLine = series.map((s, i) => `${i === 0 ? 'M' : 'L'} ${xPos(i).toFixed(1)} ${yPos(s.net).toFixed(1)}`).join(' ');
        const budgetLine = series.map((s, i) => `${i === 0 ? 'M' : 'L'} ${xPos(i).toFixed(1)} ${yPos(s.budget).toFixed(1)}`).join(' ');
        const areaPath = spendLine + ` L ${xPos(series.length - 1).toFixed(1)} ${yPos(0).toFixed(1)} L ${xPos(0).toFixed(1)} ${yPos(0).toFixed(1)} Z`;
        bodySvg += `<path d="${areaPath}" fill="rgba(51,91,107,0.08)" />`;
        bodySvg += `<path d="${budgetLine}" fill="none" stroke="#A9A79F" stroke-width="2" stroke-dasharray="5 4" />`;
        bodySvg += `<path d="${spendLine}" fill="none" stroke="#335B6B" stroke-width="2.6" />`;
        series.forEach((s, i) => {
          const isOver = s.budget > 0 && s.net > s.budget;
          bodySvg += `<circle cx="${xPos(i)}" cy="${yPos(s.net)}" r="5" fill="${isOver ? '#932F2F' : '#335B6B'}" stroke="#FFF" stroke-width="1.5" class="trend-pt" data-idx="${i}" style="cursor:pointer" />`;
          bodySvg += `<text x="${xPos(i)}" y="${H - 10}" text-anchor="middle" font-family="Plus Jakarta Sans" font-size="10" fill="#4A5565">${s.m}</text>`;
        });
      } else {
        const slot = plotW / Math.max(1, series.length);
        const bw = Math.min(28, slot * 0.34);
        series.forEach((s, i) => {
          const cx = padL + slot * (i + 0.5);
          const isOver = s.budget > 0 && s.net > s.budget;
          const hSpend = Math.max(2, yPos(0) - yPos(s.net));
          const hBud = Math.max(2, yPos(0) - yPos(s.budget));
          bodySvg += `<rect x="${cx - bw - 2}" y="${yPos(s.net)}" width="${bw}" height="${hSpend}" rx="2" fill="${isOver ? '#932F2F' : '#335B6B'}" class="trend-pt" data-idx="${i}" style="cursor:pointer" />`;
          bodySvg += `<rect x="${cx + 2}" y="${yPos(s.budget)}" width="${bw}" height="${hBud}" rx="2" fill="#D4D1C7" class="trend-pt" data-idx="${i}" style="cursor:pointer" />`;
          bodySvg += `<text x="${cx}" y="${H - 10}" text-anchor="middle" font-family="Plus Jakarta Sans" font-size="10" fill="#4A5565">${s.m}</text>`;
        });
      }

      wrap.innerHTML = `
        <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto">
          ${grid}
          ${bodySvg}
          <rect x="${padL}" y="5" width="12" height="3" fill="#335B6B" /><text x="${padL + 16}" y="10" font-family="Plus Jakarta Sans" font-size="10" fill="#272727">Net Spend</text>
          <rect x="${padL + 92}" y="5" width="12" height="3" fill="#A9A79F" /><text x="${padL + 108}" y="10" font-family="Plus Jakarta Sans" font-size="10" fill="#4A5565">Configured Budget</text>
          <circle cx="${padL + 225}" cy="7" r="3.5" fill="#932F2F" /><text x="${padL + 233}" y="10" font-family="Plus Jakarta Sans" font-size="10" fill="#932F2F">Over Budget</text>
        </svg>`;

      wrap.querySelectorAll('.trend-pt').forEach(pt => {
        pt.addEventListener('mousemove', (e) => {
          const s = series[Number(pt.dataset.idx)];
          showTooltip(e, `<strong>${s.m}</strong><br/>Net Spend: ${fmtINR(s.net)}<br/>Budget: ${fmtINR(s.budget)}<br/>Gross: ${fmtINR(s.gross)} · Refunds: -${fmtINR(s.refunds)}`);
        });
        pt.addEventListener('mouseleave', hideTooltip);
        pt.addEventListener('click', () => {
          const s = series[Number(pt.dataset.idx)];
          const ms = document.getElementById('monthFilter');
          ms.value = (ms.value === s.m) ? 'ALL' : s.m;
          hideTooltip();
          renderOverview(evaluateBudgets());
        });
      });
    }

    function renderUtilBars(txns, scopedBudgets) {
      const wrap = document.getElementById('utilGrid');
      const byCat = {};
      scopedBudgets.forEach(b => {
        if (!byCat[b.category_name]) byCat[b.category_name] = { actual: 0, budget: 0 };
        byCat[b.category_name].actual += b.actual_net_spend;
        byCat[b.category_name].budget += b.budget_amount;
      });
      const rows = Object.entries(byCat)
        .filter(([, v]) => v.actual > 0 || v.budget > 0)
        .sort((a, b) => (b[1].budget > 0 ? b[1].actual / b[1].budget : 0) - (a[1].budget > 0 ? a[1].actual / a[1].budget : 0));

      if (rows.length === 0) {
        wrap.innerHTML = '<div class="empty-state" style="grid-column:1/-1">No category budget data for this filter.</div>';
        return;
      }

      wrap.innerHTML = rows.map(([name, v]) => {
        const pct = v.budget > 0 ? (v.actual / v.budget) * 100 : 0;
        const cls = v.budget <= 0 ? '' : (pct > 100 ? 'breach' : (pct >= 85 ? 'warn' : ''));
        return `
          <div class="util-row">
            <div class="util-top">
              <span class="util-name">${name}</span>
              <span class="util-nums">${fmtINR(v.actual)} ${v.budget > 0 ? `/ ${fmtINR(v.budget)} (<strong>${pct.toFixed(1)}%</strong>)` : '(Unbudgeted)'}</span>
            </div>
            <div class="util-track"><div class="util-fill ${cls}" style="width:${v.budget > 0 ? Math.min(100, pct) : 100}%;${v.budget <= 0 ? 'background:#A9A79F' : ''}"></div></div>
          </div>`;
      }).join('');
    }

    function renderBreachStage(scopedBudgets) {
      const wrap = document.getElementById('breachTableWrap');
      const flagged = scopedBudgets.filter(b => b.breach_flag === 'Y' || b.status_label === 'WARNING' || b.category_name === 'Uncategorised');
      if (flagged.length === 0) {
        wrap.innerHTML = '<div class="empty-state" style="background:#1F1F1F;border-color:#3F3F46;color:#D1D5DB;">No budget breaches or warnings in the active filter scope.</div>';
        return;
      }
      const rows = flagged.map(b => {
        const cls = b.status_label === 'BREACH' ? 'badge-breach' : (b.status_label === 'WARNING' ? 'badge-warning' : (b.status_label === 'NO_BUDGET' ? 'badge-none' : 'badge-ok'));
        return `<tr style="cursor:pointer" data-bm="${b.year_month}" data-bc="${b.category_name}">
          <td>${b.year_month}</td>
          <td>${b.category_name}</td>
          <td class="num">${fmtINR(b.actual_net_spend)}</td>
          <td class="num">${b.budget_amount > 0 ? fmtINR(b.budget_amount) : '—'}</td>
          <td class="num">${b.budget_amount > 0 ? (b.variance_amount >= 0 ? '+' : '') + fmtINR(b.variance_amount) : '—'}</td>
          <td class="num">${b.budget_amount > 0 ? b.utilisation_pct.toFixed(1) + '%' : '—'}</td>
          <td><span class="badge ${cls}">${b.status_label}</span></td>
        </tr>`;
      }).join('');
      wrap.innerHTML = `<table><thead><tr><th>Month</th><th>Category</th><th class="num">Actual Spend</th><th class="num">Budget</th><th class="num">Variance</th><th class="num">Utilisation</th><th>PL/SQL Flag</th></tr></thead><tbody>${rows}</tbody></table>`;

      wrap.querySelectorAll('tr[data-bm]').forEach(tr => {
        tr.addEventListener('click', () => {
          document.getElementById('monthFilter').value = tr.dataset.bm;
          document.getElementById('catFilter').value = tr.dataset.bc;
          renderOverview(evaluateBudgets());
        });
      });
    }

    function renderOverviewLedger(txns) {
      const wrap = document.getElementById('overviewLedgerWrap');
      document.getElementById('overviewLedgerSub').textContent = `Showing latest ${Math.min(12, txns.length)} of ${txns.length} matching transactions.`;
      if (txns.length === 0) {
        wrap.innerHTML = '<div class="empty-state">No transactions match the active filter combination.</div>';
        return;
      }
      const rows = [...txns].sort((a, b) => b.full_date.localeCompare(a.full_date)).slice(0, 12).map(t => `
        <tr>
          <td><code>${t.transaction_id}</code></td>
          <td>${t.full_date}</td>
          <td><span class="badge ${t.category_name === 'Uncategorised' ? 'badge-breach' : 'badge-none'}">${t.category_name}</span></td>
          <td>${t.description_clean}</td>
          <td>${t.transaction_type}</td>
          <td class="num" style="color:${t.net_amount < 0 ? 'var(--teal)' : 'var(--ink)'};font-weight:600">${fmtINR(t.net_amount)}</td>
          <td><code>${t.source_reference}</code></td>
        </tr>`).join('');
      wrap.innerHTML = `<table><thead><tr><th>ID</th><th>Date</th><th>Category</th><th>Description</th><th>Type</th><th class="num">Net Amount</th><th>Source Ref</th></tr></thead><tbody>${rows}</tbody></table>`;
    }

    // ================= TAB 2: FULL TRANSACTIONS LEDGER =================
    function renderFullLedger() {
      const mVal = document.getElementById('ledgerMonth').value;
      const cVal = document.getElementById('ledgerCat').value;
      const tVal = document.getElementById('ledgerType').value;
      const qVal = document.getElementById('ledgerSearch').value.trim().toUpperCase();

      let list = STATE.transactions.filter(t =>
        (mVal === 'ALL' || t.year_month === mVal) &&
        (cVal === 'ALL' || t.category_name === cVal) &&
        (tVal === 'ALL' || t.transaction_type === tVal) &&
        (!UNCAT_ONLY || t.category_name === 'Uncategorised') &&
        (!qVal || t.description_clean.toUpperCase().includes(qVal) || t.transaction_id.toUpperCase().includes(qVal) || t.source_reference.toUpperCase().includes(qVal))
      );

      list.sort((a, b) => {
        const col = LEDGER_SORT.col;
        const mul = LEDGER_SORT.dir === 'asc' ? 1 : -1;
        if (col === 'net_amount') return (a.net_amount - b.net_amount) * mul;
        return String(a[col]).localeCompare(String(b[col])) * mul;
      });

      const pageSize = 20;
      const totalPages = Math.max(1, Math.ceil(list.length / pageSize));
      if (LEDGER_PAGE > totalPages) LEDGER_PAGE = totalPages;
      const slice = list.slice((LEDGER_PAGE - 1) * pageSize, LEDGER_PAGE * pageSize);

      const wrap = document.getElementById('fullLedgerWrap');
      const pager = document.getElementById('ledgerPager');

      if (list.length === 0) {
        wrap.innerHTML = '<div class="empty-state">No transactions found matching your filters.</div>';
        pager.innerHTML = '';
        return;
      }

      const catOpts = (cur) => STATE.categories.map(c => `<option value="${c}" ${c === cur ? 'selected' : ''}>${c}</option>`).join('');
      const sortIcon = (col) => LEDGER_SORT.col === col ? (LEDGER_SORT.dir === 'asc' ? ' ▲' : ' ▼') : '';

      const rows = slice.map(t => `
        <tr>
          <td><code>${t.transaction_id}</code></td>
          <td>${t.full_date}</td>
          <td>
            <select class="inline-select ${t.category_name === 'Uncategorised' ? 'uncat' : ''}" data-recat="${t.transaction_id}">
              ${catOpts(t.category_name)}
            </select>
          </td>
          <td>${t.description_clean}</td>
          <td><span class="badge ${t.transaction_type === 'REFUND' ? 'badge-ok' : 'badge-none'}">${t.transaction_type}</span></td>
          <td class="num" style="color:${t.net_amount < 0 ? 'var(--teal)' : 'var(--ink)'};font-weight:600">${fmtINR(t.net_amount)}</td>
          <td><code>${t.source_reference}</code></td>
          <td style="text-align:right">
            <button class="btn btn-sm btn-ghost" data-del="${t.transaction_id}" title="Delete transaction">Delete</button>
          </td>
        </tr>`).join('');

      wrap.innerHTML = `
        <table>
          <thead>
            <tr>
              <th class="sortable" data-sort="transaction_id">ID${sortIcon('transaction_id')}</th>
              <th class="sortable" data-sort="full_date">Date${sortIcon('full_date')}</th>
              <th class="sortable" data-sort="category_name">Category (Editable)${sortIcon('category_name')}</th>
              <th class="sortable" data-sort="description_clean">Description${sortIcon('description_clean')}</th>
              <th>Type</th>
              <th class="num sortable" data-sort="net_amount">Net Amount${sortIcon('net_amount')}</th>
              <th>Source Ref</th>
              <th></th>
            </tr>
          </thead>
          <tbody>${rows}</tbody>
        </table>`;

      wrap.querySelectorAll('th[data-sort]').forEach(th => {
        th.addEventListener('click', () => {
          const c = th.dataset.sort;
          if (LEDGER_SORT.col === c) LEDGER_SORT.dir = (LEDGER_SORT.dir === 'asc' ? 'desc' : 'asc');
          else LEDGER_SORT = { col: c, dir: 'asc' };
          renderFullLedger();
        });
      });

      wrap.querySelectorAll('select[data-recat]').forEach(sel => {
        sel.addEventListener('change', () => {
          const txn = STATE.transactions.find(x => x.transaction_id === sel.dataset.recat);
          if (txn) {
            txn.category_name = sel.value;
            txn.is_uncategorised = sel.value === 'Uncategorised' ? 'Y' : 'N';
            saveState();
            renderAll();
            showToast(`Updated ${txn.transaction_id} → ${sel.value}`);
          }
        });
      });

      wrap.querySelectorAll('button[data-del]').forEach(btn => {
        btn.addEventListener('click', () => {
          const tid = btn.dataset.del;
          STATE.transactions = STATE.transactions.filter(x => x.transaction_id !== tid);
          saveState();
          renderAll();
          showToast(`Removed transaction ${tid}`);
        });
      });

      pager.innerHTML = `
        <span>Showing ${(LEDGER_PAGE - 1) * pageSize + 1}–${Math.min(list.length, LEDGER_PAGE * pageSize)} of ${list.length} transactions</span>
        <div style="display:flex;gap:6px;">
          <button class="btn btn-sm" id="prevPageBtn" ${LEDGER_PAGE === 1 ? 'disabled' : ''}>← Prev</button>
          <span style="padding:4px 8px;">Page ${LEDGER_PAGE} / ${totalPages}</span>
          <button class="btn btn-sm" id="nextPageBtn" ${LEDGER_PAGE === totalPages ? 'disabled' : ''}>Next →</button>
        </div>`;

      document.getElementById('prevPageBtn').addEventListener('click', () => { if (LEDGER_PAGE > 1) { LEDGER_PAGE--; renderFullLedger(); } });
      document.getElementById('nextPageBtn').addEventListener('click', () => { if (LEDGER_PAGE < totalPages) { LEDGER_PAGE++; renderFullLedger(); } });
    }

    // ================= TAB 3: BUDGET MANAGER =================
    function renderBudgetManager(evaluatedBudgets) {
      const ym = document.getElementById('budgetMonthSelect').value;
      const wrap = document.getElementById('budgetManagerWrap');
      const evalMap = new Map(evaluatedBudgets.filter(b => b.year_month === ym).map(b => [b.category_name, b]));

      const rows = STATE.categories.filter(c => c !== 'Uncategorised').map(cat => {
        const rec = evalMap.get(cat) || { actual_net_spend: 0, budget_amount: 0, variance_amount: 0, utilisation_pct: 0, status_label: 'NO_BUDGET' };
        const cls = rec.status_label === 'BREACH' ? 'badge-breach' : (rec.status_label === 'WARNING' ? 'badge-warning' : (rec.status_label === 'NO_BUDGET' ? 'badge-none' : 'badge-ok'));
        return `
          <tr>
            <td><strong>${cat}</strong></td>
            <td class="num">${fmtINR(rec.actual_net_spend)}</td>
            <td class="num">
              <input type="number" class="budget-input" min="0" step="100" value="${rec.budget_amount}" data-budget-cat="${cat}" />
            </td>
            <td class="num" style="color:${rec.variance_amount > 0 ? 'var(--accent-red)' : 'var(--teal)'};font-weight:600">
              ${rec.budget_amount > 0 ? (rec.variance_amount >= 0 ? '+' : '') + fmtINR(rec.variance_amount) : '—'}
            </td>
            <td class="num">${rec.budget_amount > 0 ? rec.utilisation_pct.toFixed(1) + '%' : '—'}</td>
            <td><span class="badge ${cls}">${rec.status_label}</span></td>
          </tr>`;
      }).join('');

      wrap.innerHTML = `<table><thead><tr><th>Category</th><th class="num">Actual Net Spend</th><th class="num">Monthly Budget (INR)</th><th class="num">Variance</th><th class="num">Utilisation</th><th>PL/SQL Status</th></tr></thead><tbody>${rows}</tbody></table>`;

      wrap.querySelectorAll('input[data-budget-cat]').forEach(inp => {
        inp.addEventListener('change', () => {
          const cat = inp.dataset.budgetCat;
          const val = Math.max(0, Number(inp.value || 0));
          const existing = STATE.budgets.find(b => b.year_month === ym && b.category_name === cat);
          if (existing) existing.budget_amount = val;
          else STATE.budgets.push({ year_month: ym, category_name: cat, budget_amount: val });
          saveState();
          renderAll();
          showToast(`Budget for ${cat} (${ym}) set to ${fmtINR(val)}`);
        });
      });
    }

    // ================= TAB 4: DATA QUALITY & RECONCILIATION =================
    function renderDataQuality() {
      const txns = STATE.transactions;
      const quar = STATE.quarantined || [];
      const refunds = txns.filter(t => t.transaction_type === 'REFUND');
      const refundAmt = refunds.reduce((s, t) => s + Number(t.gross_amount), 0);
      const uncat = txns.filter(t => t.category_name === 'Uncategorised');

      document.getElementById('dqValidCnt').textContent = txns.length;
      document.getElementById('dqQuarCnt').textContent = quar.length;
      document.getElementById('dqRefundCnt').textContent = refunds.length;
      document.getElementById('dqRefundAmt').textContent = `Total offset: -${fmtINR(refundAmt)}`;
      document.getElementById('dqUncatCnt').textContent = uncat.length;

      // Monthly reconciliation
      const months = getAllMonths();
      const rRows = months.map(ym => {
        const grp = txns.filter(t => t.year_month === ym);
        const gross = grp.filter(t => t.transaction_type === 'EXPENSE').reduce((s, t) => s + Number(t.gross_amount), 0);
        const ref = grp.filter(t => t.transaction_type === 'REFUND').reduce((s, t) => s + Number(t.gross_amount), 0);
        const net = grp.reduce((s, t) => s + Number(t.net_amount), 0);
        const variance = Math.abs(net - (gross - ref));
        return `<tr>
          <td><strong>${ym}</strong></td>
          <td class="num">${grp.length}</td>
          <td class="num">${grp.filter(t => t.transaction_type === 'REFUND').length}</td>
          <td class="num">${grp.filter(t => t.category_name === 'Uncategorised').length}</td>
          <td class="num">${fmtINR(gross)}</td>
          <td class="num">-${fmtINR(ref)}</td>
          <td class="num"><strong>${fmtINR(net)}</strong></td>
          <td class="num"><span class="badge badge-ok">${variance.toFixed(2)} PASS</span></td>
        </tr>`;
      }).join('');
      document.getElementById('reconTableWrap').innerHTML = `<table><thead><tr><th>Month</th><th class="num">Valid Txns</th><th class="num">Refunds</th><th class="num">Uncat</th><th class="num">Gross Expense</th><th class="num">Refund Offset</th><th class="num">Net Spend</th><th class="num">Variance</th></tr></thead><tbody>${rRows}</tbody></table>`;

      // Quarantine Table
      const qWrap = document.getElementById('quarantineTableWrap');
      if (quar.length === 0) {
        qWrap.innerHTML = '<div class="empty-state">No quarantined records.</div>';
      } else {
        const qRows = quar.map(q => `<tr>
          <td><code>${q.transaction_id || '(missing)'}</code></td>
          <td>${q.transaction_date_raw || '(blank)'}</td>
          <td>${q.description_raw || '(blank)'}</td>
          <td>${q.amount_raw || '(blank)'}</td>
          <td><code>${q.source_reference}</code></td>
          <td><span class="badge badge-breach">${q.quarantine_reason}</span></td>
        </tr>`).join('');
        qWrap.innerHTML = `<table><thead><tr><th>Txn ID</th><th>Raw Date</th><th>Description</th><th>Raw Amount</th><th>Source Ref</th><th>Quarantine Reason</th></tr></thead><tbody>${qRows}</tbody></table>`;
      }
    }

    // ================= CSV PARSER (Client-side mirror of expense_pipeline.py) =================
    function parseCsvDate(raw) {
      const s = String(raw || '').trim();
      if (!s) return null;
      const datePart = s.split(' ')[0];
      let y, m, d;
      if (/^\d{4}[-/]\d{2}[-/]\d{2}$/.test(datePart)) {
        [y, m, d] = datePart.split(/[-/]/).map(Number);
      } else if (/^\d{2}\/\d{2}\/\d{4}$/.test(datePart)) {
        [d, m, y] = datePart.split('/').map(Number);
      } else {
        const dt = new Date(datePart);
        if (isNaN(dt.getTime())) return null;
        y = dt.getFullYear(); m = dt.getMonth() + 1; d = dt.getDate();
      }
      const check = new Date(Date.UTC(y, m - 1, d));
      if (check.getUTCFullYear() !== y || check.getUTCMonth() + 1 !== m || check.getUTCDate() !== d) return null;
      return `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
    }

    function parseCsvLine(line) {
      const out = [];
      let cur = '', inQ = false;
      for (let i = 0; i < line.length; i++) {
        const ch = line[i];
        if (ch === '"') { inQ = !inQ; continue; }
        if (ch === ',' && !inQ) { out.push(cur.trim()); cur = ''; }
        else cur += ch;
      }
      out.push(cur.trim());
      return out;
    }

    function importCsvText(csvText, replaceExisting) {
      const lines = csvText.split(/\r?\n/).filter(l => l.trim().length > 0);
      if (lines.length < 2) { showToast('CSV must include a header row and at least 1 data row.'); return; }
      const headers = parseCsvLine(lines[0]).map(h => h.toLowerCase());
      const idx = (name) => headers.indexOf(name);

      if (replaceExisting) {
        STATE.transactions = [];
        STATE.quarantined = [];
      }
      const seenIds = new Set(STATE.transactions.map(t => t.transaction_id));
      let added = 0, quarantinedCnt = 0;

      for (let r = 1; r < lines.length; r++) {
        const cols = parseCsvLine(lines[r]);
        const get = (name, fallbackIdx) => {
          const i = idx(name);
          return i >= 0 ? (cols[i] || '') : (cols[fallbackIdx] || '');
        };
        const tid = get('transaction_id', 0).trim();
        const rDate = get('transaction_date', 1);
        const rDesc = get('description', 2);
        const rAmt = get('amount', 3);
        const rType = get('transaction_type', 4).trim().toUpperCase();
        const rCatHint = get('category', 5).trim();
        const srcRef = `csv_import:row_${r}`;

        const reasons = [];
        if (!tid) reasons.push('MISSING_TRANSACTION_ID');
        else if (seenIds.has(tid)) reasons.push('DUPLICATE_TRANSACTION_ID');
        const isoDate = parseCsvDate(rDate);
        if (!isoDate) reasons.push('INVALID_DATE');
        const numAmt = Number(String(rAmt).replace(/,/g, '').trim());
        if (String(rAmt).trim() === '' || isNaN(numAmt)) reasons.push('INVALID_OR_MISSING_AMOUNT');
        else if (numAmt === 0) reasons.push('ZERO_AMOUNT');
        if (rType !== 'EXPENSE' && rType !== 'REFUND') reasons.push('INVALID_TRANSACTION_TYPE');
        const descClean = rDesc.replace(/\s+/g, ' ').trim().toUpperCase();
        if (!descClean) reasons.push('MISSING_DESCRIPTION');

        if (reasons.length > 0) {
          STATE.quarantined = STATE.quarantined || [];
          STATE.quarantined.push({
            transaction_id: tid,
            transaction_date_raw: rDate,
            description_raw: rDesc,
            amount_raw: rAmt,
            source_reference: srcRef,
            quarantine_reason: reasons.join('; ')
          });
          quarantinedCnt++;
          continue;
        }

        seenIds.add(tid);
        const gross = Number(Math.abs(numAmt).toFixed(2));
        const net = rType === 'EXPENSE' ? gross : -gross;
        const cat = STATE.categories.includes(rCatHint) ? rCatHint : autoCategorise(descClean);
        const ym = isoDate.slice(0, 7);

        STATE.transactions.push({
          transaction_id: tid,
          full_date: isoDate,
          year_month: ym,
          category_name: cat,
          description_clean: descClean,
          transaction_type: rType,
          gross_amount: gross,
          net_amount: net,
          source_reference: srcRef,
          is_uncategorised: cat === 'Uncategorised' ? 'Y' : 'N'
        });
        added++;
      }

      saveState();
      renderAll();
      document.getElementById('importModal').classList.remove('open');
      showToast(`Imported ${added} valid rows · Quarantined ${quarantinedCnt} invalid/duplicate rows`);
    }

    // ================= EVENT WIRING =================
    document.querySelectorAll('.tab-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        ACTIVE_TAB = btn.dataset.tab;
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.toggle('active', b === btn));
        document.querySelectorAll('.view-section').forEach(s => s.classList.toggle('active', s.id === 'tab-' + ACTIVE_TAB));
      });
    });

    const switchTab = (tab) => document.querySelector(`.tab-btn[data-tab="${tab}"]`).click();

    ['monthFilter', 'catFilter', 'typeFilter'].forEach(id => {
      document.getElementById(id).addEventListener('change', () => renderOverview(evaluateBudgets()));
    });
    document.getElementById('overviewSearch').addEventListener('input', () => renderOverview(evaluateBudgets()));
    document.getElementById('resetFiltersBtn').addEventListener('click', () => {
      document.getElementById('monthFilter').value = 'ALL';
      document.getElementById('catFilter').value = 'ALL';
      document.getElementById('typeFilter').value = 'ALL';
      document.getElementById('overviewSearch').value = '';
      renderOverview(evaluateBudgets());
    });

    document.querySelectorAll('[data-chart-mode]').forEach(btn => {
      btn.addEventListener('click', () => {
        CHART_MODE = btn.dataset.chartMode;
        document.querySelectorAll('[data-chart-mode]').forEach(b => b.classList.toggle('active', b === btn));
        renderOverview(evaluateBudgets());
      });
    });

    document.getElementById('kpiBreachCard').addEventListener('click', () => switchTab('budgets'));
    document.getElementById('jumpBudgetsBtn').addEventListener('click', () => switchTab('budgets'));
    document.getElementById('viewAllTxnsBtn').addEventListener('click', () => switchTab('transactions'));
    document.getElementById('qualityImportBtn').addEventListener('click', () => document.getElementById('importModal').classList.add('open'));

    ['ledgerMonth', 'ledgerCat', 'ledgerType'].forEach(id => {
      document.getElementById(id).addEventListener('change', () => { LEDGER_PAGE = 1; renderFullLedger(); });
    });
    document.getElementById('ledgerSearch').addEventListener('input', () => { LEDGER_PAGE = 1; renderFullLedger(); });
    document.getElementById('uncatOnlyBtn').addEventListener('click', (e) => {
      UNCAT_ONLY = !UNCAT_ONLY;
      e.target.classList.toggle('active', UNCAT_ONLY);
      LEDGER_PAGE = 1;
      renderFullLedger();
    });

    document.getElementById('budgetMonthSelect').addEventListener('change', () => renderBudgetManager(evaluateBudgets()));
    document.getElementById('applyAllMonthsBtn').addEventListener('click', () => {
      const ym = document.getElementById('budgetMonthSelect').value;
      const curLimits = new Map(STATE.budgets.filter(b => b.year_month === ym).map(b => [b.category_name, b.budget_amount]));
      getAllMonths().forEach(m => {
        curLimits.forEach((amt, cat) => {
          const ex = STATE.budgets.find(b => b.year_month === m && b.category_name === cat);
          if (ex) ex.budget_amount = amt;
          else STATE.budgets.push({ year_month: m, category_name: cat, budget_amount: amt });
        });
      });
      saveState();
      renderAll();
      showToast(`Applied ${ym} budget limits to all months`);
    });

    // Add Transaction Modal
    const openAddModal = () => {
      MANUAL_CATEGORY_TOUCHED = false;
      document.getElementById('addTxnForm').reset();
      document.getElementById('txnDateInput').value = '2026-06-30';
      document.getElementById('txnCatInput').value = 'Uncategorised';
      document.getElementById('autoCatHint').textContent = 'Auto-category preview: Uncategorised';
      document.getElementById('addModal').classList.add('open');
    };
    document.getElementById('openAddModalBtn').addEventListener('click', openAddModal);
    document.getElementById('ledgerAddBtn').addEventListener('click', openAddModal);
    document.getElementById('closeAddModalBtn').addEventListener('click', () => document.getElementById('addModal').classList.remove('open'));
    document.getElementById('cancelAddModalBtn').addEventListener('click', () => document.getElementById('addModal').classList.remove('open'));

    document.getElementById('txnCatInput').addEventListener('change', () => { MANUAL_CATEGORY_TOUCHED = true; });
    document.getElementById('txnDescInput').addEventListener('input', (e) => {
      const predicted = autoCategorise(e.target.value);
      document.getElementById('autoCatHint').textContent = `Auto-category preview: ${predicted}`;
      if (!MANUAL_CATEGORY_TOUCHED) document.getElementById('txnCatInput').value = predicted;
    });

    document.getElementById('addTxnForm').addEventListener('submit', (e) => {
      e.preventDefault();
      const dateStr = document.getElementById('txnDateInput').value;
      const typeStr = document.getElementById('txnTypeInput').value;
      const desc = document.getElementById('txnDescInput').value.replace(/\s+/g, ' ').trim().toUpperCase();
      const amt = Number(Number(document.getElementById('txnAmtInput').value).toFixed(2));
      const cat = document.getElementById('txnCatInput').value;
      if (!dateStr || !desc || !(amt > 0)) return;

      const id = `TXN-MAN-${Date.now().toString().slice(-5)}`;
      STATE.transactions.push({
        transaction_id: id,
        full_date: dateStr,
        year_month: dateStr.slice(0, 7),
        category_name: cat,
        description_clean: desc,
        transaction_type: typeStr,
        gross_amount: amt,
        net_amount: typeStr === 'EXPENSE' ? amt : -amt,
        source_reference: 'manual_ui_entry',
        is_uncategorised: cat === 'Uncategorised' ? 'Y' : 'N'
      });

      saveState();
      renderAll();
      document.getElementById('addModal').classList.remove('open');
      showToast(`Added ${typeStr} ${fmtINR(amt)} (${cat})`);
    });

    // Import CSV Modal
    document.getElementById('openImportModalBtn').addEventListener('click', () => document.getElementById('importModal').classList.add('open'));
    document.getElementById('closeImportModalBtn').addEventListener('click', () => document.getElementById('importModal').classList.remove('open'));
    document.getElementById('cancelImportModalBtn').addEventListener('click', () => document.getElementById('importModal').classList.remove('open'));
    document.getElementById('loadSampleCsvBtn').addEventListener('click', () => {
      document.getElementById('csvPasteInput').value =
        "transaction_id,transaction_date,description,amount,transaction_type\n" +
        "TXN-IMP-101,2026-06-30 23:50:00,SWIGGY LATE NIGHT ORDER,640.00,expense\n" +
        "TXN-IMP-102,30/06/2026,AMAZON REFUND RETURN,-320.00,refund\n" +
        "TXN-IMP-103,2026-06-19,UNMAPPED KIOSK CORNER,410.00,expense\n" +
        "TXN-IMP-104,2026-02-30,INVALID FEB 30 TEST,250.00,expense";
    });
    document.getElementById('csvFileInput').addEventListener('change', (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => { document.getElementById('csvPasteInput').value = reader.result; };
      reader.readAsText(file);
    });
    document.getElementById('runImportBtn').addEventListener('click', () => {
      importCsvText(document.getElementById('csvPasteInput').value, document.getElementById('replaceModeChk').checked);
    });

    // Export Cleaned CSV
    document.getElementById('exportCsvBtn').addEventListener('click', () => {
      const cols = ['transaction_id', 'full_date', 'year_month', 'category_name', 'description_clean', 'transaction_type', 'gross_amount', 'net_amount', 'source_reference', 'is_uncategorised'];
      const esc = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
      const csv = [cols.join(','), ...STATE.transactions.map(t => cols.map(c => esc(t[c])).join(','))].join('\n');
      const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url; a.download = 'cleaned_expenses_export.csv'; a.click();
      URL.revokeObjectURL(url);
      showToast(`Exported ${STATE.transactions.length} transactions to CSV`);
    });

    // Reset Sample Data
    document.getElementById('resetDataBtn').addEventListener('click', () => {
      localStorage.removeItem(STORAGE_KEY);
      STATE = structuredClone(INITIAL_DATA);
      renderAll();
      showToast('Restored original Project No. 9 dataset');
    });

    renderAll();
  </script>
</body>
</html>
"""


def build_interactive_dashboard(
    fact_txn: pd.DataFrame,
    breach_df: pd.DataFrame,
    recon: pd.DataFrame,
    dim_cat: pd.DataFrame,
    quarantined: pd.DataFrame,
    docs_dir: Path,
) -> list[Path]:
    """Generate interactive manager HTML into docs/dashboard_preview.html and docs/index.html."""
    docs_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "transactions": fact_txn[
            [
                "transaction_id",
                "full_date",
                "year_month",
                "category_name",
                "description_clean",
                "transaction_type",
                "gross_amount",
                "net_amount",
                "source_reference",
                "is_uncategorised",
            ]
        ].to_dict(orient="records"),
        "budgets": breach_df[
            ["year_month", "category_name", "budget_amount"]
        ].to_dict(orient="records"),
        "quarantined": quarantined[
            ["transaction_id", "transaction_date_raw", "description_raw", "amount_raw", "source_reference", "quarantine_reason"]
        ].to_dict(orient="records"),
        "months": sorted(recon["year_month"].tolist()),
        "categories": dim_cat["category_name"].tolist(),
    }
    html = HTML_TEMPLATE.replace("__PAYLOAD_JSON__", json.dumps(payload))

    out_files = [docs_dir / "dashboard_preview.html", docs_dir / "index.html"]
    for p in out_files:
        p.write_text(html, encoding="utf-8")
    return out_files
