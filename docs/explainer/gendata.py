"""
Build docs/explainer.html: collect the simulation and model results already in the repo, embed them (gzipped JSON,
base64) into template.html at /*__PAYLOAD__*/.

No simulation runs here: every number comes from a results file or a figure that is already committed.
Sources (see README.md):
  sim/cp/results/cp_dc_pb.json                            charge pump UP / DN currents and pb against Vctrl
  sim/cp/results/lock_pvt/*.txt                           closed-loop settling times, 31 conditions
  sim/cp/results/cp_lock_tt_1.2.json                      closed-loop lock, one point per reference cycle
  sim/pn/results/ring_pn_bf.json, ring_pn_bf.txt          ring phase noise by the ISF method
  sim/dac/results/bias_dac_ring_code16.txt                bias B + DAC + ring against temperature
  sim/bias/results/bias_tc_sweep.json                     bias B branch currents and the ring, 10-50 C, ss / tt / ff
  sim/dac/results/coarse_dac.txt                          coarse DAC currents and Monte Carlo
  sim/fine/results/fine_leg_full.txt                      fine leg Kvco and range
  sim/lf/results/lf_moscap.txt                            loop-filter MOS capacitor C and gate leakage against Vctrl
  docs/img/*.png                                          existing figures, embedded as they are
  docs/img/layout_blocks.json, docs/img/layout_*.png      block layouts: sizes and top-down renders (gen_block_layouts.py)
A missing file is reported and its view shows a "no data" note; the page still builds.

Standard library only (Pillow is used to shrink the PNGs into JPEGs if it is installed):
    python3 docs/explainer/gendata.py
"""
import base64
import gzip
import io
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
report = []


def path(rel):
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        report.append(f'MISSING {rel}')
        return None
    return p


def rnd(xs, n=4):
    return [float(f'{x:.{n}g}') for x in xs]


# ------------------------------------------------------------------ charge pump
def cp():
    out = {}
    pd = path('sim/cp/results/cp_dc_pb.json')
    if pd:
        d = json.load(open(pd))
        out['dc'] = {name: {k: {'vc': rnd(v['vc']), 'up': rnd([x * 1e6 for x in v['iup']]), 'dn': rnd([x * 1e6 for x in v['idn']]),
                                'pb': rnd(v['pb'], 5)} for k, v in d[name].items()} for name in ('plain', 'rep')}
        report.append('sim     sim/cp/results/cp_dc_pb.json (plain mirrors and the replica loop, VDD 1.16 / 1.2 / 1.23 V, with pb)')
    pl = path('sim/cp/results/cp_lock_tt_1.2.json')
    if pl:
        d = json.load(open(pl))
        c = d['cyc']
        out['lock'] = {'t': rnd([t * 1e6 for t in c['t']], 5), 'f': rnd([f / 1e6 for f in c['f_err']]),
                       'vctrl': rnd(c['vctrl']), 'pb': rnd(c['pb']), 'steps': d['steps'], 't_on': d['t_on'] * 1e6,
                       'n0': d['n0'], 'kvco': d['kvco']}
        report.append('sim     sim/cp/results/cp_lock_tt_1.2.json (closed loop, tt, 1.2 V)')
    lp = path('sim/cp/results/lock_pvt')
    if lp:
        st, sp = [], []
        for f in sorted(os.listdir(lp)):
            if not f.endswith('.txt'):
                continue
            for line in open(os.path.join(lp, f)):
                m = re.search(r'^(start|N [+-][\d.]+)\s+at .*?f within 100 kHz after\s+([\d.]+) us', line)
                if m:
                    (st if m.group(1) == 'start' else sp).append(float(m.group(2)))
        if st:
            out['lockpvt'] = {'n': len(st), 'start': [min(st), max(st)], 'step': [min(sp), max(sp)]}
            report.append(f'sim     sim/cp/results/lock_pvt/ ({len(st)} conditions)')
    return out or None


# ------------------------------------------------------------------ ring phase noise
PN_KEEP = ['total', 'ring PMOS flicker', 'ring PMOS thermal', 'VDD (100 nV/rtHz, assumed)', 'feed: base leg',
           'feed: R vbb->base', 'ring NMOS flicker']


def pn():
    p = path('sim/pn/results/ring_pn_bf.json')
    if not p:
        return None
    d = json.load(open(p))
    c = d['curve']
    keep = [k for k in PN_KEEP if k in c]
    ok = [i for i in range(len(c['f'])) if c['f'][i] > 0 and all(math.isfinite(c[k][i]) for k in keep)]   # the flicker curves hold one -inf
    out = {'f0': d['f0'], 'f': rnd([c['f'][i] for i in ok]), 'curves': {k: rnd([c[k][i] for i in ok]) for k in keep},
           'L': {k: round(v['total'], 1) for k, v in d['L'].items()}}
    t = path('sim/pn/results/ring_pn_bf.txt')
    if t:
        s = open(t).read()
        m = re.search(r'ring alone ([\d.]+) mW', s)
        out['p_ring_mw'] = float(m.group(1)) if m else None
        m = re.search(r'whole circuit ([\d.]+) mW', s)
        out['p_all_mw'] = float(m.group(1)) if m else None
        m = re.search(r'K_I ([\d.]+) MHz/uA', s)
        out['k_i'] = float(m.group(1)) if m else None
        m = re.search(r'K_vctrl ([\d.]+) MHz/V', s)
        out['k_v'] = float(m.group(1)) if m else None
    report.append('sim     sim/pn/results/ring_pn_bf.json + .txt (ISF, tt, code 16, schematic)')
    return out


