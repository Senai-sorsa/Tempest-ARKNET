"""Ideas 2 and 1b on the real chain (net copy <= 2014 + F1a). Usage: l7_move_and_mls.py <cache dir>
Part A, moving the old state forward: L{a} = own + forecast map of the linear step operator (l5_lim, trained 1991-2003) from the state a days old; J{a} = same, operator also sees the chain's map of today;
 B{a} = arm of l3 (old state and old chain error, waves 1-2 with fitted damping and free phase shift); BL, BJ = B + operator forecast.
 RULE (before the run): fit <= 2014, judge 2015-21. The operator is worth having if BL or BJ is at least 1 point below B at 34-50 km on MLS and on SABER at 5 or 10 days.
Part B, an MLS temperature map 8-12 days old (zonal mean, waves 1, 2; 5 deg latitude; the level and 3 km above and below; maps as in w12), judged on SABER, another instrument:
 M10 = own + map; BM10 = B10 + map; M40 = control, map 37-43 days old.
 RULE: worth having if BM10 is at least 2 % below own at 50-65 km on SABER with the 95 % range below 0, and M40 above -1 %.
Part C: gain of B5 and B10 by zone and season; a cell is "harm" if its whole 95 % range is above 0."""
import os, glob
from lw import *
lim = {a: np.load(f"{W}/lim_{a}.npy", mmap_mode="r") for a in (5, 10, 20, 40)}
def blk(a, k): f = np.asarray(F(a)[:, :, min(k, 16)], "f4"); return sea(f[:, [0, 1, 2, 3, 4, 5, 12, 6, 7, 8, 9, 10, 11]])
def colsA(k):
    o = {"own": own(k)}
    for a in lim: o[f"B{a}"] = blk(a, k); o[f"L{a}"] = sea(np.asarray(lim[a][:, :1, k], "f4")); o[f"J{a}"] = sea(np.asarray(lim[a][:, 1:, k], "f4"))
    return o
A = {"own": ["own"]}
for a in lim: A.update({f"B{a}": ["own", f"B{a}"], f"L{a}": ["own", f"L{a}"], f"J{a}": ["own", f"J{a}"], f"BL{a}": ["own", f"B{a}", f"L{a}"], f"BJ{a}": ["own", f"B{a}", f"J{a}"]})
R, V = run(colsA, A); np.savez(W + "/R_l7.npz", **{a: R[a] for a in ("own", "B5", "B10", "B20", "B40")})
print("PART A")
for kd, kn in ((0, "MLS"), (1, "SABER")):
    for ln, ks in LAY.items():
        m = JUD & (kind == kd)
        for a in lim: print(f"{kn} {ln} age {a:2d} vs own: " + " | ".join(f"{q} {ratio(R[q+str(a)], R['own'], m, ks)}" for q in ("B", "L", "J", "BL", "BJ")), f"| BL vs B {ratio(R[f'BL{a}'], R[f'B{a}'], m, ks)} | BJ vs B {ratio(R[f'BJ{a}'], R[f'B{a}'], m, ks)}", flush=True)
print("PART C  B5 / B10 vs own, MLS and SABER together, 2015-21")
hem = np.where(lat >= 0, 0, 6); win = np.isin((mon % 12 + hem) % 12, (10, 11, 0, 1, 2))
for zn, zm in (("tropics |lat|<20", abs(lat) < 20), ("20-50 winter half", (abs(lat) >= 20) & (abs(lat) < 50) & win), ("20-50 summer half", (abs(lat) >= 20) & (abs(lat) < 50) & ~win), (">50 winter half", (abs(lat) >= 50) & win), (">50 summer half", (abs(lat) >= 50) & ~win), ("north", lat >= 20), ("south", lat <= -20)):
    for ln, ks in LAY.items(): m = JUD & zm; print(f"{zn:18s} {ln} own {np.nanmean(R['own'][m][:, ks].astype('f4')):.2f} K | B5 {ratio(R['B5'], R['own'], m, ks)} cov90 {cov(V['B5'], m, ks):.3f} | B10 {ratio(R['B10'], R['own'], m, ks)} | B40 {ratio(R['B40'], R['own'], m, ks)}")
