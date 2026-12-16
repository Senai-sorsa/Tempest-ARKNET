"""GX19 (MASTER_PLAN 0dt, epoch1 climate P3): quantile piecewise-linear encoding (PLE) of the terrain inputs as extra generator
columns, so the first layer can bend its response to terrain without new data. For each column in COLS, edges = the
0, 1/K .. 1 quantiles of the training rows (year <= 2021 only; repeated edges merged), and one column per bin:
  ple_<col>_<j> = (x - b_{j-1}) / (b_j - b_{j-1}) clipped to [0, 1]
with a soft outer clamp on the two end bins: below b_0 the first bin is -log1p(distance in bin widths), above b_K the last bin is
1 + log1p(...), so 2-3x terrain (OOD) still moves the input, but only logarithmically. Appended after the raw columns (the raw
inputs stay), trained with init_widen (+ init_widen_lr) from the adopted checkpoint. Edges go into the overlay npz (ple_edges, json)
and the bench recomputes the columns from the bundle's own raw inputs. Overlay file (base_npz + the wider cond). Never overwrites.

    python scripts/global/add_ple_feature.py SRC.npz DST.npz [K]
"""
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
COLS = ["elev_site", "oro_m", "sdor", "slor", "tpi_m"]


def fit_edges(x, K):
    """Quantile edges 0, 1/K .. 1 of x, repeated values merged (>= 2 edges kept)."""
    e = np.unique(np.nanquantile(np.asarray(x, float), np.linspace(0, 1, K + 1)))   # audit AUD-120
    return e if len(e) >= 2 else np.array([e[0], e[0] + 1.0])


def encode(x, e):
    """(N,) -> (N, len(e) - 1) PLE with soft log clamps outside [e[0], e[-1]]."""
    x = np.asarray(x, float)[:, None]
    lo, w = e[:-1][None], np.diff(e)[None]
    r = (x - lo) / w
    out = np.clip(r, 0.0, 1.0)
    out[:, -1:] = np.where(r[:, -1:] > 1, 1 + np.log1p(np.maximum(r[:, -1:] - 1, 0)), out[:, -1:])
    out[:, :1] = np.where(r[:, :1] < 0, -np.log1p(np.maximum(-r[:, :1], 0)), out[:, :1])
    return out.astype(np.float32)


def names_of(edges):
    return [f"ple_{c}_{j}" for c in COLS for j in range(len(edges[c]) - 1)]


def from_cond(cond, names, edges):
    """All PLE columns from a raw cond array with the named base columns (order = names_of(edges))."""
    cond = np.asarray(cond)
    return np.concatenate([encode(cond[:, list(names).index(c)], np.asarray(edges[c], float)) for c in COLS], 1)


def main(src, dst, K=8):
    from tempest.generator.train import _load_one
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    z = _load_one(src)
    base = str(np.asarray(z["base_npz"])) if "base_npz" in z else os.path.abspath(src)
    if "cond" not in z:
        z.update({k: v for k, v in _load_one(base).items() if k in ("cond", "cond_names")})
    names = [str(x) for x in z["cond_names"]]
    assert not any(n.startswith("ple_") for n in names), "PLE columns already present"
    cond = np.asarray(z["cond"])
    yr = cond[:, names.index("year")]
    assert 1900 < np.nanmin(yr) and np.nanmax(yr) < 2100, "year column is not raw years"
    fit = yr <= 2021                                         # lock: fitting on data <= 2021 only
    edges = {c: fit_edges(cond[fit, names.index(c)], K).tolist() for c in COLS}
    v = np.concatenate([from_cond(cond[i:i + 1_000_000], names, edges) for i in range(0, len(cond), 1_000_000)])
    new = names_of(edges)
    np.savez(dst, base_npz=np.array(base), cond=np.concatenate([cond, v], 1).astype(cond.dtype), cond_names=np.array(names + new),
             ple_edges=np.array(json.dumps(edges)))
    print(f"wrote {dst}: {len(v)} rows + {len(new)} PLE columns (fit rows {fit.sum()}); bins " + ", ".join(f"{c} {len(edges[c]) - 1}" for c in COLS))


def _selftest():
    e = np.array([0.0, 1.0, 3.0])
    o = encode([-1.0, 0.0, 0.5, 1.0, 2.0, 3.0, 5.0], e)
    want = [[-np.log1p(1.0), 0], [0, 0], [0.5, 0], [1, 0], [1, 0.5], [1, 1], [1, 1 + np.log1p(1.0)]]
    assert np.allclose(o, want), o
    big = encode([3.0, 6.0, 9.0], e)[:, -1]                  # 1x / 2x / 3x the top edge: grows, but only logarithmically
    assert big[0] < big[1] < big[2] < 3, big
    assert np.array_equal(fit_edges([0, 0, 0, 0, 1, 2], 4), np.unique(np.quantile([0, 0, 0, 0, 1, 2], np.linspace(0, 1, 5))))
    assert len(fit_edges([2.0, 2.0], 4)) == 2                # constant column: one bin, no division by zero
    c = np.array([[5.0, 1.0, 2.0, 3.0, 4.0, 0.5]])
    ed = {k: [0.0, 1.0, 10.0] for k in COLS}
    assert from_cond(c, COLS + ["x"], ed).shape == (1, 10)


if __name__ == "__main__":
    _selftest()
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 8) if len(sys.argv) >= 3 else print("selftest ok")
