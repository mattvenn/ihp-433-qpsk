#!/usr/bin/env python3
"""PFD layout: Matt's latch PFD and make-before-break switch drivers (xschem/pfd.sch), IHP SG13G2 decks / CMOS5L.
Layout by Claude (Anthropic's AI model): first cut 2026-12-29, relayout 2026-12-30 after Matt's review
(layout/review_2026-12-29.md: far too big vertically; short reset loop; keep the UP / DN mirror symmetry).

    tools/osic-mac klayout -b -r layout/gen/pfd.py
writes layout/pfd.gds (top cell pfd) and layout/ref/pfd.spice (LVS reference from build/xschem/pfd.spice).

Floorplan (relayout): a rectangle of five standard-cell rows on the left and the custom taper transistors on the
right. The reset row (AND(qu, qd) and the reset NAND, R bar = NAND(rst, rst); flipped, vdd at the bottom) is the middle row;
each side (UP above, DN mirrored below about the reset row's centre line, built and routed by the same code) has
- an inner row next to the reset row: inv_1 (last set-pulse inverter), nand2 (set pulse), the dummy and2 on Q bar,
  inv_1 (Q bar), the two latch NANDs, inv_1 (Q), a custom transmission gate cell (TG, 0.74 / 1.12 um, the same
  devices as an inv_1, so the same row height) and inv_1 (complement). The reset NAND sits right under the latch
  NAND it drives (R bar is one straight Metal2 column up and down), the reset AND under the Q fan-out, so Q's
  wire runs once along the TG and the inverter and drops into the AND;
- an outer row (flipped, shares the vdd rail): inv_1 x 4 (set-pulse chain) and per switch gate 2 inv_1 + and2 / or2;
- right of the rows, the taper transistors (stage 1 2 / 4 um, last stage 7 / 15 um) in an NMOS row and a PMOS row
  side by side, their tracks on the same grid rows, so up / upb / dn / dnb leave on the charge-pump (right) edge.
Supplies: two Metal4 straps (vss, vdd) over the right end of the standard-cell rows (the Metal1 rails via-stacked up
to them), a vss strap over the NMOS rows, a vdd strap over the PMOS rows, joined by Metal3 tracks drawn in each half
(so they mirror too).
"""
import os
import sys

import pya

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pfdcp_lib import (Block, Unit, fet_row, std_cell, strap, load_std, ref_from_xschem,  # noqa
                       STD, STD_H, G, M1, M2, M3, VIA, ACT, POLY, CONT, PSD, NW)

MUT = globals().get('mut', '')      # LVS mutation test: 'size' (UP last-stage PMOS 6 -> 7 fingers) or 'swap'
REF_PORTS = ['ref', 'div', 'up', 'upb', 'dn', 'dnb', 'vdd', 'vss']
CDL = os.path.join(os.environ["PDK_ROOT"], "ihp-sg13g2/libs.ref/sg13g2_stdcell/cdl/sg13g2_stdcell.cdl")

JA = 4              # half-local grid row of the mirror axis (the reset row's centre line)
HX = 1              # half-local column of the left edge (the ref / div ports)
XS = (HX + 2) * G   # left end of the standard-cell rows
GAP = 960           # reset row to inner row (nm): the reset row's nwell faces the DN inner row's substrate tap
XRN = 9600          # reset NAND x, from XS: its Y (R bar) in the column of the latch NAND's A input
RROW = 4320         # reset row width: nand2 + and2 (the 2 x inv_1 reset delay removed, Matt 2026-12-30)
XEND = 16320        # std rows' width, from XS
STD['tg'] = (2400, {'A': (480, 1685), 'Y': (960, 2400)})     # the custom TG cell: A = Q side, Y = TG output


