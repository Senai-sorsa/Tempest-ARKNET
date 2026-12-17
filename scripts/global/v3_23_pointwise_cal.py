"""V3-23 (0pi): the cost of pointwise calibration (lesson L1 of docs/plans/V3_FINAL_PLAN.md).

The served sampler calibrates in blocks of M_CAL = 199 members. Each block's spread map uses that block's own median and
5-95 % width, so a member depends on the other 198 codes. That breaks bit-for-bit code reuse in importance sampling,
frozen maps and the 4D chain. The pointwise alternative is tempest_arknet.certify.FrozenMap: one reference block per
place and time fixes a monotone raw -> final transfer per column, and after that every code maps to a member alone.

Question for the rebuild: how much CRPS / coverage does the pointwise form cost vs the block form?

DEV 2022-23 ERA5 store, 120 points (|lat| <= 80), 3 random store times each (360 cases), u v T RH x 44 heights:
  B  block (served): sample() with 199 fresh codes.
  P  pointwise: FrozenMap from a reference block (seed 0 codes), then fm(u) on 199 other fresh codes.
  B2 block again with a second set of fresh codes (noise floor: B vs B2 shows the Monte Carlo spread).
Per case and column: ensemble CRPS and 90 % central-interval hit. Aggregated per variable x height group
(0-2, 2-10, 10-18 km).
Decision rule (set before the run, V3_WORKPLAN V3-23): pointwise is acceptable for the rebuild (and as the route for
IS / 4D tools today) if in every variable x group cell the CRPS change P / B - 1 <= +0.5 % (or its bootstrap CI includes
0) and |cov90(P) - cov90(B)| <= 0.02. Otherwise the rebuild needs in-model calibration (C1 as designed: a pointwise
per-member spline trained in), not a frozen transfer.

V3-23b: --nref k pools k reference blocks in the FrozenMap transfer (smoother; same rule).

Run: PYTHONPATH=. python -I scripts/global/v3_23_pointwise_cal.py <repo> [--selfcheck] [--tag T] [--nref k]
"""
import json
import os
import sys
import time

import numpy as np

ROOT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "."
os.chdir(ROOT)
sys.path.insert(0, os.path.abspath("."))
sys.path.insert(0, os.path.abspath("scripts/global"))

import v3_20_corridor as base  # noqa: E402
import v3_21_window_persistence as w21  # noqa: E402

OUT = "data/kit/v3"
TAG = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else "v3_23_pointwise_cal"
N_PTS, N_T = 120, 3
N_REF = int(sys.argv[sys.argv.index("--nref") + 1]) if "--nref" in sys.argv else 1   # V3-23b: reference blocks pooled in the transfer
NH = base.NH


def crps_ens(ens, y):
    """ens (M, F), y (F,) -> (F,) CRPS (NaN where y is NaN), sorted-member formula."""
    M = len(ens)
    s = np.sort(ens, 0)
    a = np.abs(s - y[None]).mean(0)
    w = (2 * np.arange(1, M + 1) - M - 1)[:, None]
    b = (w * s).sum(0) / (M * M)
    return np.where(np.isfinite(y), a - b, np.nan)


def hit90(ens, y):
    lo, hi = np.quantile(ens, [0.05, 0.95], axis=0)
    return np.where(np.isfinite(y), ((y >= lo) & (y <= hi)).astype(float), np.nan)


def cell(v):
    """(cases, 4 NH) -> {var: {group: (cases,) per-case mean}}."""
    v = v.reshape(len(v), 4, NH)
    return {var: {g: np.nanmean(v[:, i][:, m], 1) for g, m in w21.GROUPS.items()} for i, var in enumerate(w21.VARS)}


def selfcheck():
    rng = np.random.default_rng(0)
    ens = rng.standard_normal((4000, 2))
    c = crps_ens(ens, np.array([0.0, np.nan]))
    assert abs(c[0] - (np.sqrt(2) - 1) / np.sqrt(np.pi)) < 0.01 and np.isnan(c[1])   # CRPS of N(0,1) at 0 = 0.2337
    h = hit90(ens, np.array([0.0, 5.0]))
    assert h[0] == 1 and h[1] == 0 and np.isnan(hit90(ens, np.array([np.nan, 0.0]))[0])
    print("selfcheck ok")


