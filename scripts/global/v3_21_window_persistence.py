"""V3-21 (0pf): launch-window persistence at ~24 h. Does the chained code exp(-|dt| / 57 h) carry the right memory?

The corridor launch window (Corridor(launch_s=...)) and the sampler's chain mode carry member i forward in time with
eps(t1) = rho eps(t0) + sqrt(1 - rho^2) fresh, rho = exp(-dt / tau), tau = CHAIN_TAU_H = 57 h (H9a, IGRA 6 / 12 h lags).
Hold-and-recycle questions (P(go at t1 | no-go at t0)) depend on that memory. Test it on the ERA5 store at the next
store time (~24 h, DEV 2022-23): the truth's normal-score PIT at t0 and t1 (its rank in each ensemble) should be as
correlated as a member's own normal-score rank is across the chain. Arms: tau in TAUS (same codes, one draw per tau).

Statistic per (variable, height group): r = corr(Phi^-1(PIT_t0), Phi^-1(PIT_t1)) over cases (truth) or over members
(model, averaged over cases). Decision rule (set before the run, V3_WORKPLAN V3-21): pooled over u, v, T and the three
height groups, err(tau) = mean |r_model(tau) - r_truth|. tau = 57 h is kept if r_truth's bootstrap CI covers r_model(57)
pooled, or err(57) is within 0.02 of the best arm; else the best arm goes in as an opt-in (CHAIN_TAU_H stays).

Run: PYTHONPATH=. python -I scripts/global/v3_21_window_persistence.py <repo> [--selfcheck] [--tag T]
"""
import json
import os
import sys
import time

import numpy as np
from scipy.stats import norm

ROOT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "."
os.chdir(ROOT)
sys.path.insert(0, os.path.abspath("."))
sys.path.insert(0, os.path.abspath("scripts/global"))

import v3_20_corridor as base  # noqa: E402
from tempest.scoring.score import HEIGHTS  # noqa: E402

OUT = "data/kit/v3"
TAG = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else "v3_21_window_persistence"
TAUS = [24.0, 36.0, 57.0, 90.0, 150.0]
NPTS, NPAIR = 120, 6
NH = len(HEIGHTS)
GROUPS = {"0-2km": HEIGHTS <= 2000, "2-10km": (HEIGHTS > 2000) & (HEIGHTS <= 10000), "10-18km": HEIGHTS > 10000}
VARS = ["u", "v", "T", "RH"]


def ns_rank(ens, y, rng):
    """Normal score of y's rank in ens (M, F), ties broken at random -> (F,), NaN where y is NaN."""
    M = len(ens)
    below = (ens < y).sum(0)
    ties = (ens == y).sum(0)
    r = below + rng.uniform(0, 1, y.shape) * (ties + 1)
    out = norm.ppf(r / (M + 1))
    return np.where(np.isfinite(y), out, np.nan)


def member_ns(ens):
    """Normal score of each member's rank in its own ensemble -> (M, F)."""
    M = len(ens)
    r = ens.argsort(0, kind="stable").argsort(0, kind="stable") + 1
    return norm.ppf(r / (M + 1))


def corr_cols(a, b):
    """Column-wise Pearson correlation of (N, F) arrays, NaN rows dropped per column."""
    ok = np.isfinite(a) & np.isfinite(b)
    a, b = np.where(ok, a, np.nan), np.where(ok, b, np.nan)
    a = a - np.nanmean(a, 0)
    b = b - np.nanmean(b, 0)
    return np.nansum(a * b, 0) / np.sqrt(np.nansum(a * a, 0) * np.nansum(b * b, 0))


def grouped(r):
    """(4 NH,) -> {var: {group: mean}}."""
    r = r.reshape(4, NH)
    return {v: {g: float(np.nanmean(r[i, m])) for g, m in GROUPS.items()} for i, v in enumerate(VARS)}


def pooled(g):
    return float(np.mean([g[v][k] for v in ("u", "v", "T") for k in GROUPS]))


