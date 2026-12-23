"""GX25: systematic-error audit of the current model on DEV 2022-23 (bench rows of years 2022-23 only).
Looks for the kind of fixed error GX24 found (frame/sign/unit/time): mean error truth - ensemble mean per band,
split by lat band, local solar hour (UTC/solar mix-ups), station elevation and season.
Rule (set before the run): a split cell is FLAGGED when its mean error has a station-block 95 % CI excluding 0 AND
|mean| >= 10 % of the band's overall CRPS; flagged cells become follow-up items. No cell flagged -> audit PASS.
"""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_bench as RB
from tempest.profiles.to_heights import HEIGHTS
rng = np.random.default_rng(0)


def crps(X, y):
    Xs = np.sort(X, 1); M = X.shape[1]; w = (2 * np.arange(1, M + 1) - M - 1)[None, :, None]
    return np.mean(np.abs(X - y[:, None]), 1) - np.sum(w * Xs, 1) / M ** 2


def block_ci(e, st, B=1000):  # station-block bootstrap CI of the mean of e
    us = np.unique(st); idx = [np.flatnonzero(st == s) for s in us]
    ms = [np.nanmean(e[np.concatenate([idx[i] for i in rng.integers(0, len(us), len(us))])]) for _ in range(B)]
    return np.nanpercentile(ms, [2.5, 97.5])


c, y, _, _ = RB.load()
m = RB.load_model(sys.argv[1] if len(sys.argv) > 1 else "ra78h_tz1k", c)
dev = c.year.isin([2022, 2023]).to_numpy()
c = c[dev].reset_index(drop=True)
t = pd.to_datetime(c.time_utc)
solar = ((t.dt.hour + t.dt.minute / 60 + c.lon / 15) % 24).to_numpy()
splits = {
    "all": np.zeros(len(c), int),
    "lat": np.digitize(c.lat.to_numpy(), [-30, 30, 60]),            # 0 S-ext, 1 trop, 2 N-mid, 3 polar N
    "solar": np.digitize(solar, [6, 12, 18]),                        # 0 night, 1 morning, 2 afternoon, 3 evening
    "elev": np.digitize(c.elev.to_numpy(), [200, 1000]),
    "season": np.isin(t.dt.month.to_numpy(), [4, 5, 6, 7, 8, 9]).astype(int),
}
st = c.station.to_numpy(); flags = []
for v in ("u", "v", "T"):
    Y, X = y[v][dev], m[v][dev]
    err = Y - np.nanmean(X, 1); cr = crps(X, Y)
    for lo, hi in ((0, 1000), (1000, 5000), (5000, 12000), (12000, 18000)):
        k = (HEIGHTS > lo) & (HEIGHTS <= hi)
        e = np.nanmean(err[:, k], 1); ref = float(np.nanmean(cr[:, k]))
        for sname, g in splits.items():
            for gv in np.unique(g):
                s = g == gv
                if s.sum() < 30: continue
                mu = float(np.nanmean(e[s])); lo95, hi95 = block_ci(e[s], st[s])
                f = (lo95 > 0 or hi95 < 0) and abs(mu) >= 0.1 * ref
                print(f"{v} {lo/1000:2.0f}-{hi/1000:2.0f} {sname:6s}{gv} n{s.sum():4d} bias {mu:+.3f} [{lo95:+.3f},{hi95:+.3f}] /CRPS {mu/ref:+.2f}{'  FLAG' if f else ''}")
                if f: flags.append(f"{v} {lo/1000:.0f}-{hi/1000:.0f} {sname}{gv} {mu:+.3f} ({mu/ref:+.2f} CRPS)")
print("FLAGGED:", len(flags)); print("\n".join(flags))
