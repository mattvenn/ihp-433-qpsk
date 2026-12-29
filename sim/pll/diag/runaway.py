import sys, numpy as np
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "..", "..", "tools"))
import rawread
P = rawread.read_raw(sys.argv[1])[0]; data = P["vars"]; t = np.real(data[P["scale"]])
print("points", len(t), "t end", t[-1]*1e9)
rows = []
for k in data:
    if k == "time": continue
    y = np.real(np.asarray(data[k]))
    last = y[-1]; prev = y[-6]
    rows.append((abs(last - prev), k, prev, last, y.min(), y.max()))
rows.sort(reverse=True)
for r in rows[:25]: print(f"{r[1]:45s} {r[2]:+.4g} -> {r[3]:+.4g}   (min {r[4]:+.4g}, max {r[5]:+.4g})")
print("--- out of range (< -0.15 or > 1.31 V, voltages only)")
for r in sorted(rows, key=lambda r: -max(-r[4], r[5])):
    if "#branch" in r[1] or "i(" in r[1]: continue
    if r[4] < -0.15 or r[5] > 1.31: print(f"{r[1]:45s} min {r[4]:+.4g} max {r[5]:+.4g}")
