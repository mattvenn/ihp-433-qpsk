#!/usr/bin/env python3
"""Supply-ripple spurs with the ring on the example regulator. Written by Claude (AI), 2026-12-30, for Matt's
regulator study.

1. The supply model of sim/supply/pdn_ripple.py (same PARAMS, read from that file; same sources: the hardened digital
   with clock gating and the transistor blocks, harmonics summed in magnitude = worst case) is split into its two
   rails. In each section of the ladder the series current is the same on both rails (the only paths between the
   rails are the shunt capacitors), so the ripple across the rails at the ring, V = I_k (Z_vdd,k + Z_vss,k) summed
   over the sections, splits into a VDD-side drop (the gate, the VDD halves of the package / grid / stripes, and the
   board's decoupling, the board ground plane being the reference) and a ground bounce V_ss (the VSS halves).
2. Today (the ring on VDPWR): df = K_VDD V.
   With the regulator (the ring's PMOS rail on vreg, the feed - bias B, DAC, fine leg - still on VDPWR, everything on
   the shared local ground): the regulator sees VAPWR - ground = -V_ss (VAPWR's own path carries none of the
   digital's current) and VDPWR - ground = -V; the ring rail moves by H_ap V_ss + H_dp V (reg_ac.npz: VAPWR and
   VDPWR rejection at tt / ss / ff), and the feed adds K_f V:
       df = K_r |H_ap V_ss + H_dp V| + K_f V      (magnitudes added: worst case)
   Two sets of sensitivities: (i) "DC K": K_r, K_f from sim/reg/results/ring_split_<corner>.txt, scaled so that
   K_r + K_f = 563 MHz/V (pdn_ripple.py's K_VDD) for a like-for-like comparison; (ii) "K at f_m": the ring rail's
   sensitivity measured at 25 / 50 / 75 / 100 MHz (ring_split_ac.txt, tt: 862 / 1451 / 2020 / 2526 MHz/V, it rises
   with frequency) and the feed's (2.9 / 5.6 MHz/V at 25 / 100 MHz), scaled to ss / ff by their DC K_r ratio. The
   same set is applied to today's case, so both rows of a pair use the same ring.
3. Spur: beta = df / f_m, 20 log(beta / 2) dBc at the ring, -12 dB at the carrier, +5 dBm; limits as pdn_ripple.py
   (-36 dBm; -54 dBm where carrier + f_m falls in 470-694 MHz).

    tools/osic-mac python3 sim/reg/reg_spurs.py > sim/reg/results/reg_spurs.txt
Optional argument: the digital's waveform file (default sim/supply/results/dig_charge_hard_cg.npz).
"""
import ast
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..")
SUP = os.path.join(REPO, "sim", "supply")
K_VDD = 563e6
P_OUT = 5.0
CARRIER = 433.92e6
HARM = [1, 2, 3, 4]
FS = np.array(HARM) * 25e6
KS = {"tt": (501.4e6, 2.9e6), "ss": (554.0e6, 2.0e6), "ff": (453.6e6, 3.2e6)}    # ring_split_<c>.txt (K_r, K_f)

src = open(os.path.join(SUP, "pdn_ripple.py")).read()
tree = ast.parse(src)
PARAMS = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
              and getattr(n.targets[0], "id", "") == "PARAMS")
P = {k: v[0] for k, v in PARAMS.items()}
_dc = P["R_REG"] + 2 * P["R_PKG"] + P["R_GATE"] + P["R_GATE_M"] + 2 * P["R_TM1"]
P_TT = dict(P, R_CHIP=(5.0 - _dc) / 2)


def Z_C(c, f, esr=0.0, esl=0.0):
    w = 2 * np.pi * f
    return esr + 1j * w * esl + 1 / (1j * w * c)


def par(*z):
    return 1 / sum(1 / x for x in z)


