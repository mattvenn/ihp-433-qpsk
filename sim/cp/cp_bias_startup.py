#!/usr/bin/env python3
"""Start-up of bias B + the charge pump with Matt's real bias (Claude, 2026-12-30).

From all nodes at 0 V (uic), VDD ramps 0 -> VDD and VAPWR 0 -> 3.3 V together (fast: 10 us, slow: 1 ms, as
sim/bias/ref_b_corners.py ramps bias B alone); Vctrl follows VDD / 2 up to 0.6 V; both switch pairs off (up = dn = 0,
upb = dnb = VDD: MPS steers into the dummy node, MNS out of it, the buffer holds it). At the end of the ramp run the
currents (0 V meters as sim/cp/cp_bias_real.py: bias B's icp_ref / hv_ref, the replica sink, MS, MS_r) and pb,
dummy must equal the operating point of the same circuit at the final supply. Bench: sim/cp/cplib.py (bias "real",
trim code 2), checked against the sheet by xschem/gen/check.py.

    tools/osic-mac python3 sim/cp/cp_bias_startup.py
    tools/osic-mac python3 sim/cp/cp_bias_startup.py --pex     # the extracted charge pump and bias B, tt only (2026-12-30)

--pex (Claude, 2026-12-30, after the relayout): layout/pex/charge_pump.spice + layout/pex/bias_b.spice (cplib pexnet(bias
"pex"), Cc_r the ideal 30 pF). Internal currents cannot be metered in the extraction: the probes are bias B's two
output currents (0 V meters between bias B and the charge pump), the VAPWR supply current (the hv sinks' and tails'
sum), pb and the dummy node.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cplib import build_dir, run, LIBS, RESULTS, bufnet, cpnet, meter, pexnet   # noqa: E402

PEX = '--pex' in sys.argv

CASES = [("tt", 1.2, 27)] if PEX else [("tt", 1.2, 27), ("ss", 1.16, 20), ("ss", 1.16, 40)]
RAMPS = [("fast", 10e-6, 60e-6, 20e-9), ("slow", 1e-3, 1.2e-3, 200e-9)]
VAP = 3.3
PROBES = ["i(Vm_icp)", "i(Vm_hv)", "i(Vm_rep)", "i(Vm_ms)", "i(Vm_ms_r)", "v(pb)", "v(dummy)"]
if PEX:
    PROBES = ["i(Vm_icp)", "i(Vm_hv)", "i(Vap)", "i(Vm_hv)", "i(Vm_icp)", "v(pb)", "v(xcp.dummy)"]


def dut_real():
    if PEX:
        net = pexnet(bias="pex")
        net = net.replace("Xbias vdd 0 vb vbb icp_ref hv_ref bias_b", "Xbias vdd 0 vb vbb icp_b hv_b bias_b")
        assert "icp_b" in net
        return net + "Vm_icp icp_b icp_ref 0\nVm_hv hv_b hv_ref 0\n"
    net = bufnet() + cpnet(replica="real")
    for dev, name in (("MNR", "icp"), ("MHR", "hv"), ("MNUr", "rep"), ("MS", "ms"), ("MS_r", "ms_r")):
        net = meter(net, dev, 3, name)
    return net


def body(v, tr):
    return f"""Vdd vdd 0 PWL(0 0 {tr} {v})
