"""Night 3 (2026-12-26, Matt: "all six", "use the scheduler"). Full PLL at transistor level with the sigma-delta RTL
(sim/pll/lock.py): lock and settling from a small phase offset (3 us), and acquisition from half a cycle of phase error
with Vctrl at 0.45 V (about 12 MHz slow at tt; 5 us), at ss / tt / ff. Codes from the open-loop sweeps
(sim/pll/results/open_loop*.txt): tt 5 (1724 + about 12), ss 10 (between 1706.5 at 8 and 1754.4 at 12), ff 2 (1718.2 at
0, about 10.6 MHz a code). One ngspice per job.
    tools/longrun night3 tools/osic-mac python3 sim/rerun/sched.py sim/rerun/jobs_night3.py --budget 6 --load 9 --out build/rerun3
est: 2.98-3.12 s per simulated ns at tt today (single job); x1.3 for six at once and for ss.
"""
B = "MAXPAR=1 python3 sim/pll/lock.py"
R = "sim/pll/results"
CORN = {"tt": ("tt", 1.2, 27, 5), "ss": ("ss", 1.16, 40, 10), "ff": ("ff", 1.23, 20, 2)}
JOBS = []
for k, (c, v, t, code) in CORN.items():
    base = f"{B} --corner {c} --vdd {v} --temp {t} --code {code}"
    JOBS.append(dict(name=f"lock_{k}", threads=1, est=int(3000 * 3.1 * 1.3), prio=1,
                     cmd=f"{base} --tstop 3e-6 --tag lock_{k} --out {R}/lock_{k}.txt > build/rerun3_lock_{k}.out 2>&1"))
    JOBS.append(dict(name=f"acq_{k}", threads=1, est=int(5000 * 3.1 * 1.3), prio=2,
                     cmd=f"{base} --tstop 5e-6 --tref0 17e-9 --vctrl0 0.45 --tag acq_{k} --out {R}/acq_{k}.txt > build/rerun3_acq_{k}.out 2>&1"))
JOBS.append(dict(name="logcheck", threads=1, est=10, deps=[j["name"] for j in JOBS],
                 cmd="grep -il 'singular\\|timestep too small\\|transient op started' build/bias/pll_lock_*/*.log > build/rerun3/logcheck.txt; echo done >> build/rerun3/logcheck.txt"))
