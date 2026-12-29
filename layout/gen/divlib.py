"""Layout helpers for the divider blocks (tspc23, clkbuf, std23, divider): drawn MOS chains in two rows with a
track router. Written by Claude (Anthropic's AI model) for the first-cut divider layout, 2026-12-29.

Units: nm (dbu 1 nm). IHP SG13G2 layers; Metal1-Metal4 only (TopMetal1 is Tiny Tapeout's power grid).

TwoRow cell, bottom to top:
  VSS rail   p+ tap (Activ + pSD) under a Metal1 rail with a Metal2 strap (pin vss)
  NROW zone  NMOS chains, top-aligned at yN1 (gates leave upwards); Metal1 strips span the zone; Metal2 tracks over it
  NGATE zone NMOS gate poly continues up to a poly pad + contact + Metal1 pad + Via1 on its net's Metal2 track
  PGATE zone PMOS gate poly comes down to its pad the same way
  PROW zone  PMOS chains in one n-well, bottom-aligned at yP0 (gates leave downwards); Metal2 tracks over them
  VDD rail   n+ tap in the n-well under a Metal1 rail with a Metal2 strap (pin vdd)
A chain is one diffusion: [strip net, gate net, strip net, ..., strip net], every finger the chain's width (2 um
fingers: the lv models' narrow-width behaviour, sim/bias/biaslib.py WF). Every strip is contacted. Supply strips
run straight into their rail on Metal1; every other net joins its zones' Metal2 tracks (left-edge assignment, one
net per track interval) through one Metal3 column per net (Via2 at each of its tracks).
Geometry copied from the PDK pcells (strip pitch 510, contact strip 70-230, gate 340-470 in each pitch).
"""
import os
import sys

import pya

ACT, POLY, CONT, M1, V1, M2, V2, M3, V3, M4 = (1, 0), (5, 0), (6, 0), (8, 0), (19, 0), (10, 0), (29, 0), (30, 0), (49, 0), (50, 0)
PSD, NW = (14, 0), (31, 0)
PIN = {M1: (8, 2), M2: (10, 2), M3: (30, 2), M4: (50, 2)}
TXT = {M1: (8, 25), M2: (10, 25), M3: (30, 25), M4: (50, 25)}
LBL = TXT

SP = 510           # strip pitch
TP = 420           # Metal2 / Metal3 track pitch (210 wide, 210 space)
TW = 210
SUP = ("vdd", "vss")


