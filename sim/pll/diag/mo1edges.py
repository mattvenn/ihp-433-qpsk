import sys, numpy as np
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "..", "..", "tools"))
from rawlive import read_live
t, v = read_live(sys.argv[1]); y = v["v(mo1)"]; vdd = float(sys.argv[2])
s = y > vdd/2; i = np.where(~s[:-1] & s[1:])[0]
print("mo1 rises (ns):", [round(t[j]*1e9, 3) for j in i[:6]])
y = v["v(ref)"]; s = y > vdd/2; i = np.where(~s[:-1] & s[1:])[0]; print("ref rises (ns):", [round(t[j]*1e9, 3) for j in i[:4]])
