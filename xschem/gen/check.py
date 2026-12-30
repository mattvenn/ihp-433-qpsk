#!/usr/bin/env python3
"""Check every xschem schematic against the bench netlist it was drawn from (Claude, 2026-12-26).

1. Netlist every xschem/*.sch headless (xschem -n -s -q -x); fail on 'IS MISSING' or an error in the log.
2. Flatten the xschem netlist and the bench deck (subcircuits expanded, names lower case, the block's 'vss' = the
   benches' node 0) and compare them device by device: type / model, every terminal's net, W, L, ng, m (MOS),
   w, l, m, b (rppd / rhigh), value (R, C, I). Device names are ignored; net names must match.
3. Mutation test: copies of three schematics with one width changed or two nets swapped must FAIL.

    tools/osic-mac python3 xschem/gen/check.py [--no-mutants]

References are the decks the benches wrote and simulated (build/..., not tracked). If one is missing, run its bench
(the command is printed). Intended differences from a bench (STATUS decisions newer than the bench) are applied to the
reference explicitly in REFS below and printed.
"""
import argparse
import collections
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
XDIR = os.path.dirname(HERE)
REPO = os.path.dirname(XDIR)
B = os.path.join(REPO, 'build')
NL = os.path.join(B, 'xschem')

SUFFIX = {'t': 1e12, 'g': 1e9, 'meg': 1e6, 'k': 1e3, 'm': 1e-3, 'u': 1e-6, 'n': 1e-9, 'p': 1e-12, 'f': 1e-15}


def num(v):
    v = v.strip().lower()
    m = re.fullmatch(r'([-+]?\d*\.?\d+(?:e[-+]?\d+)?)(meg|[tgkmunpf])?', v)
    if not m:
        raise ValueError(v)
    return float(m.group(1)) * SUFFIX.get(m.group(2), 1)


def parse(text):
    """-> (top element lines, {subckt: (ports, lines)}). Comments, dot-cards and .control blocks dropped."""
    lines, cur = [], None
    for raw in text.splitlines():
        if raw.startswith('+') and lines:
            lines[-1] += ' ' + raw[1:]
        else:
            lines.append(raw)
    top, subs, ctl = [], {}, False
    for ln in lines:
        s = ln.strip()
        if not s or s.startswith('*'):
            continue
        low = s.lower()
        if low.startswith('.control'):
            ctl = True
            continue
        if low.startswith('.endc'):
            ctl = False
            continue
        if ctl:
            continue
        if low.startswith('.subckt'):
            t = s.split()
            cur = t[1].lower()
            subs[cur] = ([p.lower() for p in t[2:] if '=' not in p], [])
            continue
        if low.startswith('.ends'):
            cur = None
            continue
        if s.startswith('.'):
            continue
        (subs[cur][1] if cur else top).append(s)
    return top, subs


MOS = re.compile(r'sg13_(lv|hv)_[np]mos$')


def leaf(tok, nets, params):
    """Normalised leaf device -> hashable key."""
    kind = tok[0].lower()
    if kind == 'x':
        model = params.pop('__model')
        if MOS.match(model):
            p = (('w', num(params['w'])), ('l', num(params['l'])), ('ng', num(params.get('ng', '1'))),
                 ('m', num(params.get('m', '1'))))
            return (model, tuple(nets), tuple((k, round(v, 15)) for k, v in p))
        if model in ('rppd', 'rhigh', 'rsil'):
            p = (('w', num(params['w'])), ('l', num(params['l'])), ('m', num(params.get('m', '1'))),
                 ('b', num(params.get('b', '0'))))
            return (model, tuple(nets), tuple((k, round(v, 15)) for k, v in p))
        return (model, tuple(nets), ())                     # standard cell
    if kind in 'rc':
        return (kind.upper(), tuple(sorted(nets)), (('value', round(num(params['__value']), 18)),))
    if kind == 'i':
        return ('I', tuple(nets), (('value', round(num(params['__value']), 15)),))
    raise ValueError(f'unsupported element {tok}')


