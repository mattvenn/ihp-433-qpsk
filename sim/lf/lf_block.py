#!/usr/bin/env python3
"""Whole loop filter, schematic against layout extraction (Claude, 2026-12-29). The filter's impedance Z from vctrl to
vss over 10 kHz-100 MHz (AC, Vctrl biased at 0.64 V, the middle of its 0.54-0.74 V operating band, STATUS 0w), at
tt / ss / ff, 27 C; then C1, C2 and R fitted to Z (Y = jwC2 + jwC1 / (1 + jwRC1)), the zero and the pole, and the
loop's bandwidth and phase margin with that Z in model/pll_model.py's open loop (G = Icp Kvco Z / (N s);
Icp 178 uA, Kvco 41.3 MHz/V, N 69.43, as sim/lf/lf_cscale.py).

    MAXPAR=2 tools/osic-mac python3 sim/lf/lf_block.py          # schematic and extraction side by side
    tools/osic-mac python3 sim/lf/lf_block.py > sim/lf/results/lf_block.txt

Schematic: the xschem netlist of xschem/loop_filter.sch (layout/gen/loop_filter_ref.py writes it to
build/loop_filter/xs/). Extraction: layout/pex/loop_filter.spice (magic C only, layout/gen/loop_filter_pex.sh).
Corners: MOS mos_tt / mos_ss / mos_ff with rppd res_typ / res_wcs (R high) / res_bcs (R low), the slow-R / fast-R
pairing that moves the zero furthest each way.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "sim", "bias"))
from biaslib import run  # noqa: E402

ICP, KVCO, N = 178e-6, 41.3e6, 4 * 433.92e6 / 25e6
VCTRL = 0.64
CORNERS = [("tt", "mos_tt", "res_typ"), ("ss", "mos_ss", "res_wcs"), ("ff", "mos_ff", "res_bcs")]

B = os.path.join(REPO, "build", "loop_filter", "bench")
os.makedirs(B, exist_ok=True)
txt = open(os.path.join(REPO, ".spiceinit")).read().replace("set num_threads=4", "set num_threads=1")
open(os.path.join(B, ".spiceinit"), "w").write(txt)


def sch_subckt():
    src = open(os.path.join(REPO, "build", "loop_filter", "xs", "loop_filter.spice")).read()
    out = []
    for ln in src.splitlines():
        s = ln.strip()
        if s.startswith("**.subckt"):
            out.append(s[2:])
        elif s.startswith("**.ends"):
            out.append(".ends")
        elif s and not s.startswith(("*", ".")):
            out.append(s)
    return "\n".join(out)


VIEWS = {"schematic": sch_subckt(), "extraction": open(os.path.join(REPO, "layout", "pex", "loop_filter.spice")).read()}

decks = []
for view, sub in VIEWS.items():
    for cn, mos, res in CORNERS:
        decks.append((f"{view}_{cn}", f"""* loop filter impedance, {view}, {cn}
.lib cornerMOSlv.lib {mos}
.lib cornerRES.lib {res}
.temp 27
{sub}
Vc vc 0 dc {VCTRL} ac 1
X1 vc 0 loop_filter
.control
ac dec 50 10k 100meg
let z = -1 / i(Vc)
wrdata {view}_{cn}.dat real(z) imag(z)
.endc
.end
"""))
logs = run(B, decks)


def load(name):
    d = np.loadtxt(os.path.join(B, name + ".dat"))
    f = d[:, 0]
    z = d[:, 1] + 1j * d[:, 3]          # wrdata: f re f im
    return f, z


def fit(f, z):
    """C1, C2, R and G from Y = 1/Z = G + jwC2 + jwC1 / (1 + jwRC1): Gauss-Newton on the relative error over the
    whole sweep, started from C1 + C2 = Im(Y)/w at 10 kHz, C2 = Im(Y)/w and R = 1/Re(Y) at 100 MHz. G stands for
    the gate leakage's small-signal conductance (lumped at vctrl), which sets Z below about 100 kHz at ff."""
    w = 2 * np.pi * f
    y = 1 / z

    def m(p):
        c1, c2, r, g = p
        return g + 1j * w * c2 + 1j * w * c1 / (1 + 1j * w * r * c1)
    c2 = y[-1].imag / w[-1]
    p = np.array([y[0].imag / w[0] - c2, c2, 1 / y[-1].real, max(y[0].real, 1e-12)])
    for _ in range(100):
        e0 = m(p) / y - 1
        J = np.zeros((2 * len(w), 4))
        for i in range(4):
            dp = p.copy(); dp[i] *= 1 + 1e-6
            de = (m(dp) / y - 1 - e0) / (p[i] * 1e-6)
            J[:, i] = np.concatenate([de.real, de.imag])
        step = np.linalg.lstsq(J, -np.concatenate([e0.real, e0.imag]), rcond=None)[0]
        p = p + step
        if np.all(abs(step / p) < 1e-10):
            break
    return p[0], p[1], p[2], p[3], np.max(abs(m(p) / y - 1))


def loop(f, z):
    g = ICP * KVCO * z / (N * 1j * 2 * np.pi * f)
    i = np.where(abs(g) < 1)[0][0]
    # interpolate the crossing in log f
    a, b = np.log10(f[i - 1]), np.log10(f[i])
    t = np.log10(abs(g[i - 1])) / (np.log10(abs(g[i - 1])) - np.log10(abs(g[i])))
    fc = 10 ** (a + t * (b - a))
    ph = np.interp(np.log10(fc), np.log10(f), np.unwrap(np.angle(g)))
    return fc, 180 + np.degrees(ph)


print(__doc__.split("\n\n")[0] + "\n")
rows = {}
for name in logs:
    low = logs[name].lower()
    flags = [k for k in ("singular", "timestep too small", "no convergence") if k in low]
    f, z = load(name)
    c1, c2, r, g, res = fit(f, z)
    fc, pm = loop(f, z)
    rows[name] = (c1, c2, r, res, fc, pm, flags, g)
hdr = f"{'case':<16}{'C1 pF':>8}{'C2 pF':>8}{'R kOhm':>8}{'zero kHz':>10}{'pole MHz':>10}{'|Z| 1MHz':>10}{'BW MHz':>8}{'PM deg':>8}{'G nS':>8}{'fit err':>9}"
print(hdr)
for cn, _, _ in CORNERS:
    for view in VIEWS:
        n = f"{view}_{cn}"
        c1, c2, r, res, fc, pm, flags, g = rows[n]
        f, z = load(n)
        z1 = abs(np.interp(6.0, np.log10(f), abs(z)))
        print(f"{n:<16}{c1*1e12:8.3f}{c2*1e12:8.3f}{r/1e3:8.2f}{1/(2*np.pi*r*c1)/1e3:10.1f}"
              f"{(c1+c2)/(2*np.pi*r*c1*c2)/1e6:10.3f}{z1/1e3:10.3f}{fc/1e6:8.3f}{pm:8.2f}{g*1e9:8.1f}{res*100:8.2f}%"
              + (f"  {flags}" if flags else ""))
    s, e = rows[f"schematic_{cn}"], rows[f"extraction_{cn}"]
    print(f"{'  extr - sch':<16}{(e[0]-s[0])*1e15:7.1f}f{(e[1]-s[1])*1e15:7.1f}f{(e[2]-s[2])/1e3:8.2f}"
          f"{'':20}{'':10}{(e[4]-s[4])/1e3:6.1f}k{e[5]-s[5]:8.2f}")
print("\n(extr - sch: C in fF, R in kOhm, bandwidth in kHz, phase margin in degrees)")
