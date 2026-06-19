#!/usr/bin/env python3
"""
Investigate Agent Building Platform companies — fetch their websites,
classify status (Dead/Early/Active/Thriving/Pivoted), extract signals.

Usage:
    python investigate_platforms.py --test    # First 5 companies only
    python investigate_platforms.py           # All companies
"""

import json
import os
import re
import sys
import time

import requests

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
AGENT_FILE = os.path.join(SCRIPT_DIR, "yc_agent_companies_ai.json")
OUTPUT_FILE = os.path.join(SCRIPT_DIR, "platform_investigation.json")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# Keywords for classification
DEAD_KEYWORDS = [
    "domain for sale", "buy this domain", "parked domain", "this domain is for sale",
    "domain parking", "hugedomains", "godaddy", "dan.com", "afternic",
    "page not found", "site not found", "server not found",
    "under construction", "this site can't be reached",
]
EARLY_KEYWORDS = [
    "coming soon", "waitlist", "join the waitlist", "get early access",
    "sign up for early", "launching soon", "stay tuned", "notify me",
    "we're building", "under development", "beta access",
]
PRODUCT_KEYWORDS = [
    "pricing", "documentation", "docs", "sign up", "sign in", "log in",
    "get started", "free trial", "demo", "book a demo", "api reference",
    "changelog", "integrations", "features", "use cases",
]
TRACTION_KEYWORDS = [
    "customers", "case studies", "testimonials", "trusted by",
    "enterprise", "soc 2", "hipaa", "careers", "we're hiring",
    "jobs", "blog", "pricing", "plans",
]


