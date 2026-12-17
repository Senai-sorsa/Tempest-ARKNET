"""V3-22 (0ph): 3-sigma Max-Q q-alpha from the global sampler by importance sampling (tempest_arknet.certify.subspace_is).

8 site-times (public launch-site coordinates, DEV 2022-23 dates). Per site:
  (a) fidelity of the pointwise FrozenMap: 20 blocks (3980) of fresh codes through sample() and through the map;
      q-alpha p50 / p95 / p99 relative difference and the same-code correlation.
  (b) reference tail: 2 x 200k map draws; threshold = 99.87 % quantile of the first half, pf_ref from the second half.
  (c) per-head 1-D subspace IS (certify.subspace_is, 2000 pilot + 8000 codes; iCE-vMFN collapsed, 0ph) on 10 seeds:
      bias pf_is / pf_ref - 1 and variance reduction per member draw
      VR = [pf_ref (1 - pf_ref) / mean samples] / var(pf_ice).
Decision rule (set before the run, V3_WORKPLAN V3-22): PASS if, as medians over the sites, (a) |rel diff| <= 3 % at
p50 / p95 and <= 5 % at p99 with corr >= 0.95, (c) |bias| <= 0.20 and VR >= 5. PASS -> tempest_arknet.certify is the
route for 3-sigma load numbers (new API, no default changes); FAIL -> diagnose and vary (n per level, delta).

Run: PYTHONPATH=. python -I scripts/global/v3_22_qalpha_cert.py <repo> [--selfcheck] [--tag T]
"""
import json
import os
import sys
import time

import numpy as np

ROOT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "."
os.chdir(ROOT)
sys.path.insert(0, os.path.abspath("."))

from tempest_arknet import certify as C  # noqa: E402

OUT = "data/kit/v3"
TAG = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else "v3_22_qalpha_cert"
SITES = [("canaveral_feb", 28.5, -80.6, "2023-02-10 12:00"), ("canaveral_aug", 28.5, -80.6, "2022-08-15 18:00"),
         ("vandenberg_jan", 34.7, -120.6, "2023-01-20 18:00"), ("kourou_jun", 5.2, -52.8, "2022-06-05 12:00"),
         ("baikonur_jan", 45.9, 63.3, "2023-01-12 06:00"), ("tanegashima_mar", 30.4, 131.0, "2022-03-08 00:00"),
         ("wallops_dec", 37.9, -75.5, "2022-12-14 18:00"), ("sriharikota_jul", 13.7, 80.2, "2023-07-20 06:00")]
P3 = 0.00135
N_BLK, N_MC, N_SEED = 20, 200_000, 10


def draws(fm, resp, n, rng, chunk=20000):
    """n plain map draws -> (n,) responses, in chunks (RAM)."""
    return np.concatenate([resp(fm(rng.standard_normal((min(chunk, n - a), fm.d)))) for a in range(0, n, chunk)])


