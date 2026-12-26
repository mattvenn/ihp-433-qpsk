"""Loop bandwidth and phase margin with C1 and C2 scaled together by the MOS-cap spread (lf_moscap.py). Claude, 2026-12-26.
Open loop as model/pll_model.py. Run: tools/osic-mac python3 sim/lf/lf_cscale.py"""
import numpy as np
Icp,R,C1,C2,K,N=178e-6,64e3,9.3e-12,0.72e-12,41.3e6,69.4272
f=np.logspace(4,8,200000); s=2j*np.pi*f
for lab,k in [("tt design (9.3 pF)",1.0),("ss 0.54 V (11.0 / 11.5)",11.0/11.5),("ff 0.74 V (12.7 / 11.5)",12.7/11.5)]:
    c1,c2=k*C1,k*C2; ct=c1+c2; t2=R*c1*c2/ct
    G=Icp*K/(N*ct)*(1+s*R*c1)/(s**2*(1+s*t2))   # as model/pll_model.py: the 2 pi factors cancel
    i=np.argmin(abs(abs(G)-1)); pm=180+np.angle(G[i],deg=True)
    print(f"{lab:26s} C1 {c1*1e12:5.2f} pF  bandwidth {f[i]/1e6:5.3f} MHz  phase margin {pm:5.1f} deg")
