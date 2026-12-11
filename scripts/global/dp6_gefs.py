"""DP6 / DP7 / DP8 (docs/plans/DATA_PHASE_PLAN.md): GEFS v12 reforecast control (D26) as a second model for Mode F.

rows : paired rows 2016-19, the same (start, lead, store points) from HRES (fc) and GEFS (fc_lag) against the ERA5 store
       (obs). Only records in both archives and at the store's hour. -> data/train/dp6_gefs_rows.npz (never overwritten)
train: one Mode F arm (tempest.forecast.modeF_global.train, v1 hyper-parameters) on 2016-17, validation 2018 (early stop);
       2019 is the untouched test year. Arms: A HRES only; B two-member summary; C delta (HRES + GEFS - HRES, BR13b form);
       G GEFS only (out-of-model check, DP8 premise).
judge: 2019 fair comparison of arms vs A: Gaussian CRPS per variable x lead band, % [95 % day-block bootstrap CI], and the
       spread / skill ratio (mean sd / RMSE of the mean).
damp : DP7, anomaly damping alpha(lead) = cov(fc anomaly, obs anomaly) / var(fc anomaly) per variable x height band, fitted
       2016-18, applied 2019 (MSE change), for HRES and GEFS raw forecasts; clim = 2016-18 obs mean per (lat zone, month, column).
Locks: 2016-19 only (GEFS archive ends 2019); nothing here reads 2022+.
  python -u scripts/global/dp6_gefs.py rows [--points 300]
  python -u scripts/global/dp6_gefs.py train --arm C ; ... judge ; ... damp ; ... router --arms A,G --ramps 8-14,5-14
"""
import argparse, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tempest.forecast import modeF_global as mg
from tempest.profiles.to_heights import HEIGHTS, PROFILE

GEFS = os.path.join(ROOT, "data", "raw", "gefs_rf_global", "c00")
ROWS = os.path.join(ROOT, "data", "train", "dp6_gefs_rows.npz")
OUTD = os.path.join(ROOT, "results", "MF_global")
NH = len(HEIGHTS)
LEADS = {"0-2 d": (0, 48), "2-5 d": (49, 120), "5-8 d": (121, 192), "8-10 d": (193, 240)}


def build_rows(points=300, seed=0):
    from tempest.geo import global_store as gs
    if os.path.exists(ROWS):
        sys.exit(f"{ROWS} exists: never overwritten")
    pts = gs.points(gs.STORE)
    rng, out, cache = np.random.default_rng(seed), [], {}
    for f in sorted(x for x in os.listdir(GEFS) if len(x) == 10 and x[:6].isdigit()):
        g, h = gs.hres(f[:6], GEFS), gs.hres(f[:6], gs.HRES)
        mgf, oro = mg.hres_month(g, pts)
        mhf, _ = mg.hres_month(h, pts)
        hk = {(s, l): k for k, (s, l) in enumerate(zip(np.asarray(h["start"], "datetime64[h]").tolist(), np.asarray(h["lead_h"]).tolist()))}
        for i, (s, l, vt) in enumerate(zip(np.asarray(g["start"], "datetime64[h]"), np.asarray(g["lead_h"]), np.asarray(g["valid"], "datetime64[h]"))):
            k = hk.get((s.tolist(), int(l)))
            if k is None:
                continue
            name = str(vt.astype("datetime64[M]"))
            if name not in cache:
                cache.clear()
                p = os.path.join(gs.STORE, f"{name}.npz")
                cache[name] = gs.month(name, gs.STORE, clip_rh=True) if os.path.exists(p) else None
            e = cache[name]
            if e is None:
                continue
            j = np.flatnonzero(np.asarray(e["valid_time"], "datetime64[h]") == vt)
            if not len(j):
                continue
            p = rng.choice(len(pts["lat"]), points, replace=False)
            cat = lambda d: np.concatenate([d[v][0] for v in PROFILE], -1)
            fg, _ = gs.profiles(mgf, pts, p, t=slice(i, i + 1), oro_m=oro[p])
            fh, _ = gs.profiles(mhf, pts, p, t=slice(k, k + 1), oro_m=oro[p])
            ob, _ = gs.profiles(e, pts, p, t=slice(j[0], j[0] + 1), oro_m=oro[p])
            out.append(dict(fc=cat(fh), fc_lag=cat(fg), obs=cat(ob), lead_h=np.full(points, l, np.int16), valid=np.full(points, vt),
                            lat=pts["lat"][p], lon=pts["lon"][p], oro=oro[p]))
        print(f"{f[:6]}: {sum(len(q['lat']) for q in out):,} rows", flush=True)
    r = {k: np.concatenate([q[k] for q in out]) for k in out[0]}
    ok = np.isfinite(r["fc"]).all(1) & np.isfinite(r["obs"]).all(1) & np.isfinite(r["fc_lag"]).all(1)
    r = {k: v[ok] for k, v in r.items()}
    r["has_lag"] = np.ones(ok.sum(), bool)
    r["year"] = r["valid"].astype("datetime64[Y]").astype(int) + 1970
    assert r["year"].max() <= 2019 and (r["fc"].shape == r["fc_lag"].shape == r["obs"].shape)
    np.savez(ROWS, **r)
    print(f"wrote {ROWS}: {ok.sum():,} rows (dropped {(~ok).sum():,} non-finite), years {np.unique(r['year'])}")


