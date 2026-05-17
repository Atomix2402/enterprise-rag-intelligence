#!/usr/bin/env bash
# Export executive summary to PDF
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HTML="$ROOT/docs/executive_summary.html"
OUT="$ROOT/docs/Enterprise_RAG_Executive_Summary.pdf"

CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
if [[ -x "$CHROME" ]]; then
  "$CHROME" --headless=new --disable-gpu --no-pdf-header-footer \
    --print-to-pdf="$OUT" "file://$HTML"
  echo "PDF written: $OUT"
else
  echo "Open in browser and Print → Save as PDF:"
  echo "  $HTML"
  [[ "$(uname)" == "Darwin" ]] && open "$HTML"
fi