def selfcheck():
    rng = np.random.default_rng(0)
    ens = rng.standard_normal((200, 3))
    assert np.allclose(member_ns(ens).mean(0), 0, atol=1e-9)
    a = rng.standard_normal((4000, 2))
    b = 0.6 * a + 0.8 * rng.standard_normal((4000, 2))
    assert np.allclose(corr_cols(a, b), 0.6, atol=0.04)
    y = np.array([10.0, -10.0, np.nan])
    s = ns_rank(ens, y, rng)
    assert s[0] > 2 and s[1] < -2 and np.isnan(s[2])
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
    log(f"taus {TAUS}, {NPTS} points x {NPAIR} next-time pairs, DEV 2022-23")
    pts = base.gs.points()
    gen = base.Gen()
    rng = np.random.default_rng(21)
    cand = np.flatnonzero(np.abs(pts["lat"]) <= 80)
    idx = sorted(rng.choice(cand, NPTS, replace=False).tolist())
    x, times = base.load_truth([f"{y}-{m:02d}" for y in (2022, 2023) for m in range(1, 13)], idx)
    dth = (times[1:] - times[:-1]) / np.timedelta64(1, "h")
    okt = np.flatnonzero((dth >= 12) & (dth <= 36))
    log(f"store next-time gaps used: {len(okt)} of {len(dth)}, median {np.median(dth[okt]):.1f} h")
    tr0, tr1, dts = [], [], []
    mod = {t: [] for t in TAUS}
    for k, pi in enumerate(idx):
        for t_i in rng.choice(okt, NPAIR, replace=False):
            dt = float(dth[t_i])
            z, chi = gen.codes(rng, 2)
            e0 = gen(pts["lat"][pi], pts["lon"][pi], times[t_i], z[0], chi)
            y0, y1 = x[t_i, k].astype(np.float64), x[t_i + 1, k].astype(np.float64)
            tr0.append(ns_rank(e0, y0, rng))
            m0 = member_ns(e0)
            for tau in TAUS:
                rho = float(np.exp(-dt / tau))
                e1 = gen(pts["lat"][pi], pts["lon"][pi], times[t_i + 1],
                         (rho * z[0] + np.sqrt(1 - rho * rho) * z[1]).astype(np.float32), chi)
                mod[tau].append(corr_cols(m0, member_ns(e1)))
                if tau == 57.0:
                    tr1.append(ns_rank(e1, y1, rng))
            dts.append(dt)
        if k % 20 == 0:
            r_t = pooled(grouped(corr_cols(np.array(tr0), np.array(tr1))))
            log(f"point {k}/{NPTS}: truth r so far {r_t:.3f}, model r(57) {pooled(grouped(np.nanmean(mod[57.0], 0))):.3f}")
    tr0, tr1 = np.array(tr0), np.array(tr1)
    r_truth = grouped(corr_cols(tr0, tr1))
    boot = []
    for _ in range(400):
        s = rng.integers(len(tr0), size=len(tr0))
        boot.append(pooled(grouped(corr_cols(tr0[s], tr1[s]))))
    ci = [float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))]
    r_mod = {t: grouped(np.nanmean(mod[t], 0)) for t in TAUS}
    err = {t: float(np.mean([abs(r_mod[t][v][g] - r_truth[v][g]) for v in ("u", "v", "T") for g in GROUPS])) for t in TAUS}
    best = min(err, key=err.get)
    keep = (ci[0] <= pooled(r_mod[57.0]) <= ci[1]) or err[57.0] - err[best] <= 0.02
    res = dict(cases=len(tr0), dt_median_h=float(np.median(dts)), r_truth=r_truth, r_truth_pooled=pooled(r_truth), r_truth_ci=ci,
               r_model={str(t): r_mod[t] for t in TAUS}, r_model_pooled={str(t): pooled(r_mod[t]) for t in TAUS},
               err={str(t): err[t] for t in TAUS}, best_tau=best, keep_57=bool(keep))
    log("RESULT " + json.dumps(res))
    with open(os.path.join(OUT, f"{TAG}.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    log(f"DONE truth r {pooled(r_truth):.3f} CI {ci[0]:.3f}..{ci[1]:.3f}; model r " +
        " ".join(f"{t:g}h {pooled(r_mod[t]):.3f}" for t in TAUS) + f"; best tau {best:g} h; keep 57 h: {keep}")


if __name__ == "__main__":
    main()
