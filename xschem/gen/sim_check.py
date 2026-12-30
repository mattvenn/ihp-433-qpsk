#!/usr/bin/env python3
"""Swap test: put the xschem netlist of a block into its own bench deck in place of the bench's devices, run it, and
compare with the bench's result (Claude, 2026-12-26). Same stimulus, same analysis, same probes (moved into the block's
hierarchy), so any wiring or size error shows as a different number.

    tools/osic-mac python3 xschem/gen/check.py --no-mutants      # first: writes build/xschem/*.spice
    tools/osic-mac python3 xschem/gen/sim_check.py [case ...]     # cases: dac dacpex dacpex_rd ring ringpex cp cppex quad div (default all)

At most 2 ngspice at once, 1 thread each. Run time about 10 min on the Mac (the divider deck is the longest).
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
NL = os.path.join(REPO, 'build', 'xschem')
RUN = os.path.join(REPO, 'build', 'xschem_sim')
os.makedirs(RUN, exist_ok=True)
txt = open(os.path.join(REPO, '.spiceinit')).read()
open(os.path.join(RUN, '.spiceinit'), 'w').write(re.sub(r'set num_threads=\d+', 'set num_threads=1', txt))


def subckts(*names):
    """The xschem netlists as real subcircuits (xschem comments out the top .subckt / .ends)."""
    out = ''
    for n in names:
        t = open(os.path.join(NL, n + '.spice')).read()
        t = re.sub(r'^\*\*\.subckt', '.subckt', t, flags=re.M)
        t = re.sub(r'^\*\*\.ends', '.ends', t, flags=re.M)
        t = re.sub(r'^\.end\s*$', '', t, flags=re.M)
        out += t + '\n'
    return out


def header(n):
    t = open(os.path.join(NL, n + '.spice')).read()
    return re.search(r'^\*\*\.subckt \S+ (.*)$', t, re.M).group(1).split()


def inst(name, block, **nets):
    return f'{name} ' + ' '.join(nets.get(p, p) for p in header(block)) + f' {block}\n'


def swap(deck, drop, add, keep_nodes, hier):
    """Remove the top-level elements matching drop (and subckts named in drop), add the xschem block; probes
    v(node) of nodes now inside the block become v(hier.node)."""
    out, insub = [], False
    for ln in deck.splitlines():
        low = ln.strip().lower()
        if low.startswith('.subckt'):
            insub = True
        if not insub and ln and not ln.startswith(('.', '*', '+')) and re.fullmatch(drop, ln.split()[0], re.I):
            continue
        if low.startswith('.ends'):
            insub = False
        if low.startswith(('wrdata', '.ic', 'echo', 'meas', '.save', 'save')):
            ln = re.sub(r'v\(([\w.]+)\)', lambda m: m.group(0) if m.group(1).lower() in keep_nodes
                        else f'v({hier}.{m.group(1)})', ln)
        out.append(ln)
    t = '\n'.join(out)
    i = t.lower().index('.control')
    return t[:i] + add + t[i:]


def ngspice(name, deck):
    open(os.path.join(RUN, name + '.spice'), 'w').write(deck)
    p = subprocess.run(['ngspice', '-b', name + '.spice'], cwd=RUN, capture_output=True, text=True)
    log = p.stdout + p.stderr
    open(os.path.join(RUN, name + '.log'), 'w').write(log)
    bad = [k for k in ('singular', 'Transient op started', 'too small', 'rror') if k.lower() in log.lower()]
    return log, bad


def grab(log, key):
    for line in log.splitlines():
        p = line.split()
        if p and p[0] == key:
            return [float(x) for x in p[1:]]
    raise RuntimeError(f'{key} not in log')


def wave_diff(a, b, cols):
    """Max |difference| of columns (wrdata: t, v, t, v, ...) on a's time grid."""
    A, Bv = np.loadtxt(a), np.loadtxt(b)
    d = 0.0
    for c in cols:
        d = max(d, np.max(np.abs(A[:, 2 * c + 1] - np.interp(A[:, 0], Bv[:, 0], Bv[:, 2 * c + 1]))))
    return d


def cross(t, y, lv):
    k = np.where((y[:-1] < lv) & (y[1:] >= lv))[0]
    return t[k] + (lv - y[k]) * (t[k + 1] - t[k]) / (y[k + 1] - y[k])


