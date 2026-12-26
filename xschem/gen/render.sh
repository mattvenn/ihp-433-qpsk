#!/bin/bash
# Render all schematics to SVG in the tools image, then to PNG on the Mac (rsvg-convert). From the repo root:
#   xschem/gen/render.sh
set -e
cd "$(dirname "$0")/../.."
tools/osic-mac python3 xschem/gen/render.py "$@" || true
for f in docs/img/xschem/*.svg; do rsvg-convert -b white "$f" -o "${f%.svg}.png"; done
