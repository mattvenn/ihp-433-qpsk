"""Night 4 (2026-12-27, Matt: "we rerun the locks tonight"). Night 3 repeated after the bench fix: vg, vbf and vbbf now
start at their running values (sim/pll/dacstart.py), so the DAC base's 13 us filter is not kicked at t = 0 (night 3's
runs were void: the ring drifted 8-12 MHz per us). Full PLL at transistor level with the sigma-delta RTL
(sim/pll/lock.py): lock from a small phase offset (3 us), and acquisition from half a cycle of phase error with Vctrl at
0.45 V (5 us), at ss / tt / ff. Codes and vg from the fixed open-loop sweeps (sim/pll/results/open_loop*.txt and the
refine pass, 2026-12-27): tt code 24 (1736-1742 MHz over Vctrl 0.54-0.74 V), vg 0.2805 V; ss code 29 (1736 MHz),
vg 0.1646 V; ff code 22 (1730-1739 MHz), vg 0.3875 V. One ngspice per job.
    tools/longrun night4 tools/osic-mac python3 sim/rerun/sched.py sim/rerun/jobs_night4.py --budget 6 --load 9 --out build/rerun4
Trimmed (2026-12-27 evening, Matt): lock_tt and lock_ss already passed in the daytime, so 4 jobs: lock_ff, acq_tt/ss/ff.
est: about 5 s per simulated ns with four at once (2 at once 3.2, 6 at once 7.35): lock 3 us about 4 h, acq 5 us about 7 h.
"""
B = "MAXPAR=1 NG_LIVE=10e-12 python3 sim/pll/lock.py"   # NG_LIVE: watch with sim/pll/lock_peek.py <tag>
R = "sim/pll/results"
CORN = {"tt": ("tt", 1.2, 27, 24, 0.2805), "ss": ("ss", 1.16, 40, 29, 0.1646), "ff": ("ff", 1.23, 20, 22, 0.3875)}
JOBS = []
for k, (c, v, t, code, vg0) in CORN.items():
    base = f"{B} --corner {c} --vdd {v} --temp {t} --code {code} --vg0 {vg0}"
    if k == "ff":   # tt and ss locked in the daytime runs (2026-12-27, sim/pll/results/lock_tt.txt, lock_ss.txt)
      JOBS.append(dict(name=f"lock_{k}", threads=1, est=int(3000 * 5), prio=1,
                       cmd=f"{base} --tstop 3e-6 --tag lock_{k} --out {R}/lock_{k}.txt > build/rerun4_lock_{k}.out 2>&1"))
    JOBS.append(dict(name=f"acq_{k}", threads=1, est=int(5000 * 5), prio=2,
                     cmd=f"{base} --tstop 5e-6 --tref0 17e-9 --vctrl0 0.45 --tag acq_{k} --out {R}/acq_{k}.txt > build/rerun4_acq_{k}.out 2>&1"))
JOBS.append(dict(name="logcheck", threads=1, est=10, deps=[j["name"] for j in JOBS],
                 cmd="grep -il 'singular\\|timestep too small\\|transient op started' build/bias/pll_lock_*/*.log > build/rerun4/logcheck.txt; echo done >> build/rerun4/logcheck.txt"))
