#!/bin/bash
# KLayout DRC (IHP SG13G2 deck, no density) of a GDS. Run from the repo root, inside the tools image:
#   tools/osic-mac layout/drc.sh [gds=layout/ring5.gds] [topcell=ring5] [run_dir=build/drc_<topcell>]
# Prints the deck's pass/fail line; the markers are in <run_dir>/*.lyrdb.
set -u
GDS=${1:-layout/ring5.gds}; TOP=${2:-ring5}; DIR=${3:-build/drc_$TOP}
rm -rf "$DIR"; mkdir -p "$DIR"
python3 $PDK_ROOT/ihp-sg13g2/libs.tech/klayout/tech/drc/run_drc.py --path="$GDS" --topcell="$TOP" \
    --run_dir="$DIR" --no_density --mp=${MP:-2} > "$DIR.out" 2>&1
grep -E "DRC Check (Passed|Failed)|violations|Total DRC Run time" "$DIR.out" | sed 's/.*| INFO *| //'
