"""0qv: re-fit the api F1a upper-T spread multiplier on <= 2021 truth, then judge it on DEV 2022-23.

0qu fired its rule: in the api (balloon_msis_f1a), the 90 % coverage is below 0.85 in every 10 km band on both DEV truth sets
(lidar 0.61-0.82, MLS 0.72-0.83; spread / skill 0.55-0.83). The k in the bundle (f1a_calib.py) was fit against
ERA5/MERRA-2 truth with analysis inputs. It does not see the api's balloon-chain inputs or the truth's own error.

fit   (<= 2021 only): NDACC lidar 2019-21 + 400 Aura MLS 2020-21 profiles (cache built here with f1a_mls_judge.collect).
      api.monte_carlo, extension balloon_msis_f1a, n 48, seed 0. Per band, m = the CRPS-minimising scale of the draws about
      their mean (grid 0.80-3.00, mean over both truth sets). The T row of k is multiplied by m, interpolated on the band
      centres. -> --k-out JSON (for f1a_export_api.py --sd-scale).
judge (DEV 2022-23, the 0qs cases): balloon_msis_f1a with bundle --b0 (v1) vs --b1 (v2, new k), n 48, MC seeds 0 and 1.

Rule (set before, V3_WORKPLAN 0qv): PASS = on both truth sets and both seeds, v2 - v1 36-70 km T CRPS has a 95 % CI upper
bound < 0, no 10 km band worse by > 1 %, and |coverage - 0.90| smaller in >= 3 of 4 bands on both sets. PASS -> flip
upper_f1a.BUNDLE to v2 with a test; else keep v1.

    PYTHONPATH=. python scripts/global/f1a_api_spread_fit.py fit --out data/kit/v3/f1a/spread_fit_0qv.json \
        --k-out data/kit/v3/f1a/f1a_s23_e_lst_sdk_api_0qv.json
    PYTHONPATH=. python scripts/global/f1a_api_spread_fit.py judge --b1 models/global/f1a_api_v2 --out data/kit/v3/f1a/spread_judge_0qv.json
"""
import argparse
import importlib.util
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
BANDS = ((36_000, 46_000), (46_000, 56_000), (56_000, 66_000), (66_000, 76_000))
GRID = np.round(np.arange(0.80, 3.001, 0.05), 2)
K_IN = "data/kit/v3/f1a/f1a_s23_e_lst_sdk_2021.json"


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


AJ = _mod("f1a_api_judge")


def rescale(x, m):
    mu = x.mean(0, keepdims=True)
    return mu + m * (x - mu)


def band_mask(zo, b):
    return (zo >= b[0]) & (zo <= b[1])


def k_multiplier(zo, m_band):
    """band m -> per-level multiplier: linear on the band centres, flat beyond the end centres."""
    zc = np.array([0.5 * (b[0] + b[1]) for b in BANDS])
    return np.interp(zo, zc, np.asarray(m_band, float))


def lidar_cases(path, zo, y0, y1):
    LJ = AJ._mod("f1a_lidar_judge")
    lid = LJ.L.load_lidar(path)
    out = []
    for i in np.flatnonzero((lid["year"] >= y0) & (lid["year"] <= y1)):
        g = LJ.lidar_on_gph(lid["z"][lid["s"][i]:lid["e"][i]], lid["T"][lid["s"][i]:lid["e"][i]], zo)
        if np.isfinite(g).sum() < 5:
            continue
        t = pd.Timestamp(lid["time"][i].astype("datetime64[s]"))
        out.append(("lidar:" + str(lid["site"][i]), float(lid["lat"][i]), float(((lid["lon"][i] + 180.0) % 360.0) - 180.0), t, g))
    return out


def fit_mls_cache(path):
    if not os.path.exists(path):
        J = AJ._mod("f1a_mls_judge")
        from tempest.output.upper_msis import column
        Cm = np.load("data/kit/v3/e12/e12e_mls_v3_clim.npz")["T"].astype(float)
        c = J.collect("data/raw/sat_d8/mls", "data/raw/merra2_d6", [2020, 2021], 150, 31, lambda z, la, lo, t: column(z, la, lo, t), Cm)
        np.savez_compressed(path, **c, years=np.array([2020, 2021]))
    with np.load(path) as z:
        assert int(z["year"].max()) <= 2021, "fit cache must be <= 2021"
    return path


def draws(api, uf, zo, case, n, seed):
    src, la, lo, t, y = case
    mc = api.monte_carlo(api.LaunchSite("fit", la, lo, 0.0), t, tz="UTC", n=n, seed=seed, top_m=80_000, step_m=1000,
                         extension="balloon_msis_f1a")
    alt = mc.mean["alt_m"].to_numpy()
    return np.array([np.interp(uf.geometric(zo), alt, r) for r in mc.values("temp")])


