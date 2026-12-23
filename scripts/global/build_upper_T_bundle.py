"""V3 upper temperature bundle (0q5): fit-year (<= 2021) Aura MLS v5 T climatology 34-80 km for tempest_arknet/api.py.

Input: the E12e climatology (<tag>_clim.npz: month x 5 deg band x 2 km mean T, thin cells filled in latitude).
api.py blends it with the NRLMSIS 2.1 shape (weight MSIS_CLIM_BLEND_W on the climatology, picked in E12e / E12f against
MLS and NDACC lidar); MLS is cold vs lidar above 50 km, which is why it is a blend and not a replacement.
Writes <out>/upper_T.npz (refuses to overwrite).

Run: python -I scripts/global/build_upper_T_bundle.py --clim data/kit/v3/e12/e12e_mls_v3_clim.npz --out models/global/upper_T_v1
     python -I scripts/global/build_upper_T_bundle.py --test
"""
import argparse
import os
import sys

import numpy as np


def build(clim):
    z = np.load(clim, allow_pickle=False)
    if int(z["fit_years"][1]) > 2021:
        raise ValueError("climatology must use fit years <= 2021 only")
    T = z["T"].astype(np.float32)
    if T.ndim != 3 or T.shape[0] != 12 or not np.isfinite(T).all() or not (120 < T.min() and T.max() < 360):
        raise ValueError("climatology has gaps or out-of-range values")
    lat_e = z["lat_edges"].astype(float)
    return dict(z_m=z["z_m"].astype(float), lat_c=0.5 * (lat_e[1:] + lat_e[:-1]), T=T,
                fit_years=z["fit_years"], source=np.array("e12e Aura MLS v5 T, fit years, month x 5 deg x 2 km"))


def selftest():
    import tempfile
    d = tempfile.mkdtemp()
    p = os.path.join(d, "c.npz")
    lat_e = np.arange(-90.0, 90.1, 5.0)
    np.savez(p, z_m=np.arange(34e3, 80e3 + 1, 2e3), lat_edges=lat_e, T=np.full((12, 36, 24), 250.0), fit_years=np.array([2004, 2021]))
    b = build(p)
    assert b["T"].shape == (12, 36, 24) and np.isclose(b["lat_c"][0], -87.5)
    np.savez(p, z_m=np.arange(34e3, 80e3 + 1, 2e3), lat_edges=lat_e, T=np.full((12, 36, 24), 250.0), fit_years=np.array([2004, 2022]))
    try:
        build(p)
        raise AssertionError("DEV year accepted")
    except ValueError:
        pass
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clim", default="data/kit/v3/e12/e12e_mls_v3_clim.npz")
    ap.add_argument("--out", default="models/global/upper_T_v1")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        selftest()
        return
    f = os.path.join(a.out, "upper_T.npz")
    if os.path.exists(f):
        sys.exit(f"{f} exists; pick a new tag")
    b = build(a.clim)
    os.makedirs(a.out, exist_ok=True)
    np.savez_compressed(f, **b)
    print(f"wrote {f}: T {b['T'].shape}, {b['T'].min():.1f}-{b['T'].max():.1f} K")


if __name__ == "__main__":
    main()
