#!/usr/bin/env python3
"""Full PLL lock, transistor level (Claude, 2026-12-26): every analog block from the xschem netlist
(build/xschem/pll_top.spice, written by xschem/gen/check.py) with the sigma-delta RTL in ngspice (d_cosim, as
sim/div/div_chain6_cosim.py). Coarse code fixed by --code (calibration not written); Vctrl starts at --vctrl0 (Matt's
calibration hold point 0.64 V); loop-filter R = rppd 0.5 x 123 um (Matt). Ideal: the charge-pump bias sources, the DAC's
complementary bit levels, the supplies (1.2 V, 3.3 V VAPWR), the 25 MHz reference (0.5 ns edges). mo1 -> 2 x inv_1 -> PFD
(the pending mo1 buffer). N = 69.4272. PFD latches cleared at t = 0 (as sim/cp/cp_pfd.py); the reference's
first edge is placed near the divider's first edge (--tref0); the sigma-delta leaves reset after --reset-divs divisions.
vg starts at --vg0 (its running value, from sim/pll/open_loop.py) and the DAC's filtered gates at their operating point
(sim/pll/dacstart.py): without this, vg's first-nanosecond step kicks the DAC base's 13 us filter and the ring drifts
(night 3, 2026-12-27). The drift of xdac.vbbf over the run is printed as a guard.

    MAXPAR=1 tools/osic-mac python3 sim/pll/lock.py --tstop 200e-9 --code 16 --vg0 0.257 [--corner ss --vdd 1.16 --temp 40] [--tag x] [--out f]
"""
import argparse, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "sim", "bias"))
from biaslib import build_dir, run  # noqa: E402
sys.path.insert(0, HERE)
from dacstart import GUARD_MV, dac_start, vg_guess  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--tstop", type=float, default=100e-9)
ap.add_argument("--corner", default="tt")
ap.add_argument("--vdd", type=float, default=1.2)
ap.add_argument("--temp", type=float, default=27)
ap.add_argument("--tag", default="", help="run name (own build folder); default = the corner")
ap.add_argument("--out", default="", help="results file")
ap.add_argument("--nint", type=int, default=69)
ap.add_argument("--frac", type=int, default=27997)
ap.add_argument("--code", type=int, default=16)
ap.add_argument("--vctrl0", type=float, default=0.64)
ap.add_argument("--vg0", type=float, default=None, help="vg's running value (open_loop.py); default: the tt estimate")
ap.add_argument("--tref0", type=float, default=37e-9, help="reference pulse delay (first edge about 0.4 ns later at the PFD)")
ap.add_argument("--reset-divs", type=float, default=1, help="divisions with the sigma-delta in reset")
A = ap.parse_args()
TAG = A.tag or A.corner
b = build_dir(f"pll_lock_{TAG}")
STD = "/foss/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"
VLSRC = "/foss/tools/ngspice/share/ngspice/scripts/src"
W = 16


def build_so():
    d = os.path.join(b, "vl_rtl"); so = os.path.join(d, "sd_top.so")
    rtl = [os.path.join(REPO, "verilog", "rtl", f) for f in ("sd_top.v", "sd_clkgen.v", "sd_mash111.v")]
    rtl.append(os.path.join(REPO, "verilog", "sim", "sg13g2_buf_8_beh.v"))
    if os.path.exists(so) and os.path.getmtime(so) > max(os.path.getmtime(f) for f in rtl):
        return so
    os.makedirs(d, exist_ok=True)
    va = ["-Wno-fatal", "--top-module", "sd_top"] + rtl
    obj = os.path.join(d, "obj")
    sh = lambda c: subprocess.run(c, cwd=d, check=True, capture_output=True, text=True)  # noqa: E731
    sh(["verilator", "--Mdir", obj, "--prefix", "Vlng", "--CFLAGS", "-fpic", "--cc"] + va)
    hdr = open(os.path.join(obj, "Vlng.h")).read()
    files = {"INOUT": "inouts.h", "IN": "inputs.h", "OUT": "outputs.h"}
    lines = {k: ["/* Generated code: do not edit. */"] for k in files}
    for m in re.finditer(r"VL_(INOUT|IN|OUT)(\d*)\(&([^)]*)\)", hdr):
        lines[m.group(1)].append(f"VL_DATA({m.group(2)},{m.group(3)})")
    for k, fn in files.items():
        open(os.path.join(obj, fn), "w").write("\n".join(lines[k]) + "\n")
    sh(["verilator", "--Mdir", obj, "--prefix", "Vlng", "--CFLAGS", f"-I{VLSRC}", "--CFLAGS", "-fpic", "--cc",
        "--build", "--exe", f"{VLSRC}/verilator_main.cpp", f"{VLSRC}/verilator_shim.cpp"] + va)
    sh(["g++", "--shared", f"{obj}/verilator_shim.o", f"{obj}/verilated.o", f"{obj}/verilated_threads.o",
        f"{obj}/Vlng__ALL.a", "-pthread", "-lpthread", "-o", so])
    return so