def tg_cell(b):
    """Transmission gate as a 5-site standard cell (sg13g2 row: rails, taps, nwell and pSD as inv_1): NMOS 0.74 /
    0.13 um (gate to vdd) and PMOS 1.12 / 0.13 um (gate to vss) at inv_1's places, left strips joined (Q), right
    strips joined (TG output). Each gate poly runs right to a contact; Metal1 takes the NMOS gate up to vdd and the
    PMOS gate down to vss."""
    load_std(b)
    if 'sg13g2_tg' in b.std:
        return
    c = b.ly.create_cell('pfd_tg')

    def bx(layer, x1, y1, x2, y2):
        if layer not in b.lid:
            b.lid[layer] = b.ly.layer(*layer)
        c.shapes(b.lid[layer]).insert(pya.Box(x1, y1, x2, y2))
    W = 2400
    bx(ACT, 0, -150, W, 150)                     # substrate tap under vss
    bx(ACT, 0, 3630, W, 3930)                    # nwell tap under vdd
    bx(PSD, -70, -180, W + 70, 180)
    bx(PSD, -70, 1760, W + 70, 3600)
    bx(NW, -240, 1750, W + 240, 4170)
    bx(M1, 0, -220, W, 220)
    bx(M1, 0, 3560, W, 4000)
    for k in range(5):
        x = 160 + 480 * k
        bx(CONT, x, -80, x + 160, 80)
        bx(CONT, x, 3700, x + 160, 3860)
    bx(ACT, 310, 590, 1120, 1330)                # NMOS, W 0.74
    bx(ACT, 310, 2075, 1120, 3195)               # PMOS, W 1.12
    for x in (380, 890):
        for y in (660, 1000):
            bx(CONT, x, y, x + 160, y + 160)
        for y in (2285, 2625, 2965):
            bx(CONT, x, y, x + 160, y + 160)
    bx(M1, 330, 610, 590, 3175)                  # Q (left strips)
    bx(M1, 855, 610, 1085, 3175)                 # TG output (right strips)
    # NMOS gate: poly up and right to a contact; Metal1 up to the vdd rail
    bx(POLY, 650, 410, 780, 1540)
    bx(POLY, 650, 1410, 1660, 1540)
    bx(POLY, 1360, 1260, 1660, 1560)
    bx(CONT, 1430, 1330, 1590, 1490)
    bx(M1, 1380, 1280, 1640, 3560)
    # PMOS gate: poly down and right to a contact; Metal1 down to the vss rail
    bx(POLY, 650, 1875, 780, 3375)
    bx(POLY, 650, 1875, 2300, 2005)
    bx(POLY, 2000, 1790, 2300, 2090)
    bx(CONT, 2070, 1860, 2230, 2020)
    bx(M1, 2020, 220, 2280, 2070)
    b.std['sg13g2_tg'] = c


