"""Night 1 (2026-12-22, agreed with Matt): the corner-finding pass plus the Monte Carlo that decides design choices.

Corner policy (mixed-signal skill, references/verification.md): the full corner set once per circuit change, to find
the 3-4 bounding corners of each limit; full PVT + MC only at sign-off on the extracted layout, except MC where a
trim / offset decides a design choice. 'full' = ss / tt / ff / sf / fs x 1.14 / 1.2 / 1.26 V x 20 / 40 C
(biaslib.pvt); VAPWR follows VDD (both rails low or high together; separate-rail sweeps not covered).

Runs inside one tools/osic-mac container (sched.py's /proc CPU watch and load average then see the ngspice jobs):
    tools/longrun night1 tools/osic-mac python3 sim/rerun/sched.py sim/rerun/jobs.py --budget 7 --load 7 --out build/rerun
threads = MAXPAR of the job (every ngspice runs with num_threads=1, biaslib.build_dir). est: guesses from the smoke runs
(2026-12-22), to be replaced by measured times (sim/rerun/durations.py --json).
"""
FREQS = ",".join(f"{2.0 + 0.1 * k:.1f}" for k in range(15))          # 2.0-3.4 GHz
EXTRA = "ss@1.10@40,ss@1.10@20,sf@1.10@40,fs@1.10@40"                  # outside the spec: where the cliff is

JOBS = [
    # 1: TSPC /2/3 maximum frequency: which corner sets the speed limit
    dict(name="div23_pvt", threads=6, est=1200,
         cmd=f"MAXPAR=6 python3 sim/div/div23_tspc.py --corners full,{EXTRA} --freqs {FREQS} "
             "> sim/div/results/div23_tspc_pvt.txt 2>&1"),
    # 2: clock buffer + ring + cell: duty, edges, vg cost
    dict(name="clkbuf_pvt", threads=4, est=900,
         cmd="MAXPAR=4 python3 sim/div/clkbuf.py --corners full,ss@1.10@40 --currents 150,185,220,255,290 --tag _pvt "
             "> sim/div/results/clkbuf_pvt.txt 2>&1"),
    # 3: latch PFD + non-overlap drivers + charge pump: the static-charge (spur) corner
    dict(name="cp_pfd_pvt", threads=4, est=3600,
         cmd="MAXPAR=4 python3 sim/cp/cp_pfd.py --pfd latch --pinv 5 --drv nov --corners full --tag nov_pvt "
             "> sim/cp/results/cp_pfd_nov_pvt.txt 2>&1"),
    # 4: replica-loop stability (AC loop gain + 20-cycle transients), Vctrl ends and middle
    dict(name="rep_stab_pvt", threads=2, est=900,
         cmd="for c in ss tt ff sf fs; do for v in 1.14 1.2 1.26; do for t in 20 40; do for vc in 0.34 0.6 0.93; do "
             "echo \"== $c $v $t $vc\"; python3 sim/cp/osc_check.py --corner $c --vdd $v --temp $t --vctrl $vc "
             "--tag pvt | tail -3; done; done; done; done > sim/cp/results/rep_stability_pvt.txt 2>&1"),
    # 5: bias B + DAC + ring over MOS x resistor corners: calibration range, headroom, temperature drift
    dict(name="bias_dac_ring_pvt", threads=4, est=1200,
         cmd="MAXPAR=4 python3 sim/dac/bias_dac_ring_pvt.py --corners full,ss@1.10@40 --res typ,bcs,wcs "
             "> sim/dac/results/bias_dac_ring_pvt.txt 2>&1"),
    # 6: bias B start-up, 10 us and 10 ms ramps, 5 corners, 20 / 40 C, to 1.14 and 1.26 V (12 CTAT: the null)
    dict(name="ref_b_startup_pvt", threads=2, est=300,
         cmd="MAXPAR=2 python3 sim/bias/ref_b_corners.py --corners ss,tt,ff,sf,fs --ctat 12 --slow 10e-3 "
             "--vdds 1.14,1.26 --tag _pvt > sim/bias/results/ref_b_startup_pvt.txt 2>&1"),
    # 7: coarse DAC Monte Carlo, every finger its own instance: monotonic and within the fine leg (1.4 steps)
    dict(name="dac_mc", threads=1, est=1500,
         cmd="for c in tt ss ff sf fs; do for t in 20 40; do for vg in 0.15 0.13; do "
             "python3 sim/dac/coarse_dac_mc_fingers.py --corner $c --temp $t --vg $vg --nc 200 | sed \"s/^/$c $t $vg: /\"; "
             "done; done; done > sim/dac/results/coarse_dac_mc_pvt.txt 2>&1"),
    # 8: charge pump UP / DN and buffer offset Monte Carlo (one chip per process, own seed); mismatch-off control
    dict(name="cp_mc_tt", threads=4, est=600,
         cmd="MAXPAR=4 python3 sim/cp/cp_mc.py --corner tt --vdd 1.2 --temp 27 --n 200 > sim/cp/results/cp_mc_tt.txt 2>&1"),
    dict(name="cp_mc_ss", threads=4, est=600,
         cmd="MAXPAR=4 python3 sim/cp/cp_mc.py --corner ss --vdd 1.14 --temp 40 --n 200 > sim/cp/results/cp_mc_ss.txt 2>&1"),
    dict(name="cp_mc_ff", threads=4, est=600,
         cmd="MAXPAR=4 python3 sim/cp/cp_mc.py --corner ff --vdd 1.26 --temp 20 --n 200 > sim/cp/results/cp_mc_ff.txt 2>&1"),
    dict(name="cp_mc_nomm", threads=2, est=60,
         cmd="MAXPAR=2 python3 sim/cp/cp_mc.py --n 3 --nomm > sim/cp/results/cp_mc_nomm.txt 2>&1"),
]