class Lay:
    def __init__(self, name, ly=None):
        if ly is None:
            ly = pya.Layout()
            ly.technology_name = "sg13g2"
            ly.dbu = 0.001
        self.ly = ly
        self.top = ly.create_cell(name)
        self.lid = {}

    def L(self, layer):
        if layer not in self.lid:
            self.lid[layer] = self.ly.layer(*layer)
        return self.lid[layer]

    def box(self, layer, x1, y1, x2, y2, cell=None):
        (cell or self.top).shapes(self.L(layer)).insert(
            pya.Box(int(min(x1, x2)), int(min(y1, y2)), int(max(x1, x2)), int(max(y1, y2))))

    def text(self, layer, name, x, y, cell=None):
        (cell or self.top).shapes(self.L(TXT[layer])).insert(pya.Text(name, pya.Trans(int(x), int(y))))

    def pin(self, layer, name, x1, y1, x2, y2):
        self.box(layer, x1, y1, x2, y2)
        self.box(PIN[layer], x1, y1, x2, y2)
        self.text(layer, name, (x1 + x2) / 2, (y1 + y2) / 2)

    def via1(self, x, y):       # Via1 + Metal1 pad (0.01 / 0.05 enclosure) + Metal2 pad
        self.box(V1, x - 95, y - 95, x + 95, y + 95)
        self.box(M1, x - 145, y - 105, x + 145, y + 105)
        self.box(M2, x - 145, y - 105, x + 145, y + 105)

    def via2(self, x, y):       # Via2 with Metal2 pad (along x) and Metal3 pad (along y)
        self.box(V2, x - 95, y - 95, x + 95, y + 95)
        self.box(M2, x - 145, y - 105, x + 145, y + 105)
        self.box(M3, x - 105, y - 145, x + 105, y + 145)

    def via3(self, x, y):
        self.box(V3, x - 95, y - 95, x + 95, y + 95)
        self.box(M3, x - 105, y - 145, x + 105, y + 145)
        self.box(M4, x - 145, y - 105, x + 145, y + 105)

    def cut_row(self, layer, x1, x2, y, size, space):
        n = max(1, (x2 - x1 + space) // (size + space))
        span = n * size + (n - 1) * space
        x = x1 + (x2 - x1 - span) // 2
        for _ in range(n):
            self.box(layer, x, y - size // 2, x + size, y + size // 2)
            x += size + space


def pdk_paths():
    base = os.path.join(os.environ["PDK_ROOT"], "ihp-sg13g2/libs.tech/klayout")
    sys.path += [base + "/python", base + "/python/pycell4klayout-api/source/python"]


# ---------------------------------------------------------------- chain sequences
def series(a, b, k, s, m, o):
    """k fingers each of a (s - m) and b (m - o) in series, interleaved: s a m b o b m a s ..."""
    seq = [s]
    for i in range(k):
        seq += [a, m, b, o] if i % 2 == 0 else [b, m, a, s]
    return seq


def series3(a, b, c, k, s, m1, m2, o):
    seq = [s]
    for i in range(k):
        seq += [a, m1, b, m2, c, o] if i % 2 == 0 else [c, m2, b, m1, a, s]
    return seq


def parallel(a, k, s, o):
    seq = [s]
    for i in range(k):
        seq += [a, o] if i % 2 == 0 else [a, s]
    return seq


def gates(seq):
    return seq[1::2]


def strips(seq):
    return seq[0::2]


# ---------------------------------------------------------------- left-edge track assignment
def left_edge(ivals, gap=500, fixed=None):
    """ivals: {net: (x1, x2)}; fixed: {net: track} placed first (e.g. to keep two nets off adjacent tracks).
    Returns {net: track index}, number of tracks."""
    fixed = fixed or {}
    occ, out = [], {}                # occ[t]: intervals on track t

    def free(t, x1, x2):
        return all(x2 + gap <= a or b + gap <= x1 for a, b in occ[t])
    for n, t in fixed.items():
        if n in ivals:
            while len(occ) <= t:
                occ.append([])
            occ[t].append(ivals[n])
            out[n] = t
    for n in sorted((n for n in ivals if n not in out), key=lambda n: (ivals[n][0], ivals[n][1])):
        x1, x2 = ivals[n]
        for t in range(len(occ)):
            if free(t, x1, x2):
                break
        else:
            occ.append([])
            t = len(occ) - 1
        occ[t].append((x1, x2))
        out[n] = t
    return out, len(occ)


class TwoRow:
    """pch / nch: lists of dict(seq=[...], w=um, x=None or nm, name=str). pins: {net: side} with side in
    'L' / 'R' (Metal2 track extended to that edge, zone given as 'L:PGATE' etc.) or 'T' / 'B' (Metal3 column
    extended to the top / bottom edge). Gates on a supply net are not supported."""

    def __init__(self, lay, pch, nch, pins, gap=300, edge=600, colpref=None, extra_tracks=None, align=True, down=None,
                 m4nets=None, cgap=3000, fixed_tracks=None):
        self.lay, self.pch, self.nch, self.pins = lay, pch, nch, pins
        # {net: (y offset from the VSS rail, width, pin side '' / 'L' / 'R')}: the net is split into clusters (element
        # gap > cgap), each routed locally on Metal2 tracks with its own Metal3 column; a Metal4 wire joins the columns
        self.m4nets, self.cgap = m4nets or {}, cgap
        self.yvd_min = 0             # raise the VDD rail to this y (to line up rails of cells in a row)
        self.float_nets = set()      # series-stack nodes left as plain shared diffusion (no contact): experiment only,
        # LVS would need each finger's stack as its own series pair in the schematic
        self.down = down or {}       # {net: y}: its Metal3 column continues down to y (below the cell), no pin
        self.colpref = colpref or {}
        self.extra = extra_tracks or {}
        self.fixed = fixed_tracks or {}   # {zone: {net: track}}
        self.gap, self.edge, self.align = gap, edge, align

    def place(self):
        x = 0
        for c in self.pch:
            if c.get("x") is not None:
                x = max(x, c["x"])
            c["x"] = x
            c["len"] = (len(strips(c["seq"])) - 1) * SP + 300
            x += c["len"] + self.gap
        x = 0
        byname = {c["name"]: c for c in self.pch}
        for c in self.nch:
            c["len"] = (len(strips(c["seq"])) - 1) * SP + 300
            want = c.get("x")
            if want is None and self.align and c["name"] in byname:
                p = byname[c["name"]]
                want = p["x"] + (p["len"] - c["len"]) // 20 * 10
            c["x"] = max(x, want or 0)
            x = c["x"] + c["len"] + self.gap
        self.xmax = max(c["x"] + c["len"] for c in self.pch + self.nch)
        self.X0, self.X1 = -self.edge, self.xmax + self.edge

    def elements(self):
        """Per zone: list of (x, net). Strips at strip centre (+150), gates at gate centre (+405)."""
        Z = {"PROW": [], "PGATE": [], "NGATE": [], "NROW": []}
        for row, chains, sup in (("P", self.pch, "vdd"), ("N", self.nch, "vss")):
            for c in chains:
                for i, n in enumerate(strips(c["seq"])):
                    if n == sup or n in self.float_nets:
                        continue
                    assert n not in SUP, f"{n} strip in the wrong row"
                    Z[row + "ROW"].append((c["x"] + i * SP + 150, n))
                for i, n in enumerate(gates(c["seq"])):
                    assert n not in SUP, "gate on a supply"
                    Z[row + "GATE"].append((c["x"] + i * SP + 405, n))
        return Z

    def route_plan(self):
        Z = self.elements()
        zones = ["NROW", "NGATE", "PGATE", "PROW"]
        nets = {}
        for z in zones:
            for x, n in Z[z]:
                nets.setdefault(n, {}).setdefault(z, []).append(x)
        for n, side in self.pins.items():
            s, _, z = side.partition(":")
            if s in "LR":
                assert z in nets[n], f"pin {n} on zone {z} it does not use"
        self.alias, self.base = {}, {}
        for n in list(nets):
            if n not in self.m4nets:
                continue
            nets.pop(n)
            pts = sorted((x, z) for z in zones for x, m in Z[z] if m == n)
            groups = [[pts[0]]]
            for p in pts[1:]:
                (groups.append([p]) if p[0] - groups[-1][-1][0] > self.cgap else groups[-1].append(p))
            for i, g in enumerate(groups):
                pn = f"{n}#{i}"
                self.base[pn] = n
                for x, z in g:
                    nets.setdefault(pn, {}).setdefault(z, []).append(x)
                    self.alias[(z, x, n)] = pn
        # Metal3 columns: nets in more than one zone, or with a T / B pin
        cols = {}
        need = [n for n in nets if len(nets[n]) > 1 or self.pins.get(n, "")[:1] in ("T", "B") or n in self.down
                or n in self.base]
        zi = {z: i for i, z in enumerate(zones)}
        used = []   # (x, zlo, zhi)
        for n in sorted(need, key=lambda n: -len(nets[n])):
            zs = [zi[z] for z in nets[n]]
            lo, hi = min(zs), max(zs)
            if self.pins.get(n, "")[:1] == "B" or n in self.down:
                lo = -1
            if self.pins.get(n, "")[:1] == "T":
                hi = 4
            if n in self.base:     # reaches its Metal4 wire: keep the whole height free
                lo, hi = min(lo, 0), max(hi, 3)
            xs = sorted(x for z in nets[n] for x in nets[n][z])
            x0 = self.colpref.get(n, xs[len(xs) // 2])
            cands = sorted(range(self.X0 + 400, self.X1 - 400, 10), key=lambda c: abs(c - x0))
            for cx in cands:
                if all(abs(cx - ux) >= TP + 40 or uhi < lo or ulo > hi for ux, ulo, uhi in used):
                    cols[n] = (cx, lo, hi)
                    used.append((cx, lo, hi))
                    break
            else:
                raise RuntimeError(f"no Metal3 column for {n}")
        # intervals per zone
        trk = {}
        for z in zones:
            iv = {}
            for n in nets:
                if z not in nets[n]:
                    continue
                xs = list(nets[n][z])
                if n in cols:
                    xs.append(cols[n][0])
                a, b = min(xs), max(xs)
                side = self.pins.get(n, "")
                if side == "L:" + z:
                    a = self.X0
                if side == "R:" + z:
                    b = self.X1
                if b - a < 500:
                    m = (a + b) // 20 * 10
                    a, b = m - 250, m + 250
                iv[n] = (a, b)
            a, nt = left_edge(iv, fixed=self.fixed.get(z))
            nt = max(nt, self.extra.get(z, 0), 1)
            trk[z] = (a, nt, iv)
        self.nets, self.cols, self.trk, self.Z = nets, cols, trk, Z

    def geometry(self):
        wN = max(c["w"] for c in self.nch) * 1000
        wP = max(c["w"] for c in self.pch) * 1000
        wN, wP = int(round(wN)), int(round(wP))
        ntN, ntNG, ntPG, ntP = (self.trk[z][1] for z in ("NROW", "NGATE", "PGATE", "PROW"))
        self.yVS = 0
        yN0 = 700
        hN = max(wN, 200 + (ntN - 1) * TP + 200)
        yN1 = yN0 + hN
        self.yN0, self.yN1 = yN0, yN1
        self.tY = {}
        self.tY["NROW"] = [yN1 - 200 - k * TP for k in range(ntN)]
        self.tY["NGATE"] = [yN1 + 340 + k * TP for k in range(ntNG)]
        yPGlo = self.tY["NGATE"][-1] + 520     # P and N gate pads may share an x: 300 poly / 320 Metal1 pads
        # keep the n-well (P activ - 310) at least 310 away from the N activ: P activ - N activ >= 620
        self.tY["PGATE"] = [yPGlo + k * TP for k in range(ntPG)]
        yP0 = max(self.tY["PGATE"][-1] + 340, yN1 + 700)
        self.yP0 = yP0
        hP = max(wP, 200 + (ntP - 1) * TP + 200)
        self.yP1 = yP0 + hP
        self.tY["PROW"] = [yP0 + 200 + k * TP for k in range(ntP)]
        self.yVD = max(self.yP1 + 180 + 240, yP0 + wP + 300 + 310 + 150) + 0
        self.yVD = max((self.yVD + 9) // 10 * 10, self.yvd_min)

    def draw(self):
        lay = self.lay
        self.place()
        self.route_plan()
        self.geometry()
        X0, X1 = self.X0, self.X1
        # rails
        for yc, tap_psd, net in ((self.yVS, True, "vss"), (self.yVD, False, "vdd")):
            lay.box(ACT, X0, yc - 150, X1, yc + 150)
            if tap_psd:
                lay.box(PSD, X0 - 180, yc - 330, X1 + 180, yc + 330)
            lay.cut_row(CONT, X0 + 70, X1 - 70, yc, 160, 180)
            lay.box(M1, X0, yc - 240, X1, yc + 240)
            lay.box(M2, X0, yc - 240, X1, yc + 240)
            lay.cut_row(V1, X0 + 100, X1 - 100, yc, 190, 220)
            lay.pin(M2, net, X0, yc - 240, X0 + 600, yc + 240)
        # n-well and pSD over the P row
        lay.box(NW, X0 - 310, self.yP0 - 310, X1 + 310, self.yVD + 150 + 310)
        pmin = min(c["x"] for c in self.pch)
        pmax = max(c["x"] + c["len"] for c in self.pch)
        wPmax = int(round(max(c["w"] for c in self.pch) * 1000))
        lay.box(PSD, pmin - 180, self.yP0 - 300, pmax + 180, self.yP0 + wPmax + 300)
        tracks = {z: {n: self.tY[z][t] for n, t in self.trk[z][0].items()} for z in self.trk}
        self.tracks = tracks
        for row, chains in (("P", self.pch), ("N", self.nch)):
            for c in chains:
                self.chain(row, c, tracks)
        # Metal2 tracks
        labelled = set()
        for z in self.trk:
            a, nt, iv = self.trk[z]
            for n, t in a.items():
                y = self.tY[z][t]
                x1, x2 = iv[n]
                lay.box(M2, x1 - 145, y - TW // 2, x2 + 145, y + TW // 2)
                side = self.pins.get(n, "")
                if side == "L:" + z:
                    lay.pin(M2, n, X0, y - TW // 2, X0 + 400, y + TW // 2)
                elif side == "R:" + z:
                    lay.pin(M2, n, X1 - 400, y - TW // 2, X1, y + TW // 2)
                elif n not in self.pins and n not in labelled and n not in self.base:   # internal net: a name label only
                    lay.text(M2, n, x1, y)
                    labelled.add(n)
        # Metal3 columns
        zones = ["NROW", "NGATE", "PGATE", "PROW"]
        ybot, ytop = self.yVS - 240, self.yVD + 240
        for n, (cx, lo, hi) in self.cols.items():
            ys = [tracks[z][n] for z in zones if n in tracks[z]]
            y1, y2 = min(ys) - 145, max(ys) + 145
            if lo < 0:
                y1 = self.down.get(n, ybot)
            if hi > 3:
                y2 = ytop
            if n in self.base:
                y4 = self.yVS + self.m4nets[self.base[n]][0]
                y1, y2 = min(y1, y4 - 145), max(y2, y4 + 145)
                lay.via3(cx, y4)
            if y2 - y1 < 700:
                y2 = y1 + 700
            lay.box(M3, cx - 105, y1, cx + 105, y2)
            for y in ys:
                lay.via2(cx, y)
            side = self.pins.get(n, "")
            if side == "B":
                lay.pin(M3, n, cx - 105, ybot, cx + 105, ybot + 400)
            elif side == "T":
                lay.pin(M3, n, cx - 105, ytop - 400, cx + 105, ytop)
        # Metal4 wires joining the clusters of the m4nets
        for n, (dy, w, side) in self.m4nets.items():
            xs = [self.cols[p][0] for p in self.cols if self.base.get(p) == n]
            y4 = self.yVS + dy
            a, b = min(xs) - 145, max(xs) + 145
            if side == "L":
                a = X0
            if side == "R":
                b = X1
            lay.box(M4, a, y4 - w // 2, b, y4 + w // 2)
            if side == "L":
                lay.pin(M4, n, X0, y4 - w // 2, X0 + 400, y4 + w // 2)
            elif side == "R":
                lay.pin(M4, n, X1 - 400, y4 - w // 2, X1, y4 + w // 2)
            else:
                lay.text(M4, n, a + 145, y4)
        self.bbox = (X0 - 310, self.yVS - 330, X1 + 310, self.yVD + 460)

    def chain(self, row, c, tracks):
        lay = self.lay
        w = int(round(c["w"] * 1000))
        x0 = c["x"]
        if row == "P":
            ya, yb = self.yP0, self.yP0 + w           # activ
            zlo, zhi = self.yP0, self.yP1             # strip Metal1 for signal strips
            sup, yrail = "vdd", self.yVD
        else:
            ya, yb = self.yN1 - w, self.yN1
            zlo, zhi = self.yN0, self.yN1
            sup, yrail = "vss", self.yVS
        ns = len(strips(c["seq"]))
        lay.box(ACT, x0, ya, x0 + (ns - 1) * SP + 300, yb)
        ncont = max(1, (w - 140 + 180) // 340)
        span = ncont * 160 + (ncont - 1) * 180
        for i, n in enumerate(strips(c["seq"])):
            xs = x0 + i * SP
            cy = ya + (w - span) // 2
            if n in self.float_nets:
                continue
            for k in range(ncont):
                lay.box(CONT, xs + 70, cy + k * 340, xs + 230, cy + k * 340 + 160)
            lay.box(M1, xs + 70, ya, xs + 230, yb)
            if n == sup:
                if row == "P":
                    lay.box(M1, xs + 70, ya, xs + 230, yrail)
                else:
                    lay.box(M1, xs + 70, yrail, xs + 230, yb)
            else:
                lay.box(M1, xs + 70, zlo, xs + 230, zhi)
                n = self.alias.get((row + "ROW", xs + 150, n), n)
                y = tracks[row + "ROW"][n]
                lay.box(V1, xs + 55, y - 95, xs + 245, y + 95)
                lay.box(M1, xs + 45, y - 145, xs + 255, y + 145)
        for i, n in enumerate(gates(c["seq"])):
            gx = x0 + i * SP + 405
            n = self.alias.get((row + "GATE", gx, n), n)
            y = tracks[row + "GATE"][n]
            if row == "P":
                lay.box(POLY, gx - 65, y - 150, gx + 65, yb + 180)
            else:
                lay.box(POLY, gx - 65, ya - 180, gx + 65, y + 150)
            lay.box(POLY, gx - 150, y - 150, gx + 150, y + 150)
            lay.box(CONT, gx - 80, y - 80, gx + 80, y + 80)
            lay.box(M1, gx - 145, y - 160, gx + 145, y + 160)
            lay.box(V1, gx - 95, y - 95, gx + 95, y + 95)


def mos_ref_lines(xschem_spice, keep_c=False):
    """The xschem netlist of a sheet as an LVS reference body: X device lines -> M lines (the IHP deck's reader
    maps only M lines onto its MOS classes), wiring-estimate C lines dropped. Returns (ports, lines)."""
    ports, body = None, []
    for ln in open(xschem_spice):
        t = ln.split()
        if not t:
            continue
        if t[0] == "**.subckt":
            ports = t[2:]
        elif t[0][0] in "Xx" and len(t) > 5 and t[5] in ("sg13_lv_nmos", "sg13_lv_pmos"):
            body.append("M" + ln[1:].strip())
        elif t[0][0] in "Cc" and not keep_c:
            continue
    return ports, body


# ---------------------------------------------------------------- standard-cell row
STDGDS = "ihp-sg13g2/libs.ref/sg13g2_stdcell/gds/sg13g2_stdcell.gds"
STDCDL = "ihp-sg13g2/libs.ref/sg13g2_stdcell/cdl/sg13g2_stdcell.cdl"
ROWH = 3780
# pin landings (cell-relative nm, inside the pin's Metal1 shape with the Via1 enclosures) and the Metal3 stub
# direction: 'U' up to the channel over the VDD rail, 'D' down to the channel under the VSS rail, 'V' = tie to VDD
# (a Metal2 strap up into the VDD rail's Metal2). Checked against the LEF pin rectangles (layout/std23_notes.md).
LAND = {
    "sg13g2_nor2_1": {"A": (520, 1685, "U"), "B": (1410, 1685, "D"), "Y": (1410, 2900, "U")},
    "sg13g2_dfrbp_1": {"D": (430, 1480, "U"), "CLK": (6720, 1680, "U"), "RESET_B": (2450, 1740, "V"),
                       "Q": (13350, 2620, "U")},
    "sg13g2_and3_1": {"A": (600, 630, "U"), "B": (1330, 1690, "U"), "C": (1910, 1680, "U"), "X": (2920, 2700, "U")},
    "sg13g2_and2_1": {"A": (440, 680, "U"), "B": (980, 1650, "U"), "X": (2030, 2650, "U")},
    "sg13g2_dllrq_1": {"D": (930, 1760, "U"), "GATE_N": (1460, 1760, "U"), "RESET_B": (6330, 1600, "V"),
                       "Q": (7250, 2620, "U")},
}
WIDTH = {"sg13g2_nor2_1": 1920, "sg13g2_dfrbp_1": 13920, "sg13g2_and3_1": 3360, "sg13g2_and2_1": 2400,
         "sg13g2_dllrq_1": 7680, "sg13g2_fill_1": 480, "sg13g2_fill_2": 960}


def std_library(ly):
    """Read the PDK standard cells into ly (once); returns {name: cell}."""
    if not hasattr(ly, "_std"):
        ly.read(os.path.join(os.environ["PDK_ROOT"], STDGDS))
        ly._std = {c.name: c for c in ly.each_cell() if c.name.startswith("sg13g2_")}
        for c in ly._std.values():        # drop the cells' own pin labels: nets are named by this block's labels
            for li in ly.layer_indexes():
                for sh in list(c.shapes(li).each()):
                    if sh.is_text():
                        c.shapes(li).erase(sh)
    return ly._std


def std_subckts(names):
    """The CDL (M-line) subcircuits of the named standard cells, for LVS references."""
    out, keep = [], False
    for ln in open(os.path.join(os.environ["PDK_ROOT"], STDCDL)):
        t = ln.split()
        if t and t[0].upper() == ".SUBCKT":
            keep = t[1] in names
        if keep and not ln.startswith("*"):
            out.append(ln.rstrip())
        if t and t[0].upper() == ".ENDS":
            keep = False
    return "\n".join(out) + "\n"


class StdRow:
    """One row of PDK standard cells abutted left to right (VSS rail at y 0, VDD at 3.78 um), wired on Metal2
    tracks in a channel over the VDD rail (and one under the VSS rail) through Metal3 stubs from Via1 + Via2 stacks on
    the cells' Metal1 pins. pins: {net: 'T'}: that net's stub (the first of its pins listed in tpin, or its only one)
    continues to the top edge as a Metal3 pin."""

    def __init__(self, lay, insts, tpin, edge=300):
        self.lay, self.insts, self.tpin, self.edge = lay, insts, tpin, edge

    def draw(self):
        lay = self.lay
        std = std_library(lay.ly)
        x = 0
        land = []   # (x, y, dir, net)
        for cname, iname, conn in self.insts:
            lay.top.insert(pya.CellInstArray(std[cname].cell_index(), pya.Trans(x, 0)))
            for pin, net in conn.items():
                lx, ly_, d = LAND[cname][pin]
                if isinstance(net, tuple):      # (net, direction) overrides the table's direction
                    net, d = net
                land.append((x + lx, ly_, "V" if net == "vdd" and d == "V" else d, net, iname + "." + pin))
            x += WIDTH[cname]
        self.W = x
        X0, X1 = -self.edge, x + self.edge
        self.X0, self.X1 = X0, X1
        # supply straps (Metal2 over the cells' Metal1 rails)
        for yc, net in ((0, "vss"), (ROWH, "vdd")):
            lay.box(M2, X0, yc - 220, X1, yc + 220)
            lay.cut_row(V1, 100, x - 100, yc, 190, 220)
            lay.pin(M2, net, X0, yc - 220, X0 + 600, yc + 220)
        nets = {}
        for lx, ly_, d, net, nm in land:
            if d == "V":
                continue
            nets.setdefault(net, {}).setdefault(d, []).append(lx)
        trk, self.tY = {}, {}
        for d in ("U", "D"):
            iv = {}
            for n in nets:
                xs = nets[n].get(d, [])
                if len(xs) > 1:
                    a, b = min(xs), max(xs)
                    iv[n] = (a, b)
            a, nt = left_edge(iv)
            trk[d] = a
            self.tY[d] = [ROWH + 220 + 240 + 110 + k * TP for k in range(nt)] if d == "U" else \
                [-220 - 240 - 110 - k * TP for k in range(nt)]
            for n, t in a.items():
                y = self.tY[d][t]
                lay.box(M2, iv[n][0] - 145, y - TW // 2, iv[n][1] + 145, y + TW // 2)
                lay.text(M2, n, iv[n][0], y)
        nup = len(self.tY["U"])
        self.ytop = (self.tY["U"][-1] if nup else ROWH + 220) + 145 + 300
        self.ybot = (self.tY["D"][-1] if self.tY["D"] else -220) - 145 - 300
        done_t = set()
        for lx, ly_, d, net, nm in land:
            lay.box(V1, lx - 95, ly_ - 95, lx + 95, ly_ + 95)
            if d == "V":
                lay.box(M2, lx - 145, ly_ - 145, lx + 145, ROWH)
                continue
            y1 = min(max(ly_ - 250, 440), ly_ - 145)      # 500-tall Metal2 pad (min area), clear of the rail straps
            y1 = max(min(y1, ROWH - 430 - 500), ly_ + 145 - 500)
            lay.box(M2, lx - 145, y1, lx + 145, y1 + 500)
            lay.box(V2, lx - 95, ly_ - 95, lx + 95, ly_ + 95)
            t = trk[d].get(net)
            ty = self.tY[d][t] if t is not None else None
            top = self.tpin.get(net) == nm or (self.tpin.get(net) == "T" and net not in done_t)
            if d == "U":
                y2 = self.ytop if top else ty + 145
                lay.box(M3, lx - 105, ly_ - 145, lx + 105, y2)
            else:
                y2 = self.ybot if top else ty - 145
                lay.box(M3, lx - 105, y2, lx + 105, ly_ + 145)
            if ty is not None:
                lay.via2(lx, ty)
            if top:
                done_t.add(net)
                if d == "U":
                    lay.pin(M3, net, lx - 105, self.ytop - 400, lx + 105, self.ytop)
                else:
                    lay.pin(M3, net, lx - 105, self.ybot, lx + 105, self.ybot + 400)
        self.land = land
