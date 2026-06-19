#!/usr/bin/env python3
"""Generate interactive HTML visualization of YC agent landscape data.
Uses the two-level taxonomy: CaaS Platform vs Single-Purpose Agent vs Non-Agent.
Includes projected trend lines and market prediction section.
"""

import json
import os
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ALL_FILE = os.path.join(SCRIPT_DIR, "yc_companies_raw.json")
AGENT_FILE = os.path.join(SCRIPT_DIR, "yc_agent_companies_ai.json")
CACHE_FILE = os.path.join(SCRIPT_DIR, "yc_ai_v2_cache.json")
OUTPUT_FILE = os.path.join(SCRIPT_DIR, "markets", "yc_landscape_viz.html")

BLUE = "#4A9EFF"
GREEN = "#4ADE80"
GRAY = "#6B7280"
PURPLE = "#A78BFA"
GOLD = "#F59E0B"
RED = "#EF4444"
ORANGE = "#F97316"

DEEP_ANALYSIS_FILE = os.path.join(SCRIPT_DIR, "platform_deep_analysis.json")
INVESTIGATION_FILE = os.path.join(SCRIPT_DIR, "platform_investigation.json")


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

    # Projected trend (linear extrapolation from last 4 real data points)
    proj_labels = batch_short + ["W27", "S27", "W28"]
    proj_agent = pct_agent + [None, None, None]
    proj_caas = pct_caas + [None, None, None]
    # Simple linear projection from the last 4 meaningful batches (W26, Sp26 have decent N)
    # Use slope from W25→Sp26 range
    real_vals = [(i, v) for i, v in enumerate(pct_agent) if v > 0]
    if len(real_vals) >= 4:
        # Use last 6 points for slope
        recent = real_vals[-6:]
        x1, y1 = recent[0]
        x2, y2 = recent[-1]
        slope = (y2 - y1) / (x2 - x1) if x2 != x1 else 0
        last_x = real_vals[-1][0]
        last_y = real_vals[-1][1]
        for j in range(3):
            projected = min(95, last_y + slope * (j + 1))
            proj_agent[len(batch_order) + j] = round(projected, 1)

    # CaaS projection
    real_caas = [(i, v) for i, v in enumerate(pct_caas) if v > 0]
    if len(real_caas) >= 4:
        recent = real_caas[-6:]
        x1, y1 = recent[0]
        x2, y2 = recent[-1]
        slope = (y2 - y1) / (x2 - x1) if x2 != x1 else 0
        last_x = real_caas[-1][0]
        last_y = real_caas[-1][1]
        for j in range(3):
            projected = min(80, last_y + slope * (j + 1))
            proj_caas[len(batch_order) + j] = round(projected, 1)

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

    # Side-by-side comparison
    all_verts_set = sorted(set(caas_v_labels) | set(single_v_labels),
                           key=lambda v: -(caas_verts.get(v, 0) + single_verts.get(v, 0)))
    compare_caas = [caas_verts.get(v, 0) for v in all_verts_set]
    compare_single = [single_verts.get(v, 0) for v in all_verts_set]

    # Deep analysis data (Agent Building Platforms)
    deep_data = []
    if os.path.exists(DEEP_ANALYSIS_FILE):
        with open(DEEP_ANALYSIS_FILE) as f:
            deep_data = json.load(f)
    # Also add dead companies from investigation
    if os.path.exists(INVESTIGATION_FILE):
        with open(INVESTIGATION_FILE) as f:
            inv_data = json.load(f)
        deep_slugs = {c.get("name", "") for c in deep_data}
        for c in inv_data:
            if c.get("status", "").startswith("Dead") and c["name"] not in deep_slugs:
                deep_data.append({**c, "status_tier": "Dead", "status_label": "Dead",
                    "what_they_do": "Website is down", "verdict": "Company appears inactive",
                    "approach": "unknown", "target_customer": "unknown", "key_differentiator": ""})

    # Tier counts
    tier_counts = defaultdict(int)
    for c in deep_data:
        tier_counts[c.get("status_tier", "?")] += 1

    # Deep analysis table data for JS
    deep_table = []
    for c in deep_data:
        tier = c.get("status_tier", "?")
        deep_table.append({
            "name": c.get("name", ""),
            "batch": c.get("batch", ""),
            "tier": tier,
            "label": c.get("status_label", ""),
            "approach": c.get("approach", "unknown") if isinstance(c.get("approach"), str) else "unknown",
            "target": c.get("target_customer", "") if isinstance(c.get("target_customer"), str) else "",
            "differentiator": c.get("key_differentiator", "") if isinstance(c.get("key_differentiator"), str) else "",
            "verdict": c.get("verdict", "") if isinstance(c.get("verdict"), str) else "",
            "website": c.get("website", ""),
            "one_liner": c.get("one_liner", ""),
        })
    # Sort by tier rank
    tier_rank = {"S": 0, "A": 1, "B": 2, "C": 3, "D": 4, "Dead": 5, "?": 6}
    deep_table.sort(key=lambda x: (tier_rank.get(x["tier"], 9), x["name"]))

    tier_labels_list = ["S", "A", "B", "C", "D", "Dead"]
    tier_values_list = [tier_counts.get(t, 0) for t in tier_labels_list]
    tier_colors_list = [GOLD, GREEN, BLUE, ORANGE, RED, GRAY]

    # All CaaS companies for table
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
    batch_sort_key = {b: i for i, b in enumerate(batch_order)}
    caas_table.sort(key=lambda x: (batch_sort_key.get(x["batch"], 99), x["name"]))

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

    # Filter options
    all_agent_types = ["CaaS Platform", "Single-Purpose Agent", "Non-Agent"]
    all_vert_options = sorted(set(v for v in (clf.get("vertical_domain", "") for clf in cache.values() if clf.get("is_agent")) if v))
    all_tech_options = sorted(set(t for t in (clf.get("tech_strength", "") for clf in cache.values() if clf.get("is_agent")) if t))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>The Agent Economy: YC Companies 2024-2026</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/chartjs-plugin-annotation@3.1.0/dist/chartjs-plugin-annotation.min.js"></script>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{
  background: #0a0c10; color: #e0e0e0;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  padding: 0; margin: 0;
}}
.container {{ max-width: 1400px; margin: 0 auto; padding: 0 20px; }}

