"""D1. Memory of the forecast error 3-24 h later, from space instead of time ("frozen pattern"): an error pattern carried by the wind U passes a fixed place, so
corr(lag t) is at most about rho(U t), rho = correlation of errors between places at the same time. Growth and change of the pattern are left out, so this is an UPPER estimate.
Served residual r = err + mu, day-1 and day-5 leads, places with |lat| >= 25, distance bins over all pairs, wind speed of the forecast at that height (mean over its distribution).
RULE (before the run). Trusted if the 24 h value lies within 0.10 of the measured same-run value (a1, lead 24 -> 48 h, West Texas + Denver) in >= 7 of 9 cells (u, v, T x 1-5, 5-12, 12-18 km).
A balloon-now product is worth a specification if the CRPS gain 1 - sqrt(1 - corr^2) is >= 10 % at 6 h in >= 2 of the 9 cells. One variant."""
import numpy as np
from fclib import load, VAR, BANDS, HEIGHTS as H
D = np.array([0, 150, 300, 450, 600, 900, 1200, 1600, 2000, 2500, 3000, 4000]); mid = .5 * (D[1:] + D[:-1]); T24 = {}
MEAS = {"u": (.07, .04, -.01), "v": (.03, .12, .05), "T": (.07, .06, .12)}
for l, nm in ((0, "day 1"), (4, "day 5")):
    S = np.zeros((len(mid), 176)); n = np.zeros(len(mid)); var = np.zeros(176); nv = 0; spd = []
    for y in (2021, 2022):
        for mo in range(1, 13):
            d = load(y, [mo], keep=("err", "mu")); k = np.flatnonzero(np.abs(d["lat"]) >= 25); la, lo = np.radians(d["lat"][k]), np.radians(d["lon"][k])
            r = d["err"][:, l][:, k] + d["mu"][:, l][:, k]; f = d["obs"][:, k] + d["err"][:, l][:, k]; spd.append(np.hypot(f[..., :44], f[..., 44:88]).reshape(-1, 44)[::3])
            r = np.where(np.isfinite(r), r, 0.); a = np.arccos(np.clip(np.sin(la)[:, None] * np.sin(la) + np.cos(la)[:, None] * np.cos(la) * np.cos(lo[:, None] - lo), -1, 1)) * 6371
            i, j = np.triu_indices(len(k), 1); b = np.digitize(a[i, j], D) - 1; q = b < len(mid); i, j, b = i[q], j[q], b[q]
            var += (r ** 2).sum((0, 1)); nv += r.shape[0] * r.shape[1]
            for m in range(len(mid)): S[m] += np.einsum("tph,tph->h", r[:, i[b == m]], r[:, j[b == m]]); n[m] += (b == m).sum() * len(r)
    rho = S / n[:, None] / (var / nv); spd = np.concatenate(spd); spd = spd[np.isfinite(spd).all(1)]
    print(f"\n### {nm}; pairs per bin {n.astype(int).tolist()}")
    for v in "u v T RH".split():
        for bn, (lo_, hi) in BANDS.items():
            h = np.flatnonzero((H >= lo_) & (H <= hi)); g = rho[:, VAR[v]]; out = []
            for t in (3, 6, 12, 24): out.append(np.mean([np.interp(spd[:, q] * 3.6 * t, np.r_[0, mid], np.r_[1, g[:, q]]).mean() for q in h]))
            if l == 0: T24[v, bn] = out
            print(f"{v:2s} {bn:5s} rho at km " + " ".join(f"{int(x)}:{c:+.2f}" for x, c in zip(mid[:8], g[:8, h].mean(1))) + " | lag 3/6/12/24 h " + " ".join(f"{c:.2f}" for c in out) + " | CRPS gain % " + " ".join(f"{100 * (1 - np.sqrt(1 - c * c)):.0f}" for c in out))
C = [(v, b, T24[v, b], MEAS[v][i]) for v in "uvT" for i, b in enumerate(("1-5", "5-12", "12-18"))]
print("\ntrusted cells (24 h within .10):", sum(abs(c[2][3] - c[3]) <= .1 for c in C), "of 9;  cells with gain >= 10 % at 6 h:", sum(1 - np.sqrt(1 - c[2][1] ** 2) >= .1 for c in C), "of 9")
