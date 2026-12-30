"""Histogram of the divider's p-bit word over a live raw (is the sigma-delta dithering?). Claude, 2026-12-29."""
import sys, os, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
from rawlive import read_live
t, v = read_live(sys.argv[1]); vdd = float(sys.argv[2])
w = sum((v[f"v(p{k})"] > vdd / 2).astype(int) << k for k in range(6))
for a in np.arange(0, t[-1], 40e-9):
    m = (t >= a) & (t < a + 40e-9)
    if m.any(): print(f"{a*1e9:6.0f}-{(a+40e-9)*1e9:4.0f} ns  p words seen: {sorted(set(w[m].tolist()))}")