top = open(os.path.join(REPO, "build", "xschem", "pll_top.spice")).read()
subs = "\n".join(m.group(0) for m in re.finditer(r"^\.subckt (?!pll_top\b).*?^\.ends", top, re.M | re.S))
subs = subs.replace("R1 vctrl vc1 64k", "XR1 vctrl vc1 vss rppd w=0.5e-6 l=123e-6")
assert "XR1 vctrl vc1 vss rppd" in subs
v = A.vdd
bitn = lambda j: "vdd" if (A.code >> j) & 1 else "0"   # noqa: E731
bitb = lambda j: "0" if (A.code >> j) & 1 else "vdd"   # noqa: E731
one = lambda bb: " ".join("d1" if x else "d0" for x in bb)  # noqa: E731
bits = lambda x, n: [(x >> k) & 1 for k in reversed(range(n))]  # noqa: E731
T = 1 / 1.7357e9
trst = (A.reset_divs + 0.5) * 64 * T
so = build_so()
head = f""".lib cornerMOSlv.lib mos_{A.corner}
.lib cornerMOShv.lib mos_{A.corner}
.lib cornerRES.lib res_typ
.include {STD}
.temp {A.temp:g}"""
vg0 = A.vg0 if A.vg0 is not None else vg_guess(A.code)
vbf0, vbbf0 = dac_start(run, b, subs, head, v, A.code, A.vctrl0, vg0)
deck = f"""* full PLL lock, {A.corner}
{head}
{subs}
Vdd vdd 0 {v}
Vap vapwr 0 3.3
Vref ref_in 0 PULSE(0 {v} {A.tref0:.4g} 0.5n 0.5n 19.5n 40n)
xref ref_in ref vdd 0 ref_buf
xb1 mo1b mo1 vdd 0 sg13g2_inv_1
xb2 mo1buf mo1b vdd 0 sg13g2_inv_1
xpfd ref mo1buf up upb dn dnb vdd 0 pfd
xcp up upb dn dnb vctrl vdd vapwr 0 charge_pump
xlf vctrl 0 loop_filter
xfine vctrl vg vdd 0 fine_leg
xbias vdd 0 vb vbb bias_ref_b
xdac vb vbb {' '.join(bitn(j) for j in range(6))} {' '.join(bitb(j) for j in range(6))} vg 0 coarse_dac
xvco vg ck ck4 vdd 0 ring_vco
xdiv ck p0 p1 p2 p3 p4 p5 mo1 mo6 q6 vdd 0 divider
Cq6 q6 0 20f
xquad ck4 ti tq tib tqb vdd 0 quad_div4
Aadc [mo6 rstn vdd 0] [dmo6 drstn d1 d0] adcb
Asd [dmo6 drstn {one(bits(A.nint, 7))} {one(bits(A.frac, W))}] [dp5 dp4 dp3 dp2 dp1 dp0] sdm
Adac [dp0 dp1 dp2 dp3 dp4 dp5] [p0 p1 p2 p3 p4 p5] dacb
Vrst rstn 0 PWL(0 0 {trst:.4g} 0 {trst + 50e-12:.4g} {v})
.model adcb adc_bridge(in_low={v/2 - 0.01} in_high={v/2 + 0.01} rise_delay=100p fall_delay=100p)
.model sdm d_cosim(simulation="{so}" delay=0.8n)
.model dacb dac_bridge(out_low=0 out_high={v} out_undef={v/2} t_rise=100p t_fall=100p)
.ic v(vg)={vg0:.4f} v(xdac.vbf)={vbf0:.6f} v(xdac.vbbf)={vbbf0:.6f}
+ v(vctrl)={A.vctrl0} v(xlf.vc1)={A.vctrl0} v(xvco.n1)=0 v(xvco.n2)={v} v(xvco.n3)=0 v(xvco.n4)={v} v(xvco.n5)=0
+ v(xdiv.q1)=0 v(xdiv.x1.hold)=0 v(xdiv.q2)=0 v(xdiv.x2.hold)=0
+ v(xpfd.lqu)=0 v(xpfd.lqbu)={v} v(xpfd.lqd)=0 v(xpfd.lqbd)={v}
.control
save v(vctrl) v(ck) v(mo1) v(ref) v(up) v(dn) v(vg) v(xdac.vbbf) v(p0) v(p1) v(p2) v(p3) v(p4) v(p5)
tran 2p {A.tstop:.4g} 0 2p
let pv = v(p0) + 2 * v(p1) + 4 * v(p2) + 8 * v(p3) + 16 * v(p4) + 32 * v(p5)
set wr_singlescale
wrdata lock_{TAG}.txt v(vctrl) v(ck) v(mo1) v(ref) v(up) v(dn) v(vg) pv v(xdac.vbbf)
.endc
.end
"""
t0 = time.time()
logs = run(b, [(f"lock_{TAG}", deck)])
wall = time.time() - t0
log = logs[f"lock_{TAG}"]; low = log.lower()
import numpy as np  # noqa: E402
out = []
pr = out.append
pr(__doc__.split("\n\n")[0])
pr(f"\nrun {TAG}: {A.corner} {v} V {A.temp:g} C, code {A.code}, Vctrl start {A.vctrl0} V, vg start {vg0:.3f} V, reference first edge {A.tref0*1e9:.1f} ns, N {A.nint} + {A.frac}/65536")
pr(f"simulated {A.tstop*1e9:.0f} ns in {wall:.0f} s wall: {wall/(A.tstop*1e9):.2f} s per ns")
pr("log: " + ("singular FOUND" if "singular" in low else "no singular") + " | " + ("timestep too small FOUND" if "timestep too small" in low else "no timestep error")
   + " | " + ("transient op started FOUND" if "transient op started" in low else "no transient op"))
