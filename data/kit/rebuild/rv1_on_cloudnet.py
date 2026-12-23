"""0gj: out-of-region check of the held RV1 V3 mean shrink (k per band for u and v, fit on B5 <= 2021 exactly as in
rv1_vshrink.py) on independent boundary-layer truth: Cloudnet lidar 2022-23 (cn_*, 17 sites) and ARM Lamont lidar 2022-23
(arm_*). The clim mean is the case's own bank mean (cn_clim / arm_clim). Read-only.
Rule (set before the run): no u/v 0-1 / 1-2 km band worse with site- (or day-) block CI > 0 on either truth set, and u 0-1 km
point-better on Cloudnet (the band where V3 gains most on the sonde bench).
    PYTHONPATH=. python -u data/kit/rebuild/rv1_on_cloudnet.py"""
import os, sys
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd(), os.path.join(os.getcwd(), "scripts", "global"), os.path.join(os.getcwd(), "data", "kit", "rebuild")]
import rv1_vshrink as R, earthgram_global as EG
K = "data/kit/rebuild/"


def ks():
    cb = pd.read_csv(K + "b5_cases.csv"); assert (cb.year <= 2021).all()
    zb, tb, zc = np.load(K + "b5_ra78h_tz1k.npz"), np.load(K + "b5_truth.npz"), np.load(K + "b5_clim.npz")
    out = {}
    for v in "uv":
        X, y, cm = zb[v].astype(float), tb[v].astype(float), np.nanmean(zc[v].astype(float), 1)
        ok = np.isfinite(cm).all(1)
        out[v] = {b: R.fit_k(X, cm, y, R.band_mask(b), ok) for b in ("0-1", "1-5")}
    return out


def judge(pre, model, k, rng):
    H = EG.heights()
    c = pd.read_csv(K + f"{pre}_cases.csv", keep_default_na=False)
    z, m, cl = np.load(K + f"{pre}_truth.npz"), np.load(K + f"{model}.npz"), np.load(K + f"{pre}_clim.npz")
    assert list(m["case"]) == list(z["case"]) == list(cl["case"]) == c.case.tolist()
    assert c.time_utc.str[:4].astype(int).between(2022, 2023).all()
    blk = c.site.to_numpy() if c.site.nunique() > 1 else c.time_utc.str[:10].to_numpy()
    us = np.unique(blk); bad = 0
    if "dropbad" in sys.argv[1:]:   # variant: leave out the mobile HALO lidar with a heading offset (leipzig ~180 deg, eriswil ~85 deg; dig 0gn); dropsod: also sodankyla (speeds ~0.1x kenttarova above 300 m)
        us = us[~np.isin(us, ["leipzig", "eriswil"] + (["sodankyla"] if "dropsod" in sys.argv[1:] else []))]
    for v in "uv":
        X, y = m[v].astype(float), z[v].astype(float)
        y[~(np.abs(y) < 150)] = np.nan   # 2 Warsaw cases carry undecoded fill (see dp5 WMAX)
        cm = np.nanmean(cl[v].astype(float), 1)
        kv = np.where(H < 1000, k[v]["0-1"], k[v]["1-5"])
        okc = np.isfinite(cm)
        Xs = np.where(okc[:, None, :], R.shrink(X, np.where(okc, cm, 0), kv[None, :]), X)
        for b, (lo, hi) in {"0-1": (0, 1000), "1-2": (1000, 2000)}.items():
            hk = (H >= lo) & (H < hi)
            c0, c1 = EG.crps(X[:, :, hk], y[:, hk]), EG.crps(Xs[:, :, hk], y[:, hk])
            ok = np.isfinite(c0) & np.isfinite(c1)
            s0 = np.array([np.where(ok, c0, 0)[blk == s].sum() for s in us]); s1 = np.array([np.where(ok, c1, 0)[blk == s].sum() for s in us])
            bt = [100 * (s1[j].sum() / s0[j].sum() - 1) for j in rng.integers(0, len(us), (2000, len(us)))]
            lo95, hi95 = np.percentile(bt, [2.5, 97.5]); d = 100 * (s1.sum() / s0.sum() - 1); bad += lo95 > 0
            print(f"  {pre} {v} {b} km: V3 vs raw {d:+.2f} % [{lo95:+.2f}, {hi95:+.2f}]  n={ok.sum()}  blocks {len(us)}", flush=True)
            yield pre, v, b, d, bad


if __name__ == "__main__":
    R.selfcheck()
    k = ks()
    if "half" in sys.argv[1:]:   # variant: V5-style half strength
        k = {v: {b: 1 - (1 - x) / 2 for b, x in d.items()} for v, d in k.items()}
    if "vonly" in sys.argv[1:]:   # variant: leave u raw
        k["u"] = {b: 1.0 for b in k["u"]}
    print("V3 k (B5 <= 2021):", {v: {b: float(x) for b, x in d.items()} for v, d in k.items()})
    rng = np.random.default_rng(0); res = []
    for pre, model in (("cn", "cn_ra78h_tz1k"), ("arm", "arm_ra78h_tz1k")):
        if os.path.exists(K + f"{model}.npz"):
            res += list(judge(pre, model, k, rng))
    bad = sum(r[4] > 0 for r in res if r[4]) and max(r[4] for r in res)
    u01 = [r[3] for r in res if r[0] == "cn" and r[1] == "u" and r[2] == "0-1"]
    print("RV1-on-truth", "PASS" if not bad and u01 and u01[0] < 0 else "FAIL", f"(bands worse: {bad})")
