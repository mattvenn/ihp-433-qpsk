#!/bin/bash
# DRC (IHP KLayout deck, no density, --mp=2) and LVS (IHP KLayout deck) of one divider block. From the repo root:
#   tools/osic-mac bash layout/gen/divcheck.sh <gds> <topcell> <ref.spice> [drc|lvs|both]
# Results in build/divider/drc_<top>/ and build/divider/lvs_<top>/ (+ .out logs).
set -u
GDS=$1; TOP=$2; REF=$3; WHAT=${4:-both}
B=build/divider
if [ "$WHAT" != lvs ]; then
  D=$B/drc_$TOP; rm -rf "$D"; mkdir -p "$D"
  python3 $PDK_ROOT/ihp-sg13g2/libs.tech/klayout/tech/drc/run_drc.py --path="$GDS" --topcell="$TOP" \
      --run_dir="$D" --no_density --mp=2 > "$D.out" 2>&1
  grep -E "DRC Check (Passed|Failed)|violations|Total DRC Run time" "$D.out" | sed 's/.*| INFO *| //'
  python3 - "$D" <<'EOF'
import sys, glob, xml.etree.ElementTree as ET
for f in glob.glob(sys.argv[1] + "/*.lyrdb"):
    r = ET.parse(f).getroot(); cnt = {}
    for it in r.iter("item"):
        c = it.find("category").text.strip("'"); cnt[c] = cnt.get(c, 0) + 1
    for c, n in sorted(cnt.items()): print(f"  {c}: {n}")
EOF
fi
if [ "$WHAT" != drc ]; then
  L=$B/lvs_$TOP; rm -rf "$L"; mkdir -p "$L"
  python3 $PDK_ROOT/ihp-sg13g2/libs.tech/klayout/tech/lvs/run_lvs.py --layout="$GDS" --netlist="$REF" \
      --topcell="$TOP" --run_dir="$L" > "$L.out" 2>&1
  grep -E "Outcome|ERROR|rror" "$L.out" | sed 's/.*| Outcome *| //' | head -5
fi
