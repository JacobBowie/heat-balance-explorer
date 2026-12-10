#!/usr/bin/env bash
# Build the browser (WASM) bundle and the release tarball the site pulls.
# Output: dist/heat-balance-wasm.tar.gz with index.html + assets/ at its root.
# Follows the marimo WASM deploy SOP: pinned marimo, PEP 723 block stripped from
# the export input (otherwise export can stop at a sandbox prompt), assistant
# scaffold files removed from the bundle.
set -euo pipefail
cd "$(dirname "$0")/.."
MARIMO="marimo==0.26.1"   # keep in step with notebook/heat_balance.py
rm -rf dist/wasm dist/src && mkdir -p dist/src
uv run --no-project python - <<'PY'
import re, pathlib
src = pathlib.Path("notebook/heat_balance.py").read_text()
out = re.sub(r"\A# /// script\n(?:#.*\n)*?# ///\n", "", src)
assert out != src, "PEP 723 block not found"
pathlib.Path("dist/src/heat_balance.py").write_text(out)
PY
cp notebook/heat_balance.css dist/src/
uv run --no-project --with "$MARIMO" --with "altair>=5" marimo export html-wasm \
  dist/src/heat_balance.py -o dist/wasm --mode run -f
cp notebook/heat_balance.css dist/wasm/
# The WASM export ignores App(css_file=...), so link the stylesheet in <head>;
# marimo copies page stylesheets into each output's shadow root.
uv run --no-project python - <<'PY2'
import pathlib
p = pathlib.Path("dist/wasm/index.html"); s = p.read_text()
tag = '<link rel="stylesheet" href="./heat_balance.css">'
assert s.count("</head>") == 1
p.write_text(s.replace("</head>", tag + "</head>"))
PY2
rm -f dist/wasm/CLAUDE.md dist/wasm/AGENTS.md
tar -czf dist/heat-balance-wasm.tar.gz -C dist/wasm .
echo "built dist/heat-balance-wasm.tar.gz"
