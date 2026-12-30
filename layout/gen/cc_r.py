#!/usr/bin/env python3
"""Cc_r, the replica amplifier's compensation capacitor, as its own cell cc_r (IHP SG13G2 decks / CMOS5L, Metal1-4).
Layout by Claude (Anthropic's AI model), 2026-12-30, for Matt to review.

Matt's choice (2026-12-30): an NMOS capacitor sg13_lv_nmos, gate on pb, source / drain on cz_r, body on vss,
W 5 um, L 2 um, m 480 (4 800 um2 of gate, about 20 pF at ss, 51 pF at ff).

    tools/osic-mac klayout -b -r layout/gen/cc_r.py [-rd shape=strip10|square10|strip|square] [-rd out=...] [-rd refout=...]

writes layout/cc_r.gds (top cell cc_r) and layout/ref/cc_r.spice (the LVS reference). Matt's choice (2026-12-30):
shape strip10, 10 um fingers (240 x 10 / 2 um, the same total W and L; the default).
Rows of 20-finger units (fingers 5 / 2 um, as the schematic's W and L), every source / drain strip down to a cz_r
Metal3 track below its row, the gates joined by a poly bar above the row and up to a pb Metal3 track, a ptap strip
on top of each row (vss). Metal4 straps (pb, cz_r, vss) cross every row; the pins are at the straps' bottom ends.
shape=strip10 (default): 3 rows of 4 units of 10 um fingers; shape=strip: 6 rows of 4 units, wide and low, to sit along the top edge of the charge pump with its pins
facing the charge pump's cz_r / pb ports; shape=square: 12 rows of 2 units.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pfdcp_lib import Block, Unit, fet_row, strap, G  # noqa: E402

SHAPES = {'strip': (6, 4, 20), 'square': (12, 2, 20),     # rows, units per row, fingers per unit (480 fingers, 20 pF)
          'strip10': (3, 4, 20), 'square10': (6, 2, 20),  # the same with 10 um fingers (fw=10: 240 fingers, 20 pF)
          'strip30': (4, 5, 18)}                          # 30 pF (Matt, 2026-12-30): 360 x 10 / 2 um (relayout, Claude)
SHAPE = globals().get('shape', 'strip30')         # Matt, 2026-12-30: Cc_r 30 pF, 10 um fingers (360 x 10 / 2 um)
FW = float(globals().get('fw', 10 if SHAPE.endswith(('10', '30')) else 5))
L = 2
NFU = SHAPES[SHAPE][2]
MUT = globals().get('mut', '')                     # LVS mutation test: 'size' (one unit 21 fingers), 'swap' (one unit's gate on vss)


def build(b, shape='strip', i0=4, j0=4):
    nrow, upr, _ = SHAPES[shape]
    x0 = i0 * G
    j = j0 + 1
    rows = []
    for r in range(nrow):
        us = [Unit('MCcr', 'nmos', FW, L, NFU + (1 if (MUT == 'size' and r == 0 and k == 0) else 0), 'cz_r',
                   'vss' if (MUT == 'swap' and r == 0 and k == 0) else 'pb', 'cz_r') for k in range(upr)]
        row = fet_row(b, x0, j, [('vss', us)], ['cz_r'], ['pb', 'vss'] if (MUT == 'swap' and r == 0) else ['pb'])
        rows.append(row)
        j = row['jtop'] + 3                        # next row's cz_r track one empty row above this row's tap track
    x2 = max(r_['x2'] for r_ in rows)
    jtop = rows[-1]['jtop'] + 2
    jb = j0 - 2
    i2 = -(-x2 // G)
    # Metal4 straps across every row: (vss, cz_r, pb) at the left end, the middle and the right end. The pb gate
    # tracks span from the first to the last unit's gate centre, so the pb straps sit inside that range.
    gl = min(info[1] for info in rows[0]['info'])
    gr = max(info[2] for info in rows[0]['info'])
    uw = (gr - gl) // upr
    ipl = (gl + uw // 2) // G + 1                  # first unit's centre column
    ipr = (gr - uw // 2) // G - 4
    im = (ipl + ipr) // 2
    plan = [('vss', i0 + 1), ('cz_r', i0 + 6), ('pb', ipl + 1),
            ('pb', im - 1), ('cz_r', im + 5), ('vss', im + 10),
            ('pb', ipr - 1), ('cz_r', i2 - 10), ('vss', i2 - 4)]
    straps = {}
    for net, i in plan:
        strap(b, net, i, i + 3, jb, jtop)
        straps.setdefault(net, []).append(i)
    # pins: the bottom end of the first strap of each net (Metal4 pin + label), as the charge pump's supply pins
    for net, ii in straps.items():
        a = ii[0] if net != 'pb' else ii[1]
        b.box((50, 2), a * G - 100, jb * G - 100, (a + 3) * G + 100, jb * G + 600)
        b.text(4, net, a * G + 700, jb * G + 250)
    return dict(rows=rows, box=(i0, jb, i2, jtop), straps=straps)


def write_ref(path):
    w = FW * NFU * SHAPES[SHAPE][0] * SHAPES[SHAPE][1]
    txt = (f"* cc_r: LVS reference (layout/gen/cc_r.py): NMOS capacitor, gate pb, S/D cz_r, body vss, {int(w / FW)} fingers of {FW:g} / {L} um\n"
           ".subckt cc_r cz_r pb vss\n"
           f"MCcr cz_r pb cz_r vss sg13_lv_nmos W={w:.4f}u L={L:.4f}u\n.ends\n")
    open(path, 'w').write(txt)
    print('wrote', path)


if __name__ == '__main__':
    g = globals()
    b = Block(g.get('name', 'cc_r'))
    R = build(b, SHAPE)
    fails = b.route_all()
    b.fix_min_area()
    b.write(g.get('out', 'layout/cc_r.gds'))
    print('route failures:', fails or 'none')
    nf = sum(u.ng for u in b.devices)
    print(f'shape {SHAPE}: {nf} fingers of {FW} um, gate area {nf * FW * L:.0f} um2')
    if g.get('ref', '1') != '0':
        write_ref(g.get('refout', 'layout/ref/cc_r.spice'))
