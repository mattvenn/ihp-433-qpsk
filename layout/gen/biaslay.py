"""Layout helpers for the bias reference B and fine-leg generators (bias_b.py, fine_leg.py), KLayout Python with the
IHP SG13G2 PDK PyCells (first cut by Claude, Anthropic's AI model, 2026-12-29).

Routing scheme (the same in both blocks):
  * Every device row is a "band": activ W tall, gate contacts above and/or below it (M1 pad on poly, two via1 to a
    horizontal Metal2 gate bus), a substrate / well tap rail (Metal1) on top.
  * Every source / drain strip lands on a horizontal Metal3 track over the activ through a two-cut via1 + via2
    stack (one track per net per row, up to 4 tracks on a 2 um finger).
  * Tracks and gate buses run sideways to vertical Metal4 columns, one per net: signal columns in a channel at the
    left (or right) edge, the supplies as wide Metal4 straps at the right. Metal3 only runs horizontally and Metal4
    only vertically, so the channel never shorts.
  * Two cuts on every via (Matt's rule: start every layout at a two-cut minimum).
Coordinates in nm (dbu 1 nm), snapped to the 5 nm grid.
"""
import os
import re
import sys

import pya

base = os.path.join(os.environ["PDK_ROOT"], "ihp-sg13g2/libs.tech/klayout")
sys.path += [base + "/python", base + "/python/pycell4klayout-api/source/python"]
import sg13g2_pycell_lib  # noqa: E402,F401  (registers the SG13_dev library)

ACT, POLY, CONT, PSD, NW = (1, 0), (5, 0), (6, 0), (14, 0), (31, 0)
M1, V1, M2, V2, M3, V3, M4 = (8, 0), (19, 0), (10, 0), (29, 0), (30, 0), (49, 0), (50, 0)
PIN = {M1: (8, 2), M2: (10, 2), M3: (30, 2), M4: (50, 2)}
TXT = {M1: (8, 25), M2: (10, 25), M3: (30, 25), M4: (50, 25)}
METAL = {1: M1, 2: M2, 3: M3, 4: M4}
VIA = {1: V1, 2: V2, 3: V3}

CUT, CSP = 190, 220          # via1..3 size and space
PADW, PADH = 700, 300        # landing pad for two cuts side by side
TRK = 300                    # Metal3 track height
COLW = 800                   # Metal4 signal column width


def g5(v):
    return int(round(v / 5.0)) * 5


