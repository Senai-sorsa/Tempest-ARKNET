"""DP2: paired CRPS % of arm B vs arm A on the real-METAR paired DEV cases of one year (rebuild_obs_eval's prior-relative
numbers do not pair the two heads). Per variable x band: 100 * (sum CRPS_B / sum CRPS_A - 1), 90 % / 95 % case- and
station-block bootstrap CIs.
    python scripts/global/dp2_paired.py ARM_A ARM_B PAIRS_CSV YEAR"""
import os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG
import rebuild_bench as RB

BANDS = ((50, 1000), (1000, 5000), (5000, 18000))


def pct(a, b, groups, rng, nb=2000):
    """100 * (sum b / sum a - 1) and percentile CIs [2.5, 5, 95, 97.5] resampling the groups."""
    ug, gi = np.unique(groups, return_inverse=True)
    sa, sb = np.bincount(gi, a, len(ug)), np.bincount(gi, b, len(ug))
    k = rng.integers(0, len(ug), (nb, len(ug)))
    bt = 100 * (sb[k].sum(1) / sa[k].sum(1) - 1)
    return 100 * (sb.sum() / sa.sum() - 1), np.nanpercentile(bt, [2.5, 5, 95, 97.5])   # audit AUD-127: an all-zero draw is 0/0


def main(arm_a, arm_b, csv, year):
    assert year in (2022, 2023), "DEV years only"
    c, y, _, _ = RB.load()
    A, B = RB.load_model(arm_a, c), RB.load_model(arm_b, c)
    pairs = set(pd.read_csv(csv).case)
    rows = np.flatnonzero(c.case.isin(pairs).to_numpy() & (pd.to_datetime(c.time_utc).dt.year == year).to_numpy())
    H, st, rng = EG.heights(), c.station.to_numpy()[rows], np.random.default_rng(0)
    print(f"DP2 {arm_b} vs {arm_a}: {len(rows)} paired {year} cases, {len(np.unique(st))} stations")
    print("var  band          B vs A %   case 95 % CI        station 95 % CI")
    for v in ("u", "v", "T"):
        for lo, hi in BANDS:
            hk = (H >= lo) & (H <= hi)
            ca = EG.crps(A[v][rows][:, :, hk], y[v][rows][:, hk])
            cb = EG.crps(B[v][rows][:, :, hk], y[v][rows][:, hk])
            ok = np.isfinite(ca) & np.isfinite(cb)
            a_, b_ = np.where(ok, ca, 0).sum(1), np.where(ok, cb, 0).sum(1)
            r, ci = pct(a_, b_, np.arange(len(rows)), rng)
            _, cs = pct(a_, b_, st, rng)
            flag = "*" if ci[3] < 0 else ("+" if ci[0] > 0 else " ")
            print(f"{v}  {lo:5d}-{hi:<5d}   {r:+6.2f}{flag}  [{ci[0]:+6.2f},{ci[3]:+6.2f}]   [{cs[0]:+6.2f},{cs[3]:+6.2f}]", flush=True)


def selfcheck():
    rng = np.random.default_rng(1)
    a = rng.uniform(1, 2, 500)
    r, ci = pct(a, a * 0.9, np.arange(500), rng)
    assert abs(r + 10) < 1e-9 and ci[3] < 0
    r, ci = pct(a, a.copy(), np.arange(500) % 7, rng)
    assert abs(r) < 1e-9 and abs(ci).max() < 1e-9
    print("selfcheck ok")


if __name__ == "__main__":
    selfcheck()
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]))
