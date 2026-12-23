"""V3 E12b-TIDI (0q2): 82.5-90 km wind climatologies from TIDI (D31) fit years vs DEV 2022-23 TIDI vectors.

Candidates for u, v at 82.5 / 85 / 87.5 / 90 km:
  zero        no wind (a held lower-atmosphere wind is not known here; zero is the no-information reference)
  clim_ml     fit-year (<= 2021) mean per month x 10 deg latitude
  clim_mlt    the same per 3 h local solar time (TIDI precesses through LST; the tides live here)
  clim_mlt_s  clim_mlt shrunk toward clim_ml by n / (n + N0) (N0 = 200 vectors)
Scores per level over DEV vectors: MAE, RMSE, and a noise-corrected RMSE  sqrt(max(mean(e^2) - mean(var), 0))
(TIDI single-vector variance is ~100-400 m2/s2, so raw scores carry a large floor common to every candidate).
2024+ is never read: files are picked by year from the file name before loading.

Run: python -I scripts/global/e12b_mlt_wind_tidi.py [--out data/kit/v3/e12/e12b_tidi_v1.json]
     python -I scripts/global/e12b_mlt_wind_tidi.py --test
"""
import argparse
import glob
import json
import os
import sys

import numpy as np

LEV = (82.5, 85.0, 87.5, 90.0)
FIT = (2002, 2021)
DEV = (2022, 2023)
LAT_EDGES = np.arange(-90.0, 90.0 + 0.1, 10.0)
NLAT = len(LAT_EDGES) - 1
NLST = 8
N0 = 200.0


def load(src, years):
    files = sorted(f for f in glob.glob(os.path.join(src, "*.npz"))
                   if years[0] <= int(os.path.basename(f)[:4]) <= years[1] and int(os.path.basename(f)[:4]) <= 2023)
    out = {k: [] for k in ("u", "v", "vu", "vv", "lat", "lst", "month")}
    for f in files:
        d = np.load(f, allow_pickle=False)
        if "z_km" not in d.files:                      # empty-day marker written by the puller
            continue
        z = d["z_km"].astype(float)
        k = [int(np.argmin(abs(z - L))) for L in LEV]
        if not np.allclose(z[k], LEV):
            raise ValueError(f"{f}: levels {z}")
        yr, ddd = (int(x) for x in os.path.basename(f)[:-4].split("_"))
        mon = int((np.datetime64(f"{yr}-01-01") + np.timedelta64(ddd - 1, "D")).astype("datetime64[M]").astype(int) % 12)
        n = len(d["lat"])
        out["u"].append(d["u"][:, k]); out["v"].append(d["v"][:, k])
        out["vu"].append(d["var_u"][:, k]); out["vv"].append(d["var_v"][:, k])
        out["lat"].append(d["lat"]); out["lst"].append(d["lst"]); out["month"].append(np.full(n, mon))
    if not out["lat"]:
        return {k: np.zeros((0, len(LEV)) if k in ("u", "v", "vu", "vv") else 0) for k in out}, len(files)
    return {k: np.concatenate(v).astype(np.float32 if k in ("u", "v", "vu", "vv") else float) if k != "month" else np.concatenate(v)
            for k, v in out.items()}, len(files)


def bins(lat, lst, month):
    j = np.clip(np.searchsorted(LAT_EDGES, lat, side="right") - 1, 0, NLAT - 1)
    h = np.clip((np.mod(lst, 24.0) / (24.0 / NLST)).astype(int), 0, NLST - 1)
    return month.astype(int), j, h