try:
    x = np.loadtxt(os.path.join(b, f"lock_{TAG}.txt"))
    t, vc, ck, mo1, ref = x[:, 0], x[:, 1], x[:, 2], x[:, 3], x[:, 4]
    def rise(y):
        s_ = y > v / 2; i = np.where(~s_[:-1] & s_[1:])[0]
        return t[i] + (v / 2 - y[i]) / (y[i + 1] - y[i]) * (t[i + 1] - t[i])
    rc, rm, rr = rise(ck), rise(mo1), rise(ref)
    vbbf = x[:, 9]; dv = (vbbf[-1] - vbbf0) * 1e3
    pr(f"guard: xdac.vbbf {vbbf0:.5f} V at the start, {vbbf[-1]:.5f} V at the end, drift {dv:+.2f} mV"
       + ("  DRIFT OVER THE LIMIT: RESULT SUSPECT" if abs(dv) > GUARD_MV else f" (limit {GUARD_MV} mV)"))
    pr(f"\n{'ref edge ns':>11} {'div - ref ns':>12} {'ring MHz':>9} {'Vctrl V':>8}   (ring: mean over the reference cycle that starts here; target {1.7357e3 * 25 / 25:.1f})")
    for k in range(len(rr) - 1):
        a, bb = rr[k], rr[k + 1]
        m = rm[np.argmin(abs(rm - a))] if len(rm) else np.nan
        cc = rc[(rc >= a) & (rc < bb)]
        f = (len(cc) - 1) / (cc[-1] - cc[0]) if len(cc) > 2 else np.nan
        pr(f"{a*1e9:11.2f} {(m - a)*1e9:12.3f} {f/1e6:9.2f} {np.mean(vc[(t >= a) & (t < bb)]):8.3f}")
except Exception as e:  # noqa: BLE001
    pr(f"NO ANALYSIS: {e}")
txt = "\n".join(out)
print(txt)
if A.out:
    open(A.out, "w").write(txt + "\n")
