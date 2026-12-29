"""Layout helpers for the ring VCO and the coarse DAC (ring_vco.py, coarse_dac.py, ring_dac.py).
Written by Claude (Anthropic's AI model) for the first-cut layout, 2026-12-29.

Units nm (dbu 1 nm). IHP SG13G2 / CMOS5L layers, Metal1-Metal4 only (TopMetal1 is Tiny Tapeout's power grid).
Every via is at least 2 cuts where the shape allows (Matt's 2-cut rule); the reused ring core keeps its single cuts.
"""
import os
import sys

import pya

base = os.path.join(os.environ["PDK_ROOT"], "ihp-sg13g2/libs.tech/klayout")
sys.path += [base + "/python", base + "/python/pycell4klayout-api/source/python"]
import sg13g2_pycell_lib  # noqa: E402,F401  (registers the SG13_dev library)

ACT, POLY, CONT, M1, V1, M2, V2, M3, V3, M4 = (1, 0), (5, 0), (6, 0), (8, 0), (19, 0), (10, 0), (29, 0), (30, 0), \
    (49, 0), (50, 0)
PSD, NW = (14, 0), (31, 0)
PIN = {M1: (8, 2), M2: (10, 2), M3: (30, 2), M4: (50, 2)}
TXT = {M1: (8, 25), M2: (10, 25), M3: (30, 25), M4: (50, 25)}
METALS = [M1, M2, M3, M4]
CUT = {(M1, M2): V1, (M2, M3): V2, (M3, M4): V3}
CS, CSP = 190, 220            # via cut size and space (Via1-3)
ENC = 50                      # metal enclosure of a via cut, all sides (rule: 5 / 50 nm end)
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class Cell:
    def __init__(self, ly, name):
        self.ly = ly
        self.c = ly.create_cell(name)
        self.name = name

    def box(self, layer, x1, y1, x2, y2):
        self.c.shapes(self.ly.layer(*layer)).insert(
            pya.Box(int(min(x1, x2)), int(min(y1, y2)), int(max(x1, x2)), int(max(y1, y2))))

    def label(self, layer, name, x, y):
        self.c.shapes(self.ly.layer(*TXT[layer])).insert(pya.Text(name, pya.Trans(int(x), int(y))))

    def pin(self, layer, name, x1, y1, x2, y2):
        """Pin: drawn metal + pin shape + label at its centre."""
        self.box(layer, x1, y1, x2, y2)
        self.box(PIN[layer], x1, y1, x2, y2)
        self.label(layer, name, (x1 + x2) // 2, (y1 + y2) // 2)

    def cuts(self, cut, x1, y1, x2, y2, size=CS, space=CSP):
        """Array of square cuts centred in the box (at least one)."""
        nx = max(1, (x2 - x1 + space) // (size + space))
        ny = max(1, (y2 - y1 + space) // (size + space))
        sx = x1 + (x2 - x1 - (nx * size + (nx - 1) * space)) // 2
        sy = y1 + (y2 - y1 - (ny * size + (ny - 1) * space)) // 2
        for i in range(nx):
            for j in range(ny):
                x, y = sx + i * (size + space), sy + j * (size + space)
                self.box(cut, x, y, x + size, y + size)
        return nx * ny

    def via(self, lo, hi, x1, y1, x2, y2):
        """Metal pads on every layer lo..hi over the box and cut arrays between them (box = metal extent)."""
        i, j = METALS.index(lo), METALS.index(hi)
        for k in range(i, j + 1):
            self.box(METALS[k], x1, y1, x2, y2)
        n = 99
        for k in range(i, j):
            n = min(n, self.cuts(CUT[(METALS[k], METALS[k + 1])], x1 + ENC, y1 + ENC, x2 - ENC, y2 - ENC))
        return n

    def inst(self, other, x=0, y=0, rot=0, mirror=False):
        self.c.insert(pya.CellInstArray(other.c.cell_index() if isinstance(other, Cell) else other.cell_index(),
                                        pya.Trans(rot, mirror, int(x), int(y))))

    def pcell(self, kind, params, x=0, y=0, rot=0, mirror=False):
        c = self.ly.create_cell(kind, "SG13_dev", params)
        self.c.insert(pya.CellInstArray(c.cell_index(), pya.Trans(rot, mirror, int(x), int(y))))
        return c


def new_layout():
    ly = pya.Layout()
    ly.technology_name = "sg13g2"
    ly.dbu = 0.001
    return ly


def write(cell, out):
    """Flatten (so magic sees one cell, as the skill's rule) and write <out> with only this top cell."""
    cell.c.flatten(-1, True)
    ly = cell.ly
    opt = pya.SaveLayoutOptions()
    opt.add_cell(cell.c.cell_index())
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    ly.write(out, opt)
    bb = cell.c.dbbox()
    print(f"{out}: cell {cell.name} {bb.width():.2f} x {bb.height():.2f} um = {bb.width() * bb.height():.0f} um^2 "
          f"(bbox {bb})")


def write_bodies(cell, top):
    """Sidecar for layout/gen/rd_pexbody.py: each resistor body's lower-left corner (nm) and its two end nets.
    Also writes build/ring_dac/<top>_pex.gds: the same layout with the resistor joints labelled (for magic only:
    KLayout LVS will not merge series resistors across a named net, so layout/<top>.gds has no joint labels)."""
    import json
    for layer, name, x, y in getattr(cell, "joint_labels", []):
        cell.label(layer, name, x, y)
    cell.ly.write(os.path.join(REPO, "build", "ring_dac", f"{top}_pex.gds"))
    p = os.path.join(REPO, "build", "ring_dac", f"{top}_bodies.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(getattr(cell, "bodies", []), open(p, "w"))
