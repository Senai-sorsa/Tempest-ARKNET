"""Where does the 19-34 km wind spread come out too narrow (t1)? Size of z = sd((seen - mean) / predicted spread) for u, v, T at 24 and 30 km: default bundle and s1.138 table; by year, season, belt, longitude sector, and spread over stations. Diagnosis.   (cwd = repo root)"""
import os, sys, numpy as np
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.getcwd())
s = open(os.path.join(P, "scripts_along_track", "c2_balloon_pairs.py"), encoding="utf8").read(); s = s[:s.index("A = rows(2016")].replace(".clip(-8, 8)", ""); exec(compile(s, "c2", "exec"))
R = rows(2012, 2023, 12); yy = 1970 + R["h"] / 24 / 365.2425; mo = ((yy % 1) * 12).astype(int); la, lo = R["lat"], R["lon"]; Z = {"default": R["z"]}
e3 = se.StratExt("models/global/strat_v2_fit2021_sd3"); print("same means and spreads in both bundles:", np.allclose(ext.manifest.get("x", 0), e3.manifest.get("x", 0)), {k: v for k, v in e3.manifest.items() if "sd" in k.lower()} if isinstance(e3.manifest, dict) else "")
J = [(v + str(h), i * ne + int(np.flatnonzero(E == h * 1000)[0])) for i, v in enumerate("uvT") for h in (20, 24, 30)]; al = np.abs(la)
def line(n, g):
    if g.sum() > 300: print(f"{n:22s} n {g.sum():6d} " + " ".join(f"{k}:{np.nanstd(np.clip(R['z'][g][:, j], -8, 8)):.2f}" for k, j in J), "| mean u24 v24 %.2f %.2f" % tuple(np.nanmean(R["z"][g][:, [J[1][1], J[4][1]]], 0)))
for y in range(2012, 2024): line(f"year {y}", yy.astype(int) == y)
for b, g in (("<25", al < 25), ("25-50", (al >= 25) & (al < 50)), (">50", al >= 50)):
    for q, m in (("DJF", (11, 0, 1)), ("MAM", (2, 3, 4)), ("JJA", (5, 6, 7)), ("SON", (8, 9, 10))): line(f"{b} {q} north", g & np.isin(mo, m) & (la > 0))
for a in range(-180, 180, 40): line(f">35 N lon {a}..{a+40}", (la > 35) & (lo >= a) & (lo < a + 40))
st = R["st"]; u_, ix = np.unique(st, return_inverse=True); n = np.bincount(ix)
for k, j in J[:6]:
    z = np.clip(R["z"][:, j], -8, 8); m = np.bincount(ix, z) / n; v = np.sqrt(np.bincount(ix, z**2) / n - m**2); o = n > 60; print(k, "station sizes 10/25/50/75/90 %:", np.quantile(v[o], [.1, .25, .5, .75, .9]).round(2), "stations", o.sum(), "| sd of station means", m[o].std().round(2))
sd = R["sd"][:, J[4][1]]; q = np.quantile(sd, np.linspace(0, 1, 9)); print("v 24 by predicted spread:", [f"{sd[(sd>=a)&(sd<=b)].mean():.1f}:{np.std(R['z'][(sd>=a)&(sd<=b)][:, J[4][1]]):.2f}" for a, b in zip(q[:-1], q[1:])])
