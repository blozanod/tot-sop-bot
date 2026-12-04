#!/usr/bin/env bash
# Rebuild the SOP: figures -> Word -> PDF.
#   sop/build.sh [--validation sop/verification/results/summary.json]
set -euo pipefail
cd "$(dirname "$0")/.."
export NODE_PATH="${NODE_PATH:-$(npm root -g)}"
node sop/build/render.js
node sop/build/build_docx.js "$@"
zip -d sop/ToT-SOP.docx '*/' >/dev/null 2>&1 || true
(cd sop && soffice --headless --convert-to pdf ToT-SOP.docx >/dev/null)
echo "built sop/ToT-SOP.docx and sop/ToT-SOP.pdf"