# ------------------------------------------------------------------ text tables
def table(rel, pat, conv):
    p = path(rel)
    if not p:
        return None
    rows = [conv(m) for m in re.finditer(pat, open(p).read(), re.M)]
    report.append(f'sim     {rel} ({len(rows)} rows)')
    return rows


def bias():
    return table('sim/dac/results/bias_dac_ring_code16.txt',
                 r'^\s*(\d+)\s+(ss|tt|ff)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([+-][\d.]+)\s+([+-][\d.]+)\s+([\d.]+)\s*$',
                 lambda m: {'c': int(m.group(1)), 'corner': m.group(2), 'f': [float(m.group(i)) for i in (3, 4, 5)],
                            'drift': float(m.group(7)), 'vg': float(m.group(8))})


def bias_t():
    p = path('sim/bias/results/bias_tc_sweep.json')
    if not p:
        return None
    d = json.load(open(p))
    keys = ('ptat_a', 'ctat_a', 'ptat_b', 'ctat_b', 'ptat_core', 'ctat_core', 'mn1', 'ma', 'f')
    if any(k not in r for r in d['rows'] for k in keys):
        raise SystemExit('bias_tc_sweep.json is older than the schematic view: rerun sim/bias/bias_tc_sweep.py')
    out = {}
    for r in d['rows']:
        c = out.setdefault(r['corner'], {'t': [], **{k: [] for k in keys}})
        c['t'].append(r['t'])
        for k in keys:
            c[k].append(round(r[k], 3 if k != 'f' else 2))
    report.append('sim     sim/bias/results/bias_tc_sweep.json (bias B branches + ring, 10-50 C)')
    st = max(max(r.get('ms3', 0), r.get('ms6', 0)) for r in d['rows'])   # the start-up injectors' leftover current, uA
    return {'ap': d['ap'], 'ac': d['ac'], 'code': d['code'], 'vdd': d['vdd'], 'c': out, 'startup_max': st}


def cdac():
    rows = table('sim/dac/results/coarse_dac.txt',
                 r'^\s*(ss|tt|ff)\s+([\d.]+)\s+([\d.]+)(?:\s+[\d.]+){6}\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*$',
                 lambda m: {'corner': m.group(1), 'vg': float(m.group(2)), 'lsb': float(m.group(3)), 'base': float(m.group(4)),
                            'full': float(m.group(5)), 'vb': float(m.group(6))})
    if rows is None:
        return None
    s = open(path('sim/dac/results/coarse_dac.txt')).read()
    mc = {}
    m = re.search(r'Monte Carlo, .*?(\d+) chips.*?sigma ([\d.]+)', s)
    if m:
        mc['chips'], mc['sigma'] = int(m.group(1)), float(m.group(2))
    m = re.search(r'largest step on any chip, any code: ([\d.]+) LSB; smallest ([\d.]+) LSB', s)
    if m:
        mc['largest'], mc['smallest'] = float(m.group(1)), float(m.group(2))
    return {'rows': rows, 'mc': mc}


def fine():
    return table('sim/fine/results/fine_leg_full.txt',
                 r'^\s*(ss|tt|ff)\s+([\d.]+)\s+([\d.]+)-([\d.]+)\s+([\d.]+)-([\d.]+)\s+([\d.]+)-\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*$',
                 lambda m: {'corner': m.group(1), 'vg': float(m.group(2)), 'win': [float(m.group(3)), float(m.group(4))],
                            'kv': [float(m.group(7)), float(m.group(8))], 'kmid': float(m.group(9)), 'range': float(m.group(10))})


def lf():
    """The loop filter's NMOS capacitor: C (fF/um^2) and gate leakage (pA/um^2) against Vctrl, per corner and
    temperature (columns ss_20 ... ff_40), from the two tables of lf_moscap.txt."""
    p = path('sim/lf/results/lf_moscap.txt')
    if not p:
        return None
    s = open(p).read()
    cpart, _, lpart = s.partition('\ngate leakage (pA')
    head = re.search(r'^Vctrl\s+(.*)$', cpart, re.M).group(1).split()
    out = {'cols': head, 'vc': [], 'c': {h: [] for h in head}, 'leak': {h: [] for h in head}}
    for m in re.finditer(r'^\s*(\d\.\d+)((?:\s+[\d.]+\s+\(\s*\d+ %\)){' + str(len(head)) + r'})\s*$', cpart, re.M):
        out['vc'].append(float(m.group(1)))
        for h, v in zip(head, re.findall(r'([\d.]+)\s+\(', m.group(2))):
            out['c'][h].append(float(v))
    lv = []
    for m in re.finditer(r'^\s*(\d\.\d+)((?:\s+[\d.]+){' + str(len(head)) + r'})\s*$', lpart, re.M):
        lv.append(float(m.group(1)))
        for h, v in zip(head, m.group(2).split()):
            out['leak'][h].append(float(v))
    if not out['vc'] or lv != out['vc']:
        raise SystemExit('lf_moscap.txt: could not read the C and leakage tables')
    report.append(f'sim     sim/lf/results/lf_moscap.txt ({len(lv)} Vctrl points, {len(head)} cases)')
    return out


