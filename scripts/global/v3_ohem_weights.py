"""V3 s1.97d OHEM: per-row draw weights for train.py's opt-in row_weight_file.

Samples a trained checkpoint on every row of a training data file (years <= 2021 only; any later row is refused),
computes each row's fair CRPS over the u, v, T profiles in level space (to_physical: the raw targets are height-step
differences, whose per-step noise would otherwise dominate), each level scaled by its sd over a 50k-row sample, and writes weight `hi` for the top `frac` of rows, 1 elsewhere. One weight per data-file row.

  python scripts/global/v3_ohem_weights.py --data D.npz --pt models/rebuild/gxs_lr4nf4k_s100.pt --out data/kit/v3/ohem/w.npy
  python scripts/global/v3_ohem_weights.py --self-test
"""
import argparse
import json
import os

import numpy as np


def fair_crps_rows(ens, obs):
    """ens (N, m, D), obs (N, D) -> (N,) fair CRPS averaged over the D columns (NaN obs columns skipped)."""
    m = ens.shape[1]
    a = np.abs(ens - obs[:, None, :]).mean(1)
    b = np.abs(ens[:, :, None, :] - ens[:, None, :, :]).sum((1, 2)) / (2 * m * (m - 1))
    return np.nanmean(a - b, axis=1)


def weights_from_crps(crps, frac, hi, groups=None):
    """Top `frac` of rows by CRPS -> weight hi, rest 1. With groups: the top `frac` within each group (no regime shift)."""
    w = np.ones(len(crps))
    for g in ([None] if groups is None else np.unique(groups)):
        k = np.ones(len(crps), bool) if g is None else groups == g
        w[k & (crps >= np.quantile(crps[k], 1 - frac))] = hi
    return w


def self_test():
    rng = np.random.default_rng(0)
    obs = rng.normal(size=(500, 3))
    good = obs[:, None, :] + 0.1 * rng.normal(size=(500, 8, 3))
    bad = rng.normal(size=(500, 8, 3)) * 3
    cg, cb = fair_crps_rows(good, obs), fair_crps_rows(bad, obs)
    assert cg.mean() < cb.mean() / 5, (cg.mean(), cb.mean())
    # fair CRPS of a perfect-spread ensemble from N(0,1) vs N(0,1) obs ~ 1/sqrt(pi) = 0.564
    e = rng.normal(size=(20000, 4, 1)); o = rng.normal(size=(20000, 1))
    assert abs(fair_crps_rows(e, o).mean() - 1 / np.sqrt(np.pi)) < 0.02
    w = weights_from_crps(np.arange(1000.0), 0.2, 2.0)
    assert w.sum() == 1200 and (w[800:] == 2).all() and (w[:800] == 1).all()
    g = np.repeat([0, 1], 500); c = np.r_[np.arange(500.0), 1000 + np.arange(500.0)]
    w = weights_from_crps(c, 0.2, 2.0, g)
    assert (w[g == 0] > 1).sum() == 100 and (w[g == 1] > 1).sum() == 100
    print("self-test ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data"); ap.add_argument("--pt"); ap.add_argument("--out")
    ap.add_argument("--m", type=int, default=4, help="samples per row (a multiple of the member count)")
    ap.add_argument("--frac", type=float, default=0.2); ap.add_argument("--hi", type=float, default=2.0)
    ap.add_argument("--chunk", type=int, default=20000)
    ap.add_argument("--per-group", action="store_true", help="pick the top frac within each row_group")
    ap.add_argument("--from-crps", help="reuse a *_crps.npy from an earlier run (same data and pt) instead of sampling")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    import torch
    from tempest.generator.sample import Sampler, to_physical
    from tempest.generator.train import load_npz
    assert not os.path.exists(a.out), f"{a.out} exists (never overwrite)"
    d = load_npz(a.data)
    year = np.asarray(d["year"])
    assert year.max() <= 2021, "OHEM weights are fitted on <= 2021 rows only"
    tn = [str(x) for x in d["target_names"]]
    cols = [i for i, n in enumerate(tn) if n.split("_")[0] in ("u", "v", "T")]   # the 3 x 44 profile columns (same slots after to_physical)
    assert len(cols) == 132, len(cols)
    if a.from_crps:
        crps = np.load(a.from_crps); assert crps.shape == year.shape
    else:
        crps = sample_crps(a, d, year, cols, Sampler, to_physical)
    w = weights_from_crps(crps, a.frac, a.hi, np.asarray(d["row_group"]) if a.per_group else None)
    write(a, d, w, crps)


def sample_crps(a, d, year, cols, Sampler, to_physical):
    smp = Sampler(a.pt)
    assert a.m % len(smp.members) == 0
    i50 = np.sort(np.random.default_rng(0).choice(len(year), min(50000, len(year)), replace=False))
    ts = to_physical(np.asarray(d["target"][i50], np.float64))[:, cols].std(0)
    assert (ts > 0).all()
    crps = np.empty(len(year))
    for s in range(0, len(year), a.chunk):
        c = np.asarray(d["cond"][s:s + a.chunk], np.float32)
        t = to_physical(np.asarray(d["target"][s:s + a.chunk], np.float64))[:, cols] / ts
        x = to_physical(np.asarray(smp(np.repeat(c, a.m, axis=0)), np.float64))[:, cols] / ts
        x = x.reshape(len(c), a.m, -1)
        crps[s:s + len(c)] = fair_crps_rows(x, t)
        if s // a.chunk % 5 == 0:
            print(f"{s + len(c):,} / {len(year):,} rows, mean CRPS so far {np.nanmean(crps[:s + len(c)]):.4f}", flush=True)
    assert np.isfinite(crps).all()
    return crps


def write(a, d, w, crps):
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    np.save(a.out, w)
    if not a.from_crps:
        np.save(a.out.replace(".npy", "_crps.npy"), crps)
    lat = np.asarray(d["cond"][:, [str(n) for n in d["cond_names"]].index("lat")], np.float64)
    hard = w > 1
    summ = dict(pt=a.pt, data=a.data, m=a.m, frac=a.frac, hi=a.hi, per_group=a.per_group, from_crps=a.from_crps, rows=int(len(w)), crps_mean=float(crps.mean()),
                crps_cut=float(np.quantile(crps, 1 - a.frac)),
                hard_share_by_band={b: float(hard[k].mean()) for b, k in (("trop", np.abs(lat) < 23.5), ("mid", (np.abs(lat) >= 23.5) & (np.abs(lat) < 60)), ("polar", np.abs(lat) >= 60))},
                hard_share_by_group={int(g): float(hard[np.asarray(d["row_group"]) == g].mean()) for g in np.unique(d["row_group"])})
    json.dump(summ, open(a.out.replace(".npy", ".json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in summ.items() if k != "hard_share_by_group"}, indent=1))


if __name__ == "__main__":
    main()
