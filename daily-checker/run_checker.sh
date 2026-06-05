#!/usr/bin/env bash
# run_checker.sh — Wrapper for daily cron job
# Loads env vars, runs checker, reports results
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"
REPORT_FILE="${SCRIPT_DIR}/daily_report.json"
LOG_FILE="${SCRIPT_DIR}/checker.log"

cd "$REPO_DIR"

# Source .env if present
if [ -f "${SCRIPT_DIR}/.env" ]; then
    set -a
    source "${SCRIPT_DIR}/.env"
    set +a
fi

# Check credentials
if [ -z "${GMAIL_USER:-}" ] || [ -z "${GMAIL_APP_PASSWORD:-}" ]; then
    echo "[$(date)] ERROR: GMAIL_USER or GMAIL_APP_PASSWORD not set" >> "$LOG_FILE"
    exit 1
fi

# Run the checker
python3 "${SCRIPT_DIR}/check_subscriptions.py" \
    --user "$GMAIL_USER" \
    --password "$GMAIL_APP_PASSWORD" \
    --report-path "$REPORT_FILE" \
    --days 7 \
    2>&1 | tee -a "$LOG_FILE"

echo "[$(date)] Check complete. Report: $REPORT_FILE" >> "$LOG_FILE"