def flatten(lines, subs, prefix='', netmap=None, keep=None):
    """Expand instances; returns a Counter of leaf keys. keep: regex on top-level element names."""
    netmap = netmap or {}
    out = collections.Counter()

    def net(n):
        n = n.lower()
        if n in netmap:
            return netmap[n]
        if n in ('0', 'gnd'):
            return '0'
        return prefix + n
    for s in lines:
        t = s.split()
        name = t[0]
        if keep is not None and not re.fullmatch(keep, name, re.I):
            continue
        k = name[0].lower()
        if k == 'x':
            pos = [x for x in t[1:] if '=' not in x]
            params = dict(x.split('=', 1) for x in t[1:] if '=' in x)
            model = pos[-1].lower()
            nets = pos[:-1]
            if model in subs:
                ports, body = subs[model]
                assert len(ports) == len(nets), (name, ports, nets)
                sub = {p: net(n) for p, n in zip(ports, nets)}
                out += flatten(body, subs, prefix + name.lower() + '.', sub)
            else:
                params['__model'] = model
                out[leaf(name, [net(n) for n in nets], params)] += 1
        elif k in 'rci':
            out[leaf(name, [net(t[1]), net(t[2])], {'__value': t[3]})] += 1
        elif k in 'vbe':
            continue                                    # sources / behavioural: bench stimulus, never in a block
        else:
            raise ValueError(s)
    return out


def rename(c, m):
    """Rename nets (exact names, after flattening) in a Counter of keys."""
    out = collections.Counter()
    for (model, nets, p), n in c.items():
        nn = tuple(m.get(x, x) for x in nets)
        if model in ('R', 'C'):
            nn = tuple(sorted(nn))
        out[(model, nn, p)] += n
    return out


def edit(c, old, new):
    """Replace one reference device (an intended change): old / new are keys."""
    assert c[old] >= 1, f'intended change not found in the reference: {old}'
    c[old] -= 1
    if not c[old]:
        del c[old]
    c[new] += 1


def deck(path, how):
    p = os.path.join(REPO, path)
    if not os.path.exists(p):
        sys.exit(f'reference deck {path} missing: run {how}')
    return parse(open(p).read())


def nmos_key(d, g, s, b, w, l, m, model='sg13_lv_nmos'):
    return (model, (d, g, s, b), (('w', round(w * 1e-6, 15)), ('l', round(l * 1e-6, 15)), ('ng', 1.0), ('m', float(m))))


# ---------------------------------------------------------------- references
def ref_bias():
    top, subs = deck('build/pn/ring/op_dc.spice', 'tools/osic-mac python3 sim/pn/isf.py --rbl 462 --cbbm 10 --fresh')
    # intended layout changes (layout/gen/bias_b.py, 2026-12-29): R1 (96 um) and RC (175 um) as series rppd
    # 0.5 x 16 um unit segments (6 and 11: RC becomes 176 um), 2 dummy segments, dummy MOS on the rails
    assert any(s.split()[0] == 'XR1' and 'l=96e-6' in s for s in top)
    assert any(s.split()[0] == 'XRC' and 'l=175e-6' in s for s in top)
    top = [s for s in top if s.split()[0] not in ('XR1', 'XRC')]
    for name, n, a in (('r1', 6, 'nr'), ('rc', 11, 'xc')):
        nodes = [a] + [f'{name}_{i}' for i in range(1, n)] + ['0']
        top += [f'XSEG{name}{i} {nodes[i]} {nodes[i + 1]} 0 rppd w=0.5e-6 l=16e-6' for i in range(n)]
    top += [f'XSEGD{i} 0 0 0 rppd w=0.5e-6 l=16e-6' for i in range(2)]
    top += ['XMND 0 0 0 0 sg13_lv_nmos w=2u l=4u ng=1 m=2', 'XMPD vdd vdd vdd vdd sg13_lv_pmos w=2u l=4u ng=1 m=8',   # 5 PMOS rows since the relayout of 2026-12-30
            'XMPDA vb vdd vdd vdd sg13_lv_pmos w=2u l=4u ng=1 m=1', 'XMPDB vbb vdd vdd vdd sg13_lv_pmos w=2u l=4u ng=1 m=1']
    keep = r'X(MN1|MN2|MP1|MP2|MS[1-6]|MA|MB|MPB|MPA|MCP[AB]|MCC[AB]|SEG\w+|MND|MPD|MPDA|MPDB)'
    c = flatten(top, subs, keep=keep)
    # the charge pump's two outputs (Matt, 2026-12-30): from the charge-pump bench (sim/cp/cplib.py biasnet(), subckt
    # cpbiasb in the cp_pfd deck), whose other bias B devices are this same core
    top2, subs2 = deck(*CP_DECK)
    c += flatten(subs2['cpbiasb'][1], subs2, keep=r'XMC[PC][IH]')
    return c, ['R1 / RC split into 6 / 11 rppd 16 um segments (RC 176 um) + layout dummies',
               '+ icp_ref (9 + 9) and hv_ref (8 + 8) outputs from the charge-pump bench (cplib.py biasnet)']


