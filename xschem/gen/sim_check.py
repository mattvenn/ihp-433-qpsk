#!/usr/bin/env python3
"""Swap test: put the xschem netlist of a block into its own bench deck in place of the bench's devices, run it, and
compare with the bench's result (Claude, 2026-12-26). Same stimulus, same analysis, same probes (moved into the block's
hierarchy), so any wiring or size error shows as a different number.

    tools/osic-mac python3 xschem/gen/check.py --no-mutants      # first: writes build/xschem/*.spice
    tools/osic-mac python3 xschem/gen/sim_check.py [case ...]     # cases: dac ring cp quad div (default all)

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


def case_cp():
    """Charge pump DC, tt, 1.2 V, Vctrl 0.6 V: UP current (UP on, DN off) and DN current into Vctrl."""
    d = open(os.path.join(REPO, 'build/bias/cp_pfd_nov_pvt/tt_1.20_20_0.60_+0.spice')).read()
    lines = [ln for ln in d.splitlines() if not ln.startswith('.ic')]
    head = '\n'.join(lines[:8]) + '\n'      # title, 2 libs, include, temp, Vdd, Vap, Vc
    cpl = '\n'.join(ln for ln in lines if re.match(r'(I_\w+|XM\w+|Rz\w*|Cc\w*|Cdum)\s', ln)) + '\n'
    ctl = """Vup up 0 1.2
Vupb upb 0 0
Vdn dn 0 0
Vdnb dnb 0 1.2
.nodeset v(pb)=0.64
.control
op
echo "CPUP $&i(Vc)"
alter Vup dc=0
alter Vupb dc=1.2
alter Vdn dc=1.2
alter Vdnb dc=0
op
echo "CPDN $&i(Vc) $&v(pb)"
.endc
.end
"""
    bench = head + cpl + ctl
    xs = head + subckts('charge_pump') + inst('Xcp', 'charge_pump', vss='0') + ctl.replace('v(pb)', 'v(xcp.pb)')
    (lb, bb), (lx, bx) = run2([('cp_bench', bench), ('cp_xschem', xs)])
    vb = [-grab(lb, 'CPUP')[0]] + grab(lb, 'CPDN')
    vx = [-grab(lx, 'CPUP')[0]] + grab(lx, 'CPDN')
    R['cp'] = (bb + bx, [('|UP current| at Vctrl 0.6 V', abs(vb[0]) * 1e6, abs(vx[0]) * 1e6, 'uA'),
                         ('|DN current| at Vctrl 0.6 V', abs(vb[1]) * 1e6, abs(vx[1]) * 1e6, 'uA'), ('pb (DN state)', vb[2], vx[2], 'V')])


def case_quad():
    base = 'build/bias/tpair_shift/tt_1.74'
    d = open(os.path.join(REPO, base + '.spice')).read()
    add = subckts('quad_div4') + inst('Xq', 'quad_div4', vss='0')
    xs = swap(d, r'X(A|B|C|DD|D[1-4]|I[abcd])', add, {'ck'}, 'xq').replace('wrdata tt_1.74.dat', 'wrdata quad_xschem.dat')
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


CASES = {'dac': case_dac, 'ring': case_ring, 'cp': case_cp, 'quad': case_quad, 'div': case_div}


def main():
    names = sys.argv[1:] or list(CASES)
    for n in names:
        CASES[n]()
        bad, rows = R[n]
        print(f'{n}: ' + ('log clean' if not bad else 'LOG PROBLEMS: ' + ', '.join(bad)), flush=True)
        for lab, b, x, u in rows:
            if isinstance(b, str):
                print(f'   {lab:48s} bench {b}   xschem {x}')
            else:
                print(f'   {lab:48s} bench {b:12.6g}   xschem {x:12.6g} {u}')


if __name__ == '__main__':
    main()
