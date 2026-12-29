import sys, numpy as np
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "..", "..", "tools"))
from rawlive import read_live
t, v = read_live(sys.argv[1])
for i in list(range(len(t)-12, len(t))):
    print(f"{t[i]*1e9:8.4f} " + " ".join(f"{k[2:-1]}={v[k][i]:.3f}" for k in v if k!="time" and not k.startswith("v(p")))