Vap vapwr 0 PWL(0 0 {tr} {VAP})
Vc vctrl 0 PWL(0 0 {tr} 0.6)
Vup up 0 0
Vdn dn 0 0
Vupb upb vdd 0
Vdnb dnb vdd 0
{dut_real()}"""


meas = " ".join(f"$&{p}" for p in PROBES)
decks = []
for c, v, t in CASES:
    decks.append((f"op_{c}_{v:.2f}_{t}", f"""* op {c}
{LIBS.format(c=c)}.temp {t}
{body(v, 1e-6).replace(f'PWL(0 0 1e-06 {v})', str(v)).replace(f'PWL(0 0 1e-06 {VAP})', str(VAP)).replace('PWL(0 0 1e-06 0.6)', '0.6')}.nodeset v(pb)={v - 0.5}
.control
op
echo "OP {meas}"
.endc
.end
"""))
    for name, tr, ts, st in RAMPS:
        decks.append((f"su_{c}_{v:.2f}_{t}_{name}", f"""* start-up {c} {name}
{LIBS.format(c=c)}.temp {t}
{body(v, tr)}.options method=gear
.control
tran {st} {ts} uic
{"".join(f'meas tran e{k} FIND {p} AT={ts}' + chr(10) for k, p in enumerate(PROBES))}echo "SU {" ".join(f"$&e{k}" for k in range(len(PROBES)))}"
wrdata su_{c}_{t}_{name}.dat {" ".join(PROBES)}
.endc
.end
"""))
logs = run(build_dir("cp_bias_startup" + ("_pex" if PEX else "")), decks)
names = ["icp_ref", "hv_ref", "replica", "MS", "MS_r", "pb", "dummy"]
if PEX:
    names = ["icp_ref", "hv_ref", "-I(VAPWR)", "(hv_ref)", "(icp_ref)", "pb", "dummy"]
out = [__doc__.split("\n\n")[0], "", "| case | ramp | " + " | ".join(names) + " | worst difference from op | ok |",
       "|" + "---|" * (len(names) + 4)]
bad = []
for c, v, t in CASES:
    lo = logs[f"op_{c}_{v:.2f}_{t}"]
    op = [float(x) for x in re.search(r"^OP (.*)$", lo, re.M).group(1).split()]
    out.append(f"| {c} {v:.2f} V {t} C | op | " + " | ".join(
        f"{x*1e6:.2f} uA" if k < 5 else f"{x:.3f} V" for k, x in enumerate(op)) + " | - | - |")
    for name, tr, ts, st in RAMPS:
        n = f"su_{c}_{v:.2f}_{t}_{name}"
        lg = logs[n]
        if re.search(r"singular|timestep too small|no convergence", lg, re.I):
            bad.append(n)
        m = re.search(r"^SU (.*)$", lg, re.M)
        if not m:
            out.append(f"| {c} {v:.2f} V {t} C | {name} | FAILED: {lg[-200:]!r} |")
            continue
        e = [float(x) for x in m.group(1).split()]
        dif = max([abs(a - b) / abs(b) for a, b in zip(e[:5], op[:5])])
        dv = max(abs(a - b) for a, b in zip(e[5:], op[5:]))
        ok = dif < 0.01 and dv < 0.01
        out.append(f"| {c} {v:.2f} V {t} C | {name} {tr*1e6:g} us, end {ts*1e6:g} us | " + " | ".join(
            f"{x*1e6:.2f} uA" if k < 5 else f"{x:.3f} V" for k, x in enumerate(e))
            + f" | {dif*100:.2f} % / {dv*1e3:.1f} mV | {'yes' if ok else 'NO'} |")
out.append("log problems: " + (", ".join(bad) if bad else "none"))
txt = "\n".join(out)
print(txt)
open(os.path.join(RESULTS, "cp_bias_startup" + ("_pex" if PEX else "") + ".txt"), "w").write(txt + "\n")
if PEX:
    sys.exit(0)

# Fig.: the fast ramp at tt and ss 1.16 V 20 C (blue / orange / black, line styles per current)
import numpy as np  # noqa: E402
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
fig, axs = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
fig.patch.set_facecolor("white")
for ax, (c, v, t) in zip(axs, [("tt", 1.2, 27), ("ss", 1.16, 20)]):
    d = np.loadtxt(os.path.join(build_dir("cp_bias_startup"), f"su_{c}_{t}_fast.dat"))
    tt_ = d[:, 0] * 1e6
    for k, lab, col, ls in ((0, "icp_ref (bias B, into MNR)", "tab:blue", "-"), (1, "hv_ref (bias B, into MHR)", "tab:orange", "--"),
                            (2, "replica current / 2", "black", "-."), (4, "MS_r / 10", "tab:blue", ":")):
        sc = {2: 0.5, 4: 0.1}.get(k, 1)
        ax.plot(tt_, d[:, 2 * k + 1] * 1e6 * sc, color=col, ls=ls, label=lab)
    ax.axvline(10, color="black", lw=0.6, ls=":")
    ax.set_title(f"{c}, {v:.2f} V, {t} °C: VDD and VAPWR ramp 0 to full in 10 µs", fontsize=9)
    ax.set_xlabel("time (µs)")
    ax.set_xlim(0, 20)
    ax.grid(alpha=0.3)
axs[0].set_ylabel("current (µA)")
axs[0].legend(fontsize=8, loc="upper left")
fig.tight_layout()
fig.savefig(os.path.join(os.path.dirname(RESULTS), "..", "..", "docs", "img", "cp_bias_startup.png"), dpi=130)
