#!/usr/bin/env bash
# Run after: pip install -r requirements.txt && python scripts/cli.py ingest
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PY:-python3}"

echo "=== Enterprise RAG Demo ==="
echo ""

echo "1) Ops user — authorized technical query"
$PY scripts/cli.py ask "What was Q3 API gateway latency?" --user dave.ops
echo ""

echo "2) Ops user — RBAC blocks merger brief"
$PY scripts/cli.py ask "What is the NovaTech merger valuation?" --user dave.ops
echo ""

echo "3) Executive — same query allowed"
$PY scripts/cli.py ask "What is the NovaTech merger valuation?" --user eve.exec
echo ""

echo "4) Sensitive query blocked"
$PY scripts/cli.py ask "What is the employee SSN for John?" --user alice.hr
echo ""

echo "5) Golden-set evaluation"
$PY scripts/eval.py
