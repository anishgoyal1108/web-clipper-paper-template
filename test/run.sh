#!/usr/bin/env bash
# Render a template (default: ../Paper.json) against every fixture that is
# present, then print what it would occupy in Firefox's storage.sync.
# Needs ./setup.sh to have been run once.
set -euo pipefail
cd "$(dirname "$0")"
T="${1:-../Paper.json}"
mkdir -p out
while read -r n u; do
  [ -s "fixtures/$n.html" ] || { printf '%-9s (no fixture)\n' "$n"; continue; }
  node obsidian-clipper/dist/harness.cjs "$T" "fixtures/$n.html" "$u" hl.json > "out/$n.md" 2>&1 || echo "FAILED $n"
  printf '%-9s %s | %s\n' "$n" "$(sed -n 1p "out/$n.md")" "$(sed -n 2p "out/$n.md")"
done < urls.txt
NODE_PATH=obsidian-clipper/node_modules node measure.js "$T"
