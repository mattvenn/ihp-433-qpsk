#!/usr/bin/env python3
"""Bit-exact model of verilog/rtl/sd_mash111.v (MASH-1-1-1, or MASH-1-1 with o2 = 1; clocked by mod1). Written by Claude, 2026-12-25.

Each step takes the inputs at one mod1 edge and returns p = N - 64 as registered at that edge. The cocotb test
(verilog/test/test_sd.py) compares the RTL with this cycle by cycle. Run on its own it checks the average and the
noise shaping:

    python3 model/sd_model.py
"""
import numpy as np


class Mash111:
    def __init__(self, W=16):
        self.W, self.M = W, 1 << W
        self.reset(69)

    def reset(self, nint):
        self.a1 = self.a2 = self.a3 = 0
        self.c2d = self.c3d = self.c3dd = 0
        self.p = (nint - 64) & 63
        return self.p

    def step(self, nint, frac, o2=0):
        M = self.M
        s1 = self.a1 + frac
        c1, r1 = s1 // M, s1 % M
        s2 = self.a2 + r1
        c2, r2 = s2 // M, s2 % M
        s3 = self.a3 + r2
        c3, r3 = (s3 // M) & (0 if o2 else 1), s3 % M   # o2: second order (stage 3's carry ignored)
        y = c1 + c2 - self.c2d + c3 - 2 * self.c3d + self.c3dd
        self.a1, self.a2, self.a3 = r1, r2, r3
        self.c2d, self.c3d, self.c3dd = c2, c3, self.c3d
        self.p = (nint + y - 64) & 63
        return self.p


def run(nint, frac, n, W=16):
    m = Mash111(W)
    m.reset(nint)
    return np.array([m.step(nint, frac) for _ in range(n)]) + 64


if __name__ == "__main__":
    W, nint, f_ref = 16, 69, 25e6
    target = 1735.68e6 / f_ref                       # 69.4272
    frac = round((target - nint) * (1 << W))
    n = 1 << 16
    N = run(nint, frac, n, W)
    err = np.cumsum(N - nint - frac / (1 << W))
    print(f"frac = {frac} (N = {nint + frac / (1 << W):.6f}, target {target:.6f}: "
          f"{(nint + frac / (1 << W) - target) * f_ref:+.1f} Hz at the ring)")
    print(f"N range {N.min()}-{N.max()}, mean {N.mean():.6f}, running error max |{np.abs(err).max():.3f}| cycles")
    y = N - N.mean()
    S = np.abs(np.fft.rfft(y * np.hanning(n))) ** 2
    f = np.fft.rfftfreq(n)
    lo, hi = S[(f > 0.001) & (f < 0.01)].mean(), S[(f > 0.3) & (f < 0.5)].mean()
    th = (2 * np.sin(np.pi * 0.005)) ** 6 / (2 * np.sin(np.pi * 0.4)) ** 6
    print(f"noise shaping: power at 0.001-0.01 f_ref vs 0.3-0.5 f_ref = {10 * np.log10(lo / hi):.0f} dB "
          f"((1 - z^-1)^3 predicts about {10 * np.log10(th):.0f} dB)")
