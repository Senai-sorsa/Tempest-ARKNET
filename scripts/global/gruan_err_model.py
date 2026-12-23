"""T8 (New_Plan): balloon measurement-error model from GRUAN GDP per-level uncertainties (data/gruan_heights, built by
tempest.ingest.gruan_to_heights). Pools the k=1 standard uncertainty as an RMS (sqrt of the mean variance) by sonde type
(RS41 / RS92), |lat| zone (tropics < 30, mid 30-60, polar >= 60, as rebuild_zone_score) and height.
GRUAN uncertainty is the instrument's own error only: it does not include representativeness (point vs model cell).

    python scripts/global/gruan_err_model.py [--out models/global/gruan_obs_err.npz]    # never overwrites; prints a band table
"""
import argparse
import glob
import os
import sys

import numpy as np

ROOT = os.getcwd(); sys.path.insert(0, ROOT)
from tempest.ingest.gruan_to_heights import load  # noqa: E402

VARS = ["u", "v", "T", "RH"]
ZONES = [("tropics", 0, 30), ("mid", 30, 60), ("polar", 60, 91)]
SONDES = ["RS41", "RS92"]
BANDS = [(0, 1000), (1000, 5000), (5000, 12000), (12000, 18001), (18001, 30001)]


def pool(var_sum, count):
    """-> RMS uncertainty (sqrt of the mean variance), NaN where count is 0."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(count > 0, np.sqrt(var_sum / np.maximum(count, 1)), np.nan)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="data/gruan_heights")
    ap.add_argument("--out", default="models/global/gruan_obs_err.npz")
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    files = sorted(glob.glob(os.path.join(a.src, "RS*_*.npz")))
    assert files, "no GRUAN npz"
    H = None
    S = C = None
    nfl = np.zeros((len(SONDES), len(ZONES)), int)
    sites = {s: set() for s in SONDES}
    for f in files:
        d = load(f)
        if H is None:
            H = d["heights"]
            S = np.zeros((len(SONDES), len(ZONES), len(VARS), len(H)))
            C = np.zeros_like(S)
        s = SONDES.index(os.path.basename(f)[:4])
        sites[SONDES[s]].add(os.path.basename(f)[9:-4])
        alat = np.abs(d["lat"])
        for z, (_, lo, hi) in enumerate(ZONES):
            m = (alat >= lo) & (alat < hi)
            nfl[s, z] += m.sum()
            for k, v in enumerate(VARS):
                x = d[v + "_unc"][m].astype(np.float64)
                ok = np.isfinite(x)
                S[s, z, k] += np.where(ok, x * x, 0).sum(0)
                C[s, z, k] += ok.sum(0)
    rms = pool(S, C)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    np.savez(a.out, rms=rms.astype(np.float32), count=C.astype(np.int32), flights=nfl, heights=H, sondes=np.array(SONDES),
             zones=np.array([z[0] for z in ZONES]), vars=np.array(VARS))
    print(f"wrote {a.out}: rms (sonde, zone, var, height) k=1; flights per sonde x zone:")
    for s, sn in enumerate(SONDES):
        print(f"  {sn}: {dict(zip([z[0] for z in ZONES], nfl[s].tolist()))}  sites {len(sites[sn])}")
    print("RMS standard uncertainty by height band (m/s, m/s, K, %RH):")
    for s, sn in enumerate(SONDES):
        for z, (zn, _, _) in enumerate(ZONES):
            if nfl[s, z] == 0:
                continue
            cells = []
            for k, v in enumerate(VARS):
                b = [pool(S[s, z, k][(H >= lo) & (H < hi)].sum(), C[s, z, k][(H >= lo) & (H < hi)].sum()) for lo, hi in BANDS]
                cells.append(f"{v} " + "/".join(f"{x:.2f}" for x in b))
            print(f"  {sn} {zn:7s} n={nfl[s, z]:5d}  " + "  ".join(cells))
    print("bands: " + ", ".join(f"{lo // 1000}-{hi // 1000} km" for lo, hi in BANDS))


if __name__ == "__main__":
    assert np.allclose(pool(np.array([8.0, 0.0]), np.array([2, 0]))[0], 2.0) and np.isnan(pool(np.array([8.0, 0.0]), np.array([2, 0]))[1])
    main()
