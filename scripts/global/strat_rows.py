"""Above-18 km balloon rows: IGRA soundings (data/igra_heights) at 16-40 km, for the stratosphere extension.

    .venv/Scripts/python -W ignore scripts/global/strat_rows.py            # -> data/train/strat_rows.npz + coverage table

Keeps soundings that reach >= 20 km (T and u there), years 1991-2025 only (the files stop at 2025; re-checked here), and
drops every station within the locked holdout radius (tempest.geo.holdout). Values stay int16 x10 (lnp x2000) as in the store.
"""
import glob
import os

import numpy as np

from tempest.geo import holdout
from tempest.ingest.igra_to_heights import MISSING

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VARS = ("u", "v", "T", "lnp")


def main(out="data/train/strat_rows.npz", lo_km=16, hi_km=40):
    files = sorted(glob.glob(os.path.join(ROOT, "data", "igra_heights", "*.npz")))
    H = np.load(files[0])["heights"]
    k = np.flatnonzero((H >= lo_km * 1000) & (H <= hi_km * 1000))
    i20 = int(np.flatnonzero(H == 20000)[0])
    keep = {v: [] for v in VARS + ("time", "lat", "lon", "elev", "st")}
    names, dropped = [], []
    for f in files:
        d = np.load(f)
        lat, lon = float(np.median(d["lat"])), float(np.median(d["lon"]))
        if holdout.locked_mask(lat, lon):
            dropped.append(os.path.basename(f)[:-4])
            continue
        t = d["time"]
        yr = t.astype("datetime64[Y]").astype(int) + 1970
        m = (yr >= 1991) & (yr <= 2025) & (d["T"][:, i20] != MISSING) & (d["u"][:, i20] != MISSING)
        if not m.any():
            continue
        keep["st"].append(np.full(m.sum(), len(names), np.int16))
        names.append(os.path.basename(f)[:-4])
        for v in VARS:
            keep[v].append(d[v][m][:, k])
        for v in ("time", "lat", "lon", "elev"):
            keep[v].append(d[v][m])
    a = {v: np.concatenate(x) for v, x in keep.items()}
    holdout.check(a["lat"], a["lon"], a["time"], what="strat rows")
    os.makedirs(os.path.dirname(os.path.join(ROOT, out)), exist_ok=True)
    np.savez_compressed(os.path.join(ROOT, out), heights=H[k], station=np.array(names), **a)
    print(f"{len(a['time'])} soundings reaching 20 km from {len(names)} stations ({len(dropped)} holdout stations dropped: {dropped})")
    for j, h in enumerate(H[k]):
        print(f"  {h / 1000:5.0f} km  T {np.mean(a['T'][:, j] != MISSING):.3f}  u {np.mean(a['u'][:, j] != MISSING):.3f}")


if __name__ == "__main__":
    main()
