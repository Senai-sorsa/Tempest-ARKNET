"""The one repair of t3 (rule missed: 27-29 of 45 cells): tail size tau per height too, one shared g per member and column kept.
RULE (written before the run): test 2020-21, belt x variable groups (9), heights 20-34 km pooled (values present only):
 (1) share beyond the 99.8 % range within .10-.40 % in >= 8 of 9 groups; (2) pinball loss at the .1 / 99.9 % quantiles better than served by >= 3 % with the station-block 95 % range below 0;
 (3) mean CRPS not worse than served by more than .2 %. DEV 2022-23 printed. Also saves tails.npz (a, tau, edges).   (cwd = repo root)"""
import os, sys, numpy as np
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = open(os.path.join(P, "scripts_extremes", "t3_stormy.py"), encoding="utf8").read(); s = s[:s.index("for nm, R in ((")].replace("os.path.abspath(__file__)", f"r'{os.path.join(P, 'scripts_extremes', 'x.py')}'"); exec(compile(s, "t3", "exec"))
T2 = np.zeros((3, 42))
for b, g in enumerate(belts(FT)):
    z = np.clip(FT["z"][g], -9, 9) / A[b]; k4 = np.nanmean(z**4, 0) / np.nanmean(z**2, 0)**2 / 3 - 1; raw = np.sqrt(np.log1p(np.maximum(k4, 0)) / 4)
    for i in range(3): r = raw[i * ne:(i + 1) * ne]; T2[b, i * ne:(i + 1) * ne] = np.convolve(np.pad(r, 1, "edge"), [.25, .5, .25], "valid")
    print(BE[b][0], "tau u", T2[b, :ne].round(2), "v", T2[b, ne:2*ne].round(2), "T", T2[b, 2*ne:].round(2))
np.savez(os.path.join(P, "scripts_extremes", "tails.npz"), a=A, tau=T2, lat_edges=np.array([25., 50.]), z=E, variables=np.array(["u", "v", "T"]))
def pin(z, q, p): return np.maximum(p * (z - q), (p - 1) * (z - q)) + np.maximum(p * (-z - q), (p - 1) * (-z - q))
J = np.array([int(np.flatnonzero(E == h * 1000)[0]) for h in HK])
for nm, R in (("TEST 2020-21", TE), ("DEV 2022-23", DV)):
    ok1 = 0; L = {"served": [], "new": []}; cr = {"served": [], "new": []}; S = []
    for b, g in enumerate(belts(R)):
        for i in range(3):
            sh = {"served": [], "new": []}
            for j in i * ne + J:
                z = R["z"][g][:, j]; o = np.isfinite(z) & (np.abs(z) < 12); z = z[o]
                for k, a, t in (("served", 1., 0.), ("new", A[b, j], T2[b, j])):
                    c = cut(.002, t); sh[k].append(np.abs(z) / a > c); L[k].append(pin(z, a * c, .999)); cr[k].append(crps(z, a, t))
                S.append(R["st"][g][o])
            v = {k: 100 * np.concatenate(x).mean() for k, x in sh.items()}; ok1 += .1 <= v["new"] <= .4; print(f"  {nm} {BE[b][0]:5s} {'uvT'[i]} beyond 99.8 %: served {v['served']:.2f} new {v['new']:.2f}")
    a, c = np.concatenate(L["new"]), np.concatenate(L["served"]); ix = np.unique(np.concatenate(S), return_inverse=True)[1]; Aa, Cc = np.bincount(ix, a), np.bincount(ix, c); k = np.random.default_rng(0).integers(0, len(Aa), (2000, len(Aa))); q = 100 * (Aa[k].sum(1) / Cc[k].sum(1) - 1)
    print(f"{nm}: (1) {ok1} of 9 | (2) tail loss {100*(a.mean()/c.mean()-1):+.1f} % [{np.percentile(q,2.5):+.1f}, {np.percentile(q,97.5):+.1f}] | (3) CRPS {100*(np.mean(cr['new'])/np.mean(cr['served'])-1):+.2f} %")
