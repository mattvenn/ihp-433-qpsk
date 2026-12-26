#!/usr/bin/env python3
"""Render every xschem/*.sch to docs/img/xschem/<name>.svg (inside the tools image, under Xvfb), sized from the
sheet's own extent. PNG copies are made on the Mac with rsvg-convert (render.sh). Claude, 2026-12-26.

    tools/osic-mac python3 xschem/gen/render.py [names...]
"""
import glob
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
XDIR = os.path.dirname(HERE)
OUT = os.path.join(os.path.dirname(XDIR), 'docs', 'img', 'xschem')
os.makedirs(OUT, exist_ok=True)


def extent(path):
    xs, ys = [], []
    for line in open(path):
        m = re.match(r'(?:C \{[^}]*\}|T \{[^}]*\}) (-?[\d.]+) (-?[\d.]+)', line)
        if m:
            xs.append(float(m.group(1))); ys.append(float(m.group(2)))
        m = re.match(r'[BN] \d* ?(-?[\d.]+) (-?[\d.]+) (-?[\d.]+) (-?[\d.]+)', line)
        if m:
            v = list(map(float, m.groups())); xs += v[0::2]; ys += v[1::2]
    return max(xs) - min(xs) + 300, max(ys) - min(ys) + 200


names = sys.argv[1:] or [os.path.basename(p)[:-4] for p in sorted(glob.glob(os.path.join(XDIR, '*.sch')))]
for n in names:
    w, h = extent(os.path.join(XDIR, n + '.sch'))
    W = int(min(4000, max(1600, w * 1.1)))
    H = int(W * h / w)
    env = dict(os.environ, SCH=n + '.sch', OUT=os.path.join(OUT, n + '.svg'), W=str(W), H=str(H))
    subprocess.run(['timeout', '90', 'xvfb-run', '-a', 'xschem', '--script', 'gen/export.tcl'], cwd=XDIR, env=env,
                   capture_output=True)
    ok = os.path.exists(env['OUT']) and os.path.getsize(env['OUT']) > 3000   # the smallest real sheet (ref_buf) is about 9 kB
    print(f'{n}: {W} x {H} {"ok" if ok else "FAILED"}')