print("by level, B5 B10 B20, both instruments:")
for k in range(30): ks = Z == Z[k]; print(Z[k], *[ratio(R[a], R["own"], JUD, ks) for a in ("B5", "B10", "B20")], sep="  ")
sys.stdout.flush(); R = V = None
# ---- part B: MLS maps
LP = 7 * np.log(1013.25); G = np.arange(17, 78, 3.); LB = np.arange(-80, 81, 5.); nL = len(LB); ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4))
fs = sorted(f for f in glob.glob(ROOT + "/data/raw/sat_d8/mls/*.npz") if 2004 <= int(os.path.basename(f)[:4]) <= 2023); dm = np.array([(np.datetime64(f"{os.path.basename(f)[:4]}-01-01") + int(os.path.basename(f)[5:8]) - 1).astype("datetime64[D]").astype(int) for f in fs])
wv = lambda lo: np.column_stack([np.ones(len(lo))] + [f(k * np.radians(lo)) for k in (1, 2) for f in (np.cos, np.sin)]); M = np.full((len(fs), nL, 5, len(G)), np.nan)
for d, f in enumerate(fs):
    with np.load(f) as g:
        s = (g["status"] % 2 == 0) & (g["quality"] > .2) & (g["convergence"] < 1.03) & (abs(g["lat"]) <= 82.5); T = np.where((g["T_prec"][s] > 0) & (g["T"][s] > 120) & (g["T"][s] < 360), g["T"][s], np.nan); zp = LP - 7 * np.log(g["p_hpa"].astype(float)); la, lo = g["lat"][s], g["lon"][s]
    k = (zp > 12) & (zp < 84); y = np.array([np.interp(G, zp[k], r[k]) for r in T]).reshape(-1, len(G)); g_ = np.isfinite(y).all(1); y, la, lo = y[g_], la[g_], lo[g_]
    for q in range(nL):
        m = abs(la - LB[q]) <= 2.5
        if m.sum() >= 40: w = wv(lo[m]); M[d, q] = np.linalg.solve(w.T @ w + .5 * np.diag([0, 1, 1, 1, 1]), w.T @ y[m])
dd = dm.astype("M8[D]"); yd = dd.astype("M8[Y]").astype(int) + 1970; doy = (dd - dd.astype("M8[Y]").astype("M8[D]")).astype(int); h = np.column_stack([np.ones(len(dm))] + [f(2 * np.pi * k * doy / 365.25) for k in (1, 2, 3) for f in (np.sin, np.cos)])
for q in range(nL):
    m = (yd <= 2014) & np.isfinite(M[:, q]).all((1, 2)); M[:, q] -= (h @ np.linalg.lstsq(h[m], M[m, q].reshape(m.sum(), -1), rcond=None)[0]).reshape(len(dm), 5, len(G))
jb = np.clip(np.rint((lat + 80) / 5).astype(int), 0, nL - 1); w = wv(z["lon"].astype(float)); mp = {}
for a, (p0, p1) in {10: (8, 12), 40: (37, 43)}.items():
    ud, iv = np.unique(day, return_inverse=True); x = abs(ud[:, None] - dm[None] - (p0 + p1) / 2); p = x.argmin(1)[iv]; bad = (x.min(1) > (p1 - p0) / 2)[iv]; m = M[p, jb]; v = np.stack([m[:, 0], np.einsum("nc,nck->nk", w[:, 1:], m[:, 1:])], 1).astype("f4"); v[bad] = np.nan; mp[a] = v
print("PART B share of rows with a map 10 d old", np.isfinite(mp[10]).all((1, 2)).mean().round(2))
def colsB(k):
    q = np.clip(np.rint((Z[k] - 17) / 3).astype(int) + np.array([-1, 0, 1]), 0, len(G) - 1); return {"own": own(k), "B10": blk(10, k), "M10": sea(mp[10][:, :, q].reshape(n, 6)), "M40": sea(mp[40][:, :, q].reshape(n, 6))}
R, V = run(colsB, {"own": ["own"], "B10": ["own", "B10"], "M10": ["own", "M10"], "BM10": ["own", "B10", "M10"], "M40": ["own", "M40"]})
for nm, per in (("2015-21", JUD), ("2022-23 look", DEV)):
    for kd, kn in ((1, "SABER"), (0, "MLS (same instrument)")):
        for ln, ks in LAY.items(): m = per & (kind == kd); print(nm, kn, ln, "vs own |", " | ".join(f"{a} {ratio(R[a], R['own'], m, ks)}" for a in list(R)[1:]), f"| BM10 vs B10 {ratio(R['BM10'], R['B10'], m, ks)} | cov90 BM10 {cov(V['BM10'], m, ks):.3f}")
