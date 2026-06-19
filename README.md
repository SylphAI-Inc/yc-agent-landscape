# YC Agent Landscape: AI Agents & Custom Agent Infrastructure (2024-2026)

## 🔍 Overview

Analysis of **1,632 Y Combinator companies** across 11 batches (Winter 2024 – Fall 2026) to map the AI agent ecosystem — identifying which companies are building agent platforms, agent infrastructure, and vertical agent products.

Every company is classified using a two-level AI taxonomy:
1. **Agent vs Non-Agent** — is this company building anything related to AI agents?
2. **CaaS Platform vs Single-Purpose Agent** — does it enable others to build agents, or does it sell one specific agent product?

## 📊 Key Findings

| Metric | Count |
|--------|-------|
| 🏢 Total YC companies analyzed | **1,632** |
| 🤖 Agent-related companies | **721 (44%)** |
| 🟦 CaaS Platforms (agent infra/tools) | **228 (14%)** |
| 🟩 Single-Purpose Agent products | **493 (30%)** |
| 📈 Agent % growth | **35% (2024) → 55% (2026)** |

### Trend: Agent Companies as % of YC Batch

```
  Winter 2024     █████████████████░░░░░░░░ 34.5% (86/249)
  Summer 2024     █████████████████░░░░░░░░ 35.5% (88/248)
    Fall 2024     ██████████████████░░░░░░░ 37.2% (35/94)
  Winter 2025     ███████████████████░░░░░░ 38.1% (64/168)
  Spring 2025     █████████████████████████ 51.0% (73/143)
  Summer 2025     ██████████████████████████ 53.0% (88/166)
    Fall 2025     █████████████████████████ 50.0% (74/148)
  Winter 2026     ██████████████████████░░░ 45.5% (90/198)
  Spring 2026     ███████████████████████████ 55.3% (109/197)
  Summer 2026     █████████████████████████████████ 66.7% (12/18)
    Fall 2026     █████████████████████████████████ 66.7% (2/3)
```

### Top CaaS Platform Categories

| Tech Strength | Count | What they build |
|---------------|-------|-----------------|
| Agent Building Platform | 95 | No-code/low-code agent builders, frameworks |
| Agent Orchestration | 39 | Multi-step workflow coordination |
| Agent Evaluation & Monitoring | 37 | Testing, observability, quality |
| Agent Memory & State | 17 | Long-term memory, context management |
| Agent API/SDK | 16 | APIs for embedding agents |
| Agent Auth & Identity | 8 | Authentication for agents |
| Voice Agent Platform | 7 | Voice-first agent infrastructure |
| Agent Payments | 6 | Payment rails for agents |

## 🖥️ Interactive Dashboard

Open `reports/yc_landscape_viz.html` in your browser for an interactive dashboard with:
- 📊 Charts: donut, stacked bar, trend lines
- 🔍 Filterable tables by type, vertical, tech strength, and batch
- 📋 Sortable columns — click any header to sort
- 🔗 Clickable links to each company's website and YC profile

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- OpenAI API key (for AI classification only)

### Setup
```bash
git clone https://github.com/SylphAI-Inc/yc-agent-landscape.git
cd yc-agent-landscape
pip install -r requirements.txt
```

### 1. Scrape YC Company Data
```bash
python scraper/yc_scraper.py
```
Fetches company data from YC's Algolia search API. Falls back to [yc-oss/api](https://github.com/yc-oss/api) if the API key is rotated.

### 2. Run AI Classification
```bash
export OPENAI_API_KEY=your_key_here
python analysis/yc_ai_analysis.py
```
Classifies all companies using `gpt-4.1-mini`. Results are cached — re-running only classifies new companies.

To force re-classify everything:
```bash
python analysis/yc_ai_analysis.py --force
```

To test on 10 sample companies first:
```bash
python analysis/yc_ai_analysis.py --test
```

### 3. Generate Visualization
```bash
python visualization/generate_viz.py
open reports/yc_landscape_viz.html
```

## 🛠️ Customization Guide

This framework is designed to be reusable. Here's how to adapt it for different research questions.

### Change the YC Batch Range
Edit `scraper/yc_scraper.py` and modify `TARGET_BATCHES`:
```python
TARGET_BATCHES = {
    "Winter 2024": "winter-2024",
    "Summer 2024": "summer-2024",
    # Add or remove batches as needed
}
```

### Change the Classification Categories
Edit the `SYSTEM_PROMPT` in `analysis/yc_ai_analysis.py`. The current taxonomy is:
- **Level 1**: Agent vs Non-Agent
- **Level 2**: CaaS Platform vs Single-Purpose Agent
- **Verticals**: Customer Support, Sales, Healthcare, Finance, etc.
- **Tech Strength**: Agent Building Platform, Agent API/SDK, etc.

You can change these to classify companies by ANY criteria. Examples:
- "Climate tech" vs "Non-climate" → Solar vs Battery vs Carbon Capture
- "Developer tools" → IDE vs CI/CD vs Monitoring vs Testing
- "Fintech" → Payments vs Lending vs Insurance vs Crypto

### Change the Data Source
Replace the YC scraper with any company data source (Crunchbase, LinkedIn, etc.). The classifier works on any data with `name`, `one_liner`, and `description` fields.

### Use Different AI Models
Change the `MODEL` variable in the analysis script. Works with any OpenAI-compatible API.

## 📁 Project Structure

```
yc-agent-landscape/
├── README.md
├── requirements.txt
├── .gitignore
├── scraper/
│   └── yc_scraper.py              # YC Algolia API scraper
├── analysis/
│   ├── yc_ai_analysis.py          # AI-powered two-level classifier
│   └── yc_analysis_keyword.py     # Legacy keyword-based classifier
├── visualization/
│   └── generate_viz.py            # HTML dashboard generator
├── data/
│   ├── yc_companies_raw.json      # All 1,632 companies (raw)
│   ├── yc_agent_companies_ai.json # 721 AI-classified agent companies
│   ├── yc_agent_companies_ai.csv  # Agent companies as CSV
│   ├── yc_companies_all.csv       # All companies as CSV
│   └── yc_agent_companies.csv     # Keyword-classified agents (legacy)
├── reports/
│   ├── yc_agents_landscape_ai.md  # Full markdown report
│   └── yc_landscape_viz.html      # Interactive HTML dashboard
└── docs/
    └── methodology.md             # Classification methodology
```

## 📈 Methodology

See [docs/methodology.md](docs/methodology.md) for details on:
- Two-level classification taxonomy
- AI classifier prompt design and model selection
- Confidence score interpretation
- Keyword vs AI comparison results

## 🤖 Built With AdaL

This entire project was created in a single session using [AdaL](https://adal.sylph.ai) — an AI software engineering agent:

- **Browser automation**: Captured YC's live Algolia API credentials via Chrome DevTools
- **Iterative design**: Started with keyword classifier, refined to AI classifier with user feedback
- **Incremental validation**: Tested on 10 companies before running full batch
- **Cost-efficient**: ~$0.30 total in API calls for 1,632 company classifications

## 📄 License

MIT

## 🤝 Contributing

PRs welcome! Some ideas:
- Add more YC batches (pre-2024)
- Improve classification accuracy with few-shot examples
- Add company website scraping for richer descriptions
- Build a web app version of the dashboard
- Add time-series analysis of specific verticals
