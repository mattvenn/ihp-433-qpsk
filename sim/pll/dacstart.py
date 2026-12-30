"""Starting values for the coarse DAC's filtered gate nodes (Claude, 2026-12-27).

Why: the transient's starting point leaves vg (the ring's low-side node) near 0 V. In the first nanosecond the ring pulls
vg up to about 0.28 V, and that step kicks the DAC base's filtered gate node (xdac.vbbf, 1.26 Mohm x 10 pF, tau about
13 us) up by about 12 mV, so about 35 uA too much current reaches the ring (212 instead of 177 uA at tt, code 5). The kick
then decays over tens of us, and the loop chases it (night 3, 2026-12-27: every run void). Fix: start vg at its running
value, with vbf and vbbf at the operating point found here (bias B + DAC + fine leg, with vg and Vctrl held by sources).
"""
import re

GUARD_MV = 0.5   # benches flag a vbbf drift over the run larger than this


def vg_guess(code):
    """Running vg at tt from the open-loop sweep (0.289 V at code 0, 0.257 V at code 16)."""
    return 0.289 - 0.002 * code


def dac_start(run, bdir, subs, head, vdd, code, vctrl, vg, name="dacstart"):
    """Return (vbf, vbbf) for the given code with vg and Vctrl held. head: the .lib / .include / .temp lines."""
    bn = " ".join("vdd" if (code >> j) & 1 else "0" for j in range(6))
    bb = " ".join("0" if (code >> j) & 1 else "vdd" for j in range(6))
    deck = f"""* coarse DAC starting point
{head}
{subs}
Vdd vdd 0 {vdd}
Vc vctrl 0 {vctrl}
Vvg vg 0 {vg}
xfine vctrl vg vdd 0 fine_leg
xbias vdd 0 vb vbb icp_ref hv_ref bias_ref_b
xdac vb vbb {bn} {bb} vg 0 coarse_dac
.control
op
echo "DACSTART $&v(xdac.vbf) $&v(xdac.vbbf) $&i(vvg)"
.endc
.end
"""
    log = run(bdir, [(name, deck)])[name]
    m = re.search(r"DACSTART\s+(\S+)\s+(\S+)\s+(\S+)", log)
    if not m:
        raise RuntimeError("dac_start: no DACSTART line in the log:\n" + log[-2000:])
    return float(m.group(1)), float(m.group(2))
