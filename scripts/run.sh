#!/usr/bin/env bash
# Start the ClaimMate server.
# Usage: ./scripts/run.sh
set -euo pipefail

cd "$(dirname "$0")/.."
ROOT=$(pwd)

if [[ ! -d "$ROOT/.venv" ]] && [[ ! -d "../.venv" ]]; then
  echo "No venv found. Create one with:"
  echo "  python3.12 -m venv .venv && .venv/bin/pip install -r claimmate/requirements.txt"
  exit 1
fi

# Prefer venv in repo root, fall back to parent.
if [[ -d "$ROOT/.venv" ]]; then
  PY="$ROOT/.venv/bin/python"
else
  PY="$ROOT/../.venv/bin/python"
fi

echo "Starting ClaimMate on http://127.0.0.1:8181"
echo "First run will download Gemma 4 (~5 GB) to ~/.cache/huggingface — give it a few minutes."
cd "$ROOT/.."
exec "$PY" -m uvicorn claimmate.backend.main:app --host 127.0.0.1 --port 8181
