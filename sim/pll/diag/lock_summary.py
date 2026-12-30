#!/usr/bin/env python3
"""Summarise lock runs from their results tables (Claude, 2026-12-30).

    tools/osic-mac python3 sim/pll/diag/lock_summary.py --out build/rerun6/summary <results.txt> ...

Reads the "ref edge / div - ref / ring / Vctrl" rows lock.py writes. Lock time: the first reference edge after which
|div - ref| stays under --tol ns. Settled part: from --tsettle on. Phase in ns and in degrees of the 25 MHz reference.
Writes <out>.txt and <out>.png (blue / orange / black, line styles, labels).
"""
import argparse, os, re
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ap = argparse.ArgumentParser()
ap.add_argument("files", nargs="+")
ap.add_argument("--out", required=True)
ap.add_argument("--tol", type=float, default=1.5, help="lock: |div - ref| below this from then on (ns)")
ap.add_argument("--tsettle", type=float, default=1000, help="settled part starts here (ns)")
A = ap.parse_args()


def load(p):
    rows, head = [], ""
    for ln in open(p):
        if ln.startswith("run "): head = ln.strip()
        m = re.match(r"\s+([\d.]+)\s+(-?[\d.]+)\s+([\d.]+)\s+([\d.]+)\s*$", ln)
        if m: rows.append([float(x) for x in m.groups()])
    return head, np.array(rows)


out, runs = [], []
out.append(f"{'run':28s} {'lock ns':>8s} {'ring MHz':>9s} {'Vctrl mean':>10s} {'Vctrl sd':>8s} {'phase mean':>10s} "
           f"{'phase rms':>9s} {'rms deg':>7s} {'pk-pk ns':>8s} {'edges':>5s}")
for p in A.files:
    head, d = load(p)
    name = os.path.basename(p).replace(".txt", "")
    t, ph, f, vc = d.T
    bad = np.where(np.abs(ph) >= A.tol)[0]
    tlock = t[bad[-1] + 1] if len(bad) and bad[-1] + 1 < len(t) else (t[0] if not len(bad) else float("nan"))
    s = t >= A.tsettle
    rms = np.sqrt(np.mean(ph[s] ** 2))
    out.append(f"{name:28s} {tlock:8.0f} {f[s].mean():9.2f} {vc[s].mean():10.3f} {vc[s].std():8.3f} {ph[s].mean():10.3f} "
               f"{rms:9.3f} {rms / 40 * 360:7.2f} {np.ptp(ph[s]):8.2f} {s.sum():5d}")
    runs.append((name, head, t, ph, f, vc))
out.append(f"\nlock: first reference edge after which |div - ref| < {A.tol} ns stays so; settled part from {A.tsettle:.0f} ns; "
           "ring: mean over each reference cycle (target 1735.68 MHz); rms deg: phase rms in degrees of the 25 MHz reference.")
out += ["", *[r[1] for r in runs]]
open(A.out + ".txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))

sty = [("#1f77b4", "-"), ("#ff7f0e", "--"), ("black", ":")]
fig, ax = plt.subplots(3, 1, figsize=(10, 9), sharex=True)
for (name, _, t, ph, f, vc), (c, ls) in zip(runs, sty):
    ax[0].plot(t / 1e3, ph, color=c, ls=ls, label=name)
    ax[1].plot(t / 1e3, f, color=c, ls=ls, label=name)
    ax[2].plot(t / 1e3, vc, color=c, ls=ls, label=name)
ax[0].set_ylabel("divider - reference (ns)")
ax[1].set_ylabel("ring (MHz, per reference cycle)")
ax[1].axhline(1735.68, color="grey", lw=0.8)
ax[2].set_ylabel("Vctrl (V)")
ax[2].set_xlabel("time (µs)")
for a in ax: a.grid(alpha=0.3); a.legend(loc="best", fontsize=8)
ax[0].set_title("Full PLL lock on the extracted layout (C only), every block extracted")
fig.tight_layout(); fig.savefig(A.out + ".png", dpi=130, facecolor="white")
