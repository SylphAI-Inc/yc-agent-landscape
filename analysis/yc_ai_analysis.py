#!/usr/bin/env python3
"""
YC Batch Analysis v2 (AI-Powered) - Two-level agent classification:
  Level 1: Agent vs Non-Agent
  Level 2: CaaS Platform vs Single-Purpose Agent Product

Usage:
    python yc_ai_analysis_v2.py --test       # Test on 10 sample companies
    python yc_ai_analysis_v2.py              # Run full classification (uses cache)
    python yc_ai_analysis_v2.py --force      # Force re-classify all
"""

import csv
import json
import os
import sys
import time
from collections import defaultdict
from datetime import datetime

REPO_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
INPUT_FILE = os.path.join(REPO_ROOT, "data", "yc_companies_raw.json")
CACHE_FILE = os.path.join(REPO_ROOT, "data", "yc_ai_v2_cache.json")
AGENT_OUTPUT = os.path.join(REPO_ROOT, "data", "yc_agent_companies_ai.json")
CSV_OUTPUT = os.path.join(REPO_ROOT, "data", "yc_agent_companies_ai.csv")
REPORT_FILE = os.path.join(REPO_ROOT, "reports", "yc_agents_landscape_ai.md")
KEYWORD_AGENTS_FILE = os.path.join(REPO_ROOT, "data", "yc_agent_companies.json")
# API key loaded from OPENAI_API_KEY environment variable

BATCH_SIZE = 15  # Slightly smaller batches since descriptions are longer
DELAY_BETWEEN_BATCHES = 1.0
MODEL = "gpt-4.1-mini"
MAX_DESC_LEN = 1500  # Use full descriptions up to 1500 chars

SYSTEM_PROMPT = """You are an expert analyst classifying Y Combinator startups.

## LEVEL 1: Is this company an AI Agent company?

An "AI Agent company" is one that builds, sells, or enables AI agents — autonomous software that can reason, plan, use tools, and take multi-step actions.

YES — agent company:
- Builds platforms/frameworks for creating AI agents
- Provides APIs/SDKs for building or embedding agents
- Provides infrastructure specifically for agents (auth, payments, monitoring, memory, evaluation, orchestration, deployment)
- Sells a product where the core IS an autonomous AI agent (not just AI-assisted features)

NO — not an agent company:
- Companies that just USE AI/LLM as a feature ("AI-powered analytics dashboard")
- Simple chatbots without tool use, planning, or real autonomy
- Basic workflow automation or RPA without LLM-based reasoning
- Pure model training, data labeling, embeddings, or ML infrastructure
- Hardware, robotics, drones (unless the SOFTWARE agent is the core product)
- "AI-native" or "AI-powered" SaaS that's really just software with AI features
- General-purpose AI tools (image gen, voice synthesis, translation) unless agent-focused

## LEVEL 2: What TYPE of agent company? (only if is_agent=true)

**"CaaS Platform"** (Custom Agents as a Service / Agent Infrastructure)
Companies that ENABLE OTHERS to build, deploy, and customize their own agents. They are agent-enabling.
Examples: agent building platforms, agent frameworks, agent orchestration, agent auth/identity, agent payments, agent evaluation, agent monitoring, agent memory/state, multi-agent frameworks, voice agent platforms, agent deployment infrastructure.

**"Single-Purpose Agent"** (Vertical Agent Product)
Companies that built ONE specific agent for a specific use case and sell it as a product. The customer doesn't build/customize agents — they just use the pre-built agent.
Examples: an AI SDR agent, an AI software engineer, an AI accountant, an AI legal researcher.

## VERTICALS (pick best fit):
Customer Support | Sales & Marketing | Engineering & Dev Tools | Healthcare | Legal & Compliance | Finance & Accounting | HR & Recruiting | Real Estate | E-commerce | Education | Security | General Purpose / Horizontal | Infrastructure & DevOps | Supply Chain & Logistics | Insurance | Other

## TECH STRENGTH (pick best fit):
Agent Building Platform | Agent API/SDK | Agent Orchestration | Agent Evaluation & Monitoring | Agent Memory & State | Agent Auth & Identity | Agent Payments | Voice Agent Platform | Multi-Agent Framework | Vertical Agent Product | Other

## OUTPUT FORMAT

Return a JSON object: {"results": [...]}

For AGENT companies:
{
  "slug": "company-slug",
  "is_agent": true,
  "agent_type": "CaaS Platform" or "Single-Purpose Agent",
  "vertical_domain": "one of the verticals above",
  "tech_strength": "one of the tech strengths above",
  "confidence": 0.0-1.0,
  "reasoning": "1-2 sentence explanation"
}

For NON-AGENT companies:
{
  "slug": "company-slug",
  "is_agent": false,
  "agent_type": null,
  "vertical_domain": null,
  "tech_strength": null,
  "confidence": 0.0-1.0,
  "reasoning": "1-2 sentence explanation"
}"""


