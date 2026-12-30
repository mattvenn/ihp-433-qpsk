#!/bin/bash
# Harden pll_digital as a macro with LibreLane (classic flow), IHP sg13g2 standard cells. Written by Claude (2026-12-30).
#   tools/osic-mac bash verilog/harden/run.sh [librelane options, e.g. -c KEY=VALUE]   (run directory build/harden/runs/<TAG>, default "main")
# The sg13g2 and sg13cmos5l standard-cell liberty and LEF files in the image are identical apart from the names, so
# the cells, timing and power are the same as on CMOS5L; routing stops at Metal4 (TopMetal1 is Tiny Tapeout's grid).
cd "$(dirname "$0")/../.."
TAG=${TAG:-main}
mkdir -p build/harden
exec librelane --manual-pdk --pdk-root "$PDK_ROOT" --pdk ihp-sg13g2 --design-dir build/harden \
  --run-tag "$TAG" --overwrite --hide-progress-bar "$@" verilog/harden/config.json
