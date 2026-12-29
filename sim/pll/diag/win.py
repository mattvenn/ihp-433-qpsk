import sys, numpy as np
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "..", "..", "tools"))
from rawlive import read_live
t, v = read_live(sys.argv[1]); a, b, st = float(sys.argv[2])*1e-9, float(sys.argv[3])*1e-9, float(sys.argv[4])*1e-9
for tt in np.arange(a, b, st):
    i = np.argmin(abs(t - tt))
    print(f"{tt*1e9:6.1f} ns " + " ".join(f"{k[2:-1]}={v[k][i]:.3f}" for k in v if k in ("v(vctrl)","v(mo1)","v(ref)","v(xpc.up)","v(xpc.dn)")))