def load(arm):
    r = dict(np.load(ROWS))
    if arm == "G":
        r["fc"] = r["fc_lag"]
    return r


def arm_path(arm, tag=""):
    return os.path.join(OUTD, f"dp6_{arm}{tag}.pt")


def lagmode(arm):
    return {"A": False, "G": False, "B": True, "C": "delta"}[arm]


CLIM = None   # DP10, opt-in: clim_global table path (fit <= 2015) fed as the Mode F clim-prior input
LEAD_GATE = False   # DP10c, opt-in: T57c learned lead gate toward the clim prior (needs CLIM); False = the plain net
CLIM_DROP = ()      # DP10d, opt-in: clim column-name prefixes + min height, e.g. ("RH", 12000): those prior columns become constant (no information); () = all columns


def _drop_clim(tab, var, zmin):
    """DP10d: zero the scale and mean terms of the var columns at >= zmin m, so cg.predict gives a constant there (mu = 0, sd = 1)."""
    tab = dict(tab)
    vs = var.split(",")   # DP10e: several variables, e.g. "u,v,T,RH"
    c = [i for i, n in enumerate(tab["names"]) if str(n).split("_")[0] in vs and "_" in str(n) and float(str(n).split("_")[1]) >= zmin]
    assert c, f"clim drop: no {var} columns at >= {zmin} m"
    for k in ("mu", "logvar"):
        for part in ("m0_scale", "m0_mean", "scale", "mean"):
            tab[f"{k}_{part}"] = tab[f"{k}_{part}"].copy(); tab[f"{k}_{part}"][c] = 0.0
    return tab


def _clim():
    from tempest.geo import clim_global as cg
    if not CLIM:
        return None
    tab = cg.load(CLIM)
    return _drop_clim(tab, CLIM_DROP[0], float(CLIM_DROP[1])) if CLIM_DROP else tab


def train_arm(arm, epochs, seed, tag=""):
    mg.TRAIN, mg.VAL = (2016, 2017), (2018, 2018)   # 2019 stays untouched for the judge
    r = load(arm)
    mg.train(r, arm_path(arm, tag), width=1024, depth=3, epochs=epochs, cosine=True, dropout=0.1, wd=1e-4, seed=seed, lag=lagmode(arm), clim=_clim(), lead_gate=LEAD_GATE)


def preds(arm, r, tag=""):
    import torch
    ck = torch.load(arm_path(arm, tag), weights_only=False)
    if ck.get("clim") and not CLIM:
        raise ValueError("this arm was trained with the clim prior: pass --clim")
    X = mg.lag_inputs(r, ck.get("lag", False), _clim() if ck.get("clim") else None)
    mu, sd = mg.predict(ck, X)
    return r["fc"] + mu, sd


