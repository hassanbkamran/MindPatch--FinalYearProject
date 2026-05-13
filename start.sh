#!/bin/bash
# MindPatch – Start All Services
# Usage: bash start.sh

set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'

echo ""
echo -e "${BLUE}██╗   ██╗██╗███╗   ██╗██████╗ ██████╗  █████╗ ████████╗ ██████╗██╗  ██╗${NC}"
echo -e "${BLUE}███╗ ███║██║████╗  ██║██╔══██╗██╔══██╗██╔══██╗╚══██╔══╝██╔════╝██║  ██║${NC}"
echo -e "${BLUE}████████║██║██╔██╗ ██║██║  ██║██████╔╝███████║   ██║   ██║     ███████║${NC}"
echo -e "${BLUE}██╔██╔██║██║██║╚██╗██║██║  ██║██╔═══╝ ██╔══██║   ██║   ██║     ██╔══██║${NC}"
echo -e "${BLUE}██║ ╚═╝ ██║██║██║ ╚████║██████╔╝██║     ██║  ██║   ██║   ╚██████╗██║  ██║${NC}"
echo -e "${BLUE}╚═╝     ╚═╝╚═╝╚═╝  ╚═══╝╚═════╝ ╚═╝     ╚═╝  ╚═╝   ╚═╝    ╚═════╝╚═╝  ╚═╝${NC}"
echo ""
echo -e " ${GREEN}Adaptive Cognitive Micro-Recovery System${NC}"
echo ""

# ── Step 1: Train model if not already trained ──────────────────────────────
if [ ! -f "$ROOT/ml_pipeline/models/mindpatch_model.pkl" ]; then
  echo -e "${YELLOW}[1/3] Training MindPatch AI Engine (first run)…${NC}"
  cd "$ROOT/ml_pipeline"

  if ! command -v python3 &>/dev/null; then
    echo -e "${RED}  ✗ Python3 not found. Install Python 3.9+ and run: pip install -r requirements.txt${NC}"
    exit 1
  fi

  pip install -q -r requirements.txt
  python3 run_pipeline.py --skip-eval
  echo -e "${GREEN}  ✓ Model trained${NC}"
else
  echo -e "${GREEN}[1/3] AI Engine already trained ✓${NC}"
fi

# ── Step 2: Start ML service ─────────────────────────────────────────────────
echo -e "${YELLOW}[2/3] Starting MindPatch ML Service on :5001…${NC}"
cd "$ROOT/ml_service"
python3 app.py &
ML_PID=$!
sleep 2
if kill -0 $ML_PID 2>/dev/null; then
  echo -e "${GREEN}  ✓ ML Service running (PID $ML_PID)${NC}"
else
  echo -e "${RED}  ✗ ML Service failed to start${NC}"
fi

# ── Step 3: Start Rails app ───────────────────────────────────────────────────
echo -e "${YELLOW}[3/3] Starting Rails app on :3000…${NC}"
cd "$ROOT"
export ML_SERVICE_URL="http://localhost:5001"

# Use rvm if available
if [ -f "$HOME/.rvm/scripts/rvm" ]; then
  source "$HOME/.rvm/scripts/rvm"
  rvm use 3.3.4 --quiet
fi

bundle exec rails db:migrate --quiet
bundle exec rails server -b 0.0.0.0 -p 3000 &
RAILS_PID=$!
sleep 3

echo ""
echo -e "${GREEN}┌─────────────────────────────────────────┐${NC}"
echo -e "${GREEN}│  MindPatch is running!                   │${NC}"
echo -e "${GREEN}│  Web App  →  http://localhost:3000       │${NC}"
echo -e "${GREEN}│  ML API   →  http://localhost:5001/health│${NC}"
echo -e "${GREEN}└─────────────────────────────────────────┘${NC}"
echo ""
echo "Press Ctrl+C to stop all services."

# Wait and cleanup
trap "echo 'Stopping...'; kill $ML_PID $RAILS_PID 2>/dev/null; exit 0" INT TERM
wait