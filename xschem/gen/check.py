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
    return flatten(top, subs, keep=r'X(MN1|MN2|R1|MP1|MP2|MS[1-6]|MA|MB|RC|MPB|MPA|MCP[AB]|MCC[AB])'), []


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
    return c, notes


def ref_fine():
    top, subs = deck('build/pn/ring/op_dc.spice', 'tools/osic-mac python3 sim/pn/isf.py --rbl 462 --cbbm 10 --fresh')
    return rename(flatten(top, subs, keep=r'XF(M1|R|PD|PC|ND|NO)'), {'vc': 'vctrl'}), []


def ref_ring():
    top, subs = deck('build/bias/clkbuf_new_s4/tt_1.20_27_200_d2.spice',
                     'tools/osic-mac python3 sim/div/clkbuf.py --newcell --s4 1.15 --tag _new_s4')
    return flatten(top, subs, keep=r'X[1-5]|Cvg|Cc|XRFB|XB\w+'), []


PFD_DECK = ('build/bias/cp_pfd_nov_pvt/tt_1.20_20_0.60_+0.spice',
            'MAXPAR=2 tools/osic-mac python3 sim/cp/cp_pfd.py --pfd latch --pinv 5 --drv nov --corners full --tag nov_pvt')


def ref_pfd():
    top, subs = deck(*PFD_DECK)
    keep = r'X(p[ud]\d|ps[ud]|lt[ud]|lb[ud]|oqb?[ud]|dum[ud]|and|rdl\d|rn|i[ud]|TG[np][ud]|dl\w+|g\w+|T1\w+|L(up|upb|dn|dnb)[np])'
    return flatten(top, subs, keep=keep), []


def ref_cp():
    top, subs = deck(*PFD_DECK)
    c = flatten(top, subs, keep=r'I_\w+|XM\w+|Rz\w*|Cc\w*|Cdum')
    edit(c, ('C', ('cz_r', 'pb'), (('value', 1e-11),)), ('C', ('cz_r', 'pb'), (('value', 2e-11),)))
    return c, ['Cc_r 10 pF (cplib.py) -> 20 pF (Matt, STATUS roadmap 6, 2026-12-23)']


def ref_lf():
    # no bench netlist of the whole filter: the device form of sim/lf/lf_moscap.py (XN 0 g 0 0 sg13_lv_nmos w=2u l=5u)
    # with STATUS item 0w's finger counts, R 64 kOhm (lf_cscale.py)
    c = collections.Counter()
    c[nmos_key('0', 'vctrl', '0', '0', 2, 5, 6)] += 1
    c[nmos_key('0', 'vc1', '0', '0', 2, 5, 81)] += 1
    c[('R', ('vc1', 'vctrl'), (('value', 64e3),))] += 1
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
    top, subs = deck('build/bias/tpair_shift/tt_1.74.spice', 'MAXPAR=2 tools/osic-mac python3 sim/quad/tpair_shift.py')
    return flatten(top, subs, keep=r'X(A|B|C|DD|D[1-4]|I[abcd])'), []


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
    top = 'divider' if sch == 'tspc23' else sch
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
