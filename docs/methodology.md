# Methodology: YC Agent Landscape Classification

## Overview

This project classifies Y Combinator companies into agent-related categories using a two-stage approach: first a keyword-based classifier for rapid prototyping, then an AI-powered classifier for production accuracy.

## Two-Level Classification Taxonomy

### Level 1: Agent vs Non-Agent

A company is classified as an **AI Agent company** if it builds, sells, or enables AI agents — autonomous software that can reason, plan, use tools, and take multi-step actions.

**Qualifies as agent:**
- Builds platforms/frameworks for creating AI agents
- Provides APIs/SDKs for building or embedding agents
- Provides infrastructure specifically for agents (auth, payments, monitoring, memory, evaluation, orchestration, deployment)
- Sells a product where the core IS an autonomous AI agent

**Does NOT qualify:**
- Companies that just use AI/LLM as a feature ("AI-powered analytics")
- Simple chatbots without tool use, planning, or autonomy
- Basic workflow automation without LLM-based reasoning
- Pure model training, data labeling, or ML infrastructure
- Hardware/robotics unless the software agent is the core product

### Level 2: CaaS Platform vs Single-Purpose Agent

For companies classified as agent companies:

**CaaS Platform** (Custom Agents as a Service / Agent Infrastructure):
Companies that ENABLE OTHERS to build, deploy, and customize their own agents. They are agent-enabling, not agent-being.

Examples: agent building platforms, agent frameworks, agent orchestration, agent auth/identity, agent payments, agent evaluation, agent monitoring, agent memory/state, multi-agent frameworks, voice agent platforms.

**Single-Purpose Agent** (Vertical Agent Product):
Companies that built ONE specific agent for a specific use case and sell it as a product. The customer doesn't build/customize agents — they just use the pre-built agent.

Examples: an AI SDR agent, an AI software engineer, an AI accountant.

## Vertical Domains

Each agent company is assigned one vertical domain:

| Vertical | Description |
|----------|-------------|
| Customer Support | Support agents, resolution bots, ticket handling |
| Sales & Marketing | SDR agents, outbound automation, lead gen |
| Engineering & Dev Tools | Coding agents, testing, DevOps, code review |
| Healthcare | Clinical agents, drug discovery, medical AI |
| Legal & Compliance | Legal research, compliance automation |
| Finance & Accounting | Financial agents, bookkeeping, audit |
| HR & Recruiting | Hiring agents, employee support, payroll |
| Real Estate | Property management, real estate ops |
| E-commerce | Commerce automation, retail agents |
| Education | Tutoring, learning agents |
| Security | Security agents, threat detection, agent security infra |
| General Purpose / Horizontal | Multi-vertical agent platforms |
| Infrastructure & DevOps | Agent infra tooling |
| Supply Chain & Logistics | Operations, manufacturing agents |
| Insurance | Insurance automation agents |
| Other | Anything else |

## Tech Strength Categories

| Category | Description |
|----------|-------------|
| Agent Building Platform | No-code/low-code agent builders, agent IDEs |
| Agent API/SDK | APIs and SDKs for embedding agents |
| Agent Orchestration | Workflow orchestration, multi-step coordination |
| Agent Evaluation & Monitoring | Testing, eval, observability for agents |
| Agent Memory & State | Long-term memory, state management |
| Agent Auth & Identity | Authentication, authorization for agents |
| Agent Payments | Payment infrastructure for agents |
| Voice Agent Platform | Voice-first agent platforms |
| Multi-Agent Framework | Multi-agent coordination frameworks |
| Vertical Agent Product | Domain-specific agent products |

## AI Classifier Details

### Model
- **Model**: OpenAI `gpt-4.1-mini`
- **Temperature**: 0.1 (low for consistent classification)
- **Response format**: Structured JSON (`response_format={"type": "json_object"}`)

### Batching
- Companies are processed in batches of 15
- Each company's name, one-liner, and description (up to 1,500 chars) are sent
- Results are cached after each batch to allow resumption

### Prompt Design
The system prompt provides:
1. Clear definitions of what qualifies and doesn't qualify
2. Explicit category options with examples
3. Structured output format with confidence scores and reasoning

### Confidence Scores
- **0.90-1.00**: Very clear classification (e.g., "AI agents for X" in the one-liner)
- **0.80-0.89**: Strong signal but some ambiguity
- **0.70-0.79**: Moderate confidence, borderline cases
- **Below 0.70**: Low confidence, may need manual review

### Cost
- ~4,500 tokens per batch of 15 companies
- Total for 1,632 companies: ~500K tokens ≈ $0.15-0.20

## Keyword-Based Classifier (Legacy)

The original `yc_analysis_keyword.py` uses regex pattern matching:

**Strong keywords** (score +2.0 each): "agent", "agentic", "autonomous agent", "multi-agent", "digital worker", "AI employee"

**Moderate keywords** (score +1.0 each): "copilot", "AI assistant", "AI-native", "workflow automation", "autonomous"

Companies scoring ≥ 2.0 are classified as agent companies.

### Keyword vs AI Comparison

The keyword approach has known limitations:
- **False positives**: Companies mentioning "agent" in marketing but not building agents (e.g., agent insurance companies)
- **False negatives**: Companies building agents without using the word "agent" (e.g., "AI research engineer")
- **No type distinction**: Cannot differentiate CaaS platforms from single-purpose agents

The AI classifier addresses all three issues with semantic understanding of company descriptions.

## Data Source

Company data is fetched from Y Combinator's Algolia search index:
- **Endpoint**: `https://45bwzj1sgc-dsn.algolia.net/1/indexes/*/queries`
- **Index**: `YCCompany_production`
- **Fields used**: name, slug, batch, one_liner, long_description, industries, tags, website
- **Fallback**: [yc-oss/api](https://github.com/yc-oss/api) GitHub repository
