"""Night 2 (2026-12-25, 21:15; Matt: "4 at a time", "use the scheduler").

Divider p-bit reload at the corners: Matt's decision (sigma-delta on mod6 rising) and the read-window model's edges.
The mixed-signal run (div_chain6_cosim.py, ss / tt / ff, 60 divisions) was already running outside the scheduler
(2 ngspice, started 20:46 by build/night_all.sh); the load limit counts it. One ngspice per job (MAXPAR=1).
    tools/longrun night2 tools/osic-mac python3 sim/rerun/sched.py sim/rerun/jobs_night2.py --budget 4 --load 4.3 --out build/rerun2
est: from today's runs: 69/70 about 6 min per delay, 69/101 about 11, 64/127 about 14 (scaled from 127 / 101).
"""
B = "python3 sim/div/div_chain6.py --periods 7"
R = "sim/div/results"
CORN = {"ss": "ss@1.16@40", "tt": "tt@1.2@27", "ff": "ff@1.23@20"}
JOBS = []
for c in ("ss", "tt", "ff"):
    k = CORN[c]
    # A. Matt's decision: p changes on mod6 rising + 0-5 ns, every bit changing
    JOBS.append(dict(name=f"m6_all_{c}", threads=1, est=5 * 840, prio=2,
                     cmd=f"MAXPAR=1 {B} --corners {k} --tclk mo6 --tpair 64,127 --toggle 0,1000,2000,3000,5000 > {R}/div_chain6_reload_m6_all_{c}.txt 2>&1"))
    # B. the operating range
    JOBS.append(dict(name=f"m6_66_73_{c}", threads=1, est=2 * 420, prio=1,
                     cmd=f"MAXPAR=1 {B} --corners {k} --tclk mo6 --tpair 66,73 --toggle 1000,3000 > {R}/div_chain6_reload_m6_66_73_{c}.txt 2>&1"))
    JOBS.append(dict(name=f"m6_69_70_{c}", threads=1, est=2 * 360, prio=1,
                     cmd=f"MAXPAR=1 {B} --corners {k} --tclk mo6 --toggle 1000,3000 > {R}/div_chain6_reload_m6_69_70_{c}.txt 2>&1"))
for c in ("ss", "ff"):
    k = CORN[c]
    # C. early window edge at the corners (p0 / p1 after mod1), split in two halves
    JOBS.append(dict(name=f"fine_{c}_a", threads=1, est=7 * 360,
                     cmd=f"MAXPAR=1 {B} --corners {k} --toggle 100,200,300,400,500,600,700 > {R}/div_chain6_reload_fine_{c}_a.txt 2>&1"))
    JOBS.append(dict(name=f"fine_{c}_b", threads=1, est=6 * 360,
                     cmd=f"MAXPAR=1 {B} --corners {k} --toggle 800,900,1000,1500,2000,3000 > {R}/div_chain6_reload_fine_{c}_b.txt 2>&1"))
    # D. cell 6's read time at the corners (p5)
    JOBS.append(dict(name=f"p5_{c}_a", threads=1, est=5 * 660,
                     cmd=f"MAXPAR=1 {B} --corners {k} --tpair 69,101 --toggle 0,5000,10000,15000,20000 > {R}/div_chain6_reload_p5_{c}_a.txt 2>&1"))
    JOBS.append(dict(name=f"p5_{c}_b", threads=1, est=4 * 660,
                     cmd=f"MAXPAR=1 {B} --corners {k} --tpair 69,101 --toggle 22500,25000,27500,30000 > {R}/div_chain6_reload_p5_{c}_b.txt 2>&1"))
JOBS.append(dict(name="logcheck", threads=1, est=10, deps=[j["name"] for j in JOBS],
                 cmd="grep -il 'singular\\|timestep too small' build/bias/div_chain6/*tog*.log > build/rerun2/logcheck.txt; echo done >> build/rerun2/logcheck.txt"))