def judge(arms, tag="", nboot=1000, inflate=False):
    te = np.load(ROWS)["year"] == 2019
    base = {k: v[te] for k, v in np.load(ROWS).items()}
    y = base["obs"]
    day = base["valid"].astype("datetime64[D]").astype(np.int64)
    ud, inv = np.unique(day, return_inverse=True)
    rng = np.random.default_rng(0)
    B = rng.integers(0, len(ud), (nboot, len(ud)))
    res = {}
    for a in ["A"] + [a for a in arms if a != "A"]:
        r = dict(base)
        if a == "G":
            r["fc"] = r["fc_lag"]
        m, s = preds(a, r, tag)
        if inflate:   # DP6c opt-in: per-arm sd scale k = RMSE / mean sd per lead band x variable, fitted on 2018 (validation year)
            s = s * inflation(a, tag, base["lead_h"])
        res[a] = (mg.crps_gauss(m, s, y), m, s)
    print(("DP6c (per-arm 2018 sd scale) " if inflate else "") + f"DP6 judge 2019 (test), n = {te.sum():,} rows, {len(ud)} days; arms vs A: CRPS A, arm, % [95 % day-block CI]; spread/skill")
    for a in res:
        if a == "A":
            continue
        for L, (lo, hi) in LEADS.items():
            jl = (base["lead_h"] >= lo) & (base["lead_h"] <= hi)
            for vi, v in enumerate(PROFILE):
                cols = slice(vi * NH, (vi + 1) * NH)
                ca, cb = res["A"][0][jl, cols].mean(1), res[a][0][jl, cols].mean(1)
                sa, sb = np.bincount(inv[jl], ca, len(ud)), np.bincount(inv[jl], cb, len(ud))
                bs = 100 * (sb[B].sum(1) / sa[B].sum(1) - 1)
                ss = lambda q: q[2][jl, cols].mean() / np.sqrt(((q[1][jl, cols] - y[jl, cols]) ** 2).mean())
                print(f"  {a} {L:6s} {v:3s} {ca.mean():.3f} {cb.mean():.3f} {100*(cb.sum()/ca.sum()-1):+5.1f} % [{np.percentile(bs,2.5):+.1f}, {np.percentile(bs,97.5):+.1f}]  ss A {ss(res['A']):.2f} {a} {ss(res[a]):.2f}")


def inflation(arm, tag, lead_te):
    """DP6c: (rows of lead_te, columns) sd factors from the 2018 rows: RMSE of the mean / mean sd per lead band x variable."""
    z = np.load(ROWS)
    v = z["year"] == 2018
    r = {k: x[v] for k, x in z.items()}
    if arm == "G":
        r["fc"] = r["fc_lag"]
    m, s = preds(arm, r, tag)
    k = np.ones((len(lead_te), s.shape[1]), np.float32)
    for lo, hi in LEADS.values():
        j8, jt = (r["lead_h"] >= lo) & (r["lead_h"] <= hi), (lead_te >= lo) & (lead_te <= hi)
        for vi in range(len(PROFILE)):
            c = slice(vi * NH, (vi + 1) * NH)
            k[jt, c] = np.sqrt(((m[j8, c] - r["obs"][j8, c]) ** 2).mean()) / s[j8, c].mean()
    return k


