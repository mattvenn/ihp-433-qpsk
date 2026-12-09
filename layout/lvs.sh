#!/bin/bash
# KLayout LVS (IHP SG13G2 deck) of a GDS against a reference netlist. Run from the repo root, inside the tools image:
#   tools/osic-mac layout/lvs.sh [gds=layout/ring5.gds] [ref=layout/ref/ring5.spice] [topcell=ring5] [run_dir=build/lvs_<topcell>]
# Prints the outcome (the IHP deck's summary); the full log is <run_dir>.out, the database <run_dir>/<topcell>.lvsdb.
# The reference must use M device lines (the deck's reader maps only M lines onto its MOS classes).
set -u
GDS=${1:-layout/ring5.gds}; REF=${2:-layout/ref/ring5.spice}; TOP=${3:-ring5}; DIR=${4:-build/lvs_$TOP}
rm -rf "$DIR"; mkdir -p "$DIR"
python3 $PDK_ROOT/ihp-sg13g2/libs.tech/klayout/tech/lvs/run_lvs.py --layout="$GDS" --netlist="$REF" \
    --topcell="$TOP" --run_dir="$DIR" > "$DIR.out" 2>&1
grep -E "Outcome" "$DIR.out" | sed 's/.*| Outcome *| //'
