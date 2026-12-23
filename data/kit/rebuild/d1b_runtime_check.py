"""D1b check (2026-12-10, MASTER_PLAN 0ky): the opt-in runtime (tempest/output/stack_atmosphere.py) against the bench.
Rule (set before): on 20 DEV 2022-23 cases (seeded pick), runtime raw == bench model file (gx22k_tfade3_s100.npz) and runtime final
(fed the bench's clim bank rows) == stack_cm1c.with_cm1c, both max |diff| <= 1e-3 (m/s, K); shrink / mix equal rv1_vshrink.shrink /
cm1c_profile.build exactly on random input; a case without a station returns final == raw. Read-only; GPU as the bench ran.
    PYTHONPATH=. python -u data/kit/rebuild/d1b_runtime_check.py [model [bundle_dir]]"""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import rebuild_bench as RB
import rv1_vshrink as R1
import cm1c_profile as CP
import stack_cm1c as SC
from tempest.output import stack_atmosphere as SA

MODEL, TOL = (sys.argv[1] if len(sys.argv) > 1 else "gx22k_tfade3_s100"), 1e-3   # opt-in (0oh): [model [bundle_dir]]
BUNDLE = os.path.join(ROOT, "models", "global", sys.argv[2]) if len(sys.argv) > 2 else SA.DEFAULT


def selfcheck():
    r = np.random.default_rng(5)
    X = {v: r.normal(size=(4, 100, 44)) for v in SA.VARS}; C = {v: r.normal(size=(4, 100, 44)) for v in SA.VARS}
    C["u"][2, 8:] = np.nan; C["T"][2, 8:] = np.nan
    k = r.uniform(0.4, 1.2, 44); cm = r.normal(size=(4, 44))
    assert np.array_equal(SA.shrink(X["u"], cm, k), R1.shrink(X["u"], cm, k))
    for w in (0.0, 0.85, 1.0):
        a, b = SA.mix(X, C, w), CP.build(X, C, {v: w for v in SA.VARS})
        assert all(np.array_equal(a[v], b[v], equal_nan=True) for v in SA.VARS), w
    print("selfcheck ok (shrink, mix == bench)")


def main():
    selfcheck()
    c, _, _, cl = RB.load()
    dev = np.flatnonzero(c.year.isin([2022, 2023]).to_numpy()); assert not c.year.iloc[dev].isin([2024, 2025, 2026]).any()
    idx = np.sort(np.random.default_rng(0).choice(dev, 20, replace=False))
    bench_raw = RB.load_model(MODEL, c)
    bench_fin = SC.with_cm1c(MODEL, c, cl)
    sa = SA.StackAtmosphere(BUNDLE)
    fin, raw = sa.profiles(c.iloc[idx], seeds=idx, clim={v: cl[v][idx] for v in SA.VARS})
    d_raw = max(float(np.nanmax(np.abs(raw[v] - bench_raw[v][idx]))) for v in SA.VARS)
    d_fin = max(float(np.nanmax(np.abs(fin[v] - bench_fin[v][idx]))) for v in SA.VARS)
    nan_ok = all(np.array_equal(np.isnan(fin[v]), np.isnan(bench_fin[v][idx])) for v in SA.VARS)
    one = c.iloc[idx[:1]].drop(columns="station")
    f1, r1 = sa.profiles(one, seeds=idx[:1])
    nost = all(np.array_equal(f1[v], r1[v]) for v in SA.VARS)
    print(f"20 DEV cases {sorted(set(c.station.iloc[idx]))[:5]}...: max |runtime raw - bench| {d_raw:.2e}, max |runtime final - bench stack| "
          f"{d_fin:.2e}, NaN pattern equal {nan_ok}; no-station case final == raw {nost}")
    ok = d_raw <= TOL and d_fin <= TOL and nan_ok and nost
    print(f"RULE {'PASS' if ok else 'FAIL'}")


if __name__ == "__main__":
    main()
