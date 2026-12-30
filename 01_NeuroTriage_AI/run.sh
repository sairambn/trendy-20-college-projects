#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PORT="${PORT:-8101}"
echo "Starting NeuroTriage AI at http://127.0.0.1:${PORT}"
if command -v xdg-open >/dev/null 2>&1; then
  (sleep 1 && xdg-open "http://127.0.0.1:${PORT}" >/dev/null 2>&1 || true) &
elif command -v open >/dev/null 2>&1; then
  (sleep 1 && open "http://127.0.0.1:${PORT}" >/dev/null 2>&1 || true) &
fi
exec python3 app/server.py --port "${PORT}"
