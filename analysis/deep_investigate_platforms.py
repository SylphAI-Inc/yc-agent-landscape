#!/usr/bin/env python3
"""
Deep AI-powered analysis of Agent Building Platform companies.
Fetches landing pages and uses GPT-4.1-mini for tier classification.

Usage:
    python deep_investigate_platforms.py --test    # 5 sample companies
    python deep_investigate_platforms.py           # All alive companies
    python deep_investigate_platforms.py --force   # Re-analyze all (ignore cache)
"""

import json
import os
import re
import sys
import time

import requests as req

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
INVESTIGATION_FILE = os.path.join(SCRIPT_DIR, "platform_investigation.json")
CACHE_FILE = os.path.join(SCRIPT_DIR, "platform_analysis_cache.json")
OUTPUT_FILE = os.path.join(SCRIPT_DIR, "platform_deep_analysis.json")
ENV_FILE = os.path.join(SCRIPT_DIR, "..", "..", "..", "deep_research", ".env")

MODEL = "gpt-4.1-mini"
MAX_PAGE_LEN = 3000
BATCH_SIZE = 1  # One at a time for deep analysis
DELAY = 0.5

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
}

SYSTEM_PROMPT = """You are a senior VC analyst evaluating AI agent building platform startups.

For each company, you'll receive:
- Company name, batch, one-liner description
- Their landing page text (truncated)
- Their YC profile URL

Classify the company into a tier and provide deep analysis.

## TIER CLASSIFICATION

- **S-tier (Market Leader)**: Clear product-market fit, visible customers/logos, strong documentation, active community, well-known in the AI agent space. Think: LangChain, CrewAI, AutoGen level.
- **A-tier (Strong Product)**: Good product with real features, some traction indicators (docs, pricing, integrations), growing but not yet dominant. Has a clear value proposition.
- **B-tier (Shipping Product)**: Product exists and works, some users, but unclear differentiation or limited features. Competent but not exceptional.
- **C-tier (Early Stage)**: Has a landing page with product description, maybe early docs or a demo, but very early. Limited features, small team feel.
- **D-tier (Pre-Product)**: Mostly a marketing landing page, "coming soon", waitlist, vague descriptions, no visible product, no docs.

## OUTPUT FORMAT

Return a JSON object (not an array):
{
  "status_tier": "S|A|B|C|D",
  "status_label": "Market Leader|Strong Product|Shipping Product|Early Stage|Pre-Product",
  "what_they_do": "2-3 sentence description of the actual product based on their landing page",
  "target_customer": "Who they sell to (e.g., 'AI engineers building production agents', 'Enterprise ops teams')",
  "approach": "no-code|low-code|framework-sdk|ide|api|vertical-platform",
  "key_differentiator": "What makes them unique vs competitors (or 'Unclear' if not obvious)",
  "pricing_model": "free|freemium|usage-based|per-seat|enterprise-only|not-visible",
  "traction_signals": ["list of observed signals"],
  "success_factors": "Why this company might succeed",
  "risk_factors": "What could kill this company or limit growth",
  "competitive_position": "Who they compete with and how they compare",
  "verdict": "1-2 sentence summary judgment — would you invest?"
}"""