def run(api, uf, zo, cases, n, seed, tag):
    X, Y, S = [], [], []
    t0 = time.time()
    for k, c in enumerate(cases):
        try:
            X.append(draws(api, uf, zo, c, n, seed)); Y.append(c[4]); S.append(c[0])
        except Exception as e:                                   # one bad case must not kill the run
            print(f"  {tag} case {k} {c[0]} {c[3]} failed: {type(e).__name__}: {e}", flush=True)
        if k % 50 == 0:
            print(f"  {tag} {k + 1}/{len(cases)} {time.time() - t0:.0f}s", flush=True)
    return np.array(X), np.array(Y), np.array(S)


def scores(X, Y, zo, m=1.0):
    """-> per-case per-level CRPS (N, L), in90 (N, L) for draws scaled by m (scalar or (L,))."""
    m = np.broadcast_to(np.asarray(m, float), zo.shape)
    C = np.full(Y.shape, np.nan)
    I = np.full(Y.shape, np.nan)
    for i in range(len(X)):
        x = rescale(X[i], m[None])
        C[i] = np.where(np.isfinite(Y[i]), AJ.crps_ens(x, Y[i]), np.nan)
        lo, hi = np.percentile(x, [5, 95], axis=0)
        I[i] = np.where(np.isfinite(Y[i]), (Y[i] >= lo) & (Y[i] <= hi), np.nan)
    return C, I


def selftest():
    r = np.random.default_rng(0)
    zo = np.arange(36_000.0, 76_001.0, 2000.0)
    # under-dispersed by 2x: truth ~ N(0, 1), draws ~ N(0, 0.5) -> best m near 2
    Y = r.normal(0, 1, (300, zo.size))
    X = r.normal(0, 0.5, (300, 64, zo.size))
    best = GRID[np.argmin([np.nanmean(scores(X, Y, zo, g)[0]) for g in GRID])]
    assert 1.7 <= best <= 2.3, best
    km = k_multiplier(zo, [1.0, 2.0, 2.0, 3.0])
    assert km[0] == 1.0 and km[-1] == 3.0 and np.all(np.diff(km) >= 0)
    x = r.normal(5, 2, (100, 3))
    assert np.allclose(rescale(x, 1.0), x) and np.allclose(rescale(x, 0.0), x.mean(0, keepdims=True))


def cmd_fit(a):
    from tempest_arknet import api
    from tempest.output import upper_f1a as uf
    zo = uf.Z[uf.OUT_K].astype(float)
    cases = lidar_cases(a.lidar, zo, 2019, 2021)
    nl = len(cases)
    cases += [c for c in AJ.mls_cases(fit_mls_cache(a.fit_cache), a.n_mls, 0) if c[3].year <= 2021]
    assert max(c[3].year for c in cases) <= 2021
    print(f"fit: {nl} lidar 2019-21 + {len(cases) - nl} MLS 2020-21 profiles, n {a.n}", flush=True)
    X, Y, S = run(api, uf, zo, cases, a.n, 0, "fit")
    sets = {s: np.array([v.startswith(s) for v in S]) for s in ("lidar", "mls")}
    tab = {}
    for g in GRID:
        C, _ = scores(X, Y, zo, g)
        tab[float(g)] = {s: [float(np.nanmean(C[sel][:, band_mask(zo, b)])) for b in BANDS] for s, sel in sets.items()}
    m_band, per_set = [], {s: [] for s in sets}
    for j in range(len(BANDS)):
        m_band.append(float(GRID[np.argmin([np.mean([tab[float(g)][s][j] for s in sets]) for g in GRID])]))
        for s in sets:
            per_set[s].append(float(GRID[np.argmin([tab[float(g)][s][j] for g in GRID])]))
    mult = k_multiplier(zo, m_band)
    k = np.asarray(json.load(open(K_IN))["k"], float)
    k_new = k.copy()
    k_new[0] = np.round(k[0] * mult, 4)
    C1, I1 = scores(X, Y, zo, 1.0)
    Cm, Im = scores(X, Y, zo, mult)
    rep = {}
    for s, sel in sets.items():
        rep[s] = {f"{b[0] // 1000}-{b[1] // 1000}": {"crps_m1": float(np.nanmean(C1[sel][:, band_mask(zo, b)])),
                                                     "crps_fit": float(np.nanmean(Cm[sel][:, band_mask(zo, b)])),
                                                     "cov_m1": float(np.nanmean(I1[sel][:, band_mask(zo, b)])),
                                                     "cov_fit": float(np.nanmean(Im[sel][:, band_mask(zo, b)]))} for b in BANDS}
        print(f"{s} (n {int(sel.sum())}) m per band {per_set[s]}  " + "  ".join(
            f"{b}: crps {v['crps_m1']:.2f}->{v['crps_fit']:.2f} cov {v['cov_m1']:.2f}->{v['cov_fit']:.2f}" for b, v in rep[s].items()), flush=True)
    print(f"m per band (both sets) {m_band}; T k multiplier {np.round(mult, 3).tolist()}", flush=True)
    with open(a.k_out, "w") as f:
        json.dump({"source_k": K_IN, "years_fit": [2019, 2021], "rule": "0qv", "m_band": m_band, "bands": BANDS,
                   "mult_T": mult.tolist(), "k": k_new.tolist()}, f, indent=1)
    with open(a.out, "w") as f:
        json.dump({"n_cases": len(X), "n": a.n, "m_band": m_band, "m_band_per_set": per_set, "grid": tab, "report": rep}, f, indent=1)
    print(f"wrote {a.k_out} and {a.out}", flush=True)