def selfcheck():
    from tempest.scoring.score import HEIGHTS
    nh = len(HEIGHTS)
    x = np.zeros((2, 179))
    x[:, 2 * nh:3 * nh] = 250.0
    x[:, 4 * nh], x[:, 4 * nh + 1] = 288.0, 101325.0
    x[1, :nh] = 30.0                                   # 30 m/s u at every height
    q, h = C.qalpha(x)
    assert q[0] == 0 and q[1] > 0 and 2000 <= h[1] <= 18000
    from tempest.calibrate.ice_vmfn import ice_vmfn
    from scipy.stats import norm
    pf, info = ice_vmfn(lambda u: 3.0 - u[:, 0], 5, n=1000, seed=1)
    assert abs(pf / norm.sf(3.0) - 1) < 0.3, pf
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
    from scipy.stats import chi2, norm
    from tempest.output.global_atmosphere import M_CAL, GlobalAtmosphere
    atm = GlobalAtmosphere(threads=4)
    resp = lambda x: C.qalpha(x)[0]  # noqa: E731
    res = {}
    for name, lat, lon, when in SITES:
        rng = np.random.default_rng([22, len(res)])
        fm = C.FrozenMap(atm, lat, lon, when)
        # (a) fidelity
        u = rng.standard_normal((N_BLK * M_CAL, fm.d))
        e, c = fm._noise(u, chi2, norm)
        xs, _ = atm.sample(lat, lon, when, N_BLK * M_CAL, 0, noise=(e, c))
        qs, qm = resp(xs.astype(np.float64)), resp(fm(u))
        fid = {f"p{p}": float(np.percentile(qm, p) / np.percentile(qs, p) - 1) for p in (50, 95, 99)}
        fid["corr"] = float(np.corrcoef(qs, qm)[0, 1])
        # (b) reference tail
        q1 = draws(fm, resp, N_MC, rng)
        thr = float(np.quantile(q1, 1 - P3))
        q2 = draws(fm, resp, N_MC, rng)
        pf_ref = float(np.mean(q2 > thr))
        # (c) importance sampling: per-head 1-D subspace IS (0ph; iCE-vMFN collapsed on the rough 40-d code map)
        fn = lambda uu: resp(fm.heads(uu).reshape(-1, 179)).reshape(len(uu), -1)  # noqa: E731
        pfs, ns, lev = [], [], []
        for s in range(N_SEED):
            pf, info = C.subspace_is(fn, fm.d, thr, n_pilot=2000, n=8000, alpha=0.1, deg=2, seed=s)
            pfs.append(pf), ns.append(info["samples"] * fm.heads(np.zeros((1, fm.d))).shape[1]), lev.append(float(np.mean(info["r2"])))
        pfs = np.array(pfs)
        bias = float(pfs.mean() / pf_ref - 1)
        vr = float((pf_ref * (1 - pf_ref) / np.mean(ns)) / max(pfs.var(ddof=1), 1e-300))
        res[name] = dict(monotone=fm.monotone, fidelity=fid, thr_kpa_deg=thr, pf_ref=pf_ref, qa_p99=float(np.quantile(q1, 0.99)),
                         qa_p50=float(np.median(q1)), pf_ice=pfs.tolist(), samples_mean=float(np.mean(ns)),
                         r2_mean=float(np.mean(lev)), bias=bias, vr=vr)
        log(f"{name}: monotone {fm.monotone:.2f}; fid p50 {fid['p50']:+.3f} p95 {fid['p95']:+.3f} p99 {fid['p99']:+.3f} r {fid['corr']:.3f}; "
            f"3-sigma q-alpha {thr:.1f} kPa deg (p50 {np.median(q1):.1f}, p99 {np.quantile(q1, 0.99):.1f}); pf_ref {pf_ref:.5f}; "
            f"IS mean {pfs.mean():.5f} bias {bias:+.3f} VR {vr:.1f} at {np.mean(ns):.0f} member draws, R2 {np.mean(lev):.2f}")
    med = lambda k, f=lambda r: r: float(np.median([f(r)[k] for r in res.values()]))  # noqa: E731
    summ = dict(fid_p50=float(np.median([abs(r["fidelity"]["p50"]) for r in res.values()])),
                fid_p95=float(np.median([abs(r["fidelity"]["p95"]) for r in res.values()])),
                fid_p99=float(np.median([abs(r["fidelity"]["p99"]) for r in res.values()])),
                corr=med("corr", lambda r: r["fidelity"]), bias=float(np.median([abs(r["bias"]) for r in res.values()])),
                vr=med("vr"))
    ok_a = summ["fid_p50"] <= 0.03 and summ["fid_p95"] <= 0.03 and summ["fid_p99"] <= 0.05 and summ["corr"] >= 0.95
    ok_c = summ["bias"] <= 0.20 and summ["vr"] >= 5
    out = dict(sites=res, summary=summ, pass_fidelity=bool(ok_a), pass_ice=bool(ok_c), PASS=bool(ok_a and ok_c),
               model=dict(V_MAXQ=C.V_MAXQ, H_MAXQ=C.H_MAXQ, SPEED_EXP=C.SPEED_EXP, band=C.QA_BAND))
    log("RESULT " + json.dumps(out))
    with open(os.path.join(OUT, f"{TAG}.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    log(f"DONE median |fid| p50 {summ['fid_p50']:.3f} p95 {summ['fid_p95']:.3f} p99 {summ['fid_p99']:.3f} r {summ['corr']:.3f}; "
        f"|bias| {summ['bias']:.3f} VR {summ['vr']:.1f}; PASS {ok_a and ok_c} (fidelity {ok_a}, iCE {ok_c})")


if __name__ == "__main__":
    main()
