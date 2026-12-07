"""T54: overlay a rebuild training npz with the station wind-climatology inputs (tempest.geo.clim_global.wind_input_names:
u / v climatological mean and log SD at 8 heights, at the row's place and time) appended to `cond`. Writes an overlay file
(base_npz + the wider cond), not a 1 GB copy. Use a table fit on training years only. Never overwrites.

    python scripts/global/add_clim_wind_feature.py data/train/rebuild_g4v3_1M_vfad.npz data/train/rebuild_g4v3_1M_vfad_cw.npz \
        models/global/clim_1deg_le2020.npz
    I8c (opt-in, 4th arg "lowT"): the place's climatological low-level T mean and log SD instead (LOWT_NAMES: the
    diurnal/seasonal inversion shape at the row's local solar time); the bench cw_ branch reads them unchanged.
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tempest.generator.train import _load  # noqa: E402
from tempest.geo import clim_global as cg  # noqa: E402

LOWT_NAMES = [f"cw_T_mu_{h}" for h in (10, 100, 300, 500, 1000, 2000)] + [f"cw_T_lsd_{h}" for h in (10, 500, 1000)]


def main(src, dst, clim, which="wind"):
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    tab = cg.load(clim)
    if int(tab["last"]) > 2020:
        raise SystemExit(f"{clim} uses years up to {int(tab['last'])}: T54 needs a table fit on <= 2020 (no DEV leak)")
    z = _load(src)
    if "base_npz" in np.load(src).files:
        raise SystemExit("src is itself an overlay: pass the full dataset")
    names = [str(x) for x in z["cond_names"]]
    new = {"wind": cg.wind_input_names(), "lowT": LOWT_NAMES}[which]
    assert not set(new) & set(names), "wind clim columns already present"
    cond = np.asarray(z["cond"])
    vals = cg.wind_inputs(tab, cond[:, names.index("lat")], cond[:, names.index("lon")], np.asarray(z["row_time"]), new)
    assert np.isfinite(vals).all(), f"{(~np.isfinite(vals)).sum()} non-finite wind clim values"
    np.savez(dst, base_npz=np.array(os.path.abspath(src)), cond=np.concatenate([cond, vals], 1).astype(cond.dtype),
             cond_names=np.array(names + new))
    print(f"wrote {dst}: {len(vals)} rows + {len(new)} columns; e.g. {new[5]} mean {vals[:, 5].mean():+.2f} sd {vals[:, 5].std():.2f}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
