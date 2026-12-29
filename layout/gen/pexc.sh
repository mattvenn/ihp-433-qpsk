#!/bin/bash
# magic C-only extraction (coupling + to substrate, cthresh 0) of a divider block into a drop-in netlist:
#   tools/osic-mac bash layout/gen/pexc.sh <gds> <top> <ref.spice> <out.spice>
# The C-only half of layout/pex.sh (same magic script), then layout/pexfix.py (ports in the reference's order,
# substrate = VSS). Work dir build/divider/pex_<top>/; grep its magic.log for "shorted".
set -eu
GDS=$(realpath $1); TOP=$2; REF=$(realpath $3); OUTF=$4; mkdir -p "$(dirname $OUTF)"; OUTF=$(realpath "$OUTF")
REPO=$(pwd); RCF=$PDK_ROOT/$PDK/libs.tech/magic/ihp-sg13g2.magicrc
W=$REPO/build/divider/pex_$TOP; rm -rf "$W"; mkdir -p "$W"; cd "$W"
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
magic -dnull -noconsole -rcfile $RCF pex.tcl > magic.log 2>&1
[ -s ${TOP}_raw.spice ] || { echo "magic: no netlist, see $W/magic.log"; exit 1; }
cd "$REPO"
grep -i "shorted" $W/magic.log | head -5 || true
MV=$(magic -dnull -noconsole --version 2>/dev/null | head -1)
python3 layout/pexfix.py $W/${TOP}_raw.spice "$REF" "$OUTF" \
  "magic $MV (ihp-sg13g2 tech) C-only extraction (coupling + substrate, cthresh 0) of $(basename $GDS); ports in $(basename $REF) order, substrate = VSS"
grep -q " rhigh " "$OUTF" && python3 layout/gen/rbody.py "$OUTF" $W/$TOP.ext || true
