#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PORT="${1:-${PORT:-8102}}"
HOST="${HOST:-127.0.0.1}"
echo "Starting PhishGuard XAI on http://${HOST}:${PORT}"
exec python3 -m app.server --host "${HOST}" --port "${PORT}"
