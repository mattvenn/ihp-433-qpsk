#!/usr/bin/env python3
"""Ring VCO + coarse DAC, wired together (vg, vss): the cells of layout/gen/ring_vco.py and coarse_dac.py.
Written by Claude (Anthropic's AI model), first cut 2026-12-29.

    tools/osic-mac klayout -b -r layout/gen/ring_dac.py [-rd out=layout/ring_dac.gds]

The ring sits on top of the DAC, mirrored in x so that its core (and its vg bus) is over the DAC's vg spine at the
right edge: vg runs straight up on a 3 um Metal3 strap into the ring's vg bus (about 6 um). The DAC's vss spine
(Metal2) continues up into the ring's vss rail. The tap and its outputs lie to the left over the DAC's top rows,
away from vbf / vbbf (bottom left). ck is brought to the top edge on Metal4 next to ck4.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import rdlib  # noqa: E402
from rdlib import M2, M3, M4  # noqa: E402
import ring_vco  # noqa: E402
import coarse_dac  # noqa: E402

G = globals()
NAME = G.get("name", "ring_dac")
OUT = G.get("out", f"layout/{NAME}.gds")


def build(ly):
    dac = coarse_dac.build(ly, "coarse_dac")
    ring, xr_ring = ring_vco.build(ly, "ring_vco", tp="tap_")   # the DAC has its own g1
    top = rdlib.Cell(ly, NAME)
    box = top.box
    d = dac.info
    ox = d["XEDGE"] - 200                          # mirrored: ring x' = ox - x; its left edge (x = -200) on the edge
    oy = d["ytop"] - ring.c.bbox().bottom + 2500   # ring's lowest shape (the VSS tap's pSD) 2.5 um over the DAC
    top.inst(dac)
    top.inst(ring, ox, oy, rot=2, mirror=True)     # (x, y) -> (ox - x, oy + y)
    # vg: 3 um Metal3 strap from the DAC's vg spine into the ring's vg bus (Metal2, y -700..-300)
    xv = d["XVG"]
    box(M3, xv - 1150, d["ytop"] - 600, xv + 1850, oy - 300)
    top.via(M2, M3, xv - 1150, oy - 700, xv + 1850, oy - 300)
    # vss: the DAC's vss spine (Metal2) up into the ring's vss rail (y -1530..-1270)
    box(M2, d["XVS"], d["ytop"] - 600, d["XVS"] + 2000, oy - 1270)
    # ck: from the ring's ck pin (Metal2, ring x xr-500..xr at YC) to the top edge on Metal4
    xc = ox - xr_ring
    yc = oy + ring_vco.YC
    ytop = oy + ring_vco.yt + 600 + 310
    box(M2, xc - 700, yc - 350, xc + 500, yc + 350)
    top.via(M2, M4, xc - 700, yc - 350, xc, yc + 350)
    box(M4, xc - 700, yc - 350, xc, ytop)
    top.pin(M4, "ck", xc - 700, ytop - 600, xc, ytop)
    # resistor bodies / joints for the extraction (ring: mirrored)
    # mirrored body: its lower-left corner moves to the other side (horizontal: length l; vertical: width 0.5 um)
    top.bodies = list(dac.bodies) + [dict(b, x=ox - b["x"] - (500 if b.get("vertical") else b["l"]), y=oy + b["y"])
                                      for b in ring.bodies]
    top.joint_labels = list(dac.joint_labels) + [(lay, n, ox - x, oy + y) for lay, n, x, y in ring.joint_labels]
    return top


if __name__ == "__main__":
    ly = rdlib.new_layout()
    c = build(ly)
    rdlib.write(c, OUT)
    rdlib.write_bodies(c, NAME)
