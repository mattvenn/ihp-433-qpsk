#!/usr/bin/env python3
"""Full PLL lock, transistor level (Claude, 2026-12-26): every analog block from the xschem netlist
(build/xschem/pll_top.spice, written by xschem/gen/check.py) with the sigma-delta RTL in ngspice (d_cosim, as
sim/div/div_chain6_cosim.py). Coarse code fixed by --code (calibration not written); Vctrl starts at --vctrl0 (Matt's
calibration hold point 0.64 V); loop-filter R = rppd 0.5 x 123 um (Matt). Charge-pump bias from bias B since 2026-12-30 (I_cp trim tied to code 2). Ideal: the DAC's
complementary bit levels, the supplies (1.2 V, 3.3 V VAPWR), the 25 MHz reference (0.5 ns edges). mo1 -> 2 x inv_1 -> PFD
(the pending mo1 buffer). N = 69.4272. PFD latches cleared at t = 0 (as sim/cp/cp_pfd.py); the reference's
first edge is placed near the divider's first edge (--tref0); the sigma-delta leaves reset after --reset-divs divisions.
vg starts at --vg0 (its running value, from sim/pll/open_loop.py) and the DAC's filtered gates at their operating point
(sim/pll/dacstart.py): without this, vg's first-nanosecond step kicks the DAC base's 13 us filter and the ring drifts
(night 3, 2026-12-27). The drift of xdac.vbbf over the run is printed as a guard.
--pex (2026-12-29): every block from its magic C-only extraction (layout/pex/, joined by sim/pll/pexnet.py with ideal
wires on the same nets; Cc_r is the extracted cc_r cell, or the sheet's ideal 30 pF with --ccr ideal); build/pll_pex/<tag>/.
Since the relayout of 2026-12-30 (Claude) the charge pump and bias B extractions carry the real bias (icp_ref / hv_ref
from bias B, icp_trim0 / 1 tied to code 2 as the sheet); no ideal bias sources are left.
Checked by sim/pll/pex_check.py. --deck-only <file>: write the deck and stop (no ngspice; DAC start values dummy).

    MAXPAR=1 tools/osic-mac python3 sim/pll/lock.py --tstop 200e-9 --code 16 --vg0 0.257 [--corner ss --vdd 1.16 --temp 40] [--tag x] [--out f] [--pex]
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
ap.add_argument("--x3hold", type=float, default=0, help="start value of divider cell 3's TSPC hold node, in VDD (0 or 1)")
ap.add_argument("--hold", type=float, default=None, help="hold Vctrl at --vctrl0 through a switch until this time (s); default 36 ns with --pex, none without. Stops a stray divider pulse before the first reference edge pumping Vctrl to a rail (2026-12-29)")
ap.add_argument("--pex", action="store_true", help="the extracted blocks (layout/pex/, sim/pll/pexnet.py)")
ap.add_argument("--ccr", default="pex", choices=["pex", "ideal"], help="with --pex: Cc_r as the extracted cc_r cell (default, 2026-12-30) or the sheet's ideal 30 pF")
ap.add_argument("--pex-keep", default="", help="with --pex: extracted cells to keep as schematic sheets (tests), e.g. divider")
ap.add_argument("--klu", action="store_true", help="ngspice's KLU solver (.options klu) in place of Sparse")
ap.add_argument("--deck-only", default="", help="write the deck to this file and stop (no ngspice)")
A = ap.parse_args()
TAG = A.tag or A.corner + ("_pex" if A.pex else "")
if A.pex:
    import pexnet  # noqa: E402
    b = os.path.join(REPO, "build", "pll_pex", TAG)
    os.makedirs(b, exist_ok=True)
    open(os.path.join(b, ".spiceinit"), "w").write(re.sub(r"set num_threads=\d+", "set num_threads=1",
                                                          open(os.path.join(REPO, ".spiceinit")).read()))
else:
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
# Sigma-delta output delay: 0.8 ns + 1 ps, so that mo6 -> p (0.1 ns bridge + this) is NOT a whole number of 2 ps steps. With
# 0.8 ns exactly, the p-bit event lands on the solver's own time grid but for rounding (4.7e-22 s after a grid point at 21.9 ns);
# ngspice takes that gap as a time step and Newton cannot converge on it: "timestep too small" (2026-12-29, layout/pll_pex_notes.md
# "The timestep stall"; sim/pll/diag/grid_event.py). .options minbreak does not help: ngspice-46 / 47 ignore it for a tran in .control.
TSD = 0.801e-9
so = os.path.join(b, "vl_rtl", "sd_top.so") if A.deck_only else build_so()
head = f""".lib cornerMOSlv.lib mos_{A.corner}
.lib cornerMOShv.lib mos_{A.corner}
.lib cornerRES.lib res_typ
.include {STD}
.temp {A.temp:g}"""
vg0 = A.vg0 if A.vg0 is not None else vg_guess(A.code)
SCH_INST = [("xref", "ref_in ref vdd 0", "ref_buf"),
            ("xpfd", "ref mo1buf up upb dn dnb vdd 0", "pfd"),
            ("xcp", "up upb dn dnb 0 vdd icp_ref hv_ref vctrl vdd vapwr 0", "charge_pump"),   # trim code 2 (2026-12-30)
            ("xlf", "vctrl 0", "loop_filter"),
            ("xfine", "vctrl vg vdd 0", "fine_leg"),
            ("xbias", "vdd 0 vb vbb icp_ref hv_ref", "bias_ref_b"),
            ("xdac", f"vb vbb {' '.join(bitn(j) for j in range(6))} {' '.join(bitb(j) for j in range(6))} vg 0", "coarse_dac"),
            ("xvco", "vg ck ck4 vdd 0", "ring_vco"),
            ("xdiv", "ck p0 p1 p2 p3 p4 p5 mo1 mo6 q6 vdd 0", "divider"),
            ("xquad", "ck4 ti tq tib tqb vdd 0", "quad_div4")]
SI = {i: f"{i} {n} {c}" for i, n, c in SCH_INST}
GLUE = """xb1 mo1b mo1 vdd 0 sg13g2_inv_1
xb2 mo1buf mo1b vdd 0 sg13g2_inv_1
Cq6 q6 0 20f"""
if not A.pex:
    nd = lambda n: n  # noqa: E731
    blocks = "\n".join([SI["xref"], GLUE.split("\n")[0], GLUE.split("\n")[1]] + [SI[k] for k in ("xpfd", "xcp", "xlf", "xfine", "xbias", "xdac", "xvco", "xdiv")]
                       + [GLUE.split("\n")[2], SI["xquad"]])
    if A.deck_only:
        vbf0, vbbf0 = 0.0, 0.0
    else:
        vbf0, vbbf0 = dac_start(run, b, subs, head, v, A.code, A.vctrl0, vg0)
else:
    psubs, plines, PINFO = pexnet.assemble([(i, n.split(), c) for i, n, c in SCH_INST], top,
                                           keep=[k for k in A.pex_keep.split(",") if k], sch_subs=subs, ccr=A.ccr)
    subs = psubs
    blocks = plines + "\n" + GLUE
    INTERNAL = {n: "xpc." + p for p, n in PINFO["net"]["pfd_cp"].items() if p not in PINFO["cells"]["pfd_cp"]["ports"]}
    if "divider" in PINFO["cells"]:   # the TSPC hold nodes have no name in the extraction: found by their devices
        INTERNAL.update({f"xdiv.x{k}.hold": "xdiv." + pexnet.tspc_hold(PINFO, c) for k, c in ((1, "ck"), (2, "q1"), (3, "q2"))})
    nd = lambda n: INTERNAL.get(n, pexnet.node(n))  # noqa: E731   (up / dn: inside pfd_cp now)
    if A.deck_only:
        vbf0, vbbf0 = 0.0, 0.0
    else:
        vbf0, vbbf0 = pexnet.dac_start(run, b, psubs, head, v, A.code, A.vctrl0, vg0)
HOLDT = A.hold if A.hold is not None else (36e-9 if A.pex else 0)
HOLD = (f"\n* Vctrl held at {A.vctrl0} V until {HOLDT*1e9:g} ns (lock.py --hold)\nVhold vhold 0 {A.vctrl0}\n"
        f"Vholdc holdc 0 PWL(0 1 {HOLDT:.4g} 1 {HOLDT + 0.1e-9:.4g} 0)\nShold vctrl vhold holdc 0 swhold\n"
        ".model swhold sw vt=0.5 vh=0.1 ron=100 roff=1e15") if HOLDT > 0 else ""
ICN = [("vg", f"{vg0:.4f}"), ("xdac.vbf", f"{vbf0:.6f}"), ("xdac.vbbf", f"{vbbf0:.6f}"), ("vctrl", f"{A.vctrl0}"),
       ("xlf.vc1", f"{A.vctrl0}")] + [(f"xvco.n{k}", "0" if k % 2 else f"{v}") for k in range(1, 6)] \
    + [("xdiv.q1", "0"), ("xdiv.x1.hold", "0"), ("xdiv.q2", "0"), ("xdiv.x2.hold", "0"),
       ("xdiv.q3", "0"), ("xdiv.x3.hold", f"{A.x3hold * v:g}"),   # cell 3 is TSPC since 2026-12-29 (Matt)
       # Cells 4-6 (standard cells) and their mod outputs, as the pexlock_ss start of 2026-12-30 (Claude, 2026-12-31).
       # Left free, ngspice's operating point picks their bistable state, and a change elsewhere in the netlist tipped
       # it: pexlock2_ss started q4 = 1, q6 = 0, mo6 = 1, its first divider edge 23 ns early, and missed lock in 3 us
       # (build/startdiag/). The x4-x6 hold nodes have no name in the extraction and are dropped there.
       ("xdiv.q4", "0"), ("xdiv.q5", "0"), ("q6", f"{v}"), ("xdiv.mo4", "0"), ("xdiv.mo5", "0"), ("mo6", "0"),
       ("xdiv.x4.hold", "0"), ("xdiv.x5.hold", "0"), ("xdiv.x6.hold", "0"),
       ("xpfd.lqu", "0"), ("xpfd.lqbu", f"{v}"), ("xpfd.lqd", "0"), ("xpfd.lqbd", f"{v}")]
if A.pex:   # internal nodes with no name in the extraction are left out (listed in the run's output)
    IC_DROPPED = [n for n, _ in ICN if "." in n and not pexnet.has_node(PINFO, nd(n))]
    ICN = [(nd(n), x) for n, x in ICN if n not in IC_DROPPED]
icl = [f"v({n})={x}" for n, x in ICN]
ic = ".ic " + " ".join(icl[:3]) + "\n+ " + " ".join(icl[3:10]) + "\n+ " + " ".join(icl[10:14]) + "\n+ " + " ".join(icl[14:])
SV = " ".join(f"v({nd(n)})" for n in ("vctrl", "ck", "mo1", "ref", "up", "dn", "vg", "xdac.vbbf"))
SV0 = " ".join(f"v({nd(n)})" for n in ("vctrl", "ck", "mo1", "ref", "up", "dn", "vg"))
deck = f"""* full PLL lock, {A.corner}{" (extracted blocks, sim/pll/pexnet.py)" if A.pex else ""}
{head}{chr(10) + ".options klu" if A.klu else ""}{chr(10) + "* 1 Tohm on every node (2026-12-29; not the cure for the timestep stall, see TSD in lock.py)" + chr(10) + ".options rshunt=1e12" if A.pex else ""}
{subs}
Vdd vdd 0 {v}
Vap vapwr 0 3.3
Vref ref_in 0 PULSE(0 {v} {A.tref0:.4g} 0.5n 0.5n 19.5n 40n){HOLD}
{blocks}
Aadc [mo6 rstn vdd 0] [dmo6 drstn d1 d0] adcb
Asd [dmo6 drstn {one(bits(A.nint, 7))} {one(bits(A.frac, W))}] [dp5 dp4 dp3 dp2 dp1 dp0] sdm
Adac [dp0 dp1 dp2 dp3 dp4 dp5] [p0 p1 p2 p3 p4 p5] dacb
Vrst rstn 0 PWL(0 0 {trst:.4g} 0 {trst + 50e-12:.4g} {v})
.model adcb adc_bridge(in_low={v/2 - 0.01} in_high={v/2 + 0.01} rise_delay=100p fall_delay=100p)
.model sdm d_cosim(simulation="{so}" delay={TSD:.4g})
.model dacb dac_bridge(out_low=0 out_high={v} out_undef={v/2} t_rise=100p t_fall=100p)
{ic}
.control
save {SV} v(p0) v(p1) v(p2) v(p3) v(p4) v(p5)
tran 2p {A.tstop:.4g} 0 2p
let pv = v(p0) + 2 * v(p1) + 4 * v(p2) + 8 * v(p3) + 16 * v(p4) + 32 * v(p5)
set wr_singlescale
wrdata lock_{TAG}.txt {SV0} pv v({nd("xdac.vbbf")})
.endc
.end
"""
if A.deck_only:
    open(A.deck_only, "w").write(deck)
    sys.exit(0)
t0 = time.time()
logs = run(b, [(f"lock_{TAG}", deck)])
wall = time.time() - t0
log = logs[f"lock_{TAG}"]; low = log.lower()
import numpy as np  # noqa: E402
out = []
pr = out.append
pr(__doc__.split("\n\n")[0])
pr(f"\nrun {TAG}: {A.corner} {v} V {A.temp:g} C, code {A.code}, Vctrl start {A.vctrl0} V, vg start {vg0:.3f} V, reference first edge {A.tref0*1e9:.1f} ns, N {A.nint} + {A.frac}/65536")
if A.pex:
    pr("extracted blocks (sim/pll/pexnet.py): " + ", ".join(f"{c} {d['ndev']} devices" for c, d in PINFO["cells"].items()))
    pr(".ic nodes with no name in the extraction (left free): " + (", ".join(IC_DROPPED) or "none"))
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
