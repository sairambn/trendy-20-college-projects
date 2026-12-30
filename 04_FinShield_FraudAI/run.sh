#!/usr/bin/env bash
set -euo pipefail
PORT="${PORT:-8104}"
echo "Starting FinShield FraudAI on http://127.0.0.1:${PORT} ..."
exec python3 -m app.server --host "${HOST:-127.0.0.1}" --port "${PORT}"
