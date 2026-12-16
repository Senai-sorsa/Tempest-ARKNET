"""DP4 (docs/plans/DATA_PHASE_PLAN.md): Lamont boundary-layer wind correction fitted on ARM lidar <= 2021, judged on lidar 2022-23.

Fit set: armfit_* (dp5_cloudnet_cases.py --armfit, 2016-21) with the model's members (rebuild_bench.py model --tag armfit).
Judge set: arm_* (DP3, 2022-23). Per variable (u, v) and height <= 2 km, members m -> a + b * mean + s * (m - mean):
  bias   : b = 1, s = 1, a = mean(y - mean)                       (mean shift)
  affine : OLS of y on the ensemble mean, b shrunk toward 1 by k (b = (b_ols * n + k) / (n + k)), s = 1
  affs   : affine + s = fitted rmse / mean member sd (spread / skill = 1 on the fit set)
  diurnal: affs fitted separately for 00 and 12 UTC
Read-only on the bench files; prints CRPS variant / raw per 0-1 / 1-2 km band with a day-block 95 % CI.
  python -u scripts/global/dp4_arm_map.py [--model ra78h_tz1k]
"""
import argparse, os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts", "global"))
import earthgram_global as EG
OUT = os.path.join(ROOT, "data", "kit", "rebuild")
BANDS = {"0-1": (90, 1000), "1-2": (1001, 2000)}


def load(pre, model):
    c = pd.read_csv(os.path.join(OUT, f"{pre}_cases.csv"), keep_default_na=False)
    z = np.load(os.path.join(OUT, f"{pre}_truth.npz")); assert list(z["case"]) == c.case.tolist()
    m = np.load(os.path.join(OUT, f"{pre}_{model}.npz")); assert list(m["case"]) == c.case.tolist()
    return c, {v: z[v].astype(float) for v in ("u", "v")}, {v: m[v].astype(float) for v in ("u", "v")}


def fit_col(e, sd, y, k, spread):
    """e ensemble mean, sd member sd, y truth (n,) -> (a, b, s)."""
    ok = np.isfinite(e) & np.isfinite(y)
    e, y, sd = e[ok], y[ok], sd[ok]
    n = len(y)
    if n < 20:
        return 0.0, 1.0, 1.0
    if k is None:                                          # bias only
        return float((y - e).mean()), 1.0, 1.0
    ec = e - e.mean()
    if not (ec * ec).sum() > 0:   # audit AUD-116: constant e, no slope to fit
        return float((y - e).mean()), 1.0, 1.0
    b = float((ec * (y - y.mean())).sum() / (ec * ec).sum())
    b = (b * n + k) / (n + k)
    a = float(y.mean() - b * e.mean())
    s = float(np.sqrt(((a + b * e - y) ** 2).mean()) / np.sqrt((sd ** 2).mean())) if spread and (sd ** 2).mean() > 0 else 1.0   # audit AUD-116
    return a, b, s


def apply(m, prm, cols):
    out = m.copy()
    e = np.nanmean(m, 1, keepdims=True)
    for j in cols:
        a, b, s = prm[j]
        out[:, :, j] = a + b * e[:, :, j] + s * (m[:, :, j] - e[:, :, j])
    return out


def fit(mf, yf, cols, k, spread):
    e, sd = np.nanmean(mf, 1), np.nanstd(mf, 1)
    return {j: fit_col(e[:, j], sd[:, j], yf[:, j], k, spread) for j in cols}


def judge(name, mt_new, mt_raw, yt, days, H, rng, nb=2000):
    ud, inv = np.unique(days, return_inverse=True)
    B = rng.integers(0, len(ud), (nb, len(ud)))
    out = []
    for b, (lo, hi) in BANDS.items():
        hk = np.flatnonzero((H >= lo) & (H <= hi))
        cn, cr = EG.crps(mt_new[:, :, hk], yt[:, hk]), EG.crps(mt_raw[:, :, hk], yt[:, hk])
        ok = np.isfinite(cn) & np.isfinite(cr)
        sn = np.bincount(inv, np.where(ok, cn, 0).sum(1), len(ud)); sr = np.bincount(inv, np.where(ok, cr, 0).sum(1), len(ud))
        bt = 100 * (sn[B].sum(1) / sr[B].sum(1) - 1)
        out.append(f"{b} {100 * (sn.sum() / sr.sum() - 1):+5.1f} % [{np.percentile(bt, 2.5):+.1f}, {np.percentile(bt, 97.5):+.1f}]")
    return "  ".join(out)


def selfcheck():
    rng = np.random.default_rng(3)
    e = rng.normal(0, 2, 5000); y = 0.5 + 0.7 * e + rng.normal(0, 1, 5000)
    a, b, s = fit_col(e, np.ones(5000), y, 0, True)
    assert abs(b - 0.7) < 0.03 and abs(a - 0.5) < 0.05 and abs(s - 1) < 0.05, (a, b, s)
    a2, b2, _ = fit_col(e, np.ones(5000), y, 5000, False)
    assert abs(b2 - 0.85) < 0.02                           # k = n pulls b halfway to 1
    print("selfcheck ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="ra78h_tz1k")
    a = ap.parse_args()
    selfcheck()
    H = EG.heights()
    cf, yf, mf = load("armfit", a.model)
    ct, yt, mt = load("arm", a.model)
    assert (cf.year <= 2021).all() and ct.year.isin((2022, 2023)).all()
    cols = np.flatnonzero(H <= 2000)
    days = ct.time_utc.str[:10].to_numpy()
    hf, ht = cf.time_utc.str[11:13].to_numpy(), ct.time_utc.str[11:13].to_numpy()
    print(f"DP4 fit {len(cf)} cases 2016-21, judge {len(ct)} cases 2022-23 ({len(set(days))} days); CRPS variant / raw - 1, 95 % day-block CI")
    for v in ("u", "v"):
        raw_fit = {j: (0, 1, 1) for j in cols}
        ef = np.nanmean(mf[v], 1)
        print(f"  {v}: fit-set raw bias 0-1 km {np.nanmean((ef - yf[v])[:, cols[H[cols] <= 1000]]):+.2f} m/s, judge-set {np.nanmean((np.nanmean(mt[v], 1) - yt[v])[:, cols[H[cols] <= 1000]]):+.2f}")
        arms = {"bias": fit(mf[v], yf[v], cols, None, False)}
        for k in (0, 100, 400):
            arms[f"affine k{k}"] = fit(mf[v], yf[v], cols, k, False)
            arms[f"affs k{k}"] = fit(mf[v], yf[v], cols, k, True)
        for name, prm in arms.items():
            rng = np.random.default_rng(0)
            print(f"  {v} {name:12s} {judge(name, apply(mt[v], prm, cols), mt[v], yt[v], days, H, rng)}  | b 0-1 km {np.mean([prm[j][1] for j in cols if H[j] <= 1000]):.2f} s {np.mean([prm[j][2] for j in cols if H[j] <= 1000]):.2f}")
        for k in (100,):
            new = mt[v].copy()
            for hh in ("00", "12"):
                prm = fit(mf[v][hf == hh], yf[v][hf == hh], cols, k, True)
                new[ht == hh] = apply(mt[v][ht == hh], prm, cols)
            print(f"  {v} diurnal k{k}  {judge('d', new, mt[v], yt[v], days, H, np.random.default_rng(0))}")