def fit(D):
    """-> mean tables: ml (12, NLAT, L), mlt (12, NLAT, NLST, L), counts; per component."""
    m, j, h = bins(D["lat"], D["lst"], D["month"])
    T = {}
    for c in ("u", "v"):
        x = D[c]
        ok = np.isfinite(x)
        s_ml = np.zeros((12, NLAT, len(LEV))); n_ml = np.zeros_like(s_ml)
        s_mlt = np.zeros((12, NLAT, NLST, len(LEV))); n_mlt = np.zeros_like(s_mlt)
        for L in range(len(LEV)):
            o = ok[:, L]
            np.add.at(s_ml[..., L], (m[o], j[o]), x[o, L]); np.add.at(n_ml[..., L], (m[o], j[o]), 1)
            np.add.at(s_mlt[..., L], (m[o], j[o], h[o]), x[o, L]); np.add.at(n_mlt[..., L], (m[o], j[o], h[o]), 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            ml = np.where(n_ml >= 30, s_ml / n_ml, np.nan)
            mlt = np.where(n_mlt >= 30, s_mlt / n_mlt, np.nan)
        T[c] = dict(ml=ml, mlt=mlt, n_mlt=n_mlt)
    return T


def predict(T, c, lat, lst, month):
    m, j, h = bins(lat, lst, month)
    ml = T[c]["ml"][m, j]
    mlt = T[c]["mlt"][m, j, h]
    n = T[c]["n_mlt"][m, j, h]
    mlt_f = np.where(np.isfinite(mlt), mlt, ml)
    w = n / (n + N0)
    shr = np.where(np.isfinite(mlt), w * mlt + (1 - w) * ml, ml)
    return {"zero": np.zeros_like(ml), "clim_ml": ml, "clim_mlt": mlt_f, "clim_mlt_s": shr}


def score(D, T):
    res = {}
    for c, vk in (("u", "vu"), ("v", "vv")):
        P = predict(T, c, D["lat"], D["lst"], D["month"])
        ok = np.isfinite(D[c]) & np.isfinite(P["clim_ml"])          # same vectors for every candidate
        res[c] = {}
        for nm, p in P.items():
            r = {}
            for L, z in enumerate(LEV):
                o = ok[:, L]
                e = p[o, L] - D[c][o, L]
                ms = float(np.mean(e ** 2))
                r[f"{z:g}"] = dict(n=int(o.sum()), mae=float(np.mean(np.abs(e))), rmse=ms ** 0.5,
                                   rmse_nc=max(ms - float(np.mean(D[vk][o, L])), 0.0) ** 0.5, bias=float(np.mean(e)))
            res[c][nm] = r
    return res


def selftest():
    rng = np.random.default_rng(1)
    n = 200_000
    lat = rng.uniform(-80, 80, n); lst = rng.uniform(0, 24, n); month = rng.integers(0, 12, n)
    tide = 20 * np.cos(2 * np.pi * (lst - 6) / 24)[:, None] * np.ones(len(LEV))
    base = (10 * np.sin(np.deg2rad(lat)) * np.cos(2 * np.pi * month / 12))[:, None]
    u = base + tide + rng.normal(0, 10, (n, len(LEV)))
    D = dict(u=u, v=u * 0 + rng.normal(0, 10, u.shape), vu=np.full(u.shape, 100.0), vv=np.full(u.shape, 100.0),
             lat=lat, lst=lst, month=month)
    T = fit(D)
    s = score(D, T)["u"]
    assert s["clim_mlt"]["85"]["rmse_nc"] < 4.0 < s["clim_ml"]["85"]["rmse_nc"] < s["zero"]["85"]["rmse_nc"], s
    m, j, h = bins(np.array([-90.0, 89.99, 5.0]), np.array([23.99, 0.0, 12.0]), np.array([0, 11, 5]))
    assert j.tolist() == [0, NLAT - 1, 9] and h.tolist() == [NLST - 1, 0, 4]
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="data/raw/tidi_d31")
    ap.add_argument("--out", default="data/kit/v3/e12/e12b_tidi_v1.json")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        selftest()
        return
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists; pick a new tag")
    F, nf = load(a.src, FIT)
    print(f"fit {FIT}: {nf} days, {len(F['lat'])} vectors", flush=True)
    T = fit(F)
    D, nd = load(a.src, DEV)
    print(f"dev {DEV}: {nd} days, {len(D['lat'])} vectors", flush=True)
    if nd == 0:
        sys.exit("no DEV days yet")
    res = score(D, T)
    for c in ("u", "v"):
        for nm, r in res[c].items():
            print(f"{c} {nm:10s} " + "  ".join(f"{z} km rmse_nc {v['rmse_nc']:.1f} mae {v['mae']:.1f} bias {v['bias']:+.1f} (n {v['n']})"
                                               for z, v in r.items()), flush=True)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(dict(fit_days=nf, dev_days=nd, levels=LEV, score=res), f, indent=1)
    np.savez_compressed(a.out.replace(".json", "_clim.npz"), lat_edges=LAT_EDGES, nlst=NLST, levels=np.array(LEV),
                        u_ml=T["u"]["ml"], u_mlt=T["u"]["mlt"], v_ml=T["v"]["ml"], v_mlt=T["v"]["mlt"],
                        n_mlt=T["u"]["n_mlt"], fit_years=np.array(FIT))
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
