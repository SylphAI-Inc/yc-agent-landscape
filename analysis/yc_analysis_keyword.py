#!/usr/bin/env python3
"""
YC Batch Analysis - Identifies and categorizes AI Agent companies
from recent YC batches.
"""

import json
import os
import re
from collections import defaultdict
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FILE = os.path.join(SCRIPT_DIR, "yc_companies_raw.json")
REPORT_FILE = os.path.join(SCRIPT_DIR, "markets", "yc_agents_landscape.md")

# Keywords for identifying agent-related companies
AGENT_KEYWORDS_STRONG = [
    r"\bagent[s]?\b",
    r"\bai agent[s]?\b",
    r"\bautonomous agent",
    r"\bmulti-agent",
    r"\bagentic\b",
    r"\bdigital worker",
    r"\bai worker",
    r"\bai employee",
    r"\bagent platform",
    r"\bagent api",
    r"\bagent builder",
    r"\bagent orchestrat",
    r"\bagent infrastructure",
]

AGENT_KEYWORDS_MODERATE = [
    r"\bcopilot\b",
    r"\bai assistant",
    r"\bai-native\b",
    r"\bai-powered\b",
    r"\bworkflow automation",
    r"\bautonomous\b",
    r"\bai automat",
    r"\brobot(?:ic)? process",
    r"\brpa\b",
    r"\bllm[- ]powered",
    r"\blarge language model",
]

# Subcategory classification rules
SUBCATEGORIES = {
    "Agent Building Platforms": [
        r"no[- ]code", r"low[- ]code", r"build.*agent", r"create.*agent",
        r"agent.*builder", r"agent.*platform", r"deploy.*agent",
        r"spawn.*agent", r"agent.*framework",
    ],
    "Agent Infrastructure": [
        r"orchestrat", r"evaluat", r"monitor", r"observ",
        r"infrastructure.*agent", r"agent.*infrastructure",
        r"runtime.*agent", r"agent.*runtime", r"agent.*security",
        r"auth.*agent", r"agent.*auth", r"agent.*log",
        r"agent.*compress", r"agent.*context", r"agent.*memory",
        r"insurance.*agent", r"agent.*insurance", r"liability.*agent",
        r"debit.*card.*agent", r"card.*agent", r"payment.*agent",
        r"agent.*payment", r"pricing.*ai", r"value.*deliver",
    ],
    "Vertical Agent Solutions": [
        r"customer.*support", r"customer.*service", r"customer.*operations",
        r"sales.*agent", r"agent.*sales", r"sdr\b", r"bdr\b",
        r"coding.*agent", r"code.*agent", r"software.*engineer",
        r"healthcare.*agent", r"medical.*agent", r"clinical",
        r"legal.*agent", r"compliance.*agent",
        r"finance.*agent", r"accounting.*agent", r"order.*cash",
        r"property.*management", r"real.*estate",
        r"e-commerce", r"retail",
        r"research.*agent", r"investor",
        r"drug.*team", r"fda", r"regulatory",
        r"insurance.*department", r"credentialing",
        r"primary.*healthcare", r"patient.*engagement",
        r"consulting", r"business.*process",
        r"supply.*chain", r"defense",
    ],
    "Agent APIs / Developer Tools": [
        r"api\b", r"sdk\b", r"developer.*tool", r"dev.*tool",
        r"open[- ]source", r"library", r"framework",
        r"voice.*ai.*model", r"model.*hardware",
    ],
    "AI-Native Vertical Software": [
        r"ai[- ]native", r"ai[- ]powered", r"ai[- ]first",
        r"operating.*system", r"\bos\b.*for",
        r"automat.*(?:business|workflow|process|operation)",
    ],
}


def score_company(company: dict) -> tuple[float, list[str]]:
    """Score a company on how agent-related it is. Returns (score, matched_keywords)."""
    text = " ".join([
        company.get("name", ""),
        company.get("one_liner", ""),
        company.get("long_description", ""),
        " ".join(company.get("tags", [])),
        " ".join(company.get("industries", [])),
        company.get("subindustry", ""),
    ]).lower()

    score = 0.0
    matches = []

    for pattern in AGENT_KEYWORDS_STRONG:
        if re.search(pattern, text, re.IGNORECASE):
            score += 2.0
            matches.append(pattern)

    for pattern in AGENT_KEYWORDS_MODERATE:
        if re.search(pattern, text, re.IGNORECASE):
            score += 1.0
            matches.append(pattern)

    return score, matches


