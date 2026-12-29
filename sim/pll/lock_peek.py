#!/usr/bin/env python3
"""Look at a running sim/pll/lock.py run (Claude, 2026-12-27): reads the live raw file that tools/ng_live.py writes
(run lock.py with NG_LIVE=10e-12) and prints lock.py's table so far (per reference edge: div - ref, ring MHz, Vctrl),
plus the vbbf drift guard; --png draws Vctrl and the phase error so far.
    tools/osic-mac python3 sim/pll/lock_peek.py lock_tt [--png build/peek_tt.png] [--pex]
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "tools"))
from rawlive import read_live  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("--png"); ap.add_argument("--vdd", type=float)
ap.add_argument("--pex", action="store_true", help="a lock.py --pex run (build/pll_pex/<tag>/)")
ap.add_argument("--every", type=int, default=5, help="print every Nth reference edge")
A = ap.parse_args()
raw = (os.path.join(REPO, "build", "pll_pex", A.tag, f"lock_{A.tag}.live.raw") if A.pex else
       os.path.join(REPO, "build", "bias", f"pll_lock_{A.tag}", f"lock_{A.tag}.live.raw"))
t, v = read_live(raw)
vdd = A.vdd or float(np.percentile(v["v(ref)"], 99.5))
def rise(y):
    s = y > vdd / 2; i = np.where(~s[:-1] & s[1:])[0]
    return t[i] + (vdd / 2 - y[i]) / (y[i + 1] - y[i]) * (t[i + 1] - t[i])
rc, rm, rr = rise(v["v(ck)"]), rise(v["v(mo1)"]), rise(v["v(ref)"])
vc = v["v(vctrl)"]; bb = v.get("v(xdac.vbbf)", v.get("v(xrd.vbbf)"))
print(f"{A.tag}: {t[-1]*1e9:.1f} ns simulated so far ({len(t)} points)")
if bb is not None:
    print(f"guard: xdac.vbbf {bb[0]:.5f} -> {bb[-1]:.5f} V, drift {(bb[-1]-bb[0])*1e3:+.2f} mV")
rows = []
for k in range(len(rr) - 1):
    a, b = rr[k], rr[k + 1]
    m = rm[np.argmin(abs(rm - a))] if len(rm) else np.nan
    cc = rc[(rc >= a) & (rc < b)]
    f = (len(cc) - 1) / (cc[-1] - cc[0]) if len(cc) > 2 else np.nan
    rows.append((a, m - a, f, np.mean(vc[(t >= a) & (t < b)])))
print(f"{'ref edge ns':>11} {'div - ref ns':>12} {'ring MHz':>9} {'Vctrl V':>8}")
for i, (a, e, f, c) in enumerate(rows):
    if i % A.every == 0 or i == len(rows) - 1:
        print(f"{a*1e9:11.2f} {e*1e9:12.3f} {f/1e6:9.2f} {c:8.3f}")
if A.png and rows:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    r = np.array(rows)
    fig, ax = plt.subplots(2, 1, figsize=(9, 5), sharex=True)
    ax[0].plot(t * 1e6, vc, color="tab:blue", lw=0.6, label="Vctrl"); ax[0].set_ylabel("Vctrl (V)"); ax[0].grid(alpha=0.3)
    ax[1].plot(r[:, 0] * 1e6, r[:, 1] * 1e9, "o-", color="tab:orange", ms=2, lw=0.8, label="div - ref")
    ax[1].axhline(0, color="black", lw=0.6, ls="--"); ax[1].set_ylabel("div - ref (ns)"); ax[1].set_xlabel("time (us)")
    ax[1].grid(alpha=0.3)
    fig.suptitle(f"{A.tag}: {t[-1]*1e9:.0f} ns so far"); fig.tight_layout(); fig.savefig(A.png, dpi=110)
    print("wrote", A.png)
