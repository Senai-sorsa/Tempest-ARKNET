"""Part B: s1.127 (joins), s1.130 (smoke test at the two pilot sites), s1.131 (matching check), and the size of the shared-noise bug at n=100.
Usage: b2_joins_smoke.py <members.pkl> <s34_rows.npz>. Shipped api columns for 2021 dates; balloons and MLS/lidar of 2021 or earlier.
Rules, before the run:
 s1.127 step = |second difference| of ln rho and speed of sound; at a join the share of members above the observed 95 % point must be <= 10 % (5 % expected);
        18 km on 1 km steps against balloons at 18 km; 34 km on 2 km steps against balloons at 32 km (top of the balloons); 50 km on 2 km steps against lidar at 50 km (mid latitudes). Density monotonic.
 s1.130 no NaN, p falls, rho falls, T within 40 K of NRLMSIS (all members)
 s1.131 synthetic rows: match finds the right row, the first duplicate, and -1 for a missing hour or station
 noise  n=100, seed = seed: mean |corr| between a member's 18-20 km change of wind and its own wind below 15 km, against an extension seed that is unrelated; FAIL if the largest |corr| > 0.4 while the control stays below"""
import pickle, sys
sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd
from tempest_arknet import api
from tempest_weather import _core
P = pickle.load(open(sys.argv[1], "rb")); keys = [k for k in P if isinstance(k, tuple)]; RD, KA = 287.05, 1.4
def col(site, t, atm, z, seed=7): return api._site_columns(atm, site, t, z, seed, api.DEFAULT_EXTENSION, None, dict(quality=[]))[0]
print("== s1.131"); import v3_u2_strat_e2e as e2
d = dict(station=np.array(["A", "B"]), st=np.array([0, 0, 1, 1]), time=np.array(["2022-01-01T00", "2022-01-01T12", "2022-01-01T00", "2022-01-01T00"], "datetime64[h]"))
c = pd.DataFrame(dict(station=["A", "A", "B", "C", "A"], time_utc=["2022-01-01 12:40", "2022-01-02 00:00", "2022-01-01 00:59", "2022-01-01 00:00", "2022-01-01 00:00"])); r = e2.match(d, c); print("  match", r.tolist(), "PASS" if r.tolist() == [1, -1, 2, -1, 0] else "FAIL")
print("== s1.130")
z = np.arange(1500., 80001, 250.)
for nm, la, lo, el in (("spaceport", 32.99, -106.97, 1400.), ("midland", 31.94, -102.19, 875.)):
    for w in ("2021-01-15 18:00", "2021-07-15 18:00"):
        s = api.LaunchSite(nm, la, lo, el); t = pd.Timestamp(w, tz="UTC"); atm, _ = api._global_climate_set(s, t, 100, 7); q = col(s, t, atm, z)
        try: M = api._msis_columns(s, t, z); Tm = M["temp"] if isinstance(M, dict) else np.asarray(M[0])
        except Exception as e:
            from pymsis import msis; o = np.squeeze(msis.run(np.datetime64(t.tz_convert(None)), lo, la, z / 1000, 150, 150, [[4] * 7])); Tm = o[..., -1]
        dT = q["temp"] - np.ravel(Tm)[None]; a = dict(nan=not all(np.isfinite(q[k]).all() for k in ("temp", "u", "v", "p", "rho")), p_up=int((np.diff(q["p"], axis=1) >= 0).any(1).sum()), rho_up=int((np.diff(q["rho"], axis=1) >= 0)[:, z[1:] > 3000].any(1).sum()))
        bad = np.abs(dT) > 40; print("  ", nm, w, a, f"T - MSIS min {dT.min():+.0f} max {dT.max():+.0f} K, runs beyond 40 K: {bad.any(1).sum()}, heights {z[bad.any(0)].min() / 1000 if bad.any() else 0:.0f}-{z[bad.any(0)].max() / 1000 if bad.any() else 0:.0f} km; mean at 40/50/60/70 km", [round(float(dT[:, np.searchsorted(z, h)].mean()), 1) for h in (40000, 50000, 60000, 70000)])
