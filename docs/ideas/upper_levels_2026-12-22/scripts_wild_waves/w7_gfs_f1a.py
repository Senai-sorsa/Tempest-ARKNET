"""T3 repair (idea 24): use the GFS forecast only where it is good. w6 showed: GFS T beats the chain at 20-50 km and loses above 50 km on MLS.
Arms: chain (GFS 16-18 km -> strat_ext -> F1a); gfs (as is); gfs34 = GFS u, v, T at 18-34 km go straight into the F1a net, strat_ext is skipped;
blend = per height, climatology + a (gfs - clim) + b (gfs34 - clim), a and b fitted on the other dates.
Truth: MLS, SABER, lidar T (the site without coordinates in the file now gets them: w5 read a wrong place for it); ERA5 u, v, T (another model's
analysis, not an observation; placed in height from the GFS 24 h height at 100 hPa upward). Leave one date out for every bias, sd and weight; 2023: all of 2021.
PASS RULE (before the first run; one repair allowed): blend CRPS at least 5 % below chain at 24 AND 120 h on MLS at 34-50 AND 50-65 km, better on
every satellite date, and not worse than chain (point value) on SABER and lidar 34-65 km. Winds: at least 5 % below chain on ERA5 at 34-50 km.
KILL: 50-65 km not better than chain at 120 h -> keep the idea for 18-50 km only. 2023 = DEV, printed only. No file of 2024 or later is opened."""
import sys, os, glob, re, warnings, numpy as np, pandas as pd, eccodes as ec
warnings.simplefilter("ignore"); np.seterr(all="ignore")
W, D = sys.argv[1], sys.argv[1] + "/g7"; os.makedirs(D, exist_ok=True); HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(f"{HERE}/w6_gfs_score.py").read().split("rec = []")[0].split('"""', 2)[2].replace("D = sys.argv[1]; ", "")); M = 16
SITE = {"hohenpeissenberg": (47.80, 11.02)}; TAI = np.datetime64("1993-01-01T00:00:00", "s"); h_ = lambda k: np.timedelta64(k, "h")
def pts(vt):
    x = pd.Timestamp(vt); k = f"{x.year}_{x.dayofyear:03d}"; o = []; r = np.random.default_rng(3); cut = lambda i, n: i if len(i) <= n else np.sort(r.choice(i, n, replace=False))
    if os.path.exists(p := f"data/raw/sat_d8/mls/{k}.npz"):
        z = np.load(p); i = cut(np.flatnonzero((z["gph_status"] % 2 == 0) & (z["gph_quality"] > .7) & (z["status"] % 2 == 0) & (z["convergence"] < 1.03) & np.isfinite(z["lat"]) & (abs(TAI + np.nan_to_num(z["time_tai93"]).astype("timedelta64[s]") - vt) < h_(3))), 400); o.append((z["lat"][i], z["lon"][i], np.zeros(len(i), int), i))
    if os.path.exists(p := f"data/raw/sat_d8/saber/{k}.npz"):
        z = np.load(p); i = cut(np.flatnonzero((z["yyyyddd"] == x.year * 1000 + x.dayofyear) & np.isfinite(z["lat"]) & (abs(vt.astype("datetime64[D]").astype("datetime64[s]") + z["sec"].astype("timedelta64[s]") - vt) < h_(3))), 400); o.append((z["lat"][i], z["lon"][i], np.ones(len(i), int), i))
    e = np.append(LS[1:], len(LZ)); i = [q for q in np.flatnonzero(abs(LID["time"] - vt.astype("datetime64[m]")) < h_(9)) if LZ[LS[q]:e[q]].max() > 45e3]     # one site also holds short low profiles
    c = np.array([SITE.get(str(LID["site"][q]), (LID["lat"][q], LID["lon"][q])) for q in i]).reshape(-1, 2); o.append((c[:, 0], c[:, 1], np.full(len(i), 2), np.array(i, int)))
    if x.day in (1, 6, 11, 16, 21, 26, 31) and x.hour in (0, 12): j = r.choice(91 * 180, 500, replace=False, p=np.repeat(np.cos(np.radians(np.arange(90, -91, -2))) .clip(0), 180) / (np.cos(np.radians(np.arange(90, -91, -2))).clip(0).sum() * 180)); o.append((90. - 2 * (j // 180), 2. * (j % 180), np.full(500, 3), j))
    return [np.concatenate(q) for q in zip(*o)]
def grib(p, la, lo):
    A = {}; ij = None
    with open(p, "rb") as f:
        while (g := ec.codes_grib_new_from_file(f)) is not None:
            s, tl = ec.codes_get(g, "shortName"), ec.codes_get(g, "typeOfLevel")
            if (s in ("t", "u", "v", "gh") and tl in ("isobaricInhPa", "isobaricInPa")) or s == "orog":
                if ij is None: ni, nj, a0, o0, da = (ec.codes_get(g, q) for q in ("Ni", "Nj", "latitudeOfFirstGridPointInDegrees", "longitudeOfFirstGridPointInDegrees", "iDirectionIncrementInDegrees")); ij = np.clip(np.rint((a0 - la) / da), 0, nj - 1).astype(int) * ni + np.rint(((lo - o0) % 360) / da).astype(int) % ni
                A[(s, 0. if s == "orog" else ec.codes_get(g, "level") * (1. if tl == "isobaricInhPa" else .01))] = ec.codes_get_values(g)[ij].astype(np.float32)
            ec.codes_release(g)
    P = sorted({q for s, q in A if s == "t"}, reverse=True); nan = np.full(len(la), np.nan, np.float32)
    return dict(p=np.array(P), orog=A.get(("orog", 0.), nan * 0), **{s: np.stack([A.get((s, q), nan) for q in P], 1) for s in ("t", "u", "v", "gh")})
ZE = np.array([15.6, 17.1, 18.2, 20.2, 24.1, 27.5, 32.5, 35, 38.8, 43.3, 48.6, 53.5, 57.1, 61.2, 65.9, 68.4, 71.2, 74.1]); LE = np.array([62, 58, 55, 50, 42, 36, 29, 26, 22, 18, 14, 11, 9, 7, 5, 4, 3, 2]); PE = 1013.25 * np.exp(-ZE / 7)
def era(vt, j, g):
    x = pd.Timestamp(vt); A = {}
    with open(f"data/raw/era5_ml/{x.year}/{x.year}-{x.month:02d}.grib", "rb") as f:
        while (m := ec.codes_grib_new_from_file(f)) is not None:
            if ec.codes_get(m, "day") == x.day and ec.codes_get(m, "hour") == x.hour and ec.codes_get(m, "shortName") in ("t", "u", "v") and ec.codes_get(m, "level") in LE: A[(ec.codes_get(m, "shortName"), ec.codes_get(m, "level"))] = ec.codes_get_values(m)[j]
            ec.codes_release(m)
    T, u, v = (np.stack([A[(s, l)] for l in LE], 1) for s in "tuv"); lp = np.log(PE); ok = np.isfinite(g["gh"][0]); h0 = np.array([np.interp(-lp[0], -np.log(g["p"][ok]), q[ok]) for q in g["gh"]])
    H = np.concatenate([h0[:, None], h0[:, None] + np.cumsum(Rd / G * .5 * (T[:, 1:] + T[:, :-1]) * -np.diff(lp), 1)], 1); return np.stack([np.array([interp(a, b, 9000.) for a, b in zip(H, q)]) for q in (T, u, v)], 1)
def arms(g, vt):
    """-> dict arm -> (mean (n, 3, 30), sd (n, 3, 30) or None)"""
    n = len(g["lat"]); t = pd.Timestamp(vt); lo = (g["lon"] + 180) % 360 - 180; ok = np.isfinite(g["gh"]) & np.isfinite(g["t"]) & np.isfinite(g["u"]); r = lambda x: np.repeat(np.asarray(x), M, 0); el = np.maximum(g["orog"].astype(float), 0); E = r(el)
    raw = np.stack([np.array([interp(h.astype(float), q.astype(float), 9000.) for h, q in zip(g["gh"], g[a])]) for a in "tuv"], 1); o3 = np.array([F.o3_column(B, a, b, t.month - 1, t.hour) for a, b in zip(g["lat"], lo)]); lnp = lambda z: np.array([np.interp(z, h[o], np.log(g["p"][o] * 100)) for h, o in zip(g["gh"], ok)])
    dd = lambda X, k: {"X": X, "lat": np.repeat(g["lat"], k).astype(np.float32), "lon": np.repeat(lo, k).astype(np.float32), "month": np.full(n * k, t.month - 1), "doy": np.full(n * k, t.dayofyear - 1, np.float32), "hour": np.full(n * k, float(t.hour))}
    top = {v: r(np.array([np.interp(el[i] + np.array(SE.COND, float), g["gh"][i][ok[i]], g[a][i][ok[i]]) for i in range(n)])) for v, a in zip("Tuv", "tuv")}
    s = SE.sample_ext(EXT, r(g["lat"]), r(g["lon"]), np.full(n * M, vt), E, top, TAB, seed=1); hz = np.r_[np.array(SE.COND, float), EXT_M]; X = np.zeros((n * M, 5, 30), np.float32)
    for q, v in enumerate("Tuv"): X[:, q, F.IN_K] = np.array([np.interp(Z[F.IN_K], hz + e, y) for e, y in zip(E, np.concatenate([top[v], s[v]], 1))])
    Tm = X[:, 0, F.IN_K]; X[:, 4, F.K34] = r(lnp(18000.)) - (G / Rd * 1000. * (1 / Tm[:, 1:] + 1 / Tm[:, :-1])).sum(1); X[:, 3, F.IN_K] = r(o3); _, mu, sd = F.predict(B, dd(X, M))
    al = np.concatenate([X[:, :3, F.IN_K], mu + sd * np.stack([F.corr_eps(n * M, 7 + q) for q in range(3)], 1)], 2).reshape(n, M, 3, 30)
    X = np.zeros((n, 5, 30), np.float32); X[:, :3, F.IN_K] = raw[:, :, F.IN_K]; X[:, 3, F.IN_K] = o3; X[:, 4, F.K34] = lnp(34000.); _, mu, sd = F.predict(B, dd(X, 1))
    return dict(clim=(F._clim_cols(B["clim"], np.asarray(g["lat"], float), np.full(n, t.month - 1)), None), chain=(al.mean(1), al.std(1, ddof=1)), gfs=(raw, None), gfs34=(np.concatenate([raw[:, :, F.IN_K], mu], 2), np.concatenate([np.ones_like(raw[:, :, F.IN_K]), sd], 2)))
rec = []; NEED = {"n": 0}
for p in sorted(glob.glob("data/raw/dl_gfs_d28/gfs_2021*_valid2021*.grib2") + glob.glob("data/raw/dl_gfs_gram_d3/gfs_2023*_valid2023*.grib2"), key=lambda p: (re.search(r"valid(\d+)", p)[1], re.search(r"_f(\d+)", p)[1])):
    m = re.search(r"_f(\d+)_valid(\d{8})(\d\d)", p); ld, day, hh = int(m[1]), m[2], m[3]; assert day[:4] in ("2021", "2023"); vt = np.datetime64(f"{day[:4]}-{day[4:6]}-{day[6:]}T{hh}:00:00", "s"); c = f"{D}/r_{day}{hh}_{ld}.npz"
    if not os.path.exists(c):
        la, lo, kind, idx = pts(vt)
        if not len(la): continue
        g = grib(p, la, lo); g.update(lat=la.astype(float), lon=lo.astype(float)); y = np.full((len(la), 3, 30), np.nan); s = kind < 3; ty = f"{D}/era_{day}{hh}.npy"
        if s.any(): y[s, 0] = truth(day, kind[s], idx[s])
        if (~s).any():
            if not os.path.exists(ty): assert ld == 24; np.save(ty, era(vt, idx[~s], {k: (v if k == "p" else v[~s]) for k, v in g.items()}))
            y[~s] = np.load(ty)
        a = arms(g, vt); np.savez(c, y=y, kind=kind, lat=la, **{f"m_{k}": v[0] for k, v in a.items()}, **{f"s_{k}": v[1] for k, v in a.items() if v[1] is not None}); print(day, hh, ld, np.bincount(kind, minlength=4), flush=True)
    rec.append(dict(np.load(c), day=day, lead=ld))
BD = {"20-34": (19e3, 34.5e3), "34-50": (35e3, 50.5e3), "50-65": (51e3, 65e3), "65-76": (65.5e3, 77e3), "34-65": (35e3, 65e3)}; RG = np.random.default_rng(0); AR = ["clim", "chain", "gfs", "gfs34", "blend"]
def grp(k): return k == 3
def fit(ot, k, v, era_):
    """bias, sd or sd factor, and the blend weights from the other dates; T: satellites (or ERA5 for the ERA5 score)"""
    c = lambda f: np.concatenate([f(x)[(x["kind"] == 3) if era_ else (x["kind"] < 2)] for x in ot]); y, cl = c(lambda x: x["y"][:, v]), c(lambda x: x["m_clim"][:, v])
    if k != "blend":
        e = y - c(lambda x: x[f"m_{k}"][:, v]); b = np.nanmean(e, 0); return (b, np.sqrt(np.nanmean(((e - b) / c(lambda x: x[f"s_{k}"][:, v])) ** 2, 0)), None) if k in ("chain", "gfs34") else (b, np.nanstd(e, 0), None)
    P = np.stack([c(lambda x: x[f"m_{a}"][:, v]) - cl for a in ("gfs", "gfs34")], -1); w = np.full((30, 3), np.nan); sd = np.full(30, np.nan)
    for z in range(30):
        o = np.isfinite(y[:, z]) & np.isfinite(P[:, z]).all(1)
        if o.sum() > 80:
            A = np.column_stack([np.ones(o.sum()), P[o, z]]); w[z] = np.linalg.solve(A.T @ A + np.diag([0, 1, 1]) * .02 * (A[:, 1:] ** 2).sum(0).mean(), A.T @ (y - cl)[o, z]); sd[z] = ((y - cl)[o, z] - A @ w[z]).std()
    return None, sd, w
for yr in ("2021", "2023"):
    for ld in (24, 120, 240):
        rs = [r for r in rec if r["lead"] == ld and r["day"][:4] == yr]; cal = [r for r in rec if r["lead"] == ld and r["day"][:4] == "2021"]; print(f"\n=== {yr}{' DEV (look only)' if yr == '2023' else ''} lead {ld} h")
        for kd, kn in ((0, "MLS"), (1, "SABER"), (2, "lidar"), (3, "ERA5")):
            for v, vn in enumerate("Tuv" if kd == 3 else "T"):
                acc = []
                for r in rs:
                    i = r["kind"] == kd
                    if not i.any(): continue
                    ot = [x for x in cal if x["day"] != r["day"] and ((x["kind"] == 3).any() if kd == 3 else (x["kind"] < 2).any())]; c = []
                    for k in AR:
                        b, s, w = fit(ot, k, v, kd == 3); cl = r["m_clim"][i, v]
                        if k == "blend": pr = cl + w[:, 0] + w[:, 1] * (r["m_gfs"][i, v] - cl) + w[:, 2] * (r["m_gfs34"][i, v] - cl)
                        else: pr = r[f"m_{k}"][i, v] + b; s = s * r[f"s_{k}"][i, v] if k in ("chain", "gfs34") else s
                        c.append(crps(r["y"][i, v] - pr, s))
                    c = np.array(c); o = np.isfinite(c).all(0); wt = np.cos(np.radians(r["lat"][i]))[:, None] if kd < 2 else 1.; acc.append((np.where(o, c * wt, 0).sum(1), (o * wt).sum(0)))
                for bn, (z0, z1) in BD.items():
                    kz = (Z >= z0) & (Z <= z1); a = [(x[:, kz].sum(1), n[kz].sum()) for x, n in acc]; a = [q for q in a if q[1] > 0]
                    if len(a) < 2: continue
                    A = np.array([q[0] for q in a]); N = np.array([q[1] for q in a]); n = len(A); ii = RG.integers(0, n, (1000, n)); o = []
                    for j in (0, 2, 3, 4): bs = np.percentile(100 * (A[ii, j].sum(1) / A[ii, 1].sum(1) - 1), [2.5, 97.5]); o.append(f"{AR[j]} {100*(A[:, j].sum()/A[:, 1].sum()-1):+.0f} [{bs[0]:+.0f},{bs[1]:+.0f}] {(A[:, j] < A[:, 1]).sum()}/{n}")
                    print(f"{kn:5s} {vn} {bn}: chain {A[:, 1].sum()/N.sum():.2f} | " + " | ".join(o))
