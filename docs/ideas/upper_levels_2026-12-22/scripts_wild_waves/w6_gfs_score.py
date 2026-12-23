"""T3 (idea 24), step 2: open GFS forecast to 80 km against the chain, both started from the SAME forecast. Truth: MLS, SABER, lidar T (2021).
chain = GFS forecast u, v, T at 16-18 km above ground -> strat_ext (strat_v2_fit2021) -> F1a net, 20 draws. gfs = GFS forecast T aloft.
Both get the same repair: one bias and one sd (chain: sd factor) per height, fitted on the satellite profiles of the OTHER dates only.
PASS RULE (before the first run): at 24 and 120 h: gfs CRPS at least 5 % below chain at 34-50 AND 50-65 km on MLS, same sign on all
satellite dates; and below chain on lidar 34-65 km with the 95 % interval (blocks of dates) below 0. 240 h is reported. KILL: no gain at 120 h."""
import sys, os, glob, re, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import strat_ext as SE
from tempest.output.strat_ext import EXT_M, StratExt
from tempest.output import upper_f1a as F
from scipy.special import erf
D = sys.argv[1]; EXT = StratExt("models/global/strat_v2_fit2021"); TAB = SE.qbo_table(); B = F.load(); Z = F.Z; G, Rd, M = 9.80665, 287.05, 20
LID = np.load("data/kit/ndacc_lidar_T.npz" if os.path.exists("data/kit/ndacc_lidar_T.npz") else "data/raw/ndacc_lidar_T.npz")
LS, LZ, LT = LID["prof_start"], LID["z_m"], LID["T_K"]; gp = lambda z: F.R_GEOPOT * z / (F.R_GEOPOT + z)
good = lambda T: np.where((T > 120) & (T < 360), T, np.nan)

def interp(z, x, gap):
    ok = np.isfinite(z) & np.isfinite(x)
    if ok.sum() < 4: return np.full(len(Z), np.nan)
    z, x = z[ok], x[ok]; o = np.argsort(z); z, x = z[o], x[o]
    j = np.clip(np.searchsorted(z, Z), 1, len(z) - 1)
    return np.where(z[j] - z[j - 1] <= gap, np.interp(Z, z, x, left=np.nan, right=np.nan), np.nan)

def truth(day, kind, idx):
    x = pd.Timestamp(day); k = f"{x.year}_{x.dayofyear:03d}"; o = []
    if (kind == 0).any():
        with np.load(f"data/raw/sat_d8/mls/{k}.npz") as f: mT, mP, mH = (f[a].astype(float) for a in ("T", "T_prec", "gph_m"))
    if (kind == 1).any():
        with np.load(f"data/raw/sat_d8/saber/{k}.npz") as f: sT, sZ = f["T"].astype(float), gp(f["z_km"].astype(float) * 1e3)
    for q, i in zip(kind, idx):
        if q == 0: o.append(interp(np.where(mH[i] > -900, mH[i], np.nan), np.where(mP[i] > 0, good(mT[i]), np.nan), 7000.))
        elif q == 1: o.append(interp(sZ, good(sT[i]), 5000.))
        else:
            e = LS[i + 1] if i + 1 < len(LS) else len(LZ); zg, T = gp(LZ[LS[i]:e].astype(float)), good(LT[LS[i]:e].astype(float))
            y = [T[(abs(zg - c) < 1000) & np.isfinite(T)] for c in Z]; o.append(np.array([v.mean() if len(v) >= 3 else np.nan for v in y]))
    return np.array(o)

def chain(g, vt):
    n = len(g["lat"]); el = np.maximum(g["orog"].astype(float), 0); r = lambda x: np.repeat(np.asarray(x), M, 0); t = pd.Timestamp(vt); E = r(el); top = {}
    ok = np.isfinite(g["gh"]) & np.isfinite(g["t"]) & np.isfinite(g["u"])
    for v, a in zip("Tuv", "tuv"): top[v] = r(np.array([np.interp(el[i] + np.array(SE.COND, float), g["gh"][i][ok[i]], g[a][i][ok[i]]) for i in range(n)]))
    s = SE.sample_ext(EXT, r(g["lat"]), r(g["lon"]), np.full(n * M, vt), E, top, TAB, seed=1)
    hz = np.r_[np.array(SE.COND, float), EXT_M]; X = np.zeros((n * M, 5, len(Z)), np.float32)
    for q, v in enumerate("Tuv"):
        full = np.concatenate([top[v], s[v]], 1); X[:, q, F.IN_K] = np.array([np.interp(Z[F.IN_K], hz + e, y) for e, y in zip(E, full)])
    lp18 = np.array([np.interp(18000., g["gh"][i][ok[i]], np.log(g["p"][ok[i]] * 100)) for i in range(n)]); Tm = X[:, 0, F.IN_K]
    X[:, 4, F.K34] = r(lp18) - (G / Rd * 1000. * (1 / Tm[:, 1:] + 1 / Tm[:, :-1])).sum(1)
    lo = (g["lon"] + 180) % 360 - 180
    X[:, 3, F.IN_K] = r(np.array([F.o3_column(B, a, b, t.month - 1, t.hour) for a, b in zip(g["lat"], lo)]))
    d = {"X": X, "lat": r(g["lat"]).astype(np.float32), "lon": r(lo).astype(np.float32), "month": np.full(n * M, t.month - 1), "doy": np.full(n * M, t.dayofyear - 1, np.float32), "hour": np.full(n * M, float(t.hour))}
    _, mu, sd = F.predict(B, d); al = np.concatenate([X[:, 0, F.IN_K], mu[:, 0] + sd[:, 0] * F.corr_eps(n * M, 7)], 1).reshape(n, M, -1)
    return al.mean(1), al.std(1, ddof=1), F._clim_cols(B["clim"], np.asarray(g["lat"], float), np.full(n, t.month - 1))[:, 0]

