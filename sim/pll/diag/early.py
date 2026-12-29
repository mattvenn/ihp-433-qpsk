import sys, numpy as np
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "..", "..", "tools"))
from rawlive import read_live
t, v = read_live(sys.argv[1])
print([k for k in v][:60])
for tt in np.arange(0, 40e-9, 2e-9):
    i = np.argmin(abs(t - tt))
    print(f"{tt*1e9:5.1f} ns " + " ".join(f"{k}={v[k][i]:.3f}" for k in v if k in ("v(vctrl)","v(mo1)","v(mo1buf)","v(ref)","v(xpc.up)","v(xpc.dn)","v(q6)","v(mo6)")))