R = {}


# ---------------------------------------------------------------- cases
def case_dac():
    """Bias B + coarse DAC (code 16) + fine leg, vg held at 0.29 V: the sink current and the filtered gates."""
    d = open(os.path.join(REPO, 'build/pn/ring/op_dc.spice')).read()
    d = d.replace('echo "OPDC $&v(vbf) $&v(vbbf)"', 'echo "OPDC $&v(vbf) $&v(vbbf) $&i(Vhold) $&v(vb) $&v(vbb)"')
    src = ''.join(f'Vb{j} b{j} 0 {1.2 if j == 4 else 0}\nVbn{j} bn{j} 0 {0 if j == 4 else 1.2}\n' for j in range(6))
    add = (subckts('bias_ref_b', 'coarse_dac', 'fine_leg') + src + inst('Xbias', 'bias_ref_b', vss='0')
           + inst('Xdac', 'coarse_dac', vss='0') + inst('Xfine', 'fine_leg', vss='0', vctrl='vc'))
    xs = swap(d, r'X\w+', add, {'vb', 'vbb', 'vg'}, 'xdac')
    (lb, bb), (lx, bx) = run2([('dac_bench', d), ('dac_xschem', xs)])
    vb, vx = grab(lb, 'OPDC'), grab(lx, 'OPDC')
    R['dac'] = (bb + bx, [('sink current into vg (code 16, vg 0.29 V)', -vb[2] * 1e6, -vx[2] * 1e6, 'uA'),
                          ('vbf', vb[0], vx[0], 'V'), ('vbbf', vb[1], vx[1], 'V'), ('vb', vb[3], vx[3], 'V')])


def case_dacpex():
    """case_dac with bias B and the fine leg replaced by their layout extractions (layout/pex/bias_b.spice,
    layout/pex/fine_leg.spice; layout/gen/bias_b.py, fine_leg.py, Claude 2026-12-29); the DAC stays the xschem sheet."""
    d = open(os.path.join(REPO, 'build/pn/ring/op_dc.spice')).read()
    d = d.replace('echo "OPDC $&v(vbf) $&v(vbbf)"', 'echo "OPDC $&v(vbf) $&v(vbbf) $&i(Vhold) $&v(vb) $&v(vbb)"')
    src = ''.join(f'Vb{j} b{j} 0 {1.2 if j == 4 else 0}\nVbn{j} bn{j} 0 {0 if j == 4 else 1.2}\n' for j in range(6))
    pex = ''.join(open(os.path.join(REPO, 'layout/pex', f + '.spice')).read() + '\n' for f in ('bias_b', 'fine_leg'))
    add = (subckts('coarse_dac') + pex + src + inst('Xbias', 'bias_ref_b', vss='0').replace(' bias_ref_b', ' bias_b')
           + inst('Xdac', 'coarse_dac', vss='0') + inst('Xfine', 'fine_leg', vss='0', vctrl='vc'))
    xs = swap(d, r'X\w+', add, {'vb', 'vbb', 'vg'}, 'xdac')
    add_s = (subckts('bias_ref_b', 'coarse_dac', 'fine_leg') + src + inst('Xbias', 'bias_ref_b', vss='0')
             + inst('Xdac', 'coarse_dac', vss='0') + inst('Xfine', 'fine_leg', vss='0', vctrl='vc'))
    xsch = swap(d, r'X\w+', add_s, {'vb', 'vbb', 'vg'}, 'xdac')
    (lx, bx), (lp, bp) = run2([('dac_xschem', xsch), ('dac_pex', xs)])
    vx, vp = grab(lx, 'OPDC'), grab(lp, 'OPDC')
    R['dacpex'] = (bx + bp, [('sink current into vg (code 16, vg 0.29 V) xschem | pex', -vx[2] * 1e6, -vp[2] * 1e6, 'uA'),
                             ('vbf', vx[0], vp[0], 'V'), ('vbbf', vx[1], vp[1], 'V'), ('vb', vx[3], vp[3], 'V'),
                             ('vbb', vx[4], vp[4], 'V')])


