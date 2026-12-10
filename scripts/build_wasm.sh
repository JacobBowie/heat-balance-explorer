#!/usr/bin/env bash
# Build the browser (WASM) bundle and the release tarball the site pulls.
# Output: dist/heat-balance-wasm.tar.gz with index.html + assets/ at its root.
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf dist/wasm && mkdir -p dist
uv run --with marimo --with "altair>=5" marimo export html-wasm notebook/heat_balance.py \
  -o dist/wasm --mode run -f
# marimo can ship its own assistant prompt files; never publish them.
rm -f dist/wasm/CLAUDE.md dist/wasm/AGENTS.md
tar -czf dist/heat-balance-wasm.tar.gz -C dist/wasm .
echo "built dist/heat-balance-wasm.tar.gz"
