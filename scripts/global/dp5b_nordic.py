"""DP5b: why does Tempest lose to station clim at u 1-2 km at the Nordic Cloudnet sites (0g4: Uto 1.17, Hyytiala 1.12, Sodankyla 1.12)?
Read-only diagnostic on the DP5 interim files (cn_cases.csv, cn_truth.npz, cn_clim.npz, cn_<model>.npz; DEV 2022-23 only).
Rule (set before the run): a model fault if, pooled over the 3 Nordic sites, Tempest's mean u error at 1-2 km has |bias| > 0.5 m/s
with a day-block CI excluding 0, OR Tempest spread/skill < 0.8; otherwise a sampling / reference artefact, rechecked in the full rerun.
v2 rule (set after v1 showed clim shares the bias): Tempest's own fault only if the Tempest-minus-clim ensemble-mean u difference at
1-2 km, pooled Nordic, is > 0.5 m/s with a day-block CI excluding 0 (a bias shared with clim points at the truth sample).
usage: dp5b_nordic.py [model=cn_ra78h_tz1k]"""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG
K = os.path.join(ROOT, "data", "kit", "rebuild") + os.sep
NORDIC = ("uto", "hyytiala", "sodankyla")


def stats(X, y, rng, days):
    """per-pair mean error, ensemble var, sq error of the mean; returns bias, its day-block CI, spread/skill"""
    mu = np.nanmean(X, 1); e = mu - y; var = np.nanvar(X, 1, ddof=1); ok = np.isfinite(e) & np.isfinite(var)
    e, var, d = e[ok], var[ok], days[ok]
    if not len(e): return np.nan, (np.nan, np.nan), np.nan, 0
    ud = np.unique(d); idx = [np.flatnonzero(d == u) for u in ud]
    bt = [e[np.concatenate([idx[j] for j in rng.integers(0, len(ud), len(ud))])].mean() for _ in range(1000)]
    return e.mean(), np.percentile(bt, [2.5, 97.5]), np.sqrt(var.mean()) / np.sqrt((e ** 2).mean()), ok.sum()


def selfcheck():
    rng = np.random.default_rng(0); n = 4000
    mu = rng.normal(size=n); X = mu[:, None] + 1.0 + rng.normal(size=(n, 50)); y = mu + rng.normal(size=n)   # bias +1, spread 1, rmse sqrt(2)
    b, ci, ss, _ = stats(X, y, rng, np.arange(n) // 2)
    assert abs(b - 1) < 0.1 and ci[0] > 0.8 and 0.6 < ss < 0.8, (b, ci, ss)   # rmse includes the bias: sqrt(1/2) ~ 0.71
    print("selfcheck ok")


def main():
    selfcheck()
    mod = sys.argv[1] if len(sys.argv) > 1 else "cn_ra78h_tz1k"
    c = pd.read_csv(K + "cn_cases.csv", keep_default_na=False); assert c.time_utc.str[:4].isin(["2022", "2023"]).all()
    z, m, cl = (np.load(K + f) for f in ("cn_truth.npz", mod + ".npz", "cn_clim.npz"))
    assert list(z["case"]) == list(m["case"]) == list(cl["case"]) == c.case.tolist()
    H = EG.heights(); hk = (H >= 1001) & (H <= 2000)   # same 1-2 km band as dp5 BANDS (m)
    rng = np.random.default_rng(1)
    for v in ("u", "v"):
        for name, sel in [*((s, c.site.to_numpy() == s) for s in NORDIC), ("NORDIC", c.site.isin(NORDIC).to_numpy()),
                          ("other", (~c.site.isin(NORDIC) & (c.station != "")).to_numpy())]:
            y = z[v][sel][:, hk].astype(float).ravel()
            days = np.repeat(c.time_utc.str[:10].to_numpy()[sel], hk.sum())
            Xm = m[v][sel][:, :, hk].astype(float).transpose(0, 2, 1).reshape(-1, m[v].shape[1])
            Xc = cl[v][sel][:, :, hk].astype(float).transpose(0, 2, 1).reshape(-1, cl[v].shape[1])
            okc = np.isfinite(Xc).any(1); bm, cim, ssm, n = stats(Xm[okc], y[okc], rng, days[okc]); bc, cic, ssc, _ = stats(Xc[okc], y[okc], rng, days[okc])
            bd, cid, _, _ = stats(Xm[okc], np.nanmean(Xc[okc], 1), rng, days[okc])   # v2: Tempest mean minus clim mean
            print(f"{v} 1-2 km {name:10s} n {n:5d}  Tempest bias {bm:+.2f} [{cim[0]:+.2f},{cim[1]:+.2f}] ss {ssm:.2f}  |  clim bias {bc:+.2f} [{cic[0]:+.2f},{cic[1]:+.2f}] ss {ssc:.2f}  |  T-minus-clim {bd:+.2f} [{cid[0]:+.2f},{cid[1]:+.2f}]", flush=True)


if __name__ == "__main__":
    main()