def load_api_key() -> str:
    env_path = os.path.normpath(ENV_FILE)
    if not os.path.exists(env_path):
        key = os.environ.get("OPENAI_API_KEY", "")
        if key:
            return key
        print(f"ERROR: No API key found")
        sys.exit(1)
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line.startswith("OPENAI_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    print("ERROR: OPENAI_API_KEY not found")
    sys.exit(1)


def fetch_page_text(url: str, session: req.Session) -> str:
    """Fetch a website and extract visible text."""
    try:
        resp = session.get(url, timeout=10, allow_redirects=True)
        body = resp.text[:100000]
        # Strip scripts and styles
        text = re.sub(r"<script[^>]*>.*?</script>", "", body, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text[:MAX_PAGE_LEN]
    except Exception as e:
        return f"[Failed to fetch: {e}]"


def analyze_company(client, company: dict, page_text: str) -> dict:
    """Send company data to GPT for deep analysis."""
    user_msg = f"""Analyze this AI agent building platform company:

**Name**: {company.get('name', '')}
**Batch**: {company.get('batch', '')}
**One-liner**: {company.get('one_liner', '')}
**Website**: {company.get('website', '')}
**YC Profile**: {company.get('yc_url', '')}
**Heuristic Status**: {company.get('status', '')}
**Detected Approach**: {company.get('approach', '')}
**Traction Signals**: {json.dumps(company.get('traction_signals', []))}

**Landing Page Text** (truncated to {MAX_PAGE_LEN} chars):
{page_text}
"""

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
                max_tokens=1000,
            )
            content = response.choices[0].message.content
            result = json.loads(content)
            tokens = response.usage.total_tokens
            return result, tokens
        except Exception as e:
            wait = 2 ** attempt * 2
            print(f"      Retry {attempt+1}: {e}. Waiting {wait}s...")
            time.sleep(wait)

    return {"status_tier": "?", "verdict": "Analysis failed"}, 0


def main():
    test_mode = "--test" in sys.argv
    force = "--force" in sys.argv

    # Load investigation results
    with open(INVESTIGATION_FILE) as f:
        investigations = json.load(f)

    # Filter out dead companies
    alive = [c for c in investigations if not c.get("status", "").startswith("Dead")]
    print(f"Total investigated: {len(investigations)}, Alive: {len(alive)}")

    # Test mode: pick specific companies
    if test_mode:
        test_names = {"Wordware", "Gumloop", "Reducto", "Mastra", "Cotool"}
        alive = [c for c in alive if c["name"] in test_names]
        if len(alive) < 5:
            # Pad with random early-stage ones
            for c in investigations:
                if c["name"] not in test_names and not c.get("status", "").startswith("Dead") and len(alive) < 5:
                    alive.append(c)
        alive = alive[:5]
        print(f"TEST MODE: Analyzing {len(alive)} companies\n")

    # Load cache
    cache = {}
    if os.path.exists(CACHE_FILE) and not force:
        with open(CACHE_FILE) as f:
            cache = json.load(f)
        print(f"Loaded {len(cache)} cached analyses")

    # Setup
    try:
        from openai import OpenAI
    except ImportError:
        print("ERROR: pip install openai")
        sys.exit(1)

    api_key = load_api_key()
    client = OpenAI(api_key=api_key)
    http_session = req.Session()
    http_session.headers.update(HEADERS)

    results = []
    total_tokens = 0

    for i, company in enumerate(alive, 1):
        name = company["name"]
        website = company.get("website", "")

        # Check cache
        if name in cache and not force:
            print(f"  [{i}/{len(alive)}] {name} — CACHED ({cache[name].get('status_tier', '?')}-tier)")
            results.append({**company, **cache[name]})
            continue

        print(f"  [{i}/{len(alive)}] {name} — {website}")

        # Fetch landing page
        page_text = fetch_page_text(website, http_session) if website else "[No website]"

        # Analyze with GPT
        analysis, tokens = analyze_company(client, company, page_text)
        total_tokens += tokens

        tier = analysis.get("status_tier", "?")
        label = analysis.get("status_label", "Unknown")
        verdict = analysis.get("verdict", "")

        tier_icon = {"S": "👑", "A": "🌟", "B": "✅", "C": "🌱", "D": "💤"}.get(tier, "❓")
        print(f"    {tier_icon} {tier}-tier ({label}) | {tokens} tokens")
        print(f"    Verdict: {verdict[:120]}")

        # Merge analysis with company data
        merged = {**company, **analysis}
        results.append(merged)

        # Update cache
        cache[name] = analysis
        with open(CACHE_FILE, "w") as f:
            json.dump(cache, f, indent=2)

        time.sleep(DELAY)

    # Summary
    tier_counts = {}
    for r in results:
        t = r.get("status_tier", "?")
        tier_counts[t] = tier_counts.get(t, 0) + 1

    print(f"\n=== Summary ({len(results)} companies, {total_tokens} tokens) ===")
    for tier in ["S", "A", "B", "C", "D", "?"]:
        if tier in tier_counts:
            icon = {"S": "👑", "A": "🌟", "B": "✅", "C": "🌱", "D": "💤"}.get(tier, "❓")
            print(f"  {icon} {tier}-tier: {tier_counts[tier]}")

    # Save
    with open(OUTPUT_FILE, "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nSaved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
