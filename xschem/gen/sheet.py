"""Common drawing helpers for the block generators (Claude, 2026-12-27).

The sheets are drawn the classical way: VDD rail at the top, VSS at the bottom, signal left to right, devices joined
by drawn wires. Net labels (lab_pin) only for supplies, bias lines, clocks and connections between sheets; internal
nets keep the bench's node name through a lab_wire written on the wire (a name, not a connection).

Coordinates: N() / P() place a MOS by its lead column cx (the drain-source line) and its gate height y, so
    NMOS: D = (cx, y - 30), S = (cx, y + 30), G = (cx - 40, y), or (cx + 40, y) with flip=1 (gate on the right)
    PMOS: S = (cx, y - 30), D = (cx, y + 30), G as NMOS
Device text (W, L, ng, m, model) sits to the right of the lead (to the left when flipped): keep about 110 units
clear on that side.
"""
import os

import xsch
from xsch import Sch, mos, poly_res, cap, resistor, isrc, stdcell, write_symbol, Inst

XDIR = xsch.XSCHEM_DIR


def N(s, name, cx, y, w, l, m=1, flip=0, body='vss', hv=False):
    return mos(s, 'n', cx + (20 if flip else -20), y, w, l, m=m, name=name, flip=flip, hv=hv, body=body)


def P(s, name, cx, y, w, l, m=1, flip=0, body='vdd', hv=False):
    return mos(s, 'p', cx + (20 if flip else -20), y, w, l, m=m, name=name, flip=flip, hv=hv, body=body)


def P4(s, name, cx, y, w, l, m=1, flip=0, hv=False):
    """PMOS with the PDK's 4-terminal symbol: body tied to the source by a wire on the lead (body = source)."""
    d = mos(s, 'p', cx + (20 if flip else -20), y, w, l, m=m, name=name, flip=flip, hv=hv)
    s.wire(d.pin('B'), d.pin('S'))
    return d


def R(s, name, x, y, kind, w, l, body='vss', rot=0):
    """Poly resistor centred at (x, y): vertical (P on top) or rot=1 horizontal (P on the right... see pin())."""
    return poly_res(s, x, y, kind, w, l, body=body, name=name, rot=rot)


def C(s, name, x, y, value, rot=0):
    return cap(s, x, y, value, name=name, rot=rot)


def Rid(s, name, x, y, value, rot=0):
    return resistor(s, x, y, value, name=name, rot=rot)


def I(s, name, x, y, value, rot=0):
    return isrc(s, x, y, value, name=name, rot=rot)


def X(s, name, cell, x, y, flip=0):
    return stdcell(s, cell, x, y, name=name, flip=flip)


def noconn(s, pt):
    s.items.append(Inst('devices/noconn.sym', pt[0], pt[1], 0, 0, {'name': s._name('n')}))


def extent(s):
    xs, ys = [], []
    for (a, b, _) in s.wires:
        xs += [a[0], b[0]]; ys += [a[1], b[1]]
    for i in s.items:
        xs.append(i.x); ys.append(i.y)
    import re
    for tx in s.texts:
        m = re.search(r'\} (-?[\d.]+) (-?[\d.]+) ', tx)
        xs.append(float(m.group(1))); ys.append(float(m.group(2)))
    return min(xs), min(ys), max(xs), max(ys)


def finish(s, name, title, notes, sym=None, ports=None, note_w=None):
    """Title and notes above the drawing, then write xschem/<name>.sch (+ .sym)."""
    x1, y1, x2, y2 = extent(s)
    y = y1 - 60 - 26 * len(notes)
    s.text(x1 - 60, y - 80, title, 0.7)
    for i, line in enumerate(notes):
        s.text(x1 - 60, y + i * 26, line, 0.3)
    s.write(os.path.join(XDIR, name + '.sch'))
    if sym is not None:
        left, right, top, bottom = sym
        assert sorted(left + right + top + bottom) == sorted(ports), (name, ports)
        write_symbol(os.path.join(XDIR, name + '.sym'), left, right, top, bottom,
                     width=max(160, 12 * max(len(p) for p in ports) * 2 + 60))


def new(ports):
    s = Sch()
    s.pin_order = list(ports)
    return s


BODY_NOTE = 'Bodies: NMOS to vss, PMOS to vdd unless drawn (3-terminal symbols carry the body as a property).'
