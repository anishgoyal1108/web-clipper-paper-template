#!/usr/bin/env bash
# Save the publisher pages listed in urls.txt into fixtures/. The five pages that
# refuse curl (atypon, ieee, pubmed, hf, biorxiv) have hand-written stand-ins in
# the repository and are left alone.
set -uo pipefail
cd "$(dirname "$0")"
mkdir -p fixtures
while read -r name url; do
  [ -s "fixtures/$name.html" ] && continue
  if curl -fsSL --max-time 40 -A "Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0" -o "fixtures/$name.html" "$url"; then
    echo "saved    $name"
  else
    rm -f "fixtures/$name.html"
    echo "skipped  $name (the site refused the download)"
  fi
done < urls.txt
