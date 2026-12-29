#!/bin/bash
# Usage: tools/osic-mac layout/gen/bias_lvs.sh <gds> <ref> <topcell> <run_dir>  (bias_b, fine_leg; Claude 2026-12-29)
# layout/lvs.sh with --no_series_res (resistor segments compared one by one; the layout labels the joints)
GDS=$1; REF=$2; TOP=$3; DIR=$4
rm -rf "$DIR"; mkdir -p "$DIR"
python3 $PDK_ROOT/ihp-sg13g2/libs.tech/klayout/tech/lvs/run_lvs.py --layout="$GDS" --netlist="$REF" \
    --topcell="$TOP" --run_dir="$DIR" --no_series_res > "$DIR.out" 2>&1
grep -E "Outcome" "$DIR.out" | sed 's/.*| Outcome *| //'