def ref_dac():
    top, subs = deck('build/pn/ring/op_dc.spice', 'tools/osic-mac python3 sim/pn/isf.py --rbl 462 --cbbm 10 --fresh')
    c = flatten(top, subs, keep=r'X(MD|MDB|RF|CF|RB|CBB|MBASE)')
    notes = []
    # bit legs: the op deck ties each gate to vbf or 0 for code 16; the schematic has the switches of
    # sim/dac/vbf_settling.py instead (gate node g<j>)
    top2, subs2 = deck('build/bias/vbf_settling/st_A.spice', 'tools/osic-mac python3 sim/dac/vbf_settling.py')
    sw = flatten(top2, subs2, keep=r'X(SW|SN|MB)\d')
    sw = rename(sw, {**{f'bit{j}': f'b{j}' for j in range(6)}, **{f'bitn{j}': f'bn{j}' for j in range(6)}})
    c += sw
    bits_op = flatten(top, subs, keep=r'XMBIT\d')
    for j in range(6):           # the op deck's bit legs are the same devices: check W / L / m agree
        assert sum(n for (mo, nets, p), n in bits_op.items() if dict(p)['m'] == 4 << j) == 1
        assert sum(n for (mo, nets, p), n in sw.items() if nets[1] == f'g{j}' and dict(p)['m'] == 4 << j) == 1
    notes.append('bit legs and gate switches from sim/dac/vbf_settling.py (their W / L / m checked against the op deck)')
    c[nmos_key('0', '0', '0', '0', 2, 5, 28)] += 1     # layout dummies (layout/gen/coarse_dac.py), all on vss
    notes.append('+ MDUM, 28 end dummies of the bit array (2/5 um, every terminal on vss; layout, 2026-12-29)')
    return c, notes


def ref_fine():
    top, subs = deck('build/pn/ring/op_dc.spice', 'tools/osic-mac python3 sim/pn/isf.py --rbl 462 --cbbm 10 --fresh')
    return rename(flatten(top, subs, keep=r'XF(M1|R|PD|PC|ND|NO)'), {'vc': 'vctrl'}), []


def ref_ring():
    top, subs = deck('build/bias/clkbuf_new_s4/tt_1.20_27_200_d2.spice',
                     'tools/osic-mac python3 sim/div/clkbuf.py --newcell --s4 1.15 --tag _new_s4')
    c = flatten(top, subs, keep=r'X[1-5]|Cvg|Cc|XRFB|XB\w+')
    # B4a as laid out (layout/gen/ring_vco.py, 2026-12-29): the bench's m = 4.6 / 9.2 fingers of 2 um become 4 / 8
    # fingers of 2.3 um (the same 9.2 / 18.4 um total)
    out = collections.Counter()
    for (model, nets, p), n in c.items():
        d = dict(p)
        if model.startswith('sg13_lv_') and nets[0] == 'ck' and abs(d['w'] - 2e-6) < 1e-12 and d['m'] in (4.6, 9.2):
            d['w'], d['m'] = 2.3e-6, {4.6: 4.0, 9.2: 8.0}[d['m']]
            p = tuple((k, round(d[k], 15)) for k, _ in p)
        if model.startswith('sg13_lv_') and nets[:2] == ('o1', 'g1') and dict(p)['m'] == 1.0:   # B1 x3
            d = dict(p)
            d['w'], d['m'] = (1.5e-6, 1.0) if 'nmos' in model else (1.5e-6, 2.0)
            p = tuple((k, round(d[k], 15)) for k, _ in p)
        if model == 'rhigh' and set(nets[:2]) == {'g1', 'o1'}:                                   # RFB 12 um
            d = dict(p); d['l'] = 12e-6
            p = tuple((k, round(d[k], 15)) for k, _ in p)
        out[(model, nets, p)] += n
    return out, ['B4a as laid out: 4 / 8 fingers of 2.3 um in place of the bench\'s m = 4.6 / 9.2 of 2 um (2026-12-29)',
                 'B1 x3 (N 1.5 um, P 2 x 1.5 um) and RFB 12 um in place of the bench\'s 0.5 / 1 um and 24 um (tap sweep, 2026-12-29)']


