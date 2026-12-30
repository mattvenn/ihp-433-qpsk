#!/usr/bin/env python3
"""Charge pump with Matt's real bias: operating point, schematic against the extracted layout (Claude, 2026-12-30,
after the relayout of the charge pump and bias B).

Three versions of the same bench (sim/cp/cp_bias_real.py's operating points: Vctrl held by an ideal source, VAPWR
3.3 V, resistors typical, trim codes 0-3, UP on then DN on):
  sch     the schematic bench (cplib cpnet(replica="real") + bufnet(), bias B's bench copy cpbiasb; xschem/gen/check.py
          matches it to the sheets device by device)
  pex     the charge pump's extraction (layout/pex/charge_pump.spice, cplib pexnet()) on the same bench bias B
  pexall  the charge pump's and bias B's extractions (layout/pex/bias_b.spice, pexnet(bias="pex"))
Cc_r is the ideal 30 pF in all three (a DC bench). Measured: I_UP and I_DN (into Vctrl), DN / UP - 1, the bias
currents icp_ref and hv_ref (0 V meters between bias B's outputs and the charge pump's ports), pb (DN state).

    tools/osic-mac python3 sim/cp/cp_bias_pex.py        # 48 operating-point decks, about 1-2 min (MAXPAR=2)
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cplib import build_dir, run, LIBS, cpnet, bufnet, pexnet, RESULTS   # noqa: E402

CORNERS = [("tt", 1.2, 27), ("ss", 1.16, 20), ("ss", 1.16, 40), ("ff", 1.23, 40)]
VC = 0.6


def metered(net):
    """bias B's two outputs onto icp_b / hv_b, 0 V meters into the charge pump's icp_ref / hv_ref."""
    pats = [r"^(Xcpbias vdd) icp_ref hv_ref (cpbiasb)$", r"^(Xbias vdd 0 vb vbb) icp_ref hv_ref (bias_b)$"]
    n = 0
    for p in pats:
        net, k = re.subn(p, r"\1 icp_b hv_b \2", net, flags=re.M)
        n += k
    assert n == 1, "bias B instance not found"
    return net + "Vm_icp icp_b icp_ref 0\nVm_hv hv_b hv_ref 0\n"


def dut(kind, code):
    if kind == "sch":
        return metered(bufnet(bias="real") + cpnet(dict(bias="real", trim=code), replica="real"))
    return metered(pexnet(bias="bench" if kind == "pex" else "pex", trim=code))


def deck(c, v, t, net):
    return f"""* charge pump op, schematic or extraction, {c} {v} {t}
{LIBS.format(c=c)}.temp {t}
Vdd vdd 0 {v}
Vap vapwr 0 3.3
Vc vctrl 0 {VC}
Vup up 0 {v}
Vupb upb 0 0
Vdn dn 0 0
Vdnb dnb 0 {v}
{net}.nodeset v(pb)={v - 0.5}
.control
op
echo "UP $&i(Vc) $&i(Vm_icp) $&i(Vm_hv)"
alter Vup dc=0
alter Vupb dc={v}
alter Vdn dc={v}
alter Vdnb dc=0
op
echo "DN $&i(Vc) $&i(Vm_icp) $&i(Vm_hv) $&v(pb)"
.endc
.end
"""


KINDS = ["sch", "pex", "pexall"]
b = build_dir("cp_bias_pex")
decks = []
for c, v, t in CORNERS:
    for code in range(4):
        for k in KINDS:
            decks.append((f"{k}_{c}_{v:.2f}_{t}_c{code}", deck(c, v, t, dut(k, code))))
logs = run(b, decks)
bad = [n for n, lg in logs.items() if re.search(r"singular|no convergence|timestep too small", lg, re.I)]
out = [__doc__.split("\n\n")[0], "", f"Vctrl {VC} V, VAPWR 3.3 V, resistors typical. Currents in uA. Logs: "
       + ("clean" if not bad else "PROBLEMS " + ", ".join(bad)), ""]
hdr = ("| corner | code | I_UP sch / pex / pexall | I_DN sch / pex / pexall | DN/UP - 1 sch / pex / pexall | "
       "icp_ref sch / pex / pexall | hv_ref sch / pex / pexall | pb (V) sch / pex / pexall |")
out += [hdr, "|" + "---|" * (hdr.count("|") - 1)]
for c, v, t in CORNERS:
    for code in range(4):
        r = {}
        for k in KINDS:
            lg = logs[f"{k}_{c}_{v:.2f}_{t}_c{code}"]
            up = [float(x) for x in re.search(r"^UP (.*)$", lg, re.M).group(1).split()]
            dn = [float(x) for x in re.search(r"^DN (.*)$", lg, re.M).group(1).split()]
            r[k] = dict(iup=abs(up[0]) * 1e6, idn=abs(dn[0]) * 1e6, icp=dn[1] * 1e6, hv=dn[2] * 1e6, pb=dn[3])
        f = lambda key, fmt: " / ".join(format(r[k][key], fmt) for k in KINDS)
        mm = " / ".join(f"{(r[k]['idn'] / r[k]['iup'] - 1) * 100:+.3f} %" for k in KINDS)
        out.append(f"| {c} {v:.2f} V {t} C | {code} | {f('iup', '.2f')} | {f('idn', '.2f')} | {mm} | {f('icp', '.3f')} | "
                   f"{f('hv', '.3f')} | {f('pb', '.4f')} |")
txt = "\n".join(out) + "\n"
print(txt)
open(os.path.join(RESULTS, "cp_bias_pex.txt"), "w").write(txt)
