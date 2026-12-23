"""Final combination block I (flight part): the chosen flight stack end-to-end through tempest_arknet.api.monte_carlo.

Chosen (0n0): realism="flight" (sub-grid raw wind) + subgrid_t=True (shear-sheet T' < 10 km); fly with Dryden high-pass 20 m
and l_blend="pbl" in the engine (not part of this API call). Each case and seed runs twice, realism="tables" and the chosen
stack, same seed, so the difference is exactly the added layers. DEV 2022-23 times only; mode is what the API picks.

Rule (set before): every case x seed (6 cases x 3 seeds):
  all outputs finite; quality flags of both layers present; p identical to tables (T' and sub-grid wind never move p);
  T diff zero at >= 10 km AGL; u, v diff zero above 18 km AGL; rho change p99 < 0.5 %;
  pooled over cases per seed: T' rms 0-2 km and 2-10 km AGL within 25 % of subgrid.T_A, u' rms 2-10 km > 0.
PASS = all hold on all 3 seeds.

  python -W ignore data/kit/rebuild/fc_e2e_flight.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
from tempest_arknet import api, subgrid as sg  # noqa: E402

CASES = [("midland", 31.95, -102.19, 870.0, "2022-06-15T12:00Z"), ("spaceport", 32.99, -106.97, 1400.0, "2022-10-04T18:00Z"),
         ("capecan", 28.48, -80.58, 3.0, "2023-01-20T12:00Z"), ("vandenberg", 34.74, -120.57, 120.0, "2023-04-11T00:00Z"),
         ("kiruna", 67.89, 21.10, 400.0, "2022-02-08T12:00Z"), ("woomera", -31.20, 136.82, 160.0, "2023-08-02T06:00Z")]
SEEDS = (0, 1, 2)
N = 20


def one(site, when, seed):
    t = api.monte_carlo(site, when, n=N, step_m=50, seed=seed).runs
    f = api.monte_carlo(site, when, n=N, step_m=50, seed=seed, realism="flight", subgrid_t=True)
    q = f.info["quality"]; f = f.runs
    agl = f["alt_m"].to_numpy() - site.elev_m
    dT = f["temp"].to_numpy() - t["temp"].to_numpy(); du = f["u"].to_numpy() - t["u"].to_numpy()
    dv = f["v"].to_numpy() - t["v"].to_numpy()
    bad = []
    if not np.isfinite(f[["temp", "p", "rho", "u", "v", "sos"]].to_numpy()).all():
        bad.append("non-finite")
    if not {"subgrid-wind-gx21raw-statistical-not-model-output", "subgrid-temp-0m9-shear-sheet-below-10km-statistical-not-model-output"} <= set(q):
        bad.append("flags")
    if not np.array_equal(f["p"].to_numpy(), t["p"].to_numpy()):
        bad.append("p moved")
    if np.abs(dT[agl >= sg.T_TOP]).max(initial=0) > 0:
        bad.append("T' above 10 km")
    if max(np.abs(du[agl > 18000]).max(initial=0), np.abs(dv[agl > 18000]).max(initial=0)) > 0:
        bad.append("wind above 18 km")
    if np.quantile(np.abs(f["rho"].to_numpy() / t["rho"].to_numpy() - 1), 0.99) >= 0.005:
        bad.append("rho p99")
    return bad, dT, du, agl


def main():
    ok = True
    for seed in SEEDS:
        T0, T1, U1 = [], [], []
        for name, lat, lon, el, when in CASES:
            bad, dT, du, agl = one(api.LaunchSite(name, lat, lon, el), when, seed)
            T0.append(dT[(agl > 0) & (agl < 2000)]); T1.append(dT[(agl >= 2000) & (agl < 10000)]); U1.append(du[(agl >= 2000) & (agl < 10000)])
            print(f"seed {seed} {name} {when}: {'ok' if not bad else 'FAIL ' + ', '.join(bad)}", flush=True)
            ok &= not bad
        r0, r1, ru = (float(np.sqrt(np.mean(np.concatenate(x) ** 2))) for x in (T0, T1, U1))
        sok = abs(r0 / sg.T_A[0] - 1) < 0.25 and abs(r1 / sg.T_A[1] - 1) < 0.25 and ru > 0
        print(f"seed {seed}: T' rms 0-2 km {r0:.3f} K (fit {sg.T_A[0]}), 2-10 km {r1:.3f} K (fit {sg.T_A[1]}), u' rms 2-10 km {ru:.3f} m/s: "
              f"{'ok' if sok else 'FAIL'}", flush=True)
        ok &= sok
    print("RULE", "PASS" if ok else "FAIL")


if __name__ == "__main__":
    main()