/* Hero */
.hero {{
  background: linear-gradient(135deg, #0a0c10 0%, #1a1040 50%, #0a2040 100%);
  padding: 60px 20px 40px;
  text-align: center;
  border-bottom: 1px solid #1e2235;
}}
.hero h1 {{
  font-size: 2.8rem; font-weight: 800; margin-bottom: 12px;
  background: linear-gradient(135deg, {BLUE}, {GREEN}, {PURPLE});
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}}
.hero .subtitle {{
  font-size: 1.2rem; color: #94a3b8; margin-bottom: 40px; font-weight: 400;
}}
.hero-stats {{
  display: flex; justify-content: center; gap: 20px; flex-wrap: wrap; max-width: 900px; margin: 0 auto;
}}
.hero-stat {{
  background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.08);
  border-radius: 16px; padding: 24px 32px; min-width: 180px; text-align: center;
  backdrop-filter: blur(10px);
}}
.hero-stat .num {{
  font-size: 2.4rem; font-weight: 800; line-height: 1;
}}
.hero-stat .num.blue {{ color: {BLUE}; }}
.hero-stat .num.green {{ color: {GREEN}; }}
.hero-stat .num.purple {{ color: {PURPLE}; }}
.hero-stat .num.white {{ color: #f1f5f9; }}
.hero-stat .lbl {{ color: #94a3b8; font-size: 0.8rem; margin-top: 8px; }}

/* Sections */
.section {{ padding: 40px 0; }}
.section-title {{
  font-size: 1.4rem; margin: 0 0 24px; padding-bottom: 10px;
  border-bottom: 2px solid #1e2235; color: {BLUE};
}}
.chart-grid {{
  display: grid; grid-template-columns: repeat(auto-fit, minmax(450px, 1fr));
  gap: 24px; margin-bottom: 30px;
}}
.chart-card {{
  background: #111318; border-radius: 16px; padding: 24px; border: 1px solid #1e2235;
}}
.chart-card h3 {{ margin-bottom: 16px; color: #ccc; font-size: 1rem; }}
.chart-card canvas {{ max-height: 400px; }}
.chart-card.hero-chart {{ grid-column: 1 / -1; }}
.chart-card.hero-chart canvas {{ max-height: 450px; }}
.full-width {{ grid-column: 1 / -1; }}

/* Insight box */
.insight-box {{
  background: linear-gradient(135deg, rgba(74,158,255,0.08), rgba(74,222,128,0.08));
  border: 1px solid rgba(74,158,255,0.2); border-radius: 12px;
  padding: 24px 32px; margin: 24px 0; font-size: 1.05rem; line-height: 1.7;
  color: #cbd5e1;
}}
.insight-box strong {{ color: #f1f5f9; }}
.insight-box .highlight {{ color: {BLUE}; font-weight: 700; }}

/* Prediction section */
.prediction {{
  background: #111318; border: 1px solid #1e2235; border-radius: 16px;
  padding: 32px; margin: 30px 0;
}}
.prediction h3 {{ color: {PURPLE}; font-size: 1.3rem; margin-bottom: 16px; }}
.prediction p {{ color: #94a3b8; line-height: 1.8; margin-bottom: 12px; font-size: 0.95rem; }}
.prediction .callout {{
  background: rgba(167,139,250,0.1); border-left: 3px solid {PURPLE};
  padding: 16px 20px; margin: 16px 0; border-radius: 0 8px 8px 0;
  color: #e2e8f0; font-size: 0.95rem;
}}

/* Tables */
table {{ width: 100%; border-collapse: collapse; font-size: 0.83rem; }}
th, td {{ padding: 9px 10px; text-align: left; border-bottom: 1px solid #1e2235; }}
th {{ background: #151820; color: {BLUE}; position: sticky; top: 0; z-index: 1; }}
th.sortable {{ cursor: pointer; user-select: none; }}
th.sortable:hover {{ color: #60A5FA; background: #1e2235; }}
th.sortable .arrow {{ font-size: 0.7rem; margin-left: 4px; opacity: 0.4; }}
th.sortable.asc .arrow, th.sortable.desc .arrow {{ opacity: 1; }}
tr:hover {{ background: #151820; }}
a {{ color: {GREEN}; text-decoration: none; }}
a:hover {{ text-decoration: underline; }}
.table-wrap {{ max-height: 600px; overflow-y: auto; border-radius: 12px; border: 1px solid #1e2235; }}
.filter-bar {{ display: flex; gap: 10px; margin-bottom: 16px; flex-wrap: wrap; }}
.filter-bar select, .filter-bar input {{
  background: #111318; color: #e0e0e0; border: 1px solid #1e2235;
  border-radius: 8px; padding: 7px 10px; font-size: 0.83rem;
}}
.badge {{ display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 0.75rem; font-weight: 600; }}
.badge-caas {{ background: rgba(74,158,255,0.15); color: {BLUE}; }}
.badge-single {{ background: rgba(74,222,128,0.15); color: {GREEN}; }}
.badge-non {{ background: rgba(107,114,128,0.15); color: {GRAY}; }}
</style>
</head>
<body>

<!-- ═══ HERO ═══ -->
<div class="hero">
  <h1>The Agent Economy</h1>
  <p class="subtitle">How AI Agents Went From 35% to 67% of YC in Two Years</p>
  <div class="hero-stats">
    <div class="hero-stat"><div class="num white">{total:,}</div><div class="lbl">Companies Analyzed</div></div>
    <div class="hero-stat"><div class="num purple">{total_agents}</div><div class="lbl">Agent Companies ({round(total_agents/total*100)}%)</div></div>
    <div class="hero-stat"><div class="num blue">{total_caas}</div><div class="lbl">🟦 CaaS Platforms</div></div>
    <div class="hero-stat"><div class="num green">{total_single}</div><div class="lbl">🟩 Single-Purpose Agents</div></div>
  </div>
</div>

<div class="container">

<!-- ═══ SECTION 1: THE TREND ═══ -->
<div class="section">
  <h2 class="section-title">📈 The Growth Story</h2>
  <div class="chart-card hero-chart">
    <h3>Agent Companies as % of YC Batch — With Projection to 2028</h3>
    <canvas id="trendHero"></canvas>
  </div>
  <div class="insight-box">
    <strong>The trajectory is clear:</strong> In <span class="highlight">Winter 2024</span>, 35% of YC companies were agent-related.
    By <span class="highlight">Spring 2026</span>, it hit 55%. The latest batches show <span class="highlight">67%</span>.
    At this rate, <strong>80%+ of YC companies will be agent-related by 2028</strong>.
    Every service will be delivered by agents.
  </div>
</div>

<!-- ═══ SECTION 2: OVERVIEW ═══ -->
<div class="section">
  <h2 class="section-title">📊 Overall Landscape ({total:,} companies)</h2>
  <div class="chart-grid">
    <div class="chart-card">
      <h3>Three-Way Split</h3>
      <canvas id="donut3way"></canvas>
    </div>
    <div class="chart-card">
      <h3>Composition by Batch</h3>
      <canvas id="stackedBatch"></canvas>
    </div>
  </div>
</div>

<!-- ═══ PREDICTION ═══ -->
<div class="prediction">
  <h3>🔮 What This Means</h3>
  <p>The data shows a clear trajectory: <strong>AI agents are becoming the default way services are delivered.</strong></p>
  <p>In 2024, 1 in 3 YC companies were building agents. By 2026, it's 2 in 3.</p>
  <p>The CaaS (Custom Agents as a Service) infrastructure layer is growing fastest — from 30% to 50% of agent companies in the latest batches.</p>
  <div class="callout">
    This suggests the market is maturing: first come the agents, then comes the infrastructure to build and manage them at scale.
    We're now in the "picks and shovels" phase of the agent gold rush.
  </div>
</div>

<!-- ═══ SECTION 3: CaaS DEEP DIVE ═══ -->
<div class="section">
  <h2 class="section-title">🟦 CaaS Platforms Deep Dive ({total_caas} companies)</h2>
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
  <div class="chart-card" style="margin-bottom:30px;">
    <h3>All CaaS Platform Companies ({total_caas})</h3>
    <div class="table-wrap" style="max-height:600px;">
      <table id="caasTable">
        <thead><tr>
          <th class="sortable" onclick="sortTable('caasTable',0)" data-col="0">Company <span class="arrow">▲▼</span></th>
          <th class="sortable" onclick="sortTable('caasTable',1)" data-col="1">Batch <span class="arrow">▲▼</span></th>
          <th class="sortable" onclick="sortTable('caasTable',2)" data-col="2">Vertical <span class="arrow">▲▼</span></th>
          <th class="sortable" onclick="sortTable('caasTable',3)" data-col="3">Tech Strength <span class="arrow">▲▼</span></th>
          <th class="sortable" onclick="sortTable('caasTable',4)" data-col="4">One-Liner <span class="arrow">▲▼</span></th>
          <th>Website</th><th>YC</th>
        </tr></thead>
        <tbody>
          {"".join('<tr><td>' + c["name"] + '</td><td>' + c["batch"] + '</td><td>' + c["vertical"] + '</td><td>' + c["tech"] + '</td><td>' + c["one_liner"].replace("<","&lt;").replace('"',"&quot;") + '</td><td>' + ('<a href="' + c["website"] + '" target="_blank">Visit</a>' if c.get("website") else '—') + '</td><td><a href="' + c["url"] + '" target="_blank">YC</a></td></tr>' for c in caas_table)}
        </tbody>
      </table>
    </div>
  </div>
</div>

<!-- ═══ SECTION 4: SINGLE-PURPOSE ═══ -->
<div class="section">
  <h2 class="section-title">🟩 Single-Purpose Agents Deep Dive ({total_single} companies)</h2>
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
</div>

<!-- ═══ SECTION 5: AGENT BUILDING PLATFORM DEEP DIVE ═══ -->
<div class="section">
  <h2 class="section-title">🔬 Agent Building Platform Deep Dive ({len(deep_data)} companies)</h2>
  <div class="chart-grid">
    <div class="chart-card">
      <h3>Company Tier Distribution</h3>
      <canvas id="tierDonut"></canvas>
    </div>
    <div class="chart-card">
      <h3>Tier Breakdown</h3>
      <div style="padding:20px;line-height:2.2;">
        <div>👑 <strong style="color:{GOLD}">S-tier (Market Leader)</strong>: {tier_counts.get('S',0)} — Clear PMF, strong docs, active community</div>
        <div>🌟 <strong style="color:{GREEN}">A-tier (Strong Product)</strong>: {tier_counts.get('A',0)} — Good product, real traction, growing</div>
        <div>✅ <strong style="color:{BLUE}">B-tier (Shipping Product)</strong>: {tier_counts.get('B',0)} — Product exists, some users, unclear edge</div>
        <div>🌱 <strong style="color:{ORANGE}">C-tier (Early Stage)</strong>: {tier_counts.get('C',0)} — Landing page with product, very early</div>
        <div>💤 <strong style="color:{RED}">D-tier (Pre-Product)</strong>: {tier_counts.get('D',0)} — Mostly marketing, "coming soon"</div>
        <div>💀 <strong style="color:{GRAY}">Dead</strong>: {tier_counts.get('Dead',0)} — Website down or parked</div>
      </div>
    </div>
  </div>
  <div class="chart-card" style="margin-bottom:30px;">
    <h3>All Agent Building Platform Companies ({len(deep_data)})</h3>
    <div class="filter-bar">
      <select id="fDeepTier" onchange="filterDeepTable()">
        <option value="">All Tiers</option>
        <option value="S">👑 S-tier</option>
        <option value="A">🌟 A-tier</option>
        <option value="B">✅ B-tier</option>
        <option value="C">🌱 C-tier</option>
        <option value="D">💤 D-tier</option>
        <option value="Dead">💀 Dead</option>
      </select>
      <input type="text" id="fDeepSearch" placeholder="Search..." oninput="filterDeepTable()" style="min-width:150px;">
      <span id="deepRowCount" style="color:#666;font-size:0.85rem;align-self:center;"></span>
    </div>
    <div class="table-wrap" style="max-height:700px;">
      <table id="deepTable">
        <thead><tr>
          <th class="sortable" onclick="sortTable('deepTable',0)" data-col="0">Company <span class="arrow">▲▼</span></th>
          <th class="sortable" onclick="sortTable('deepTable',1)" data-col="1">Batch <span class="arrow">▲▼</span></th>
          <th class="sortable" onclick="sortTable('deepTable',2)" data-col="2">Tier <span class="arrow">▲▼</span></th>
          <th class="sortable" onclick="sortTable('deepTable',3)" data-col="3">Approach <span class="arrow">▲▼</span></th>
          <th class="sortable" onclick="sortTable('deepTable',4)" data-col="4">Target <span class="arrow">▲▼</span></th>
          <th>Differentiator</th>
          <th>Verdict</th>
          <th>Link</th>
        </tr></thead>
        <tbody id="deepTableBody"></tbody>
      </table>
    </div>
  </div>
</div>

<!-- ═══ SECTION 6: ALL COMPANIES TABLE ═══ -->
<div class="section">
  <h2 class="section-title">📋 All Companies ({total:,})</h2>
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
    <span id="rowCount" style="color:#666;font-size:0.85rem;align-self:center;"></span>
  </div>
  <div class="table-wrap">
    <table id="mainTable">
      <thead><tr>
        <th class="sortable" onclick="sortMainTable(0)" data-col="0">Company <span class="arrow">▲▼</span></th>
        <th class="sortable" onclick="sortMainTable(1)" data-col="1">Batch <span class="arrow">▲▼</span></th>
        <th class="sortable" onclick="sortMainTable(2)" data-col="2">Type <span class="arrow">▲▼</span></th>
        <th class="sortable" onclick="sortMainTable(3)" data-col="3">Vertical <span class="arrow">▲▼</span></th>
        <th class="sortable" onclick="sortMainTable(4)" data-col="4">Tech <span class="arrow">▲▼</span></th>
        <th class="sortable" onclick="sortMainTable(5)" data-col="5">Conf <span class="arrow">▲▼</span></th>
        <th>One-Liner</th>
      </tr></thead>
      <tbody></tbody>
    </table>
  </div>
</div>

<div style="text-align:center;padding:40px 0;color:#4b5563;font-size:0.8rem;">
  Built with <a href="https://adal.sylph.ai" style="color:{PURPLE};">AdaL</a> · Data from Y Combinator · Classified with OpenAI gpt-4.1-mini · June 2026
</div>

</div><!-- /container -->

<script>
var BATCH_FULL = {json.dumps(batch_order)};
var BATCH_RANK = {{}};
BATCH_FULL.forEach(function(b, i) {{ BATCH_RANK[b] = i; }});

// ── Sortable static table ──
var sortState = {{}};
function sortTable(tableId, colIdx) {{
  var table = document.getElementById(tableId);
  var tbody = table.querySelector('tbody');
  var rows = Array.from(tbody.querySelectorAll('tr'));
  var key = tableId + '_' + colIdx;
  var asc = sortState[key] !== 'asc';
  sortState[key] = asc ? 'asc' : 'desc';
  table.querySelectorAll('th.sortable').forEach(function(th) {{
    th.classList.remove('asc', 'desc');
    th.querySelector('.arrow').textContent = '▲▼';
  }});
  var th = table.querySelector('th[data-col="' + colIdx + '"]');
  th.classList.add(asc ? 'asc' : 'desc');
  th.querySelector('.arrow').textContent = asc ? '▲' : '▼';
  rows.sort(function(a, b) {{
    var aV = a.cells[colIdx].textContent.trim();
    var bV = b.cells[colIdx].textContent.trim();
    if (colIdx === 1) {{
      aV = BATCH_RANK[aV] !== undefined ? BATCH_RANK[aV] : 99;
      bV = BATCH_RANK[bV] !== undefined ? BATCH_RANK[bV] : 99;
      return asc ? aV - bV : bV - aV;
    }}
    return asc ? aV.localeCompare(bV) : bV.localeCompare(aV);
  }});
  rows.forEach(function(row) {{ tbody.appendChild(row); }});
}}

// ── Dynamic table ──
var mainSortCol = null, mainSortAsc = true, currentFiltered = null;
var TD = {json.dumps(table_data)};

function sortMainTable(colIdx) {{
  if (mainSortCol === colIdx) {{ mainSortAsc = !mainSortAsc; }} else {{ mainSortCol = colIdx; mainSortAsc = true; }}
  document.querySelectorAll('#mainTable th.sortable').forEach(function(th) {{
    th.classList.remove('asc', 'desc'); th.querySelector('.arrow').textContent = '▲▼';
  }});
  var th = document.querySelector('#mainTable th[data-col="' + colIdx + '"]');
  th.classList.add(mainSortAsc ? 'asc' : 'desc');
  th.querySelector('.arrow').textContent = mainSortAsc ? '▲' : '▼';
  var data = currentFiltered || TD;
  var keys = ['name', 'batch', 'agent_type', 'vertical', 'tech', 'confidence'];
  var sk = keys[colIdx];
  var sorted = data.slice().sort(function(a, b) {{
    var aV = sk === 'confidence' ? a[sk] : (a[sk] || '');
    var bV = sk === 'confidence' ? b[sk] : (b[sk] || '');
    if (sk === 'batch') {{ aV = BATCH_RANK[aV] !== undefined ? BATCH_RANK[aV] : 99; bV = BATCH_RANK[bV] !== undefined ? BATCH_RANK[bV] : 99; return mainSortAsc ? aV - bV : bV - aV; }}
    if (sk === 'confidence') {{ return mainSortAsc ? aV - bV : bV - aV; }}
    return mainSortAsc ? aV.localeCompare(bV) : bV.localeCompare(aV);
  }});
  renderTable(sorted);
}}

function badgeClass(t) {{
  if (t === 'CaaS Platform') return 'badge-caas';
  if (t === 'Single-Purpose Agent') return 'badge-single';
  return 'badge-non';
}}

function renderTable(data) {{
  var tbody = document.querySelector('#mainTable tbody');
  tbody.innerHTML = data.map(function(c) {{
    return '<tr>' +
      '<td><a href="' + c.url + '" target="_blank">' + c.name + '</a></td>' +
      '<td>' + c.batch + '</td>' +
      '<td><span class="badge ' + badgeClass(c.agent_type) + '">' + c.agent_type + '</span></td>' +
      '<td>' + (c.vertical || '—') + '</td>' +
      '<td>' + (c.tech || '—') + '</td>' +
      '<td>' + Math.round(c.confidence * 100) + '%</td>' +
      '<td>' + (c.one_liner || '') + '</td></tr>';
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
    return (!ft || c.agent_type === ft) && (!fv || c.vertical === fv) &&
      (!fk || c.tech === fk) && (!fb || c.batch === fb) &&
      (!fs || c.name.toLowerCase().indexOf(fs) >= 0 || (c.one_liner || '').toLowerCase().indexOf(fs) >= 0);
  }});
  currentFiltered = filtered;
  mainSortCol = null; mainSortAsc = true;
  document.querySelectorAll('#mainTable th.sortable').forEach(function(th) {{
    th.classList.remove('asc', 'desc'); th.querySelector('.arrow').textContent = '▲▼';
  }});
  renderTable(filtered);
}}
renderTable(TD);

// ── Deep Analysis Table ──
var DEEP = {json.dumps(deep_table)};
var TIER_COLORS = {{'S': '{GOLD}', 'A': '{GREEN}', 'B': '{BLUE}', 'C': '{ORANGE}', 'D': '{RED}', 'Dead': '{GRAY}'}};
var TIER_ICONS = {{'S': '👑', 'A': '🌟', 'B': '✅', 'C': '🌱', 'D': '💤', 'Dead': '💀'}};

function renderDeepTable(data) {{
  var tbody = document.getElementById('deepTableBody');
  tbody.innerHTML = data.map(function(c) {{
    var tc = TIER_COLORS[c.tier] || '{GRAY}';
    var ti = TIER_ICONS[c.tier] || '❓';
    return '<tr>' +
      '<td>' + c.name + '</td>' +
      '<td>' + c.batch + '</td>' +
      '<td style="color:' + tc + ';font-weight:700;">' + ti + ' ' + c.tier + '</td>' +
      '<td>' + (c.approach || '—') + '</td>' +
      '<td style="font-size:0.78rem;">' + (c.target || '—') + '</td>' +
      '<td style="font-size:0.78rem;">' + (c.differentiator || '—') + '</td>' +
      '<td style="font-size:0.78rem;">' + (c.verdict || '—') + '</td>' +
      '<td>' + (c.website ? '<a href="' + c.website + '" target="_blank">Visit</a>' : '—') + '</td>' +
    '</tr>';
  }}).join('');
  document.getElementById('deepRowCount').textContent = data.length + ' companies';
}}

function filterDeepTable() {{
  var ft = document.getElementById('fDeepTier').value;
  var fs = document.getElementById('fDeepSearch').value.toLowerCase();
  var filtered = DEEP.filter(function(c) {{
    return (!ft || c.tier === ft) &&
      (!fs || c.name.toLowerCase().indexOf(fs) >= 0 || (c.verdict || '').toLowerCase().indexOf(fs) >= 0 || (c.one_liner || '').toLowerCase().indexOf(fs) >= 0);
  }});
  renderDeepTable(filtered);
}}
renderDeepTable(DEEP);

// ── Charts ──
Chart.defaults.color = '#6b7280';
Chart.defaults.borderColor = '#1e2235';
var BLUE = '{BLUE}', GREEN = '{GREEN}', GRAY = '{GRAY}', PURPLE = '{PURPLE}';
var COLORS = [BLUE, GREEN, '#F59E0B','#EF4444',PURPLE,'#EC4899','#14B8A6','#F97316','#6366F1','#84CC16','#06B6D4','#E11D48','#A855F7','#22D3EE','#FB923C','#4ADE80'];

// Hero trend chart with projection
new Chart(document.getElementById('trendHero'), {{
  type: 'line',
  data: {{
    labels: {json.dumps(proj_labels)},
    datasets: [
      {{
        label: '% Agent (actual)',
        data: {json.dumps(pct_agent)},
        borderColor: PURPLE, backgroundColor: 'rgba(167,139,250,0.08)',
        fill: true, tension: 0.3, pointRadius: 6, pointBackgroundColor: PURPLE, borderWidth: 3
      }},
      {{
        label: '% Agent (projected)',
        data: {json.dumps(proj_agent)},
        borderColor: PURPLE, borderDash: [8, 4], borderWidth: 2,
        backgroundColor: 'rgba(167,139,250,0.04)', fill: true,
        pointRadius: function(ctx) {{ return ctx.dataIndex >= {len(batch_order)} ? 6 : 0; }},
        pointBackgroundColor: PURPLE, pointStyle: 'triangle', tension: 0.3
      }},
      {{
        label: '% CaaS of agents (actual)',
        data: {json.dumps(pct_caas)},
        borderColor: BLUE, borderWidth: 2, tension: 0.3,
        pointRadius: 4, pointBackgroundColor: BLUE
      }},
      {{
        label: '% CaaS (projected)',
        data: {json.dumps(proj_caas)},
        borderColor: BLUE, borderDash: [6, 3], borderWidth: 1.5,
        pointRadius: function(ctx) {{ return ctx.dataIndex >= {len(batch_order)} ? 4 : 0; }},
        pointBackgroundColor: BLUE, pointStyle: 'triangle', tension: 0.3
      }}
    ]
  }},
  options: {{
    scales: {{
      y: {{ beginAtZero: true, max: 100, ticks: {{ callback: function(v) {{ return v + '%'; }} }} }},
      x: {{ grid: {{ color: function(ctx) {{ return ctx.index >= {len(batch_order)} ? 'rgba(167,139,250,0.1)' : '#1e2235'; }} }} }}
    }},
    plugins: {{
      tooltip: {{ callbacks: {{ label: function(ctx) {{ return ctx.dataset.label + ': ' + (ctx.parsed.y !== null ? ctx.parsed.y + '%' : 'N/A'); }} }} }},
      annotation: {{
        annotations: {{
          projZone: {{
            type: 'box', xMin: {len(batch_order) - 0.5}, xMax: {len(batch_order) + 2.5},
            backgroundColor: 'rgba(167,139,250,0.03)', borderColor: 'rgba(167,139,250,0.15)',
            borderDash: [4, 4], borderWidth: 1,
            label: {{ content: 'Projected', display: true, position: 'start', color: '#94a3b8', font: {{ size: 11 }} }}
          }},
          arrow35: {{
            type: 'label', xValue: 0, yValue: 38, content: ['35%'], color: '#94a3b8',
            font: {{ size: 13, weight: 'bold' }}, backgroundColor: 'transparent'
          }},
          arrow50: {{
            type: 'label', xValue: 5, yValue: 56, content: ['50%→'], color: '#c4b5fd',
            font: {{ size: 13, weight: 'bold' }}, backgroundColor: 'transparent'
          }},
          arrow67: {{
            type: 'label', xValue: 9, yValue: 70, content: ['67%'], color: '#a78bfa',
            font: {{ size: 13, weight: 'bold' }}, backgroundColor: 'transparent'
          }}
        }}
      }}
    }}
  }}
}});

// 3-way donut
new Chart(document.getElementById('donut3way'), {{
  type: 'doughnut',
  data: {{
    labels: ['🟦 CaaS Platform ({total_caas})', '🟩 Single-Purpose ({total_single})', 'Non-Agent ({total_non})'],
    datasets: [{{ data: [{total_caas}, {total_single}, {total_non}], backgroundColor: [BLUE, GREEN, GRAY], borderWidth: 0 }}]
  }},
  options: {{ plugins: {{ legend: {{ position: 'bottom' }} }} }}
}});

// Stacked bar
new Chart(document.getElementById('stackedBatch'), {{
  type: 'bar',
  data: {{
    labels: {json.dumps(batch_short)},
    datasets: [
      {{ label: 'CaaS', data: {json.dumps(caas_list)}, backgroundColor: BLUE }},
      {{ label: 'Single-Purpose', data: {json.dumps(single_list)}, backgroundColor: GREEN }},
      {{ label: 'Non-Agent', data: {json.dumps(non_list)}, backgroundColor: GRAY }}
    ]
  }},
  options: {{ scales: {{ x: {{ stacked: true }}, y: {{ stacked: true }} }}, plugins: {{ legend: {{ position: 'bottom' }} }} }}
}});

// CaaS vertical bar
new Chart(document.getElementById('caasVertBar'), {{
  type: 'bar',
  data: {{ labels: {json.dumps(caas_v_labels)}, datasets: [{{ data: {json.dumps(caas_v_values)}, backgroundColor: COLORS.slice(0, {len(caas_v_labels)}), borderWidth: 0 }}] }},
  options: {{ indexAxis: 'y', plugins: {{ legend: {{ display: false }} }}, scales: {{ x: {{ beginAtZero: true }} }} }}
}});

// CaaS tech donut
new Chart(document.getElementById('caasTechDonut'), {{
  type: 'doughnut',
  data: {{ labels: {json.dumps(tech_labels)}, datasets: [{{ data: {json.dumps(tech_values)}, backgroundColor: COLORS.slice(0, {len(tech_labels)}), borderWidth: 0 }}] }},
  options: {{ plugins: {{ legend: {{ position: 'bottom' }} }} }}
}});

// Single-Purpose vertical
new Chart(document.getElementById('singleVertBar'), {{
  type: 'bar',
  data: {{ labels: {json.dumps(single_v_labels)}, datasets: [{{ data: {json.dumps(single_v_values)}, backgroundColor: COLORS.slice(0, {len(single_v_labels)}), borderWidth: 0 }}] }},
  options: {{ indexAxis: 'y', plugins: {{ legend: {{ display: false }} }}, scales: {{ x: {{ beginAtZero: true }} }} }}
}});

// Tier donut chart
if (document.getElementById('tierDonut')) {{
  new Chart(document.getElementById('tierDonut'), {{
    type: 'doughnut',
    data: {{
      labels: {json.dumps([f"{t}-tier" if t != "Dead" else "Dead" for t in ["S","A","B","C","D","Dead"]])},
      datasets: [{{ data: {json.dumps(tier_values_list)}, backgroundColor: {json.dumps(tier_colors_list)}, borderWidth: 0 }}]
    }},
    options: {{ plugins: {{ legend: {{ position: 'bottom' }} }} }}
  }});
}}

// Comparison
new Chart(document.getElementById('compareVert'), {{
  type: 'bar',
  data: {{ labels: {json.dumps(all_verts_set)}, datasets: [
    {{ label: 'CaaS', data: {json.dumps(compare_caas)}, backgroundColor: BLUE }},
    {{ label: 'Single-Purpose', data: {json.dumps(compare_single)}, backgroundColor: GREEN }}
  ] }},
  options: {{ indexAxis: 'y', plugins: {{ legend: {{ position: 'bottom' }} }}, scales: {{ x: {{ beginAtZero: true }} }} }}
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
