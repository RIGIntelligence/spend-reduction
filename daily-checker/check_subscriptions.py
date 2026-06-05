#!/usr/bin/env python3
"""
check_subscriptions.py — Daily Subscription Checker (Headless)
==============================================================

Scans Gmail via IMAP for subscription/receipt emails, matches against
47 known vendor patterns, and outputs a cancellation report.

Designed for cron: no browser, no manual login. Uses Gmail App Password.

Usage:
    # Interactive (prompts for password if not in env):
    python check_subscriptions.py

    # With environment variables set:
    GMAIL_USER="me@gmail.com" GMAIL_APP_PASSWORD="xxxx" python check_subscriptions.py

    # Output to custom path:
    python check_subscriptions.py --report-path /tmp/cancellation-report.json

Setup:
    1. Enable IMAP in Gmail settings
    2. Create an App Password at https://myaccount.google.com/apppasswords
    3. Export credentials or create .env file
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# ── Constants ──────────────────────────────────────────────────────────
SCRIPT_DIR = Path(__file__).resolve().parent
REPO_DIR = SCRIPT_DIR.parent
DATA_DIR = REPO_DIR / "data"
DEFAULT_REPORT = SCRIPT_DIR / "daily_report.json"
HISTORY_FILE = SCRIPT_DIR / ".seen_subscriptions.json"

# Import vendor patterns from the parent scanner
# (Alternative: duplicate the dict here for standalone use)
KNOWN_SUBSCRIPTIONS: Dict[str, List[str]] = {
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

# Gmail search terms that indicate subscription/receipt emails
SEARCH_TERMS = [
    "receipt", "invoice", "subscription", "billing",
    "payment confirmed", "your receipt", "paid",
    "monthly statement", "renewal", "charged",
]

# IMAP settings
IMAP_SERVER = "imap.gmail.com"
IMAP_PORT = 993
SEARCH_DAYS = 7  # Only check last 7 days for new subscriptions
FULL_SCAN_DAYS = 90  # Full scan on first run


# ── Detection Logic ────────────────────────────────────────────────────
def scan_email(sender: str, subject: str, body_snippet: str, date_str: str) -> Optional[dict]:
    """Check a single email against known vendor patterns."""
    combined = f"{sender} {subject} {body_snippet}".lower()

    for vendor, patterns in KNOWN_SUBSCRIPTIONS.items():
        for pattern in patterns:
            if re.search(pattern, combined, re.IGNORECASE):
                # Extract dollar amounts
                amount_match = re.search(r'\$(\d+\.?\d{0,2})', combined)
                amount = float(amount_match.group(1)) if amount_match else None

                freq = "monthly"
                if re.search(r'annual|yearly|per year', combined, re.IGNORECASE):
                    freq = "annual"

                return {
                    "vendor": vendor,
                    "confidence": 0.8,
                    "amount_monthly_usd": amount,
                    "frequency": freq,
                    "last_seen": date_str,
                    "sender": sender[:100],
                    "subject": subject[:200],
                    "matched_pattern": pattern,
                }
    return None


def load_history() -> list:
    """Load previously seen subscriptions from history file."""
    if HISTORY_FILE.exists():
        try:
            return json.loads(HISTORY_FILE.read_text())
        except (json.JSONDecodeError, OSError):
            return []
    return []


def save_history(subscriptions: list) -> None:
    """Save seen subscriptions to history file."""
    HISTORY_FILE.write_text(json.dumps(subscriptions, indent=2))


def find_new_subscriptions(current: list, history: list) -> list:
    """Return subscriptions not seen in previous runs."""
    seen_vendors = {s["vendor"] for s in history}
    return [s for s in current if s["vendor"] not in seen_vendors]


# ── IMAP Connection ────────────────────────────────────────────────────
def connect_imap(username: str, password: str):
    """Connect to Gmail IMAP and return the connection object."""
    import imaplib

    mail = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
    mail.login(username, password)
    mail.select("INBOX")
    return mail


def fetch_emails(mail, username: str, days: int) -> List[dict]:
    """Fetch subscription-related emails from the last N days."""
    import email as email_parser
    from email.header import decode_header

    since_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%d-%b-%Y")
    results = []
    seen_uids = set()

    for term in SEARCH_TERMS:
        search_cmd = f'(SINCE {since_date} SUBJECT "{term}")'
        try:
            status, message_ids = mail.search(None, search_cmd)
            if status != "OK":
                continue

            ids = message_ids[0].split() if message_ids[0] else []
            for mid in ids[-50:]:  # Max 50 per search term
                status, msg_data = mail.fetch(mid, "(UID FLAGS BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
                if status != "OK":
                    continue

                for part in msg_data:
                    if isinstance(part, tuple):
                        # Parse the email header
                        msg = email_parser.message_from_bytes(part[1])

                        sender = msg.get("From", "")
                        subject = msg.get("Subject", "")
                        date_str = msg.get("Date", "")

                        # Decode subject if needed
                        decoded_parts = decode_header(subject)
                        subject = " ".join(
                            part.decode(charset or "utf-8") if isinstance(part, bytes)
                            else str(part)
                            for part, charset in decoded_parts
                        )

                        # Parse date to ISO format
                        try:
                            dt = parsedate_to_datetime(date_str)
                            iso_date = dt.isoformat()
                        except Exception:
                            iso_date = date_str

                        results.append({
                            "sender": sender,
                            "subject": subject,
                            "date": iso_date,
                        })
        except Exception as e:
            print(f"  Search '{term}' error: {e}", file=sys.stderr)
            continue

    return results


# ── Report Generation ──────────────────────────────────────────────────
def build_report(
    found: list,
    new_found: list,
    history: list,
    all_subscriptions: list,
    mode: str = "daily",
) -> dict:
    """Build the daily report JSON."""
    monthly_total = sum(
        s.get("amount_monthly_usd", 0) or 0 for s in all_subscriptions
        if s.get("frequency") == "monthly"
    )
    annual_monthly = sum(
        (s.get("amount_monthly_usd", 0) or 0) / 12 for s in all_subscriptions
        if s.get("frequency") == "annual"
    )
    estimated_monthly = monthly_total + annual_monthly

    unique_vendors = sorted(set(s["vendor"] for s in all_subscriptions))

    # Load OSS alternatives if available
    oss_mappings = {}
    oss_path = DATA_DIR / "open-source-alternatives.json"
    if oss_path.exists():
        try:
            oss_data = json.loads(oss_path.read_text())
            for category, items in oss_data.get("categories", {}).items():
                for item in items:
                    paid_name = item.get("paid", "").split(" (")[0].lower()
                    for vendor in unique_vendors:
                        if vendor.lower() in paid_name or paid_name in vendor.lower():
                            oss_mappings[vendor] = {
                                "oss_alternative": item.get("oss_alternative", ""),
                                "savings": item.get("savings", ""),
                                "migration_difficulty": item.get("migration_difficulty", "unknown"),
                                "build_card": item.get("build_card", ""),
                            }
        except (json.JSONDecodeError, OSError):
            pass

    report = {
        "mode": mode,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "script_version": "1.0.0",
        "search_window_days": SEARCH_DAYS if mode == "daily" else FULL_SCAN_DAYS,
        "vendor_patterns_loaded": len(KNOWN_SUBSCRIPTIONS),
        "summary": {
            "subscriptions_scanned": len(all_subscriptions),
            "new_subscriptions_found": len(new_found),
            "unique_vendors": len(unique_vendors),
            "estimated_monthly_spend_usd": round(estimated_monthly, 2),
            "estimated_annual_spend_usd": round(estimated_monthly * 12, 2),
        },
        "new_subscriptions": [s for s in new_found],
        "all_active_subscriptions": [s for s in sorted(all_subscriptions, key=lambda x: x.get("amount_monthly_usd", 0) or 0, reverse=True)],
        "oss_alternatives": oss_mappings,
        "recommendations": _generate_recommendations(all_subscriptions, oss_mappings),
    }

    return report


def _generate_recommendations(subscriptions: list, oss_mappings: dict) -> list:
    """Generate actionable recommendations sorted by savings impact."""
    recommendations = []

    for sub in sorted(subscriptions, key=lambda x: x.get("amount_monthly_usd", 0) or 0, reverse=True):
        vendor = sub["vendor"]
        amount = sub.get("amount_monthly_usd")
        if amount is None:
            amount_display = "unknown"
        else:
            amount_display = f"${amount:.2f}/mo"

        if vendor in oss_mappings:
            oss = oss_mappings[vendor]
            recommendations.append({
                "action": f"Replace {vendor} ({amount_display}) with {oss['oss_alternative']}",
                "savings": oss["savings"],
                "difficulty": oss["migration_difficulty"],
                "build_card": oss["build_card"],
                "vendor": vendor,
            })
        else:
            recommendations.append({
                "action": f"Review {vendor} ({amount_display}) — no OSS alternative mapped yet",
                "savings": "unknown",
                "difficulty": "unknown",
                "build_card": "",
                "vendor": vendor,
            })

    return recommendations


# ── CLI ────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="RIG Spend Reduction — Daily Subscription Checker",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--report-path", type=str, default=str(DEFAULT_REPORT),
                        help=f"Report output path (default: {DEFAULT_REPORT})")
    parser.add_argument("--days", type=int, default=SEARCH_DAYS,
                        help=f"Days to search back (default: {SEARCH_DAYS})")
    parser.add_argument("--full-scan", action="store_true", default=False,
                        help="Perform full 90-day scan instead of daily")
    parser.add_argument("--user", type=str, default=os.environ.get("GMAIL_USER", ""),
                        help="Gmail address (or set GMAIL_USER env)")
    parser.add_argument("--password", type=str, default=os.environ.get("GMAIL_APP_PASSWORD", ""),
                        help="Gmail App Password (or set GMAIL_APP_PASSWORD env)")
    parser.add_argument("--save-history", action="store_true", default=True,
                        help="Save subscription history (default: True)")

    args = parser.parse_args()
    days = FULL_SCAN_DAYS if args.full_scan else args.days
    mode = "full_scan" if args.full_scan else "daily"

    print(f"\n{'═' * 60}")
    print(f"  RIG SPEND REDUCTION — Daily Subscription Checker")
    print(f"  Mode: {mode.upper()}")
    print(f"  Search window: {days} days")
    print(f"  Vendor patterns: {len(KNOWN_SUBSCRIPTIONS)}")
    print(f"{'═' * 60}\n")

    # Get credentials
    username = args.user
    password = args.password

    if not username:
        username = input("  Gmail address: ").strip()
    if not password:
        import getpass
        password = getpass.getpass("  Gmail App Password (hidden): ")

    if not username or not password:
        print("  ❌ ERROR: Gmail credentials required.")
        print("  Set GMAIL_USER and GMAIL_APP_PASSWORD env vars or provide via flags.")
        sys.exit(1)

    # Connect to IMAP
    print(f"  [1/5] Connecting to Gmail IMAP as {username}...")
    try:
        mail = connect_imap(username, password)
        print(f"  ✅ Connected")
    except Exception as e:
        print(f"  ❌ IMAP connection failed: {e}")
        print("  Troubleshooting:")
        print("    1. Enable IMAP: https://mail.google.com -> Settings -> Forwarding/IMAP")
        print("    2. Create App Password: https://myaccount.google.com/apppasswords")
        print("    3. Set env: export GMAIL_USER='you@gmail.com' GMAIL_APP_PASSWORD='xxxx'")
        sys.exit(1)

    # Fetch emails
    print(f"  [2/5] Fetching subscription/receipt emails from last {days} days...")
    emails = fetch_emails(mail, username, days)
    print(f"  ✅ Retrieved {len(emails)} candidate emails")

    # Scan for subscription patterns
    print(f"  [3/5] Scanning against {len(KNOWN_SUBSCRIPTIONS)} vendor patterns...")
    all_subscriptions = []
    seen_vendor_keys = set()
    for email_data in emails:
        found = scan_email(
            email_data["sender"],
            email_data["subject"],
            "",
            email_data["date"],
        )
        if found and found["vendor"] not in seen_vendor_keys:
            all_subscriptions.append(found)
            seen_vendor_keys.add(found["vendor"])

    print(f"  ✅ Detected {len(all_subscriptions)} unique subscriptions")

    # Find new subscriptions vs history
    print(f"  [4/5] Computing changes from previous scan...")
    history = load_history()
    new_subs = find_new_subscriptions(all_subscriptions, history)

    if new_subs:
        print(f"  ⚠️  NEW SUBSCRIPTIONS FOUND: {len(new_subs)}")
        for s in new_subs:
            amt = f"${s['amount_monthly_usd']:.2f}/mo" if s['amount_monthly_usd'] else "unknown cost"
            print(f"      • {s['vendor']} ({amt}) — {s.get('sender', '')}")
    else:
        print(f"  ✅ No new subscriptions since last scan")

    # Save history
    if args.save_history:
        save_history(all_subscriptions)
        print(f"  ✅ History saved ({len(all_subscriptions)} total tracked)")

    # Build and save report
    print(f"  [5/5] Generating report...")
    report = build_report(
        found=all_subscriptions,
        new_found=new_subs,
        history=history,
        all_subscriptions=all_subscriptions,
        mode=mode,
    )

    output_path = Path(args.report_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2))

    # Summary
    summary = report["summary"]
    print(f"\n{'═' * 60}")
    print(f"  📊 DAILY SUBSCRIPTION REPORT")
    print(f"{'═' * 60}")
    print(f"  Subscriptions detected: {summary['subscriptions_scanned']}")
    print(f"  New since last scan:    {summary['new_subscriptions_found']}")
    print(f"  Unique vendors:         {summary['unique_vendors']}")
    print(f"  Estimated monthly:      ${summary['estimated_monthly_spend_usd']:.2f}")
    print(f"  Estimated annual:       ${summary['estimated_annual_spend_usd']:.2f}")

    if report["recommendations"]:
        print(f"\n  {'─' * 50}")
        print(f"  TOP SAVINGS RECOMMENDATIONS")
        print(f"  {'─' * 50}")
        for i, rec in enumerate(report["recommendations"][:5], 1):
            print(f"  {i}. {rec['action']}")
            if rec["savings"]:
                print(f"     Savings: {rec['savings']} | Difficulty: {rec['difficulty']}")
            if rec["build_card"]:
                print(f"     Build card: {rec['build_card']}")

    print(f"\n  Report saved: {output_path}")
    print(f"{'─' * 60}\n")

    mail.logout()


if __name__ == "__main__":
    main()