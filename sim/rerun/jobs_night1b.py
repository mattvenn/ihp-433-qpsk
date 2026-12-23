"""Night 1b (2026-12-23, 03:15; Matt: "Schedule some more sims, we have at least 5 more hours").

No design changes: these firm up night 1's findings (F1 DAC range, F2 replica phase margin, F3 UP/DN mismatch) and
the results that sat at an edge, so Matt decides from solid numbers. Same limits as night 1 (budget 7, load 7).
    tools/longrun night1b tools/osic-mac python3 sim/rerun/sched.py sim/rerun/jobs_night1b.py --budget 7 --load 7 --out build/rerun1b
"""
COND = [(c, v, t) for c in ("ss", "tt", "ff", "sf", "fs") for v in (1.14, 1.2, 1.26) for t in (20, 40)] + [("ss", 1.1, 40)]
LOCK = " ".join(f"{c},{v},{t}" for c, v, t in COND)
VC = "0.40 0.45 0.50 0.55 0.60 0.65 0.70 0.75 0.80"
DACW = [("fs", 20, 0.15), ("sf", 20, 0.15), ("tt", 20, 0.13)]          # the three closest to 1.4 LSB in night 1
dac_cmd = " ; ".join(
    f"for s in 1 2 3 4 5; do python3 sim/dac/coarse_dac_mc_fingers.py --corner {c} --temp {t} --vg {vg} --nc 400 "
    f"--seed $s --save build/mc1b/{c}_{t}_{vg}_s$s.npy > /dev/null; done; "
    f"python3 sim/dac/dac_mc_combine.py '{c} {t} C vg {vg}' build/mc1b/{c}_{t}_{vg}_s?.npy"
    for c, t, vg in DACW)
FREQS = ",".join(f"{3.4 + 0.2 * k:.1f}" for k in range(7))          # 3.4-4.6 GHz

JOBS = [
    # F2 and the replica loop in closed loop: lock (start-up, +-10 MHz steps) at every condition, 3 in parallel
    dict(name="lock_pvt", threads=3, est=2400,
         cmd=f"mkdir -p sim/cp/results/lock_pvt; for x in {LOCK}; do echo $x; done | xargs -P 3 -I{{}} sh -c "
             "'x={}; IFS=,; set -- $x; python3 sim/cp/cp_lock.py --corner $1 --vdd $2 --temp $3 --tag _pvt "
             "> sim/cp/results/lock_pvt/lock_$1_$2_$3.txt 2>&1'"),
    # F2: phase margin against Vctrl around the minimum, at the worst conditions
    dict(name="rep_fine", threads=1, est=1200,
         cmd="for x in ss,1.14,20 ss,1.14,40 ss,1.1,40 sf,1.14,20 tt,1.14,20; do IFS=,; set -- $x; unset IFS; "
             f"for vc in {VC}; do echo \"== $1 $2 $3 $vc\"; python3 sim/cp/osc_check.py --corner $1 --vdd $2 --temp $3 "
             "--vctrl $vc --tag rfine | tail -1; done; done > sim/cp/results/rep_stability_fine.txt 2>&1"),
    # F3: the corners night 1 left out (sf / fs), and 1000 chips at the worst one
    dict(name="cp_mc_sf_lo", threads=4, est=400,
         cmd="MAXPAR=4 python3 sim/cp/cp_mc.py --corner sf --vdd 1.14 --temp 40 --n 200 > sim/cp/results/cp_mc_sf_lo.txt 2>&1"),
    dict(name="cp_mc_fs_lo", threads=4, est=400,
         cmd="MAXPAR=4 python3 sim/cp/cp_mc.py --corner fs --vdd 1.14 --temp 40 --n 200 > sim/cp/results/cp_mc_fs_lo.txt 2>&1"),
    dict(name="cp_mc_sf_hi", threads=4, est=400,
         cmd="MAXPAR=4 python3 sim/cp/cp_mc.py --corner sf --vdd 1.26 --temp 20 --n 200 > sim/cp/results/cp_mc_sf_hi.txt 2>&1"),
    dict(name="cp_mc_fs_hi", threads=4, est=400,
         cmd="MAXPAR=4 python3 sim/cp/cp_mc.py --corner fs --vdd 1.26 --temp 20 --n 200 > sim/cp/results/cp_mc_fs_hi.txt 2>&1"),
    dict(name="cp_mc_ff_1000", threads=4, est=1900,
         cmd="MAXPAR=4 python3 sim/cp/cp_mc.py --corner ff --vdd 1.26 --temp 20 --n 1000 --tag _1000 "
             "> sim/cp/results/cp_mc_ff_1000.txt 2>&1"),
    # coarse DAC MC: 2000 chips (5 seeds x 400) where night 1 came within 0.03 LSB of the limit
    dict(name="dac_mc_2000", threads=1, est=2400,
         cmd=f"mkdir -p build/mc1b; {{ {dac_cmd} ; }} > sim/dac/results/coarse_dac_mc_2000.txt 2>&1"),
    # F1: every code at the bounding conditions (step size, where the range ends)
    dict(name="dac_ring_codes", threads=4, est=1500,
         cmd="MAXPAR=4 python3 sim/dac/bias_dac_ring_pvt.py --corners ss@1.10@40,fs@1.14@20,sf@1.26@40,ff@1.14@40,tt@1.20@27 "
             "--res typ,bcs,wcs --codes " + ",".join(str(k) for k in range(64)) +
             " --tag _codes > sim/dac/results/bias_dac_ring_codes.txt 2>&1"),
    # the divider's real top speed (night 1 stopped at 3.4 GHz)
    dict(name="div23_ext", threads=4, est=600,
         cmd=f"MAXPAR=4 python3 sim/div/div23_tspc.py --corners full --freqs {FREQS} > sim/div/results/div23_tspc_ext.txt 2>&1"),
]
