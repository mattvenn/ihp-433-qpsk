#!/usr/bin/env python3
"""Ring phase noise from a lock run's saved waveform (Claude, 2026-12-30).

    tools/osic-mac python3 sim/pll/diag/ring_pn.py build/pll_pex/pexlock_tt/lock_pexlock_tt.txt --out build/ringpn/tt

Takes the ring output ck (column 3 of lock.py's wrdata) and finds every rising edge at mid-swing after --tsettle.
Phase error of edge k: 2 pi f0 (t_k - t_0 - k / f0), f0 = N x 25 MHz (the locked target), mean removed. Spectrum: Hann
window, one periodogram over the whole settled record (resolution 1 / record). The transient has no device noise, so
what it shows is the sigma-delta's quantisation noise, the reference feedthrough and spurs; the model's sigma-delta
term (model/pll_model.py, 10 pF loop as model/pn_mask.py) is drawn for comparison, with the model's total for scale.
Results at the ring and at the carrier (/ 4: -12 dB, phase / 4).
"""
import argparse, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
ap = argparse.ArgumentParser()
ap.add_argument("raw", help="lock_<tag>.txt written by lock.py (wrdata)")
ap.add_argument("--out", required=True)
ap.add_argument("--tsettle", type=float, default=1000e-9)
ap.add_argument("--nfrac", type=float, default=69 + 27997 / 65536)
ap.add_argument("--fref", type=float, default=25e6)
A = ap.parse_args()

f0 = A.nfrac * A.fref
d = np.loadtxt(A.raw, usecols=(0, 2))
t, ck = d[:, 0], d[:, 1]
s = t >= A.tsettle
mid = 0.5 * (ck[s].min() + ck[s].max())
hi = ck > mid
i = np.where(~hi[:-1] & hi[1:])[0]
te = t[i] + (mid - ck[i]) / (ck[i + 1] - ck[i]) * (t[i + 1] - t[i])
te = te[te >= A.tsettle]
k = np.arange(len(te))
x = te - te[0] - k / f0                       # timing error against the ideal clock, s
slope, icpt = np.polyfit(k, x, 1)
f_fit = 1 / (1 / f0 + slope)
x = x - x.mean()
phi_raw = 2 * np.pi * f0 * x                  # ring phase against the target clock, rad
xd = x - np.polyval([slope, icpt], k)         # against the best-fit clock over this record (removes the drift the
xd -= xd.mean()                               # record is too short to resolve: it leaks through the window)
phi = 2 * np.pi * f0 * xd
rec = te[-1] - te[0]

w = np.hanning(len(phi))
X = np.fft.rfft(phi * w)
fs = f0                                       # one sample per ring cycle
fr = np.fft.rfftfreq(len(phi), 1 / fs)
S = 2 * np.abs(X) ** 2 / (fs * np.sum(w ** 2))   # single-sided S_phi, rad^2/Hz
L_ring = 10 * np.log10(S / 2 + 1e-300)
L_car = L_ring - 20 * np.log10(4)

# model (as model/pn_mask.py)
sys.path.insert(0, os.path.join(REPO, "model"))
argv0 = sys.argv
sys.argv = [argv0[0], "--c-total", "10e-12"]
import pll_model as pm                         # noqa: E402
p = pm.args_()
sys.argv = argv0
p.f_vco = p.post_div * p.f_carrier
n = p.f_vco / p.f_ref
lf = pm.loop_filter(p.bw, p.pm, p.kvco, n, p.icp, p.c_total)
fm = np.logspace(5, np.log10(p.f_ref / 2), 800)
out, _ = pm.noise(fm, p, lf, n)
m_sd = 10 * np.log10(out["sigma_delta"] / 2 / 16)
m_tot = 10 * np.log10(sum(out.values()) / 2 / 16)


def band_rms(lo, hi_):
    m = (fr >= lo) & (fr <= hi_)
    return np.sqrt(np.sum(S[m]) * (fr[1] - fr[0]))


