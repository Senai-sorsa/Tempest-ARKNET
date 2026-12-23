"""V3 0qr: export an F1a checkpoint + its k file + the D6 O3 climatology to the numpy api bundle (tempest/output/upper_f1a.py).

Parity check (must pass before writing): the numpy runtime equals f1a_train.predict (times k) on real columns from the 0qq
MLS cache, max abs diff < 1e-3 K in mu and sd. Never overwrites an existing bundle.

    PYTHONPATH=. python scripts/global/f1a_export_api.py --pt models/global/f1a/f1a_s23_e_lst.pt \
        --sd-scale data/kit/v3/f1a/f1a_s23_e_lst_sdk_2021.json --out models/global/f1a_api_v1
"""
import argparse
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("f1a_train", os.path.join(HERE, "f1a_train.py"))
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)


def build(pt, sd_scale, d6clim):
    import torch
    ck = torch.load(pt, weights_only=False)
    assert ck.get("year_feat", "none") == "none", "the api runtime has no year input"
    w = ck["state"]
    step = 3 if ck.get("dropout", 0.0) > 0 else 2
    n_lin = len([k for k in w if k.endswith("weight")])
    B = {"n_lin": np.int64(n_lin), "fm": ck["fm"].astype(np.float32), "fs": ck["fs"].astype(np.float32),
         "rs": ck["rs"].astype(np.float64), "clim": ck["clim"].astype(np.float64), "efold": np.array(T.EFOLD),
         "time_feat": np.array(ck.get("time_feat", "utc")), "k": np.asarray(json.load(open(sd_scale))["k"], np.float64),
         "source_pt": np.array(pt), "source_k": np.array(sd_scale)}
    assert B["k"].shape == (3, int(T.OUT_K.sum()))
    for i in range(n_lin):
        B[f"w{i}"] = w[f"{step * i}.weight"].numpy().astype(np.float32)
        B[f"b{i}"] = w[f"{step * i}.bias"].numpy().astype(np.float32)
    with np.load(d6clim) as z:
        assert int(z["fit_last"]) <= 2021
        vi = list(z["vars"]).index("O3")
        assert list(z["hours"]) == [0, 12] and np.allclose(z["z"], T.Z)
        B["o3"] = z["mean"][:, :, vi][:, :, T.IN_K].astype(np.float32)          # (12, 2, 9, N)
        B["o3_lat"], B["o3_lon"] = z["lat"].astype(np.float64), z["lon"].astype(np.float64)
    return B


def parity(B, pt, cache, n=3000):
    from tempest.output import upper_f1a as U
    with np.load(cache) as z:
        c = {k: z[k][:n] for k in ("X", "lat", "lon", "month", "doy", "hour")}
    _, mu_t, sd_t = T.predict(pt, c)
    rx, mu_n, sd_n = U.predict(B, c)
    dm, ds = float(np.abs(mu_n - mu_t).max()), float(np.abs(sd_n - sd_t * B["k"][None]).max())
    print(f"parity on {len(c['X'])} cached columns: max |dmu| {dm:.2e}, max |dsd| {ds:.2e}", flush=True)
    assert dm < 1e-3 and ds < 1e-3, (dm, ds)
    return dm, ds


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pt", required=True)
    ap.add_argument("--sd-scale", required=True)
    ap.add_argument("--d6clim", default="data/kit/v3/d6/merra2_clim.npz")
    ap.add_argument("--cache", default="data/kit/v3/f1a/shift_mls_cache_2223.npz")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    f = os.path.join(a.out, "f1a_api.npz")
    if os.path.exists(f):
        sys.exit(f"{f} exists: give a new --out")
    B = build(a.pt, a.sd_scale, a.d6clim)
    dm, ds = parity(B, a.pt, a.cache)
    os.makedirs(a.out, exist_ok=True)
    np.savez_compressed(f, **B)
    with open(os.path.join(a.out, "manifest.json"), "w") as fh:
        json.dump({"pt": a.pt, "sd_scale": a.sd_scale, "d6clim": a.d6clim, "recipe": "0qm d + time-feat lst + k",
                   "judges": "0ql lidar DEV PASS, 0qm MLS DEV tie with d, 0qq input-shift PASS",
                   "parity_max_abs": [dm, ds]}, fh, indent=1)
    print(f"wrote {f} ({os.path.getsize(f) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
