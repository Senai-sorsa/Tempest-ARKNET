"""V4 B5-01 raw1: copy a training file (overlay or full) with its 51 clim_* columns and ztrop_clim recomputed from tables that end before the choose
years. The bundle's clim_2deg.npz is a 1991-2023 fit, so the columns of the existing files are not split-clean. Adds clim_last (last year of the
tables), which train.py --raw-mode raw1 checks. Never overwrites. The table must be on the bundle table's EOFs: v3_mr14_clim.py --last 2018 writes one,
clim_global fit does not (rebuild_bench.py --clim refuses it).

    python scripts/global/refit_clim_columns.py SRC.npz DST.npz --clim data/kit/v3/q7/mr14_le2018_v2/clim_2deg_le2018.npz --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --last 2018
    python scripts/global/refit_clim_columns.py SRC.npz --check 5000 --clim models/global/bundle_v3/clim_2deg.npz      # how well a table explains the columns as they are
"""
import argparse
import os

import numpy as np


def columns(tab, sp0, lat, lon, times, oro_m, chunk=20_000):
    """(n, 51) in the order CLIM_INPUTS + SFC_INPUTS."""
    from tempest.generator.build_global import sfc_inputs
    from tempest.geo.clim_global import inputs
    out = [np.concatenate([inputs(tab, lat[s], lon[s], times[s]), sfc_inputs(tab, lat[s], lon[s], times[s], oro_m[s], sp0)], 1)
           for s in (slice(i, i + chunk) for i in range(0, len(lat), chunk))]
    return np.concatenate(out).astype(np.float32)


def main():
    from tempest.generator.build_global import CLIM_INPUTS, SFC_INPUTS
    from tempest.generator.train import _load_one, load_npz
    from tempest.geo import clim_global
    from tempest.geo.tropo_clim import lookup
    from tempest.scoring import clim_blend as cb
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("dst", nargs="?")
    ap.add_argument("--clim", required=True)
    ap.add_argument("--ztrop", help="tropopause table; default: ztrop_clim stays")
    ap.add_argument("--last", type=int, help="last year the tables may hold")
    ap.add_argument("--check", type=int, help="write nothing: largest difference per column group on this many rows")
    a = ap.parse_args()
    if not a.check and (not a.dst or a.last is None):
        raise SystemExit("DST and --last are needed")
    if a.dst and os.path.exists(a.dst):
        raise SystemExit(f"{a.dst} exists: never overwritten")
    tab = clim_global.load(a.clim)
    if a.last is not None and int(tab["last"]) > a.last:
        raise SystemExit(f"{a.clim} runs to {int(tab['last'])}, after {a.last}")
    d = load_npz(a.src)
    names = [str(x) for x in d["cond_names"]]
    rows = np.arange(len(d["year"]))
    if a.check:
        rows = np.sort(np.random.default_rng(0).choice(rows, min(a.check, len(rows)), replace=False))
    cond = np.array(d["cond"][rows])
    lat, lon, oro = (cond[:, names.index(k)].astype(float) for k in ("lat", "lon", "oro_m"))
    t = np.asarray(d["row_time"])[rows].astype("datetime64[h]")
    cols = list(CLIM_INPUTS) + list(SFC_INPUTS)
    new, at = columns(tab, cb.grids(tab)[0], lat, lon, t, oro), [names.index(k) for k in cols]
    if a.ztrop:
        month = t.astype("datetime64[M]").astype(int) % 12 + 1
        z = np.concatenate([lookup(dict(np.load(a.ztrop)), lat[i:i + 20_000], lon[i:i + 20_000], month[i:i + 20_000]) for i in range(0, len(lat), 20_000)])
        cols, at, new = cols + ["ztrop_clim"], at + [names.index("ztrop_clim")], np.c_[new, z.astype(np.float32)]
    old = cond[:, at]
    r = np.abs(new - old).max(0) / np.maximum(old.std(0), 1e-9)
    print(f"{len(rows)} rows, {len(cols)} columns; largest change in column sd: " + ", ".join(f"{cols[i]} {r[i]:.3g}" for i in np.argsort(-r)[:6]), flush=True)
    if a.check:
        return
    if not np.isfinite(new).all():
        raise SystemExit("values missing in the new columns")
    cond[:, at] = new
    out = _load_one(a.src)
    np.savez(a.dst, **{**out, "cond": cond, "clim_last": np.array(a.last)})
    print(f"wrote {a.dst}")


if __name__ == "__main__":
    main()
