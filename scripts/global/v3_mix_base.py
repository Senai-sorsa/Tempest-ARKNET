"""V3 s1.101b: balloon-mixed base pre-training set. Every BASE (ERA5) row of years <= 2021 plus a random `frac` share
(of the output) of balloon fine-tune rows of years <= 2021, the balloon inputs cut down to the base's input columns.
Rows at locked holdout places are dropped (build_obsop_mix.held); the output passes holdout.check. Never overwrites.

    python scripts/global/v3_mix_base.py BASE.npz FT.npz DST.npz [--frac 0.05]
    python scripts/global/v3_mix_base.py --self-test
"""
import argparse
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts", "global"))


def project(cond, from_names, to_names):
    """Columns of `cond` (named from_names) reordered / cut to to_names; every target name must exist."""
    missing = [n for n in to_names if n not in from_names]
    assert not missing, f"columns missing in the balloon table: {missing}"
    return np.asarray(cond)[:, [list(from_names).index(n) for n in to_names]]


def n_balloon(n_base, frac):
    """Balloon rows so that they are `frac` of base + balloon."""
    return int(round(n_base * frac / (1 - frac)))


def self_test():
    c = np.arange(12).reshape(3, 4)
    assert (project(c, ["a", "b", "c", "d"], ["c", "a"]) == c[:, [2, 0]]).all()
    try:
        project(c, ["a", "b", "c", "d"], ["z"]); raise SystemExit("project accepted a missing column")
    except AssertionError:
        pass
    assert n_balloon(950, 0.05) == 50
    print("self-test ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("base", nargs="?"); ap.add_argument("ft", nargs="?"); ap.add_argument("dst", nargs="?")
    ap.add_argument("--frac", type=float, default=0.05)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    from build_obsop_mix import ROWS, held
    from tempest.generator.train import _load
    from tempest.geo.holdout import check
    if os.path.exists(a.dst):
        raise SystemExit(f"{a.dst} exists: never overwritten")
    b, f = _load(a.base), _load(a.ft)
    for k in ("target_names", "rh_target"):
        assert np.array_equal(np.asarray(f[k]), np.asarray(b[k])), f"{k} differs between the two datasets"
    bn, fn = [str(x) for x in b["cond_names"]], [str(x) for x in f["cond_names"]]
    bk = np.flatnonzero((np.asarray(b["year"]) <= 2021) & ~held(b))
    pool = np.flatnonzero((np.asarray(f["year"]) <= 2021) & ~held(f))
    fk = np.sort(np.random.default_rng(0).choice(pool, n_balloon(len(bk), a.frac), replace=False))
    out = {k: np.concatenate([np.asarray(b[k][bk]), np.asarray(f[k][fk])]) for k in ROWS if k != "cond"}
    out["cond"] = np.concatenate([np.asarray(b["cond"][bk]), project(f["cond"][fk], fn, bn).astype(np.asarray(b["cond"][:1]).dtype)])
    out["is_balloon"] = np.r_[np.zeros(len(bk), bool), np.ones(len(fk), bool)]
    for k in ("cond_names", "target_names", "rh_target", "group_kind", "held_igra"):
        out[k] = np.asarray(b[k])
    out["correction"] = np.array(f"V3 s1.101b mix: {a.base} (<= 2021) + {len(fk)} balloon rows of {a.ft} (<= 2021), frac {a.frac:g}")
    assert out["year"].max() <= 2021 and np.isfinite(out["cond"]).all()
    check(out["cond"][:, bn.index("lat")], out["cond"][:, bn.index("lon")], out["row_time"], what=a.dst, max_year=2021)
    np.savez(a.dst, **out)
    print(f"wrote {a.dst}: {len(bk):,} base + {len(fk):,} balloon rows ({len(fk) / (len(bk) + len(fk)):.3f}), years {out['year'].min()}-{out['year'].max()}")


if __name__ == "__main__":
    main()
