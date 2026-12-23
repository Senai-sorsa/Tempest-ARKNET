"""Is the s1.177 rule reachable? (1) coverage of the 5-95 % range of n=24 members when they are perfect; the same 24 noise draws for every case, as in the judge.
(2) share of observed 1-level layers steeper than the dry adiabat (SABER 2016-21, lidar), against the rule 'not above base' (base share is 0)."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
g = np.random.default_rng(0)
for n in (24, 48, 96, 400):
    E = g.standard_normal((200000, n)); y = g.standard_normal(200000); lo, hi = np.quantile(E, [.05, .95], axis=1); c = ((y >= lo) & (y <= hi)).mean()
    s = []
    for k in range(400):                     # one shared noise set per seed, about 6 independent heights in 48-70 km ~ 4 with 6 km memory
        e = g.standard_normal((4, n)); y = g.standard_normal((4, 2000)); a, b = np.quantile(e, [.05, .95], axis=1); s.append(((y >= a[:, None]) & (y <= b[:, None])).mean())
    print(f"n={n}: perfect members cover {c:.3f}; one shared seed: sd {np.std(s):.3f}, 5-95 % {np.quantile(s,.05):.3f}-{np.quantile(s,.95):.3f}, share of seeds inside .85-.95: {np.mean((np.array(s)>=.85)&(np.array(s)<=.95)):.2f}")
for k in ("saber", "lidar", "mls"):
    d = load(k, 2016, 2021); y = d["y"].astype(float); L = np.diff(y, axis=1) / np.diff(np.asarray(uf.geometric(ZO), float)) * 1e3; ok_ = np.isfinite(L)
    print(k, len(y), "share of 2 km layers steeper than 9.8 K/km:", f"{(L[ok_] < -9.8).mean():.5f}", "steeper than 8:", f"{(L[ok_] < -8).mean():.5f}")
