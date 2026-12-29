"""Small helper for placing and wiring IHP SG13G2 standard cells in rows with a KLayout Python generator
(Claude, 2026-12-29; used by layout/gen/quad_div4.py and layout/gen/ref_buf.py).

- The PDK's standard-cell GDS is read into the layout; cells are placed on a 0.48 um site grid in rows 3.78 um high,
  odd rows flipped (MX) so that neighbouring rows share a rail. The cells carry their own substrate and n-well taps
  under the rails (no separate tap cells in sg13g2_stdcell).
- Wires are boxes tagged with a net name, so supply via stacks can keep clear of signal Metal2.
- write_ref(): the LVS reference from the block's xschem netlist, standard cells expanded to M device lines (the
  IHP KLayout LVS reader maps only M lines onto its MOS classes).
All coordinates in nm (dbu 1 nm).
"""
import os
import re

import pya

H = 3780            # row height
SITE = 480
STD = os.path.join(os.environ.get("PDK_ROOT", "/foss/pdks"), "ihp-sg13g2/libs.ref/sg13g2_stdcell")
M = {1: (8, 0), 2: (10, 0), 3: (30, 0), 4: (50, 0)}
V = {1: (19, 0), 2: (29, 0), 3: (49, 0)}          # V[k] joins M[k] and M[k+1]
PIN = {1: (8, 2), 2: (10, 2), 3: (30, 2), 4: (50, 2)}
TXT = {1: (8, 25), 2: (10, 25), 3: (30, 25), 4: (50, 25)}
CUT, CSP, ENC = 190, 220, 50                       # via size, space, metal enclosure used here (rules 0.01 / 0.005)
FILLS = [("sg13g2_fill_8", 3840), ("sg13g2_fill_4", 1920), ("sg13g2_fill_2", 960), ("sg13g2_fill_1", 480)]


class Inst:
    def __init__(self, blk, cname, x, row, name):
        self.blk, self.cname, self.x, self.row, self.name = blk, cname, x, row, name
        self.cell = blk.ly.cell(cname)
        self.w = self.cell.bbox_per_layer(blk.ly.layer(189, 4)).width()
        if row % 2 == 0:
            self.t = pya.Trans(x, row * H)
        else:
            self.t = pya.Trans(pya.Trans.M0, x, (row + 1) * H)
        blk.top.insert(pya.CellInstArray(self.cell.cell_index(), self.t))

    def p(self, x, y):
        """Local (R0) cell point -> block point."""
        q = self.t * pya.Point(x, y)
        return q.x, q.y

    def y(self, y):
        return self.p(0, y)[1]


