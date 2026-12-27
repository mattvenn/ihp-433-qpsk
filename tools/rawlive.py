#!/usr/bin/env python3
"""Read (and plot) an ngspice binary raw file while it is still being written.
    python3 rawlive.py live.raw [vecs...] [--png peek.png] [--last 2e-6]
From the gf-433-fsk-radio session (Claude, 2026-12-27), copied as sent. Pairs with tools/ng_live.py.
"""
import argparse

import numpy as np


def read_live(path):
    data = open(path, 'rb').read()
    i = data.find(b'Binary:\n')
    if i < 0:
        raise ValueError(f'{path}: no "Binary:" section yet')
    hdr = data[:i].decode(errors='replace').splitlines()
    nv = next(int(h.split(':')[1]) for h in hdr if h.startswith('No. Variables'))
    k = hdr.index('Variables:')
    names = [hdr[k + 1 + j].split()[1] for j in range(nv)]
    body = data[i + 8:]
    npts = len(body) // (8 * nv)          # complete points only
    a = np.frombuffer(body[:npts * 8 * nv], dtype='<f8').reshape(npts, nv)
    v = {n: a[:, j] for j, n in enumerate(names)}
    return v[names[0]], v


def plot(t, v, png, names=None, last=None):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    names = [n for n in (names or v) if n != 'time']
    m = t >= t[-1] - last if last else slice(None)
    fig, ax = plt.subplots(len(names), 1, figsize=(10, 1.6 * len(names) + 0.6), sharex=True, squeeze=False)
    for a, n in zip(ax[:, 0], names):
        a.plot(t[m] * 1e6, v[n][m], lw=0.6)
        a.set_ylabel(n, rotation=0, ha='right', fontsize=8)
        a.grid(alpha=0.3)
    ax[-1, 0].set_xlabel('time (us)')
    fig.suptitle(f'{len(t)} points, t = {t[-1] * 1e6:.4g} us', fontsize=9)
    fig.tight_layout()
    fig.savefig(png, dpi=110)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('vecs', nargs='*')
    ap.add_argument('--png')
    ap.add_argument('--last', type=float)
    a = ap.parse_args()
    t, v = read_live(a.raw)
    print(f'{len(t)} points, t = {t[-1]:.6g} s')
    for n, y in v.items():
        if not a.vecs or n in a.vecs:
            print(f'  {n:20s} last {y[-1]: .6g}   min {y.min(): .6g}   max {y.max(): .6g}')
    if a.png:
        plot(t, v, a.png, a.vecs, a.last)
        print('wrote', a.png)