def split(f, case, p):
    """(V across the rails at the ring, V_ss ground bounce) per A of digital current, as pdn_ripple.transfer()."""
    w = 2 * np.pi * f
    z_board = par(p["R_REG"] + 1j * w * 5e-9, Z_C(p["C_BULK"], f, 0.005, 2e-9), Z_C(p["C_BOARD"], f, 0.02, 0.5e-9))
    s2v = p["R_PKG"] + 1j * w * p["L_PKG"] + p["R_CHIP"]           # board -> chip node, VDD half
    s2s = s2v                                                       # VSS half
    s3v = p["R_GATE"] + p["R_GATE_M"] + p["R_TM1"]                  # chip node -> stripes, VDD (gate on VDD only)
    s3s = p["R_TM1"]
    zc_up = z_board + s2v + s2s
    zc = par(zc_up, Z_C(p["C_CHIP"], f))
    zp_up = zc + s3v + s3s
    zp = par(zp_up, Z_C(p["C_PROJ"], f))
    i = 1.0
    vp = i * zp
    i3 = vp / zp_up
    vc = i3 * zc
    i2 = vc / zc_up
    vss = i2 * s2s + i3 * s3s
    v = vp
    if case == "a":
        v = v + 2 * i * p["R_SHARED"]
        vss = vss + i * p["R_SHARED"]
    return v, vss


def harm_of(i, n=4):
    X = np.fft.rfft(i) / len(i)
    return np.array([2 * abs(X[h]) for h in range(1, n + 1)])


def limit(fm):
    out = []
    for s in (-1, 1):
        fx = CARRIER + s * fm
        band = any(a <= fx / 1e6 <= b for a, b in ((47, 74), (87.5, 118), (174, 230), (470, 694)))
        out.append(-54.0 if band else -36.0)
    return min(out)


def spur_dbm(df, fm):
    beta = df / fm
    return 20 * np.log10(np.maximum(beta / 2, 1e-30)) - 12 + P_OUT


