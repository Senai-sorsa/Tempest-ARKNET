"""Follow-up of g1 (chosen after seeing g1): the zone offset of T that the served net leaves. Sign, height, drift in time, and what each part gives.
Variants (4, all fitted on the past only, scored on 2022): S = shift per column x lead x zone from 2021; K = scale only; SK = both (= D2 of g1);
R = shift from the 180 days that end 11 days before the valid time (rolling, so usable live), falling back on 2021.
Kill rule (before the run): keep a variant when dCRPS <= -1 % with the 95 % interval below 0 in the cell; R replaces S only when it is better by >= 0.5 %."""
import numpy as np
from fclib import load, crps, boot
from gap import CO
A, B = load(2021), load(2022)
lat = np.abs(A["lat"]); Z = {"trop": lat < 23.5, "mid": (lat >= 23.5) & (lat <= 60), "polar": lat > 60}
C = {c: CO[c] for c in ("T 0-1", "T 1-5", "T 5-12", "T 12-18", "RH 12-18", "u 12-18")}
q = lambda S: S["valid"].astype("datetime64[M]").astype(int) % 12 // 3
print("mean residual (forecast+mu-ERA5), by quarter: 2021 q1..q4 | 2022 q1..q4   [K, %, m/s]")
t = np.concatenate([A["valid"], B["valid"]]).astype("datetime64[h]"); n = len(A["valid"])
tot = {c: [[], [], [], [], []] for c in C}
for L in (0, 2, 4, 6, 9):
    ra, rb = (S["err"][:, L] + S["mu"][:, L] for S in (A, B)); sa, sb = A["sd"][:, L], B["sd"][:, L]
    r = np.concatenate([ra, rb]); W = {k: sb.copy() for k in "0SKXR"}; R = {k: rb.copy() for k in "0SKXR"}
    for z, m in Z.items():
        sh = np.nanmean(ra[:, m], (0, 1)); v = np.nanmean(sa[:, m] ** 2, (0, 1))
        R["S"][:, m] -= sh; W["K"][:, m] *= np.sqrt(np.nanmean(ra[:, m] ** 2, (0, 1)) / v)
        R["X"][:, m] -= sh; W["X"][:, m] *= np.sqrt(np.nanmean((ra[:, m] - sh) ** 2, (0, 1)) / v)
        zm = np.nanmean(r[:, m], 1)
        for i in range(len(rb)):
            d = (t[n + i] - t) / np.timedelta64(1, "D"); w = (d >= 11) & (d <= 191)
            R["R"][i, m] -= np.nanmean(zm[w], 0) if w.sum() >= 15 else sh
        for c, j in C.items():
            f = lambda S, x: " ".join(f"{np.nanmean(x[q(S) == k][:, m][:, :, j]):+6.2f}" for k in range(4))
            print(f"d{L+1:2d} {z:5s} {c:8s} {f(A, ra)} | {f(B, rb)}")
    c0 = {k: crps(R[k], W[k]) for k in R}
    for z, m in Z.items():
        for c, j in C.items():
            g = lambda k: c0[k][:, m][:, :, j]
            print(f"   dCRPS % d{L+1:2d} {z:5s} {c:8s} " + "  ".join(f"{nm} {100*(b[0]-1):+5.2f} [{100*(b[1]-1):+5.2f} {100*(b[2]-1):+5.2f}]" for nm, k in (("S", "S"), ("K", "K"), ("SK", "X"), ("R", "R")) for b in [boot(g(k), g("0"))]))
from tempest.profiles.to_heights import HEIGHTS
print("profile of the 2021 | 2022 mean T residual by height, day 5 and 10")
for L in (4, 9):
    for z, m in Z.items():
        for S, y in ((A, 2021), (B, 2022)):
            x = np.nanmean((S["err"][:, L] + S["mu"][:, L])[:, m][:, :, 88:132], (0, 1))
            print(f"d{L+1} {z} {y} " + " ".join(f"{HEIGHTS[k]/1000:.1f}:{x[k]:+.2f}" for k in range(0, 44, 4)))