def damp():
    z = np.load(ROWS)
    yr, lead, lat = z["year"], z["lead_h"], z["lat"]
    mon = (z["valid"].astype("datetime64[M]").astype(int) % 12)
    zone = np.digitize(lat, [-60, -30, 0, 30, 60])
    key = zone * 12 + mon
    tr, te = yr <= 2018, yr == 2019
    obs = z["obs"].astype(np.float64)
    cl = np.zeros((72, obs.shape[1]))
    for k in np.unique(key[tr]):
        cl[k] = obs[tr & (key == k)].mean(0)
    oa = obs - cl[key]
    bands = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}
    print("DP7 damping alpha (fit 2016-18) and 2019 MSE change %, HRES | GEFS")
    for name in ("fc", "fc_lag"):
        fa = z[name].astype(np.float64) - cl[key]
        for ld in (24, 72, 120, 168, 192, 216, 240):
            j = lead == ld
            row = []
            for vi, v in enumerate(PROFILE):
                for b, (lo, hi) in bands.items():
                    c = np.flatnonzero((HEIGHTS >= lo) & (HEIGHTS < hi)) + vi * NH
                    f1, o1 = fa[j & tr][:, c], oa[j & tr][:, c]
                    al = (f1 * o1).sum() / (f1 * f1).sum()
                    f2, o2 = fa[j & te][:, c], oa[j & te][:, c]
                    d = 100 * (((al * f2 - o2) ** 2).mean() / ((f2 - o2) ** 2).mean() - 1)
                    row.append(f"{v}{b} a{al:.2f} {d:+.0f}%")
            print(f"  {'HRES' if name == 'fc' else 'GEFS'} {ld:3d} h: " + " | ".join(row))


def _ea(m, s):
    """E|X| for X ~ N(m, s^2)."""
    from scipy.stats import norm
    return s * np.sqrt(2 / np.pi) * np.exp(-0.5 * (m / s) ** 2) + m * (2 * norm.cdf(m / s) - 1)


def crps_mix2(w, m1, s1, m2, s2, y):
    """Exact CRPS of (1-w) N(m1,s1^2) + w N(m2,s2^2) at y."""
    a = (1 - w) * _ea(m1 - y, s1) + w * _ea(m2 - y, s2)
    b = (1 - w) ** 2 * _ea(0, np.sqrt(2) * s1) + w ** 2 * _ea(0, np.sqrt(2) * s2) + 2 * w * (1 - w) * _ea(m1 - m2, np.sqrt(s1 ** 2 + s2 ** 2))
    return a - 0.5 * b


def router(arms, ramps, tag="", nboot=1000):
    """DP8: GX1 lead-ramp clim router (tempest.forecast.router.ramp) on the Mode F arm, 2019. Clim side = Gaussian with the
    2016-18 obs mean / sd per (lat zone, month, column). Rule (set before): no var x band cell worse (CI) at any lead band,
    u and T 0-1 km at 240 h better with CI < 0."""
    from tempest.forecast.router import ramp
    z = dict(np.load(ROWS))
    mon = z["valid"].astype("datetime64[M]").astype(int) % 12
    key = np.digitize(z["lat"], [-60, -30, 0, 30, 60]) * 12 + mon
    tr = z["year"] <= 2018
    obs = z["obs"].astype(np.float64)
    cm, cs = np.zeros((72, obs.shape[1])), np.ones((72, obs.shape[1]))
    for k in np.unique(key[tr]):
        cm[k], cs[k] = obs[tr & (key == k)].mean(0), obs[tr & (key == k)].std(0) + 1e-6
    te = z["year"] == 2019
    base = {k: v[te] for k, v in z.items()}
    y, kk = obs[te], key[te]
    day = base["valid"].astype("datetime64[D]").astype(np.int64)
    ud, inv = np.unique(day, return_inverse=True)
    B = np.random.default_rng(0).integers(0, len(ud), (nboot, len(ud)))
    bands = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}
    sets = dict(LEADS); sets["240 h"] = (240, 240)
    for a in arms:
        r = dict(base)
        if a == "G":
            r["fc"] = r["fc_lag"]
        m, s = preds(a, r, tag)
        c0 = mg.crps_gauss(m, s, y)
        for rp in ramps:
            lo_d, hi_d = rp
            w = ramp(base["lead_h"] / 24.0, lo_d, hi_d)[:, None]
            c1 = crps_mix2(w, m, s, cm[kk], cs[kk], y)
            print(f"DP8 arm {a} ramp r{lo_d:g}-{hi_d:g}: % CRPS router vs plain [95 % day-block CI]; * = CI excludes 0")
            worse = 0
            for L, (lo, hi) in sets.items():
                jl = (base["lead_h"] >= lo) & (base["lead_h"] <= hi)
                if not jl.any() or w[jl].max() == 0:
                    continue
                row = []
                for vi, v in enumerate(PROFILE):
                    for b, (zl, zh) in bands.items():
                        cols = np.flatnonzero((HEIGHTS >= zl) & (HEIGHTS < zh)) + vi * NH
                        sa = np.bincount(inv[jl], c0[jl][:, cols].mean(1), len(ud))
                        sb = np.bincount(inv[jl], c1[jl][:, cols].mean(1), len(ud))
                        bs = 100 * (sb[B].sum(1) / sa[B].sum(1) - 1)
                        q = np.percentile(bs, [2.5, 97.5])
                        worse += q[0] > 0
                        row.append(f"{v}{b} {100*(sb.sum()/sa.sum()-1):+.1f}{'*' if q[0] > 0 or q[1] < 0 else ''}")
                print(f"  {L:6s} " + "  ".join(row))
            print(f"  cells worse (CI > 0): {worse}")


