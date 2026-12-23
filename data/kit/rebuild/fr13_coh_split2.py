"""0mf variant 2 (2026-12-11), coherence step 1, model side: as variant 1 (fr13_coh_split.py, same laws, days, seeds, judge),
but re-tie only the MEMBER ANOMALY of the fine residual; the per-date ensemble-mean residual of each hour is kept as is.

Why: variant 1 mixed whole residuals r_j[perm_j] with Cholesky rows whose coefficients sum to > 1, so the per-date ensemble-mean
residual (common to all members, ~2-6 % of the 0-1 km residual variance) was amplified and stayed fully coherent across hours.
On one date this left lag 120 min at 0.23 against the law 0.15 (diagnosed 2026-12-11).

PASS (set before the run, same as variant 1): |model - DEV truth 16-18 UTC| <= 0.10 at every lag in the judged bands
0-1 and 1-2 km, both seed sets.

  python -W ignore data/kit/rebuild/fr13_coh_split2.py check
  python -W ignore data/kit/rebuild/fr13_coh_split2.py run > data/kit/rebuild/fr13_coh_split2.log
"""
import importlib.util
import os
import sys

import numpy as np

sys.path.insert(0, ".")
HERE = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("cs", os.path.join(HERE, "fr13_coh_split.py"))
cs = importlib.util.module_from_spec(_s); _s.loader.exec_module(cs)
cw, fd = cs.cw, cs.fd


def retie(X, H, laws, rng):
    """Like cs.retie, but the mixed part is the member anomaly; each hour keeps its own ensemble-mean residual."""
    K, n = len(X), X[0].shape[0]
    D = np.nan_to_num(fd.residual(H, np.eye(len(H)))).T
    Dp = np.linalg.pinv(D, rcond=1e-8)
    R = [x @ D.T for x in X]
    M = [r.mean(0, keepdims=True) for r in R]
    Ri = [(r - m)[rng.permutation(n)] for r, m in zip(R, M)]
    T = [np.repeat(m, n, 0) for m in M]
    for b, g in enumerate(cw.band_of(H)):
        L = cs.chol(laws[b], cw.OFFS)
        for k in range(K):
            for j in range(k + 1):
                T[k][:, g] += L[k, j] * Ri[j][:, g]
    return [x + (t - r) @ Dp.T for x, t, r in zip(X, T, R)]


def check():
    cs.check()                                   # variant 1 checks still hold for the shared pieces
    H = np.array([100.0, 150, 200, 300, 500, 750, 1000, 1250, 1500, 2000]); rng = np.random.default_rng(0)
    n = 4000; common = rng.normal(size=(1, H.size)).cumsum(1) * 3.0
    X = [common + rng.normal(size=(n, H.size)).cumsum(1) for _ in cw.OFFS]
    Y = retie(X, H, [(30.0, 0.0, 0.0)] * 3, np.random.default_rng(1))
    for x, y in zip(X, Y):                        # ensemble-mean residual per hour unchanged
        assert np.allclose(fd.residual(H, x).mean(0), fd.residual(H, y).mean(0), atol=1e-8)
    a0, a1 = [fd.residual(H, y) - fd.residual(H, y).mean(0) for y in Y[:2]]
    c = np.corrcoef(a0[:, 3], a1[:, 3])[0, 1]; assert abs(c) < 0.06, c   # anomalies re-tied to law 0
    print("check ok")


if __name__ == "__main__":
    cs.retie = retie                             # cs.model looks retie up in its own module
    if sys.argv[1:2] == ["check"]:
        check()
    else:
        sys.argv = [sys.argv[0]] + sys.argv[1:]
        import argparse
        ap = argparse.ArgumentParser()
        ap.add_argument("cmd", choices=["run"])
        ap.add_argument("--per-year", type=int, default=60)
        ap.add_argument("--n", type=int, default=512)
        ap.add_argument("--max-days", type=int, default=0)
        cs.run(ap.parse_args())