def main():
    dpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SUP, "results", "dig_charge_hard_cg.npz")
    dig = np.load(dpath)
    blk = np.load(os.path.join(SUP, "results", "blocks_iq.npz"))
    others = sum(harm_of(blk[f"{bn}_tt_per"]) for bn in ("divider", "pfd", "ref_buf") if f"{bn}_tt_per" in blk)
    # pdn_ripple.py's "digital (aligned edges)" uses i_aligned; its gated row uses i_aligned_gated. The hardened files
    # carry the clock-gated macro as i_aligned_gated (dig_charge_hardened.py) and as i_aligned when run on cg alone.
    i_dig = harm_of(dig["i_aligned"])
    i_w = i_dig + others
    ac = np.load(os.path.join(HERE, "results", "reg_ac.npz"))
    f_ac = ac["f"]
    H = {c: (np.interp(FS, f_ac, ac[f"{c}_ap"].real) + 1j * np.interp(FS, f_ac, ac[f"{c}_ap"].imag),
             np.interp(FS, f_ac, ac[f"{c}_dp"].real) + 1j * np.interp(FS, f_ac, ac[f"{c}_dp"].imag)) for c in KS}
    lims = np.array([limit(f) for f in FS])
    hf = np.load(os.path.join(HERE, "results", "ring_split_ac.npz"))
    kr_hf = np.array([float(hf[f"ring_{h * 25}"]) for h in HARM])
    kf_hf = np.interp(FS, [25e6, 100e6], [float(hf["feed_25"]), float(hf["feed_100"])])
    print(__doc__.split("\n\n")[0] + "\n")
    print(f"Digital source: {os.path.relpath(dpath, REPO)}; worst-case current harmonics (uA, with the transistor blocks): "
          + ", ".join(f"{h * 25} MHz {x * 1e6:.0f}" for h, x in zip(HARM, i_w)))
    print(f"Limits at +{P_OUT:.0f} dBm (tighter side): " + ", ".join(f"+/-{h * 25} MHz {l:.0f} dBm" for h, l in zip(HARM, lims)))
    cases = [("a", "shared strap pair", P), ("b", "separate straps / ring trunk", P), ("b", "b, TT's 5 ohm PDN figure", P_TT),
             ("a", "a, TT's 5 ohm PDN figure", P_TT)]
    print("\n1. Supply / ground split of the ripple at the ring (uV amplitude, worst-case sum; share of V that is ground):")
    print(f"  {'case':<34} " + " ".join(f"{str(h * 25) + ' MHz: V / V_ss / ss %':>28}" for h in HARM))
    rows = []
    for c, name, p in cases:
        v = np.array([split(f, c, p)[0] for f in FS]) * i_w
        vs = np.array([split(f, c, p)[1] for f in FS]) * i_w
        rows.append((c, name, v, vs))
        print(f"  {c + ' ' + name:<34} " + " ".join(f"{abs(a) * 1e6:9.0f} /{abs(b) * 1e6:7.0f} /{abs(b) / abs(a) * 100:5.0f} %"
                                                   for a, b in zip(v, vs)))
    print("  (check: V equals pdn_ripple.py's |Z| x I for the same case: " +
          ", ".join(f"{abs(rows[1][2][k]) * 1e6:.0f}" for k in range(4)) + " uV in case b)")

    summary = []
    for kset in ("DC K", "K at f_m"):
        print(f"\n2{'a' if kset == 'DC K' else 'b'}. Spurs at the antenna (dBm) and margin to the limit (dB; negative fails), "
              f"worst-case sum, {kset}" + (" (as pdn_ripple.py):" if kset == "DC K" else
                                         " (ring rail " + " / ".join(f"{x / 1e6:.0f}" for x in kr_hf) + " MHz/V, tt):"))
        print(f"  {'case':<34} {'supply':<26} " + " ".join(f"{'+/-' + str(h * 25) + ' MHz':>11}" for h in HARM) + "   margins")
        for c, name, v, vs in rows:
            for cr in ("tt", "ss", "ff"):
                kr0, kf0 = KS[cr]
                if kset == "DC K":
                    sc = K_VDD / (kr0 + kf0)
                    kr, kf = sc * kr0 * np.ones(4), sc * kf0 * np.ones(4)
                else:
                    kr, kf = kr_hf * kr0 / KS["tt"][0], kf_hf
                if cr == "tt":
                    d0 = spur_dbm((kr + kf) * np.abs(v), FS)
                    print(f"  {c + ' ' + name:<34} {'VDPWR (today)':<26} " + " ".join(f"{x:11.1f}" for x in d0) +
                          "   " + " ".join(f"{l - x:6.1f}" for l, x in zip(lims, d0)))
                    summary.append((kset, c, name, "today", d0, lims - d0, None, None))
                hap, hdp = H[cr]
                vreg_rel = np.abs(hap * vs + hdp * v)
                df = kr * vreg_rel + kf * np.abs(v)
                d = spur_dbm(df, FS)
                print(f"  {'':<34} {'regulator ' + cr:<26} " + " ".join(f"{x:11.1f}" for x in d) +
                      "   " + " ".join(f"{l - x:6.1f}" for l, x in zip(lims, d)))
                summary.append((kset, c, name, cr, d, lims - d, spur_dbm(kr * vreg_rel, FS), spur_dbm(kf * np.abs(v), FS)))
    print("\n3. What is left with the regulator (tt, K at f_m, dBm at the antenna): through the regulator (ground bounce"
          " on VAPWR, VDPWR through the reference) / the feed on VDPWR (K_f):")
    for kset, c, name, cr, d, m, d_reg, d_feed in summary:
        if cr == "tt" and kset == "K at f_m":
            print(f"  {c + ' ' + name:<34} " + " ".join(f"{a:7.1f} / {b:6.1f}" for a, b in zip(d_reg, d_feed)))
    for kset in ("DC K", "K at f_m"):
        wt = min(m.min() for k, *_, cr, d, m, a, b in summary if k == kset and cr == "today")
        wr = min(m.min() for k, *_, cr, d, m, a, b in summary if k == kset and cr != "today")
        print(f"Worst margin over these cases, {kset}: today {wt:.1f} dB; with the regulator (tt / ss / ff) {wr:.1f} dB")
    print("Not included: VAPWR's own ripple (the TX driver later: at the symbol rate, inside the PLL loop and the\n"
          "regulator's 40 dB; at the carrier and its harmonics, coherent with it), substrate coupling into the ring\n"
          "and the regulator, the extracted ring's lower K_vdd (if any), the digital blocks not designed yet.")


if __name__ == "__main__":
    main()