def case_ring():
    """Ring + clock buffer + TSPC cell (/2) at 200 uA, tt: the bench deck with ring_vco and tspc23 swapped in."""
    base = 'build/bias/clkbuf_new_s4/tt_1.20_27_200_d2'
    d = open(os.path.join(REPO, base + '.spice')).read()
    add = (subckts('ring_vco', 'tspc23') + inst('Xvco', 'ring_vco', vss='0')
           + inst('Xcell', 'tspc23', vss='0'))
    xs = swap(d, r'X[1-5]|Cvg|Cc|XRFB|XB\w+|X(S[1-4]|N|H[1-4]|MO|ML[12])\w+', add, {'vg', 'ck', 'q'}, 'xvco')
    xs = xs.replace('wrdata tt_1.20_27_200_d2.dat', 'wrdata ring_xschem.dat')
    (_, bx), = run2([('ring_xschem', xs)])

    def freq(path):
        a = np.loadtxt(path)
        t, n1, ck, q = a[:, 0], a[:, 1], a[:, 7], a[:, 9]
        late = t > 20e-9
        mid = (n1[late].min() + n1[late].max()) / 2
        rc = cross(t[late], n1[late], mid)
        f = (len(rc) - 1) / (rc[-1] - rc[0])
        qr = cross(t[late], q[late], 0.6)
        return f, np.median(np.diff(qr)) * f
    fb, nb = freq(os.path.join(REPO, base + '.dat'))
    fx, nx = freq(os.path.join(RUN, 'ring_xschem.dat'))
    dv = wave_diff(os.path.join(REPO, base + '.dat'), os.path.join(RUN, 'ring_xschem.dat'), [0, 1, 2, 3, 4])
    R['ring'] = (bx, [('ring frequency (200 uA, tt, tap + cell /2)', fb / 1e6, fx / 1e6, 'MHz'),
                      ('q period in ring cycles', nb, nx, ''), ('max |dv| n1, vg, g1, ck, q', 0, dv * 1e3, 'mV')])



def _pex_sub(name):
    """layout/pex/<name>.spice (layout/gen/rd_pex.sh): the same .subckt line as the xschem netlist."""
    return open(os.path.join(REPO, 'layout/pex', name + '.spice')).read() + '\n'


def case_ringpex():
    """case_ring with ring_vco replaced by its layout extraction (layout/pex/ring_vco.spice, C only; layout/gen/
    ring_vco.py, Claude 2026-12-29). The extraction has no Cvg / Cw (wiring estimates): its own wiring instead."""
    base = 'build/bias/clkbuf_new_s4/tt_1.20_27_200_d2'
    d = open(os.path.join(REPO, base + '.spice')).read()
    drop = r'X[1-5]|Cvg|Cc|XRFB|XB\w+|X(S[1-4]|N|H[1-4]|MO|ML[12])\w+'
    out = {}
    for tag, sub in (('xschem', subckts('ring_vco')), ('pex', _pex_sub('ring_vco'))):
        add = sub + subckts('tspc23') + inst('Xvco', 'ring_vco', vss='0') + inst('Xcell', 'tspc23', vss='0')
        xs = swap(d, drop, add, {'vg', 'ck', 'q'}, 'xvco')
        if tag == 'pex':      # the bench's own 100 fF on vg stays (the xschem sheet holds it as Cvg)
            xs = xs.replace('Xvco ', 'Cvgb vg 0 100f\nXvco ', 1)
        out[tag] = xs.replace('wrdata tt_1.20_27_200_d2.dat', f'wrdata ring_{tag}p.dat')
    (lx, bx), (lp, bp) = run2([('ring_xschemp', out['xschem']), ('ring_pexp', out['pex'])])

    def freq(path):
        a = np.loadtxt(path)
        t, n1, q = a[:, 0], a[:, 1], a[:, 9]
        late = t > 20e-9
        mid = (n1[late].min() + n1[late].max()) / 2
        rc = cross(t[late], n1[late], mid)
        f = (len(rc) - 1) / (rc[-1] - rc[0])
        return f, np.median(np.diff(cross(t[late], q[late], 0.6))) * f
    fx, nx = freq(os.path.join(RUN, 'ring_xschemp.dat'))
    fp, np_ = freq(os.path.join(RUN, 'ring_pexp.dat'))
    R['ringpex'] = (bx + bp, [('ring frequency (200 uA, tt, tap + cell /2) xschem | pex', fx / 1e6, fp / 1e6, 'MHz'),
                              ('q period in ring cycles', nx, np_, '')])


