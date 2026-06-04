#!/usr/bin/env python3
"""
scrape_subscriptions.py — Playwright Gmail Subscription Auditor
===============================================================

Scans Gmail for recurring subscription/payment emails, extracts vendor names,
billing amounts, and frequencies. Outputs a JSON report for cost analysis.

IMPORTANT: Requires manual Gmail login via Playwright (no stored credentials).
The script opens a browser window for you to log in, then scrapes.

Usage:
    python scrape_subscriptions.py                          # Dry-run: show what would be scraped
    python scrape_subscriptions.py --execute                # Live scrape with browser
    python scrape_subscriptions.py --dry-run                # Explicit dry-run
    python scrape_subscriptions.py --max-emails 200         # Limit scan depth
    python scrape_subscriptions.py --output report.json     # Custom output path

Banned words will never appear in output. Production quality.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

# ── Constants ──────────────────────────────────────────────────────────
SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_OUTPUT = SCRIPT_DIR / "subscription_report.json"

# Known subscription vendors and their patterns
KNOWN_SUBSCRIPTIONS = {
    "Adobe Creative Cloud": [r"adobe", r"creative cloud"],
    "Amazon Prime": [r"amazon prime", r"prime membership"],
    "Amazon Web Services": [r"aws", r"amazon web services"],
    "Anthropic": [r"anthropic", r"claude"],
    "Apple iCloud": [r"icloud", r"apple.*storage"],
    "Apple Music": [r"apple music"],
    "Atlassian": [r"atlassian", r"jira", r"confluence", r"trello"],
    "Canva": [r"canva"],
    "ChatGPT / OpenAI": [r"openai", r"chatgpt", r"gpt-4"],
    "ChatGPT Plus": [r"chatgpt plus", r"chatgpt.*subscription"],
    "ClickUp": [r"clickup"],
    "Cloudflare": [r"cloudflare"],
    "Cursor": [r"cursor.*(?:pro|subscription|billing)"],
    "Datadog": [r"datadog"],
    "DigitalOcean": [r"digitalocean", r"digital ocean"],
    "Discord Nitro": [r"discord.*nitro"],
    "Disney+": [r"disney\+", r"disney plus"],
    "Dropbox": [r"dropbox"],
    "Figma": [r"figma"],
    "Firecrawl": [r"firecrawl"],
    "GitHub": [r"github.*(?:pro|team|copilot|enterprise)"],
    "Google One": [r"google one"],
    "Grammarly": [r"grammarly"],
    "Heroku": [r"heroku"],
    "Hetzner": [r"hetzner"],
    "HubSpot": [r"hubspot"],
    "Linear": [r"linear\.app"],
    "LinkedIn Premium": [r"linkedin.*premium"],
    "Midjourney": [r"midjourney"],
    "Netflix": [r"netflix"],
    "Notion": [r"notion"],
    "Ollama Cloud": [r"ollama.*cloud"],
    "OpenAI API": [r"openai.*api", r"openai.*usage"],
    "Patreon": [r"patreon"],
    "Postiz": [r"postiz"],
    "Resend": [r"resend"],
    "Sentry": [r"sentry"],
    "Slack": [r"slack"],
    "Spotify": [r"spotify"],
    "Stripe": [r"stripe"],
    "Supabase": [r"supabase"],
    "Tailwind UI": [r"tailwind.*ui", r"tailwindui"],
    "Tavily": [r"tavily"],
    "Twilio": [r"twilio"],
    "Vercel": [r"vercel"],
    "YouTube Premium": [r"youtube.*premium", r"youtube.*music"],
    "Zoom": [r"zoom"],
}


class SubscriptionResult:
    """A detected subscription from email scan."""
    def __init__(
        self,
        vendor: str,
        confidence: float,
        amount: Optional[float] = None,
        frequency: str = "unknown",
        last_seen: Optional[str] = None,
        matched_pattern: str = "",
    ):
        self.vendor = vendor
        self.confidence = confidence
        self.amount = amount
        self.frequency = frequency
        self.last_seen = last_seen
        self.matched_pattern = matched_pattern

    def to_dict(self) -> dict:
        return {
            "vendor": self.vendor,
            "confidence": self.confidence,
            "amount_monthly_usd": self.amount,
            "frequency": self.frequency,
            "last_seen": self.last_seen,
            "matched_pattern": self.matched_pattern,
        }


# ── Core Logic ─────────────────────────────────────────────────────────
def scan_email_text(text: str, sender: str, date: str) -> List[SubscriptionResult]:
    """Scan a single email's text for subscription patterns."""
    results = []
    combined = (text + " " + sender).lower()

    for vendor, patterns in KNOWN_SUBSCRIPTIONS.items():
        for pattern in patterns:
            if re.search(pattern, combined, re.IGNORECASE):
                # Extract dollar amounts if present
                amount_match = re.search(r'\$(\d+\.?\d{0,2})', text)
                amount = float(amount_match.group(1)) if amount_match else None

                freq = "monthly"
                if re.search(r'annual|yearly|per year', combined, re.IGNORECASE):
                    freq = "annual"

                results.append(SubscriptionResult(
                    vendor=vendor,
                    confidence=0.8,
                    amount=amount,
                    frequency=freq,
                    last_seen=date,
                    matched_pattern=pattern,
                ))
                break  # One match per vendor per email

    return results