def place_pins(b, cells):
    """cells: list of (pins dict from std_cell, {pin: net}). Via1 + Metal2 stub from each pin to the nearest grid row
    whose nodes are free, keeping 0.21 um from other nets' stubs in the same column."""
    if not hasattr(b, 'stubs'):
        b.stubs, b.labelled = {}, set()
    for pts, conn in cells:
        for p, net in conn.items():
            X, Y, XV, pref = pts[p]
            i = X // G
            best = None
            for dj in (0, -1, 1, -2, 2, -3, 3):
                j = int(round(Y / G)) + dj
                if pref and (j * G - Y) * pref < 0:
                    continue
                lo, hi = min(Y, j * G) - 145, max(Y, j * G) + 145
                if hi - lo < 720:
                    if j * G >= Y:
                        hi = lo + 720
                    else:
                        lo = hi - 720
                rows = range(int(-(-(lo - 100) // G)), int((hi + 100) // G) + 1)
                if not all(b.occ.get((2, i, r)) in (None, net) for r in rows):
                    continue
                if any(n2 != net and lo < h2 + 210 and hi > l2 - 210 for l2, h2, n2 in b.stubs.get(i, [])):
                    continue
                best = j
                break
            assert best is not None, (net, X, Y, [(r, b.occ.get((2, i, r))) for r in range(int(Y // G) - 5, int(Y // G) + 6)], b.stubs.get(i))
            b.stubs.setdefault(i, []).append((lo, hi, net))
            b.pin_stub(net, X, Y, best, XV)
            if net not in b.labelled and net not in ('vdd', 'vss'):     # name the net (extracted netlist, probes)
                b.labelled.add(net)
                b.text(2, net, X, best * G)


def put_row(b, cells, x, y, flip):
    """Abutted standard cells from x on the row with bottom y: [(cell, {pin: net}, mirror)] -> [(pins, conn)]."""
    seq = []
    for cell, conn, m in cells:
        pts = std_cell(b, cell, x, y, flip=flip, mirror=m)
        seq.append((pts, conn))
        x += STD[cell][0]
    return seq, x


def rail_stack(b, i1, i2, yrail):
    """pfdcp_lib.strap_rail with the Metal2 blocking kept to the strap's own columns (a pin stub one column away is
    0.235 um from the pads), one grid row above and below; Metal3 also one column either side."""

    for i in range(i1, i2 + 1):
        for L in (1, 2, 3):
            b.box(VIA[L], i * G - 95, yrail - 95, i * G + 95, yrail + 95)
    b.box(M2, i1 * G - 145, yrail - 145, i2 * G + 145, yrail + 145)
    b.box(M3, i1 * G - 145, yrail - 145, i2 * G + 145, yrail + 145)
    j1, j2 = int((yrail - 145) // G) - 1, int(-(-(yrail + 145) // G)) + 1
    mark(b, [2], i1, j1, i2, j2, 'X')
    mark(b, [3], i1 - 1, j1, i2 + 1, j2, 'X')      # a Metal3 via pad one column away would be 0.19 um off


def mark(b, layers, i1, j1, i2, j2, tag):
    for L in layers:
        for i in range(i1, i2 + 1):
            for j in range(j1, j2 + 1):
                b.occ.setdefault((L, i, j), tag)


def build_half(b, side):
    """One PFD side in half-local coordinates: the mirror axis (reset row centre) on grid row JA, everything above
    it. side 'u' (ref, AND, up / upb) or 'd' (div, OR, dn / dnb)."""
    clk, a, bb, gate = ('ref', 'up', 'upb', 'and2_1') if side == 'u' else ('div', 'dn', 'dnb', 'or2_1')
    q = 'qu' if side == 'u' else 'qd'
    s = side
    tg_cell(b)
    ya = JA * G
    y_in = ya + STD_H // 2 + GAP             # inner row bottom (vss rail)
    y_out = y_in + STD_H                     # outer row bottom (vdd rail, shared), flipped
    lt = {'A': 'rstb', 'B': f'lq{s}', 'Y': f'lqb{s}'} if not (MUT == 'swap' and s == 'd') else \
        {'A': f'lq{s}', 'B': 'rstb', 'Y': f'lqb{s}'}
    inner = [('inv_1', {'A': f'p{s}3', 'Y': f'p{s}4'}, False),
             ('nand2_1', {'A': clk, 'B': f'p{s}4', 'Y': f'sb{s}'}, False),
             ('and2_1', {'A': f'{q}b', 'B': 'vdd', 'X': f'dum{s}'}, False),
             ('inv_1', {'A': f'lq{s}', 'Y': f'{q}b'}, False),
             ('nand2_1', {'A': f'sb{s}', 'B': f'lqb{s}', 'Y': f'lq{s}'}, False),
             ('nand2_1', lt, False),
             ('inv_1', {'A': f'lqb{s}', 'Y': q}, False),
             ('tg', {'A': q, 'Y': f'{s}_tg'}, False),
             ('inv_1', {'A': q, 'Y': f'{s}_inv'}, False)]
    outer = [('inv_1', {'A': f'p{s}2', 'Y': f'p{s}3'}, True), ('inv_1', {'A': f'p{s}1', 'Y': f'p{s}2'}, True),
             ('inv_1', {'A': f'p{s}0', 'Y': f'p{s}1'}, True), ('inv_1', {'A': clk, 'Y': f'p{s}0'}, True)]
    for out, inp in ((a, f'{s}_tg'), (bb, f'{s}_inv')):
        outer += [('inv_1', {'A': f'{out}_d0', 'Y': f'{out}_d1'}, True), ('inv_1', {'A': inp, 'Y': f'{out}_d0'}, True),
                  (gate, {'A': inp, 'B': f'{out}_d1', 'X': f'{out}_g'}, False)]
    seq, xe1 = put_row(b, inner, XS, y_in, False)
    seq2, xe2 = put_row(b, outer, XS, y_out, True)
    assert xe1 == xe2 == XS + 16320, (xe1, xe2)
    # std-row supply straps (Metal4, drawn full height in build_pfd) over the right end of the rows (and the reset
    # row): rails stacked up to them
    isd, isv = XS // G + 27, XS // G + 31
    for yr, i in ((y_in, isv), (y_in + 2 * STD_H, isv), (y_in + STD_H, isd)):
        rail_stack(b, i, i + 2, yr)
    # the dummy and2's B input: a Metal2 jumper straight up to the vdd rail above it (off the router, so it cannot
    # differ between the sides)
    X, Y, _, _ = seq[2][0]['B']
    del seq[2][1]['B']
    yv = y_in + STD_H
    for yy in (Y, yv):
        b.box(VIA[1], X - 95, yy - 95, X + 95, yy + 95)
    b.box(M2, X - 100, Y - 145, X + 100, yv + 145)
    mark(b, [2], X // G, int((Y - 245) // G), X // G, int(-(-(yv + 245) // G)), 'vdd')
    place_pins(b, seq + seq2)
    # the reset row and its rails (top level) take this band: keep the half's own routing out of it
    ir = (XS + max(XRN + RROW, XEND)) // G + 1
    mark(b, [2, 3, 4], HX, JA, ir, int(-(-(ya + STD_H // 2 + 300) // G)), 'R')
    # custom taper transistors: NMOS row, PMOS row right of it; tracks on the same grid rows (placeholders shift the
    # PMOS gate tracks up two rows to those of the taller NMOS row). The source tracks (vss / vdd) are the ones next
    # to the axis, so they shield this side's outputs from the other side's
    xd = ((XS + max(XRN + RROW, XEND)) // G + 3) * G
    n = lambda nm, w, ng, d, g, s_: Unit(nm, 'nmos', w, 0.13, ng, d, g, s_)
    p = lambda nm, w, ng, d, g, s_: Unit(nm, 'pmos', w, 0.13, ng, d, g, s_)
    nrow = [n(f'T1{a}n', 2, 1, f'{a}_t1', f'{a}_g', 'vss'), n(f'T1{bb}n', 2, 1, f'{bb}_t1', f'{bb}_g', 'vss'),
            n(f'L{a}n', 3.5, 2, a, f'{a}_t1', 'vss'), n(f'L{bb}n', 3.5, 2, bb, f'{bb}_t1', 'vss')]
    prow = [p(f'T1{a}p', 2, 2, f'{a}_t1', f'{a}_g', 'vdd'), p(f'T1{bb}p', 2, 2, f'{bb}_t1', f'{bb}_g', 'vdd'),
            p(f'L{a}p', 2.5, 7 if (MUT == 'size' and s == 'u') else 6, a, f'{a}_t1', 'vdd'),
            p(f'L{bb}p', 2.5, 6, bb, f'{bb}_t1', 'vdd')]
    gt = [f'{a}_g', f'{bb}_g', f'{a}_t1', f'{bb}_t1']
    jn = JA + 6
    rn = fet_row(b, xd, jn, [('vss', nrow)], [a, bb, f'{a}_t1', f'{bb}_t1', 'vss'], gt, gap=700)
    xp = (rn['x2'] // G + 4) * G
    rp = fet_row(b, xp, jn, [('vdd', prow)], [a, bb, f'{a}_t1', f'{bb}_t1', 'vdd'], ['_g0', '_g1'] + gt, gap=700)
    assert rn['gj'] == {k: v for k, v in rp['gj'].items() if not k.startswith('_')}, (rn['gj'], rp['gj'])
    icn = (rn['x1'] + rn['x2']) // 2 // G
    icp = (rp['x1'] + rp['x2']) // 2 // G
    jtop = (y_in + 2 * STD_H) // G + 1
    i2 = rp['x2'] // G + 3
    # supply joins, inside the half so they mirror: vss on the NMOS tap row from the std vss strap to the NMOS
    # strap, vdd just above the shared vdd rail from the std vdd strap over the NMOS row to the PMOS strap
    assert rn['jtop'] == rp['jtop'] == JA + 20 and int(round((y_in + STD_H) / G)) == JA + 14, (rn['jtop'], y_in)
    b.track('vss', JA + 20, isv, icn + 1, label=False)
    b.track('vdd', JA + 14, isd + 3, icp + 1, label=False)       # bridged onto the rail stack's pad (its via3s)
    b.box(M3, isd * G, (JA + 14) * G - 100, (isd + 3) * G, (JA + 14) * G + 100)
    for i in (isv, isd, icn - 1, icp - 1):                 # the straps' columns: no Metal4 routing in the halves
        mark(b, [4], i, JA, i + 2, jtop + 1, 'X')
    return dict(box=(HX, JA + 1, i2, jtop), rows=(rn, rp), isv=isv, isd=isd, icn=icn, icp=icp, y_out=y_out,
                nets=sorted({nn for _, c in seq + seq2 for nn in c.values()} |
                            {u.d for u in nrow + prow} | {u.g for u in nrow + prow} | {u.s for u in nrow + prow}))


OWN_SKIP = ('vdd', 'vss', 'rstb', 'ref', 'div', 'up', 'upb', 'dn', 'dnb')


def as_up(n):
    """The UP side's name of a net (the DN side routes its nets in the UP side's order, so both get the same
    wiring)."""
    if n == 'div':
        return 'ref'
    if n.startswith('dn'):
        return 'up' + n[2:]
    if n.startswith('d_'):
        return 'u_' + n[2:]
    m = {'qd': 'qu', 'qdb': 'qub', 'sbd': 'sbu', 'lqd': 'lqu', 'lqbd': 'lqbu', 'dumd': 'dumu'}
    if n in m:
        return m[n]
    if n.startswith('pd') and n[2:].isdigit():
        return 'pu' + n[2:]
    return n


def half_block(side):
    """One side built and routed in a Block of its own (local origin), so both sides get the same wiring. The
    reset loop's nets go first (the shortest paths)."""
    sb = Block(f'pfd_half_{side}')
    h = build_half(sb, side)
    q = 'qu' if side == 'u' else 'qd'
    first = [f'lqb{side}', f'lq{side}', q, f'{q}b', f'sb{side}', f'{side}_tg', f'{side}_inv']
    own = first + sorted((n for n in h['nets'] if n not in OWN_SKIP and n not in first), key=as_up)
    h['fails'] = sb.route_all(order=own, only=own, box=h['box'])
    # vdd inside the half too (the dummy and2's B pin, the PMOS row to the vdd join), so it mirrors
    h['fails'] += sb.route_all(only=['vdd'], box=h['box'])
    return sb, h


def build_pfd(b, i0=4, j0=4, ports=True, jaxis=None):
    """DN half below the axis, mirrored about it; the UP half above; the reset row on the axis. jaxis: grid row of
    the axis (default: the PFD's bottom on row j0). Returns placement info."""
    sd, hd0 = half_block('d')
    su, hu0 = half_block('u')
    htop = hu0['box'][3]
    if jaxis is None:
        jaxis = j0 + htop - JA + 1
    di = i0 - HX
    dju, C = jaxis - JA, jaxis + JA                  # UP: local row j -> dju + j; DN: j -> C - j
    b.place_sub(sd, di, C, flip=True)
    b.place_sub(su, di, dju)
    for k in [k for k, v in b.occ.items() if v == 'R']:
        del b.occ[k]
    jbot, jtop = C - htop, dju + htop
    mu = lambda j: dju + j
    md = lambda j: C - j
    rows = {'u': [{k: mu(v) for k, v in r['sj'].items()} for r in hu0['rows']],
            'd': [{k: md(v) for k, v in r['sj'].items()} for r in hd0['rows']]}
    # reset row (flipped: vdd at the bottom, vss at the top): R bar's NAND under the latch NANDs, then the AND
    # (mirrored: its pins progress right to left) under Q's fan-out. R bar = NAND(rst, rst): no reset delay
    # inverters since Matt's decision of 2026-12-30 (--rinv 0)
    xs = XS + di * G
    yr = jaxis * G - STD_H // 2
    cells = [('nand2_1', {'A': 'rst', 'B': 'rst', 'Y': 'rstb'}, False),
             ('and2_1', {'A': 'qu', 'B': 'qd', 'X': 'rst'}, True)]
    seq, xe = put_row(b, cells, xs + XRN, yr, True)
    assert xe == xs + XRN + RROW
    isv, isd = hu0['isv'] + di, hu0['isd'] + di
    for yy, i in ((yr, isd), (yr + STD_H, isv)):
        b.box(M1, xe, yy - 220, (isv + 2) * G + 145, yy + 220)     # the rails on under the straps
        rail_stack(b, i, i + 2, yy)
    for net, i in (('vss', isv), ('vdd', isd), ('vss', hu0['icn'] - 1 + di), ('vdd', hu0['icp'] - 1 + di)):
        strap(b, net, i, i + 2, jbot, jtop)
    place_pins(b, seq)
    box = (i0, jbot, hu0['box'][2] + di, jtop)
    info = dict(box=box, jc=jaxis, rows=rows, fails=hd0['fails'] + hu0['fails'])
    jref = int(round((hu0['y_out'] + STD_H // 2) / G))
    b.port('ref', 3, i0, mu(jref), 'left')
    b.port('div', 3, i0, md(jref), 'left')
    if ports:
        for sd_, nets in (('u', ('up', 'upb')), ('d', ('dn', 'dnb'))):
            for net in nets:
                b.port(net, 3, box[2] + 2, rows[sd_][1][net], 'right')
    for net, a in (('vss', hu0['icn'] - 1 + di), ('vdd', hu0['icp'] - 1 + di)):   # supply pins: custom straps' tops
        b.box((50, 2), a * G - 100, jtop * G - 600, (a + 2) * G + 100, jtop * G + 100)
        b.text(4, net, a * G + 480, jtop * G - 250)
    return info


def route_pfd(b, info, extra_skip=()):
    """The halves come routed; then rstb, qu, qd, the reset row, supplies and ports."""
    return info['fails'] + b.route_all(order=['rstb', 'qu', 'qd', 'rst'], skip=extra_skip)


def write_ref(path, src='build/xschem/pfd.spice'):
    open(path, 'w').write(ref_from_xschem(src, 'pfd', REF_PORTS, cdl=CDL))
    print('wrote', path)


if __name__ == '__main__':
    g = globals()
    b = Block(g.get('name', 'pfd'))
    info = build_pfd(b)
    fails = route_pfd(b, info)
    b.fix_min_area()
    b.write(g.get('out', 'layout/pfd.gds'))
    print('route failures:', fails or 'none')
    if g.get('ref', '1') != '0':
        write_ref('layout/ref/pfd.spice')
