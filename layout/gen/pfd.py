#!/usr/bin/env python3
"""PFD layout: Matt's latch PFD and make-before-break switch drivers (xschem/pfd.sch), IHP SG13G2 decks / CMOS5L.
First cut by Claude (Anthropic's AI model), 2026-12-29; Matt reviews.

    tools/osic-mac klayout -b -r layout/gen/pfd.py
writes layout/pfd.gds (top cell pfd) and layout/ref/pfd.spice (LVS reference from build/xschem/pfd.spice).

Floorplan: two halves, one per side (UP: ref, latch, AND drivers; DN: div, latch, OR drivers), built by the same
code and routed each inside its own box, so the two turn-off paths see the same wiring and neighbours (the only
difference is the AND / OR gate cell). The DN half sits below, the UP half above, translated copies (same
orientation). Between them the reset row: AND(qu, qd), 2 inv_1, the reset NAND; rstb goes up and down the same
distance to the two latch NANDs. Each half: one standard-cell row (inv_1 x5, nand2 set pulse, NAND latch, two output
inv_1, dummy and2, inv_1, then per switch gate 2 inv_1 + and2 / or2), the vss / vdd straps, then the custom
transistors (transmission gate, taper stage 1 2/4 um, last stage 7/15 um) in an NMOS row and a PMOS row at the right
edge, where the charge pump's switches are (the tapers next to their switches).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pfdcp_lib import Block, Unit, fet_row, std_cell, strap, ref_from_xschem, STD, STD_H, G, M1, VIA, M2, M3  # noqa

MUT = globals().get('mut', '')      # LVS mutation test: 'size' (UP last-stage PMOS 6 -> 7 fingers) or 'swap'
REF_PORTS = ['ref', 'div', 'up', 'upb', 'dn', 'dnb', 'vdd', 'vss']
CDL = os.path.join(os.environ["PDK_ROOT"], "ihp-sg13g2/libs.ref/sg13g2_stdcell/cdl/sg13g2_stdcell.cdl")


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


def build_half(b, hx, hy, side):
    """One PFD side with its lower-left at grid (hx, hy). side 'u' (ref, AND, up/upb) or 'd' (div, OR, dn/dnb).
    Returns dict(box=(i1, j1, i2, j2), out={net: track row}, rstb=node, q=net)."""
    clk, a, bb, gate = ('ref', 'up', 'upb', 'and2_1') if side == 'u' else ('div', 'dn', 'dnb', 'or2_1')
    q, qb = ('qu', 'qub') if side == 'u' else ('qd', 'qdb')
    s = side
    # custom transistor rows (right): NMOS row, PMOS row above; the std row level with the NMOS row's top
    jn = hy + 8
    seq = []
    xs = hx * G
    y0 = (hy + 12) * G                    # std row bottom (VSS rail)
    order = [('inv_1', {'A': clk, 'Y': f'p{s}0'})] + \
        [('inv_1', {'A': f'p{s}{k - 1}', 'Y': f'p{s}{k}'}) for k in range(1, 5)] + \
        [('nand2_1', {'A': clk, 'B': f'p{s}4', 'Y': f'sb{s}'}),
         ('nand2_1', {'A': f'sb{s}', 'B': f'lqb{s}', 'Y': f'lq{s}'}),
         ('nand2_1', {'A': 'rstb', 'B': f'lq{s}', 'Y': f'lqb{s}'} if not (MUT == 'swap' and s == 'd') else
          {'A': f'lq{s}', 'B': 'rstb', 'Y': f'lqb{s}'}),
         ('inv_1', {'A': f'lqb{s}', 'Y': q}), ('inv_1', {'A': f'lq{s}', 'Y': qb}),
         ('and2_1', {'A': qb, 'B': 'vdd', 'X': f'dum{s}'}),
         ('inv_1', {'A': q, 'Y': f'{s}_inv'})]
    for out, inp in ((a, f'{s}_tg'), (bb, f'{s}_inv')):
        order += [('inv_1', {'A': inp, 'Y': f'{out}_d0'}), ('inv_1', {'A': f'{out}_d0', 'Y': f'{out}_d1'}),
                  (gate, {'A': inp, 'B': f'{out}_d1', 'X': f'{out}_g'})]
    x = xs
    for cell, conn in order:
        pts = std_cell(b, cell, x, y0)
        seq.append((pts, conn))
        x += STD[cell][0]
    xend = x
    # straps right of the std row; the Metal1 rails run on into them
    i_s = xend // G + 3
    for yr, net, (c1, c2) in ((y0, 'vss', (i_s, i_s + 2)), (y0 + STD_H, 'vdd', (i_s + 5, i_s + 7))):
        b.box(M1, xend, yr - 220, (i_s + 8) * G, yr + 220)
        for i in range(c1, c2 + 1):
            xv = i * G
            for L in (1, 2, 3):
                b.box(VIA[L], xv - 95, yr - 95, xv + 95, yr + 95)
        b.box(M2, c1 * G - 145, yr - 145, c2 * G + 145, yr + 145)
        b.box(M3, c1 * G - 145, yr - 145, c2 * G + 145, yr + 145)
        b.block_rect([2, 3], c1 * G, yr - 145, c2 * G, yr + 145, margin=1)
    b.block_rect([2, 3], xend, y0 - 300, (i_s + 8) * G, y0 + 300, margin=0)
    b.block_rect([2, 3], xend, y0 + STD_H - 300, (i_s + 8) * G, y0 + STD_H + 300, margin=0)
    place_pins(b, seq)
    # custom devices: NMOS row, PMOS row
    xd = (i_s + 10) * G
    ic = i_s + 11                      # the custom rows' own straps
    n = lambda nm, w, ng, d, g, s_: Unit(nm, 'nmos', w, 0.13, ng, d, g, s_)
    p = lambda nm, w, ng, d, g, s_: Unit(nm, 'pmos', w, 0.13, ng, d, g, s_)
    nrow = [n(f'TGn{s}', 0.74, 1, f'{s}_tg', 'vdd', q), n(f'T1{a}n', 2, 1, f'{a}_t1', f'{a}_g', 'vss'),
            n(f'T1{bb}n', 2, 1, f'{bb}_t1', f'{bb}_g', 'vss'), n(f'L{a}n', 3.5, 2, a, f'{a}_t1', 'vss'),
            n(f'L{bb}n', 3.5, 2, bb, f'{bb}_t1', 'vss')]
    prow = [p(f'TGp{s}', 1.12, 1, f'{s}_tg', 'vss', q), p(f'T1{a}p', 2, 2, f'{a}_t1', f'{a}_g', 'vdd'),
            p(f'T1{bb}p', 2, 2, f'{bb}_t1', f'{bb}_g', 'vdd'), p(f'L{a}p', 2.5, 7 if (MUT == 'size' and s == 'u') else 6, a, f'{a}_t1', 'vdd'),
            p(f'L{bb}p', 2.5, 6, bb, f'{bb}_t1', 'vdd')]
    sd = ['vss', f'{s}_tg', q, f'{a}_t1', f'{bb}_t1', a, bb]
    rn = fet_row(b, xd, jn, [('vss', nrow)], sd, ['vdd', f'{a}_g', f'{bb}_g', f'{a}_t1', f'{bb}_t1'], gap=700)
    jp = rn['jtop'] + len(sd) + 5
    sdp = ['vdd', f'{s}_tg', q, f'{a}_t1', f'{bb}_t1', a, bb]
    rp = fet_row(b, xd, jp, [('vdd', prow)], sdp, ['vss', f'{a}_g', f'{bb}_g', f'{a}_t1', f'{bb}_t1'], gap=700)
    jtop = rp['jtop'] + 2
    strap(b, 'vss', i_s, i_s + 2, hy, jtop)
    strap(b, 'vdd', i_s + 5, i_s + 7, hy, jtop)
    strap(b, 'vss', ic, ic + 2, hy, jtop)
    strap(b, 'vdd', ic + 5, ic + 7, hy, jtop)
    i2 = max(rn['x2'], rp['x2']) // G + 3
    return dict(box=(hx, hy, i2, jtop), rows=(rn, rp), xend=xend, istrap=i_s, ic=ic,
                nets=sorted({nn for _, c in seq for nn in c.values()} |
                            {u.d for u in nrow + prow} | {u.g for u in nrow + prow} | {u.s for u in nrow + prow}))


OWN_SKIP = ('vdd', 'vss', 'rstb', 'ref', 'div', 'up', 'upb', 'dn', 'dnb')


def half_block(side):
    """One side built and routed in a Block of its own (local origin), so both sides get the same wiring."""
    sb = Block(f'pfd_half_{side}')
    h = build_half(sb, 6, 4, side)
    own = [n for n in h['nets'] if n not in OWN_SKIP]
    h['fails'] = sb.route_all(order=own, only=own, box=h['box'])
    return sb, h


def _moved(h, di, mj):
    """The half's info with grid rows mapped by mj and columns shifted by di."""
    i1, j1, i2, j2 = h['box']
    ja, jb = sorted((mj(j1), mj(j2)))
    rows = [dict(r, sj={k: mj(v) for k, v in r['sj'].items()}) for r in h['rows']]
    return dict(h, box=(i1 + di, ja, i2 + di, jb), rows=rows, istrap=h['istrap'] + di, ic=h['ic'] + di)