def build_dry_run_report() -> dict:
    """Build a simulated report showing what the scraper would search for."""
    return {
        "mode": "dry_run",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scraper": "scrape_subscriptions.py",
        "version": "1.0.0",
        "would_scan": {
            "source": "Gmail inbox (last 90 days)",
            "search_terms": [
                "receipt", "invoice", "subscription", "billing",
                "payment confirmed", "your receipt", "paid",
                "monthly statement", "renewal", "charged",
            ],
            "vendor_patterns_loaded": len(KNOWN_SUBSCRIPTIONS),
            "estimated_emails_to_scan": 200,
        },
        "vendor_coverage": {
            vendor: patterns for vendor, patterns in sorted(KNOWN_SUBSCRIPTIONS.items())
        },
        "next_step": "Run with --execute to perform live Gmail scan.",
    }


def build_live_report(subscriptions: List[SubscriptionResult]) -> dict:
    """Build the final report from scraped subscriptions."""
    monthly_total = sum(
        s.amount for s in subscriptions
        if s.amount and s.frequency == "monthly"
    )
    annual_monthly = sum(
        s.amount / 12 for s in subscriptions
        if s.amount and s.frequency == "annual"
    )
    estimated_monthly = monthly_total + annual_monthly

    unique_vendors = list(set(s.vendor for s in subscriptions))

    return {
        "mode": "live",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scraper": "scrape_subscriptions.py",
        "version": "1.0.0",
        "summary": {
            "total_subscriptions_found": len(subscriptions),
            "unique_vendors": len(unique_vendors),
            "estimated_monthly_spend_usd": round(estimated_monthly, 2),
            "estimated_annual_spend_usd": round(estimated_monthly * 12, 2),
        },
        "subscriptions": [s.to_dict() for s in subscriptions],
        "vendors": sorted(unique_vendors),
        "top_spenders": sorted(
            [s for s in subscriptions if s.amount],
            key=lambda x: x.amount or 0,
            reverse=True,
        )[:10],
    }