def selfcheck():
    """judge maths: day-block bootstrap of a ratio equals the plain ratio in the mean; damping alpha recovers a known slope."""
    rng = np.random.default_rng(1)
    f = rng.normal(0, 1, 20000); o = 0.6 * f + rng.normal(0, 0.5, 20000)
    al = (f * o).sum() / (f * f).sum()
    assert abs(al - 0.6) < 0.02, al
    # mixture CRPS: w=0 equals the Gaussian; w=0.5 matches a Monte-Carlo fair CRPS
    y = rng.normal(0, 1, 50)
    assert np.allclose(crps_mix2(0.0, 0.3, 1.2, 2.0, 0.5, y), mg.crps_gauss(np.full(50, 0.3), np.full(50, 1.2), y), atol=1e-9)
    x = np.where(rng.random(200000) < 0.5, rng.normal(0.3, 1.2, 200000), rng.normal(2.0, 0.5, 200000))
    mc = np.abs(x - 0.7).mean() - 0.5 * np.abs(x - rng.permutation(x)).mean()
    assert abs(crps_mix2(0.5, 0.3, 1.2, 2.0, 0.5, 0.7) - mc) < 0.01, (crps_mix2(0.5, 0.3, 1.2, 2.0, 0.5, 0.7), mc)
    print(f"selfcheck ok (alpha {al:.3f} for 0.6)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["rows", "train", "judge", "damp", "router"])
    ap.add_argument("--points", type=int, default=300)
    ap.add_argument("--arm", default="A")
    ap.add_argument("--arms", default="B,C,G")
    ap.add_argument("--epochs", type=int, default=15)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--tag", default="")
    ap.add_argument("--ramps", default="8-14")
    ap.add_argument("--inflate", action="store_true", help="DP6c: judge after a per-arm 2018-fitted sd scale")
    ap.add_argument("--clim", help="DP10, opt-in: clim_global table (fit <= 2015) as the clim-prior input; trains / scores arms that use it")
    ap.add_argument("--lead-gate", action="store_true", help="DP10c, opt-in (train, needs --clim): T57c learned lead gate toward the clim prior")
    ap.add_argument("--clim-drop", help="DP10d, opt-in (with --clim, train and score alike): VAR:MIN_M, e.g. RH:12000 = those prior columns carry no information")
    a = ap.parse_args()
    CLIM = a.clim
    LEAD_GATE = a.lead_gate
    if a.clim_drop:
        CLIM_DROP = (a.clim_drop.split(":")[0], float(a.clim_drop.split(":")[1]))
    selfcheck()
    if a.cmd == "rows":
        build_rows(a.points)
    elif a.cmd == "train":
        train_arm(a.arm, a.epochs, a.seed, a.tag)
    elif a.cmd == "judge":
        judge(a.arms.split(","), a.tag, inflate=a.inflate)
    elif a.cmd == "router":
        router(a.arms.split(","), [tuple(float(x) for x in q.split("-")) for q in a.ramps.split(",")], a.tag)
    else:
        damp()
