"""Loop bandwidth and phase margin against the loop-filter R's spread (sim/lf/lf_res.py: rhigh -35 / +38 %,
rppd -15 / +17 %). Claude, 2026-12-26. Open loop as model/pll_model.py and lf_cscale.py.
Run: tools/osic-mac python3 sim/lf/lf_rscale.py > sim/lf/results/lf_rscale.txt"""
import numpy as np
Icp,R0,C1,C2,K,N=178e-6,64e3,9.3e-12,0.72e-12,41.3e6,69.4272
f=np.logspace(4,8,200000); s=2j*np.pi*f
print(__doc__.split("\n")[0])
for lab,k in [("rhigh low  (-35 %)",0.655),("rppd low   (-15 %)",0.85),("typical",1.0),("rppd high  (+17 %)",1.17),("rhigh high (+38 %)",1.38)]:
    R=k*R0; ct=C1+C2; t2=R*C1*C2/ct
    G=Icp*K/(N*ct)*(1+s*R*C1)/(s**2*(1+s*t2))
    i=np.argmin(abs(abs(G)-1)); pm=180+np.angle(G[i],deg=True)
    print(f"{lab:20s} R {R/1e3:5.1f} kOhm  zero {1/(2*np.pi*R*C1)/1e3:6.0f} kHz  pole {1/(2*np.pi*t2)/1e6:5.2f} MHz  bandwidth {f[i]/1e6:5.3f} MHz  phase margin {pm:5.1f} deg")