def crps(e, s):
    z = e / s; return s * (z * erf(z / 2 ** .5) + 2 * np.exp(-z * z / 2) / (2 * np.pi) ** .5 - np.pi ** -.5)

rec = []
for p in sorted(glob.glob(f"{D}/gfs_2021*_*.npz")):
    m = re.search(r"gfs_(\d{8})(\d\d)_(\d+)", p); day, hh, ld = m[1], m[2], int(m[3]); g = dict(np.load(p)); s = np.zeros(len(g["lat"]), bool)
    for q in range(3):
        i = np.flatnonzero(g["kind"] == q); s[i if len(i) <= 400 else np.random.default_rng(3).choice(i, 400, replace=False)] = True
    g = {k: (v if k == "p" else v[s]) for k, v in g.items()}
    cm, cs, cl = chain(g, np.datetime64(f"{day[:4]}-{day[4:6]}-{day[6:]}T{hh}:00"))
    rec.append(dict(day=day + hh, lead=ld, kind=g["kind"], lat=g["lat"], y=truth(day, g["kind"], g["idx"]), chain=cm, sd=cs, clim=cl,
                    gfs=np.array([interp(h.astype(float), t.astype(float), 9000.) for h, t in zip(g["gh"], g["t"])])))
    print(day, hh, ld, np.bincount(g["kind"], minlength=3), flush=True)
np.savez(f"{D}/w6_rec.npz", rec=np.array(rec, dtype=object))

BD = {"20-34": (19e3, 34.5e3), "34-50": (35e3, 50.5e3), "50-65": (51e3, 65e3), "65-76": (65.5e3, 77e3), "34-65": (35e3, 65e3)}; RG = np.random.default_rng(0)
np.seterr(all="ignore"); import warnings; warnings.simplefilter("ignore")
cat = lambda rs, f: np.concatenate([f(r)[r["kind"] < 2] for r in rs])
for ld in (24, 120, 240):
    rs = [r for r in rec if r["lead"] == ld]; sat = [r for r in rs if (r["kind"] < 2).any()]; out = []
    print(f"\n=== lead {ld} h; satellite dates {[r['day'] for r in sat]}")
    for r in rs:
        ot = [x for x in sat if x["day"][:8] != r["day"][:8]]; c = {}
        for k in ("clim", "chain", "gfs"):
            e = cat(ot, lambda x: x["y"] - x[k]); b = np.nanmean(e, 0)
            sd = r["sd"] * np.sqrt(np.nanmean(((e - b) / cat(ot, lambda x: x["sd"])) ** 2, 0)) if k == "chain" else np.nanstd(e, 0)
            c[k] = crps(r["y"] - r[k] - b, sd)
        c["raw chain"] = crps(r["y"] - r["chain"], r["sd"])
        # constant-sd chain: removes the chain's flow-dependent spread, so that chain and gfs differ in the mean only
        e = cat(ot, lambda x: x["y"] - x["chain"]); c["chain, one sd"] = crps(r["y"] - r["chain"] - np.nanmean(e, 0), np.nanstd(e, 0)); out.append(c)
    for q, qn in enumerate(("MLS", "SABER", "lidar")):
        for bn, (z0, z1) in BD.items():
            kz = (Z >= z0) & (Z <= z1); T = {k: [] for k in out[0]}
            for r, c in zip(rs, out):
                i = r["kind"] == q; ok = np.all([np.isfinite(c[k][i][:, kz]) for k in c], 0); w = np.cos(np.radians(r["lat"][i]))[:, None] if q < 2 else np.ones((i.sum(), 1))
                for k in c: T[k].append((np.where(ok, c[k][i][:, kz] * w, 0).sum(), (ok * w).sum()))
            T = {k: np.array(v) for k, v in T.items()}; use = T["chain"][:, 1] > 0; n = use.sum()
            if n < 2: continue
            T = {k: v[use] for k, v in T.items()}; rel = lambda k, i: 100 * (T[k][i, 0].sum() / T["chain"][i, 0].sum() - 1); al = np.arange(n)
            ci = np.percentile([rel("gfs", RG.integers(0, n, n)) for _ in range(1000)], [2.5, 97.5]); mean = lambda k: T[k][:, 0].sum() / T[k][:, 1].sum()
            print(f"{qn:5s} {bn} km {n:2d} dates: CRPS clim {mean('clim'):.2f} chain {mean('chain'):.2f} gfs {mean('gfs'):.2f} K | vs chain: gfs {rel('gfs', al):+.1f} % [{ci[0]:+.1f}, {ci[1]:+.1f}], better on {(T['gfs'][:, 0] < T['chain'][:, 0]).sum()}; raw chain {rel('raw chain', al):+.1f}, one-sd chain {rel('chain, one sd', al):+.1f}, clim {rel('clim', al):+.1f}")
