"""B1. What users ask, scored on the shared sample: members of the served net (mean, sd, copula) -> outcome -> compared with the outcome of the ERA5 profile.
Outcomes: balloon drift 0-18 km at 5 m/s (east part, distance), strongest wind 0-12 km and its height, shear 0-6 km (vector difference), largest shear in any
1 km layer 0-12 km, freezing level, density at 5 km (hydrostatic from T and RH, surface pressure held), peak dynamic pressure 0-15 km (half rho V^2).
Arms: S served copula; I independent heights; M mirrored refit 2021 (scripts_math_algebra/work_copulas.npz, v sign turned south of the equator).
R = S recalibrated per lead with a shift and a stretch about the member mean fitted on 2021. H = DULL: the outcome of the raw HRES column + its own 2021 error table (shift, 41 quantiles).
RULE (before the run): an outcome is WRONG in the served tool if the share of truths inside the 90 % range is outside .85-.95, or the mean bias exceeds 10 % of the error sd, or
CRPS loses to H by > 2 %. A repair is worth proposing if R or M cuts CRPS by >= 2 % (CI < 0).
Go/no-go: strongest wind 0-12 km below X. Value V(C/L) = (cost of climatology - cost of system)/(cost of climatology - cost of perfect); climatology = rate per place x half year, 2021.
100 of the 400 points, days 1, 3, 5, 7, 10, 60 members. Month by month, no lock."""
import numpy as np, pickle, os, sys
from fclib import load, HEIGHTS, boot
from common_b import *
P = np.arange(0, 400, 4); LI = [0, 2, 4, 6, 9]; N = 60
A = {}
for y in (2021, 2022):
    for mo in range(1, 13):
        d = load(y, [mo]); rng = np.random.default_rng(y * 100 + mo)
        s = np.where(d["lat"][P] < 0, -1, 1)
        for l in LI:
            ob = d["obs"][:, P]; fc = ob + d["err"][:, l][:, P]; mu, sd = d["mu"][:, l][:, P], d["sd"][:, l][:, P]
            ok = np.isfinite(ob).all(-1) & np.isfinite(fc).all(-1) & np.isfinite(sd).all(-1)
            vt = np.repeat(np.arange(len(ob))[:, None] + 10 * mo, len(P), 1)[ok]; pt = np.repeat(P[None], len(ob), 0)[ok]
            ob, fc, mu, sd = ob[ok], fc[ok], mu[ok], sd[ok]; oro = d["oro"][pt]; sg = np.where(d["lat"][pt] < 0, -1, 1)
            zz = rng.standard_normal((len(ob), N, 176), dtype=np.float32); r = {"obs": outcomes(ob[:, None], oro)[:, 0], "fc": outcomes(fc[:, None], oro)[:, 0]}
            for k, C in CH[LB[l]].items():
                z = zz @ C.T
                if k == "M": z[:, :, 44:88] *= sg[:, None, None]
                x = fc[:, None] + mu[:, None] + sd[:, None] * z; x[..., 132:] = np.clip(x[..., 132:], 0, 100); r[k] = outcomes(x, oro)
            r["vt"], r["pt"], r["half"] = vt, pt, np.full(len(vt), 4 <= mo <= 9)
            for k, v in r.items(): A.setdefault((y, l, k), []).append(v)
        print(y, mo, end=" ", flush=True)
A = {k: np.concatenate(v) for k, v in A.items()}
print("\ncrps change % against S [95 % range]; cover = share of truths in the 90 % range; bias = mean(member mean - truth) / error sd; low/high = share of truths under/over the range")
keep = {}
for j, nm in enumerate(NAMES):
    print("\n##", nm)
    for l in LI:
        o1, o2 = A[2021, l, "obs"][:, j], A[2022, l, "obs"][:, j]; vt = A[2022, l, "vt"]
        E = {k: A[2022, l, k][..., j] for k in ("S", "I", "M")}; t = A[2021, l, "S"][..., j]
        m1 = t.mean(1); sh = np.mean(o1 - m1); g = np.sqrt(np.mean((o1 - m1 - sh) ** 2) / np.mean(t.var(1, ddof=1)) ); m2 = E["S"].mean(1, keepdims=True); E["R"] = m2 + sh + g * (E["S"] - m2)
        E["H"] = A[2022, l, "fc"][:, [j]] + np.quantile(o1 - A[2021, l, "fc"][:, j], np.linspace(.5 / 41, 1 - .5 / 41, 41))
        c = {k: ecrps(v, o2) for k, v in E.items()}; line = f"day {l+1:2d} crps {c['S'].mean():7.3f} "
        for k in "IMRH":
            b = 100 * np.array(boot(bysum(c[k], vt), bysum(c["S"], vt))) - 100; line += f"| {k} {b[0]:+5.1f} [{b[1]:+.1f},{b[2]:+.1f}] "
        for k in "SMRH":
            q = np.quantile(E[k], [.05, .95], axis=1); line += f"| {k} cover {((o2 >= q[0]) & (o2 <= q[1])).mean():.2f} lo {(o2 < q[0]).mean():.2f} hi {(o2 > q[1]).mean():.2f} bias {(E[k].mean(1) - o2).mean() / (E[k].mean(1) - o2).std():+.2f} "
        print(line + f"| g {g:.2f}")
print("\n## Go / no-go: strongest wind 0-12 km below X. Reliability: told / seen by class of told probability; then economic value")
j = NAMES.index("max wind 0-12 km"); al = np.array([.02, .05, .1, .2, .3, .5, .7, .9])
for X in (20, 30, 40):
    for l in LI:
        o1, o2 = A[2021, l, "obs"][:, j] >= X, A[2022, l, "obs"][:, j] >= X; n1 = A[2021, l, "pt"] * 2 + A[2021, l, "half"]; n2 = A[2022, l, "pt"] * 2 + A[2022, l, "half"]
        cl = ((np.bincount(n1, o1, 802) + o1.mean()) / (np.bincount(n1, None, 802) + 1))[n2]
        q = {"S": (A[2022, l, "S"][..., j] >= X).mean(1), "M": (A[2022, l, "M"][..., j] >= X).mean(1), "yes/no HRES": (A[2022, l, "fc"][:, j] >= X).astype(float)}
        h = np.sort(o1 * 0. + A[2021, l, "obs"][:, j] - A[2021, l, "fc"][:, j]); q["H"] = 1 - np.searchsorted(h, X - A[2022, l, "fc"][:, j]) / len(h)
        k = np.digitize(q["S"], [.02, .1, .3, .5, .7, .9, .98]); print(f"X {X} day {l+1:2d} bad-wind rate {o2.mean():.2f} | S told/seen " + " ".join(f"{q['S'][k == i].mean():.2f}/{o2[k == i].mean():.2f}" for i in range(8) if (k == i).sum() > 30))
        cost = lambda p: np.array([np.where(p > a, a, o2).mean() for a in al]); cc, cp = cost(cl), al * o2.mean()
        print("      value at C/L " + str(al.tolist()) + " " + " ".join(f"| {n}: " + " ".join(f"{v:+.2f}" for v in (cc - cost(p)) / (cc - cp)) for n, p in q.items()))
