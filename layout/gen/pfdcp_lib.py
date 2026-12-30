"""Generator library for the charge pump, PFD and combined pfd_cp layouts (IHP SG13G2 decks, CMOS5L: Metal1-Metal4).

Written by Claude (Anthropic's AI model) for the first-cut layout, 2026-12-29. Runs inside KLayout batch
(tools/osic-mac klayout -b -r layout/gen/<block>.py).

Pieces
- Block: one top cell, nm units, a 0.48 um routing grid (M2 vertical, M3 horizontal, M4 vertical) with an occupancy
  map, and a small A* router (Steiner by sequential maze routing, no rip-up).
- FetRow: a row of PDK pcell transistors (one instance per unit, own active), every source / drain strip carried by
  its Metal1 down to a Metal3 track of its net below the row (via1 + a 0.2 x 0.72 um Metal2 pad + via2), every gate
  joined by a poly bar above the active, Metal1 bar, via up to a Metal3 gate track above. A body tap strip (ptap or
  ntap, Metal1 + Metal3 track of the body net) runs along the top of each well segment.
- std cells (sg13g2) placed in rows from the PDK GDS; pins reached by via1 + Metal2 stubs onto the grid.
- rppd from the pcell; metal finger (MOM) capacitor on Metal1-Metal4.
Ports: labelled Metal3 / Metal4 shapes at the block edge; internal nets get labels (no pin shape) on their tracks.
"""
import heapq
import os
import sys

import pya

base = os.path.join(os.environ["PDK_ROOT"], "ihp-sg13g2/libs.tech/klayout")
sys.path += [base + "/python", base + "/python/pycell4klayout-api/source/python"]
import sg13g2_pycell_lib  # noqa: E402,F401  (registers SG13_dev)

ACT, POLY, CONT, M1, V1, M2, V2, M3, V3, M4 = (1, 0), (5, 0), (6, 0), (8, 0), (19, 0), (10, 0), (29, 0), (30, 0), \
    (49, 0), (50, 0)
PSD, NW, TGO = (14, 0), (31, 0), (44, 0)
MET = {1: M1, 2: M2, 3: M3, 4: M4}
VIA = {1: V1, 2: V2, 3: V3}
PIN = {k: (v[0], 2) for k, v in MET.items()}
TXT = {k: (v[0], 25) for k, v in MET.items()}
G = 480                 # routing grid pitch (nm)
WW = 200                # routed wire width
VS = 190                # via cut
PADL = 290              # via pad length along the wire (0.05 endcaps)
STDGDS = os.path.join(os.environ["PDK_ROOT"], "ihp-sg13g2/libs.ref/sg13g2_stdcell/gds/sg13g2_stdcell.gds")
STD_H = 3780
# std-cell widths and pin via points (cell coordinates, nm), from the LEF: x on the 0.48 um site grid
STD = {
    'inv_1': (1440, {'A': (480, 1685), 'Y': (960, 2400)}),
    'nand2_1': (1920, {'A': (1440, 1685), 'B': (480, 1685), 'Y': (960, 2400)}),
    'and2_1': (2400, {'A': (480, 680), 'B': (960, 1650), 'X': (2160, 2000, 1920)}),   # X: via at 2.16, column 1.92
    'or2_1': (2400, {'A': (960, 1690, 960, -1), 'B': (960, 2450, 960, 1), 'X': (1920, 2900)}),  # A stub down, B up
    'fill_1': (480, {}), 'fill_2': (960, {}), 'fill_4': (1920, {}),
}
# or2_1 X: rect 1.8-2.15 x 2.34-3.28 -> via at x 1.92 (enclosure 0.025 / 0.135); grid column 4