class Lay:
    def __init__(self, name):
        self.ly = pya.Layout()
        self.ly.technology_name = "sg13g2"
        self.ly.dbu = 0.001
        self.top = self.ly.create_cell(name)
        self.name = name
        self.lid = {}
        self.tracks = {}      # (net, y) -> [xmin, xmax]
        self.buses = {}       # (net, y, layer) -> [xmin, xmax]  (Metal2 gate buses, Metal1 rails)
        self.col = {}         # net -> (xc, width)
        self.colpts = {}      # net -> list of y where something lands on the column
        self.ndev = 0

    def L(self, layer):
        if layer not in self.lid:
            self.lid[layer] = self.ly.layer(*layer)
        return self.lid[layer]

    def box(self, layer, x1, y1, x2, y2):
        self.top.shapes(self.L(layer)).insert(pya.Box(g5(min(x1, x2)), g5(min(y1, y2)), g5(max(x1, x2)), g5(max(y1, y2))))

    def label(self, layer, name, x1, y1, x2, y2):
        self.box(PIN[layer], x1, y1, x2, y2)
        self.top.shapes(self.L(TXT[layer])).insert(pya.Text(name, pya.Trans(g5((x1 + x2) / 2), g5((y1 + y2) / 2))))

    def text(self, layer, name, x, y):
        self.top.shapes(self.L(TXT[layer])).insert(pya.Text(name, pya.Trans(g5(x), g5(y))))

    def cuts(self, layer, cx, cy, n=2, horiz=True, size=CUT, space=CSP):
        span = n * size + (n - 1) * space
        for i in range(n):
            o = -span / 2 + i * (size + space)
            if horiz:
                self.box(layer, cx + o, cy - size / 2, cx + o + size, cy + size / 2)
            else:
                self.box(layer, cx - size / 2, cy + o, cx + size / 2, cy + o + size)

    def stack(self, cx, cy, m_from, m_to, pads=True):
        """Two-cut vias from metal m_from to m_to at (cx, cy), with PADW x PADH pads on the metals in between
        (and on the end metals when pads=True)."""
        for m in range(m_from, m_to + 1):
            if pads or m_from < m < m_to:
                self.box(METAL[m], cx - PADW / 2, cy - PADH / 2, cx + PADW / 2, cy + PADH / 2)
        for m in range(m_from, m_to):
            self.cuts(VIA[m], cx, cy)

    def fet(self, kind, w, l, ng, x, y, mirror=False):
        """PDK PyCell at (x, y) (activ lower-left; mirror=True: mirrored in x about x). w = total width (um)."""
        c = self.ly.create_cell(kind, "SG13_dev", {"w": f"{w:g}u", "l": f"{l:g}u", "ng": str(ng)})
        t = pya.Trans(pya.Trans.M90, g5(x), g5(y)) if mirror else pya.Trans(g5(x), g5(y))
        self.top.insert(pya.CellInstArray(c.cell_index(), t))
        self.ndev += ng

    def rppd(self, w, l, x, y):
        c = self.ly.create_cell("rppd", "SG13_dev", {"w": f"{w:g}u", "l": f"{l:g}u", "b": "0"})
        self.top.insert(pya.CellInstArray(c.cell_index(), pya.Trans(g5(x), g5(y))))

    # ------------------------------------------------------------ nets
    def land(self, net, x, y):
        """Metal1 -> Metal3 landing at (x, y) onto net's Metal3 track at height y."""
        self.stack(x, y, 1, 3)
        self.track(net, x, y)

    def track(self, net, x, y):
        k = (net, g5(y))
        a = self.tracks.setdefault(k, [x, x])
        a[0], a[1] = min(a[0], x), max(a[1], x)

    def bus(self, net, layer, x, y):
        k = (net, g5(y), layer)
        a = self.buses.setdefault(k, [x, x])
        a[0], a[1] = min(a[0], x), max(a[1], x)

    def finish_routes(self, bus_h=None, local=()):
        """Draw every Metal3 track and Metal2 / Metal1 bus out to its net's column (via3 there), and the columns.
        Nets in `local` have no column: their tracks only span their own landings."""
        bus_h = bus_h or {}
        for (net, y), (x1, x2) in self.tracks.items():
            if net in self.col:
                xc, cw = self.col[net]
                lo, hi = min(x1 - PADW / 2, xc - cw / 2), max(x2 + PADW / 2, xc + cw / 2)
                self.box(M3, lo, y - TRK / 2, hi, y + TRK / 2)
                self.cuts(V3, xc, y)
                self.colpts.setdefault(net, []).append(y)
            else:
                assert net in local, f"net {net} has no column"
                self.box(M3, x1 - PADW / 2, y - TRK / 2, x2 + PADW / 2, y + TRK / 2)
        for (net, y, layer), (x1, x2) in self.buses.items():
            xc, cw = self.col[net]
            h = bus_h.get(layer, PADH)
            lo, hi = min(x1 - PADW / 2, xc - PADW / 2), max(x2 + PADW / 2, xc + PADW / 2)
            self.box(layer, lo, y - h / 2, hi, y + h / 2)
            m = {M1: 1, M2: 2}[layer]
            self.stack(xc, y, m, 4, pads=False)
            self.box(M3, xc - PADW / 2, y - PADH / 2, xc + PADW / 2, y + PADH / 2)
            if m == 1:
                self.box(M2, xc - PADW / 2, y - PADH / 2, xc + PADW / 2, y + PADH / 2)
            self.colpts.setdefault(net, []).append(y)
        self.check_overlaps()
        self.cols_drawn = {}
        for net, (xc, cw) in self.col.items():
            ys = self.colpts.get(net, [])
            if not ys:
                continue
            y1, y2 = min(ys) - PADH, max(ys) + PADH
            self.cols_drawn[net] = (xc - cw / 2, y1, xc + cw / 2, y2)
            self.box(M4, xc - cw / 2, y1, xc + cw / 2, y2)

    def check_overlaps(self):
        """Two different nets on one Metal3 track height (or one bus height) must not overlap in x."""
        segs = {}
        for (net, y), (x1, x2) in self.tracks.items():
            if net in self.col:
                xc, cw = self.col[net]
                x1, x2 = min(x1, xc), max(x2, xc)
            segs.setdefault((M3, y), []).append((x1 - PADW / 2, x2 + PADW / 2, net))
        for (net, y, layer), (x1, x2) in self.buses.items():
            xc, cw = self.col[net]
            segs.setdefault((layer, y), []).append((min(x1, xc) - PADW / 2, max(x2, xc) + PADW / 2, net))
        for k, v in segs.items():
            v.sort()
            for a, b in zip(v, v[1:]):
                assert a[1] + 210 <= b[0], f"overlap on {k}: {a} {b}"

    def write(self, out):
        self.top.flatten(-1, True)
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        self.ly.write(out)
        bb = self.top.dbbox()
        return bb