def classify_subcategory(company: dict) -> str:
    """Classify an agent company into a subcategory."""
    text = " ".join([
        company.get("name", ""),
        company.get("one_liner", ""),
        company.get("long_description", ""),
        " ".join(company.get("tags", [])),
    ]).lower()

    best_cat = "Other / Uncategorized"
    best_count = 0

    for category, patterns in SUBCATEGORIES.items():
        count = sum(1 for p in patterns if re.search(p, text, re.IGNORECASE))
        if count > best_count:
            best_count = count
            best_cat = category

    return best_cat


def generate_report(companies: list[dict], agent_companies: list[dict]) -> str:
    """Generate the markdown analysis report."""
    lines = []
    lines.append("# YC Agents Landscape: Recent Batches Analysis")
    lines.append("")
    lines.append(f"> Generated: {datetime.now().strftime('%Y-%m-%d')}")
    lines.append(f"> Batches analyzed: Winter 2027, Fall 2026, Summer 2026, Spring 2026, Winter 2026")
    lines.append(f"> Data source: [yc-oss/api](https://github.com/yc-oss/api)")
    lines.append("")

    # --- Summary Stats ---
    lines.append("## 1. Summary Statistics")
    lines.append("")

    batch_order = ["Winter 2026", "Spring 2026", "Summer 2026", "Fall 2026", "Winter 2027"]
    batch_totals = defaultdict(int)
    batch_agent_counts = defaultdict(int)

    for c in companies:
        batch_totals[c["batch_display"]] += 1
    for c in agent_companies:
        batch_agent_counts[c["batch_display"]] += 1

    lines.append("| Batch | Total Companies | Agent-Related | % Agent |")
    lines.append("|-------|----------------|---------------|---------|")
    for batch in batch_order:
        total = batch_totals.get(batch, 0)
        agents = batch_agent_counts.get(batch, 0)
        pct = f"{agents/total*100:.1f}%" if total > 0 else "N/A"
        lines.append(f"| {batch} | {total} | {agents} | {pct} |")
    total_all = len(companies)
    total_agents = len(agent_companies)
    pct_all = f"{total_agents/total_all*100:.1f}%" if total_all > 0 else "N/A"
    lines.append(f"| **Total** | **{total_all}** | **{total_agents}** | **{pct_all}** |")
    lines.append("")

    # --- Trend Analysis ---
    lines.append("## 2. Trend Analysis")
    lines.append("")
    lines.append("### Agent Companies as % of Batch Over Time")
    lines.append("")
    lines.append("```")
    for batch in batch_order:
        total = batch_totals.get(batch, 0)
        agents = batch_agent_counts.get(batch, 0)
        pct = agents / total * 100 if total > 0 else 0
        bar = "█" * int(pct / 2) + "░" * (25 - int(pct / 2))
        lines.append(f"  {batch:15s} {bar} {pct:.1f}% ({agents}/{total})")
    lines.append("```")
    lines.append("")

    # --- Subcategory Breakdown ---
    lines.append("## 3. Agent Company Categories")
    lines.append("")
    subcat_counts = defaultdict(list)
    for c in agent_companies:
        subcat_counts[c["_subcategory"]].append(c)

    for cat in list(SUBCATEGORIES.keys()) + ["Other / Uncategorized"]:
        if cat in subcat_counts:
            lines.append(f"### {cat} ({len(subcat_counts[cat])} companies)")
            lines.append("")
            lines.append("| Company | Batch | One-Liner | URL |")
            lines.append("|---------|-------|-----------|-----|")
            for c in sorted(subcat_counts[cat], key=lambda x: x["batch_display"]):
                name = c["name"]
                batch = c["batch_display"]
                one_liner = c["one_liner"].replace("|", "\\|")
                url = c["yc_url"]
                lines.append(f"| **{name}** | {batch} | {one_liner} | [YC]({url}) |")
            lines.append("")

    # --- Full Agent Company List ---
    lines.append("## 4. All Agent-Related Companies (Full List)")
    lines.append("")
    lines.append("| # | Company | Batch | Category | One-Liner | Score |")
    lines.append("|---|---------|-------|----------|-----------|-------|")
    for i, c in enumerate(sorted(agent_companies, key=lambda x: (-x["_score"], x["batch_display"])), 1):
        name = c["name"]
        batch = c["batch_display"]
        cat = c["_subcategory"]
        one_liner = c["one_liner"].replace("|", "\\|")
        score = c["_score"]
        lines.append(f"| {i} | **{name}** | {batch} | {cat} | {one_liner} | {score:.1f} |")
    lines.append("")

    # --- Notable Companies ---
    lines.append("## 5. Notable Companies to Watch")
    lines.append("")
    top_scored = sorted(agent_companies, key=lambda x: -x["_score"])[:10]
    for c in top_scored:
        lines.append(f"### {c['name']} ({c['batch_display']})")
        lines.append(f"- **One-liner**: {c['one_liner']}")
        if c.get("long_description"):
            desc = c["long_description"][:300]
            if len(c["long_description"]) > 300:
                desc += "..."
            lines.append(f"- **Description**: {desc}")
        lines.append(f"- **Category**: {c['_subcategory']}")
        lines.append(f"- **Tags**: {', '.join(c.get('tags', []))}")
        if c.get("website"):
            lines.append(f"- **Website**: {c['website']}")
        lines.append(f"- **YC**: {c['yc_url']}")
        lines.append("")

    # --- Industry Distribution ---
    lines.append("## 6. Industry Distribution of Agent Companies")
    lines.append("")
    industry_counts = defaultdict(int)
    for c in agent_companies:
        for ind in c.get("industries", []):
            industry_counts[ind] += 1
    sorted_industries = sorted(industry_counts.items(), key=lambda x: -x[1])
    lines.append("| Industry | Count |")
    lines.append("|----------|-------|")
    for ind, count in sorted_industries[:20]:
        lines.append(f"| {ind} | {count} |")
    lines.append("")

    return "\n".join(lines)