class Block:
    def __init__(self, name):
        self.ly = pya.Layout()
        self.ly.dbu = 0.001
        self.ly.read(os.path.join(STD, "gds/sg13g2_stdcell.gds"))
        self.ly.technology_name = "sg13g2"
        self.top = self.ly.create_cell(name)
        self.name = name
        self.wires = []        # (metal level, Box, net)
        self.insts = []

    # ---------------------------------------------------------------- shapes
    def box(self, layer, x1, y1, x2, y2):
        b = pya.Box(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
        self.top.shapes(self.ly.layer(*layer)).insert(b)
        return b

    def wire(self, lvl, x1, y1, x2, y2, net):
        b = self.box(M[lvl], x1, y1, x2, y2)
        self.wires.append((lvl, b, net))
        return b

    def pin(self, lvl, name, x1, y1, x2, y2):
        self.wire(lvl, x1, y1, x2, y2, name)
        self.box(PIN[lvl], x1, y1, x2, y2)
        self.top.shapes(self.ly.layer(*TXT[lvl])).insert(pya.Text(name, pya.Trans((x1 + x2) // 2, (y1 + y2) // 2)))

    def label(self, lvl, name, x, y):
        """Net name only (text, no pin shape): names the net for LVS and extraction without making a port."""
        self.top.shapes(self.ly.layer(*TXT[lvl])).insert(pya.Text(name, pya.Trans(x, y)))

    def cuts(self, k, xc, yc, nx=1, ny=1):
        """nx x ny via-k cuts centred at (xc, yc); returns the cut-array box."""
        sx, sy = nx * CUT + (nx - 1) * CSP, ny * CUT + (ny - 1) * CSP
        x0, y0 = xc - sx // 2, yc - sy // 2
        for i in range(nx):
            for j in range(ny):
                self.box(V[k], x0 + i * (CUT + CSP), y0 + j * (CUT + CSP), x0 + i * (CUT + CSP) + CUT,
                         y0 + j * (CUT + CSP) + CUT)
        return pya.Box(x0, y0, x0 + sx, y0 + sy)

    def via(self, xc, yc, lo, hi, net, nx=1, ny=1, pads=True, m1pad=False):  # m1pad: also pad the lowest level (any lo)
        """Via stack from metal lo to metal hi with nx x ny cuts per level; metal pads (enclosure 0.05) on every
        level above lo (and on lo if m1pad), each at least 0.5 um long so the minimum area holds."""
        for k in range(lo, hi):
            b = self.cuts(k, xc, yc, nx, ny)
        for lvl in range(lo if m1pad else lo + 1, hi + 1):
            if not pads:
                break
            x1, y1, x2, y2 = b.left - ENC, b.bottom - ENC, b.right + ENC, b.top + ENC
            if (x2 - x1) * (y2 - y1) < 150000:          # stretch to 0.5 um along the longer side
                if x2 - x1 >= y2 - y1:
                    d = (500 - (x2 - x1)) // 2
                    x1, x2 = x1 - max(d, 0), x2 + max(d, 0)
                else:
                    d = (500 - (y2 - y1)) // 2
                    y1, y2 = y1 - max(d, 0), y2 + max(d, 0)
            self.wire(lvl, x1, y1, x2, y2, net)

    # ---------------------------------------------------------------- cells
    def place(self, cname, x, row, name):
        assert x % SITE == 0, (cname, x)
        i = Inst(self, cname, x, row, name)
        self.insts.append(i)
        return i

    def fill(self, x1, x2, row):
        x = x1
        while x < x2:
            for c, w in FILLS:
                if x + w <= x2:
                    self.place(c, x, row, f"fill_{row}_{x}")
                    x += w
                    break
            else:
                raise ValueError("fill gap not a multiple of the site")

    # ---------------------------------------------------------------- supplies
    def strap(self, lvl, y, x1, x2, net, half=200):
        self.wire(lvl, x1, y - half, x2, y + half, net)

    def rail_stacks(self, y, x1, x2, net, step=2400, keep=250):
        """Via1 + via2 (2 cuts each) from a Metal1 rail at y to a Metal3 strap, every `step`, skipping places
        where the Metal2 pad would come within `keep` of any Metal2 already drawn (signal or supply)."""
        n = 0
        x = x1
        while x <= x2:
            pad = pya.Box(x - 350 - keep, y - 145 - keep, x + 350 + keep, y + 145 + keep)
            if not any(lv == 2 and b.overlaps(pad) for lv, b, nt in self.wires):
                self.via(x, y, 1, 3, net, nx=2)
                n += 1
            x += step
        return n

    # ---------------------------------------------------------------- output
    def write(self, out):
        for c in list(self.ly.top_cells()):
            if c.cell_index() != self.top.cell_index():
                self.ly.delete_cell_rec(c.cell_index())
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        self.ly.write(out)
        bb = self.top.bbox()
        print(f"{out}: {self.name}, {bb.width() / 1000:.2f} x {bb.height() / 1000:.2f} um "
              f"= {bb.width() * bb.height() / 1e6:.0f} um2, {len(self.insts)} cells")
        return bb


def write_ref(xschem_spice, out, name):
    """LVS reference from the xschem netlist of the block's sheet (the **.subckt line uncommented), with every
    sg13g2 standard cell it uses defined from the PDK's spice library, X device lines turned into M lines."""
    txt = open(xschem_spice).read()
    body, used = [], set()
    for ln in txt.splitlines():
        if ln.startswith("**.subckt"):
            body.append(ln[2:])
        elif ln.startswith("**.ends"):
            body.append(".ends")
        elif ln and ln[0] in "xX":
            body.append(ln)
            used.add(ln.split()[-1])
    lib = open(os.path.join(STD, "spice/sg13g2_stdcell.spice")).read()
    subs = []
    for c in sorted(used):
        m = re.search(rf"^\.subckt {c} .*?^\.ends", lib, re.M | re.S | re.I)
        s = re.sub(r"^X(\w+ \S+ \S+ \S+ \S+ sg13_lv_)", r"M\1", m.group(0), flags=re.M)
        subs.append(s)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    open(out, "w").write(f"* {name}: LVS reference from {os.path.relpath(xschem_spice)} (xschem netlist of the sheet),\n"
                         f"* standard cells from the PDK spice library with M device lines (layout/gen/stdcell_rows.py)\n"
                         + "\n".join(subs) + "\n\n" + "\n".join(body) + "\n.end\n")
    print("wrote", out)