PFD_DECK = ('build/bias/cp_pfd_rinv0/tt_0.60_+0.spice',       # --rinv 0: no reset delay (Matt, 2026-12-30)
            'MAXPAR=2 tools/osic-mac python3 sim/cp/cp_pfd.py --pfd latch --pinv 5 --rinv 0 --drv nov --dts 0 --corners tt,ss,ff --vctrl 0.6 --tag rinv0')


def ref_pfd():
    top, subs = deck(*PFD_DECK)
    keep = r'X(p[ud]\d|ps[ud]|lt[ud]|lb[ud]|oqb?[ud]|dum[ud]|and|rn|i[ud]|TG[np][ud]|dl\w+|g\w+|T1\w+|L(up|upb|dn|dnb)[np])'
    return flatten(top, subs, keep=keep), []


# the charge pump's reference since 2026-12-30: cplib.py with Matt's real bias (bias B outputs, MNR 8, MNS 68 + 8 + 16,
# MNSr 17 + 2 + 4 with the trim switches, MHR and the hv sinks, mirrors 2/4 um; Cc_r 30 pF), code 2. The old ideal-source deck was
# build/bias/cp_pfd_nov_pvt/tt_1.20_20_0.60_+0.spice (Cc_r 10 pF).
CP_DECK = ('build/bias/cp_pfd_realbias/tt_0.60_+0.spice',
           'MAXPAR=1 tools/osic-mac python3 sim/cp/cp_pfd.py --pfd latch --pinv 5 --rinv 0 --drv nov --dts 0 --corners tt --vctrl 0.6 --tag realbias')


def ref_cp():
    top, subs = deck(*CP_DECK)
    c = flatten(top, subs, keep=r'I_\w+|XM\w+|Rz\w*|Cc\w*|Cdum')
    # intended layout changes (layout/gen/charge_pump.py, 2026-12-29): C_dum as an NMOS capacitor (4 x 8.75/5 um,
    # gate on dummy), Rz / Rz_r as rppd 1 um wide (7.5 / 3.66 um long: 2.0 / 1.0 kOhm), end dummies on the rails
    rp = lambda a, b_, l: ('rppd', (a, b_, '0'), (('w', 1e-06), ('l', l), ('m', 1.0), ('b', 0.0)))
    edit(c, ('C', ('0', 'dummy'), (('value', 2e-12),)), nmos_key('0', 'dummy', '0', '0', 8.75, 5, 4))
    edit(c, ('R', ('cz', 'o1'), (('value', 2000.0),)), rp('o1', 'cz', 7.5e-06))
    edit(c, ('R', ('cz_r', 'o1_r'), (('value', 1000.0),)), rp('o1_r', 'cz_r', 3.66e-06))
    c[nmos_key('0', '0', '0', '0', 2.5, 0.13, 2)] += 1
    c[nmos_key('0', '0', '0', '0', 2, 4, 10)] += 1    # MNSdum: 2/4 um since the 4 um mirrors, 10 since the relayout (2026-12-30)
    c[nmos_key('0', '0', '0', '0', 2, 4, 15, 'sg13_hv_nmos')] += 1   # MHdum: the hv mirror array's dummies (relayout 2026-12-30)
    c[nmos_key('vdd', 'vdd', 'vdd', 'vdd', 2, 0.13, 2, 'sg13_lv_pmos')] += 1
    c[nmos_key('vdd', 'vdd', 'vdd', 'vdd', 2, 0.5, 4, 'sg13_lv_pmos')] += 1
    return c, ['real bias (cplib.py bias "real", Matt 2026-12-30)',
               'layout: C_dum NMOS cap, Rz / Rz_r rppd, 4 end-dummy devices (2026-12-29)']