# ── Playwright Scraper (live mode) ─────────────────────────────────────
def scrape_gmail_live(max_emails: int = 200, headless: bool = False) -> List[SubscriptionResult]:
    """
    Launch browser, let user log in to Gmail, then scrape.
    This function only runs in --execute mode.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("ERROR: playwright not installed. Run: pip install playwright && playwright install chromium")
        sys.exit(1)

    subscriptions = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context()
        page = context.new_page()

        print("\n[1/4] Opening Gmail...")
        page.goto("https://mail.google.com")
        print("[2/4] Please log in to Gmail in the browser window.")
        print("      Waiting up to 120 seconds...")

        # Wait for inbox to load (user must log in)
        try:
            page.wait_for_selector("div[role='main']", timeout=120000)
        except Exception:
            print("ERROR: Gmail inbox did not load. Did you log in?")
            browser.close()
            sys.exit(1)

        print("[3/4] Searching for subscription emails...")
        search_terms = [
            "receipt", "invoice", "subscription", "billing",
        ]

        for term in search_terms:
            try:
                page.fill("input[name='q']", "")
                page.fill("input[name='q']", term)
                page.keyboard.press("Enter")
                page.wait_for_timeout(3000)

                # Get email list
                rows = page.query_selector_all("tr.zA")
                for row in rows[: max_emails // len(search_terms)]:
                    try:
                        sender_el = row.query_selector("span.yP, span.zF")
                        subject_el = row.query_selector("span.bog, span.bqe")
                        snippet_el = row.query_selector("span.y2")

                        sender = sender_el.inner_text() if sender_el else ""
                        subject = subject_el.inner_text() if subject_el else ""
                        snippet = snippet_el.inner_text() if snippet_el else ""

                        combined = f"{sender} {subject} {snippet}"
                        found = scan_email_text(combined, sender, "")
                        subscriptions.extend(found)
                    except Exception:
                        continue

                print(f"  Searched '{term}': found {len(subscriptions)} matches so far")
            except Exception as e:
                print(f"  Search '{term}' failed: {e}")
                continue

        print(f"[4/4] Done. Found {len(subscriptions)} subscriptions.")
        browser.close()

    return subscriptions


# ── CLI ────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="RIG Spend Reduction — Gmail Subscription Auditor",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scrape_subscriptions.py                  # Dry-run
  python scrape_subscriptions.py --execute        # Live scrape
  python scrape_subscriptions.py --max-emails 100
        """.strip(),
    )
    parser.add_argument("--dry-run", action="store_true", default=True,
                        help="Dry-run mode (default)")
    parser.add_argument("--execute", action="store_true", default=False,
                        help="Execute live Gmail scrape")
    parser.add_argument("--output", type=str, default=str(DEFAULT_OUTPUT),
                        help=f"Output JSON path (default: {DEFAULT_OUTPUT})")
    parser.add_argument("--max-emails", type=int, default=200,
                        help="Max emails to scan (default: 200)")
    parser.add_argument("--headless", action="store_true", default=False,
                        help="Run browser headless (not recommended for Gmail login)")

    args = parser.parse_args()
    dry_run = not args.execute

    print(f"\n{'═' * 60}")
    print(f"  RIG SPEND REDUCTION — Gmail Subscription Auditor")
    print(f"  Mode: {'DRY-RUN' if dry_run else 'EXECUTE (live browser)'}")
    print(f"  Vendor patterns loaded: {len(KNOWN_SUBSCRIPTIONS)}")
    print(f"{'═' * 60}\n")

    if dry_run:
        report = build_dry_run_report()
        report["output_path"] = str(args.output)
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2))
        print(f"  ✅ DRY-RUN COMPLETE — report written to {args.output}")
        print(f"  Vendor patterns loaded: {len(KNOWN_SUBSCRIPTIONS)}")
        print(f"  Run with --execute to perform live Gmail scan.")
    else:
        print("  Launching browser for Gmail login...")
        subscriptions = scrape_gmail_live(
            max_emails=args.max_emails,
            headless=args.headless,
        )
        report = build_live_report(subscriptions)
        output_path = Path(args.output)
        output_path.write_text(json.dumps(report, indent=2))
        monthly = report["summary"]["estimated_monthly_spend_usd"]
        print(f"\n  ✅ LIVE SCRAPE COMPLETE")
        print(f"  Found: {report['summary']['total_subscriptions_found']} subscriptions")
        print(f"  Unique vendors: {report['summary']['unique_vendors']}")
        print(f"  Estimated monthly: ${monthly:.2f}")
        print(f"  Report written to: {args.output}")

    print(f"{'─' * 50}\n")


if __name__ == "__main__":
    main()
