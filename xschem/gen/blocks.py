#!/usr/bin/env python3
"""xschem schematics of every analog block of the PLL, generated from Matt's designs as the benches simulate them
(generator by Claude, 2026-12-26). Sizes and topologies are copied from the bench netlists named in each block's
SOURCE line; nothing is re-sized here. check.py netlists every sheet and compares it device by device with the bench.

    tools/osic-mac python3 xschem/gen/blocks.py          # writes xschem/*.sch and xschem/*.sym

Each block is a list of device entries, placed on a grid in titled groups; every pin is connected by a net label.
Entries:
    ('n' | 'p', name, d, g, s, b, w, l, m)       sg13_lv MOS, w = finger width (um), m = fingers (as the bench)
    ('hn' | 'hp', ...)                            the same, sg13_hv (3.3 V) devices
    ('r', name, kind, P, M, body, w, l)           rppd / rhigh poly resistor (um)
    ('c', name, p, m, value) / ('res', ...) / ('i', name, p, m, value)   ideal C, R, current source (p -> m)
    ('x', name, cell, {pin: net})                 sg13g2 standard cell (supplies vdd / vss)
    ('blk', name, symbol, {pin: net})             a block symbol of this repo
Net 'vss' is the block's ground pin (the benches' node 0).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xsch  # noqa: E402
from xsch import Sch, mos, poly_res, cap, resistor, isrc, stdcell, write_symbol  # noqa: E402

XDIR = xsch.XSCHEM_DIR

# ---------------------------------------------------------------- placement
DX_MOS, DY_ROW = 250, 240           # grid pitch for MOS / passives
TITLE_H = 70                        # space for a group title


def _w(e):
    """Width of one grid cell for an entry."""
    k = e[0]
    if k == 'x':
        cell = e[2]
        return {'inv_1': 300, 'inv_4': 300, 'nand2_1': 340, 'nor2_1': 340, 'and2_1': 340, 'or2_1': 340,
                'and3_1': 340}.get(cell, 420)
    if k == 'blk':
        return 420
    return DX_MOS


def _label_mos(s, inst, kind, d, g, sn, b):
    """MOS pins: gate label on the pin; drain / source on short vertical stubs; body tied to the source by a wire
    along the source lead when b == s, else routed out beside the device and labelled."""
    x, y = inst.x, inst.y
    s.label(inst.pin('G'), g)
    top, bot = (d, sn) if kind == 'n' else (sn, d)            # NMOS: drain on top; PMOS: source on top
    s.wire((x + 20, y - 30), (x + 20, y - 50))
    s.wire((x + 20, y + 30), (x + 20, y + 50))
    # the drain label to the right, the source label to the left
    s.label((x + 20, y - 50), top, right=(kind == 'n'))
    s.label((x + 20, y + 50), bot, right=(kind != 'n'))
    if b == sn:
        s.wire((x + 20, y), (x + 20, y + 30 if kind == 'n' else y - 30))
    else:
        yb = y + 75 if kind == 'n' else y - 75
        s.route((x + 20, y), (x + 26, y), (x + 26, yb), (x + 40, yb))
        s.label((x + 40, yb), b, right=True)


def _label_2t(s, inst, a, bnet, pa='p', pb='m'):
    x, y = inst.x, inst.y
    s.wire((x, y - 30), (x, y - 50))
    s.wire((x, y + 30), (x, y + 50))
    s.label((x, y - 50), a, right=True)
    s.label((x, y + 50), bnet, right=True)


def place(s, e, x, y):
    k = e[0]
    if k in ('n', 'p', 'hn', 'hp'):
        _, name, d, g, sn, b, w, l, m = e
        kind = k[-1]
        inst = mos(s, kind, x, y, w, l, m=m, name=name, hv=k.startswith('h'))
        _label_mos(s, inst, kind, d, g, sn, b)
    elif k == 'r':
        _, name, kind, P, M, body, w, l = e
        inst = poly_res(s, x, y, kind, w, l, body=body, name=name)
        _label_2t(s, inst, P, M)
    elif k in ('c', 'res', 'i'):
        _, name, a, bnet, val = e
        f = {'c': cap, 'res': resistor, 'i': isrc}[k]
        inst = f(s, x, y, val, name=name)
        _label_2t(s, inst, a, bnet)
    elif k == 'x':
        _, name, cell, pins = e
        inst = stdcell(s, cell, x, y, name=name)
        for pin, net in pins.items():
            pt = inst.pin(pin)
            s.label(pt, net, right=pt[0] > x)
    elif k == 'blk':
        _, name, sym, pins = e
        inst = s.place(sym, x, y, name=name)
        xmax = max(abs(inst.pin(p)[0] - x) for p in inst.pins)
        tb = [p for p in pins if abs(inst.pin(p)[0] - x) < xmax - 1]      # pins on the top / bottom edge
        for pin, net in pins.items():
            pt = inst.pin(pin)
            if net is None:
                s.items.append(xsch.Inst('devices/noconn.sym', pt[0], pt[1], 0, 0, {'name': s._name('n')}))
                continue
            if pin in tb:      # vertical stub, staggered so neighbouring labels don't collide
                k = sorted((p for p in tb if (inst.pin(p)[1] < y) == (pt[1] < y)), key=lambda p: inst.pin(p)[0]).index(pin)
                end = (pt[0], pt[1] + (-1 if pt[1] < y else 1) * (20 + 30 * k))
                s.wire(pt, end)
                s.label(end, net, right=True)
            else:
                s.label(pt, net, right=pt[0] > x)
    else:
        raise ValueError(k)


def draw(s, groups, x0=0, y0=0, max_w=2600):
    """groups: [(title, entries, cols)], flowed left to right, wrapping at max_w. Returns the bounding box."""
    x, y, row_h = x0, y0, 0
    bx2 = x0
    for title, entries, cols in groups:
        if cols == 0:
            for e, (ex, ey) in entries:
                place(s, e, x0 + ex, y0 + 200 + ey)
            return x0, y0, x0, y0
        rows = (len(entries) + cols - 1) // cols
        widths = [max(_w(e) for e in entries[c::cols]) for c in range(cols)]
        gw = max(sum(widths) + 60, int(len(title) * 13.5) + 60)
        blk = any(e[0] == 'blk' for e in entries)           # block symbols: stubs above, labels to the left
        gh = TITLE_H + rows * DY_ROW + 20 + (150 if blk else 0)
        if blk:
            gw += 80
        if x > x0 and x + gw > x0 + max_w:
            x, y, row_h = x0, y + row_h + 60, 0
        s.text(x, y, title, 0.45)
        s.boxes.append(f'B 4 {x - 20} {y - 15} {x + gw - 30} {y + gh - 40} {{dash=4 fill=false}}')
        for i, e in enumerate(entries):
            c, r = i % cols, i // cols
            ex = x + 70 + sum(widths[:c]) + (40 if e[0] == 'x' else 0)
            ey = y + TITLE_H + 60 + r * DY_ROW
            if e[0] in ('x', 'blk'):
                ex += 60
            if e[0] == 'blk':
                ex, ey = ex + 80, ey + 100
            place(s, e, ex, ey)
        x += gw
        row_h = max(row_h, gh)
        bx2 = max(bx2, x)
    return x0, y0, bx2, y + row_h


def sheet(name, ports, groups, notes, sym=None, max_w=2600, title=None):
    """Write xschem/<name>.sch (+ .sym). ports: pin names in netlist order. sym: (left, right, top, bottom) pin
    lists for the block symbol (default: all on the left)."""
    s = Sch()
    s.pin_order = list(ports)
    s.text(0, -260, title or name, 0.8)
    for i, line in enumerate(notes):
        s.text(0, -190 + i * 26, line, 0.32)
    py = -190 + max(len(notes), 1) * 26 + 40
    # port symbols in a column at the left, outside the drawing
    for i, p in enumerate(ports):
        s.port((-120, py + 40 + i * 30), p)
    s.text(-200, py, 'pins', 0.35)
    draw(s, groups, x0=0, y0=py, max_w=max_w)
    s.write(os.path.join(XDIR, name + '.sch'))
    if sym is not None:
        left, right, top, bottom = sym
        assert sorted(left + right + top + bottom) == sorted(ports), (name, ports)
        write_symbol(os.path.join(XDIR, name + '.sym'), left, right, top, bottom,
                     width=max(160, 12 * max(len(p) for p in ports) * 2 + 60))
    return s


# ---------------------------------------------------------------- the blocks
def nmos(name, d, g, s, w, l, m=1, b='vss'):
    return ('n', name, d, g, s, b, w, l, m)


def pmos(name, d, g, s, w, l, m=1, b='vdd'):
    return ('p', name, d, g, s, b, w, l, m)


def x(name, cell, **pins):
    return ('x', name, cell, pins)


def bias_ref_b():
    ptat = [nmos('MN1', 'n1', 'n1', 'vss', 2, 4), nmos('MN2', 'n2', 'n1', 'nr', 2, 4, 4),
            ('r', 'R1', 'rppd', 'nr', 'vss', 'vss', 0.5, 96),
            pmos('MP1', 'n1', 'n2', 'vdd', 2, 4, 2), pmos('MP2', 'n2', 'n2', 'vdd', 2, 4, 2)]
    su1 = [pmos('MS1', 'x', 'vss', 'vdd', 0.15, 40), nmos('MS2', 'x', 'n1', 'vss', 2, 0.13, 2),
           nmos('MS3', 'n2', 'x', 'n1', 0.5, 0.13)]
    ctat = [nmos('MA', 'yc', 'xc', 'vss', 2, 1, 10), nmos('MB', 'zc', 'yc', 'xc', 2, 0.5, 10),
            ('r', 'RC', 'rppd', 'xc', 'vss', 'vss', 0.5, 175),
            pmos('MPB', 'zc', 'zc', 'vdd', 2, 4, 2), pmos('MPA', 'yc', 'zc', 'vdd', 2, 4, 2)]
    su2 = [pmos('MS4', 'sc', 'vss', 'vdd', 0.15, 40), nmos('MS5', 'sc', 'yc', 'vss', 2, 0.13, 2),
           nmos('MS6', 'zc', 'sc', 'vss', 0.5, 0.13)]
    cop = [pmos('MCPA', 'vb', 'n2', 'vdd', 2, 4, 13), pmos('MCCA', 'vb', 'zc', 'vdd', 2, 4, 12),
           pmos('MCPB', 'vbb', 'n2', 'vdd', 2, 4, 13), pmos('MCCB', 'vbb', 'zc', 'vdd', 2, 4, 12)]
    sheet('bias_ref_b', ['vdd', 'vss', 'vb', 'vbb'],
          [('PTAT: constant-gm, rppd 0.5 x 96 um', ptat, 3), ('PTAT start-up', su1, 3),
           ('CTAT: I = VGS(MA) / rppd 0.5 x 175 um', ctat, 3), ('CTAT start-up', su2, 3),
           ('Summing copies: 13 PTAT + 12 CTAT fingers (2/4 um) per set; set A -> vb (MD), set B -> vbb (MDB)', cop, 4)],
          ['Bias reference B (PTAT + CTAT sum), Matt\'s sizing. Source: sim/pn/isf.py feed() = sim/dac/bias_dac_ring.py circuit(12, code)',
           '(the null at 13 PTAT + 12 CTAT fingers, STATUS roadmap 1b). Every device wider than 2 um is drawn as m fingers of 2 um.',
           'Schematic generated by Claude from the bench netlist; checked device by device (xschem/gen/check.py).'],
          sym=(['vdd', 'vss'], ['vb', 'vbb'], [], []), max_w=2500, title='bias_ref_b: bias reference B')


def coarse_dac():
    feed = [nmos('MD', 'vb', 'vb', 'vss', 2, 5, 56), ('r', 'RF', 'rhigh', 'vb', 'vbf', 'vss', 0.5, 31),
            nmos('CF', 'vss', 'vbf', 'vss', 10, 10, 11),
            nmos('MDB', 'vbb', 'vbb', 'vss', 2, 2, 18), ('r', 'RB', 'rhigh', 'vbb', 'vbbf', 'vss', 0.5, 462),
            nmos('CBB', 'vss', 'vbbf', 'vss', 10, 10, 10), nmos('MBASE', 'vg', 'vbbf', 'vss', 2, 2, 120)]
    bits = []
    for j in range(6):
        bits += [nmos(f'SW{j}', f'g{j}', f'b{j}', 'vbf', 1, 0.13), nmos(f'SN{j}', f'g{j}', f'bn{j}', 'vss', 1, 0.13),
                 nmos(f'MBIT{j}', 'vg', f'g{j}', 'vss', 2, 5, 4 << j)]
    ports = ['vss', 'vb', 'vbb', 'vg'] + [f'b{j}' for j in range(6)] + [f'bn{j}' for j in range(6)]
    sheet('coarse_dac', ports,
          [('Diodes and filters: MD 14 units, R_f 100 kOhm + C_f 10 pF; MDB, base filter 1.5 MOhm + 10 pF; base 120 fingers', feed, 4),
           ('6-bit binary DAC: unit 4 x 2/5 um (1.7 uA); gate switched to vbf (b high) or ground (bn high)', bits, 6)],
          ['Coarse current DAC, Matt\'s sizing (STATUS roadmap 1b; filters 2026-12-19). Sources: sim/pn/isf.py feed() with --rbl 462 --cbbm 10',
           '(diodes, filters, bits, base) and sim/dac/vbf_settling.py (the gate switches SW / SN, NMOS 1/0.13 um).',
           'PENDING: base 120 fingers as simulated; Matt chose 108 pending the ring + tap + DAC layout (STATUS roadmap 2).',
           'Interface: b0..b5 and their complements bn0..bn5 from the digital block (the complement source is not designed yet).',
           'MOS capacitors CF / CBB: NMOS 10/10 um, gate on the filtered node, source / drain / body to ground.'],
          sym=(['vb', 'vbb'] + [f'b{j}' for j in range(6)] + [f'bn{j}' for j in range(6)], ['vg'], [], ['vss']),
          max_w=2600, title='coarse_dac: 6-bit coarse current DAC, base leg and bias filters')


def fine_leg():
    ent = [nmos('FM1', 'fd', 'vctrl', 'fs', 2, 0.5), ('r', 'FR', 'rppd', 'fs', 'vss', 'vss', 0.5, 14),
           pmos('FPD', 'fd', 'fd', 'vdd', 2, 0.5, 10), pmos('FPC', 'fm', 'fd', 'vdd', 2, 0.5, 1),
           nmos('FND', 'fm', 'fm', 'vss', 2, 0.5), nmos('FNO', 'vg', 'fm', 'vss', 2, 0.5)]
    sheet('fine_leg', ['vdd', 'vss', 'vctrl', 'vg'],
          [('V-to-I (M1 + rppd 0.5 x 14 um), PMOS mirror 10 : 1, NMOS mirror 1 : 1 into vg', ent, 6)],
          ['Fine tuning leg, Matt\'s sizing (STATUS item 1). Source: sim/fine/fine_leg_full.py (rppd 14 um), as used in sim/pn/isf.py.',
           'Kvco about 40-48 MHz/V. Schematic generated by Claude from the bench netlist.'],
          sym=(['vctrl'], ['vg'], ['vdd'], ['vss']), title='fine_leg: fine tuning leg (Vctrl to current into vg)')


def ring_vco():
    ring = []
    for k in range(1, 6):
        i, o = f'n{k}', f'n{k % 5 + 1}'
        ring += [pmos(f'MP{k}', o, i, 'vdd', 5, 0.13), nmos(f'MN{k}', o, i, 'vg', 2.5, 0.13),
                 ('c', f'Cw{k}', o, 'vss', '2f')]
    ring.append(('c', 'Cvg', 'vg', 'vss', '100f'))
    buf = [('c', 'Cc', 'n1', 'g1', '9f'), ('r', 'RFB', 'rhigh', 'g1', 'o1', 'vss', 0.5, 24),
           pmos('B1p', 'o1', 'g1', 'vdd', 1, 0.13), nmos('B1n', 'o1', 'g1', 'vss', 0.5, 0.13),
           pmos('B2p', 'o2', 'o1', 'vdd', 2, 0.13, 2), nmos('B2n', 'o2', 'o1', 'vss', 2, 0.13),
           pmos('B3p', 'o3', 'o2', 'vdd', 2, 0.13, 8), nmos('B3n', 'o3', 'o2', 'vss', 2, 0.13, 4),
           pmos('B4ap', 'ck', 'o3', 'vdd', 2, 0.13, 9.2), nmos('B4an', 'ck', 'o3', 'vss', 2, 0.13, 4.6),
           pmos('B4bp', 'ck4', 'o3', 'vdd', 2, 0.13, 8), nmos('B4bn', 'ck4', 'o3', 'vss', 2, 0.13, 4)]
    sheet('ring_vco', ['vdd', 'vss', 'vg', 'ck', 'ck4'],
          [('5-stage ring, NMOS 2.5/0.13, PMOS 5/0.13 um, sources on vg (current fed); Cw / Cvg: wiring estimates', ring, 6),
           ('Clock tap: 9 fF + self-biased S1 (rhigh 0.5 x 24 um), S2, S3, S4a (x1.15) to the divider, S4b to the /4', buf, 6)],
          ['Ring VCO and clock buffer, Matt\'s sizing. Sources: sim/div/clkbuf.py --newcell --s4 1.15 (ring as sim/bias/biaslib.py RING).',
           'Cw1-5 (2 fF per node) and Cvg (100 fF) are the benches\' wiring estimates, not devices: delete them for LVS.',
           'B4a is the 15 % wider last inverter (Matt, 2026-12-25): 9.2 / 18.4 um, simulated as m = 4.6 / 9.2 fingers of 2 um.',
           'Ring layout: layout/gen/ring5.py (PMOS folded into 2 fingers there).'],
          sym=(['vg'], ['ck', 'ck4'], ['vdd'], ['vss']), max_w=2000, title='ring_vco: current-fed ring oscillator + clock tap')


def pfd():
    logic = []
    for side, clk in (('u', 'ref'), ('d', 'div')):
        prev = clk
        ent = []
        for k in range(5):
            ent.append(x(f'xp{side}{k}', 'inv_1', A=prev, Y=f'p{side}{k}'))
            prev = f'p{side}{k}'
        ent += [x(f'xps{side}', 'nand2_1', A=clk, B=f'p{side}4', Y=f'sb{side}'),
                x(f'xlt{side}', 'nand2_1', A='rstb', B=f'lq{side}', Y=f'lqb{side}'),
                x(f'xlb{side}', 'nand2_1', A=f'sb{side}', B=f'lqb{side}', Y=f'lq{side}'),
                x(f'xoq{side}', 'inv_1', A=f'lqb{side}', Y=f'q{side}'),
                x(f'xoqb{side}', 'inv_1', A=f'lq{side}', Y=f'q{side}b'),
                x(f'xdum{side}', 'and2_1', A=f'q{side}b', B='vdd', X=f'dum{side}')]
        logic.append((f'{clk.upper()} side: edge-to-pulse ({clk} NAND {clk} through 5 inv_1) into a NAND SR latch; '
                      f'q{side}b drives a dummy AND', ent, 6))
    rst = [x('xand', 'and2_1', A='qu', B='qd', X='rst'), x('xrdl0', 'inv_1', A='rst', Y='rdl0'),
           x('xrdl1', 'inv_1', A='rdl0', Y='rdl1'), x('xrn', 'nand2_1', A='rst', B='rdl1', Y='rstb')]
    groups = logic + [('Reset: R bar = NAND(rst, rst through 2 inv_1)', rst, 4)]
    for q, pre, a, bb in (('qu', 'u', 'up', 'upb'), ('qd', 'd', 'dn', 'dnb')):
        gate = 'and2_1' if pre == 'u' else 'or2_1'
        ent = [x(f'xi{pre}', 'inv_1', A=q, Y=f'{pre}_inv'),
               nmos(f'TGn{pre}', f'{pre}_tg', 'vdd', q, 0.74, 0.13), pmos(f'TGp{pre}', f'{pre}_tg', 'vss', q, 1.12, 0.13)]
        for out, inp in ((a, f'{pre}_tg'), (bb, f'{pre}_inv')):
            ent += [x(f'xdl{out}0', 'inv_1', A=inp, Y=f'{out}_d0'), x(f'xdl{out}1', 'inv_1', A=f'{out}_d0', Y=f'{out}_d1'),
                    x(f'xg{out}', gate, A=inp, B=f'{out}_d1', X=f'{out}_g'),
                    pmos(f'T1{out}p', f'{out}_t1', f'{out}_g', 'vdd', 2, 0.13, 2),
                    nmos(f'T1{out}n', f'{out}_t1', f'{out}_g', 'vss', 2, 0.13, 1),
                    pmos(f'L{out}p', out, f'{out}_t1', 'vdd', 2, 0.13, 7.5),
                    nmos(f'L{out}n', out, f'{out}_t1', 'vss', 2, 0.13, 3.5)]
        groups.append((f'{"UP (PMOS switch gates): AND" if pre == "u" else "DN (NMOS switch gates): OR"} delays the turn-off '
                       f'edge; taper 2/4 then 7/15 um; {q} -> inverter / transmission gate', ent, 7))
    sheet('pfd', ['vdd', 'vss', 'ref', 'div', 'up', 'upb', 'dn', 'dnb'], groups,
          ['Phase-frequency detector (PFD), Matt\'s latch PFD and non-overlap driver (docs/cp_results.md Result 6).',
           'Source: sim/cp/cp_pfd.py --pfd latch --pinv 5 --drv nov (the bench\'s two input inv_1 per clock are test conditioning, not drawn;',
           'the reference reaches ref through ref_buf.sch, the divider through mo1). Taper last stage 7 / 15 um is simulated as m = 3.5 / 7.5 fingers of 2 um.'],
          sym=(['ref', 'div'], ['up', 'upb', 'dn', 'dnb'], ['vdd'], ['vss']), max_w=3000,
          title='pfd: latch PFD + make-before-break switch drivers')


def charge_pump():
    def hn(name, d, g, s, w, l, m=1, b='vss'):
        return ('hn', name, d, g, s, b, w, l, m)

    def hp(name, d, g, s, w, l, m=1, b='vapwr'):
        return ('hp', name, d, g, s, b, w, l, m)
    core = [('i', 'I_nref', 'vdd', 'nb', '178u'), nmos('MNR', 'nb', 'nb', 'vss', 2, 1, 80),
            pmos('MPS', 'x', 'pb', 'vdd', 2, 0.5, 160), pmos('MPU', 'vctrl', 'upb', 'x', 2, 0.13, 12),
            pmos('MPUD', 'dummy', 'up', 'x', 2, 0.13, 12),
            nmos('MNS', 'y', 'nb', 'vss', 2, 1, 80), nmos('MNU', 'vctrl', 'dn', 'y', 2, 0.13, 10),
            nmos('MNUD', 'dummy', 'dnb', 'y', 2, 0.13, 10), ('c', 'Cdum', 'dummy', 'vss', '2p')]
    rep = [pmos('MPSr', 'xr', 'pb', 'vdd', 2, 0.5, 40), pmos('MPUr', 'rep', 'vss', 'xr', 2, 0.13, 3),
           nmos('MNUr', 'rep', 'vdd', 'yr', 2, 0.13, 2.5), nmos('MNSr', 'yr', 'nb', 'vss', 2, 1, 20)]

    def amp(t, inp, inn, out, q):
        return [('i', f'I_tref{t}', f'tb{t}', 'vss', q['itail']), ('i', f'I_sref{t}', 'vapwr', f'sb{t}', q['isink']),
                hp(f'MTR{t}', f'tb{t}', f'tb{t}', 'vapwr', 2, q['ltl'], q['mtl']),
                hp(f'MT{t}', f't{t}', f'tb{t}', 'vapwr', 2, q['ltl'], q['mtl']),
                hp(f'MI1{t}', f'o1a{t}', inn, f't{t}', 2, q['lpin'], q['mpin'], b=f't{t}'),
                hp(f'MI2{t}', f'o1{t}', inp, f't{t}', 2, q['lpin'], q['mpin'], b=f't{t}'),
                hn(f'ML1{t}', f'o1a{t}', f'o1a{t}', 'vss', 2, 2, 10), hn(f'ML2{t}', f'o1{t}', f'o1a{t}', 'vss', 2, 2, 10),
                hp(f'MO{t}', out, f'o1{t}', 'vdd', 2, 0.45, q['mpo'], b='vdd'),
                hn(f'MSR{t}', f'sb{t}', f'sb{t}', 'vss', 2, 1, q['mno']), hn(f'MS{t}', out, f'sb{t}', 'vss', 2, 1, q['mno']),
                ('res', f'Rz{t}', f'o1{t}', f'cz{t}', q['rz']), ('c', f'Cc{t}', f'cz{t}', out, q['cc'])]
    dbuf = amp('', 'vctrl', 'dummy', 'dummy', dict(itail='40u', isink='50u', ltl=1, mtl=20, lpin=0.45, mpin=20, mpo=25,
                                                   mno=10, rz='2k', cc='2p'))
    ramp = amp('_r', 'rep', 'vctrl', 'pb', dict(itail='2u', isink='200u', ltl=1, mtl=10, lpin=1, mpin=10, mpo=100,
                                                mno=40, rz='1k', cc='20p'))
    sheet('charge_pump', ['vdd', 'vapwr', 'vss', 'vctrl', 'up', 'upb', 'dn', 'dnb'],
          [('Current-steering pump: sources MPS 320/0.5, MNS 160/1; switches 24/0.13, 20/0.13; C_dum 2 pF', core, 9),
           ('Replica (1/4 size, always on): the amplifier below sets pb so that rep = Vctrl', rep, 4),
           ('Dummy buffer (3.3 V hv, output stage from 1.2 V): holds dummy at Vctrl', dbuf, 7),
           ('Replica amplifier (3.3 V hv): slow first stage (2 uA), 200 uA output stage; Cc 20 pF, Rz 1 kOhm', ramp, 7)],
          ['Charge pump (CP), Matt\'s topology and switches; sources, replica and amplifiers first cut by the AI, re-sized by Matt',
           '(docs/cp_results.md). Source: sim/cp/cplib.py cpnet(replica="real") + bufnet() as run by sim/cp/cp_pfd.py.',
           'Replica amplifier Cc = 20 pF, Rz = 1 kOhm: Matt\'s choice (STATUS roadmap 6, 2026-12-23); cplib.py still holds 10 pF.',
           'PENDING: I_nref, I_tref, I_sref (and _r) are ideal current sources in the benches: their bias source is not designed.',
           'C_dum, Cc and Cc_r are ideal capacitors (to become MOS capacitors); Rz, Rz_r ideal resistors. Fractional m as simulated.'],
          sym=(['up', 'upb', 'dn', 'dnb'], ['vctrl'], ['vdd', 'vapwr'], ['vss']), max_w=2800,
          title='charge_pump: current-steering charge pump, replica bias, dummy buffer')


def loop_filter():
    ent = [nmos('C2', 'vss', 'vctrl', 'vss', 2, 5, 6), ('res', 'R1', 'vctrl', 'vc1', '64k'),
           nmos('C1', 'vss', 'vc1', 'vss', 2, 5, 81)]
    sheet('loop_filter', ['vctrl', 'vss'],
          [('C2 (6 fingers, 63 um^2) || R + C1 (81 fingers, 810 um^2): NMOS gate on the node, S / D / body to the CP ground', ent, 3)],
          ['Loop filter, Matt\'s sizing (STATUS item 0w, 2026-12-26): C1 9.3 pF, C2 0.72 pF at 11.5 fF/um^2, R 64 kOhm.',
           'No bench simulates this whole filter yet: the device form is sim/lf/lf_moscap.py\'s (sg13_lv_nmos 2/5 um fingers), the',
           'topology sim/lf/lf_cscale.py\'s. PENDING: the resistor type and geometry (drawn as an ideal 64 kOhm).'],
          sym=(['vctrl'], [], [], ['vss']), title='loop_filter: second-order passive filter, MOS capacitors')


def tspc23():
    L, ent = 0.13, {}

    def pstage(pre, inp, out, wp=4.0, wn=2.0):
        return [pmos(f'{pre}pi', f'{pre}m', inp, 'vdd', 2, L, 2 * wp / 2), pmos(f'{pre}pc', out, 'ck', f'{pre}m', 2, L, 2 * wp / 2),
                nmos(f'{pre}ni', out, inp, 'vss', 2, L, wn / 2)]

    def nstage(pre, inp, out, wp=4.0, wn=2.0):
        return [pmos(f'{pre}pi', out, inp, 'vdd', 2, L, wp / 2), nmos(f'{pre}nc', out, 'ck', f'{pre}m', 2, L, 2 * wn / 2),
                nmos(f'{pre}ni', f'{pre}m', inp, 'vss', 2, L, 2 * wn / 2)]
    main = pstage('S1', 'd', 'a') + pstage('S2', 'a', 'bb') + nstage('S3', 'bb', 'x') + nstage('S4', 'x', 'q', 8, 4)
    nor = [pmos('Npq', 'nm', 'q', 'vdd', 2, L, 5), pmos('Nph', 'd', 'hold', 'nm', 2, L, 5),
           nmos('Nnq', 'd', 'q', 'vss', 2, L), nmos('Nnh', 'd', 'hold', 'vss', 2, L)]
    h1 = [pmos('H1pq', 'h1m', 'q', 'vdd', 2, L, 4), pmos('H1pp', 'h1m', 'p', 'vdd', 2, L, 4),
          pmos('H1pm', 'h1m', 'modin', 'vdd', 2, L, 4), pmos('H1pk', 'ha', 'ck', 'h1m', 2, L, 4),
          nmos('H1nm', 'ha', 'modin', 'h1n', 2, L, 3), nmos('H1nq', 'h1n', 'q', 'h1o', 2, L, 3),
          nmos('H1np', 'h1o', 'p', 'vss', 2, L, 3)]
    hold = pstage('H2', 'ha', 'hb') + nstage('H3', 'hb', 'hx') + nstage('H4', 'hx', 'hold')
    mo = [pmos('MOpd', 'mon', 'd', 'vdd', 1.28, L), pmos('MOpm', 'mon', 'modin', 'vdd', 1.28, L),
          nmos('MOnd', 'mon', 'd', 'mox', 0.64, L), nmos('MOnm', 'mox', 'modin', 'vss', 0.64, L),
          pmos('MOpi', 'moa', 'mon', 'vdd', 1.28, L), nmos('MOni', 'moa', 'mon', 'vss', 0.64, L)]
    ml = pstage('ML1', 'moa', 'mol') + pstage('ML2', 'mol', 'modout')
    sheet('tspc23', ['ck', 'q', 'p', 'modin', 'modout', 'vdd', 'vss'],
          [('Main TSPC flip-flop: S1, S2 PMOS-clocked, S3, S4 NMOS-clocked (S4 doubled)', main, 6),
           ('d = NOR(q, hold): series PMOS 10 um', nor, 4),
           ('Hold flip-flop, first stage: clocked NAND(q, p, modin)', h1, 7),
           ('Hold flip-flop: H2 PMOS-clocked, H3, H4 NMOS-clocked', hold, 9),
           ('mod_out = AND(d, modin): NAND + inverter (NMOS 0.64, PMOS 1.28 um)', mo, 6),
           ('mod_out latch: two PMOS-clocked stages (transparent while ck is low)', ml, 6)],
          ['Matt\'s TSPC /2/3 cell (true single-phase clock), used as divider cells 1 and 2. Source: sim/div/tspclib.py',
           'cell(nand3=True, modout=True, modlatch=True), as in sim/div/chain6lib.py TSPC. All L = 0.13 um, 2 um fingers.'],
          sym=(['ck', 'p', 'modin'], ['q', 'modout'], ['vdd'], ['vss']), max_w=3000,
          title='tspc23: TSPC divide-by-2/3 cell')


def std23():
    ent = [x('XQ', 'dfrbp_1', Q='q', Q_N='qn', CLK='ck', D='d', RESET_B='vdd'),
           x('XN', 'nor2_1', Y='d', A='q', B='hold'),
           x('XA', 'and3_1', X='hd', A='q', B='p', C='modin'),
           x('XH', 'dfrbp_1', Q='hold', Q_N='holdn', CLK='ck', D='hd', RESET_B='vdd'),
           x('XM', 'and2_1', X='moa', A='d', B='modin'),
           x('XL', 'dllrq_1', Q='modout', D='moa', GATE_N='ck', RESET_B='vdd')]
    sheet('std23', ['ck', 'q', 'p', 'modin', 'modout', 'vdd', 'vss'],
          [('q = DFF(NOR(q, hold)); hold = DFF(AND3(q, p, modin)); mod_out = AND(d, modin) through a latch open while ck is low', ent, 3)],
          ['The /2/3 cell in IHP standard cells (divider cells 3-6), the same logic as tspc23. Source: sim/div/chain6lib.py STDC.'],
          sym=(['ck', 'p', 'modin'], ['q', 'modout'], ['vdd'], ['vss']), title='std23: standard-cell divide-by-2/3 cell')


def divider():
    clk = ['ck', 'q1', 'q2', 'q3', 'q4', 'q5']
    mi = ['mo2', 'mo3', 'mo4', 'mo5', 'mo6', 'vdd']
    ent = [('blk', f'x{k + 1}', 'tspc23.sym' if k < 2 else 'std23.sym',
            dict(ck=clk[k], q=f'q{k + 1}', p=f'p{k}', modin=mi[k], modout=f'mo{k + 1}', vdd='vdd', vss='vss'))
           for k in range(6)]
    sheet('divider', ['vdd', 'vss', 'ck', 'p0', 'p1', 'p2', 'p3', 'p4', 'p5', 'mo1', 'mo6', 'q6'],
          [('Six /2/3 cells: N = 64 + p (64-127); cell k clocked by q(k-1), modin = mod_out(k+1), cell 6 modin high', ent, 6)],
          ['Multi-modulus feedback divider, Matt\'s architecture (STATUS roadmap 8). Source: sim/div/chain6lib.py chain() (sim/div/div_chain6.py).',
           'mo1 goes to the PFD (Matt, 2026-12-25); mo6 clocks the sigma-delta through a kept sg13g2_buf_8 (verilog/rtl/sd_clkgen.v, in the',
           'digital block). The sigma-delta is Verilog (verilog/rtl/sd_mash111.v): shown only as a block in pll_top.sch.',
           'PENDING: a buffer between mo1 and the PFD wire (so it does not load cell 1\'s mod latch), STATUS roadmap 8.'],
          sym=(['ck', 'p0', 'p1', 'p2', 'p3', 'p4', 'p5'], ['mo1', 'mo6', 'q6'], ['vdd'], ['vss']), max_w=3000,
          title='divider: 6-cell multi-modulus divider (64-127)')


def ref_buf():
    ent = [x('x1', 'inv_1', A='in', Y='n'), x('x2', 'inv_4', A='n', Y='out')]
    sheet('ref_buf', ['vdd', 'vss', 'in', 'out'],
          [('inv_1 then inv_4 into about 10 fF (the PFD input)', ent, 2)],
          ['Reference buffer, PFD branch (Matt, STATUS item 10). Source: sim/ref/ref_buf.py. Supplied from the dedicated',
           'PFD / CP / reference trunk. PENDING: the real input edge from the Tiny Tapeout clk pad and multiplexer.'],
          sym=(['in'], ['out'], ['vdd'], ['vss']), title='ref_buf: 25 MHz reference buffer, PFD branch')


def quad_div4():
    ent = [x('XA', 'dfrbp_1', Q='qa', Q_N='qan', CLK='ck', D='qbn', RESET_B='vdd'),
           x('XB', 'dfrbp_1', Q='qb', Q_N='qbn', CLK='ck', D='qa', RESET_B='vdd'),
           x('XC', 'dfrbp_1', Q='qc', Q_N='qcn', CLK='ck', D='qb', RESET_B='vdd'),
           x('XDD', 'dfrbp_1', Q='qd', Q_N='qdn', CLK='ck', D='qc', RESET_B='vdd')]
    dum = [x(f'XD{i}', 'dfrbp_1', Q=f'dq{i}', Q_N=f'dqn{i}', CLK='vss', D=n, RESET_B='vdd')
           for i, n in ((1, 'qd'), (2, 'qan'), (3, 'qcn'), (4, 'qdn'))]
    taps = [x(f'XI{k}', 'inv_1', A=f'q{k}', Y=f't{k}') for k in 'abcd']
    sheet('quad_div4', ['vdd', 'vss', 'ck', 'ta', 'tb', 'tc', 'td'],
          [('Twisted pair A, B (A.D = B.Q_N, B.D = A.Q) + copies C (D = B.Q), D (D = C.Q), all on the ring clock', ent, 4),
           ('Dummy D-input loads (clock held low): match every Q / Q_N load', dum, 4),
           ('Tap buffers: 0 / 90 / 180 / 270 degrees', taps, 4)],
          ['/4 quadrature divider (Matt, STATUS item 0u). Source: sim/quad/tpair_shift.py. All taps are Q outputs of identical cells.',
           'PENDING: the real ring clock and its skew to the 4 cells; the tap buffers\' real load (the phase interpolator, not designed).'],
          sym=(['ck'], ['ta', 'tb', 'tc', 'td'], ['vdd'], ['vss']), max_w=2000,
          title='quad_div4: divide-by-4 quadrature generator')


def digital_symbol():
    """The Verilog digital block (verilog/rtl/pll_digital.v) as a symbol only: no schematic (netlists as an instance
    of an undefined subcircuit)."""
    left = ['clk', 'rst_n', 'spi_cs_n', 'spi_sck', 'spi_mosi', 'mod1', 'mod6', 'cnt_in_b']
    right = ['spi_miso'] + [f'p{k}' for k in range(6)] + [f'coarse{k}' for k in range(6)]
    path = os.path.join(XDIR, 'pll_digital.sym')
    write_symbol(path, left, right, [], [], width=260)
    txt = open(path).read().replace('K {type=subcircuit', 'K {type=primitive')
    txt = txt.replace('format="@name @pinlist @symname"', 'format="@name @pinlist pll_digital"')
    open(path, 'w').write(txt)


def pll_top():
    blocks = [
        ('blk', 'xref', 'ref_buf.sym', dict(**{'in': 'ref_in'}, out='ref', vdd='vdd', vss='vss')),
        ('blk', 'xpfd', 'pfd.sym', dict(ref='ref', div='mo1', up='up', upb='upb', dn='dn', dnb='dnb', vdd='vdd', vss='vss')),
        ('blk', 'xcp', 'charge_pump.sym', dict(up='up', upb='upb', dn='dn', dnb='dnb', vctrl='vctrl', vdd='vdd',
                                               vapwr='vapwr', vss='vss')),
        ('blk', 'xlf', 'loop_filter.sym', dict(vctrl='vctrl', vss='vss')),
        ('blk', 'xfine', 'fine_leg.sym', dict(vctrl='vctrl', vg='vg', vdd='vdd', vss='vss')),
        ('blk', 'xbias', 'bias_ref_b.sym', dict(vdd='vdd', vss='vss', vb='vb', vbb='vbb')),
        ('blk', 'xdac', 'coarse_dac.sym', dict(vb='vb', vbb='vbb', vg='vg', vss='vss',
                                               **{f'b{j}': f'coarse{j}' for j in range(6)},
                                               **{f'bn{j}': None for j in range(6)})),
        ('blk', 'xvco', 'ring_vco.sym', dict(vg='vg', ck='ck', ck4='ck4', vdd='vdd', vss='vss')),
        ('blk', 'xdiv', 'divider.sym', dict(ck='ck', **{f'p{k}': f'p{k}' for k in range(6)}, mo1='mo1', mo6='mo6',
                                            q6=None, vdd='vdd', vss='vss')),
        ('blk', 'xquad', 'quad_div4.sym', dict(ck='ck4', ta='i_p', tb='q_p', tc='i_n', td='q_n', vdd='vdd', vss='vss')),
        ('blk', 'xdig', 'pll_digital.sym', dict(clk='ref_in', rst_n='rst_n', spi_cs_n='spi_cs_n', spi_sck='spi_sck',
                                                spi_mosi='spi_mosi', spi_miso='spi_miso', mod1='mo1', mod6='mo6',
                                                cnt_in_b=None, **{f'p{k}': f'p{k}' for k in range(6)},
                                                **{f'coarse{k}': f'coarse{k}' for k in range(6)})),
    ]
    ports = ['vdd', 'vapwr', 'vss', 'ref_in', 'rst_n', 'spi_cs_n', 'spi_sck', 'spi_mosi', 'spi_miso',
             'i_p', 'q_p', 'i_n', 'q_n']
    pos = {'xref': (300, 0), 'xpfd': (900, 0), 'xcp': (1600, 0), 'xlf': (2300, 0),
           'xfine': (1600, 500), 'xbias': (300, 700), 'xdac': (950, 750), 'xvco': (2300, 700),
           'xdiv': (950, 1450), 'xquad': (1650, 1450), 'xdig': (2450, 1450)}
    sheet('pll_top', ports, [('', [(b, pos[b[1]]) for b in blocks], 0)],
          ['PLL top level: the blocks connected by net labels. Generated by Claude from the block interfaces in the benches and STATUS.md.',
           'Undefined interfaces, left unconnected (noconn): the DAC complements bn0..bn5 (no source designed); divider q6; the counter input',
           'cnt_in_b (to be decided, Matt). The /4 taps i_p, q_p, i_n, q_n go to the transmitter\'s phase interpolator (not designed).',
           'PFD, charge pump and ref_buf share a dedicated VDPWR trunk with its own ground (STATUS item 10): drawn here as vdd / vss.',
           'pll_digital is the Verilog block (verilog/rtl/pll_digital.v: SPI, registers, sigma-delta, counter); its ports here are a',
           'subset (ctrl, dbg_sel, cnt_ctrl and the debug outputs are not wired). The Tiny Tapeout tile wrapper and pins are not drawn.'],
          max_w=3200, title='pll_top: phase-locked loop, block level')


BLOCKS = [bias_ref_b, coarse_dac, fine_leg, ring_vco, pfd, charge_pump, loop_filter, tspc23, std23, divider,
          ref_buf, quad_div4]


def main():
    for f in BLOCKS:
        f()
    digital_symbol()
    pll_top()
    print('wrote', ', '.join(f.__name__ for f in BLOCKS) + ', pll_digital.sym, pll_top')


if __name__ == '__main__':
    main()