def ref_lf():
    # no bench netlist of the whole filter: the device form of sim/lf/lf_moscap.py (XN 0 g 0 0 sg13_lv_nmos w=2u l=5u)
    # with STATUS item 0w's finger counts, R rppd 0.5 x 123 um (STATUS item 0t, lf_res.py)
    c = collections.Counter()
    c[nmos_key('0', 'vctrl', '0', '0', 2, 5, 6)] += 1
    c[nmos_key('0', 'vc1', '0', '0', 2, 5, 81)] += 1
    c[('rppd', ('vctrl', 'vc1', '0'), (('w', 0.5e-6), ('l', 123e-6), ('m', 1.0), ('b', 0.0)))] += 1   # STATUS 0t (Matt)
    return c, ['hand reference (no bench of the whole filter): lf_moscap.py device form, STATUS 0w finger counts']


def ref_div():
    top, subs = deck('build/bias/div_chain6/tt_1.20_27_1.74_N69.spice',
                     'MAXPAR=2 tools/osic-mac python3 sim/div/div_chain6.py --corners tt@1.2@27 --ns 69')
    return flatten(top, subs, keep=r'X[1-6]'), []


def ref_refbuf():
    top, subs = deck('build/bias/ref_buf/tt.spice', 'MAXPAR=2 tools/osic-mac python3 sim/ref/ref_buf.py')
    k = 'inv2_100_0'
    c = flatten(top, subs, keep=rf'X[12]_{k}')
    return rename(c, {f'in_{k}': 'in', f'n_{k}': 'n', f'out_{k}': 'out', f'vd_{k}': 'vdd', f'vs_{k}': '0'}), []


def ref_quad():
    # Matt, 2026-12-29: TSPC flip-flops (sim/quad/tspcq.py) replace sg13g2_dfrbp_1 (the old bench: sim/quad/tpair_shift.py)
    top, subs = deck('build/bias/tspc_quad/tt_1.74.spice', 'MAXPAR=2 tools/osic-mac python3 sim/quad/tspc_quad.py')
    return flatten(top, subs, keep=r'X(A|B|C|DD|D1)'), []


REFS = {'bias_ref_b': ref_bias, 'coarse_dac': ref_dac, 'fine_leg': ref_fine, 'ring_vco': ref_ring, 'pfd': ref_pfd,
        'charge_pump': ref_cp, 'loop_filter': ref_lf, 'divider': ref_div, 'ref_buf': ref_refbuf, 'quad_div4': ref_quad}


# ---------------------------------------------------------------- xschem side
def netlist(sch, cwd=XDIR, outdir=NL):
    os.makedirs(outdir, exist_ok=True)
    name = os.path.basename(sch)[:-4]
    p = subprocess.run(['xschem', '-n', '-s', '-q', '-x', '-o', outdir, sch], cwd=cwd, capture_output=True, text=True)
    log = p.stdout + p.stderr
    path = os.path.join(outdir, name + '.spice')
    text = open(path).read() if os.path.exists(path) else ''
    problems = []
    if not text:
        problems.append('no netlist written')
    if 'IS MISSING' in text:
        problems.append(f"{text.count('IS MISSING')} x IS MISSING")
    if re.search(r'error', log, re.I):
        problems.append('error in the xschem log: ' + [l for l in log.splitlines() if re.search('error', l, re.I)][0])
    return text, problems


def xs_devices(text):
    top, subs = parse(text)
    return rename(flatten(top, subs), {'vss': '0'})


def compare(a, b):
    """a: xschem, b: reference. Returns (ok, report lines)."""
    extra, missing = a - b, b - a
    rep = []
    for k, n in sorted(missing.items(), key=str):
        rep.append(f'    only in the bench   x{n}: {k}')
    for k, n in sorted(extra.items(), key=str):
        rep.append(f'    only in the xschem  x{n}: {k}')
    return not extra and not missing, rep


