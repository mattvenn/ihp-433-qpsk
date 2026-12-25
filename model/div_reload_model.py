#!/usr/bin/env python3
"""Event-driven timing model of the 6-cell /2/3 divider chain (sim/div/div_chain6.py), to find when each cell reads
its p bit and so the window in each division when a sigma-delta may change all six p bits at once. Written by Claude,
2026-12-25. Plain Python (no numpy); no transistor simulation.

Logic, from the netlists (cells 1-2: tspclib cell(nand3, modout, modlatch); cells 3-6: subckt std23), cell k:
  on its clock's rising edge (ring for cell 1, q_(k-1) for the others):
      q    <- NOR(q, hold)                 (main flip-flop, D = NOR(q, hold))
      hold <- AND(q, p_k, modin)           (hold flip-flop; TSPC: NAND3 first stage, std: AND3 into a DFF)
  mod_out = latch(AND(NOR(q, hold), modin)), transparent while the cell's clock is low (falls / rises after the
  clock's falling edge); modin of cell k = mod_out of cell k+1, cell 6's modin = 1. mod1 = cell 1's mod_out.
  A read of p_k = a clock rising edge of cell k with q_k = 1 and modin_k = 1 (the only edges where p_k reaches the
  hold flip-flop).

Delays (clock mid-swing to output mid-swing), measured by --calibrate (needs numpy: tools/osic-mac) from the
transistor-level waveform build/bias/div_chain6/tt_1.20_27_1.74_N69.txt (tt, 1.2 V, 27 C, 1.74 GHz): see DELAYS. The p sampling point
(T_SAMP, before the clock edge) is calibrated for the TSPC cells from the reload sweep (cell 1 reads p between
129 and 229 ps before its clock edge: the 500 ps run sees the new p0, the 600 ps run does not); for the standard
cells it is an estimate (AND3 + DFF setup), not measured.

    python3 model/div_reload_model.py > sim/div/results/div_reload_model.txt      # validation + tables
    python3 model/div_reload_model.py --mutate swap|nomodin|nolatch|falledge      # a broken model: must fail
    tools/osic-mac python3 model/div_reload_model.py --calibrate                  # re-measure DELAYS
"""
import argparse
import bisect
import heapq
import sys

F_RING = 1.74e9
T = 1e9 / F_RING                   # ring period, ns
T_OFF = 0.14                       # first ring rising mid-swing in the ngspice bench (PULSE delay 0.1 n + 40 ps)
# per cell: q rise, q fall, hold rise, hold fall (after its clock rises); mod_out rise, fall (after its clock falls), ns
DELAYS = [
    (0.128, 0.068, 0.073, 0.039, 0.106, 0.137),   # cell 1, TSPC, ring clock
    (0.117, 0.058, 0.073, 0.039, 0.089, 0.112),   # cell 2, TSPC (hold delays: cell 1's, cell 2 never holds at N 69)
    (0.232, 0.205, 0.202, 0.182, 0.278, 0.212),   # cell 3, standard cells (mod3 drives cell 2's NAND3 gates)
    (0.251, 0.223, 0.202, 0.182, 0.232, 0.187),   # cell 4 (hold delays: cell 3's)
    (0.251, 0.223, 0.202, 0.182, 0.232, 0.185),   # cell 5
    (0.285, 0.252, 0.202, 0.182, 0.232, 0.184),   # cell 6 (q6 carries the bench's 20 fF)
]
# p must be 1 throughout [edge - T_SAMP_R, edge - T_SAMP_F] for the cell to see a 1 (ns). TSPC, from the 69/70 reload
# sweep: a rising p0 is seen if it arrives 229 ps before the edge, not 129 ps (500 / 600 ps runs); a falling p0 is seen
# 129 ps before, not 30 ps (600 / 700 ps runs): the NAND3's pull-down and the next stage must settle while the clock
# is low, a pull-up only the first stage. Standard cells: one point, an estimate (AND3 + DFF setup), not calibrated.
T_SAMP_R = [0.18, 0.18, 0.10, 0.10, 0.10, 0.10]
T_SAMP_F = [0.08, 0.08, 0.10, 0.10, 0.10, 0.10]
T_SAMP = T_SAMP_R                                 # reported sampling point
# read window (conservative), relative to the clock edge: [edge - SU, edge + H], ns
WIN_SU = [0.30, 0.30, 0.20, 0.20, 0.20, 0.20]
WIN_H = [0.0, 0.0, 0.05, 0.05, 0.05, 0.05]


def pbits(N):
    return tuple(((N - 64) >> k) & 1 for k in range(6))


class Chain:
    """mutate: None, 'swap' (p bits wired to the cells in reverse order), 'nomodin' (cell 3 ignores modin when it
    reads), 'nolatch' (mod_out without the falling-edge latch), 'falledge' (cell 4's flip-flops on the falling edge)."""

    def __init__(self, N0, mutate=None):
        self.mut = mutate
        self.q = [0] * 6
        self.hold = [0] * 6
        self.mo = [0] * 6
        self.mo_tok = [0] * 6
        self.ck = [0] * 6                            # each cell's clock level
        self.ev = []
        self.seq = 0
        self.p_t, self.p_v = [-1e9], [pbits(N0)]     # p history: change times and values
        self.reads = []                              # (cell, edge time, sample time, bit used, p history index, div)
        self.mod1 = []                               # mod1 rising times
        self.log = {}                                # (signal, rising) -> [times]
        self.on_mod1 = None                          # callback(chain, t)
        k = 0
        self.ring_k = k

    def push(self, t, kind, *a):
        self.seq += 1
        heapq.heappush(self.ev, (t, self.seq, kind, a))

    def rec(self, name, v, t):
        self.log.setdefault((name, v), []).append(t)

    def set_p(self, t, N):
        self.push(t, "p", pbits(N))

    def modin(self, k):
        return 1 if k == 5 else self.mo[k + 1]

    def pbit(self, k, t):
        kk = 5 - k if self.mut == "swap" else k
        i = bisect.bisect_right(self.p_t, t - T_SAMP_R[k]) - 1
        j = bisect.bisect_right(self.p_t, t - T_SAMP_F[k]) - 1
        return int(all(self.p_v[x][kk] for x in range(i, j + 1))), (i, j)

    def latch_eval(self, k, t):
        if self.ck[k] and self.mut != "nolatch":
            return
        target = int((not self.q[k]) and (not self.hold[k]) and self.modin(k))
        pend = getattr(self, "_mo_pend", None)
        if pend is None:
            self._mo_pend = pend = [None] * 6
        cur = pend[k] if pend[k] is not None else self.mo[k]
        if target != cur:
            d = DELAYS[k][4] if target else DELAYS[k][5]
            self.mo_tok[k] += 1
            pend[k] = target
            self.push(t + d, "mo", k, target, self.mo_tok[k])

    def clock(self, k, v, t):
        self.ck[k] = v
        active = (v == 0) if (self.mut == "falledge" and k == 3) else (v == 1)
        if active:
            q, h, mi = self.q[k], self.hold[k], self.modin(k)
            if self.mut == "nomodin" and k == 2:
                mi = 1
            pb, idx = self.pbit(k, t)
            nq = int(not (q or h))
            nh = int(q and pb and mi)
            if q and mi:
                self.reads.append((k, t, t - T_SAMP[k], pb, idx, len(self.mod1)))
            dq = DELAYS[k][0] if nq else DELAYS[k][1]
            dh = DELAYS[k][2] if nh else DELAYS[k][3]
            if nq != q:
                self.push(t + dq, "q", k, nq)
            if nh != h:
                self.push(t + dh, "hold", k, nh)
        if not v or self.mut == "nolatch":
            self.latch_eval(k, t)

    def run(self, t_end):
        n = 0
        while T_OFF + n * T < t_end:                 # the ring: rising at T_OFF + nT, falling half a period later
            self.push(T_OFF + n * T, "ck", 1)
            self.push(T_OFF + (n + 0.5) * T, "ck", 0)
            n += 1
        while self.ev:
            t, _, kind, a = heapq.heappop(self.ev)
            if t > t_end:
                break
            if kind == "ck":
                self.clock(0, a[0], t)
            elif kind == "p":
                self.p_t.append(t)
                self.p_v.append(a[0])
            elif kind == "q":
                k, v = a
                self.q[k] = v
                self.rec(f"q{k + 1}", v, t)
                if k < 5:
                    self.clock(k + 1, v, t)
                self.latch_eval(k, t)
            elif kind == "hold":
                k, v = a
                self.hold[k] = v
                self.latch_eval(k, t)
            elif kind == "mo":
                k, v, tok = a
                if tok != self.mo_tok[k]:
                    continue
                self._mo_pend[k] = None
                if v == self.mo[k]:
                    continue
                self.mo[k] = v
                self.rec(f"mo{k + 1}", v, t)
                if k > 0:
                    self.latch_eval(k - 1, t)
                if k == 0 and v:
                    self.mod1.append(t)
                    if self.on_mod1:
                        self.on_mod1(self, t)
        return self

    def periods(self, sig="q6"):
        r = self.log.get((sig, 1), [])
        return [round((b - a) / T) for a, b in zip(r, r[1:])]


# ---------------------------------------------------------------------------------------------------------------
def static(N, ndiv=6, mutate=None):
    return Chain(N, mutate).run((ndiv + 0.5) * 128 * T + 2)


def steady(N, mutate=None):
    """Steady-state division of a static-N run: the mod1 rise t0 (the third), the next mod1 rise, and the reads."""
    c = Chain(N, mutate).run(6 * N * T + 5)
    t0, t1 = c.mod1[2], c.mod1[3]
    rd = [r for r in c.reads if r[5] == 3]           # reads after mod1 rise number 3 (index 2)
    return c, t0, t1, rd


def toggle_run(d, pair=(69, 70), ndiv=8, mutate=None):
    """The ngspice reload bench: N starts at B (pair[1]); at every mod1 rise + d (+ 28 ps to the p edge's
    mid-swing, as measured in the bench) the bits that differ flip, so N alternates A / B."""
    A_, B_ = pair
    st = {"n": B_}

    def cb(c, t):
        st["n"] = A_ if st["n"] == B_ else B_
        c.set_p(t + d + 0.028, st["n"])
    c = Chain(B_, mutate)
    c.on_mod1 = cb
    return c.run(ndiv * max(pair) * T + 0.2)


def classify(per, pair):
    """PASS-current / PASS-next / FAIL as the ngspice bench reports it (its first q6 period is B)."""
    A_, B_ = pair
    l4 = per[-4:]
    ok = len(per) >= 5 and set(l4) <= {A_, B_} and all(x != y for x, y in zip(l4, l4[1:]))
    if not ok:
        return "FAIL"
    return "cur" if per[1] == A_ else "next"


# ngspice tt results: delay (ps) -> (result, q6 periods)    [sim/div/results/div_chain6_reload*.txt]
NG_6970 = {100: "70 69 70 69 70 69 70", 200: "70 69 70 69 70 69 70", 300: "70 69 70 69 70 69 70",
           400: "70 69 70 69 70 69 70", 500: "70 69 70 69 70 69 70", 600: "70 68 70 68 70 68 70",
           700: "70 68 71 68 71 68 71", 800: "70 68 71 68 71 68 71", 900: "70 68 71 68 71 68 71",
           1000: "70 68 71 68 71 68 71", 1500: "70 70 71 70 71 70", 2000: "70 70 69 70 69 70 69",
           3000: "70 70 69 70 69 70 69", 5000: "70 70 69 70 69 70 69", 0: "70 69 70 69 70 69",
           10000: "70 70 69 70 69 70", 15000: "70 70 69 70 69 70", 18000: "70 70 69 70 69 70",
           20000: "70 70 69 70 69 70", 22000: "70 70 69 70 69 70", 25000: "70 70 69 70 69 70",
           30000: "70 70 69 70 69 70"}
NG_69101 = {0: "101 69 101 69 101 69 101 69", 1000: "101 69 101 69 101 69 101 69",
            5000: "101 69 101 69 101 69 101 69", 10000: "101 69 101 69 101 69 101 69",
            15000: "101 69 101 69 101 69 101 69", 20000: "101 69 101 69 101 69 101 69",
            25000: "101 101 69 101 69 101 69", 30000: "101 101 69 101 69 101 69"}
GT_READ = [0.5, 1.75, 3.30, 8.13, 12.98, 22.43]     # transistor-level read times at N 69, ns after mod1 rises
GT_READ_TOL = [0.3, 0.3, 0.3, 0.3, 0.3, 0.3]
GT_EDGES = {("mo1", 0): [0.606], ("q5", 1): [1.164, 22.425], ("q5", 0): [13.203, 31.593], ("q6", 1): [1.449],
            ("q6", 0): [22.677], ("mo6", 0): [13.387], ("mo6", 1): [31.826], ("mo5", 0): [8.539],
            ("mo5", 1): [36.173], ("mo2", 0): [0.939]}


def validate(mutate=None, out=print):
    ok_all = True

    def chk(name, ok, msg):
        nonlocal ok_all
        ok_all &= ok
        out(f"  {'PASS' if ok else 'FAIL'}  {name}: {msg}")

    # V1 every static N divides by N
    bad = [N for N in range(64, 128) if (lambda p: len(p) < 3 or any(x != N for x in p[-3:]))(static(N, mutate=mutate).periods())]
    chk("V1 static N 64-127", not bad, "every q6 period = N" if not bad else f"wrong at N = {bad[:8]}{'...' if len(bad) > 8 else ''}")
    # V2 read times at N 69
    c, t0, t1, rd = steady(69, mutate)
    byc = {}
    for r in rd:
        byc.setdefault(r[0], []).append(r)
    errs, msg = [], []
    for k in range(6):
        rr = byc.get(k, [])
        if len(rr) != 1:
            errs.append(k)
            msg.append(f"c{k + 1}: {len(rr)} reads")
            continue
        ts = rr[0][2] - t0
        e = ts - GT_READ[k]
        if abs(e) > GT_READ_TOL[k]:
            errs.append(k)
        msg.append(f"c{k + 1} {ts:.2f} (edge {rr[0][1] - t0:.2f}; ref {GT_READ[k]:.2f})")
    chk("V2 reads at N 69, one per cell, within 0.3 ns", not errs, "; ".join(msg))
    # V3 edges at N 69 (partly circular: the delays come from this waveform; the logic picks the edge)
    worst, miss = 0.0, []
    for (s, v), ref in GT_EDGES.items():
        got = [t - t0 for t in c.log.get((s, v), []) if -1 < t - t0 < t1 - t0 - 1 + (2 if s == "mo2" else 0)]
        for r in ref:
            m = min((abs(g - r) for g in got), default=99)
            worst = max(worst, m)
            if m > 0.1:
                miss.append(f"{s}{'+' if v else '-'}{r}")
    chk("V3 edges at N 69 within 0.1 ns", not miss, f"worst {worst * 1000:.0f} ps" + (f", off: {miss}" if miss else ""))
    # V4 / V5 reload benches
    for pair, ng in (((69, 70), NG_6970), ((69, 101), NG_69101)):
        bad = []
        for d, s in sorted(ng.items()):
            ref = [int(x) for x in s.split()]
            per = toggle_run(d / 1000, pair, ndiv=len(ref) + 1, mutate=mutate).periods()
            same = per[1:len(ref)] == ref[1:]       # the first period depends on the start-up state (not modelled)
            if not same:
                bad.append(f"{d} ps: model {' '.join(map(str, per[:len(ref)]))} / ngspice {s}")
        chk(f"V{4 if pair[1] == 70 else 5} reload {pair[0]}/{pair[1]} ({len(ng)} delays), q6 periods 2 on identical", not bad,
            "all match" if not bad else "; ".join(bad[:3]) + (" ..." if len(bad) > 3 else ""))
    return ok_all


# ---------------------------------------------------------------------------------------------------------------
def windows(N):
    """Quiet window of a static-N division, ns after mod1 rises: from the end of the last read window of this division
    to the start of the first read window of the next. Also the read edges and the candidate clock edges."""
    c, t0, t1, rd = steady(N)
    w_end = max(r[1] + WIN_H[r[0]] for r in rd) - t0
    nxt = [r for r in c.reads if r[5] == 4]
    w_start = min(r[1] - WIN_SU[r[0]] for r in nxt) - t0
    rd_t = {r[0]: r[1] - t0 for r in rd}
    q6lo = list(zip(c.log[("q6", 0)], c.log[("q6", 1)][1:] if c.log[("q6", 1)][0] < c.log[("q6", 0)][0] else c.log[("q6", 1)]))

    def in_div(ts):
        return [t - t0 for t in ts if t0 <= t < t1]
    cand = {"q6 fall": in_div(c.log[("q6", 0)]),
            "q5 fall, q6 low": in_div([t for t in c.log[("q5", 0)] if any(a < t < b for a, b in q6lo)]),
            "mod6 rise": in_div(c.log[("mo6", 1)])}
    return dict(N=N, t_div=t1 - t0, w_end=w_end, w_start=w_start, reads=rd_t, nreads=len(rd), cand=cand,
                order=[r[0] for r in rd])


def transition_ok(Nold, Nnew, d):
    """Steady Nold, then the six p bits change together at (mod1 rise + d) of one division (the third). OK if every
    division's six reads used one p value (strict: no sampling window straddles the change) and the q6 periods after
    start-up read Nold, ..., Nold, Nnew, ..., Nnew."""
    st = {"n": 0}

    def cb(c, t):
        st["n"] += 1
        if st["n"] == 3:
            c.set_p(t + d, Nnew)
    c = Chain(Nold)
    c.on_mod1 = cb
    c.run((6 * max(Nold, Nnew) + 2) * T)
    divs = {}
    for r in c.reads:
        if r[5] >= 1:
            divs.setdefault(r[5], set()).update(r[4])
    strict = all(len(v) == 1 for v in divs.values())
    per = c.periods()[1:]                           # the first period depends on the start-up state
    i = next((j for j, x in enumerate(per) if x != Nold), len(per))
    clean = all(x == Nnew for x in per[i:]) and len(per) - i >= 2
    return strict and clean, strict, per


WAVE = "build/bias/div_chain6/tt_1.20_27_1.74_N69.txt"
WCOL = {"ck": 1, "q1": 5, "q2": 7, "q3": 9, "q4": 43, "q5": 25, "q6": 3, "mo1": 11, "mo2": 15, "mo3": 45, "mo4": 47,
        "mo5": 23, "mo6": 21, "h1": 17, "h2": 19, "h3": 27, "h4": 29, "h5": 31, "h6": 33}


def calibrate():
    """Median delays in the ngspice waveform after 45 ns: clock rise -> q, hold; clock fall -> mod_out (ps)."""
    import numpy as np
    x = np.loadtxt(WAVE)
    t = x[:, 0]

    def edges(name, rising):
        y = x[:, WCOL[name]]
        s_ = y > 0.6
        i = np.where((s_[1:] & ~s_[:-1]) if rising else (~s_[1:] & s_[:-1]))[0]
        return t[i] + (0.6 - y[i]) * (t[i + 1] - t[i]) / (y[i + 1] - y[i])

    def dl(ev, ref):
        ev = ev[ev > 45e-9]
        return f"{np.median([e - ref[ref < e][-1] for e in ev]) * 1e12:5.0f}" if len(ev) else "    -"
    clk = ["ck", "q1", "q2", "q3", "q4", "q5"]
    print("cell  q rise  q fall  hold rise  hold fall  mo rise  mo fall   (ps; '-': no such edge at N 69)")
    for k in range(6):
        cr, cf = edges(clk[k], 1), edges(clk[k], 0)
        print(f"{k + 1:4d}  {dl(edges(f'q{k + 1}', 1), cr):>6}  {dl(edges(f'q{k + 1}', 0), cr):>6}  "
              f"{dl(edges(f'h{k + 1}', 1), cr):>9}  {dl(edges(f'h{k + 1}', 0), cr):>9}  "
              f"{dl(edges(f'mo{k + 1}', 1), cf):>7}  {dl(edges(f'mo{k + 1}', 0), cf):>7}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mutate", default=None, choices=["swap", "nomodin", "nolatch", "falledge"])
    ap.add_argument("--all-pairs", action="store_true", default=True)
    ap.add_argument("--calibrate", action="store_true", help="re-measure the delays from the ngspice waveform")
    A = ap.parse_args()
    if A.calibrate:
        calibrate()
        return 0
    print(__doc__.split("\n\n")[0] + "\n")
    print("Reproduce:  python3 model/div_reload_model.py > sim/div/results/div_reload_model.txt")
    print("            python3 model/div_reload_model.py --mutate swap     (also nomodin, nolatch, falledge)\n")
    print(f"Ring {F_RING / 1e9:.2f} GHz, period {T:.4f} ns. Delays and the TSPC sampling point are tt, 1.2 V, 27 C only.")
    print("p sampling (the model's reads): TSPC cells 1-2 need p stable over [edge - 0.18, edge - 0.08] ns, fitted to "
          "the 69/70 reload\nsweep (500 / 600 / 700 ps runs); standard cells 3-6 at edge - 0.10 ns (an estimate).")
    print("Read window used for the quiet window (wider, for margin): TSPC [edge - 0.30, edge], standard cells "
          "[edge - 0.20, edge + 0.05] ns.\n")
    print("1. Validation" + (f" (MUTATED: {A.mutate})" if A.mutate else ""))
    ok = validate(A.mutate)
    print(f"  => {'ALL PASS' if ok else 'VALIDATION FAILED'}\n")
    if A.mutate:
        return 0 if not ok else 1
    if not ok:
        print("Validation failed: no tables.")
        return 1
    print("   Mutation tests (a deliberately broken model must fail the validation):")
    for m, what in (("swap", "p bits wired to the cells in reverse order"),
                    ("nomodin", "cell 3 reads without the modin condition"),
                    ("nolatch", "mod_out without its falling-edge latch"),
                    ("falledge", "cell 4's flip-flops on the falling clock edge")):
        lines = []
        r = validate(m, out=lines.append)
        failed = [x.split(":")[0].split()[1] for x in lines if x.strip().startswith("FAIL")]
        print(f"     {m:9s} ({what}): {'still passes - mutation NOT caught' if r else 'caught, fails ' + ', '.join(failed)}")
    print()

    W = {N: windows(N) for N in range(64, 128)}
    print("2. Reads and quiet window per N (static N), ns after mod1 rises (ring cycles in brackets).")
    print("   read = the clock edge of the cell's read; quiet window = end of the last read window -> start of the next")
    print("   division's first read window (the next mod1 rise is at t_div).\n")
    print(f"{'N':>4} {'p5..p0':>7} {'t_div':>6} | {'c1':>5} {'c2':>5} {'c3':>5} {'c4':>5} {'c5':>6} {'c6':>6} | "
          f"{'quiet from':>10} {'to':>6} {'length':>13} | {'q6 fall':>7} {'q5f,q6lo':>14} {'mod6 r':>7}")
    for N, w in W.items():
        r = w["reads"]
        qf = w["cand"]["q6 fall"]
        q5 = w["cand"]["q5 fall, q6 low"]
        m6 = w["cand"]["mod6 rise"]
        L = w["w_start"] - w["w_end"]
        print(f"{N:4d} {format(N - 64, '06b'):>7} {w['t_div']:6.2f} | " + " ".join(f"{r[k]:5.2f}" if k < 4 else f"{r[k]:6.2f}" for k in range(6))
              + f" | {w['w_end']:10.2f} {w['w_start']:6.2f} {L:6.2f} ({L / T:4.1f})"
              + f" | {','.join(f'{x:.2f}' for x in qf):>7} {','.join(f'{x:.2f}' for x in q5):>14} {','.join(f'{x:.2f}' for x in m6):>7}")
    order_ok = all(w["order"] == list(range(6)) and w["nreads"] == 6 for w in W.values())
    print(f"\n   every N: six reads per division, in the order cell 1 ... cell 6: {'yes' if order_ok else 'NO'}")

    # usable window: as a time after mod1 rise; the end depends only on the fixed cell-1 read after the next mod1
    # rise, so it is t_div(N) + a constant
    we = max(w["w_end"] for w in W.values())
    ws_rel = min(w["w_start"] - w["t_div"] for w in W.values())
    print("\n3. Usable window over N ranges (all N in the range), ns after mod1 rises")
    for lo, hi in ((64, 127), (66, 73), (64, 95), (96, 127)):
        ws = [W[N] for N in range(lo, hi + 1)]
        e = max(w["w_end"] for w in ws)
        s = min(w["w_start"] for w in ws)
        print(f"   N {lo:3d}-{hi:3d}: quiet from {e:6.2f} ns to {s:6.2f} ns after mod1 rises: {s - e:6.2f} ns "
              f"({(s - e) / T:5.1f} ring cycles); worst N for the start {max(ws, key=lambda w: w['w_end'])['N']}, "
              f"for the end {min(ws, key=lambda w: w['w_start'])['N']}")
    print("   Relative to the NEXT mod1 rise (the division's end), ns:")
    for lo, hi in ((64, 127), (66, 73), (64, 95), (96, 127)):
        ws = [W[N] for N in range(lo, hi + 1)]
        e = max(w["w_end"] - w["t_div"] for w in ws)
        s_ = min(w["w_start"] - w["t_div"] for w in ws)
        print(f"   N {lo:3d}-{hi:3d}: quiet from {e:6.2f} to {s_:5.2f} ns: {s_ - e:6.2f} ns ({(s_ - e) / T:5.1f} ring cycles);"
              f" worst N for the start {max(ws, key=lambda w: w['w_end'] - w['t_div'])['N']}")
    print(f"   The window always ends {ws_rel:.2f} ns after the NEXT mod1 rise (cell 1's read, 2 ring edges after mod1"
          " rises, minus its window),\n   and starts after cell 6's read, which moves with N; relative to mod1 the window"
          f" opens at the latest at {we:.2f} ns.")

    print("\n4. Candidate sigma-delta clock edges: margin (ns, ring cycles) from the end of the last read window before"
          " the edge,\n   and to the start of the first read window after it (the sigma-delta's own clock-to-p delay"
          " must fit in the second).")
    for name in ("q6 fall", "q5 fall, q6 low", "mod6 rise"):
        worst_b, worst_a, counts, wb_N, wa_N = 1e9, 1e9, {}, None, None
        for N, w in W.items():
            ts = w["cand"][name]
            counts.setdefault(len(ts), []).append(N)
            for t in ts:
                b, a = t - w["w_end"], w["w_start"] - t
                if b < worst_b:
                    worst_b, wb_N = b, N
                if a < worst_a:
                    worst_a, wa_N = a, N
        cs = "; ".join(f"{n} per division at N {_ranges(v)}" for n, v in sorted(counts.items()))
        rel = [t - w["t_div"] for w in W.values() for t in w["cand"][name][-1:]]
        print(f"   {name:16s} before {worst_b:6.2f} ns ({worst_b / T:5.1f}) worst at N {wb_N};  after {worst_a:6.2f} ns "
              f"({worst_a / T:5.1f}) worst at N {wa_N}.\n   {'':16s} (last one) {min(rel):.2f} .. {max(rel):.2f} ns from the next mod1 rise; {cs}")

    print("\n5. Transitions N_old -> N_new, all six p bits changed together at mod1 rise + d (d in ns).")
    print("   Predicted quiet window from section 2 (it depends on N_old only); checked by simulating the change at"
          " points across it.")
    step = 0.1
    nscan, worse, extra = 0, [], []
    for a in range(66, 74):                         # 66-73: scan d across the whole division
        w = W[a]
        pred = lambda d: w["w_end"] <= d <= w["w_start"] or d <= w["w_start"] - w["t_div"]
        for b in range(66, 74):
            if a == b:
                continue
            ds = [round(i * step, 2) for i in range(int((w["t_div"] + 1) / step))]
            good = [transition_ok(a, b, d)[0] for d in ds]
            nscan += len(ds)
            miss = [d for d, g in zip(ds, good) if pred(d) and not g]
            ext = [d for d, g in zip(ds, good) if g and not pred(d)]
            if miss:
                worse.append((a, b, _ranges_f(miss)))
            if ext:
                extra.append(max(min(abs(d - w["w_end"]), abs(d - w["w_start"]), abs(d - (w["w_start"] - w["t_div"])))
                                 for d in ext))
    print(f"   66-73 (56 pairs with N_old != N_new), d = 0 .. t_div + 1 ns in {step} ns steps ({nscan} runs):")
    print(f"     inside the predicted window and not clean: {'none' if not worse else worse}")
    ex = "none" if not extra else (f"{len(extra)} pairs, at most {max(extra):.2f} ns beyond its edges (the read "
                                   "windows are wider than the model's sampling points, on purpose)")
    print("     clean (every division's reads from one p value) outside the predicted window: " + ex)
    for a, b in ((69, 70), (69, 68), (73, 66)):
        w = W[a]
        ds = [round(i * 0.05, 2) for i in range(int((w["t_div"] + 1) / 0.05))]
        bad = [d for d in ds if not transition_ok(a, b, d)[0]]
        print(f"   {a} -> {b}, d in 0.05 ns steps: not clean at d = {_ranges_f(bad)} ns; predicted window "
              f"0 .. {w['w_start'] - w['t_div']:.2f} and {w['w_end']:.2f} .. {w['w_start']:.2f}")
    if A.all_pairs:
        f2 = []
        for a in range(64, 128):
            w = W[a]
            for b in range(64, 128):
                for d in (w["w_end"] + 0.05, (w["w_end"] + w["w_start"]) / 2, w["w_start"] - 0.05):
                    if a != b and not transition_ok(a, b, d)[0]:
                        f2.append((a, b, round(d, 2)))
        print(f"   all 64 x 64 pairs, d at the window's start + 0.05, middle and end - 0.05 ns ({3 * 64 * 63} runs): "
              f"{'all clean' if not f2 else f'{len(f2)} not clean, e.g. {f2[:5]}'}")
    return 0


def _ranges(v):
    v = sorted(v)
    out, s = [], v[0]
    for a, b in zip(v, v[1:] + [None]):
        if b != a + 1:
            out.append(f"{s}" if s == a else f"{s}-{a}")
            s = b
    return ",".join(out)


def _ranges_f(v):
    if not v:
        return "none"
    out, s, p = [], v[0], v[0]
    for x in v[1:]:
        if x - p > 0.051:
            out.append(f"{s:.2f}-{p:.2f}")
            s = x
        p = x
    out.append(f"{s:.2f}-{p:.2f}")
    return ", ".join(out)


if __name__ == "__main__":
    sys.exit(main())