def case_dacpex_rd():
    """case_dac with the coarse DAC replaced by its layout extraction (layout/pex/coarse_dac.spice, C only;
    layout/gen/coarse_dac.py, Claude 2026-12-29); bias B and the fine leg stay the xschem sheets."""
    d = open(os.path.join(REPO, 'build/pn/ring/op_dc.spice')).read()
    d = d.replace('echo "OPDC $&v(vbf) $&v(vbbf)"', 'echo "OPDC $&v(vbf) $&v(vbbf) $&i(Vhold) $&v(vb) $&v(vbb)"')
    src = ''.join(f'Vb{j} b{j} 0 {1.2 if j == 4 else 0}\nVbn{j} bn{j} 0 {0 if j == 4 else 1.2}\n' for j in range(6))
    out = {}
    for tag, sub in (('xschem', subckts('coarse_dac')), ('pex', _pex_sub('coarse_dac'))):
        add = (subckts('bias_ref_b', 'fine_leg') + sub + src + inst('Xbias', 'bias_ref_b', vss='0')
               + inst('Xdac', 'coarse_dac', vss='0') + inst('Xfine', 'fine_leg', vss='0', vctrl='vc'))
        out[tag] = swap(d, r'X\w+', add, {'vb', 'vbb', 'vg'}, 'xdac')
    (lx, bx), (lp, bp) = run2([('dacrd_xschem', out['xschem']), ('dacrd_pex', out['pex'])])
    vx, vp = grab(lx, 'OPDC'), grab(lp, 'OPDC')
    R['dacpex_rd'] = (bx + bp, [('sink current into vg (code 16, vg 0.29 V) xschem | pex', -vx[2] * 1e6, -vp[2] * 1e6,
                                 'uA'), ('vbf', vx[0], vp[0], 'V'), ('vbbf', vx[1], vp[1], 'V'),
                                ('vb', vx[3], vp[3], 'V'), ('vbb', vx[4], vp[4], 'V')])

def case_cp():
    """Charge pump DC, tt, 27 C, 1.2 V, VAPWR 3.3 V, Vctrl 0.6 V: UP current (UP on, DN off) and DN current into Vctrl.
    Since 2026-12-30 (Matt's real bias): the bench is sim/cp/cplib.py bufnet() + cpnet(replica="real") with bias B's
    bench copy (cpbiasb, trim code 2); the xschem side is the bias_ref_b and charge_pump sheets (trim tied to code 2,
    bias B's vb / vbb loaded by the DAC's two diodes as in the bench). Bias B's RC is 176 um in the sheet (175 in the
    bench), so the two differ by a few 0.1 %."""
    sys.path.insert(0, os.path.join(REPO, 'sim', 'cp'))
    from cplib import cpnet, bufnet, LIBS
    head = LIBS.format(c='tt') + '.temp 27\nVdd vdd 0 1.2\nVap vapwr 0 3.3\nVc vctrl 0 0.6\n'
    ctl = """Vup up 0 1.2
Vupb upb 0 0
Vdn dn 0 0
Vdnb dnb 0 1.2
.nodeset v(pb)=0.7
.control
op
echo "CPUP $&i(Vc) $&v(icp_ref) $&v(hv_ref)"
alter Vup dc=0
alter Vupb dc=1.2
alter Vdn dc=1.2
alter Vdnb dc=0
op
echo "CPDN $&i(Vc) $&v(pb)"
.endc
.end
"""
    bench = head + bufnet() + cpnet(replica='real') + ctl
    xs = (head + '.lib cornerRES.lib res_typ\n' + subckts('bias_ref_b', 'charge_pump') + inst('Xbias', 'bias_ref_b', vss='0')
          + 'XMD vb vb 0 0 sg13_lv_nmos w=2u l=5u ng=1 m=56\nXMDB vbb vbb 0 0 sg13_lv_nmos w=2u l=2u ng=1 m=18\n'
          + inst('Xcp', 'charge_pump', vss='0', icp_trim0='0', icp_trim1='vdd') + ctl.replace('v(pb)', 'v(xcp.pb)'))
    (lb, bb), (lx, bx) = run2([('cp_bench', bench), ('cp_xschem', xs)])
    vb = grab(lb, 'CPUP') + grab(lb, 'CPDN')
    vx = grab(lx, 'CPUP') + grab(lx, 'CPDN')
    R['cp'] = (bb + bx, [('|UP current| at Vctrl 0.6 V', abs(vb[0]) * 1e6, abs(vx[0]) * 1e6, 'uA'),
                         ('|DN current| at Vctrl 0.6 V (trim code 2)', abs(vb[3]) * 1e6, abs(vx[3]) * 1e6, 'uA'),
                         ('pb (DN state)', vb[4], vx[4], 'V'), ('icp_ref', vb[1], vx[1], 'V'), ('hv_ref', vb[2], vx[2], 'V')])