def cmd_judge(a):
    from tempest_arknet import api
    from tempest.output import upper_f1a as uf
    zo = uf.Z[uf.OUT_K].astype(float)
    cases = AJ.lidar_cases(a.lidar, zo)
    nl = len(cases)
    cases += AJ.mls_cases(a.mls_cache, a.n_mls, 0)
    print(f"judge: {nl} lidar + {len(cases) - nl} MLS DEV 2022-23 profiles; {a.b0} vs {a.b1}; seeds {a.seeds}; n {a.n}", flush=True)
    keep = uf.BUNDLE
    R = {}
    try:
        for name, b in (("v1", a.b0), ("v2", a.b1)):
            uf.BUNDLE = b
            for sd in a.seeds:
                R[(name, sd)] = run(api, uf, zo, cases, a.n, sd, f"{name} s{sd}")
    finally:
        uf.BUNDLE = keep
    out = {"b0": a.b0, "b1": a.b1, "seeds": a.seeds, "n": a.n, "sets": {}}
    verdict = True
    band7 = (zo >= 36_000) & (zo <= 70_000)
    for s in ("lidar", "mls"):
        out["sets"][s] = {}
        for sd in a.seeds:
            res = {}
            for name in ("v1", "v2"):
                X, Y, S = R[(name, sd)]
                sel = np.array([v.startswith(s) for v in S])
                C, I = scores(X[sel], Y[sel], zo)
                res[name] = (C, I, np.array([v for v in S[sel]]))
            assert (res["v1"][2] == res["v2"][2]).all(), "case sets differ between bundles"
            pp = {nm: np.nanmean(np.where(band7[None], res[nm][0], np.nan), 1) for nm in res}
            m, lo, hi = AJ.boot(pp["v2"] - pp["v1"])
            bands, ok_b, n_cov = {}, True, 0
            for b in BANDS:
                kk = band_mask(zo, b)
                c = {nm: float(np.nanmean(res[nm][0][:, kk])) for nm in res}
                cv = {nm: float(np.nanmean(res[nm][1][:, kk])) for nm in res}
                rel = c["v2"] / c["v1"] - 1.0
                ok_b &= rel <= 0.01
                n_cov += abs(cv["v2"] - 0.90) < abs(cv["v1"] - 0.90)
                bands[f"{b[0] // 1000}-{b[1] // 1000}"] = {"crps_v1": c["v1"], "crps_v2": c["v2"], "rel": rel, "cov_v1": cv["v1"], "cov_v2": cv["v2"]}
            ok = hi < 0 and ok_b and n_cov >= 3
            verdict &= ok
            out["sets"][s][sd] = {"n": int(len(pp["v1"])), "crps_36_70": {nm: float(np.nanmean(pp[nm])) for nm in pp},
                                  "d_36_70": [m, lo, hi], "bands": bands, "n_cov_better": int(n_cov), "pass": bool(ok)}
            print(f"{s} seed {sd}: n {len(pp['v1'])} 36-70 CRPS v1 {np.nanmean(pp['v1']):.3f} v2 {np.nanmean(pp['v2']):.3f} "
                  f"d {m:+.3f} [{lo:+.3f}, {hi:+.3f}]  " + " ".join(
                      f"{k}:{v['rel']:+.1%} cov {v['cov_v1']:.2f}->{v['cov_v2']:.2f}" for k, v in bands.items()) + f"  {'pass' if ok else 'FAIL'}", flush=True)
    out["verdict"] = "PASS" if verdict else "FAIL"
    print("0qv verdict:", out["verdict"], flush=True)
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("fit", "judge", "test"))
    ap.add_argument("--out")
    ap.add_argument("--k-out")
    ap.add_argument("--lidar", default="data/raw/ndacc_lidar_T.npz")
    ap.add_argument("--fit-cache", default="data/kit/v3/f1a/fit_mls_cache_2021.npz")
    ap.add_argument("--mls-cache", default="data/kit/v3/f1a/shift_mls_cache_2223.npz")
    ap.add_argument("--n-mls", type=int, default=400)
    ap.add_argument("--n", type=int, default=48)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1])
    ap.add_argument("--b0", default="models/global/f1a_api_v1")
    ap.add_argument("--b1", default="models/global/f1a_api_v2")
    a = ap.parse_args()
    selftest()
    if a.cmd == "test":
        print("selftest ok")
        return
    if not a.out or os.path.exists(a.out):
        sys.exit("give a new --out")
    if a.cmd == "fit":
        if not a.k_out or os.path.exists(a.k_out):
            sys.exit("give a new --k-out")
        cmd_fit(a)
    else:
        if not os.path.exists(os.path.join(a.b1, "f1a_api.npz")):
            sys.exit(f"{a.b1} has no f1a_api.npz: export it first")
        cmd_judge(a)


if __name__ == "__main__":
    main()
