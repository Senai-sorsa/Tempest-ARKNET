"""I7 (MASTER_PLAN §4.5, INNOVATIVE_IDEAS F1): mixed fine-tune set for observation-operator training.
All balloon fine-tune rows (obs_era5 = False) + N random ERA5 base rows of years <= MAXY (obs_era5 = True), same columns.
Train with cfg obs_op = true (train.py): the ERA5 rows are scored after a learned height smoothing of the samples.
Never overwrites.
    python scripts/global/build_obsop_mix.py FT.npz BASE.npz DST.npz [--n 400000] [--max-year 2021] [--polar-weight 3]
PR1 (2026-12-05 22:2x): --polar-weight K draws ERA5 rows with |lat| >= 60 K times as likely (opt-in; K = 1 keeps the old draw).
AUD-112 (2026-12-11): fit years capped at 2021 (--allow-dev-years lifts it to 2023, never higher); rows at locked holdout
places (tempest.geo.holdout.locked_mask on the cond lat/lon) are dropped before sampling and the output passes holdout.check.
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
    if not w.sum() > 0:
        raise ValueError(f"polar weight {k:g} leaves no rows to draw ({len(w)} rows, all polar)" if len(w) else "no rows to draw")
    return w / w.sum()


def held(d):
    """AUD-112: True for rows at a locked holdout place (great-circle radius around the held sites and IGRA stations)."""
    from tempest.geo.holdout import locked_mask
    names = [str(x) for x in d["cond_names"]]
    c = np.asarray(d["cond"][:, [names.index("lat"), names.index("lon")]])
    m = locked_mask(c[:, 0], c[:, 1])
    if m.any():
        print(f"AUD-112: dropping {int(m.sum()):,} rows at locked holdout places")
    return m


ROWS = ["cond", "target", "year", "fill_top_idx", "row_point", "row_time", "row_group"]


def main(argv=None):
    from tempest.generator.train import _load
    ap = argparse.ArgumentParser()
    ap.add_argument("ft"); ap.add_argument("base"); ap.add_argument("dst")
    ap.add_argument("--n", type=int, default=400_000)
    ap.add_argument("--max-year", type=int, default=2021)
    ap.add_argument("--polar-weight", type=float, default=1.0)
    ap.add_argument("--allow-dev-years", action="store_true", help="allow --max-year 2022-2023 (DEV years); fit sets stay <= 2021 without it")
    a = ap.parse_args(argv)
    if a.max_year > 2023 or (a.max_year > 2021 and not a.allow_dev_years):   # audit AUD-112: fit <= 2021; 2022-23 DEV only with the flag; 2024+ locked
        raise SystemExit("--max-year must be <= 2021 (<= 2023 with --allow-dev-years; 2024 and later are locked)")
    if os.path.exists(a.dst):
        raise SystemExit(f"{a.dst} exists: never overwritten")
    f, b = _load(a.ft), _load(a.base)
    for k in ("cond_names", "target_names", "rh_target"):
        assert np.array_equal(np.asarray(f[k]), np.asarray(b[k])), f"{k} differs between the two datasets"
    fk = np.flatnonzero((np.asarray(f["year"]) <= a.max_year) & ~held(f))
    pool = np.flatnonzero((np.asarray(b["year"]) <= a.max_year) & ~held(b))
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
    from tempest.geo.holdout import check
    names = [str(x) for x in out["cond_names"]]
    check(out["cond"][:, names.index("lat")], out["cond"][:, names.index("lon")], out["row_time"], what=a.dst, max_year=2023)
    np.savez(a.dst, **out)
    print(f"wrote {a.dst}: {len(fk):,} balloon + {len(bk):,} ERA5 rows, years {out['year'].min()}-{out['year'].max()}")


if __name__ == "__main__":
    pr = draw_probs(np.array([0.0, 70.0, -65.0, 59.9]), 3)
    assert np.isclose(pr.sum(), 1) and np.isclose(pr[1] / pr[0], 3) and pr[2] == pr[1] and pr[3] == pr[0]
    try:
        draw_probs(np.array([70.0, -80.0]), 0); raise AssertionError("all-polar with weight 0 must raise")
    except ValueError:
        pass
    main()
