#!/usr/bin/env python3
"""LVS reference for the loop filter, derived from the xschem netlist of xschem/loop_filter.sch (Claude, 2026-12-29).
Netlists the sheet headless, then rewrites it for the IHP KLayout LVS reader: MOS as M lines (the reader maps only
M lines onto its MOS classes), the rppd as a 3-terminal R line (body on vss).

    tools/osic-mac python3 layout/gen/loop_filter_ref.py      # writes layout/ref/loop_filter.spice
"""
import os, re, subprocess, sys
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
out_dir = os.path.join(REPO, 'build', 'loop_filter', 'xs')
os.makedirs(out_dir, exist_ok=True)
subprocess.run(['xschem', '-n', '-s', '-q', '-x', '-o', out_dir, 'loop_filter.sch'], cwd=os.path.join(REPO, 'xschem'),
               check=True, capture_output=True)
src = open(os.path.join(out_dir, 'loop_filter.spice')).read()
lines = ['* loop_filter: LVS reference from the xschem netlist (layout/gen/loop_filter_ref.py)']
for ln in src.splitlines():
    s = ln.strip()
    if s.startswith('**.subckt'):
        lines.append(s[2:])
    elif s.startswith('**.ends'):
        lines.append('.ends')
    elif re.match(r'X', s):
        t = s.split()
        model = next(x for x in t if '=' not in x and x.startswith(('sg13_', 'rppd', 'rhigh')))
        i = t.index(model)
        nets, params = t[1:i], t[i + 1:]
        if model.startswith('sg13_'):
            lines.append(f"M{t[0][1:]} {' '.join(nets)} {model} {' '.join(params)}")
        else:
            p = dict(x.split('=') for x in params)
            lines.append(f"R{t[0][1:]} {' '.join(nets)} {model} w={float(p['w'])*1e6:g}u l={float(p['l'])*1e6:g}u "
                         f"m={p.get('m', 1)} b={p.get('b', 0)}")
    elif s and not s.startswith(('*', '.')):
        sys.exit(f'unexpected line: {s}')
dst = os.path.join(REPO, 'layout', 'ref', 'loop_filter.spice')
open(dst, 'w').write('\n'.join(lines) + '\n')
print(open(dst).read())