def build_pfd(b, i0=4, j0=4, ports=True, gap=12):
    """DN half at the bottom, mirrored about the x axis (its custom rows and latch face the middle), the reset row in
    the middle, the UP half above: the two sides are mirror images about the reset row, built and routed by the
    same code. Returns placement info (grid boxes, the output tracks, the straps)."""
    sd, hd0 = half_block('d')
    su, hu0 = half_block('u')
    di = i0
    C = j0 + hd0['box'][3]                           # DN: local row j -> C - j
    jr = C - hd0['box'][1] + gap // 2                # reset row bottom (grid row)
    dj = jr + 8 + gap // 2 - hu0['box'][1]           # UP: local row j -> dj + j
    b.place_sub(sd, di, C, flip=True)
    b.place_sub(su, di, dj)
    hd = _moved(hd0, di, lambda j: C - j)
    hu = _moved(hu0, di, lambda j: dj + j)
    # reset row: and2 (qu, qd) -> inv -> inv -> nand2(rst, rdl1) = rstb; placed under the latch NANDs
    yr = jr * G
    xr0 = (i0 + 6) * G + (STD['inv_1'][0] * 5 + STD['nand2_1'][0] * 2)   # x of the latch reset NAND (xlt)
    xr = xr0 - STD['and2_1'][0] - 2 * STD['inv_1'][0]
    xr = (xr // G) * G
    seq = []
    for cell, conn in (('and2_1', {'A': 'qu', 'B': 'qd', 'X': 'rst'}), ('inv_1', {'A': 'rst', 'Y': 'rdl0'}),
                       ('inv_1', {'A': 'rdl0', 'Y': 'rdl1'}), ('nand2_1', {'A': 'rst', 'B': 'rdl1', 'Y': 'rstb'})):
        pts = std_cell(b, cell, xr, yr)
        seq.append((pts, conn))
        xr += STD[cell][0]
    # rails of the reset row: Metal1 on to the straps of the halves' column
    i_s = hd['istrap']
    for yy, net, (c1, c2) in ((yr, 'vss', (i_s, i_s + 2)), (yr + STD_H, 'vdd', (i_s + 5, i_s + 7))):
        b.box(M1, xr, yy - 220, (i_s + 8) * G, yy + 220)
        for i in range(c1, c2 + 1):
            for L in (1, 2, 3):
                b.box(VIA[L], i * G - 95, yy - 95, i * G + 95, yy + 95)
        b.box(M2, c1 * G - 145, yy - 145, c2 * G + 145, yy + 145)
        b.box(M3, c1 * G - 145, yy - 145, c2 * G + 145, yy + 145)
        b.block_rect([2, 3], xr, yy - 300, (i_s + 8) * G, yy + 300, margin=0)
    for c in (i_s, hd['ic']):
        strap(b, 'vss', c, c + 2, hd['box'][3], hu['box'][1])
        strap(b, 'vdd', c + 5, c + 7, hd['box'][3], hu['box'][1])
    place_pins(b, seq)
    info = dict(d=hd, u=hu, box=(i0, j0, max(hd['box'][2], hu['box'][2]), hu['box'][3]), jr=jr,
                fails=hd0['fails'] + hu0['fails'])
    b.port('ref', 3, i0, hu['box'][1] + 14, 'left')
    b.port('div', 3, i0, hd['box'][3] - 14, 'left')
    if ports:
        for h, nets in ((hu, ('up', 'upb')), (hd, ('dn', 'dnb'))):
            rn, rp = h['rows']
            for net in nets:
                b.port(net, 3, info['box'][2] + 2, rp['sj'][net], 'right')
    jt = hu['box'][3]                                        # supply pins: the top ends of the custom rows' straps
    for net, a in (('vss', hu['ic']), ('vdd', hu['ic'] + 5)):
        b.box((50, 2), a * G - 100, jt * G - 600, (a + 2) * G + 100, jt * G + 100)
        b.text(4, net, a * G + 480, jt * G - 250)
    return info


def route_pfd(b, info, extra_skip=()):
    """The halves come routed; then rstb, qu, qd, the reset row, supplies and ports."""
    return info['fails'] + b.route_all(order=['rstb', 'qu', 'qd', 'rst', 'rdl0', 'rdl1'], skip=extra_skip)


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
