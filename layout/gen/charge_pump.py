#!/usr/bin/env python3
"""Charge pump layout (current steering, replica bias, dummy buffer), IHP SG13G2 decks / CMOS5L, Metal1-Metal4.
First cut by Claude (Anthropic's AI model), 2026-12-29; v2 (Claude, 2026-12-30): C_dum, Cc and Rz / Rz_r moved into
the gap between the core and the amplifiers (Matt's review of 2026-12-29). v3 (Claude, 2026-12-30, after Matt's
schematic change of the same day): the bias comes from bias B (icp_ref, hv_ref), the mirrors are 2/4 um, MNS / MNSr
carry the 2-bit trim; 246.82 x 57.84 -> 282.79 x 100.56 um. Matt reviews (layout/charge_pump_notes.md).

    tools/osic-mac klayout -b -r layout/gen/charge_pump.py      [-rd mut=size|swap|trim]
writes layout/charge_pump.gds (top cell charge_pump) and layout/ref/charge_pump.spice (the LVS reference, derived from
the xschem netlist build/xschem/charge_pump.spice: run xschem netlisting first).

Floorplan (bottom to top, x left to right)
- core column, bottom: the lv mirror array, 5 rows of 2/4 um NMOS fingers (MNR, MNS and its trim groups, MNSr and
  its groups), rows A B C B A, each row mirror-symmetric about one axis, an MNSdum finger at each row end; the odd
  MNSr finger at the centre of row C. Above it the trim-switch row (MSW0 / MSW1 / MSWr0 / MSWr1, 2/0.13 um, no
  dummies), then the NMOS switch row (D UD U UD U R U UD U UD D: MNU / MNUD / MNUr), the PMOS switch row (same
  pattern) and the two PMOS source rows (MPS / MPSr in D M M R M M D), all centred on the same axis.
- right of the core: the two hv amplifiers (dummy buffer and replica amplifier) in rows by well (vapwr tail
  mirrors, the two input pairs in their own wells t / t_r, the output PMOS on vdd, the hv NMOS loads), then above
  them the hv mirror array, 7 rows of 2/4 um hv NMOS fingers (MHR, MS, MS_r, MTS, MTS_r), rows 1 2 3 4 3 2 1,
  each mirror-symmetric, an MHdum finger at each row end.
- in the gap: C_dum (NMOS capacitor) beside the switch rows; Cc (metal-finger capacitor, 2 pF) at the right of the
  gap; Rz / Rz_r (rppd) beside the amplifiers' output rows.
- Cc_r (30 pF) is its own cell, cc_r (layout/gen/cc_r.py): ports cz_r and pb.
Supplies: Metal4 straps vdd, vss, vapwr over the rows (pins at their top ends); signal ports on Metal3 / Metal4 at
the block edge (vctrl, icp_ref, hv_ref, icp_trim0, icp_trim1, pb, cz_r on Metal4 at the top edge).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pfdcp_lib import Block, Unit, fet_row as _fet_row, rppd, mom, strap, ref_from_xschem, G  # noqa: E402

REF_PORTS = ['up', 'upb', 'dn', 'dnb', 'vctrl', 'vdd', 'vapwr', 'vss', 'icp_ref', 'hv_ref', 'icp_trim0', 'icp_trim1',
             'cz_r', 'pb']
TOP_PORTS = ['vctrl', 'icp_ref', 'hv_ref', 'icp_trim0', 'icp_trim1', 'pb', 'cz_r']

MUT = globals().get('mut', '')      # mutation test only: 'size' (MPUr 3 -> 4 fingers), 'swap' (MI2_r gate rep -> dummy),
                                    # 'trim' (one MNSr2 finger's source tsr0 -> tsr1)


def U(name, kind, wf, l, ng, d, g, s):
    return Unit(name, kind, wf, l, ng, d, g, s)


CDUM_DX = int(globals().get('cdum_dx', 4000))   # C_dum: nm right of the switch rows
CDUM_DJ = int(globals().get('cdum_dj', 3))      # C_dum: active bottom, rows above the NMOS switch row's lowest track
CC_DX = int(globals().get('cc_dx', 13))         # Cc: columns between its right edge and the amplifier rows
CC_DJ = int(globals().get('cc_dj', 3))          # Cc: bottom spine, rows above the lv mirror array's top tap
RZ_DJ = int(globals().get('rz_dj', 7))          # Rz / Rz_r: rows above Cc's top spine
RZ_DX = int(globals().get('rz_dx', 9))          # Rz: columns left of the amplifier rows

# --- lv NMOS mirror array (2026-12-30, bias from bias B): MNR (diode on icp_ref), MNS (68 + 8 + 16) and MNSr (17 + 2 + 4),
# all 2/4 um fingers. Five rows, each mirror-symmetric about one vertical axis, rows 1 / 5 and 2 / 4 the same, so every
# device's centroid is the array's centre (common centroid in x and y); MNSr's odd finger is the centre unit of row 3.
# A half row is listed from the outer end to the axis; a dummy finger at each row end. Units: one pcell each.
LV = {'MNS': ('y', 'icp_ref', 'vss'), 'MNS8': ('y', 'icp_ref', 'ts0'), 'MNS16': ('y', 'icp_ref', 'ts1'),
      'MNSr': ('yr', 'icp_ref', 'vss'), 'MNSr2': ('yr', 'icp_ref', 'tsr0'), 'MNSr4': ('yr', 'icp_ref', 'tsr1'),
      'MNR': ('icp_ref', 'icp_ref', 'vss'), 'MNSdum': ('vss', 'vss', 'vss')}
LV_A = [('MNS', 4), ('MNS16', 1), ('MNSr', 2), ('MNS', 3), ('MNS8', 1), ('MNR', 1), ('MNS16', 1)]
LV_B = [('MNS16', 1), ('MNS', 3), ('MNR', 1), ('MNSr', 2), ('MNS', 4), ('MNS16', 1), ('MNS8', 1)]
LV_C = [('MNS', 3), ('MNSr4', 1), ('MNS', 3), ('MNSr2', 1), ('MNSr4', 1)]
LV_ROWS = [(LV_A, []), (LV_B, []), (LV_C, [('MNSr', 1)]), (LV_B, []), (LV_A, [])]       # bottom to top
# --- hv NMOS mirror array: MHR (diode on hv_ref) and its sinks MS 25 (dummy), MS_r 100 (pb), MTS 20 (tb), MTS_r 1 (tb_r),
# all hv 2/4 um. Seven rows, rows k and 8 - k the same, each mirror-symmetric; MS's odd finger is the array's centre
# finger (row 4), MTS_r's single finger sits left of it with a dummy finger mirroring it on the right.
HV = {'MS_r': ('pb', 'hv_ref', 'vss'), 'MS': ('dummy', 'hv_ref', 'vss'), 'MTS': ('tb', 'hv_ref', 'vss'),
      'MTS_r': ('tb_r', 'hv_ref', 'vss'), 'MHR': ('hv_ref', 'hv_ref', 'vss'), 'MHdum': ('vss', 'vss', 'vss')}
HV_1 = [('MS_r', 4), ('MTS', 1), ('MS_r', 4), ('MS', 1)]
HV_2 = [('MS_r', 3), ('MTS', 1), ('MS_r', 3), ('MS', 1), ('MS_r', 2), ('MTS', 1)]
HV_3 = [('MS_r', 3), ('MTS', 1), ('MS_r', 3), ('MHR', 1), ('MS', 1), ('MS_r', 2), ('MTS', 1)]
HV_4 = [('MS', 3), ('MS_r', 2), ('MS', 3), ('MHR', 2)]
HV_ROWS = [(HV_1, None), (HV_2, None), (HV_3, None), (HV_4, [('MTS_r', 1), ('MS', 1), ('MHdum', 1)]),
           (HV_3, None), (HV_2, None), (HV_1, None)]


def count_fingers(rows, extra_end=('MNSdum', 'MHdum')):
    n = {}
    for half, mid in rows:
        for nm, k in half:
            n[nm] = n.get(nm, 0) + 2 * k
        for nm, k in (mid or []):
            n[nm] = n.get(nm, 0) + k
    return n


assert {k: v for k, v in count_fingers(LV_ROWS).items()} == {'MNS': 68, 'MNS16': 16, 'MNSr': 17, 'MNS8': 8, 'MNR': 8,
                                                             'MNSr4': 4, 'MNSr2': 2}, count_fingers(LV_ROWS)
assert count_fingers(HV_ROWS) == {'MS_r': 100, 'MTS': 20, 'MS': 25, 'MHR': 8, 'MTS_r': 1, 'MHdum': 1}, count_fingers(HV_ROWS)


def mirror_units(half, mid, table, kind, dummy, mutate=None):
    """Units of one row: dummy, half (outer -> axis), mid, half mirrored, dummy. mutate(name, k, d, g, s) -> (d, g, s)."""
    seq = [(dummy, 1)] + list(half) + list(mid or []) + list(reversed(half)) + [(dummy, 1)]
    us = []
    for k, (nm, n) in enumerate(seq):
        d, g, s = table[nm]
        if mutate:
            d, g, s = mutate(nm, k, d, g, s)
        us.append(U(nm, kind, 2, 4, n, d, g, s))
    return us


def row_nets(us, order):
    sd = {u.d for u in us} | {u.s for u in us}
    gt = {u.g for u in us}
    return [n for n in order if n in sd], [n for n in order if n in gt]


def row_width(us, sd, gt, gap=None):
    """x extent (nm) of a row of these units (a dry run in a scratch block)."""
    r = _fet_row(Block('scratch'), 0, 20, [('vss', us)], sd, gt, gap=gap)
    return r['x2']


def array(b, xl, j, rows, table, kind, dummy, order, mutate=None, tag='a'):
    """Mirror-symmetric rows stacked from grid row j (first row's active bottom = j + its track count), centred on one
    axis; the widest row starts at xl. Returns ([row dicts], axis x)."""
    built = []
    specs = []
    for k, (half, mid) in enumerate(rows):
        us = mirror_units(half, mid, table, kind, dummy, (lambda nm, i, d, g, s, k=k: mutate(k, nm, i, d, g, s)) if mutate else None)
        sd, gt = row_nets(us, order)
        specs.append((us, sd, gt, row_width(us, sd, gt)))
    wmax = max(w for *_, w in specs)
    axis = xl + wmax // 2
    jj = j
    for k, (us, sd, gt, w) in enumerate(specs):
        jr = jj + len(sd) + (0 if k == 0 else 4)
        x0 = (axis - w // 2) // 10 * 10
        r = _fet_row(b, x0, jr, [('vss', us)], sd, gt)
        built.append(r)
        jj = r['jtop']
    return built, axis


def build_cp(b, i0=4, j0=8, ports=True, cc_cols=80, cc_rows=47):
    """Place and wire-plan the charge pump with its lower-left at grid (i0, j0). Returns a dict of row extents.
    ports='noswitch': no edge ports for up / upb / dn / dnb (the combined cell wires them from the PFD); False: none."""
    x0 = i0 * G
    R = {}
    # --- lv NMOS mirror array (bottom of the core column)
    mut_lv = (lambda k, nm, i, d, g, s: (d, g, 'tsr1') if (MUT == 'trim' and nm == 'MNSr2' and k == 2 and s == 'tsr0'
                                                           and i < 8) else (d, g, s))
    rows, ax_lv = array(b, x0, j0, LV_ROWS, LV, 'nmos', 'MNSdum',
                        ['y', 'vss', 'yr', 'ts0', 'ts1', 'tsr0', 'tsr1', 'icp_ref'], mutate=mut_lv)   # vss track between y and yr
    for k, r in enumerate(rows):
        R[f'm{k + 1}'] = r
    R['lv_axis'] = ax_lv
    jlv = rows[-1]['jtop']
    # --- trim switches (lv NMOS 2/0.13 um): MSW0 4, MSW1 8 (MNS's groups), MSWr0 1, MSWr1 2 (MNSr's groups)
    sw = lambda nm, n, d, g: U(nm, 'nmos', 2, 0.13, n, d, g, 'vss')
    us = [sw('MSW0', 4, 'ts0', 'icp_trim0'), sw('MSW1', 8, 'ts1', 'icp_trim1'), sw('MSWr0', 1, 'tsr0', 'icp_trim0'),
          sw('MSWr1', 2, 'tsr1', 'icp_trim1')]
    r = _fet_row(b, x0, jlv + 5 + 4, [('vss', us)], ['ts0', 'ts1', 'tsr0', 'tsr1', 'vss'], ['icp_trim0', 'icp_trim1'])
    R['trim'] = r
    j = r['jtop']
    # --- NMOS switches: D UD U UD U R U UD U UD D, units 2 fingers x 2.5 um, L 0.13
    swn = lambda nm, d, g, s: U(nm, 'nmos', 2.5, 0.13, 2, d, g, s)
    us = [U('dl', 'nmos', 2.5, 0.13, 1, 'vss', 'vss', 'vss')]
    for nm in ('UD', 'U', 'UD', 'U', 'R', 'U', 'UD', 'U', 'UD'):
        us.append({'U': swn('MNU', 'vctrl', 'dn', 'y'), 'UD': swn('MNUD', 'dummy', 'dnb', 'y'),
                   'R': swn('MNUr', 'rep', 'vdd', 'yr')}[nm])
    us.append(U('dr', 'nmos', 2.5, 0.13, 1, 'vss', 'vss', 'vss'))
    sd = ['y', 'yr', 'vss', 'vctrl', 'dummy', 'rep']
    r = _fet_row(b, x0, j + len(sd) + 4, [('vss', us)], sd, ['dn', 'dnb', 'vdd', 'vss'], gap=700)
    R['nsw'] = r
    j = r['jtop']
    # --- PMOS switches: units 3 fingers x 2 um, L 0.13
    sp = lambda nm, d, g, s: U(nm, 'pmos', 2, 0.13, 3, d, g, s)
    us = [U('dl', 'pmos', 2, 0.13, 1, 'vdd', 'vdd', 'vdd')]
    for nm in ('UD', 'U', 'UD', 'U', 'R', 'U', 'UD', 'U', 'UD'):
        us.append({'U': sp('MPU', 'vctrl', 'upb', 'x'), 'UD': sp('MPUD', 'dummy', 'up', 'x'),
                   'R': U('MPUr', 'pmos', 2, 0.13, 4 if MUT == 'size' else 3, 'rep', 'vss', 'xr')}[nm])
    us.append(U('dr', 'pmos', 2, 0.13, 1, 'vdd', 'vdd', 'vdd'))
    sd = ['rep', 'dummy', 'vctrl', 'vdd', 'x', 'xr']
    r = _fet_row(b, x0, j + len(sd) + 4, [('vdd', us)], sd, ['up', 'upb', 'vss', 'vdd'], gap=700)
    R['psw'] = r
    j = r['jtop']
    # --- hv amplifiers, right of the core (x from the widest core row: the PMOS source rows, measured first)
    dp = lambda nm: U(nm, 'pmos', 2, 0.5, 1, 'vdd', 'vdd', 'vdd')
    ps_units = [dp('dl'), U('MPS', 'pmos', 2, 0.5, 20, 'x', 'pb', 'vdd'), U('MPS', 'pmos', 2, 0.5, 20, 'x', 'pb', 'vdd'),
                U('MPSr', 'pmos', 2, 0.5, 20, 'xr', 'pb', 'vdd'), U('MPS', 'pmos', 2, 0.5, 20, 'x', 'pb', 'vdd'),
                U('MPS', 'pmos', 2, 0.5, 20, 'x', 'pb', 'vdd'), dp('dr')]
    xps = x0 + _fet_row(Block('scratch'), 0, 20, [('vdd', ps_units)], ['vdd', 'x', 'xr'], ['pb', 'vdd'])['x2']
    xcore = max([xps] + [r_['x2'] for k, r_ in R.items() if isinstance(r_, dict) and 'x2' in r_])
    xa = xcore + 12000
    ia = xa // G
    xa = ia * G
    hn = lambda nm, l, ng, d, g: U(nm, 'nmosHV', 2, l, ng, d, g, 'vss')
    hp = lambda nm, l, ng, d, g, s: U(nm, 'pmosHV', 2, l, ng, d, g, s)
    sd = ['vss', 'o1a', 'o1', 'o1a_r', 'o1_r']
    r = _fet_row(b, xa, j0 + len(sd), [('vss', [hn('ML1', 2, 10, 'o1a', 'o1a'), hn('ML2', 2, 10, 'o1', 'o1a'),
                                                hn('ML1_r', 2, 10, 'o1a_r', 'o1a_r'), hn('ML2_r', 2, 10, 'o1_r', 'o1a_r')])],
                 sd, ['o1a', 'o1a_r'])
    R['hl'] = r
    sd = ['vapwr', 'tb', 't', 'tb_r', 't_r']
    r = _fet_row(b, xa, r['jtop'] + len(sd) + 4,
                 [('vapwr', [hp('MTR', 1, 20, 'tb', 'tb', 'vapwr'), hp('MT', 1, 20, 't', 'tb', 'vapwr'),
                             hp('MTR_r', 1, 10, 'tb_r', 'tb_r', 'vapwr'), hp('MT_r', 1, 10, 't_r', 'tb_r', 'vapwr')])],
                 sd, ['tb', 'tb_r'])
    R['ht'] = r
    sd = ['t', 'o1a', 'o1', 't_r', 'o1a_r', 'o1_r']
    r = _fet_row(b, xa, r['jtop'] + len(sd) + 4,
                 [('t', [hp('MI1', 0.45, 20, 'o1a', 'dummy', 't'), hp('MI2', 0.45, 20, 'o1', 'vctrl', 't')]),
                  ('t_r', [hp('MI1_r', 1, 10, 'o1a_r', 'vctrl', 't_r'),
                           hp('MI2_r', 1, 10, 'o1_r', 'dummy' if MUT == 'swap' else 'rep', 't_r')])],
                 sd, ['dummy', 'vctrl', 'rep'])
    R['hi'] = r
    sd = ['vdd', 'dummy', 'pb']
    r = _fet_row(b, xa, r['jtop'] + len(sd) + 4,
                 [('vdd', [hp('MO', 0.45, 25, 'dummy', 'o1', 'vdd'), hp('MO_r', 0.45, 50, 'pb', 'o1_r', 'vdd')])],
                 sd, ['o1', 'o1_r'])
    R['ho1'] = r
    sd = ['vdd', 'pb']
    r = _fet_row(b, xa, r['jtop'] + len(sd) + 4, [('vdd', [hp('MO_r', 0.45, 50, 'pb', 'o1_r', 'vdd')])], sd, ['o1_r'])
    R['ho2'] = r
    # --- hv NMOS mirror array above the output stage (pb and dummy, MS_r's and MS's drains, stay short; tb / tb_r are
    # bias lines and run down to the tail row)
    hrows, ax_hv = array(b, xa, r['jtop'] + 4, HV_ROWS, HV, 'nmosHV', 'MHdum',
                         ['vss', 'pb', 'dummy', 'tb', 'tb_r', 'hv_ref'])
    for k, r_ in enumerate(hrows):
        R[f'h{k + 1}'] = r_
    R['hv_axis'] = ax_hv
    jamp = hrows[-1]['jtop']
    xamp = max(R[k]['x2'] for k in ['hl', 'ht', 'hi', 'ho1', 'ho2'] + [f'h{k + 1}' for k in range(len(hrows))])
    # --- passives in the gap between the core and the amplifiers (v2, Matt 2026-12-29): C_dum right of the switch
    # rows, Cc (metal fingers) at the right of the gap, Rz / Rz_r above Cc in the core-amplifier gap
    xsw = max(R['nsw']['x2'], R['psw']['x2'], R['trim']['x2'])
    icd = -(-(xsw + CDUM_DX) // G)
    r = _fet_row(b, icd * G, R['nsw']['jbot'] + CDUM_DJ, [('vss', [U('Cdum', 'nmos', 8.75, 5, 4, 'vss', 'dummy', 'vss')])],
                 ['vss'], ['dummy'])
    R['cdum'] = r
    ic = ia - CC_DX - cc_cols                      # Cc's right edge CC_DX columns left of the amplifier rows
    jc = jlv + CC_DJ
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
    # --- PMOS sources: two rows D MPS MPS MPSr MPS MPS D, 20 fingers 2/0.5 per unit; above the switch rows and Cc
    sd = ['vdd', 'x', 'xr']
    j = max(R['psw']['jtop'] + len(sd) + 4, jc + cc_rows + 3 + len(sd) + 1)
    for k in (1, 2):
        us = [dp('dl'), U('MPS', 'pmos', 2, 0.5, 20, 'x', 'pb', 'vdd'), U('MPS', 'pmos', 2, 0.5, 20, 'x', 'pb', 'vdd'),
              U('MPSr', 'pmos', 2, 0.5, 20, 'xr', 'pb', 'vdd'), U('MPS', 'pmos', 2, 0.5, 20, 'x', 'pb', 'vdd'),
              U('MPS', 'pmos', 2, 0.5, 20, 'x', 'pb', 'vdd'), dp('dr')]
        r = _fet_row(b, x0, j, [('vdd', us)], sd, ['pb', 'vdd'])
        R[f'ps{k}'] = r
        j = r['jtop'] + len(sd) + 4
    jcore = R['ps2']['jtop']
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
        ip = ia + 24
        for k, n in enumerate(TOP_PORTS):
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


ORDER = ['up', 'upb', 'dn', 'dnb', 'x', 'xr', 'y', 'yr', 'rep', 'vctrl', 'dummy', 'pb', 'ts0', 'ts1', 'tsr0', 'tsr1',
         'icp_ref', 'hv_ref', 'o1', 'o1_r', 'o1a', 'o1a_r', 't', 't_r', 'tb', 'tb_r', 'cz', 'cz_r', 'icp_trim0', 'icp_trim1',
         'vss', 'vdd', 'vapwr']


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
