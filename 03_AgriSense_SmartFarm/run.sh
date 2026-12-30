#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PORT="${PORT:-8103}"
HOST="${HOST:-127.0.0.1}"
echo "Starting AgriSense SmartFarm on http://${HOST}:${PORT} ..."
exec python3 -m app.server --host "${HOST}" --port "${PORT}"
