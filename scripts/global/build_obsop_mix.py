"""I7 (MASTER_PLAN §4.5, INNOVATIVE_IDEAS F1): mixed fine-tune set for observation-operator training.
All balloon fine-tune rows (obs_era5 = False) + N random ERA5 base rows of years <= MAXY (obs_era5 = True), same columns.
Train with cfg obs_op = true (train.py): the ERA5 rows are scored after a learned height smoothing of the samples.
Never overwrites.
    python scripts/global/build_obsop_mix.py FT.npz BASE.npz DST.npz [--n 400000] [--max-year 2021] [--polar-weight 3]
PR1 (2026-12-05 22:2x): --polar-weight K draws ERA5 rows with |lat| >= 60 K times as likely (opt-in; K = 1 keeps the old draw).
"""
import argparse
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
POLAR_LAT = 60.0


def draw_probs(lat, k):
    """PR1: sampling weights, polar rows (|lat| >= POLAR_LAT) k times the rest; sums to 1."""
    w = np.where(np.abs(lat) >= POLAR_LAT, float(k), 1.0)
    return w / w.sum()


ROWS = ["cond", "target", "year", "fill_top_idx", "row_point", "row_time", "row_group"]


def main(argv=None):
    from tempest.generator.train import _load
    ap = argparse.ArgumentParser()
    ap.add_argument("ft"); ap.add_argument("base"); ap.add_argument("dst")
    ap.add_argument("--n", type=int, default=400_000)
    ap.add_argument("--max-year", type=int, default=2021)
    ap.add_argument("--polar-weight", type=float, default=1.0)
    a = ap.parse_args(argv)
    if os.path.exists(a.dst):
        raise SystemExit(f"{a.dst} exists: never overwritten")
    f, b = _load(a.ft), _load(a.base)
    for k in ("cond_names", "target_names", "rh_target"):
        assert np.array_equal(np.asarray(f[k]), np.asarray(b[k])), f"{k} differs between the two datasets"
    fk = np.flatnonzero(np.asarray(f["year"]) <= a.max_year)
    pool = np.flatnonzero(np.asarray(b["year"]) <= a.max_year)
    if a.polar_weight == 1.0:
        bk = np.sort(np.random.default_rng(0).choice(pool, a.n, replace=False))
    else:
        lat = np.asarray(b["cond"][:, [str(x) for x in b["cond_names"]].index("lat")])[pool]
        bk = np.sort(np.random.default_rng(0).choice(pool, a.n, replace=False, p=draw_probs(lat, a.polar_weight)))
        print(f"PR1: polar share {np.mean(np.abs(np.asarray(b['cond'][bk, [str(x) for x in b['cond_names']].index('lat')])) >= POLAR_LAT):.3f} (pool {np.mean(np.abs(lat) >= POLAR_LAT):.3f})")
    out = {k: np.concatenate([np.asarray(f[k][fk]), np.asarray(b[k][bk])]) for k in ROWS}
    out["obs_era5"] = np.r_[np.zeros(len(fk), bool), np.ones(len(bk), bool)]
    for k in ("cond_names", "target_names", "rh_target", "group_kind"):
        out[k] = np.asarray(f[k])
    out["held_igra"] = np.asarray(f["held_igra"])
    out["correction"] = np.array(f"I7 mix: {a.ft} + {a.n} ERA5 rows of {a.base} (<= {a.max_year})" + (f", polar x{a.polar_weight:g}" if a.polar_weight != 1.0 else ""))
    assert out["year"].max() <= a.max_year and np.isfinite(out["cond"]).all()
    np.savez(a.dst, **out)
    print(f"wrote {a.dst}: {len(fk):,} balloon + {len(bk):,} ERA5 rows, years {out['year'].min()}-{out['year'].max()}")


if __name__ == "__main__":
    pr = draw_probs(np.array([0.0, 70.0, -65.0, 59.9]), 3)
    assert np.isclose(pr.sum(), 1) and np.isclose(pr[1] / pr[0], 3) and pr[2] == pr[1] and pr[3] == pr[0]
    main()