def main():
    if "--selfcheck" in sys.argv:
        selfcheck()
        return
    selfcheck()
    path = os.path.join(OUT, f"{TAG}.log")
    if os.path.exists(path):
        raise SystemExit(f"{path} exists: new tag needed")
    fh = open(path, "w", encoding="utf-8")

    def log(s):
        line = f"{time.strftime('%H:%M:%S')} {s}"
        print(line, flush=True)
        fh.write(line + "\n")
        fh.flush()
    from tempest_arknet.certify import FrozenMap
    pts = base.gs.points()
    gen = base.Gen()
    g = gen.g
    rng = np.random.default_rng(23)
    cand = np.flatnonzero(np.abs(pts["lat"]) <= 80)
    idx = sorted(int(i) for i in rng.choice(cand, N_PTS, replace=False))
    months = [f"{y}-{m:02d}" for y in (2022, 2023) for m in range(1, 13)]
    t0 = time.time()
    x, times = base.load_truth(months, idx)
    log(f"truth {x.shape} in {time.time() - t0:.0f} s; n_ref {N_REF}")
    res = {k: dict(crps=[], hit=[]) for k in ("B", "P", "B2")}
    nc = 0
    for k, pi in enumerate(idx):
        for t in rng.choice(len(times), N_T, replace=False):
            y = x[t, k].astype(np.float64)
            lat, lon, when = float(pts["lat"][pi]), float(pts["lon"][pi]), str(times[t])
            fm = FrozenMap(g, lat, lon, when, n_ref=N_REF)
            arms = {}
            for name in ("B", "B2"):
                z, chi = gen.codes(rng, 1)
                arms[name] = gen(lat, lon, when, z[0], chi)
            u = rng.standard_normal((gen.m, fm.d))
            arms["P"] = fm(u)[:, :4 * NH]
            for name, e in arms.items():
                res[name]["crps"].append(crps_ens(e, y)), res[name]["hit"].append(hit90(e, y))
            nc += 1
            if nc % 30 == 0:
                log(f"case {nc}/{N_PTS * N_T}")
    agg = {a: {m: cell(np.array(v[m])) for m in ("crps", "hit")} for a, v in res.items()}
    brng = np.random.default_rng(1)
    rows, ok = {}, True
    for var in w21.VARS:
        for grp in w21.GROUPS:
            cb, cp, cb2 = (agg[a]["crps"][var][grp] for a in ("B", "P", "B2"))
            good = np.isfinite(cb) & np.isfinite(cp) & np.isfinite(cb2)
            cb, cp, cb2 = cb[good], cp[good], cb2[good]
            i = brng.integers(len(cb), size=(4000, len(cb)))
            rel = cp[i].mean(1) / cb[i].mean(1) - 1
            rel2 = cb2[i].mean(1) / cb[i].mean(1) - 1
            r = float(cp.mean() / cb.mean() - 1)
            ci = [float(np.quantile(rel, 0.025)), float(np.quantile(rel, 0.975))]
            cov = {a: float(np.nanmean(agg[a]["hit"][var][grp])) for a in ("B", "P", "B2")}
            pas = (r <= 0.005 or ci[0] <= 0 <= ci[1]) and abs(cov["P"] - cov["B"]) <= 0.02
            ok &= pas
            rows[f"{var} {grp}"] = dict(crps_B=float(cb.mean()), rel_P=r, ci_P=ci, rel_B2=float(cb2.mean() / cb.mean() - 1),
                                       ci_B2=[float(np.quantile(rel2, 0.025)), float(np.quantile(rel2, 0.975))], cov90=cov, pass_=bool(pas))
            log(f"{var:2s} {grp:7s}: CRPS B {cb.mean():.4f}  P/B {r:+.4f} [{ci[0]:+.4f}, {ci[1]:+.4f}]  B2/B {rows[f'{var} {grp}']['rel_B2']:+.4f}  "
                f"cov90 B {cov['B']:.3f} P {cov['P']:.3f} B2 {cov['B2']:.3f}  {'ok' if pas else 'MISS'}")
    out = dict(cases=nc, cells=rows, PASS=bool(ok))
    with open(os.path.join(OUT, f"{TAG}.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    log(f"DONE PASS {ok}")
    fh.close()


if __name__ == "__main__":
    main()
