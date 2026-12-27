"""mr.14: the global climatology table (tempest.geo.clim_global) packed for the shipped bundle.

The four float16 grids (mean / log-variance: harmonic loadings and time-mean profile) are rounded to a fixed step, differenced
along longitude, split into low and high bytes and zipped; clim_global.load() turns them back into the same keys (float32), so
every reader (predict, inputs, wind_inputs, clim_blend.grids) is unchanged. Steps are in the table's standardised units.
"""
import numpy as np

VERSION = 1
STEP = dict(mu_grid=.01, mu_m0_grid=.001, logvar_grid=.02, logvar_m0_grid=.008)


def is_packed(tab):
    return "pack_version" in tab


def pack(tab, step=STEP):
    """Table dict -> packed dict (every other key kept as it is)."""
    if is_packed(tab):
        raise ValueError("this climatology table is already packed")
    out = {k: v for k, v in tab.items() if k not in step}
    for k, s in step.items():
        g = np.asarray(tab[k], np.float64)
        if not np.isfinite(g).all():
            raise ValueError(f"{k}: non-finite values")
        q = np.rint(g / s).astype(np.int64)
        d = np.concatenate([q[:, :1], np.diff(q, axis=1)], 1)
        if np.abs(d).max() > 32767:
            raise ValueError(f"{k}: step {s} is too fine for 16 bits")
        d = np.moveaxis(d.reshape(*d.shape[:2], -1), -1, 0).astype(np.int16)           # one map after the other: neighbours stay together
        out |= {f"{k}_lo": (d & 0xFF).astype(np.uint8), f"{k}_hi": (d >> 8).astype(np.int8), f"{k}_step": np.float64(s),
                f"{k}_shape": np.array(g.shape)}
    return out | {"pack_version": VERSION}


def unpack(p):
    """Packed dict -> table dict with the original keys, grids float32."""
    if not is_packed(p):
        return p
    if int(p["pack_version"]) != VERSION:
        raise ValueError(f"climatology pack version {int(p['pack_version'])}, this code reads {VERSION}")
    keys = [k[:-3] for k in p if k.endswith("_lo")]
    drop = {"pack_version"} | {f"{k}_{s}" for k in keys for s in ("lo", "hi", "step", "shape")}
    out = {k: v for k, v in p.items() if k not in drop}
    for k in keys:
        d = p[f"{k}_hi"].astype(np.int32) * 256 + p[f"{k}_lo"]
        q = np.moveaxis(np.cumsum(d, axis=2, dtype=np.int32), 0, -1)
        out[k] = np.ascontiguousarray(q.astype(np.float32) * np.float32(p[f"{k}_step"])).reshape(p[f"{k}_shape"])
    return out