# ---------------------------------------------------------------- device bands
def track_ys(w):
    """Centres of the Metal3 tracks over a w (nm) tall activ: up to 4 on 2 um."""
    n = max(1, int((w + 200 + 210) // (TRK + 210)))
    pitch = TRK + 210
    span = (n - 1) * pitch
    y0 = w / 2 - span / 2
    return [y0 + i * pitch for i in range(n)]


class Band:
    """One row of MOS devices sharing a tap rail (on top), gate buses above / below, Metal3 tracks over the activ.

    segments: list of dicts, placed left to right with `gap` between activ boxes:
        kind 'nmos' / 'pmos', l (um), ng, diff [ng+1 nets], gates [ng entries: (net, 'T'|'B') or ('rail', 'T')]
        optional 'gap' before this segment (nm)
    tracks: list of nets, bottom to top, one Metal3 track each (len <= len(track_ys(W)))
    """

    def __init__(self, lay, x0, y0, segments, tracks, w=2.0, gap=600, tap='n', rail_net='vdd', rail_x2=None,
                 out=False):
        """out=True (matched rows, Matt 2026-12-29): no metal above Metal1 over the gates. Every strip runs up on
        Metal1 past the top gate pads into a channel of Metal3 tracks above the row, under the tap rail."""
        self.lay, self.x0, self.y0 = lay, x0, y0
        W = int(round(w * 1000))
        self.W = W
        self.out = out
        if out:
            self.ty = {net: y0 + W + 1000 + i * 510 for i, net in enumerate(tracks)}
            self.ry1 = y0 + W + 1000 + (len(tracks) - 1) * 510 + 150 + 270
        else:
            ys = track_ys(W)
            assert len(tracks) <= len(ys), (tracks, ys)
            off = (len(ys) - len(tracks)) // 2
            self.ty = {net: y0 + ys[off + i] for i, net in enumerate(tracks)}
            self.ry1 = y0 + W + 900
        x = x0
        self.strips = []      # (x centre, net)
        self.xmin, self.xmax = x0, None
        for k, s in enumerate(segments):
            if k:
                x += s.get("gap", gap)
            L = int(round(s["l"] * 1000))
            pitch = L + 380
            ng = s["ng"]
            lay.fet(s["kind"], w * ng, s["l"], ng, x, y0)
            assert len(s["diff"]) == ng + 1 and len(s["gates"]) == ng
            for j, net in enumerate(s["diff"]):
                cx = x + 150 + j * pitch
                self.strips.append((cx, net))
            for j, (net, side) in enumerate(s["gates"]):
                gx1 = x + 340 + j * pitch
                self.gate(gx1, gx1 + L, net, side, rail_net)
            x += ng * pitch + 300
        self.xmax = x
        # strip landings (merge neighbouring same-net strips on the same track)
        for i, (cx, net) in enumerate(self.strips):
            if net is None:
                continue
            y = self.ty[net]
            if out:
                lay.box(M1, cx - 80, y0, cx + 80, y)               # Metal1 strap up to the track channel
            else:
                lay.box(M1, cx - 80, y0, cx + 80, y0 + W)          # pcell strip already there; harmless
            lay.land(net, cx, y)
        # tap rail on top
        ry1 = self.ry1
        ry2 = ry1 + 500
        self.rail_y = (ry1 + ry2) / 2
        tx1, tx2 = x0 - 200, self.xmax + 200
        lay.box(ACT, tx1, ry1 + 50, tx2, ry2 - 50)
        if tap == "p":
            lay.box(PSD, tx1 - 180, ry1 - 130, tx2 + 180, ry2 + 130)
        lay.cuts(CONT, (tx1 + tx2) / 2, self.rail_y, n=max(1, int((tx2 - tx1 - 140 + 180) // 340)), size=160, space=180)
        lay.box(M1, tx1, ry1, tx2, ry2)
        lay.bus(rail_net, M1, tx1 + 250, self.rail_y)
        lay.bus(rail_net, M1, tx2 - 250, self.rail_y)
        self.top = ry2
        self.bottom = y0 - 630

    def gate(self, x1, x2, net, side, rail_net):
        lay, W, y0 = self.lay, self.W, self.y0
        L = x2 - x1
        xc = (x1 + x2) / 2
        pw = max(L, 700) if L < 700 else L               # poly head width
        if side == "T":
            lay.box(POLY, x1, y0 + W, x2, y0 + W + 300)
            lay.box(POLY, xc - pw / 2, y0 + W + 300, xc + pw / 2, y0 + W + 700)
            yc = y0 + W + 480
        else:
            lay.box(POLY, x1, y0 - 300, x2, y0)
            lay.box(POLY, xc - pw / 2, y0 - 700, xc + pw / 2, y0 - 300)
            yc = y0 - 480
        lay.cuts(CONT, xc, yc, n=2, size=160, space=180)
        lay.box(M1, xc - PADW / 2, yc - 150, xc + PADW / 2, yc + 150)
        if net == "rail":
            assert side == "T"
            lay.box(M1, xc - 150, yc, xc + 150, self.ry1 + 100)
        else:
            lay.cuts(V1, xc, yc)
            lay.bus(net, M2, xc, yc)


# ---------------------------------------------------------------- LVS reference from the xschem netlist
def ref_from_xschem(xs_path, cell, out, note):
    """xschem netlist (build/xschem/<sheet>.spice) -> KLayout LVS reference: subckt renamed to the GDS cell,
    MOS X lines -> M lines, rppd X lines -> R lines (the IHP reader maps only M / R lines onto its classes)."""
    lines = open(xs_path).read().splitlines()
    ports = None
    body, dropped = [], []
    for ln in lines:
        m = re.match(r"\*\*\.subckt (\S+) (.*)", ln)
        if m:
            ports = m.group(2).split()
            continue
        if not ln or ln[0] in "*.":
            continue
        t = ln.split()
        pos = [x for x in t[1:] if "=" not in x]
        if len(set(pos[:-1])) == 1:
            # a dummy with every terminal on one net: KLayout's extraction drops it from the layout netlist,
            # so it is not compared (it is in the schematic and the layout all the same)
            dropped.append(t[0])
            continue
        if "sg13_lv_nmos" in t or "sg13_lv_pmos" in t:
            body.append("M" + ln[1:])
        elif "rppd" in t:
            body.append("R" + ln[1:])
        else:
            raise SystemExit(f"ref_from_xschem: unhandled line {ln}")
    txt = [f"* {cell}: LVS reference from {os.path.relpath(xs_path)} ({note})"]
    if dropped:
        txt.append(f"* not compared (every terminal on one net, dropped by the extraction): {' '.join(dropped)}")
    txt.append(f".subckt {cell} {' '.join(ports)}")
    txt += body + [".ends", ""]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w").write("\n".join(txt))
    return ports
