#!/usr/bin/env python3
"""Charge pump layout (current steering, replica bias, dummy buffer), IHP SG13G2 decks / CMOS5L, Metal1-Metal4.
First cut by Claude (Anthropic's AI model), 2026-12-29; v2 (Claude, 2026-12-30): C_dum, Cc and Rz / Rz_r moved into
the gap between the core and the amplifiers (Matt's review of 2026-12-29), the height 80.88 -> 57.84 um. Matt reviews.

    tools/osic-mac klayout -b -r layout/gen/charge_pump.py
writes layout/charge_pump.gds (top cell charge_pump) and layout/ref/charge_pump.spice (the LVS reference, derived from
the xschem netlist build/xschem/charge_pump.spice: run xschem netlisting first). Run as charge_pump_v2.py (before the
swap-in), the defaults are build/cp_relayout/charge_pump.gds and build/cp_relayout/charge_pump_ref.spice.

Floorplan (bottom to top, x left to right)
- core column: two NMOS rows (MNS / MNSr in D M M R M M D, then MNR), the NMOS switch row (D UD U UD U R U UD U UD D:
  MNU / MNUD / MNUr, units of 2 x 2.5 um), the PMOS switch row (same pattern, units of 3 x 2 um), two PMOS source
  rows (MPS / MPSr in D M M R M M D). Each matched row is mirror-symmetric about its replica unit.
- right of the core: the two hv amplifiers (dummy buffer and replica amplifier) in rows by well (vapwr tail
  mirrors, the two input pairs in their own wells t / t_r, the output PMOS on vdd, the hv NMOS loads and sinks).
- in the gap between them, above the NMOS source rows: C_dum (NMOS capacitor) 4 um right of the switch rows; Cc
  (metal-finger capacitor, 2 pF) at the right of the gap, 13 columns (6.2 um) from the amplifier rows and about 76 um
  from the switch rows, with a routing keep-out round it; Rz / Rz_r (rppd) above Cc, beside the amplifiers' output rows.
- Cc_r (20 pF) is its own cell, cc_r (layout/gen/cc_r.py): ports cz_r and pb.
- The ideal current sources stay outside: ports nb (I_nref in), tb / tb_r (I_tref out), sb / sb_r (I_sref in).
Supplies: Metal4 straps vdd, vss, vapwr over the rows (pins at their top ends); signal ports on Metal3 / Metal4 at
the block edge.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pfdcp_lib import Block, Unit, fet_row as _fet_row, rppd, mom, strap, ref_from_xschem, G  # noqa: E402

REF_PORTS = ['up', 'upb', 'dn', 'dnb', 'vctrl', 'vdd', 'vapwr', 'vss', 'nb', 'tb', 'sb', 'tb_r', 'sb_r', 'cz_r', 'pb']


_LAST = {}
MUT = globals().get('mut', '')      # mutation test only: 'size' (MPUr 3 -> 4 fingers) or 'swap' (MI2_r gate rep -> dummy)


def fet_row(b, x0, j, segs, sd, gt, **kw):
    """pfdcp_lib.fet_row; j None: stack on the previous row of this column (x0) with room for the tracks."""
    if j is None:
        j = _LAST[x0] + len(sd) + 4
    r = _fet_row(b, x0, j, segs, sd, gt, **kw)
    _LAST[x0] = r['jtop']
    return r


def U(name, kind, wf, l, ng, d, g, s):
    return Unit(name, kind, wf, l, ng, d, g, s)


CDUM_DX = int(globals().get('cdum_dx', 4000))   # C_dum: nm right of the switch rows
CDUM_DJ = int(globals().get('cdum_dj', 3))      # C_dum: active bottom, rows above the NMOS switch row's lowest track
CC_DX = int(globals().get('cc_dx', 13))         # Cc: columns between its right edge and the amplifier rows
CC_DJ = int(globals().get('cc_dj', 3))          # Cc: bottom spine, rows above the NMOS source rows' top tap
RZ_DJ = int(globals().get('rz_dj', 7))          # Rz / Rz_r: rows above Cc's top spine
RZ_DX = int(globals().get('rz_dx', 9))          # Rz: columns left of the amplifier rows


def build_cp(b, i0=4, j0=8, ports=True, cc_cols=80, cc_rows=47):
    """Place and wire-plan the charge pump with its lower-left at grid (i0, j0). Returns a dict of row extents.
    ports='noswitch': no edge ports for up / upb / dn / dnb (the combined cell wires them from the PFD); False: none."""
    x0 = i0 * G
    R = {}
    dn = lambda nm: U(nm, 'nmos', 2, 1, 1, 'vss', 'vss', 'vss')
    # --- NMOS sources: two rows, each D MNS MNS MNSr MNS MNS D + MNR(40)
    j = j0 + 4
    for k in (1, 2):
        us = [dn('dl'), U('MNS', 'nmos', 2, 1, 10, 'y', 'nb', 'vss'), U('MNS', 'nmos', 2, 1, 10, 'y', 'nb', 'vss'),
              U('MNSr', 'nmos', 2, 1, 10, 'yr', 'nb', 'vss'), U('MNS', 'nmos', 2, 1, 10, 'y', 'nb', 'vss'),
              U('MNS', 'nmos', 2, 1, 10, 'y', 'nb', 'vss'), dn('dr'), U('MNR', 'nmos', 2, 1, 40, 'nb', 'nb', 'vss')]
        r = fet_row(b, x0, j, [('vss', us)], ['vss', 'y', 'yr', 'nb'], ['nb', 'vss'])
        R[f'ns{k}'] = r
        j = None
    # --- NMOS switches: D UD U UD U R U UD U UD D, units 2 fingers x 2.5 um, L 0.13
    sw = lambda nm, d, g, s: U(nm, 'nmos', 2.5, 0.13, 2, d, g, s)
    us = [U('dl', 'nmos', 2.5, 0.13, 1, 'vss', 'vss', 'vss')]
    for nm in ('UD', 'U', 'UD', 'U', 'R', 'U', 'UD', 'U', 'UD'):
        us.append({'U': sw('MNU', 'vctrl', 'dn', 'y'), 'UD': sw('MNUD', 'dummy', 'dnb', 'y'),
                   'R': sw('MNUr', 'rep', 'vdd', 'yr')}[nm])
    us.append(U('dr', 'nmos', 2.5, 0.13, 1, 'vss', 'vss', 'vss'))
    r = fet_row(b, x0, j, [('vss', us)], ['y', 'yr', 'vss', 'vctrl', 'dummy', 'rep'], ['dn', 'dnb', 'vdd', 'vss'],
                gap=700)
    R['nsw'] = r
    j = None
    # --- PMOS switches: units 3 fingers x 2 um, L 0.13
    sp = lambda nm, d, g, s: U(nm, 'pmos', 2, 0.13, 3, d, g, s)
    us = [U('dl', 'pmos', 2, 0.13, 1, 'vdd', 'vdd', 'vdd')]
    for nm in ('UD', 'U', 'UD', 'U', 'R', 'U', 'UD', 'U', 'UD'):
        us.append({'U': sp('MPU', 'vctrl', 'upb', 'x'), 'UD': sp('MPUD', 'dummy', 'up', 'x'),
                   'R': U('MPUr', 'pmos', 2, 0.13, 4 if MUT == 'size' else 3, 'rep', 'vss', 'xr')}[nm])
    us.append(U('dr', 'pmos', 2, 0.13, 1, 'vdd', 'vdd', 'vdd'))
    r = fet_row(b, x0, j, [('vdd', us)], ['rep', 'dummy', 'vctrl', 'vdd', 'x', 'xr'], ['up', 'upb', 'vss', 'vdd'],
                gap=700)
    R['psw'] = r
    j = None
    # --- PMOS sources: two rows D MPS MPS MPSr MPS MPS D, 20 fingers 2/0.5 per unit
    dp = lambda nm: U(nm, 'pmos', 2, 0.5, 1, 'vdd', 'vdd', 'vdd')
    for k in (1, 2):
        us = [dp('dl'), U('MPS', 'pmos', 2, 0.5, 20, 'x', 'pb', 'vdd'), U('MPS', 'pmos', 2, 0.5, 20, 'x', 'pb', 'vdd'),
              U('MPSr', 'pmos', 2, 0.5, 20, 'xr', 'pb', 'vdd'), U('MPS', 'pmos', 2, 0.5, 20, 'x', 'pb', 'vdd'),
              U('MPS', 'pmos', 2, 0.5, 20, 'x', 'pb', 'vdd'), dp('dr')]
        r = fet_row(b, x0, j, [('vdd', us)], ['vdd', 'x', 'xr'], ['pb', 'vdd'])
        R[f'ps{k}'] = r
        j = None
    xcore = max(r_['x2'] for r_ in R.values())
    jcore = _LAST[x0]
    # --- hv amplifiers, right of the core
    xa = xcore + 12000
    ia = xa // G
    xa = ia * G
    j = j0 + 4
    hn = lambda nm, l, ng, d, g: U(nm, 'nmosHV', 2, l, ng, d, g, 'vss')
    r = fet_row(b, xa, j, [('vss', [hn('ML1', 2, 10, 'o1a', 'o1a'), hn('ML2', 2, 10, 'o1', 'o1a'),
                                    hn('ML1_r', 2, 10, 'o1a_r', 'o1a_r'), hn('ML2_r', 2, 10, 'o1_r', 'o1a_r')])],
                ['vss', 'o1a', 'o1', 'o1a_r', 'o1_r'], ['o1a', 'o1a_r'])
    R['hl'] = r
    j = None
    r = fet_row(b, xa, j, [('vss', [hn('MSR', 1, 10, 'sb', 'sb'), hn('MS', 1, 10, 'dummy', 'sb'),
                                    hn('MSR_r', 1, 20, 'sb_r', 'sb_r'), hn('MS_r', 1, 20, 'pb', 'sb_r')])],
                ['vss', 'sb', 'dummy', 'sb_r', 'pb'], ['sb', 'sb_r'])
    R['hs1'] = r
    j = None
    r = fet_row(b, xa, j, [('vss', [hn('MSR_r', 1, 20, 'sb_r', 'sb_r'), hn('MS_r', 1, 20, 'pb', 'sb_r')])],
                ['vss', 'sb_r', 'pb'], ['sb_r'])
    R['hs2'] = r
    j = None
    hp = lambda nm, l, ng, d, g, s: U(nm, 'pmosHV', 2, l, ng, d, g, s)
    r = fet_row(b, xa, j, [('vapwr', [hp('MTR', 1, 20, 'tb', 'tb', 'vapwr'), hp('MT', 1, 20, 't', 'tb', 'vapwr'),
                                      hp('MTR_r', 1, 10, 'tb_r', 'tb_r', 'vapwr'),
                                      hp('MT_r', 1, 10, 't_r', 'tb_r', 'vapwr')])],
                ['vapwr', 'tb', 't', 'tb_r', 't_r'], ['tb', 'tb_r'])
    R['ht'] = r
    j = None
    r = fet_row(b, xa, j, [('t', [hp('MI1', 0.45, 20, 'o1a', 'dummy', 't'), hp('MI2', 0.45, 20, 'o1', 'vctrl', 't')]),
                           ('t_r', [hp('MI1_r', 1, 10, 'o1a_r', 'vctrl', 't_r'),
                                    hp('MI2_r', 1, 10, 'o1_r', 'dummy' if MUT == 'swap' else 'rep', 't_r')])],
                ['t', 'o1a', 'o1', 't_r', 'o1a_r', 'o1_r'], ['dummy', 'vctrl', 'rep'])
    R['hi'] = r
    j = None
    r = fet_row(b, xa, j, [('vdd', [hp('MO', 0.45, 25, 'dummy', 'o1', 'vdd'), hp('MO_r', 0.45, 50, 'pb', 'o1_r', 'vdd')])],
                ['vdd', 'dummy', 'pb'], ['o1', 'o1_r'])
    R['ho1'] = r
    j = None
    r = fet_row(b, xa, j, [('vdd', [hp('MO_r', 0.45, 50, 'pb', 'o1_r', 'vdd')])], ['vdd', 'pb'], ['o1_r'])
    R['ho2'] = r
    j = None
    jamp = _LAST[xa]
    xamp = max(R[k]['x2'] for k in ('hl', 'hs1', 'hs2', 'ht', 'hi', 'ho1', 'ho2'))
    # --- passives in the gap between the core and the amplifiers (v2, Matt 2026-12-29): C_dum right of the switch
    # rows, Cc (metal fingers) at the right of the gap beside the switch-row band, at least 70 um from the switch rows
    # and 6 um from the amplifiers' rows, Rz / Rz_r above Cc beside the amplifiers' output rows (o1, o1_r short)
    xsw = max(R['nsw']['x2'], R['psw']['x2'])
    icd = -(-(xsw + CDUM_DX) // G)
    r = fet_row(b, icd * G, R['nsw']['jbot'] + CDUM_DJ, [('vss', [U('Cdum', 'nmos', 8.75, 5, 4, 'vss', 'dummy', 'vss')])],
                ['vss'], ['dummy'])
    R['cdum'] = r
    ic = ia - CC_DX - cc_cols                      # Cc's right edge CC_DX columns left of the amplifier rows
    jc = R['ns2']['jtop'] + CC_DJ
    area = mom(b, ic * G, jc, cc_cols, cc_rows, 'cz', 'dummy')
    R['cc'] = dict(x1=ic * G, x2=(ic + cc_cols) * G, jtop=jc + cc_rows, area=area)
    # keep-out round Cc: no other net's Metal3 in the 2 rows above / below its spines, no Metal2 / Metal4 in the 3
    # columns left of its fingers (between the spines), so vctrl / rep / o1 do not run alongside cz or dummy
    for i in range(ic - 5, ic + cc_cols + 3):
        for jj in (jc - 2, jc - 1, jc + cc_rows + 1, jc + cc_rows + 2):
            b.occ.setdefault((3, i, jj), 'X')
    for i in range(ic - 3, ic):
        for jj in range(jc + 1, jc + cc_rows):
            for L in (2, 4):
                b.occ.setdefault((L, i, jj), 'X')
    j = jc + cc_rows + RZ_DJ
    ir = ia - RZ_DX
    rppd(b, ir * G, j * G, 1, 7.5, 'o1', 'cz', j - 2, j + 20)
    rppd(b, (ir - 7) * G, j * G, 1, 3.66, 'o1_r', 'cz_r', j - 2, j + 12)
    R['rz'] = dict(x1=(ir - 9) * G, x2=(ir + 2) * G, jtop=j + 21)
    jtop = max(R['rz']['jtop'], R['cc']['jtop'], R['cdum']['jtop'], jcore) + 4
    jtop = max(jtop, jamp + 2)
    itop = xamp // G + 6
    # --- supply straps (Metal4)
    jb = j0
    strap(b, 'vss', i0 + 2, i0 + 5, jb, jtop)
    strap(b, 'vdd', i0 + 9, i0 + 12, jb, jtop)
    strap(b, 'vss', ia + 2, ia + 5, jb, jtop)
    strap(b, 'vdd', ia + 9, ia + 12, jb, jtop)
    strap(b, 'vapwr', ia + 16, ia + 19, jb, jtop)
    R['straps'] = dict(vss=[(i0 + 2, i0 + 5), (ia + 2, ia + 5)], vdd=[(i0 + 9, i0 + 12), (ia + 9, ia + 12)],
                       vapwr=[(ia + 16, ia + 19)])
    R['box'] = (i0, j0, itop, jtop)
    if ports:
        # signal ports along the top edge (Metal4), the PFD drives on the left edge (Metal3)
        jp = jtop + 2
        top_ports = ['vctrl', 'nb', 'pb', 'cz_r', 'tb', 'sb', 'tb_r', 'sb_r']
        ip = ia + 24
        for k, n in enumerate(top_ports):
            b.port(n, 4, ip + 4 * k, jp, 'top')
        for n in (('up', 'upb', 'dn', 'dnb') if ports is True else ()):
            jr = {'up': R['psw']['gj']['up'], 'upb': R['psw']['gj']['upb'],
                  'dn': R['nsw']['gj']['dn'], 'dnb': R['nsw']['gj']['dnb']}[n]
            b.port(n, 3, i0 - 3, jr, 'left')
        for n, (a, _) in (('vss', R['straps']['vss'][0]), ('vdd', R['straps']['vdd'][0]),
                          ('vapwr', R['straps']['vapwr'][0])):
            b.box((50, 2), a * G - 100, jtop * G - 600, (a + 3) * G + 100, jtop * G + 100)
            b.text(4, n, a * G + 700, jtop * G - 250)
    return R


ORDER = ['up', 'upb', 'dn', 'dnb', 'x', 'xr', 'y', 'yr', 'rep', 'vctrl', 'dummy', 'pb', 'nb', 'o1', 'o1_r', 'o1a',
         'o1a_r', 't', 't_r', 'tb', 'tb_r', 'sb', 'sb_r', 'cz', 'cz_r', 'vss', 'vdd', 'vapwr']


def write_ref(path, src='build/xschem/charge_pump.spice'):
    txt = ref_from_xschem(src, 'charge_pump', REF_PORTS,
                          drop=[r'I_\w+', r'Cc', r'Cc_r'])
    open(path, 'w').write(txt)
    print('wrote', path)


if __name__ == '__main__':
    g = globals()
    v2 = os.path.basename(__file__).startswith('charge_pump_v2')      # before the swap-in: write under build/ only
    out = g.get('out', 'build/cp_relayout/charge_pump.gds' if v2 else 'layout/charge_pump.gds')
    b = Block(g.get('name', 'charge_pump'))
    R = build_cp(b)
    fails = b.route_all(order=ORDER)
    b.fix_min_area()
    b.write(out)
    print('route failures:', fails or 'none')
    print('Cc metal-finger area', f"{R['cc']['area']:.0f} um2")
    if g.get('dump'):
        for n in g.get('dump').split(','):
            if n in b.paths:
                for pth in b.paths[n]:
                    segs = [pth[0]] + [q for a, q, c in zip(pth, pth[1:], pth[2:]) if not (a[0] == q[0] == c[0] and (a[1] == q[1] == c[1] or a[2] == q[2] == c[2]))] + [pth[-1]]
                    print('P', n, segs)
        for k, v in R.items():
            if isinstance(v, dict):
                print('R', k, {kk: vv for kk, vv in v.items() if kk in ('x1', 'x2', 'ybot', 'ytop', 'jtop', 'jbot', 'area')})
            else:
                print('R', k, v)
    if g.get('ref', '1') != '0':
        write_ref(g.get('refout', 'build/cp_relayout/charge_pump_ref.spice' if v2 else 'layout/ref/charge_pump.spice'))