def fetch_website(url: str, session: requests.Session) -> dict:
    """Fetch a website and return status info."""
    result = {
        "http_status": None,
        "final_url": None,
        "error": None,
        "body_lower": "",
        "body_preview": "",
    }
    try:
        resp = session.get(url, timeout=10, allow_redirects=True)
        result["http_status"] = resp.status_code
        result["final_url"] = resp.url
        body = resp.text[:50000]  # Limit to 50KB
        result["body_lower"] = body.lower()
        # Extract visible text preview (strip HTML roughly)
        text = re.sub(r"<script[^>]*>.*?</script>", "", body, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        result["body_preview"] = text[:1000]
    except requests.exceptions.ConnectionError:
        result["error"] = "connection_error"
    except requests.exceptions.Timeout:
        result["error"] = "timeout"
    except requests.exceptions.TooManyRedirects:
        result["error"] = "too_many_redirects"
    except Exception as e:
        result["error"] = str(e)[:200]
    return result


def classify_website(fetch_result: dict) -> dict:
    """Classify a website based on fetch results."""
    status = "Unknown"
    traction_signals = []
    target_customer = "unknown"
    approach = "unknown"
    differentiator = ""
    pricing_visible = False

    err = fetch_result.get("error")
    http = fetch_result.get("http_status")
    body = fetch_result.get("body_lower", "")
    preview = fetch_result.get("body_preview", "")

    # Dead checks
    if err in ("connection_error", "timeout", "too_many_redirects"):
        return {"status": "Dead", "reason": err, "traction_signals": [],
                "target_customer": None, "approach": None,
                "differentiator": None, "pricing_visible": False,
                "landing_page_summary": f"Website unreachable: {err}"}

    if http and http >= 400:
        return {"status": "Dead", "reason": f"HTTP {http}", "traction_signals": [],
                "target_customer": None, "approach": None,
                "differentiator": None, "pricing_visible": False,
                "landing_page_summary": f"Website returned HTTP {http}"}

    # Check for parked/dead domain
    for kw in DEAD_KEYWORDS:
        if kw in body:
            return {"status": "Dead", "reason": f"matched: {kw}", "traction_signals": [],
                    "target_customer": None, "approach": None,
                    "differentiator": None, "pricing_visible": False,
                    "landing_page_summary": f"Domain appears parked/dead (matched: '{kw}')"}

    # Check for traction signals
    for kw in TRACTION_KEYWORDS:
        if kw in body:
            traction_signals.append(kw)

    # Check for product keywords
    product_count = sum(1 for kw in PRODUCT_KEYWORDS if kw in body)

    # Check for early stage
    early_count = sum(1 for kw in EARLY_KEYWORDS if kw in body)

    # Pricing check
    pricing_visible = "pricing" in body and ("$" in body or "per month" in body or "/mo" in body or "free" in body)

    # Target customer detection
    if any(w in body for w in ["sdk", "api", "npm install", "pip install", "github", "developer"]):
        target_customer = "developers"
    elif any(w in body for w in ["no-code", "no code", "drag and drop", "visual builder"]):
        target_customer = "non-technical"
    elif any(w in body for w in ["enterprise", "soc 2", "compliance", "team"]):
        target_customer = "enterprises"
    else:
        target_customer = "mixed"

    # Approach detection
    if any(w in body for w in ["no-code", "no code", "drag and drop", "visual builder", "visual editor"]):
        approach = "no-code"
    elif any(w in body for w in ["low-code", "low code"]):
        approach = "low-code"
    elif any(w in body for w in ["sdk", "framework", "library", "npm", "pip", "import "]):
        approach = "framework-sdk"
    elif any(w in body for w in [" ide ", "editor", "workspace", "studio"]):
        approach = "ide"
    elif any(w in body for w in ["api", "endpoint", "rest api", "graphql"]):
        approach = "api"
    else:
        approach = "other"

    # Classify status
    if early_count >= 2 and product_count < 3:
        status = "Alive - Early"
    elif len(traction_signals) >= 4 and product_count >= 4:
        status = "Alive - Thriving"
    elif product_count >= 3:
        status = "Alive - Active"
    elif product_count >= 1 or http == 200:
        status = "Alive - Early"
    else:
        status = "Unknown"

    # Extract a brief summary from the preview
    summary = preview[:300].strip()
    if len(preview) > 300:
        summary += "..."

    return {
        "status": status,
        "traction_signals": list(set(traction_signals)),
        "target_customer": target_customer,
        "approach": approach,
        "differentiator": differentiator,
        "pricing_visible": pricing_visible,
        "landing_page_summary": summary,
    }


def main():
    test_mode = "--test" in sys.argv

    with open(AGENT_FILE) as f:
        agents = json.load(f)

    # Filter for Agent Building Platform
    platforms = [c for c in agents if c.get("ai_tech_strength") == "Agent Building Platform"]
    print(f"Found {len(platforms)} Agent Building Platform companies")

    if test_mode:
        platforms = platforms[:5]
        print(f"TEST MODE: Processing first {len(platforms)} only\n")

    session = requests.Session()
    session.headers.update(HEADERS)

    results = []
    for i, company in enumerate(platforms, 1):
        name = company.get("name", "")
        website = company.get("website", "")
        batch = company.get("batch_display", company.get("batch", ""))
        one_liner = company.get("one_liner", "")
        yc_url = company.get("yc_url", "")

        print(f"  [{i}/{len(platforms)}] {name} — {website or 'NO URL'}")

        if not website:
            results.append({
                "name": name,
                "batch": batch,
                "website": "",
                "yc_url": yc_url,
                "one_liner": one_liner,
                "status": "Unknown",
                "http_status": None,
                "landing_page_summary": "No website URL available",
                "target_customer": None,
                "approach": None,
                "differentiator": None,
                "pricing_visible": False,
                "traction_signals": [],
                "notes": "No website URL in YC data",
            })
            continue

        # Fetch the website
        fetch_result = fetch_website(website, session)
        classification = classify_website(fetch_result)

        results.append({
            "name": name,
            "batch": batch,
            "website": website,
            "yc_url": yc_url,
            "one_liner": one_liner,
            "status": classification["status"],
            "http_status": fetch_result.get("http_status"),
            "landing_page_summary": classification["landing_page_summary"],
            "target_customer": classification["target_customer"],
            "approach": classification["approach"],
            "differentiator": classification["differentiator"],
            "pricing_visible": classification["pricing_visible"],
            "traction_signals": classification["traction_signals"],
            "notes": fetch_result.get("error", ""),
        })

        status_icon = {
            "Dead": "💀",
            "Alive - Early": "🌱",
            "Alive - Active": "✅",
            "Alive - Thriving": "🚀",
            "Pivoted": "🔄",
            "Unknown": "❓",
        }.get(classification["status"], "❓")

        print(f"    {status_icon} {classification['status']} | HTTP {fetch_result.get('http_status', 'N/A')} | "
              f"Approach: {classification.get('approach', '?')} | "
              f"Target: {classification.get('target_customer', '?')}")

        time.sleep(0.5)  # Be polite

    # Summary
    status_counts = {}
    for r in results:
        status_counts[r["status"]] = status_counts.get(r["status"], 0) + 1

    print(f"\n=== Summary ({len(results)} companies) ===")
    for status, count in sorted(status_counts.items(), key=lambda x: -x[1]):
        print(f"  {status}: {count}")

    # Save
    with open(OUTPUT_FILE, "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nSaved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
