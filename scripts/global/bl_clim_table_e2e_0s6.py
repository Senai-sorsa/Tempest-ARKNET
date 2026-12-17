"""V3 0s6: end-to-end check of the opt-in gram_output BL_CLIM_TABLE path on the built table (data/kit/v3/bl/d22_clim_v1.npz).

(a) lookup parity: for --cases random (store point, DEV 2022-23 hour) pairs, gram_output.bl_clim_depth at the store
    point equals the "clim" reference of scripts/global/bl_depth_era5_check.py (median FIT 2012-2021 blh at the month and
    UTC hour, read straight from the point file). Rule: every case equal to 0.5 m (float32 table).
(b) skill on DEV truth: mean |log10(h / blh)| of the table vs the ERA5 blh at the DEV hour (expected near the 0r8 clim
    arm, ~0.18-0.19), and of the table + the oracle heat-flux anomaly (w 0.3) -> expected a little lower (0r8 PASS).
(c) api wiring: --mc cases through api.monte_carlo + gram_output with BL_CLIM_TABLE set: BoundaryLayerDepth_m equals
    max(table value, BL_H_MIN_M) and carries the flag. Rule: all equal.
Reads DEV 2022-23 only; no 2024+ data.

Run: python scripts/global/bl_clim_table_e2e_0s6.py --table data/kit/v3/bl/d22_clim_v1.npz --out data/kit/v3/bl/bl_clim_e2e_0s6.json
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bl_depth_era5_check import D22, DEV, clim_ref, log_err, boot  # noqa: E402
from build_d22_clim import SSHF_STEP  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--table", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cases", type=int, default=600)
    ap.add_argument("--mc", type=int, default=12)
    ap.add_argument("--seed", type=int, default=6)
    a = ap.parse_args()
    from tempest_arknet import gram_output as go
    vt = np.load(os.path.join(D22, "times.npz"))["valid_time"].astype("datetime64[h]")
    yr = vt.astype("datetime64[Y]").astype(int) + 1970
    dev = np.flatnonzero((yr >= DEV[0]) & (yr <= DEV[1]))
    files = sorted(f for f in os.listdir(D22) if f.startswith("p") and f.endswith(".npz"))
    rng = np.random.default_rng(a.seed)
    rows, mismatch = [], 0
    for c in range(a.cases):
        f = files[rng.integers(len(files))]; k = int(dev[rng.integers(dev.size)])
        with np.load(os.path.join(D22, f)) as d:
            blh = d["blh"].astype(np.float64); sshf = d["sshf"]; la, lo = float(d["store_lat"]), float(d["store_lon"])
        t = pd.Timestamp(vt[k].astype("datetime64[s]").astype(object), tz="UTC")
        ref = clim_ref(vt, blh, t)
        h, km = go.bl_clim_depth(la, lo, t, table=a.table)
        h_up = -sshf[: k + 1].astype(np.float64) * SSHF_STEP / 3600.0           # accumulate back while H > 0 (0r8 form)
        s, j = 0.0, k
        while j >= 0 and h_up[j] > 0 and k - j < 24:
            s += h_up[j] * 3600.0; j -= 1
        hf, _ = go.bl_clim_depth(la, lo, t, heat_j_m2=s, table=a.table)
        mismatch += int(abs(h - ref) > 0.5)
        rows.append(dict(f=f, t=str(t), ref=ref, table=h, km=km, heat=hf, truth=float(blh[k])))
    df = pd.DataFrame(rows)
    res = dict(cases=len(df), lookup_mismatch=mismatch, max_km=float(df.km.max()),
               err_table=boot(log_err(df.table.to_numpy(), df.truth.to_numpy())),
               err_heat=boot(log_err(df.heat.to_numpy(), df.truth.to_numpy())),
               d_heat_minus_table=boot(log_err(df.heat.to_numpy(), df.truth.to_numpy()) - log_err(df.table.to_numpy(), df.truth.to_numpy())))
    print(json.dumps(res), flush=True)
    from tempest_arknet import api
    go.BL_CLIM_TABLE = a.table
    api_bad = []
    for c in range(a.mc):
        r = df.iloc[c]
        with np.load(os.path.join(D22, r.f)) as d:
            la, lo = float(d["store_lat"]), float(d["store_lon"])
        site = api.LaunchSite(f"p{c}", la, lo, 10.0)
        mc = api.monte_carlo(site, r.t, tz="UTC", n=4, seed=0, top_m=6000.0, step_m=250)
        g = go.gram_output(mc)
        want = max(go.bl_clim_depth(la, lo, mc.time_utc)[0], go.BL_H_MIN_M)
        ok = g.BoundaryLayerDepth_m.iloc[0] == want and any(x.startswith("bl-depth-era5-fit-clim-table") for x in g.attrs["flags"])
        if not ok:
            api_bad.append(dict(c=c, got=float(g.BoundaryLayerDepth_m.iloc[0]), want=float(want)))
        print(c, "ok" if ok else "BAD", flush=True)
    res.update(api_cases=a.mc, api_bad=api_bad, verdict="PASS" if mismatch == 0 and not api_bad else "FAIL")
    print(json.dumps(res), flush=True)
    json.dump(res, open(a.out, "w"), indent=1)
    df.to_csv(a.out.replace(".json", "_cases.csv"), index=False)


if __name__ == "__main__":
    main()