def load_api_key() -> str:
    """Load OpenAI API key from environment variable."""
    key = os.environ.get("OPENAI_API_KEY", "")
    if not key:
        print("ERROR: OPENAI_API_KEY environment variable not set.")
        print("Run: export OPENAI_API_KEY=your_key_here")
        sys.exit(1)
    return key


def classify_batch(client, companies: list[dict], batch_num: int, total_batches: int) -> list[dict]:
    entries = []
    for c in companies:
        desc = c.get("long_description", "")
        if len(desc) > MAX_DESC_LEN:
            desc = desc[:MAX_DESC_LEN] + "..."
        entries.append({
            "slug": c["slug"],
            "name": c["name"],
            "one_liner": c.get("one_liner", ""),
            "description": desc,
            "industries": c.get("industries", []),
            "tags": c.get("tags", []),
        })

    user_msg = f"Classify these {len(companies)} companies:\n\n{json.dumps(entries, indent=2)}"

    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_msg},
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
                max_tokens=4000,
            )
            content = response.choices[0].message.content
            parsed = json.loads(content)

            if isinstance(parsed, dict):
                results = parsed.get("results", [])
                if not results:
                    for v in parsed.values():
                        if isinstance(v, list):
                            results = v
                            break
            elif isinstance(parsed, list):
                results = parsed
            else:
                results = []

            tokens = response.usage.total_tokens
            print(f"  Batch {batch_num}/{total_batches}: {len(results)} companies ({tokens} tokens)")
            return results

        except Exception as e:
            wait = 2 ** attempt * 2
            print(f"  Batch {batch_num} attempt {attempt+1} failed: {e}. Retrying in {wait}s...")
            time.sleep(wait)

    print(f"  WARNING: Batch {batch_num} failed after 3 attempts")
    return []


def run_test(client, companies: list[dict]):
    """Test on 10 hand-picked companies: 5 CaaS, 3 Single-Purpose, 2 Non-Agent."""
    # Hand-pick diverse test companies
    target_slugs = {
        # CaaS Platform candidates (agent infra/platforms)
        "21st": "Agent Building Platform",
        "chronicle-labs": "Agent Infrastructure",
        "godhands": "Agent Infrastructure",
        "agentphone": "Agent Infrastructure",
        "allowance": "Agent Infrastructure",
        # Single-Purpose Agent candidates
        "trycardinal-ai": "Sales agent product",
        "fullseam": "Accounting agent",
        "pollen": "Customer success agent",
        # Non-agent companies
        "aquashield": "IoT water leak detection",
        "anoria": "Wearable device",
    }

    sample = [c for c in companies if c["slug"] in target_slugs]
    # If some slugs not found, pad with others
    if len(sample) < 10:
        found = {c["slug"] for c in sample}
        for c in companies:
            if c["slug"] not in found and len(sample) < 10:
                sample.append(c)
                found.add(c["slug"])

    sample = sample[:10]

    print(f"\n=== TEST MODE: Classifying {len(sample)} sample companies ===\n")
    print("Companies being tested:")
    for i, c in enumerate(sample, 1):
        expected = target_slugs.get(c["slug"], "?")
        print(f"  {i}. {c['name']} ({c['slug']}): {c.get('one_liner', 'N/A')}")
        print(f"     Expected: {expected}")
    print()

    results = classify_batch(client, sample, 1, 1)

    print(f"\n=== RESULTS ({len(results)} classified) ===\n")
    caas = 0
    single = 0
    non_agent = 0
    for r in results:
        is_agent = r.get("is_agent", False)
        agent_type = r.get("agent_type", "")
        if is_agent and agent_type == "CaaS Platform":
            icon = "🟦"
            caas += 1
        elif is_agent and agent_type == "Single-Purpose Agent":
            icon = "🟩"
            single += 1
        elif is_agent:
            icon = "🟨"
        else:
            icon = "❌"
            non_agent += 1

        print(f"{icon} {r.get('slug', '?')} — {agent_type or 'Not Agent'}")
        print(f"   Confidence: {r.get('confidence', 0):.0%}")
        if is_agent:
            print(f"   Vertical: {r.get('vertical_domain', 'N/A')}")
            print(f"   Tech: {r.get('tech_strength', 'N/A')}")
        print(f"   Reasoning: {r.get('reasoning', 'N/A')}")
        print()

    print(f"Summary: {caas} CaaS Platform | {single} Single-Purpose Agent | {non_agent} Non-Agent")
    return results