def case_cppex():
    """case_cp, the xschem sheets against the layout extraction of the charge pump (layout/pex/charge_pump.spice,
    layout/gen/charge_pump.py; relaid out 2026-12-30 with the real bias, Claude) with bias B's sheet feeding both, the
    trim at code 2 and Cc_r outside it (sim/cp/cplib.py pexnet(bias='none')); and a third deck with bias B's extraction
    as well (layout/pex/bias_b.spice, pexnet(bias='pex'))."""
    sys.path.insert(0, os.path.join(REPO, 'sim', 'cp'))
    from cplib import pexnet, LIBS, DAC_DIODES
    head = LIBS.format(c='tt') + '.temp 27\nVdd vdd 0 1.2\nVap vapwr 0 3.3\nVc vctrl 0 0.6\n'
    ctl = """Vup up 0 1.2
Vupb upb 0 0
Vdn dn 0 0
Vdnb dnb 0 1.2
.nodeset v(pb)=0.7
.control
op
echo "CPUP $&i(Vc) $&v(icp_ref) $&v(hv_ref)"
alter Vup dc=0
alter Vupb dc=1.2
alter Vdn dc=1.2
alter Vdnb dc=0
op
echo "CPDN $&i(Vc) $&v(pb)"
.endc
.end
"""
    xs = (head + '.lib cornerRES.lib res_typ\n' + subckts('bias_ref_b', 'charge_pump') + inst('Xbias', 'bias_ref_b', vss='0')
          + DAC_DIODES + inst('Xcp', 'charge_pump', vss='0', icp_trim0='0', icp_trim1='vdd') + ctl.replace('v(pb)', 'v(xcp.pb)'))
    px = (head + subckts('bias_ref_b') + inst('Xbias', 'bias_ref_b', vss='0') + DAC_DIODES + pexnet(bias='none', trim=2)
          + ctl)
    pa = head + pexnet(bias='pex', trim=2) + ctl
    (lx, bx), (lp, bp) = run2([('cp_xschem', xs), ('cp_pex', px)])
    (la, ba), = run2([('cp_pexall', pa)])
    v = [[abs(grab(lg, 'CPUP')[0]), abs(grab(lg, 'CPDN')[0]), grab(lg, 'CPDN')[1], grab(lg, 'CPUP')[1], grab(lg, 'CPUP')[2]]
         for lg in (lx, lp, la)]
    names = ['|UP current| at Vctrl 0.6 V, code 2', '|DN current|', 'pb (DN state)', 'icp_ref', 'hv_ref']
    units = ['uA', 'uA', 'V', 'V', 'V']
    sc = [1e6, 1e6, 1, 1, 1]
    R['cppex'] = (bx + bp, [(f'{n} xschem | pex', v[0][k] * sc[k], v[1][k] * sc[k], units[k]) for k, n in enumerate(names)])
    R['cppex_bias'] = (bx + ba, [(f'{n} xschem | pex (+ bias B pex)', v[0][k] * sc[k], v[2][k] * sc[k], units[k])
                                 for k, n in enumerate(names)])


