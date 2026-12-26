"""Spur lines at the carrier for sigma-delta widths W 16 / 14 / 12 (area option 3). Quick check by Claude, 2026-12-26.
Run: tools/osic-mac python3 model/sd_width_spurs.py"""
import sys; sys.path.insert(0,'model')
import numpy as np
from sd_model import run
from scipy.ndimage import median_filter
fref=25e6; n=1<<19
def tones(W, ff):
    fr=round(ff*(1<<W)); N=run(69,fr,n,W); e=np.cumsum(N-69-fr/(1<<W)); e=e-e.mean()
    win=np.blackman(n); X=np.abs(np.fft.rfft(e*win))/(win.sum()/2)*2*np.pi/4   # rad at the carrier, per line
    f=np.fft.rfftfreq(n,1/fref); P=20*np.log10(X/2+1e-30)
    floor=median_filter(P,301); m=(f>3e3)&(f<1e6)
    exc=P-floor; k=np.argmax(np.where(m,exc,-999))
    return fr, P[k], exc[k], f[k]
print("biggest line 3 kHz-1 MHz at the carrier, in dBc, and how far it stands above the local noise floor")
for ff in (0.4272, 0.1, 0.3333, 0.0123):
    for W in (16,14,12):
        fr,p,x,fq=tones(W,ff)
        print(f"frac {ff:.4f} W={W:2d} (code {fr:5d}): {p:6.1f} dBc, {x:5.1f} dB above floor, at {fq/1e3:7.1f} kHz")
    print()