class Block:
    def __init__(self, name):
        self.ly = pya.Layout()
        self.ly.technology_name = "sg13g2"
        self.ly.dbu = 0.001
        self.top = self.ly.create_cell(name)
        self.name = name
        self.lid = {}
        self.occ = {}           # (L, i, j) -> net | 'X'
        self.terms = {}         # net -> list of terminals (each a list of nodes)
        self.ports = {}         # net -> (layer, box)
        self.devices = []       # (kind, info) for reports
        self.std = None
        self.paths = {}
        self.rbox = None

    # ---------------------------------------------------------------- drawing
    def box(self, layer, x1, y1, x2, y2):
        if layer not in self.lid:
            self.lid[layer] = self.ly.layer(*layer)
        self.top.shapes(self.lid[layer]).insert(pya.Box(int(min(x1, x2)), int(min(y1, y2)),
                                                        int(max(x1, x2)), int(max(y1, y2))))

    def text(self, lnum, name, x, y):
        lay = TXT[lnum]
        if lay not in self.lid:
            self.lid[lay] = self.ly.layer(*lay)
        self.top.shapes(self.lid[lay]).insert(pya.Text(name, pya.Trans(int(x), int(y))))

    def pcell(self, kind, params, x, y, mirror=False):
        c = self.ly.create_cell(kind, "SG13_dev", params)
        assert c is not None, (kind, params)
        t = pya.Trans(pya.Trans.M90 if mirror else pya.Trans.R0, int(x), int(y))
        self.top.insert(pya.CellInstArray(c.cell_index(), t))
        return c

    def probe(self, kind, params):
        """Flattened shapes of a pcell at the origin: {layer: [Box]}."""
        key = (kind, tuple(sorted(params.items())))
        if not hasattr(self, '_pc'):
            self._pc = {}
        if key in self._pc:
            return self._pc[key]
        tmp = pya.Layout()
        tmp.technology_name = "sg13g2"
        tmp.dbu = 0.001
        c = tmp.create_cell(kind, "SG13_dev", params)
        t = tmp.create_cell("T")
        t.insert(pya.CellInstArray(c.cell_index(), pya.Trans()))
        t.flatten(-1, True)
        out = {}
        for li in tmp.layer_indexes():
            inf = tmp.get_info(li)
            bs = [q.bbox() for q in pya.Region(t.shapes(li)).merged().each()]
            if bs:
                out[(inf.layer, inf.datatype)] = bs
        self._pc[key] = out
        return out

    # ---------------------------------------------------------------- grid
    @staticmethod
    def gx(i):
        return i * G

    def own(self, node, net):
        v = self.occ.get(node)
        if v is not None and v != net and v != 'X':
            raise RuntimeError(f"node {node} owned by {v}, wanted {net}")
        self.occ[node] = net

    def block_rect(self, layers, x1, y1, x2, y2, margin=1):
        """Mark grid nodes of the given layers inside a rectangle (nm) as blocked."""
        i1, i2 = int((x1) // G) - margin, int(-(-x2 // G)) + margin
        j1, j2 = int((y1) // G) - margin, int(-(-y2 // G)) + margin
        for L in layers:
            for i in range(i1, i2 + 1):
                for j in range(j1, j2 + 1):
                    if (L, i, j) not in self.occ:
                        self.occ[(L, i, j)] = 'X'

    def add_term(self, net, nodes):
        self.terms.setdefault(net, []).append(list(nodes))

    def track(self, net, j, i1, i2, label=True):
        """A Metal3 track at grid row j from column i1 to i2 (inclusive); its nodes are a terminal of net."""
        y = j * G
        self.box(M3, i1 * G - 150, y - 100, i2 * G + 150, y + 100)
        nodes = [(3, i, j) for i in range(i1, i2 + 1)]
        for n in nodes:
            self.own(n, net)
        self.add_term(net, nodes)
        if label and not net.startswith('_'):
            self.text(3, net, i1 * G, y)
        return nodes

    def via(self, L, x, y, lower_dir=None, upper_dir=None):
        """Via between Metal L and L+1 at (x, y) with pads: dir 'v' or 'h' (pad long along it), None = square 0.29."""
        h = VS // 2
        self.box(VIA[L], x - h, y - h, x + h, y + h)
        for lay, d in ((L, lower_dir), (L + 1, upper_dir)):
            if lay == 1 and d is None:
                d = 'v'
            if d == 'v':
                self.box(MET[lay], x - (WW // 2 if lay > 1 else 105), y - PADL // 2, x + (WW // 2 if lay > 1 else 105),
                         y + PADL // 2)
            elif d == 'h':
                self.box(MET[lay], x - PADL // 2, y - WW // 2, x + PADL // 2, y + WW // 2)
            else:
                self.box(MET[lay], x - 145, y - 145, x + 145, y + 145)

    def stack12(self, x, ytop_m1, j, net, m2len=None):
        """via1 at (x, y1) on Metal1 + a vertical Metal2 strip from y1 to grid row j + via2 onto Metal3 at (x, j*G):
        used for off-grid x (device strips). Metal2 strip at least 0.72 um long."""
        y1, y2 = ytop_m1, j * G
        lo, hi = min(y1, y2) - 145, max(y1, y2) + 145
        if hi - lo < 720:
            c = (lo + hi) // 2
            lo, hi = c - 360, c + 360
        self.box(VIA[1], x - 95, y1 - 95, x + 95, y1 + 95)
        self.box(M1, x - 105, y1 - 145, x + 105, y1 + 145)
        self.box(M2, x - 100, lo, x + 100, hi)
        self.box(VIA[2], x - 95, y2 - 95, x + 95, y2 + 95)

    def pin_stub(self, net, x, y, j, xv=None):
        """Std-cell / device pin on Metal1 at (x, y) with x on a grid column: via1 + Metal2 down/up the column to grid
        row j; the nodes it covers are owned; the end node is a terminal of net. xv: the via is at xv (off the grid),
        joined to the column by a short Metal2 jog."""
        i = x // G
        assert i * G == x, (x, net)
        if xv is not None and xv != x:
            self.box(VIA[1], xv - 95, y - 95, xv + 95, y + 95)
            self.box(M2, min(x, xv) - 100, y - 145, max(x, xv) + 100, y + 145)
            ib = i + (1 if xv > x else -1)
            for jj in (int(y // G), int(y // G) + 1):
                self.occ.setdefault((2, ib, jj), 'X')
        yg = j * G
        lo, hi = min(y, yg) - 145, max(y, yg) + 145
        if hi - lo < 720:
            if yg >= y:
                hi = lo + 720
            else:
                lo = hi - 720
        if xv is None or xv == x:
            self.box(VIA[1], x - 95, y - 95, x + 95, y + 95)
        self.box(M2, x - 100, lo, x + 100, hi)
        for jj in range(int(-(-(lo - 100) // G)), int((hi + 100) // G) + 1):
            self.own((2, i, jj), net)
        self.add_term(net, [(2, i, j)])

    def port(self, net, L, i, j, edge):
        """A block port: grid node (L, i, j) owned by net (a terminal), a pin shape + label on Metal L."""
        x, y = i * G, j * G
        self.own((L, i, j), net)
        self.add_term(net, [(L, i, j)])
        if L == 3:
            self.box(M3, x - 145, y - 100, x + 145, y + 100)
            self.box(PIN[3], x - 145, y - 100, x + 145, y + 100)
        else:
            self.box(MET[L], x - 100, y - 145, x + 100, y + 145)
            self.box(PIN[L], x - 100, y - 145, x + 100, y + 145)
        self.text(L, net, x, y)
        self.ports[net] = (L, x, y)

    # ---------------------------------------------------------------- router
    def _free(self, net, n):
        v = self.occ.get(n)
        if v is not None and v != net:
            return False
        L, i, j = n
        bx = self.rbox
        if bx and not (bx[0] <= i <= bx[2] and bx[1] <= j <= bx[3]):
            return False
        nb = ((L, i, j - 1), (L, i, j + 1)) if L in (2, 4) else ((L, i - 1, j), (L, i + 1, j))
        for m in nb:
            w = self.occ.get(m)
            if w is not None and w != net and w != 'X':
                return False
        return 0 <= i <= self.NI and 0 <= j <= self.NJ

    def route_all(self, order=None, skip=(), only=None, box=None):
        """Route every net with more than one terminal (or the nets in only). box (i1, j1, i2, j2): stay inside it
        and connect only the terminals that lie inside it (the rest later, from the tree built so far)."""
        bb = self.top.bbox()
        self.NI, self.NJ = bb.right // G + 2, bb.top // G + 2
        if not hasattr(self, 'tree'):
            self.tree = {}
        nets = [n for n in self.terms if len(self.terms[n]) > 1 and n not in skip]
        if only is not None:
            nets = [n for n in nets if n in only]
        if order:
            nets = [n for n in order if n in nets] + [n for n in nets if n not in order]
        fails = []
        self.rbox = box
        for net in nets:
            if not self.route(net, box):
                fails.append(net)
        self.rbox = None
        return fails

    def route(self, net, box=None):
        inside = (lambda t: all(box[0] <= n[1] <= box[2] and box[1] <= n[2] <= box[3] for n in t)) if box else \
            (lambda t: True)
        terms = [set(t) for t in self.terms[net] if inside(t)]
        if not terms:
            return True
        tree = self.tree.get(net)
        if not tree:
            tree = set(terms[0])
        rest = [t for t in terms if not (t & tree)]
        ok = True
        while rest:
            tl = list(tree)
            def dist(t):
                tt = list(t)
                return min(abs(a[1] - b[1]) + abs(a[2] - b[2]) for a in tt[::max(1, len(tt) // 30)]
                           for b in tl[::max(1, len(tl) // 300)])
            rest.sort(key=dist)
            tgt = rest.pop(0)
            if tgt & tree:
                tree |= tgt
                continue
            p = self._astar(net, tree, tgt)
            if p is None:
                print(f"ROUTE FAIL {net}: terminal {sorted(tgt)[:3]}")
                ok = False
                continue
            self._draw(net, p)
            tree |= set(p) | tgt
        self.tree[net] = tree
        return ok

    def _astar(self, net, src, tgt):
        ti = [n[1] for n in tgt]
        tj = [n[2] for n in tgt]
        i1, i2, j1, j2 = min(ti), max(ti), min(tj), max(tj)

        def h(n):
            return max(0, i1 - n[1], n[1] - i2) + max(0, j1 - n[2], n[2] - j2)
        pq, came, cost = [], {}, {}
        for s in src:
            cost[s] = 0
            heapq.heappush(pq, (h(s), 0, s))
            came[s] = None
        k = 0
        while pq:
            f, g, n = heapq.heappop(pq)
            if g > cost.get(n, 1e18):
                continue
            if n in tgt:
                path = [n]
                while came[path[-1]] is not None:
                    path.append(came[path[-1]])
                return path[::-1]
            k += 1
            if k > 400000:
                return None
            L, i, j = n
            steps = [((L, i, j - 1), 1), ((L, i, j + 1), 1)] if L in (2, 4) else [((L, i - 1, j), 1), ((L, i + 1, j), 1)]
            if L > 2:
                steps.append(((L - 1, i, j), 4))
            if L < 4:
                steps.append(((L + 1, i, j), 4))
            for m, c in steps:
                if m not in tgt and not self._free(net, m):
                    continue
                if m in tgt and self.occ.get(m) not in (None, net):
                    continue
                if m[0] != L and not self._via_ok(net, min(L, m[0]), i, j):
                    continue
                ng = g + c + (0.5 if m[0] == 4 else 0)
                if ng < cost.get(m, 1e18):
                    cost[m] = ng
                    came[m] = n
                    heapq.heappush(pq, (ng + h(m), ng, m))
        return None

    def _via_ok(self, net, L, i, j):
        # a via needs both nodes free (checked) and no other-net via in the 8 neighbours on the same cut layer
        # (0.48 pitch keeps 0.29 spacing, so nothing more is needed)
        return True

    def _draw(self, net, p):
        self.paths.setdefault(net, []).append(p)
        for n in p:
            if self.occ.get(n) is None:
                self.occ[n] = net
        for a, b in zip(p, p[1:]):
            if a[0] == b[0]:
                x1, y1, x2, y2 = a[1] * G, a[2] * G, b[1] * G, b[2] * G
                self.box(MET[a[0]], min(x1, x2) - 100, min(y1, y2) - 100, max(x1, x2) + 100, max(y1, y2) + 100)
            else:
                L = min(a[0], b[0])
                d = {2: 'v', 3: 'h', 4: 'v'}
                self.via(L, a[1] * G, a[2] * G, d[L], d[L + 1])

    def place_sub(self, sub, di, dj, flip=False):
        """Copy a built (and usually already routed) Block into this one: grid node (L, i, j) of sub goes to
        (L, i + di, dj + j), or (L, i + di, dj - j) with flip (mirrored about the x axis). Its shapes, grid occupancy,
        terminals and routed trees come along, so the rest can be routed to it."""
        sub.top.flatten(-1, True)
        tr = pya.Trans(pya.Trans.M0 if flip else pya.Trans.R0, di * G, dj * G)
        for li in sub.ly.layer_indexes():
            inf = sub.ly.get_info(li)
            key = (inf.layer, inf.datatype)
            if key not in self.lid:
                self.lid[key] = self.ly.layer(inf.layer, inf.datatype)
            dst = self.top.shapes(self.lid[key])
            for s in sub.top.shapes(li).each():
                dst.insert(s, tr)
        mp = (lambda n: (n[0], n[1] + di, dj - n[2])) if flip else (lambda n: (n[0], n[1] + di, dj + n[2]))
        for n, v in sub.occ.items():
            m = mp(n)
            w = self.occ.get(m)
            if w is not None and w != v and v != 'X' and w != 'X':
                raise RuntimeError(f"place_sub: {m} {v} over {w}")
            if w is None or w == 'X':
                self.occ[m] = v
        tree = getattr(sub, 'tree', {})
        for net, terms in sub.terms.items():
            tset = set(tree.get(net) or ())
            if tset:
                self.add_term(net, [mp(n) for n in tset])
            for tm in terms:
                if not (set(tm) & tset):
                    self.add_term(net, [mp(n) for n in tm])
        return mp

    def fix_min_area(self, layers=(2, 3, 4), amin=144000):
        """Grow Metal pieces under the minimum area (0.144 um2) along their long side to 0.72 um."""
        for L in layers:
            r = pya.Region(self.top.begin_shapes_rec(self.lid[MET[L]])).merged()
            for poly in r.each():
                if poly.area() < amin:
                    b = poly.bbox()
                    if b.height() >= b.width():
                        c = b.center().y
                        self.box(MET[L], b.left, c - 360, b.right, c + 360)
                    else:
                        c = b.center().x
                        self.box(MET[L], c - 360, b.bottom, c + 360, b.top)

    def write(self, path):
        self.top.flatten(-1, True)
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self.ly.write(path)
        bb = self.top.dbbox()
        print(f"{path}: {self.name} {bb.width():.2f} x {bb.height():.2f} um = {bb.width() * bb.height():.0f} um2")
        return bb


# -------------------------------------------------------------------- transistor rows
class Unit:
    def __init__(self, name, kind, wf, l, ng, d, g, s):
        self.name, self.kind, self.wf, self.l, self.ng, self.d, self.g, self.s = name, kind, wf, l, ng, d, g, s


def fet_row(b, x0, j0, segs, sd_tracks, g_tracks, gap=None, tap=True, label=True, trim=True):
    """A row of transistors. segs: list of (body_net, [Unit...]) well / substrate segments, left to right.
    j0: grid row of the active bottom (y0 = j0*G). sd_tracks: ordered nets for the Metal3 tracks below the row
    (top first: row j0-1, j0-2, ...). g_tracks: nets for the gate tracks above (bottom first).
    Returns dict(x1, x2, y_bot, y_top, info). Every unit's W is the same per row (the finger width wf).
    trim: each Metal3 track spans only its own connections (less wiring capacitance), not the whole row."""
    units = [u for _, us in segs for u in us]
    kinds = {u.kind for u in units}
    pm = all(k.startswith('pmos') for k in kinds)
    hv = all(k.endswith('HV') for k in kinds)
    assert all(k.startswith('pmos') == pm for k in kinds) and all(k.endswith('HV') == hv for k in kinds)
    W = max(int(round(u.wf * 1000)) for u in units)
    y0 = j0 * G
    sgap = gap if gap is not None else (900 if hv else 600)
    x = x0
    info = []
    seg_box = []
    gj = {n: j0 + int(-(-(W + 700) // G)) + k for k, n in enumerate(g_tracks)}
    sj = {n: j0 - 1 - k for k, n in enumerate(sd_tracks)}
    xcon = {}                     # (net, row) -> x of every connection to that track
    for body, us in segs:
        xs = x
        for u in us:
            par = {"w": f"{u.wf * u.ng:.4f}u", "l": f"{u.l}u", "ng": str(u.ng)}
            sh = b.probe(u.kind, par)
            act = sh[ACT][0]
            strips = sorted([bx for bx in sh[M1] if bx.height() >= act.height() - 10], key=lambda q: q.left)
            gates = sorted([bx for bx in sh[POLY]], key=lambda q: q.left)
            assert len(strips) == u.ng + 1 and len(gates) == u.ng, (u.name, len(strips), len(gates))
            ox = x - act.left
            b.pcell(u.kind, par, ox, y0 + (W - act.height()) // 2 - act.bottom)
            yb = y0 + (W - act.height()) // 2
            # strips: S (even) / D (odd): Metal1 down to the track, via stack
            for k, st in enumerate(strips):
                net = u.s if k % 2 == 0 else u.d
                xc = ox + st.center().x
                jt = sj[net]
                b.box(M1, ox + st.left, jt * G - 145, ox + st.right, yb + 100)
                b.stack12(xc, jt * G, jt, net)
                xcon.setdefault((net, jt), []).append(xc)
            # gates: poly bar, contacts, Metal1 bar, via1 + Metal2 up to the gate track
            gl, gr = ox + gates[0].left, ox + gates[-1].right
            if gr - gl < 400:
                c = (gl + gr) // 2
                gl, gr = c - 200, c + 200
            yt = yb + act.height()
            b.box(POLY, gl, yt + 120, gr, yt + 500)
            for gt in gates:
                b.box(POLY, ox + gt.left, yt, ox + gt.right, yt + 120)
            ncut = max(1, (gr - gl - 140 + 180) // 340)
            span = ncut * 160 + (ncut - 1) * 180
            cx = gl + (gr - gl - span) // 2
            for _ in range(ncut):
                b.box(CONT, cx, yt + 250, cx + 160, yt + 410)
                cx += 340
            b.box(M1, gl + 20, yt + 200, gr - 20, yt + 460)
            jg = gj[u.g]
            xc = (gl + gr) // 2
            b.box(VIA[1], xc - 95, yt + 330 - 95, xc + 95, yt + 330 + 95)
            b.box(M2, xc - 100, yt + 330 - 145, xc + 100, jg * G + 145)
            b.box(VIA[2], xc - 95, jg * G - 95, xc + 95, jg * G + 95)
            xcon.setdefault((u.g, jg), []).append(xc)
            info.append((u, ox, ox + act.right))
            b.devices.append(u)
            x = ox + act.right + sgap
        seg_box.append((body, xs, x - sgap))
        x += (2500 if pm else 0)
    x2 = x - sgap - (2500 if pm else 0)
    i1, i2 = int(x0 // G), int(-(-x2 // G))
    for net, j in list(sj.items()) + list(gj.items()):
        xs_ = xcon.get((net, j))
        if not xs_ and net.startswith('_'):
            continue                # a placeholder (shifts the next tracks up a row to line up with another row)
        if trim and xs_:
            a, c = int(min(xs_) // G), int(-(-max(xs_) // G))
            if c - a < 2:
                c = a + 2
            b.track(net, j, max(i1, a), min(max(i2, a + 2), c), label=label)
        else:
            b.track(net, j, i1, i2, label=label)
    ytop_g = max(gj.values()) * G if gj else y0 + W + 600
    ybot = min(sj.values()) * G if sj else y0
    # block M2 over the row (off-grid pads)
    b.block_rect([2], x0 - 300, ybot - 400, x2 + 300, ytop_g + 400, margin=0)
    # taps: a strip above the gate tracks per segment, Metal1 + via stack every ~3 um onto a body track
    jtap = max(gj.values()) + 2 if gj else j0 + int(-(-(W + 700) // G)) + 1
    ytap = jtap * G
    for body, xs, xe in seg_box:
        if tap:
            b.box(ACT, xs, ytap - 300, xe, ytap + 300)
            if not pm:
                b.box(PSD, xs - 30, ytap - 330, xe + 30, ytap + 330)
            nc = (xe - xs - 140 + 180) // 340
            cx = xs + ((xe - xs) - (nc * 160 + (nc - 1) * 180)) // 2
            for _ in range(nc):
                b.box(CONT, cx, ytap - 80, cx + 160, ytap + 80)
                cx += 340
            b.box(M1, xs, ytap - 250, xe, ytap + 250)
            ia, ib = int(-(-xs // G)), int(xe // G)
            for i in range(ia + 1, ib, 6):
                b.box(VIA[1], i * G - 95, ytap - 95, i * G + 95, ytap + 95)
                b.box(M2, i * G - 100, ytap - 360, i * G + 100, ytap + 360)
                b.box(VIA[2], i * G - 95, ytap - 95, i * G + 95, ytap + 95)
                for jj in (jtap - 1, jtap, jtap + 1):
                    b.own((2, i, jj), body)
            b.track(body, jtap, ia, ib, label=label)
        if pm:
            enc = 620 if hv else 310
            b.box(NW, xs - enc, y0 - enc, xe + enc, max(ytap + 300 + enc, y0 + W + enc))
            # one pSD over the whole segment (neighbouring units' implants merge)
            b.box(PSD, xs - 180, y0 - (400 if hv else 300), xe + 180, y0 + W + (400 if hv else 300))
        if hv:
            b.box(TGO, xs - 700, y0 - 700, xe + 700, max(ytap + 300 + 340, y0 + W + 700) if pm else y0 + W + 700)
    return dict(x1=x0, x2=x2, ybot=ybot - 300, ytop=ytap + 300, jtop=jtap, jbot=min(sj.values()) if sj else j0,
                info=info, sj=sj, gj=gj)


# -------------------------------------------------------------------- std cells
def load_std(b):
    if b.std is None:
        lib = pya.Layout()
        lib.read(STDGDS)
        b.std = {}
        b._stdlib = lib
    return b.std


def std_cell(b, cell, x, y, flip=False, mirror=False, pins=None):
    """Place sg13g2_<cell> with origin (x, y) (row bottom); flip = mirrored about the x axis (row upside down: the
    cell then spans y-3780..y... no: spans y..y+3780 with VDD at the bottom); mirror = about the y axis.
    pins: {pin: (net, j)} -> via1 + Metal2 stub to grid row j. Returns the pin points."""
    load_std(b)
    full = f"sg13g2_{cell}"
    if full not in b.std:
        src = b._stdlib.cell(full)
        assert src is not None, full
        c = b.ly.create_cell(full)
        c.copy_tree(src)
        # drop the cell's own pin labels (text and pin purpose): flattened they would name the nets A, Y, VDD
        for li in b.ly.layer_indexes():
            inf = b.ly.get_info(li)
            if inf.datatype in (2, 25) or any(s.is_text() for s in c.shapes(li).each()):
                for s in list(c.shapes(li).each()):
                    if s.is_text() or inf.datatype in (2, 25):
                        c.shapes(li).erase(s)
        b.std[full] = c
    w, pp = STD[cell]
    # transformation: cell coordinates (cx, cy) -> (X, Y)
    fx = (lambda cx: x + w - cx) if mirror else (lambda cx: x + cx)
    fy = (lambda cy: y + STD_H - cy) if flip else (lambda cy: y + cy)
    if flip and mirror:
        t = pya.Trans(pya.Trans.R180, x + w, y + STD_H)
    elif flip:
        t = pya.Trans(pya.Trans.M0, x, y + STD_H)
    elif mirror:
        t = pya.Trans(pya.Trans.M90, x + w, y)
    else:
        t = pya.Trans(pya.Trans.R0, x, y)
    b.top.insert(pya.CellInstArray(b.std[full].cell_index(), t))
    out = {}
    for p, v in pp.items():
        out[p] = (fx(v[2] if len(v) > 2 else v[0]), fy(v[1]), fx(v[0]), (v[3] if len(v) > 3 else 0) * (-1 if flip else 1))
    if pins:
        for p, (net, j) in pins.items():
            X, Y, XV, _ = out[p]
            b.pin_stub(net, X, Y, j, XV)
    return out


# -------------------------------------------------------------------- rppd, MOM
def rppd(b, x, y, w, l, n1, n2, j1, j2):
    """rppd pcell (vertical), bottom contact at net n1 -> Metal2 stub to row j1, top contact n2 -> row j2.
    x: column of the stub (a grid column through the contact head)."""
    par = {"w": f"{w}u", "l": f"{l}u", "b": "0"}
    sh = b.probe("rppd", par)
    heads = sorted([bx for bx in sh[M1]], key=lambda q: q.bottom)
    ox = x - heads[0].center().x
    b.pcell("rppd", par, ox, y)
    yb, yt = y + heads[0].center().y, y + heads[-1].center().y
    b.pin_stub(n1, x, yb, j1)
    b.pin_stub(n2, x, yt, j2)
    allb = pya.Box()
    for bxs in sh.values():
        for q in bxs:
            allb += q
    b.block_rect([2], ox + allb.left, y + allb.bottom, ox + allb.right, y + allb.top, margin=0)
    return yb, yt


def mom(b, x0, j0, ni, nj, na, nb, layers=(1, 2, 3, 4)):
    """Interdigitated metal finger capacitor over grid columns i0..i0+ni at rows j0 (spine of nb) .. j0+nj (spine of
    na). Vertical fingers at 0.24 um pitch... uses min width / space per layer; fingers alternate nets, offset by one
    finger on alternate layers. Spines on every layer, joined by via arrays. The Metal3 spines are tracks (terminals).
    Returns the area in um2."""
    i0 = x0 // G
    xa, xb = i0 * G, (i0 + ni) * G
    ya, yb = j0 * G, (j0 + nj) * G
    for L in layers:
        wmin, smin = (160, 180) if L == 1 else (200, 210)
        pitch = wmin + smin
        # spines: bottom (nb) and top (na), 0.3 high
        b.box(MET[L], xa - 150, ya - 150, xb + 150, ya + 150)
        b.box(MET[L], xa - 150, yb - 150, xb + 150, yb + 150)
        n = (xb - xa) // pitch
        for k in range(n + 1):
            xf = xa + k * pitch
            if (k + L) % 2 == 0:      # na finger: from the top spine down, gap to the bottom spine
                b.box(MET[L], xf - wmin // 2, ya + 150 + smin, xf + wmin // 2, yb)
            else:
                b.box(MET[L], xf - wmin // 2, ya, xf + wmin // 2, yb - 150 - smin)
    for L in layers[:-1]:
        for yy in (ya, yb):
            xv = xa
            while xv <= xb:
                b.box(VIA[L], xv - 95, yy - 95, xv + 95, yy + 95)
                xv += 480
    # ownership: everything inside blocked; spines on M3 as tracks
    b.block_rect([2, 4], xa - 300, ya - 300, xb + 300, yb + 300, margin=1)
    for j in range(j0 + 1, j0 + nj):
        for i in range(i0 - 1, i0 + ni + 2):
            b.occ.setdefault((3, i, j), 'X')
    for i in (i0 + ni + 1,):
        for j in (j0, j0 + nj):
            b.occ.setdefault((3, i, j), 'X')
    # the Metal3 spines run 4 columns out to the left, where the router can reach them
    for jj in (j0, j0 + nj):
        b.box(M3, (i0 - 4) * G - 100, jj * G - 100, xa, jj * G + 100)
    nodes_b = [(3, i, j0) for i in range(i0 - 4, i0 + ni + 1)]
    nodes_a = [(3, i, j0 + nj) for i in range(i0 - 4, i0 + ni + 1)]
    for n in nodes_b:
        b.own(n, nb)
    for n in nodes_a:
        b.own(n, na)
    b.add_term(nb, nodes_b)
    b.add_term(na, nodes_a)
    b.text(3, na, xa, yb)
    b.text(3, nb, xa, ya)
    return (xb - xa) * (yb - ya) / 1e6


# -------------------------------------------------------------------- supply straps
def strap(b, net, i1, i2, j1, j2):
    """A vertical Metal4 strap over columns i1..i2, rows j1..j2; via3 wherever a Metal3 track of the same net crosses
    (call after the rows, before routing)."""
    b.box(M4, i1 * G - 100, j1 * G - 100, i2 * G + 100, j2 * G + 100)
    nodes = []
    for i in range(i1, i2 + 1):
        for j in range(j1, j2 + 1):
            n = (4, i, j)
            if b.occ.get(n) not in (None, net, 'X'):
                raise RuntimeError(f"strap {net} over {n} owned by {b.occ[n]}")
            b.occ[n] = net
            nodes.append(n)
            if b.occ.get((3, i, j)) == net:
                b.box(V3, i * G - 95, j * G - 95, i * G + 95, j * G + 95)
    b.add_term(net, nodes)
    b.text(4, net, i1 * G, j2 * G)
    return nodes


def strap_rail(b, i1, i2, yrail):
    """Via1-2-3 stacks from a std-cell Metal1 rail at yrail up to a Metal4 strap over columns i1..i2."""
    for i in range(i1, i2 + 1):
        x = i * G
        for L in (1, 2, 3):
            b.box(VIA[L], x - 95, yrail - 95, x + 95, yrail + 95)
        b.box(M2, x - 145, yrail - 145, x + 145, yrail + 145)
        b.box(M3, x - 145, yrail - 145, x + 145, yrail + 145)
    b.box(M2, i1 * G - 145, yrail - 145, i2 * G + 145, yrail + 145)
    b.box(M3, i1 * G - 145, yrail - 145, i2 * G + 145, yrail + 145)
    j = yrail // G
    b.block_rect([2, 3], i1 * G, yrail - 145, i2 * G, yrail + 145, margin=1)


# -------------------------------------------------------------------- LVS reference from the xschem netlist
def num(v):
    import re
    m = re.fullmatch(r'([-+]?[0-9.]+(?:e[-+]?[0-9]+)?)(meg|[tgkmunpf])?', v.strip().lower())
    return float(m.group(1)) * {'t': 1e12, 'g': 1e9, 'meg': 1e6, 'k': 1e3, 'm': 1e-3, 'u': 1e-6, 'n': 1e-9,
                                'p': 1e-12, 'f': 1e-15}.get(m.group(2), 1)


def ref_from_xschem(src, name, ports, drop=(), keep_x=(), cdl=None, extra=()):
    """Read build/xschem/<block>.spice; write a KLayout-LVS reference: MOS X lines -> M lines with W = w * m (ng 1),
    rppd X lines -> R lines, standard-cell X lines kept (their subckts from the PDK CDL), elements named in drop
    removed (ideal sources / capacitors not laid out), extra lines added. ports: the reference's .subckt ports."""
    import re
    out = []
    cells = set()
    for ln in open(src):
        t = ln.split()
        if not t or t[0].startswith(('*', '.')):
            continue
        nm = t[0]
        if any(re.fullmatch(d, nm) for d in drop):
            continue
        model = next((x for x in t if x.startswith('sg13')), None)
        kv = dict(x.split('=') for x in t if '=' in x)
        if model in ('sg13_lv_nmos', 'sg13_lv_pmos', 'sg13_hv_nmos', 'sg13_hv_pmos') and len(set(t[1:5])) == 1:
            continue        # a dummy with every terminal on one rail: the deck drops it from the layout netlist
        if model in ('sg13_lv_nmos', 'sg13_lv_pmos', 'sg13_hv_nmos', 'sg13_hv_pmos'):
            w = num(kv['w']) * float(kv.get('m', 1)) * 1e6
            l = num(kv['l']) * 1e6
            out.append(f"M{nm[1:]} {' '.join(t[1:5])} {model} W={w:.4f}u L={l:.4f}u")
        elif model and model.startswith('sg13g2_'):
            cells.add(model)
            out.append(ln.strip())
        elif 'rppd' in t:
            w = num(kv['w']) * 1e6
            l = num(kv['l']) * 1e6
            out.append(f"R{nm[1:]} {t[1]} {t[2]} {t[3]} rppd w={w:.4f}u l={l:.4f}u")
        else:
            out.append(ln.strip())
    out += list(extra)
    txt = f"* {name}: LVS reference from {os.path.basename(src)} (layout/gen/pfdcp_lib.py ref_from_xschem)\n"
    if cells and cdl:
        body = open(cdl).read()
        for c in sorted(cells):
            m = re.search(rf"^\.SUBCKT {c} .*?^\.ENDS", body, re.M | re.S | re.I)
            txt += m.group(0) + "\n"
    txt += f".subckt {name} {' '.join(ports)}\n" + "\n".join(out) + "\n.ends\n"
    return txt