def check_block(name, text=None):
    if text is None:
        text, probs = netlist(name + '.sch')
    ref, notes = REFS[name]()
    ok, rep = compare(xs_devices(text), ref)
    return ok, sum(ref.values()), notes, rep


MUTANTS = [   # (schematic, what, old text, new text)
    ('coarse_dac', 'MD finger width 2u -> 2.5u', 'name=MD\nl=5u\nw=2u', 'name=MD\nl=5u\nw=2.5u'),
    ('charge_pump', 'MPU gate upb -> up (two nets swapped on the steering pair)', None, None),
    ('tspc23', 'S4nc fingers m=4 -> m=3 (inside the divider hierarchy)', 'name=S4nc\nl=0.13u\nw=2u\nng=1\nm=4',
     'name=S4nc\nl=0.13u\nw=2u\nng=1\nm=3'),
    ('quad_ff', 'S4nc fingers m=4 -> m=3 (inside quad_div4)', 'name=S4nc\nl=0.13u\nw=2u\nng=1\nm=4',
     'name=S4nc\nl=0.13u\nw=2u\nng=1\nm=3'),
]


def mutant(sch, what, old, new):
    mdir = os.path.join(B, 'xschem_mut')
    shutil.rmtree(mdir, ignore_errors=True)
    shutil.copytree(XDIR, mdir, ignore=shutil.ignore_patterns('gen'))
    p = os.path.join(mdir, sch + '.sch')
    t = open(p).read()
    if old is None:      # swap the gate labels of MPU (upb) and MPUD (up): find the labels at their gate pins
        insts = re.findall(r'C \{(\S+)\} (\S+) (\S+) \d \d \{name=(\S+)\n', t)
        pos = {n: (float(x), float(y)) for _, x, y, n in insts}
        gx = {n: (pos[n][0] - 20, pos[n][1]) for n in ('MPU', 'MPUD')}

        def lab_at(pt):
            for m in re.finditer(r'C \{devices/lab_pin.sym\} (\S+) (\S+) \d \d \{name=\S+\nsig_type=std_logic\nlab=(\S+)\}', t):
                if (float(m.group(1)), float(m.group(2))) == pt:
                    return m
        a, b = lab_at(gx['MPU']), lab_at(gx['MPUD'])
        ta, tb = a.group(0), b.group(0)
        t = t.replace(ta, '@@A@@').replace(tb, ta.replace('lab=upb', 'lab=up')).replace('@@A@@', tb.replace('lab=up', 'lab=upb'))
    else:
        assert old in t, (sch, old)
        t = t.replace(old, new, 1)
    open(p, 'w').write(t)
    top = {'tspc23': 'divider', 'quad_ff': 'quad_div4'}.get(sch, sch)
    text, probs = netlist(top + '.sch', cwd=mdir, outdir=os.path.join(B, 'xschem_mut_nl'))
    ok, n, notes, rep = check_block(top, text)
    return ok, rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--no-mutants', action='store_true')
    A = ap.parse_args()
    allok = True
    print('1. Headless netlisting (xschem -n -s -q -x):')
    texts = {}
    for f in sorted(os.listdir(XDIR)):
        if f.endswith('.sch'):
            text, probs = netlist(f)
            texts[f[:-4]] = text
            allok &= not probs
            print(f'   {f:18s} {"OK" if not probs else "FAIL: " + "; ".join(probs)}')
    print('\n2. Device-by-device comparison with the bench netlists:')
    for name in REFS:
        ok, n, notes, rep = check_block(name, texts[name])
        allok &= ok
        print(f'   {name:12s} {"MATCH" if ok else "DIFFER"} ({n} devices)' + ''.join(f'; {x}' for x in notes))
        for r in rep[:20]:
            print(r)
    if not A.no_mutants:
        print('\n3. Mutation test (each must DIFFER):')
        for sch, what, old, new in MUTANTS:
            ok, rep = mutant(sch, what, old, new)
            allok &= not ok
            print(f'   {sch}: {what}: {"DIFFER (as it should)" if not ok else "MATCH (the check is blind!)"}')
            for r in rep[:4]:
                print(r)
    print('\nALL PASS' if allok else '\nFAILURES above')
    return 0 if allok else 1


if __name__ == '__main__':
    sys.exit(main())
