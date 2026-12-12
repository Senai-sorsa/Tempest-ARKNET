"""H7: epistemic (between-seed) flag on DEV 2022-23, from an existing bench file - no new sampling.

    python scripts/global/h7_epistemic.py t59p_uvrh [--seeds 4]

The bench's --pt path samples a 4-member ensemble checkpoint with row i -> member i % K (tempest.generator.sample.Sampler),
and --raw keeps the row order (blend weight ~0), so saved draw j of a case came from seed j % K (25 draws per seed).
Per case and variable: epistemic share = (variance of the K seed means - within-seed variance / draws per seed) / total
variance, clipped at 0 (the sampling noise of a seed mean is removed), averaged over heights. The flag = the worst decile.
Gate (MASTER_PLAN H7): mean normalised CRPS of flagged cases >= 1.5x the rest. The total spread itself is scored as the
baseline flag: an epistemic flag is only useful if it beats it. Reads data/kit/rebuild only; writes nothing.
"""
import argparse
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]


def seed_split(x, k):
    """(n, M, D) draws, row j from seed j % k -> epistemic share (n, D) in [0, 1] and total sd (n, D)."""
    n, m, d = x.shape
    m -= m % k
    g = x[:, :m].reshape(n, m // k, k, d)                     # [:, r, s] = draw r * k + s -> seed s
    per = m // k
    if per < 2:   # audit AUD-123: a within-seed variance needs 2 draws per seed
        raise ValueError(f"seed_split needs >= {2 * k} draws, got {x.shape[1]}")
    mu = np.nanmean(g, 1)                                     # (n, k, D) seed means
    within = np.nanmean(np.nanvar(g, 1, ddof=1), 1)           # (n, D) mean within-seed variance
    between = np.nanvar(mu, 1, ddof=1) - within / per         # remove the sampling noise of a mean of `per` draws
    total = np.nanvar(x[:, :m], 1, ddof=1)
    return np.clip(between, 0, None) / np.maximum(total, 1e-12), np.sqrt(total)


def flag_ratio(score, crps, q=0.9):
    """(n,) flag score, (n,) CRPS -> mean CRPS of the top (1 - q) by score / mean CRPS of the rest."""
    ok = np.isfinite(score) & np.isfinite(crps)
    s, c = score[ok], crps[ok]
    top = s >= np.quantile(s, q)
    if top.all() or not top.any():   # audit AUD-123: constant score, no split
        return np.nan
    return c[top].mean() / c[~top].mean()


def main(argv=None):
    import earthgram_global as EG
    import rebuild_bench as RB
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arm")
    ap.add_argument("--seeds", type=int, default=4)
    a = ap.parse_args(argv)
    c, y, _, _ = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy()                # DEV only (2024 is never re-scored)
    x = RB.load_model(a.arm, c)
    print(f"H7 {a.arm}: DEV 2022-23, {dev.sum()} cases, {a.seeds} seeds x {EG.M // a.seeds} draws; ratio = flagged-decile CRPS / rest (gate >= 1.5)")
    epi_all, sd_all, cr_all = [], [], []
    for v in EG.VARS:
        e, sd = seed_split(x[v][dev], a.seeds)
        cr = EG.crps(x[v][dev], y[v][dev])
        cr = cr / np.nanmean(cr, 0)                           # per-height normalised, so heights and variables pool
        epi, s, c1 = np.nanmean(e, 1), np.nanmean(sd / np.nanmean(sd, 0), 1), np.nanmean(cr, 1)
        print(f"  {v}: epistemic share median {np.nanmedian(epi):.3f} (p90 {np.nanquantile(epi, .9):.3f});"
              f"  ratio epistemic flag {flag_ratio(epi, c1):.2f}, spread flag {flag_ratio(s, c1):.2f}")
        epi_all.append(epi), sd_all.append(s), cr_all.append(c1)
    epi, s, c1 = (np.nanmean(np.stack(z), 0) for z in (epi_all, sd_all, cr_all))
    r_e, r_s = flag_ratio(epi, c1), flag_ratio(s, c1)
    print(f"  all: ratio epistemic flag {r_e:.2f}, spread flag {r_s:.2f} -> {'PASS' if r_e >= 1.5 else 'FAIL'} (gate 1.5)"
          f"{'; beats the spread flag' if r_e > r_s else '; no better than the spread flag'}")


if __name__ == "__main__":
    main()