# ------------------------------------------------------------------ pictures
IMAGES = {
    'pfd_timing': 'docs/img/pfd_timing.png',
    'model_pn_ring': 'docs/img/model_phase_noise_ring.png',
    'fine_leg_full': 'docs/img/fine_leg_full.png',
    'vbf_settling': 'docs/img/vbf_settling.png',
    'ring5_layout': 'docs/img/ring5_layout.png',
    'etsi_mask': 'docs/img/etsi_mask.png',
    'pll_lock_tt_ss': 'docs/img/pll_lock_tt_ss.png',
    'sch_quad_div4': 'docs/img/xschem/quad_div4.png',
    'sch_quad_ff': 'docs/img/xschem/quad_ff.png',
    'sch_pll_top': 'docs/img/xschem/pll_top.png',
    'sch_ref_buf': 'docs/img/xschem/ref_buf.png',
    'sch_pfd': 'docs/img/xschem/pfd.png',
    'pexlock_summary': 'docs/img/pexlock_summary.png',
    'pexlock_ring_pn': 'docs/img/pexlock_ring_pn.png',
}


def png_size(b):
    """Width and height from a PNG's IHDR chunk."""
    return int.from_bytes(b[16:20], 'big'), int.from_bytes(b[20:24], 'big')


def picture(rel, width=1100, keep=False):
    """An image as base64: with Pillow a JPEG at most `width` wide; keep=True embeds the PNG as it is."""
    p = path(rel)
    if not p:
        return None
    raw = open(p, 'rb').read()
    if keep:
        w, h = png_size(raw)
        report.append(f'image   {rel} as PNG, {len(raw) / 1e3:.0f} kB')
        return {'b': base64.b64encode(raw).decode(), 'w': w, 'h': h, 'm': 'image/png'}
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(raw)).convert('RGB')
        if im.width > width:
            im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        b = io.BytesIO()
        im.save(b, 'JPEG', quality=85, optimize=True)
        report.append(f'image   {rel} -> {im.width} px JPEG, {len(b.getvalue()) / 1e3:.0f} kB')
        return {'b': base64.b64encode(b.getvalue()).decode(), 'w': im.width, 'h': im.height, 'm': 'image/jpeg'}
    except ImportError:
        w, h = png_size(raw)
        report.append(f'image   {rel} as PNG, {len(raw) / 1e3:.0f} kB (install Pillow for smaller JPEGs)')
        return {'b': base64.b64encode(raw).decode(), 'w': w, 'h': h, 'm': 'image/png'}


# ------------------------------------------------------------------ block layouts (by AI: first cuts 2026-12-29, five relaid out 2026-12-30, cc_r 2026-12-30)
def layouts():
    """Each block's bounding box (µm) and its top-down render, from docs/img/gen_block_layouts.py (run in the container)."""
    p = path('docs/img/layout_blocks.json')
    if not p:
        return None
    d = json.load(open(p))
    out = {}
    for name, v in d.items():
        out[name] = {'w': v['w'], 'h': v['h']}
        if v.get('img'):
            out[name]['im'] = picture(v['img'], keep=True)   # rendered at 640 px: a JPEG of the hatching would be 3 × larger
    report.append(f'layout  docs/img/layout_blocks.json ({len(d)} cells, {sum(1 for v in d.values() if v.get("img"))} renders)')
    return out


def words():
    import textfile
    pages = textfile.load()[1]
    report.append(f'text    docs/explainer/text.md ({len(pages)} pages)')
    return pages


def main():
    sys.path.insert(0, HERE)
    payload = {'cp': cp(), 'pn': pn(), 'bias': bias(), 'biasT': bias_t(), 'cdac': cdac(), 'fine': fine(), 'lf': lf(),
               'img': {k: picture(v) for k, v in IMAGES.items()}, 'lay': layouts(), 'text': words()}
    blob = base64.b64encode(gzip.compress(json.dumps(payload, separators=(',', ':'), allow_nan=False).encode(), 9)).decode()
    brand = base64.b64encode(open(os.path.join(HERE, 'brand_header.jpg'), 'rb').read()).decode()   # Zero to ASIC Course header art
    html = open(os.path.join(HERE, 'template.html')).read().replace('/*__PAYLOAD__*/', blob).replace('/*__BRAND__*/', brand)
    out = os.path.join(ROOT, 'docs', 'explainer.html')
    open(out, 'w').write(html)
    for line in report:
        print(line)
    print(f'payload {len(blob) / 1e3:.0f} kB -> {os.path.relpath(out, ROOT)} ({len(html) / 1e3:.0f} kB)')


if __name__ == '__main__':
    main()
