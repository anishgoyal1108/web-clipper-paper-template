#!/usr/bin/env bash
# One-time setup: fetch Obsidian Web Clipper at the tag the template was written
# for and build the harness against its template engine.
set -euo pipefail
cd "$(dirname "$0")"
TAG="${CLIPPER_TAG:-1.7.1}"
[ -d obsidian-clipper ] || git clone --branch "$TAG" --depth 1 https://github.com/obsidianmd/obsidian-clipper.git
cp harness.ts obsidian-clipper/src/
cp build-harness.mjs obsidian-clipper/
cd obsidian-clipper
npm install --ignore-scripts --no-audit --no-fund
node build-harness.mjs
