"""V3 s2.05: shipping CI gate (V3_SHIPPING_GATE.md checks 2, 3 and 4) on the served bundle.

  3. bundle size: apparent bytes of every file under the bundle folder (du -sb) < 75,000,000 (decimal bytes), hard;
  2. latency: 4 threads (OMP / MKL / OPENBLAS / NUMEXPR set before numpy loads), warm, M = 100, P95 over 50 runs of the
     shipped call tempest_arknet.api.profile 0-80 km (global path) < 250 ms, hard (target about 50 ms); GlobalAtmosphere.sample
     (0-18 km generator + calibration + blend) is logged alongside;
  4. M = 1 vs M = 100: member 0 of sample(n=100) equals sample(n=1), same seed, within 1e-6, hard.
Exit code 1 if a hard check fails (shipping stops). Writes data/kit/v3/<tag>.log / .json (never overwritten); --nolog (tests)
prints only.

    python scripts/global/v3_s205_ship_gate.py [--tag s205] [--runs 50] [--nolog] [--selfcheck] [--flight-arm dev_model | --no-flight]
V3 s1.189 (a): with a log, the landing and peak-load tables (v3_flight_tables.py) are printed after the checks, report only.
"""
import os
import sys

for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_k] = "4"                                   # before numpy / onnxruntime load
import json  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT]
os.chdir(ROOT)

TAG = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else "s205"
RUNS = int(sys.argv[sys.argv.index("--runs") + 1]) if "--runs" in sys.argv else 50
NOLOG = "--nolog" in sys.argv
BUNDLE = sys.argv[sys.argv.index("--bundle") + 1] if "--bundle" in sys.argv else "models/global/bundle_v3"
LOG = os.path.join("data/kit/v3", TAG + ".log")
MAX_BYTES = 75_000_000
MAX_MS = 250.0
TARGET_MS = 50.0


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    if not NOLOG:
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write(s + "\n")


def bundle_bytes(path):
    """Apparent size of every regular file under path (du -sb without the directory entries)."""
    return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(path) for f in fs)


def p95_ms(fn, runs, warm=3):
    for _ in range(warm):
        fn(0)
    ts = []
    for k in range(runs):
        t0 = time.perf_counter()
        fn(k)
        ts.append(time.perf_counter() - t0)
    return float(np.percentile(ts, 95) * 1000), float(np.median(ts) * 1000)


def selfcheck(tmp):
    os.makedirs(os.path.join(tmp, "a"), exist_ok=True)
    for name, nb in (("x.bin", 10), ("a/y.bin", 7)):
        with open(os.path.join(tmp, name), "wb") as fh:
            fh.write(b"\0" * nb)
    assert bundle_bytes(tmp) == 17
    p, m = p95_ms(lambda k: None, 5, warm=0)
    assert 0 <= m <= p < 50
    print("selfcheck ok")


def main():
    if "--selfcheck" in sys.argv:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            selfcheck(tmp)
        return 0
    if not NOLOG and os.path.exists(LOG):
        raise SystemExit(f"{LOG} exists: pick a new --tag (logs are never overwritten)")
    import pandas as pd
    import tempest_arknet as ta
    from tempest.output.global_atmosphere import GlobalAtmosphere
    from tempest_arknet import api

    res, ok = {}, True
    nb = bundle_bytes(BUNDLE)
    res["bundle_bytes"] = nb
    ok &= nb < MAX_BYTES
    log(f"check 3 bundle size {BUNDLE}: {nb:,} bytes (cap {MAX_BYTES:,}) {'ok' if nb < MAX_BYTES else 'FAIL'}")

    site = ta.LaunchSite("probe", -25.0, 135.0, 300.0)
    when = pd.Timestamp("2023-07-01 12:00", tz="UTC")
    p95, med = p95_ms(lambda k: api.profile(site, when, top_m=80000, n=100, seed=k), RUNS)
    res["profile_0_80km_ms"] = dict(p95=p95, median=med, runs=RUNS)
    ok &= p95 < MAX_MS
    log(f"check 2 latency api.profile 0-80 km M=100, 4 threads, {RUNS} warm runs: P95 {p95:.1f} ms, median {med:.1f} ms "
        f"(hard {MAX_MS:.0f}, target {TARGET_MS:.0f}) {'ok' if p95 < MAX_MS else 'FAIL'}")
    ga = GlobalAtmosphere(BUNDLE)
    p95g, medg = p95_ms(lambda k: ga.sample(-25.0, 135.0, "2023-07-01 12:00", 100, seed=k), RUNS)
    res["sample_0_18km_ms"] = dict(p95=p95g, median=medg, runs=RUNS)
    log(f"  logged: GlobalAtmosphere.sample 0-18 km M=100: P95 {p95g:.1f} ms, median {medg:.1f} ms")

    a = ga.sample(-25.0, 135.0, "2023-07-01 12:00", 100, seed=7)[0][0]
    b = ga.sample(-25.0, 135.0, "2023-07-01 12:00", 1, seed=7)[0][0]
    d = float(np.nanmax(np.abs(a.astype(np.float64) - b))) if np.isfinite(a).any() else float("nan")
    same = bool(np.array_equal(np.isnan(a), np.isnan(b)) and d <= 1e-6)
    res["m1_vs_m100_max_abs"] = d
    ok &= same
    log(f"check 4 member 0 of M=100 vs M=1 (seed 7): max |diff| {d:.2e}, NaN pattern equal {np.array_equal(np.isnan(a), np.isnan(b))} "
        f"{'ok' if same else 'FAIL'}")
    res["verdict"] = "PASS" if ok else "FAIL"
    if not NOLOG and "--no-flight" not in sys.argv:   # V3 s1.189 (a): report only, never changes the verdict
        arm = sys.argv[sys.argv.index("--flight-arm") + 1] if "--flight-arm" in sys.argv else "dev_model"
        log(f"report only (s1.189 a): flight tables of bench file data/kit/rebuild/{arm}.npz, DEV 2022-23 balloons "
            "(dev_model = the bundle_v3 bench; pass --flight-arm for another 0-18 km bundle's bench file)")
        try:
            sys.path[:0] = [os.path.join(ROOT, "scripts", "global")]
            import v3_flight_tables as FT
            res["flight_tables"] = FT.tables([arm], log)
        except Exception as e:   # noqa: BLE001  report only
            log(f"  flight tables skipped: {type(e).__name__}: {e}")
    if not NOLOG:
        with open(os.path.join("data/kit/v3", TAG + ".json"), "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1)
    log(f"RESULT s2.05 shipping gate: {res['verdict']}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