def case_quad():
    base = 'build/bias/tspc_quad/tt_1.74'      # TSPC version (Matt, 2026-12-29; bench sim/quad/tspc_quad.py)
    d = open(os.path.join(REPO, base + '.spice')).read()
    d = re.sub(r'^\.subckt quad_ff .*?^\.ends.*?$', '', d, flags=re.M | re.S | re.I)   # the bench's own cell
    add = subckts('quad_div4') + inst('Xq', 'quad_div4', vss='0')
    xs = swap(d, r'X(A|B|C|DD|D1)', add, {'ck'}, 'xq').replace('wrdata tt_1.74.dat', 'wrdata quad_xschem.dat')
    (_, bx), = run2([('quad_xschem', xs)])

    def phases(path):
        a = np.loadtxt(path)
        t, T = a[:, 0], 1 / 1.74e9
        r = [cross(t, a[:, 2 * i + 1], 0.6) for i in range(4)]
        r1 = r[0][r[0] > 16 * T]
        return [np.median([((x - r1[r1 <= x].max()) / (4 * T)) * 360 for x in rk[rk > 16 * T] if (r1 <= x).any()])
                for rk in r[1:]]
    pb, px = phases(os.path.join(REPO, base + '.dat')), phases(os.path.join(RUN, 'quad_xschem.dat'))
    dv = wave_diff(os.path.join(REPO, base + '.dat'), os.path.join(RUN, 'quad_xschem.dat'), [0, 1, 2, 3])
    R['quad'] = (bx, [(f'phase of tap {k} against A (1.74 GHz, tt)', b, x, 'deg') for k, b, x in zip('BCD', pb, px)]
                 + [('max |dv| qa..qd', 0, dv * 1e3, 'mV')])


def case_div():
    base = 'build/bias/div_chain6/tt_1.20_27_1.74_N69'
    d = open(os.path.join(REPO, base + '.spice')).read()
    d = re.sub(r'^\.subckt (tspc23|std23) .*?^\.ends.*?$', '', d, flags=re.M | re.S | re.I)   # the bench's cells
    add = subckts('divider') + inst('Xdiv', 'divider', vss='0')
    xs = swap(d, r'X[1-6]', add, {'ck', 'q6', 'mo1', 'mo6', 'p0'}, 'xdiv')
    xs = xs.replace('wrdata tt_1.20_27_1.74_N69.txt', 'wrdata div_xschem.txt')
    (_, bx), = run2([('div_xschem', xs)])

    def periods(path):
        a = np.loadtxt(path)
        t = a[:, 0]
        ck, q6 = cross(t, a[:, 1], 0.6), cross(t, a[:, 3], 0.6)
        return [int(round(((ck > q6[i]) & (ck <= q6[i + 1])).sum())) for i in range(len(q6) - 1)]
    pb, px = periods(os.path.join(REPO, base + '.txt')), periods(os.path.join(RUN, 'div_xschem.txt'))
    dv = wave_diff(os.path.join(REPO, base + '.txt'), os.path.join(RUN, 'div_xschem.txt'), [1, 2, 5])
    R['div'] = (bx, [('q6 periods in ring cycles (N 69, tt)', ' '.join(map(str, pb)), ' '.join(map(str, px)), ''),
                     ('max |dv| q6, q1, mo1', 0, dv * 1e3, 'mV')])


def run2(jobs):
    with ThreadPoolExecutor(2) as ex:
        return list(ex.map(lambda j: ngspice(*j), jobs))


CASES = {'cppex': case_cppex, 'ringpex': case_ringpex, 'dacpex_rd': case_dacpex_rd, 'dac': case_dac, 'dacpex': case_dacpex, 'ring': case_ring, 'cp': case_cp, 'quad': case_quad, 'div': case_div}


def main():
    names = sys.argv[1:] or list(CASES)
    for n in names:
        before = set(R)
        CASES[n]()
        for k in [n] + sorted(set(R) - before - {n}):      # a case may add more result sets (cppex: cppex_bias)
            bad, rows = R[k]
            print(f'{k}: ' + ('log clean' if not bad else 'LOG PROBLEMS: ' + ', '.join(bad)), flush=True)
            for lab, b, x, u in rows:
                if isinstance(b, str):
                    print(f'   {lab:48s} bench {b}   xschem {x}')
                else:
                    print(f'   {lab:48s} bench {b:12.6g}   xschem {x:12.6g} {u}')


if __name__ == '__main__':
    main()