def generate_report(companies: list[dict], agent_companies: list[dict]) -> str:
    lines = []
    lines.append("# YC Agent Landscape: CaaS vs Single-Purpose Agents (v2)")
    lines.append("")
    lines.append(f"> Generated: {datetime.now().strftime('%Y-%m-%d')}")
    lines.append(f"> Classifier: OpenAI {MODEL} (v2 two-level taxonomy)")
    lines.append(f"> Data source: YC Algolia API")
    lines.append("")

    batch_order = [
        "Winter 2024", "Summer 2024", "Fall 2024",
        "Winter 2025", "Spring 2025", "Summer 2025", "Fall 2025",
        "Winter 2026", "Spring 2026", "Summer 2026", "Fall 2026",
    ]
    batch_totals = defaultdict(int)
    batch_agent_counts = defaultdict(int)
    batch_caas = defaultdict(int)
    batch_single = defaultdict(int)

    for c in companies:
        batch_totals[c.get("batch_display", c.get("batch", ""))] += 1
    for c in agent_companies:
        bd = c.get("batch_display", c.get("batch", ""))
        batch_agent_counts[bd] += 1
        if c.get("agent_type") == "CaaS Platform":
            batch_caas[bd] += 1
        else:
            batch_single[bd] += 1

    # 1. Summary
    lines.append("## 1. Summary Statistics")
    lines.append("")
    total_all = len(companies)
    total_agents = len(agent_companies)
    total_caas = sum(1 for c in agent_companies if c.get("agent_type") == "CaaS Platform")
    total_single = total_agents - total_caas

    lines.append(f"- **Total companies analyzed**: {total_all}")
    lines.append(f"- **Agent companies**: {total_agents} ({total_agents/total_all*100:.1f}%)")
    lines.append(f"  - CaaS Platforms: {total_caas} ({total_caas/total_all*100:.1f}%)")
    lines.append(f"  - Single-Purpose Agents: {total_single} ({total_single/total_all*100:.1f}%)")
    lines.append("")

    lines.append("| Batch | Total | Agents | CaaS | Single | % Agent |")
    lines.append("|-------|-------|--------|------|--------|---------|")
    for batch in batch_order:
        total = batch_totals.get(batch, 0)
        agents = batch_agent_counts.get(batch, 0)
        c = batch_caas.get(batch, 0)
        s = batch_single.get(batch, 0)
        pct = f"{agents/total*100:.1f}%" if total > 0 else "N/A"
        lines.append(f"| {batch} | {total} | {agents} | {c} | {s} | {pct} |")
    lines.append("")

    # 2. Trend
    lines.append("## 2. Batch Trend")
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

    # 3. CaaS vs Single-Purpose breakdown
    lines.append("## 3. CaaS Platform vs Single-Purpose Agent")
    lines.append("")
    lines.append("```")
    for batch in batch_order:
        c = batch_caas.get(batch, 0)
        s = batch_single.get(batch, 0)
        total = c + s
        if total == 0:
            continue
        c_bar = "🟦" * c
        s_bar = "🟩" * s
        lines.append(f"  {batch:15s} {c_bar}{s_bar} (CaaS:{c} Single:{s})")
    lines.append("```")
    lines.append("")

    # 4. Vertical Distribution
    lines.append("## 4. Vertical Domain Distribution")
    lines.append("")
    vert_counts = defaultdict(lambda: {"caas": 0, "single": 0, "total": 0})
    for c in agent_companies:
        v = c.get("ai_vertical", "Other")
        vert_counts[v]["total"] += 1
        if c.get("agent_type") == "CaaS Platform":
            vert_counts[v]["caas"] += 1
        else:
            vert_counts[v]["single"] += 1
    sorted_verts = sorted(vert_counts.items(), key=lambda x: -x[1]["total"])

    lines.append("| Vertical | Total | CaaS | Single |")
    lines.append("|----------|-------|------|--------|")
    for vert, counts in sorted_verts:
        lines.append(f"| {vert} | {counts['total']} | {counts['caas']} | {counts['single']} |")
    lines.append("")

    # 5. Tech Strength Distribution
    lines.append("## 5. Tech Strength Distribution")
    lines.append("")
    tech_counts = defaultdict(int)
    for c in agent_companies:
        tech_counts[c.get("ai_tech_strength", "Other")] += 1
    sorted_tech = sorted(tech_counts.items(), key=lambda x: -x[1])

    lines.append("| Tech Strength | Count |")
    lines.append("|---------------|-------|")
    for tech, count in sorted_tech:
        lines.append(f"| {tech} | {count} |")
    lines.append("")

    # 6. CaaS Companies
    caas_companies = [c for c in agent_companies if c.get("agent_type") == "CaaS Platform"]
    lines.append(f"## 6. CaaS Platform Companies ({len(caas_companies)})")
    lines.append("")
    lines.append("| Company | Batch | Vertical | Tech Strength | One-Liner |")
    lines.append("|---------|-------|----------|---------------|-----------|")
    for c in sorted(caas_companies, key=lambda x: (-x.get("ai_confidence", 0), x["name"])):
        name = c["name"]
        batch = c.get("batch_display", c.get("batch", ""))
        vert = c.get("ai_vertical", "")
        tech = c.get("ai_tech_strength", "")
        ol = c.get("one_liner", "").replace("|", "\\|")
        lines.append(f"| **{name}** | {batch} | {vert} | {tech} | {ol} |")
    lines.append("")

    # 7. Single-Purpose Companies
    single_companies = [c for c in agent_companies if c.get("agent_type") == "Single-Purpose Agent"]
    lines.append(f"## 7. Single-Purpose Agent Companies ({len(single_companies)})")
    lines.append("")
    # Group by vertical
    vert_map = defaultdict(list)
    for c in single_companies:
        vert_map[c.get("ai_vertical", "Other")].append(c)
    for vert, cos in sorted(vert_map.items(), key=lambda x: -len(x[1])):
        lines.append(f"### {vert} ({len(cos)})")
        lines.append("")
        lines.append("| Company | Batch | One-Liner |")
        lines.append("|---------|-------|-----------|")
        for c in sorted(cos, key=lambda x: (-x.get("ai_confidence", 0), x["name"])):
            name = c["name"]
            batch = c.get("batch_display", c.get("batch", ""))
            ol = c.get("one_liner", "").replace("|", "\\|")
            lines.append(f"| **{name}** | {batch} | {ol} |")
        lines.append("")

    return "\n".join(lines)