print("== s1.127")
Z = np.load(sys.argv[2]); H = Z["heights"]; yr = Z["time"].astype("datetime64[Y]").astype(int) + 1970; mo = Z["time"].astype("datetime64[M]").astype(int) % 12 + 1; lat = Z["lat"].astype(float); T = Z["T"]; rng = np.random.default_rng(1)
def curv(x): return np.abs(x[:, 0] - 2 * x[:, 1] + x[:, 2])
def obs(T3, dz):       # T at three heights dz apart -> second difference of ln rho (hydrostatic) and of the speed of sound
    lp = np.concatenate([np.zeros((len(T3), 1)), -np.cumsum(9.72 / RD * dz * .5 * (1 / T3[:, 1:] + 1 / T3[:, :-1]), 1)], 1); return curv(lp - np.log(T3)), curv(np.sqrt(KA * RD * T3))
import glob; L = np.load(sorted(glob.glob("docs/ideas/upper_levels_2026-12-22/scripts_upper_34_80/cache2/lidar_2021.npz"))[0]); zl = np.arange(34, 91, 2); lm = np.abs(L["lat"]) > 25; TL = L["T"][lm][:, [int(np.flatnonzero(zl == h)[0]) for h in (48, 50, 52)]].astype(float); TL = TL[np.isfinite(TL).all(1)]; print("  lidar columns", len(TL))
for k in keys:
    s, t, atm, _ = P[k]
    if s.elev_m > 1000 or abs(s.lat) > 89: continue
    q = col(s, t, atm, np.arange(16000., 80001, 1000.)); g = np.arange(16, 81); o = []
    i = np.flatnonzero((Z["grp"] <= 2) & (yr >= 2000) & (yr <= 2021) & (np.abs(lat - s.lat) <= 10) & (np.abs((mo - t.month + 6) % 12 - 6) <= 1)); i = rng.permutation(i)[:6000]
    for h, dz, src in ((18, 1, (17, 18, 19)), (34, 2, (30, 32, 34)), (50, 2, None)):
        if src:
            X = np.stack([T[i, int(np.flatnonzero(H == a * 1000)[0])] for a in src], 1).astype(float); X = X[(X != -32768).all(1)] / 10
        else: X = TL
        if len(X) < 100: o.append(f"{h} km no reference"); continue
        jj = [int(np.flatnonzero(g == h + a)[0]) for a in (-dz, 0, dz)]; A = obs(X, dz * 1000.); C = curv(np.log(q["rho"][:, jj])), curv(np.sqrt(KA * RD * q["temp"][:, jj]))
        o.append(f"{h} km (ref n {len(X)}) " + " ".join(f"{n} {100 * (c_ > np.percentile(a_, 95)).mean():.0f} %{'' if (c_ > np.percentile(a_, 95)).mean() <= .10 else ' FAIL'}" for n, a_, c_ in zip(("rho", "sound"), A, C)))
    print("  ", *k, " | ".join(o), "| rho rises:", int((np.diff(q["rho"], axis=1) >= 0).any(1).sum()))
print("== shared noise at n=100 (climate product)")
for k in (("mid", "jan"), ("trop", "jan"), ("arct", "jan"), ("mid", "jul")):
    s, t, atm, _ = P[k]; lev = [int(np.argmin(abs(_core.HEIGHTS - h))) for h in range(1000, 15001, 1000)]; r = []
    for sd in (7, 10**6 + 7):
        e, _f = api._balloon_extension(s, t, atm, sd); R = np.concatenate([np.corrcoef(np.column_stack([(e[a][:, 1] - atm[a][:, -1])] + [atm[b][:, lev] for b in ("u", "v", "T")]).T)[0, 1:] for a in ("u", "v", "T")]); r.append(R)
    print("  ", *k, "corr of the 18-20 km change with 1-15 km u, v, T: same seed mean |r| %.2f max %.2f; unrelated seed %.2f max %.2f" % (np.abs(r[0]).mean(), np.abs(r[0]).max(), np.abs(r[1]).mean(), np.abs(r[1]).max()))