def main():
    with open(INPUT_FILE) as f:
        companies = json.load(f)

    print(f"Loaded {len(companies)} companies")

    # Score and filter
    agent_companies = []
    for c in companies:
        score, matches = score_company(c)
        if score >= 2.0:  # At least one strong match or two moderate matches
            c["_score"] = score
            c["_matches"] = [str(m) for m in matches]
            c["_subcategory"] = classify_subcategory(c)
            agent_companies.append(c)

    print(f"Found {len(agent_companies)} agent-related companies (score >= 2.0)")

    # Print summary
    batch_counts = defaultdict(int)
    subcat_counts = defaultdict(int)
    for c in agent_companies:
        batch_counts[c["batch_display"]] += 1
        subcat_counts[c["_subcategory"]] += 1

    print("\nBy batch:")
    for batch in ["Winter 2026", "Spring 2026", "Summer 2026", "Fall 2026", "Winter 2027"]:
        print(f"  {batch}: {batch_counts.get(batch, 0)}")

    print("\nBy subcategory:")
    for cat, count in sorted(subcat_counts.items(), key=lambda x: -x[1]):
        print(f"  {cat}: {count}")

    # Generate report
    report = generate_report(companies, agent_companies)
    os.makedirs(os.path.dirname(REPORT_FILE), exist_ok=True)
    with open(REPORT_FILE, "w") as f:
        f.write(report)
    print(f"\nReport saved to {REPORT_FILE}")

    # Also save agent companies as JSON
    agent_output = os.path.join(SCRIPT_DIR, "yc_agent_companies.json")
    agent_data = [{k: v for k, v in c.items() if not k.startswith("_")} | {
        "agent_score": c["_score"],
        "agent_category": c["_subcategory"],
    } for c in agent_companies]
    with open(agent_output, "w") as f:
        json.dump(agent_data, f, indent=2, ensure_ascii=False)
    print(f"Agent companies saved to {agent_output}")


if __name__ == "__main__":
    main()
