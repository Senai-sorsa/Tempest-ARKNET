"""0kz (2026-12-10): C3 leftover, Mode F compute timing (read-only, CPU).
The shipped global Mode F (tempest.output.global_forecast, models/global/modeF_v1) fetches a live IFS doc: a 2026 input,
which is locked, and the GRAM side of a forecast-mode race needs wgrib2 (E7, deferred). So this times only the Tempest
compute after the fetch: corrector (ONNX) + copula draw for n = 200, on a 2021 input profile (one bundle_v3 climate member
at the same place, 2021-07-15 12 UTC; the values do not change the cost). Reported next to the climate path
(GlobalAtmosphere.sample, same place / n) on the same machine.
Rule (set before): report ms/profile for both and the ratio Mode F / climate; no GRAM ratio (blocked by E7)."""
import time

import numpy as np

from tempest.output.global_atmosphere import GlobalAtmosphere
from tempest.output.global_forecast import GlobalForecast, D, NH
from tempest.forecast.modeF_global_eval import lead_bin_index

PLACES = [(31.0, -103.7), (5.2, -52.8), (-75.0, 0.0), (52.0, 13.0), (35.7, 139.7)]
N, REP = 200, 5
T = np.datetime64("2021-07-15T12", "h")


def best(f):
    ts = []
    for _ in range(REP):
        t0 = time.perf_counter(); f(); ts.append(time.perf_counter() - t0)
    return min(ts)


def mf_compute(gf, fc, lat, lon, lead_h, seed):
    mu, sd = gf.correct(fc, lat, lon, 0.0, T, lead_h)
    rng = np.random.default_rng(seed)
    b = int(lead_bin_index(np.array([round(lead_h / 24)]))[0])
    z = rng.standard_normal((N, D)) @ gf.chol[b].T
    return (fc + mu + sd * z).astype(np.float32)


ga, gf = GlobalAtmosphere(), GlobalForecast()
assert NH * 4 == D
tc, tm = [], []
for lat, lon in PLACES:
    x, _ = ga.sample(lat, lon, "2021-07-15 12:00", n=N, seed=1)
    fc = x[0, :D].astype(np.float32)
    assert np.isfinite(fc).all()
    y = mf_compute(gf, fc, lat, lon, 72.0, 1)
    assert y.shape == (N, D) and np.isfinite(y).all()                       # self-check: the timed path gives full profiles
    tc.append(best(lambda: ga.sample(lat, lon, "2021-07-15 12:00", n=N, seed=1)))
    tm.append(np.mean([best(lambda: mf_compute(gf, fc, lat, lon, L, 1)) for L in (24.0, 120.0, 240.0)]))
    print(f"{lat:6.1f} {lon:7.1f}: climate {1e3 * tc[-1] / N:.3f} ms/profile, Mode F compute {1e3 * tm[-1] / N:.3f} ms/profile")
c, m = 1e3 * np.mean(tc) / N, 1e3 * np.mean(tm) / N
print(f"mean: climate {c:.3f} ms/profile, Mode F compute {m:.3f} ms/profile, ratio Mode F / climate {m / c:.2f}")
print("no GRAM ratio: the forecast-mode GRAM run needs wgrib2 (E7, deferred); live fetch time not included (2026 input, locked)")
