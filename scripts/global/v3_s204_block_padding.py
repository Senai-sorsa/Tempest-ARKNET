"""V3 s2.04: cost of the M_CAL = 199 block padding in GlobalAtmosphere.sample, and whether batch-1 calls score like block-199.

The spread calibration (calibrate.spread.apply: standardise by the block median and 5-95 % half-width) and the climate blend
(sorted members against 199 table quantiles) both need a whole 199-member block, so sample(n) draws ceil(n / 199) * 199 rows
and returns the first n. This script measures:
  1. latency of sample(n) for n = 1 .. 398 (4 threads, served dynamic INT8 bundle);
  2. DEV 2022-23 CRPS (u, v, T at the 44 bench heights vs IGRA truth, M = 100 members) of
       block    : one sample(199) call, first 100 rows (served use);
       block2   : the same with another seed (Monte-Carlo noise floor);
       batch1   : 100 sample(1) calls, seeds apart (what a batch-1 caller gets; padded per call) - on the first B cases;
       nocal    : one sample(199) call with the spread calibration off (ga.cal = None): what a pointwise path with no
                  block statistics would lose before any P-06 replacement map.
Pass rule (plan row): batch-1 CRPS within 0.2 % of block-199 per variable -> the padding is batch-independent; P-06 is worth
building only if the padding also costs latency that matters (n = 1 far over the 250 ms M = 100 budget). 2024 rows skipped, never read.

    python scripts/global/v3_s204_block_padding.py [--tag s204] [--limit N] [--b1 B] [--selfcheck]
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
os.chdir(ROOT)
import earthgram_global as EG  # noqa: E402

TAG = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else "s204"
LIMIT = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 0
B1 = int(sys.argv[sys.argv.index("--b1") + 1]) if "--b1" in sys.argv else 200
SELF = "--selfcheck" in sys.argv
BUNDLE = "models/global/bundle_v3"
RB = "data/kit/rebuild"
LOG = os.path.join("data/kit/v3", TAG + ".log")
GATE = 0.002
BUDGET_MS = 250.0
BANDS = {"0-1km": (0, 1000), "1-5km": (1000, 5000), "5-12km": (5000, 12000), "12-18km": (12000, 18001)}


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(s + "\n")


def rel(a, b):
    return float(a / b - 1.0)


def selfcheck():
    from tempest.output.global_atmosphere import GlobalAtmosphere, M_CAL
    assert [GlobalAtmosphere.noise_rows(n) for n in (1, 199, 200)] == [M_CAL, M_CAL, 2 * M_CAL]
    assert rel(1.0019, 1.0) < GATE < rel(1.0021, 1.0)
    yr = pd.to_datetime(pd.Series(["2022-01-01", "2024-06-01", "2023-12-31"])).dt.year.to_numpy()
    assert list(np.flatnonzero(np.isin(yr, (2022, 2023)))) == [0, 2]   # 2024 rows dropped
    print("selfcheck ok")


def physical_names():
    from tempest.generator.sample import PROFILE, SURFACE
    from tempest.profiles.to_heights import HEIGHTS
    return [f"{v}_{int(h)}" for v in PROFILE for h in HEIGHTS] + list(SURFACE)


def main():
    if SELF:
        selfcheck()
        return
    if os.path.exists(LOG):
        raise SystemExit(f"{LOG} exists: pick a new --tag (logs are never overwritten)")
    from tempest.output.global_atmosphere import GlobalAtmosphere
    ga = GlobalAtmosphere(BUNDLE)
    cal = ga.cal

    lat = {}
    for n in (1, 10, 100, 199, 200, 398):
        ga.sample(10, 20, "2023-07-01 12:00", n, seed=0)
        t0 = time.perf_counter()
        for s in range(10):
            ga.sample(10, 20, "2023-07-01 12:00", n, seed=s)
        lat[n] = (time.perf_counter() - t0) / 10 * 1000
        log(f"latency sample(n={n}): {lat[n]:.1f} ms")
    log(f"batch-1 M=100 by 100 calls: ~{lat[1] * 100:.0f} ms vs one block call {lat[199]:.0f} ms")

    cases = pd.read_csv(os.path.join(RB, "dev_cases.csv"))
    yr = pd.to_datetime(cases.time_utc).dt.year.to_numpy()
    keep = np.flatnonzero(np.isin(yr, (2022, 2023)))
    if LIMIT:
        keep = keep[:LIMIT]
    nb = min(B1, len(keep))
    zt = np.load(os.path.join(RB, "dev_truth.npz"))
    assert list(zt["case"]) == cases.case.tolist()
    H = EG.heights()
    names = physical_names()
    col = {v: [names.index(f"{v}_{int(h)}") for h in H] for v in EG.VARS}
    y = {v: zt[v][keep].astype(float) for v in EG.VARS}
    arms = ("block", "block2", "nocal", "batch1")
    ens = {k: {v: np.full((len(keep), EG.M, len(H)), np.nan) for v in EG.VARS} for k in arms}
    t0 = time.time()
    for j, i in enumerate(keep):
        r = cases.iloc[i]
        kw = dict(elevation=float(r.elev))
        draws = {"block": ga.sample(r.lat, r.lon, r.time_utc, 199, seed=int(i), **kw)[0][:EG.M],
                 "block2": ga.sample(r.lat, r.lon, r.time_utc, 199, seed=int(i) + 1_000_000, **kw)[0][:EG.M]}
        ga.cal = None
        draws["nocal"] = ga.sample(r.lat, r.lon, r.time_utc, 199, seed=int(i), **kw)[0][:EG.M]
        ga.cal = cal
        if j < nb:
            draws["batch1"] = np.concatenate([ga.sample(r.lat, r.lon, r.time_utc, 1, seed=int(i) * 1000 + 2_000_000 + m, **kw)[0]
                                              for m in range(EG.M)])
        for k, xx in draws.items():
            for v in EG.VARS:
                ens[k][v][j] = xx[:, col[v]]
        if j % 50 == 0:
            log(f"{j}/{len(keep)} {time.time() - t0:.0f} s")

    out, ok = {}, True
    for v in EG.VARS:
        cr = {k: EG.crps(ens[k][v], y[v]) for k in arms}        # (n, D)
        for k, sub in (("block2", slice(None)), ("nocal", slice(None)), ("batch1", slice(0, nb))):
            base = np.nanmean(cr["block"][sub])
            rv = rel(np.nanmean(cr[k][sub]), base)
            d = np.nanmean(cr[k][sub], 1) - np.nanmean(cr["block"][sub], 1)     # paired per-case difference
            se = float(np.nanstd(d, ddof=1) / np.sqrt(np.isfinite(d).sum()) / base)
            bands = {b: rel(np.nanmean(cr[k][sub][:, (H >= lo) & (H < hi)]), np.nanmean(cr["block"][sub][:, (H >= lo) & (H < hi)]))
                     for b, (lo, hi) in BANDS.items()}
            out[f"{k}_{v}"] = dict(rel=rv, se=se, bands=bands, cases=int(len(cr[k][sub])))
            log(f"{k} {v} ({len(cr[k][sub])} cases): CRPS block {base:.4f} rel {rv * 100:+.3f} % (se {se * 100:.3f} %)  "
                + "  ".join(f"{b} {q * 100:+.3f} %" for b, q in bands.items()))
            if k == "batch1":
                ok &= abs(rv) <= GATE
    p06 = lat[1] > BUDGET_MS
    res = dict(cases=int(len(keep)), batch1_cases=nb, gate=GATE, latency_ms=lat, out=out,
               verdict="PASS" if ok else "FAIL", p06_worth_it=bool(p06))
    with open(os.path.join("data/kit/v3", TAG + ".json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    log(f"RESULT s2.04 batch-1 vs block-199 ({nb} cases): {res['verdict']}; n=1 latency {lat[1]:.0f} ms vs budget "
        f"{BUDGET_MS:.0f} ms -> P-06 {'worth building' if p06 else 'not worth building, keep the padding'}")


if __name__ == "__main__":
    main()