lines = [__doc__.split("\n\n")[0], "", f"file: {A.raw}",
         f"settled record: {te[0]*1e9:.1f} - {te[-1]*1e9:.1f} ns ({rec*1e6:.3f} us, {len(te)} ring edges, "
         f"resolution {1/rec/1e3:.0f} kHz); mid-swing {mid:.3f} V",
         f"target f0 {f0/1e6:.4f} MHz; fitted mean {f_fit/1e6:.4f} MHz ({(f_fit-f0):+.0f} Hz)",
         "",
         f"{'':34s} {'ring':>10s} {'carrier':>10s}",
         f"{'against target: timing rms (ps)':34s} {np.std(x)*1e12:10.2f} {np.std(x)*1e12:10.2f}",
         f"{'against target: phase rms (deg)':34s} {np.degrees(np.std(phi_raw)):10.2f} {np.degrees(np.std(phi_raw))/4:10.2f}",
         "below: against the best-fit clock (drift removed); spectrum from this",
         f"{'timing error rms (ps)':34s} {np.std(xd)*1e12:10.2f} {np.std(xd)*1e12:10.2f}",
         f"{'phase rms, whole record (deg)':34s} {np.degrees(np.std(phi)):10.2f} {np.degrees(np.std(phi))/4:10.2f}",
         f"{'phase pk-pk (deg)':34s} {np.degrees(np.ptp(phi)):10.2f} {np.degrees(np.ptp(phi))/4:10.2f}"]
for lo, hi_ in ((fr[1], 1e6), (1e6, 12.5e6), (fr[1], 12.5e6), (12.5e6, fs / 2)):
    r = np.degrees(band_rms(lo, hi_))
    lines.append(f"{'phase rms ' + f'{lo/1e6:.2g}-{hi_/1e6:.3g} MHz (deg)':34s} {r:10.2f} {r/4:10.2f}")
lines += ["", "L(df) at the carrier, dBc/Hz (simulation bin / model sigma-delta term / model total):"]
for fo in (0.5e6, 1e6, 2e6, 5e6, 10e6, 12.5e6, 25e6, 50e6):
    j = np.argmin(abs(fr - fo))
    lines.append(f"  {fo/1e6:6.1f} MHz   {L_car[j]:7.1f}   {np.interp(fo, fm, m_sd) if fo <= fm[-1] else float('nan'):7.1f}"
                 f"   {np.interp(fo, fm, m_tot) if fo <= fm[-1] else float('nan'):7.1f}")
top = np.argsort(L_car[1:])[::-1][:6] + 1
lines += ["", "largest bins at the carrier: " + ", ".join(f"{fr[j]/1e6:.2f} MHz {L_car[j]:.1f}" for j in sorted(top))]
txt = "\n".join(lines)
print(txt)
os.makedirs(os.path.dirname(A.out) or ".", exist_ok=True)
open(A.out + ".txt", "w").write(txt + "\n")
np.savez(A.out + ".npz", te=te, phi=phi, phi_raw=phi_raw, fr=fr, S=S, f0=f0)

fig, ax = plt.subplots(2, 1, figsize=(10, 8))
ax[0].plot((te - te[0]) * 1e9, np.degrees(phi_raw) / 4, color="black", ls=":", lw=0.8, label="against the target clock")
ax[0].plot((te - te[0]) * 1e9, np.degrees(phi) / 4, color="#1f77b4", lw=0.6, label="against the best-fit clock")
ax[0].set_xlabel("time from 1 us (ns)"); ax[0].set_ylabel("phase error at the carrier (deg)")
ax[0].legend(loc="upper right"); ax[0].grid(alpha=0.3)
m = fr > 0
ax[1].semilogx(fr[m], L_car[m], color="#1f77b4", ls="-", lw=0.8, label=f"extracted lock run, drift removed (bin {1/rec/1e3:.0f} kHz)")
ax[1].semilogx(fm, m_sd, color="#ff7f0e", ls="--", label="model: sigma-delta term")
ax[1].semilogx(fm, m_tot, color="black", ls=":", label="model: total (with device noise)")
ax[1].set_xlim(3e5, 2e8); ax[1].set_ylim(-170, -60)
ax[1].set_xlabel("offset (Hz)"); ax[1].set_ylabel("L(df) at the carrier (dBc/Hz)")
ax[1].legend(loc="upper right"); ax[1].grid(alpha=0.3, which="both")
fig.suptitle(os.path.basename(A.raw) + ": ring phase against an ideal %.2f MHz clock" % (f0 / 1e6))
fig.tight_layout(); fig.savefig(A.out + ".png", dpi=130)
