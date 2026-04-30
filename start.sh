#!/usr/bin/env bash
# Start backend (FastAPI) and frontend (Next.js) together.
# Run from the project root:  ./start.sh

set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"

# ── Backend ────────────────────────────────────────────────────────────────────
echo "▶ Starting FastAPI backend on http://localhost:8000 ..."
source "$ROOT/venv/bin/activate"
uvicorn api.server:app --reload --port 8000 &
BACKEND_PID=$!

# Wait for backend to be ready (poll /health up to 15 s)
echo "  Waiting for backend..."
for i in $(seq 1 15); do
  if curl -s http://localhost:8000/health >/dev/null 2>&1; then
    echo "  Backend ready ✓"
    break
  fi
  sleep 1
done

# ── Frontend ───────────────────────────────────────────────────────────────────
echo "▶ Starting Next.js frontend on http://localhost:3000 ..."
cd "$ROOT/frontend"
npm run dev &
FRONTEND_PID=$!

# Wait for Next.js to finish its initial compile (poll port 3000 up to 30 s)
echo "  Waiting for frontend..."
for i in $(seq 1 30); do
  if curl -s http://localhost:3000 >/dev/null 2>&1; then
    echo "  Frontend ready ✓"
    break
  fi
  sleep 1
done

echo ""
echo "  Backend  → http://localhost:8000"
echo "  API Docs → http://localhost:8000/docs"
echo "  Frontend → http://localhost:3000"
echo ""

# Auto-open browser (macOS: open, Linux: xdg-open)
if command -v open >/dev/null 2>&1; then
  open http://localhost:3000
elif command -v xdg-open >/dev/null 2>&1; then
  xdg-open http://localhost:3000
fi

echo "  Press Ctrl+C to stop both services."
echo ""

# Kill both processes on Ctrl+C / SIGTERM
trap "echo ''; echo 'Stopping...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait
