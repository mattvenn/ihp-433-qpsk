#!/usr/bin/env python3
"""Pool the per-chip DAC steps saved by coarse_dac_mc_fingers.py --save (several seeds) and apply the same pass test:
every step's mean +- 4 sigma monotonic (> 0) and within the fine leg's 1.4 steps. Also checks for duplicate chips
across the seeds (the draws must differ). (Claude, 2026-12-23.)

    python3 sim/dac/dac_mc_combine.py LABEL file1.npy file2.npy ...
"""
import sys

import numpy as np

label, files = sys.argv[1], sys.argv[2:]
steps = np.concatenate([np.load(f) for f in files])
n = len(steps)
m, sd = steps.mean(axis=0), steps.std(axis=0)
lo4, hi4 = (m - 4 * sd).min(), (m + 4 * sd).max()
w = int(np.argmax(sd))
dup = len({tuple(np.round(r, 9)) for r in steps}) < n
# sigma of a sigma estimate from n samples: sd / sqrt(2 (n - 1))
print(f"{label}: {n} chips from {len(files)} seeds; worst step {w} -> {w + 1}: mean {m[w]:.3f}, sigma {sd[w]:.4f} "
      f"(+- {sd[w] / np.sqrt(2 * (n - 1)):.4f}) LSB; every step mean +- 4 sigma {lo4:.3f} .. {hi4:.3f} LSB; "
      f"largest seen {steps.max():.3f}, smallest {steps.min():.3f}; "
      f"{'PASS' if lo4 > 0 and hi4 < 1.4 else 'FAIL'}; duplicate chips: {'YES' if dup else 'none'}")
