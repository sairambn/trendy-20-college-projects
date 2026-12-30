#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
PORT="${PORT:-8105}"
HOST="${HOST:-127.0.0.1}"

echo "Starting ResumeLens NLP on http://${HOST}:${PORT}"
exec python3 app/server.py --host "${HOST}" --port "${PORT}"
