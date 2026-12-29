#!/bin/bash
# C-only magic extraction of the loop filter (coupling + to substrate, cthresh 0), the "c" half of layout/pex.sh,
# then layout/pexfix.py (ports in the reference's order, substrate = VSS). Claude, 2026-12-29. From the repo root:
#   tools/osic-mac layout/gen/loop_filter_pex.sh       # writes layout/pex/loop_filter.spice
set -eu
TOP=loop_filter; REPO=$(pwd); GDS=$REPO/layout/$TOP.gds
W=$REPO/build/$TOP/pex_c; rm -rf "$W"; mkdir -p "$W"; cd "$W"
cat > pex.tcl <<EOT
gds read $GDS
load $TOP
flatten ${TOP}_flat
load ${TOP}_flat
cellname delete $TOP
cellname rename ${TOP}_flat $TOP
select top cell
extract do local
extract all
ext2spice lvs
ext2spice cthresh 0
ext2spice -o ${TOP}_raw.spice
quit -noprompt
EOT
magic -dnull -noconsole -rcfile $PDK_ROOT/$PDK/libs.tech/magic/ihp-sg13g2.magicrc pex.tcl > magic.log 2>&1
[ -s ${TOP}_raw.spice ] || { echo "magic: no netlist, see $W/magic.log"; exit 1; }
cd "$REPO"
grep -i "short" $W/magic.log && echo "WARNING: shorted nets, see $W/magic.log" || echo "magic log: no 'shorted' warnings"
python3 layout/pexfix.py $W/${TOP}_raw.spice layout/ref/$TOP.spice layout/pex/$TOP.spice \
  "magic $(magic -dnull -noconsole --version 2>/dev/null | head -1) (ihp-sg13g2 tech) C-only extraction of $TOP.gds; ports in layout/ref/$TOP.spice order, substrate = vss"
# magic reports R1's poly body as its own node (C to substrate and coupling) but leaves it out of the rppd line:
# lump each body cap half onto each end of R1 (a pi model), so the body's C is not lost as a floating node.
python3 - layout/pex/$TOP.spice <<'PY'
import re, sys
p = sys.argv[1]; out = []
body = None
for ln in open(p):
    if ln.startswith('C') and '**FLOATING' in ln or (ln.startswith('C') and re.search(r'\ba_n\d+_n\d+#', ln)):
        t = ln.split(); a, b, v = t[1], t[2], t[3]
        node = a if a.startswith('a_') else b; other = b if node == a else a
        val = float(re.match(r'[\d.e+-]+', v).group()) * {'f': 1e-15, 'p': 1e-12}[v.rstrip()[-1]]
        k = len(out)
        for end in ('vctrl', 'vc1'):
            if end != other:
                out.append(f"C{t[0][1:]}_{end} {end} {other} {val / 2:.6g}  $ R1 body {node}, half\n")
        continue
    out.append(ln)
open(p, 'w').writelines(out)
print('R1 body caps lumped half / half onto vctrl and vc1')
PY
