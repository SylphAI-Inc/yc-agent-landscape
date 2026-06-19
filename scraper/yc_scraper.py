#!/usr/bin/env python3
"""
YC Company Scraper - Fetches companies from Y Combinator's Algolia search index.
Targets batches: Winter 2027, Fall 2026, Summer 2026, Spring 2026, Winter 2026.

Algolia credentials captured from https://www.ycombinator.com/companies via
browser DevTools Network tab (2026-06-18).

API Details:
  - Application ID: 45BWZJ1SGC
  - Index Name: YCCompany_production (also: YCCompany_By_Launch_Date_production)
  - API Key (base64): see ALGOLIA_API_KEY below
  - API Key (decoded): 79e56932bdc6966e4001393aafbddc89ac5d60f8dc72b1c8e54d9aa6c92b29a1
    + analyticsTags=ycdc
    + restrictIndices=YCCompany_production,YCCompany_By_Launch_Date_production
    + tagFilters=["ycdc_public"]
  - Endpoint: POST https://45bwzj1sgc-dsn.algolia.net/1/indexes/*/queries
  - Batch facet values use full names: "Winter 2026", "Spring 2026", etc.
  - hitsPerPage up to 1000 works (all target batches < 200 companies)

Fallback: If the Algolia key is rotated, the script falls back to the
yc-oss/api GitHub repo which maintains pre-scraped batch JSON files.
"""

import json
import os
import requests
import time

# ── Algolia API credentials (public, from YC's frontend JS) ──
ALGOLIA_URL = "https://45bwzj1sgc-dsn.algolia.net/1/indexes/*/queries"
ALGOLIA_APP_ID = "45BWZJ1SGC"
ALGOLIA_API_KEY = (
    "NzllNTY5MzJiZGM2OTY2ZTQwMDEzOTNhYWZiZGRjODlhYzVk"
    "NjBmOGRjNzJiMWM4ZTU0ZDlhYTZjOTJiMjlhMWFuYWx5dGlj"
    "c1RhZ3M9eWNkYyZyZXN0cmljdEluZGljZXM9WUNDb21wYW55X3"
    "Byb2R1Y3Rpb24lMkNZQ0NvbXBhbnlfQnlfTGF1bmNoX0RhdGVf"
    "cHJvZHVjdGlvbiZ0YWdGaWx0ZXJzPSU1QiUyMnljZGNfcHVibG"
    "ljJTIyJTVE"
)
ALGOLIA_PARAMS = {
    "x-algolia-agent": "Algolia for JavaScript (3.35.1); Browser; JS Helper (3.16.1)",
    "x-algolia-application-id": ALGOLIA_APP_ID,
    "x-algolia-api-key": ALGOLIA_API_KEY,
}

# ── Fallback: yc-oss GitHub raw URLs ──
YC_OSS_BASE = "https://raw.githubusercontent.com/yc-oss/api/main/batches"

# ── Target batches (Algolia facet value → display name) ──
TARGET_BATCHES = {
    "Fall 2026": "fall-2026",
    "Summer 2026": "summer-2026",
    "Spring 2026": "spring-2026",
    "Winter 2026": "winter-2026",
    "Fall 2025": "fall-2025",
    "Summer 2025": "summer-2025",
    "Spring 2025": "spring-2025",
    "Winter 2025": "winter-2025",
    "Fall 2024": "fall-2024",
    "Summer 2024": "summer-2024",
    "Spring 2024": "spring-2024",
    "Winter 2024": "winter-2024",
}


def fetch_batch_algolia(batch_name: str, session: requests.Session) -> list[dict]:
    """Fetch all companies for a batch via Algolia facet filter."""
    all_hits = []
    page = 0

    while True:
        payload = {
            "requests": [
                {
                    "indexName": "YCCompany_production",
                    "params": (
                        f"hitsPerPage=1000"
                        f"&query="
                        f"&page={page}"
                        f"&facetFilters=%5B%5B%22batch%3A{batch_name}%22%5D%5D"
                        f"&facets=%5B%22batch%22%2C%22industries%22%2C%22subindustry%22"
                        f"%2C%22status%22%2C%22regions%22%2C%22isHiring%22"
                        f"%2C%22nonprofit%22%2C%22top100%22%5D"
                        f"&tagFilters="
                    ),
                }
            ]
        }

        resp = session.post(ALGOLIA_URL, params=ALGOLIA_PARAMS, json=payload)
        resp.raise_for_status()
        result = resp.json()["results"][0]
        hits = result.get("hits", [])
        nb_pages = result.get("nbPages", 1)

        all_hits.extend(hits)
        page += 1
        if page >= nb_pages:
            break
        time.sleep(0.3)

    return all_hits


