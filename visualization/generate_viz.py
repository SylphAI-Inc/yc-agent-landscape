#!/usr/bin/env python3
"""Generate interactive HTML visualization of YC agent landscape data.
Uses the two-level taxonomy: CaaS Platform vs Single-Purpose Agent vs Non-Agent.
"""

import json
import os
from collections import defaultdict

REPO_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ALL_FILE = os.path.join(REPO_ROOT, "data", "yc_companies_raw.json")
AGENT_FILE = os.path.join(REPO_ROOT, "data", "yc_agent_companies_ai.json")
CACHE_FILE = os.path.join(REPO_ROOT, "data", "yc_ai_v2_cache.json")
OUTPUT_FILE = os.path.join(REPO_ROOT, "reports", "yc_landscape_viz.html")


def main():
    with open(ALL_FILE) as f:
        all_companies = json.load(f)
    with open(AGENT_FILE) as f:
        agent_companies = json.load(f)
    with open(CACHE_FILE) as f:
        cache = json.load(f)

    agent_slugs = {c["slug"] for c in agent_companies}
    caas_slugs = {c["slug"] for c in agent_companies if c.get("agent_type") == "CaaS Platform"}
    single_slugs = agent_slugs - caas_slugs

    total = len(all_companies)
    total_caas = len(caas_slugs)
    total_single = len(single_slugs)
    total_agents = total_caas + total_single
    total_non = total - total_agents

    batch_order = [
        "Winter 2024", "Summer 2024", "Fall 2024",
        "Winter 2025", "Spring 2025", "Summer 2025", "Fall 2025",
        "Winter 2026", "Spring 2026", "Summer 2026", "Fall 2026",
    ]
    batch_short = ["W24", "S24", "F24", "W25", "Sp25", "S25", "F25", "W26", "Sp26", "S26", "F26"]

    # Batch counts
    b_caas, b_single, b_non = defaultdict(int), defaultdict(int), defaultdict(int)
    for c in all_companies:
        bd = c.get("batch_display", c.get("batch", ""))
        if c["slug"] in caas_slugs:
            b_caas[bd] += 1
        elif c["slug"] in single_slugs:
            b_single[bd] += 1
        else:
            b_non[bd] += 1

    caas_list = [b_caas.get(b, 0) for b in batch_order]
    single_list = [b_single.get(b, 0) for b in batch_order]
    non_list = [b_non.get(b, 0) for b in batch_order]

    # Trend: % agent and % CaaS (of agents)
    pct_agent, pct_caas = [], []
    for b in batch_order:
        t = b_caas.get(b, 0) + b_single.get(b, 0) + b_non.get(b, 0)
        a = b_caas.get(b, 0) + b_single.get(b, 0)
        pct_agent.append(round(a / t * 100, 1) if t else 0)
        pct_caas.append(round(b_caas.get(b, 0) / a * 100, 1) if a else 0)

    # CaaS verticals
    caas_verts = defaultdict(int)
    for c in agent_companies:
        if c.get("agent_type") == "CaaS Platform":
            caas_verts[c.get("ai_vertical", "Other")] += 1
    sv_caas = sorted(caas_verts.items(), key=lambda x: -x[1])
    caas_v_labels = [v for v, _ in sv_caas]
    caas_v_values = [c for _, c in sv_caas]

    # CaaS tech strengths
    caas_tech = defaultdict(int)
    for c in agent_companies:
        if c.get("agent_type") == "CaaS Platform":
            caas_tech[c.get("ai_tech_strength", "Other")] += 1
    sv_tech = sorted(caas_tech.items(), key=lambda x: -x[1])
    tech_labels = [t for t, _ in sv_tech]
    tech_values = [c for _, c in sv_tech]

    # Single-Purpose verticals
    single_verts = defaultdict(int)
    for c in agent_companies:
        if c.get("agent_type") != "CaaS Platform":
            single_verts[c.get("ai_vertical", "Other")] += 1
    sv_single = sorted(single_verts.items(), key=lambda x: -x[1])
    single_v_labels = [v for v, _ in sv_single]
    single_v_values = [c for _, c in sv_single]

    # Side-by-side comparison data: all verticals
    all_verts_set = sorted(set(caas_v_labels) | set(single_v_labels),
                           key=lambda v: -(caas_verts.get(v, 0) + single_verts.get(v, 0)))
    compare_caas = [caas_verts.get(v, 0) for v in all_verts_set]
    compare_single = [single_verts.get(v, 0) for v in all_verts_set]

    # Table data (ALL companies)
    table_data = []
    for c in all_companies:
        clf = cache.get(c["slug"], {})
        is_agent = clf.get("is_agent", False)
        agent_type = clf.get("agent_type", "") if is_agent else "Non-Agent"
        table_data.append({
            "name": c.get("name", ""),
            "batch": c.get("batch_display", c.get("batch", "")),
            "agent_type": agent_type or "Non-Agent",
            "vertical": clf.get("vertical_domain", "") if is_agent else "",
            "tech": clf.get("tech_strength", "") if is_agent else "",
            "confidence": clf.get("confidence", 0),
            "one_liner": c.get("one_liner", ""),
            "url": c.get("yc_url", ""),
        })
    table_data.sort(key=lambda x: (0 if x["agent_type"] == "CaaS Platform" else 1 if x["agent_type"] == "Single-Purpose Agent" else 2, -x["confidence"], x["name"]))

    # All CaaS companies for the table
    caas_table = []
    for c in agent_companies:
        if c.get("agent_type") == "CaaS Platform":
            caas_table.append({
                "name": c.get("name", ""),
                "slug": c.get("slug", ""),
                "batch": c.get("batch_display", c.get("batch", "")),
                "vertical": c.get("ai_vertical", ""),
                "tech": c.get("ai_tech_strength", ""),
                "confidence": c.get("ai_confidence", 0),
                "one_liner": c.get("one_liner", ""),
                "url": c.get("yc_url", ""),
                "website": c.get("website", ""),
            })
    # Sort by batch chronological, then name
    batch_sort_key = {b: i for i, b in enumerate(batch_order)}
    caas_table.sort(key=lambda x: (batch_sort_key.get(x["batch"], 99), x["name"]))

    # Collect filter options
    all_agent_types = ["CaaS Platform", "Single-Purpose Agent", "Non-Agent"]
    all_vert_options = sorted(set(v for v in (clf.get("vertical_domain", "") for clf in cache.values() if clf.get("is_agent")) if v))
    all_tech_options = sorted(set(t for t in (clf.get("tech_strength", "") for clf in cache.values() if clf.get("is_agent")) if t))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>YC Companies Landscape: AI Agents & Custom Agent Infrastructure (2025-2026)</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js"></script>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{
  background: #0f1117; color: #e0e0e0;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  padding: 20px; max-width: 1400px; margin: 0 auto;
}}
h1 {{
  text-align: center; font-size: 2rem; margin: 30px 0 10px;
  background: linear-gradient(135deg, #3B82F6, #10B981, #6366F1);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}}
.subtitle {{ text-align: center; color: #888; margin-bottom: 40px; font-size: 0.95rem; }}
.section-title {{
  font-size: 1.4rem; margin: 50px 0 20px; padding-bottom: 10px;
  border-bottom: 2px solid #2a2d35; color: #3B82F6;
}}
.stats-grid {{
  display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 16px; margin-bottom: 40px;
}}
.stat-card {{
  background: #1a1d27; border-radius: 12px; padding: 20px;
  text-align: center; border: 1px solid #2a2d35;
}}
.stat-card .number {{
  font-size: 2.2rem; font-weight: 700;
}}
.stat-card .number.blue {{ color: #3B82F6; }}
.stat-card .number.green {{ color: #10B981; }}
.stat-card .number.gray {{ color: #6B7280; }}
.stat-card .number.purple {{ color: #8B5CF6; }}
.stat-card .label {{ color: #888; margin-top: 6px; font-size: 0.8rem; }}
.chart-grid {{
  display: grid; grid-template-columns: repeat(auto-fit, minmax(450px, 1fr));
  gap: 24px; margin-bottom: 30px;
}}
.chart-card {{
  background: #1a1d27; border-radius: 12px; padding: 24px; border: 1px solid #2a2d35;
}}
.chart-card h3 {{ margin-bottom: 16px; color: #ccc; font-size: 1rem; }}
.chart-card canvas {{ max-height: 400px; }}
.full-width {{ grid-column: 1 / -1; }}
table {{ width: 100%; border-collapse: collapse; font-size: 0.83rem; }}
th, td {{ padding: 9px 10px; text-align: left; border-bottom: 1px solid #2a2d35; }}
th {{ background: #1e2130; color: #3B82F6; position: sticky; top: 0; z-index: 1; }}
th.sortable {{ cursor: pointer; user-select: none; }}
th.sortable:hover {{ color: #60A5FA; background: #252840; }}
th.sortable .arrow {{ font-size: 0.7rem; margin-left: 4px; opacity: 0.4; }}
th.sortable.asc .arrow {{ opacity: 1; }}
th.sortable.desc .arrow {{ opacity: 1; }}
tr:hover {{ background: #1e2130; }}
a {{ color: #10B981; text-decoration: none; }}
a:hover {{ text-decoration: underline; }}
.table-wrap {{ max-height: 600px; overflow-y: auto; border-radius: 12px; border: 1px solid #2a2d35; }}
.filter-bar {{ display: flex; gap: 10px; margin-bottom: 16px; flex-wrap: wrap; }}
.filter-bar select, .filter-bar input {{
  background: #1a1d27; color: #e0e0e0; border: 1px solid #2a2d35;
  border-radius: 8px; padding: 7px 10px; font-size: 0.83rem;
}}
.badge {{ display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 0.75rem; font-weight: 600; }}
.badge-caas {{ background: #1e3a5f; color: #3B82F6; }}
.badge-single {{ background: #064e3b; color: #10B981; }}
.badge-non {{ background: #1f2937; color: #6B7280; }}
</style>
</head>
<body>

<h1>YC Companies Landscape: AI Agents & Custom Agent Infrastructure</h1>
<p class="subtitle">Analysis of {total} YC companies from W25–F26 · Two-level AI classification with gpt-4.1-mini · June 2026</p>

<div class="stats-grid">
  <div class="stat-card"><div class="number purple">{total}</div><div class="label">Total Companies</div></div>
  <div class="stat-card"><div class="number purple">{total_agents}</div><div class="label">Agent Companies ({round(total_agents/total*100, 1)}%)</div></div>
  <div class="stat-card"><div class="number blue">{total_caas}</div><div class="label">🟦 CaaS Platforms ({round(total_caas/total*100, 1)}%)</div></div>
  <div class="stat-card"><div class="number green">{total_single}</div><div class="label">🟩 Single-Purpose Agents ({round(total_single/total*100, 1)}%)</div></div>
  <div class="stat-card"><div class="number gray">{total_non}</div><div class="label">Non-Agent ({round(total_non/total*100, 1)}%)</div></div>
</div>

<h2 class="section-title">📊 Section 1: Overall YC Landscape ({total} companies)</h2>
<div class="chart-grid">
  <div class="chart-card">
    <h3>CaaS Platform vs Single-Purpose Agent vs Non-Agent</h3>
    <canvas id="donut3way"></canvas>
  </div>
  <div class="chart-card">
    <h3>Composition by Batch</h3>
    <canvas id="stackedBatch"></canvas>
  </div>
  <div class="chart-card full-width">
    <h3>Trend: % Agent Companies & % CaaS (of Agents) per Batch</h3>
    <canvas id="trendDual"></canvas>
  </div>
</div>

<h2 class="section-title">🟦 Section 2: CaaS Platforms Deep Dive ({total_caas} companies)</h2>
<div class="chart-grid">
  <div class="chart-card">
    <h3>CaaS by Vertical Domain</h3>
    <canvas id="caasVertBar"></canvas>
  </div>
  <div class="chart-card">
    <h3>CaaS by Tech Strength</h3>
    <canvas id="caasTechDonut"></canvas>
  </div>
</div>
<div class="chart-card" style="background:#1a1d27;border-radius:12px;padding:24px;border:1px solid #2a2d35;margin-bottom:30px;">
  <h3>All CaaS Platform Companies ({total_caas})</h3>
  <div class="table-wrap" style="max-height:600px;">
    <table id="caasTable">
      <thead><tr>
        <th class="sortable" onclick="sortTable('caasTable',0)" data-col="0">Company <span class="arrow">▲▼</span></th>
        <th class="sortable" onclick="sortTable('caasTable',1)" data-col="1">Batch <span class="arrow">▲▼</span></th>
        <th class="sortable" onclick="sortTable('caasTable',2)" data-col="2">Vertical <span class="arrow">▲▼</span></th>
        <th class="sortable" onclick="sortTable('caasTable',3)" data-col="3">Tech Strength <span class="arrow">▲▼</span></th>
        <th class="sortable" onclick="sortTable('caasTable',4)" data-col="4">One-Liner <span class="arrow">▲▼</span></th>
        <th>Website</th>
        <th>YC</th>
      </tr></thead>
      <tbody>
        {"".join('<tr><td>' + c["name"] + '</td><td>' + c["batch"] + '</td><td>' + c["vertical"] + '</td><td>' + c["tech"] + '</td><td>' + c["one_liner"].replace("<","&lt;").replace('"',"&quot;") + '</td><td>' + ('<a href="' + c["website"] + '" target="_blank">Visit</a>' if c.get("website") else '—') + '</td><td><a href="' + c["url"] + '" target="_blank">YC</a></td></tr>' for c in caas_table)}
      </tbody>
    </table>
  </div>
</div>

<h2 class="section-title">🟩 Section 3: Single-Purpose Agents Deep Dive ({total_single} companies)</h2>
<div class="chart-grid">
  <div class="chart-card">
    <h3>Single-Purpose Agents by Vertical</h3>
    <canvas id="singleVertBar"></canvas>
  </div>
  <div class="chart-card">
    <h3>CaaS vs Single-Purpose: Vertical Comparison</h3>
    <canvas id="compareVert"></canvas>
  </div>
</div>

<h2 class="section-title">📋 Section 4: All Companies ({total})</h2>
<div class="filter-bar">
  <select id="fType" onchange="filterTable()">
    <option value="">All Types</option>
    {"".join('<option value="' + t + '">' + t + '</option>' for t in all_agent_types)}
  </select>
  <select id="fVert" onchange="filterTable()">
    <option value="">All Verticals</option>
    {"".join('<option value="' + v + '">' + v + '</option>' for v in all_vert_options)}
  </select>
  <select id="fTech" onchange="filterTable()">
    <option value="">All Tech</option>
    {"".join('<option value="' + t + '">' + t + '</option>' for t in all_tech_options)}
  </select>
  <select id="fBatch" onchange="filterTable()">
    <option value="">All Batches</option>
    {"".join('<option value="' + b + '">' + b + '</option>' for b in batch_order)}
  </select>
  <input type="text" id="fSearch" placeholder="Search..." oninput="filterTable()" style="min-width:150px;">
  <span id="rowCount" style="color:#888;font-size:0.85rem;align-self:center;"></span>
</div>
<div class="table-wrap">
  <table id="mainTable">
    <thead><tr>
      <th class="sortable" onclick="sortMainTable(0)" data-col="0">Company <span class="arrow">▲▼</span></th>
      <th class="sortable" onclick="sortMainTable(1)" data-col="1">Batch <span class="arrow">▲▼</span></th>
      <th class="sortable" onclick="sortMainTable(2)" data-col="2">Type <span class="arrow">▲▼</span></th>
      <th class="sortable" onclick="sortMainTable(3)" data-col="3">Vertical <span class="arrow">▲▼</span></th>
      <th class="sortable" onclick="sortMainTable(4)" data-col="4">Tech Strength <span class="arrow">▲▼</span></th>
      <th class="sortable" onclick="sortMainTable(5)" data-col="5">Conf <span class="arrow">▲▼</span></th>
      <th>One-Liner</th>
    </tr></thead>
    <tbody></tbody>
  </table>
</div>

<script>
// Batch order for chronological sorting
var BATCH_ORDER = {json.dumps(batch_short)};
var BATCH_FULL = {json.dumps(batch_order)};
var BATCH_RANK = {{}};
BATCH_FULL.forEach(function(b, i) {{ BATCH_RANK[b] = i; }});

// ── Sortable static table (CaaS table) ──
var sortState = {{}};
function sortTable(tableId, colIdx) {{
  var table = document.getElementById(tableId);
  var tbody = table.querySelector('tbody');
  var rows = Array.from(tbody.querySelectorAll('tr'));
  var key = tableId + '_' + colIdx;
  var asc = sortState[key] !== 'asc';
  sortState[key] = asc ? 'asc' : 'desc';

  // Reset all header arrows in this table
  table.querySelectorAll('th.sortable').forEach(function(th) {{
    th.classList.remove('asc', 'desc');
    th.querySelector('.arrow').textContent = '▲▼';
  }});
  var th = table.querySelector('th[data-col="' + colIdx + '"]');
  th.classList.add(asc ? 'asc' : 'desc');
  th.querySelector('.arrow').textContent = asc ? '▲' : '▼';

  rows.sort(function(a, b) {{
    var aVal = a.cells[colIdx].textContent.trim();
    var bVal = b.cells[colIdx].textContent.trim();
    // Special batch sort
    if (colIdx === 1) {{
      aVal = BATCH_RANK[aVal] !== undefined ? BATCH_RANK[aVal] : 99;
      bVal = BATCH_RANK[bVal] !== undefined ? BATCH_RANK[bVal] : 99;
      return asc ? aVal - bVal : bVal - aVal;
    }}
    return asc ? aVal.localeCompare(bVal) : bVal.localeCompare(aVal);
  }});
  rows.forEach(function(row) {{ tbody.appendChild(row); }});
}}

// ── Sortable dynamic table (main table) ──
var mainSortCol = null;
var mainSortAsc = true;
var currentFiltered = null;

const TD = {json.dumps(table_data)};

function sortMainTable(colIdx) {{
  if (mainSortCol === colIdx) {{
    mainSortAsc = !mainSortAsc;
  }} else {{
    mainSortCol = colIdx;
    mainSortAsc = true;
  }}
  // Update header arrows
  document.querySelectorAll('#mainTable th.sortable').forEach(function(th) {{
    th.classList.remove('asc', 'desc');
    th.querySelector('.arrow').textContent = '▲▼';
  }});
  var th = document.querySelector('#mainTable th[data-col="' + colIdx + '"]');
  th.classList.add(mainSortAsc ? 'asc' : 'desc');
  th.querySelector('.arrow').textContent = mainSortAsc ? '▲' : '▼';

  var data = currentFiltered || TD;
  var keys = ['name', 'batch', 'agent_type', 'vertical', 'tech', 'confidence'];
  var sortKey = keys[colIdx];

  var sorted = data.slice().sort(function(a, b) {{
    var aVal = sortKey === 'confidence' ? a[sortKey] : (a[sortKey] || '');
    var bVal = sortKey === 'confidence' ? b[sortKey] : (b[sortKey] || '');
    if (sortKey === 'batch') {{
      aVal = BATCH_RANK[aVal] !== undefined ? BATCH_RANK[aVal] : 99;
      bVal = BATCH_RANK[bVal] !== undefined ? BATCH_RANK[bVal] : 99;
      return mainSortAsc ? aVal - bVal : bVal - aVal;
    }}
    if (sortKey === 'confidence') {{
      return mainSortAsc ? aVal - bVal : bVal - aVal;
    }}
    return mainSortAsc ? aVal.localeCompare(bVal) : bVal.localeCompare(aVal);
  }});
  renderTable(sorted);
}}

function badgeClass(t) {{
  if (t === 'CaaS Platform') return 'badge-caas';
  if (t === 'Single-Purpose Agent') return 'badge-single';
  return 'badge-non';
}}

function renderTable(data) {{
  const tbody = document.querySelector('#mainTable tbody');
  tbody.innerHTML = data.map(function(c) {{
    return '<tr>' +
      '<td><a href="' + c.url + '" target="_blank">' + c.name + '</a></td>' +
      '<td>' + c.batch + '</td>' +
      '<td><span class="badge ' + badgeClass(c.agent_type) + '">' + c.agent_type + '</span></td>' +
      '<td>' + (c.vertical || '—') + '</td>' +
      '<td>' + (c.tech || '—') + '</td>' +
      '<td>' + Math.round(c.confidence * 100) + '%</td>' +
      '<td>' + (c.one_liner || '') + '</td>' +
    '</tr>';
  }}).join('');
  document.getElementById('rowCount').textContent = data.length + ' companies';
}}

function filterTable() {{
  var ft = document.getElementById('fType').value;
  var fv = document.getElementById('fVert').value;
  var fk = document.getElementById('fTech').value;
  var fb = document.getElementById('fBatch').value;
  var fs = document.getElementById('fSearch').value.toLowerCase();
  var filtered = TD.filter(function(c) {{
    return (!ft || c.agent_type === ft) &&
      (!fv || c.vertical === fv) &&
      (!fk || c.tech === fk) &&
      (!fb || c.batch === fb) &&
      (!fs || c.name.toLowerCase().indexOf(fs) >= 0 || (c.one_liner || '').toLowerCase().indexOf(fs) >= 0);
  }});
  currentFiltered = filtered;
  mainSortCol = null; mainSortAsc = true;
  document.querySelectorAll('#mainTable th.sortable').forEach(function(th) {{
    th.classList.remove('asc', 'desc');
    th.querySelector('.arrow').textContent = '▲▼';
  }});
  renderTable(filtered);
}}

renderTable(TD);

Chart.defaults.color = '#aaa';
Chart.defaults.borderColor = '#2a2d35';
var BLUE = '#3B82F6', GREEN = '#10B981', GRAY = '#374151', PURPLE = '#8B5CF6';
var COLORS = ['#3B82F6','#10B981','#F59E0B','#EF4444','#8B5CF6','#EC4899','#14B8A6','#F97316','#6366F1','#84CC16','#06B6D4','#E11D48','#A855F7','#22D3EE','#FB923C','#4ADE80'];

// 1. 3-way donut
new Chart(document.getElementById('donut3way'), {{
  type: 'doughnut',
  data: {{
    labels: ['🟦 CaaS Platform ({total_caas})', '🟩 Single-Purpose Agent ({total_single})', 'Non-Agent ({total_non})'],
    datasets: [{{ data: [{total_caas}, {total_single}, {total_non}], backgroundColor: [BLUE, GREEN, GRAY], borderWidth: 0 }}]
  }},
  options: {{ plugins: {{ legend: {{ position: 'bottom' }} }} }}
}});

// 2. Stacked bar by batch
new Chart(document.getElementById('stackedBatch'), {{
  type: 'bar',
  data: {{
    labels: {json.dumps(batch_short)},
    datasets: [
      {{ label: 'CaaS Platform', data: {json.dumps(caas_list)}, backgroundColor: BLUE }},
      {{ label: 'Single-Purpose Agent', data: {json.dumps(single_list)}, backgroundColor: GREEN }},
      {{ label: 'Non-Agent', data: {json.dumps(non_list)}, backgroundColor: GRAY }}
    ]
  }},
  options: {{
    scales: {{ x: {{ stacked: true }}, y: {{ stacked: true }} }},
    plugins: {{ legend: {{ position: 'bottom' }} }}
  }}
}});

// 3. Dual trend line
new Chart(document.getElementById('trendDual'), {{
  type: 'line',
  data: {{
    labels: {json.dumps(batch_short)},
    datasets: [
      {{
        label: '% Agent (of total)',
        data: {json.dumps(pct_agent)},
        borderColor: PURPLE, backgroundColor: 'rgba(139,92,246,0.1)',
        fill: true, tension: 0.3, pointRadius: 5, pointBackgroundColor: PURPLE
      }},
      {{
        label: '% CaaS (of agents)',
        data: {json.dumps(pct_caas)},
        borderColor: BLUE, backgroundColor: 'rgba(59,130,246,0.08)',
        fill: true, tension: 0.3, pointRadius: 5, pointBackgroundColor: BLUE,
        borderDash: [6, 3]
      }}
    ]
  }},
  options: {{
    scales: {{ y: {{ beginAtZero: true, max: 100, ticks: {{ callback: function(v) {{ return v + '%'; }} }} }} }},
    plugins: {{ tooltip: {{ callbacks: {{ label: function(ctx) {{ return ctx.dataset.label + ': ' + ctx.parsed.y + '%'; }} }} }} }}
  }}
}});

// 4. CaaS by vertical
new Chart(document.getElementById('caasVertBar'), {{
  type: 'bar',
  data: {{
    labels: {json.dumps(caas_v_labels)},
    datasets: [{{ data: {json.dumps(caas_v_values)}, backgroundColor: COLORS.slice(0, {len(caas_v_labels)}), borderWidth: 0 }}]
  }},
  options: {{ indexAxis: 'y', plugins: {{ legend: {{ display: false }} }}, scales: {{ x: {{ beginAtZero: true }} }} }}
}});

// 5. CaaS tech donut
new Chart(document.getElementById('caasTechDonut'), {{
  type: 'doughnut',
  data: {{
    labels: {json.dumps(tech_labels)},
    datasets: [{{ data: {json.dumps(tech_values)}, backgroundColor: COLORS.slice(0, {len(tech_labels)}), borderWidth: 0 }}]
  }},
  options: {{ plugins: {{ legend: {{ position: 'bottom' }} }} }}
}});

// 7. Single-Purpose by vertical
new Chart(document.getElementById('singleVertBar'), {{
  type: 'bar',
  data: {{
    labels: {json.dumps(single_v_labels)},
    datasets: [{{ data: {json.dumps(single_v_values)}, backgroundColor: COLORS.slice(0, {len(single_v_labels)}), borderWidth: 0 }}]
  }},
  options: {{ indexAxis: 'y', plugins: {{ legend: {{ display: false }} }}, scales: {{ x: {{ beginAtZero: true }} }} }}
}});

// 8. Side-by-side comparison
new Chart(document.getElementById('compareVert'), {{
  type: 'bar',
  data: {{
    labels: {json.dumps(all_verts_set)},
    datasets: [
      {{ label: 'CaaS Platform', data: {json.dumps(compare_caas)}, backgroundColor: BLUE }},
      {{ label: 'Single-Purpose', data: {json.dumps(compare_single)}, backgroundColor: GREEN }}
    ]
  }},
  options: {{
    indexAxis: 'y',
    plugins: {{ legend: {{ position: 'bottom' }} }},
    scales: {{ x: {{ beginAtZero: true }} }}
  }}
}});
</script>
</body>
</html>"""

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, "w") as f:
        f.write(html)
    print(f"Generated: {OUTPUT_FILE}")
    print(f"Open in browser: file://{os.path.abspath(OUTPUT_FILE)}")


if __name__ == "__main__":
    main()
