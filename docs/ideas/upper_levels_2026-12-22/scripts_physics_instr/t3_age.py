"""Idea 14 + 17: is the high MSIS density at 78-90 km its AGE? MSIS 2.1 holds 1960s-80s rockets; the middle atmosphere has cooled and shrunk since.
Truth: SABER ln density 2002-2021 (|lat| < 52, seen all year), day files, 60 profiles a day. MSIS run with the real F10.7 found on disk, and with
the served constant (150, 150, 4). Rocket referee: falling-sphere T and ln p -> ln density at 70-88 km, 1969-88, against the same MSIS.
RULE (before the run): fit on 2002-2015 (a) a constant offset per height x |lat| band x season, (b) the same + slope per decade + F10.7 slope.
Test years 2016-2021: (b) must lower the per-profile absolute error at 78-88 km, day CI < 0. BREAKTHROUGH >= 5 %.
DEV 2022-23 is printed, look only. Repair: one (F10.7 slope only, no year slope)."""
from rk import *
import glob
from pymsis import msis
Z8 = np.array([70, 74, 78, 80, 82, 84, 86, 88.]); rng = np.random.default_rng(0)
FX = [p for p in glob.glob("data/raw/spacewx/*") + glob.glob("data/raw/indices*/*") if "SW-All" in p or "F107" in p]
print("index files", FX)
def f107():
    for p in FX:
        if p.endswith(".csv") and "SW-All" in p:
            import csv
            with open(p) as fh: return {x["DATE"]: float(x["F10.7_OBS"]) for x in csv.DictReader(fh) if x["DATE"] < "2024" and x["F10.7_OBS"]}
        o = {}
        with open(p) as fh:
            for l in fh:
                w = l.split()
                if l.startswith("#") or len(w) < 26 or int(w[0]) >= 2024: continue
                if float(w[25]) > 0: o["-".join(w[:3])] = float(w[25])
        if o: return o
F = f107()
def f81(t): return np.array([np.mean([F[k] for k in (str(d_ + np.timedelta64(int(i), "D")) for i in range(-40, 41, 5)) if k in F] or [np.nan]) for d_ in t.astype("M8[D]")])
def ms(t, lon, lat, f):
    out = []
    for i in range(0, len(t), 500):
        s = slice(i, i + 500); m = len(t[s]); kk = np.repeat(np.arange(m), len(Z8))
        a = np.asarray(msis.calculate(t[s].astype("M8[s]")[kk], lon[s][kk], lat[s][kk], np.tile(Z8, m), f[s][kk], f[s][kk], np.full((len(kk), 7), 4.0), version=2.1)); out.append(np.log(a[:, 0]).reshape(m, len(Z8)))
    return np.concatenate(out)
R_ = {k: [] for k in ("t", "lat", "lon", "lr")}
for p in sorted(glob.glob("data/raw/sat_d8/saber/20[0-2][0-9]_*.npz")):
    yy, dd = os.path.basename(p)[:-4].split("_"); assert int(yy) <= 2023
    with np.load(p, allow_pickle=False) as s:
        one = lambda a: a if a.ndim == 1 else a[:, 65]
        la, lo, sec = (one(s[c].astype(float)) for c in ("lat", "lon", "sec")); k = [int(np.argmin(abs(s["z_km"] - h))) for h in Z8]
        lp, T = s["lnp_hpa"].astype(float)[:, k], s["T"].astype(float)[:, k]
    sec = sec / 1000 if sec.max() > 1e5 else sec
    lr = lp + np.log(100) - np.log(287.05 * T); ok = np.flatnonzero((abs(la) < 52) & np.isfinite(lr).all(1) & np.isfinite(sec))
    if len(ok) < 60: continue
    i = rng.choice(ok, 60, replace=False)
    R_["t"].append(np.datetime64(yy + "-01-01", "s") + (int(dd) - 1) * np.timedelta64(86400, "s") + sec[i].astype("m8[s]")); R_["lat"].append(la[i]); R_["lon"].append(lo[i]); R_["lr"].append(lr[i])
R_ = {k: np.concatenate(v) for k, v in R_.items()}; t = R_["t"]; yr = t.astype("M8[Y]").astype(int) + 1970; mo = t.astype("M8[M]").astype(int) % 12; dy = t.astype("M8[D]").astype(int)
u, inv = np.unique(t.astype("M8[D]"), return_inverse=True); fa = f81(u)[inv]; g = np.isfinite(fa); print("rows", len(t), "with F10.7", g.sum())
A = ms(t, R_["lon"], R_["lat"], np.where(g, fa, 100.)); C = ms(t, R_["lon"], R_["lat"], np.full(len(t), 150.))
season = ((mo + np.where(R_["lat"] < 0, 6, 0)) % 12 + 1) % 12 // 3; cell = np.digitize(abs(R_["lat"]), [15, 35]) * 4 + season
dec = t.astype("M8[D]").astype(float) / 3652.5 - 4.0; fx = (np.nan_to_num(fa, nan=100.) - 100) / 100
for nm, M in (("MSIS real F10.7", A), ("MSIS served 150", C)):
    e = 100 * (M - R_["lr"]); print(f"\n{nm} minus SABER, % density 2002-21", dict(zip(Z8.astype(int).tolist(), e[yr <= 2021].mean(0).round(1).tolist())))
    X0 = np.eye(12)[cell]; fit, te, dv = (yr <= 2015) & g, (yr >= 2016) & (yr <= 2021) & g, (yr >= 2022) & g; pr = {}
    for a, X in (("offset", X0), ("offset+year+F10.7", np.c_[X0, dec, fx]), ("offset+F10.7", np.c_[X0, fx])):
        b = np.linalg.lstsq(X[fit], e[fit], rcond=None)[0]; pr[a] = e - X @ b
        if a != "offset": print("  ", a, "slopes (year %/decade), F10.7 %/100 units:", " / ".join(" ".join("%5.1f" % v for v in r) for r in b[12:]))
    q = Z8 >= 78
    for wn, w in (("2016-21", te), ("DEV 2022-23", dv)):
        if not w.any(): continue
        for a in pr:
            r = pr[a][w][:, q]; ref = pr["offset"][w][:, q]; print(f"   {wn} {a:18s} mean left", " ".join("%5.1f" % v for v in r.mean(0)), "| abs error vs offset only %.1f %% [%.1f, %.1f]" % boot_ratio(abs(r).mean(1), abs(ref).mean(1), dy[w]))
d = rockets(("T", "LNP")); k = [int(np.argmin(abs(d["z"] - h))) for h in Z8]; lr = d["LNP"][:, k] + np.log(100) - np.log(287.05 * d["T"][:, k]); o = np.isfinite(lr[:, 2])
with np.load(RK, allow_pickle=False) as r: tr = r["t"][o]
f_ = f81(tr); print("\nrockets 1969-88: n", o.sum(), "with F10.7", np.isfinite(f_).sum(), "T sensors", np.unique(d["tsen"][o], return_counts=True)); f_ = np.where(np.isfinite(f_), f_, 120.)
e = 100 * (ms(tr, d["lon"][o], d["lat"][o], f_) - lr[o]); low = abs(d["lat"][o]) < 52
for nm, w in (("|lat|<52", low), (">=52", ~low)): print("  MSIS minus rocket, % density", nm, " ".join("%d km %.1f+-%.1f (n %d)" % (h, np.nanmedian(e[w][:, i]), 1.25 * np.nanstd(e[w][:, i]) / max(1, np.isfinite(e[w][:, i]).sum()) ** .5, np.isfinite(e[w][:, i]).sum()) for i, h in enumerate(Z8)))