def main():
    force = "--force" in sys.argv
    test_mode = "--test" in sys.argv

    with open(INPUT_FILE) as f:
        companies = json.load(f)
    print(f"Loaded {len(companies)} companies")

    try:
        from openai import OpenAI
    except ImportError:
        print("ERROR: openai not installed. Run: pip install openai")
        sys.exit(1)

    api_key = load_api_key()
    client = OpenAI(api_key=api_key)

    # ── Test mode ──
    if test_mode:
        run_test(client, companies)
        return

    # ── Full classification ──
    classifications = {}
    if os.path.exists(CACHE_FILE) and not force:
        with open(CACHE_FILE) as f:
            classifications = json.load(f)
        print(f"Loaded {len(classifications)} cached classifications")

    unclassified = [c for c in companies if c["slug"] not in classifications]
    print(f"Need to classify: {len(unclassified)} companies")

    if unclassified:
        total_batches = (len(unclassified) + BATCH_SIZE - 1) // BATCH_SIZE
        for i in range(0, len(unclassified), BATCH_SIZE):
            batch = unclassified[i : i + BATCH_SIZE]
            batch_num = i // BATCH_SIZE + 1
            results = classify_batch(client, batch, batch_num, total_batches)

            for result in results:
                slug = result.get("slug", "")
                if slug:
                    classifications[slug] = result

            with open(CACHE_FILE, "w") as f:
                json.dump(classifications, f, indent=2)

            if i + BATCH_SIZE < len(unclassified):
                time.sleep(DELAY_BETWEEN_BATCHES)

        print(f"\nClassification complete. {len(classifications)} cached.")

    # Build agent companies list
    agent_companies = []
    unmatched = 0
    for c in companies:
        clf = classifications.get(c["slug"])
        if clf and clf.get("is_agent"):
            c["agent_type"] = clf.get("agent_type", "Unknown")
            c["ai_vertical"] = clf.get("vertical_domain", "Other")
            c["ai_tech_strength"] = clf.get("tech_strength", "Other")
            c["ai_confidence"] = clf.get("confidence", 0)
            c["ai_reasoning"] = clf.get("reasoning", "")
            agent_companies.append(c)
        elif not clf:
            unmatched += 1

    if unmatched:
        print(f"WARNING: {unmatched} companies had no classification result")

    total_caas = sum(1 for c in agent_companies if c.get("agent_type") == "CaaS Platform")
    total_single = len(agent_companies) - total_caas

    print(f"\n=== Results ===")
    print(f"Total: {len(companies)} companies")
    print(f"Agent: {len(agent_companies)} ({len(agent_companies)/len(companies)*100:.1f}%)")
    print(f"  CaaS Platform: {total_caas}")
    print(f"  Single-Purpose Agent: {total_single}")

    # Vertical summary
    vert_counts = defaultdict(int)
    tech_counts = defaultdict(int)
    for c in agent_companies:
        vert_counts[c.get("ai_vertical", "Other")] += 1
        tech_counts[c.get("ai_tech_strength", "Other")] += 1

    print("\nBy vertical:")
    for vert, count in sorted(vert_counts.items(), key=lambda x: -x[1]):
        print(f"  {vert}: {count}")

    print("\nBy tech strength:")
    for tech, count in sorted(tech_counts.items(), key=lambda x: -x[1]):
        print(f"  {tech}: {count}")

    # Save JSON
    agent_data = [{k: v for k, v in c.items() if not k.startswith("_")} for c in agent_companies]
    with open(AGENT_OUTPUT, "w") as f:
        json.dump(agent_data, f, indent=2, ensure_ascii=False)
    print(f"\nJSON: {AGENT_OUTPUT}")

    # Save CSV
    csv_cols = [
        "name", "batch", "one_liner", "website", "slug", "industries", "tags",
        "team_size", "all_locations", "status", "stage", "agent_type",
        "ai_vertical", "ai_tech_strength", "ai_confidence", "ai_reasoning",
        "long_description",
    ]
    with open(CSV_OUTPUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=csv_cols)
        w.writeheader()
        for c in agent_companies:
            row = {}
            for col in csv_cols:
                v = c.get(col, "")
                if isinstance(v, list):
                    v = "; ".join(str(x) for x in v)
                row[col] = v
            w.writerow(row)
    print(f"CSV: {CSV_OUTPUT}")

    # Report
    report = generate_report(companies, agent_companies)
    os.makedirs(os.path.dirname(REPORT_FILE), exist_ok=True)
    with open(REPORT_FILE, "w") as f:
        f.write(report)
    print(f"Report: {REPORT_FILE}")


if __name__ == "__main__":
    main()
