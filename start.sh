#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "Starting JARVIS Capital FastAPI quant backend on http://127.0.0.1:8000 ..."
(
  cd "$ROOT_DIR/backend"
  .venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
) &
BACK_PID=$!

cleanup() {
  kill "$BACK_PID" 2>/dev/null || true
}
trap cleanup EXIT

echo "Starting JARVIS Capital Next.js terminal on http://127.0.0.1:3000 ..."
cd "$ROOT_DIR/frontend"
npm run dev
