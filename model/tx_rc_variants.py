#!/usr/bin/env python3
"""Interpolator variants with RC-smoothed tap weights: staircase length and steps, and abrupt switching (1 step)
with only the RC, for QPSK and offset QPSK. Out-of-band power and the worst decision shortfall (see tx_spectrum.py).

    tools/osic-mac python3 model/tx_rc_variants.py > model/results/tx_rc_variants.txt
"""
import os
import sys; sys.argv=['x']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tx_spectrum as t, numpy as np
p=t.args_(); fs=p.rs*p.sps; lo,hi=p.band[0]-p.fc,p.band[1]-p.fc
print(f"{'kind':>6} {'steps':>5} {'t_tr sym':>8} {'tau us':>6} {'out of band':>11} {'short max %':>11}")
for kind in ("qpsk","oqpsk"):
  for n,ttr in ((8,0.4),(8,0.2),(4,0.1),(1,0.02)):
    for tau in (2e-6,4e-6,6e-6):
      z,b=t.tap_weights(n,p,tau,kind,t_tr=ttr)
      f,s=t.psd(z,fs); sn=s/t.band_power(f,s,-fs/2,fs/2)
      oob=10*np.log10(t.band_power(f,sn,-fs/2,lo)+t.band_power(f,sn,hi,fs/2))
      er,em=t.decision_margin(z,b,p,kind)
      print(f"{kind:>6} {n:5d} {ttr:8.2f} {tau*1e6:6.0f} {oob:11.1f} {em:11.2f}")