def fetch_batch_yc_oss(batch_slug: str, session: requests.Session) -> list[dict]:
    """Fallback: fetch batch data from yc-oss/api GitHub repo."""
    url = f"{YC_OSS_BASE}/{batch_slug}.json"
    resp = session.get(url)
    resp.raise_for_status()
    return resp.json()


def extract_company_data(hit: dict, batch_display: str) -> dict:
    """Extract relevant fields from an Algolia hit or yc-oss record."""
    return {
        "name": hit.get("name", ""),
        "slug": hit.get("slug", ""),
        "batch": hit.get("batch", batch_display),
        "batch_display": batch_display,
        "one_liner": hit.get("one_liner", ""),
        "long_description": hit.get("long_description", ""),
        "website": hit.get("website", ""),
        "yc_url": f"https://www.ycombinator.com/companies/{hit.get('slug', '')}",
        "industries": hit.get("industries", []),
        "subindustry": hit.get("subindustry", ""),
        "tags": hit.get("tags", []),
        "team_size": hit.get("team_size", 0),
        "regions": hit.get("regions", []),
        "all_locations": hit.get("all_locations", ""),
        "is_hiring": hit.get("isHiring", False),
        "status": hit.get("status", ""),
        "stage": hit.get("stage", ""),
        "logo_url": hit.get("small_logo_thumb_url", hit.get("smallLogoUrl", "")),
    }


def main():
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
    output_file = os.path.join(output_dir, "yc_companies_raw.json")
    os.makedirs(output_dir, exist_ok=True)

    session = requests.Session()
    session.headers["User-Agent"] = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )

    all_companies = []

    # Strategy 1: Algolia API (live, accurate)
    print("=== Strategy 1: Algolia API ===")
    algolia_ok = True
    for batch_name, batch_slug in TARGET_BATCHES.items():
        try:
            hits = fetch_batch_algolia(batch_name, session)
            companies = [extract_company_data(h, batch_name) for h in hits]
            all_companies.extend(companies)
            print(f"  ✓ {batch_name}: {len(companies)} companies")
        except Exception as e:
            print(f"  ✗ {batch_name} failed: {e}")
            algolia_ok = False
        time.sleep(0.3)

    # Strategy 2: Fallback to yc-oss if Algolia failed
    if not algolia_ok or len(all_companies) < 50:
        print(f"\n=== Strategy 2: yc-oss/api fallback (Algolia got {len(all_companies)}) ===")
        all_companies = []
        for batch_name, batch_slug in TARGET_BATCHES.items():
            try:
                raw = fetch_batch_yc_oss(batch_slug, session)
                companies = [extract_company_data(c, batch_name) for c in raw]
                all_companies.extend(companies)
                print(f"  ✓ {batch_name}: {len(companies)} companies")
            except Exception as e:
                print(f"  ✗ {batch_name} failed: {e}")
            time.sleep(0.3)

    all_companies.sort(key=lambda c: (c["batch_display"], c["name"]))

    # Summary
    print(f"\n=== Results ===")
    batch_counts = {}
    for c in all_companies:
        bd = c["batch_display"]
        batch_counts[bd] = batch_counts.get(bd, 0) + 1
    for batch_name in TARGET_BATCHES:
        count = batch_counts.get(batch_name, 0)
        print(f"  {batch_name}: {count} companies")
    print(f"  Total: {len(all_companies)} companies")

    with open(output_file, "w") as f:
        json.dump(all_companies, f, indent=2, ensure_ascii=False)
    print(f"\nSaved to {output_file}")


if __name__ == "__main__":
    main()
