"""0qx: end-to-end api judge of the opt-in F1A_WINDS (u, v 34-76 km from the F1a upper network) on DEV 2022-23.

Truth: MLS v5 balance winds (data/kit/v3/d8/balance_wind_dev_v2.npz; GPH-gradient zonal mean + geostrophic waves 1-2,
|lat| >= 15 only, geometric height), independent of both arms (F1a was trained on MERRA-2 / ERA5 winds, the layer on
these balance winds' FIT years <= 2021 only). Cases: 400 random (balance day, 5 deg band |lat| >= 15, longitude), 12 UTC,
seed 0 for the draw. Arms: api.monte_carlo extension balloon_msis_f1a with F1A_WINDS False (layer, default) / True.
Per case and level: ensemble CRPS and |mean - truth| for u and v on the F1a output heights 36-76 km.

Rule (set before, V3_WORKPLAN 0qx): PASS = for both u and v, 36-70 km CRPS d (f1a - layer) < 0 with the 95 % bootstrap CI
upper < 0 on both seeds (0, 1), and no 10 km band's CRPS more than 2 % worse on either seed -> flip F1A_WINDS True with
a test. Otherwise keep the layer (F1A_WINDS stays opt-in). Years after 2023 are refused.
0qy (--arms name:wu,wv,...; api.F1A_WIND_W): several weight arms against the same layer; the rule is applied per arm and
per component (verdict_var), and a component may only adopt a weight whose arm passes for that component.
0r0 (arm "name:ramp:z0,z1,w0,w1" sets api.F1A_WIND_U_RAMP, v weight 0; --ref name): each arm's u is also compared
paired per case with the --ref arm (vs_ref: d = arm - ref 36-70 km CRPS with CI, and the 36-46 km band ratio).

    PYTHONPATH=. python scripts/global/f1a_api_wind_judge.py --out data/kit/v3/f1a/api_wind_judge_0qx.json
    PYTHONPATH=. python scripts/global/f1a_api_wind_judge.py --test
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

BAL = "data/kit/v3/d8/balance_wind_dev_v2.npz"
BANDS = ((36_000, 46_000), (46_000, 56_000), (56_000, 66_000), (66_000, 76_000))
SEL = (36_000, 70_000)


def crps(x, y):
    """x (m, L) draws, y (L,) -> (L,) ensemble CRPS (NaN where y is)."""
    m = len(x)
    xs = np.sort(x, axis=0)
    w = (2 * np.arange(1, m + 1) - m - 1)[:, None]
    return np.abs(x - y[None]).mean(0) - (w * xs).sum(0) / m ** 2


def boot(d, n=2000, seed=0):
    d = d[np.isfinite(d)]
    r = np.random.default_rng(seed)
    b = np.array([d[r.integers(0, len(d), len(d))].mean() for _ in range(n)])
    return float(d.mean()), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def truth_at(Bw, i, j, lon, zg):
    """Balance-wind u, v at day i, band j, longitude lon (deg) on heights zg (m) -> (2, L), NaN outside."""
    L = np.deg2rad(lon)
    basis = np.array([1.0, np.cos(L), np.sin(L), np.cos(2 * L), np.sin(2 * L)])
    z = Bw["z_km"][i, :, j].astype(float) * 1000.0
    out = []
    for c in ("uc", "vc"):
        x = Bw[c][i, :, j].astype(float) @ basis
        o = np.isfinite(x) & np.isfinite(z)
        out.append(np.interp(zg, z[o], x[o], left=np.nan, right=np.nan) if o.sum() >= 3 else np.full(zg.size, np.nan))
    return np.array(out)


def cases(Bw, n, seed):
    day = Bw["day"]
    if int(day.max()) // 1000 > 2023 or int(day.min()) // 1000 < 2022:
        sys.exit("balance file outside DEV 2022-23 (locked)")
    js = np.flatnonzero(np.abs(Bw["lat"]) >= 15.0)
    r = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        i, j, lon = int(r.integers(len(day))), int(r.choice(js)), float(r.uniform(-180.0, 180.0))
        y, d = divmod(int(day[i]), 1000)
        out.append((i, j, lon, pd.Timestamp(f"{y}-01-01") + pd.Timedelta(days=d - 1, hours=12)))
    return out


def summarize(R, zo, arm="f1a"):
    """R {arm: {var: (cases, L) crps / ae}} -> dict for arm vs layer."""
    out = {}
    for v in ("u", "v"):
        s = {}
        for key in ("crps", "ae"):
            a, b = R["layer"][v][key], R[arm][v][key]
            kk = (zo >= SEL[0]) & (zo <= SEL[1])
            d = np.nanmean(b[:, kk], 1) - np.nanmean(a[:, kk], 1)
            s[key] = {"layer": float(np.nanmean(a[:, kk])), "f1a": float(np.nanmean(b[:, kk])), "d_ci": boot(d)}
            s[key]["bands"] = {f"{z0 // 1000}-{z1 // 1000}": [float(np.nanmean(a[:, (zo >= z0) & (zo <= z1)])),
                                                               float(np.nanmean(b[:, (zo >= z0) & (zo <= z1)]))] for z0, z1 in BANDS}
        out[v] = s
    return out


def parse_arm(x):
    """'name:wu,wv' -> (name, ("w", (wu, wv))); 'name:ramp:z0,z1,w0,w1' -> (name, ("ramp", (z0, z1, w0, w1)))."""
    p = x.split(":")
    if len(p) == 3 and p[1] == "ramp":
        q = tuple(float(w) for w in p[2].split(","))
        assert len(q) == 4 and q[0] < q[1]
        return p[0], ("ramp", q)
    return p[0], ("w", tuple(float(w) for w in p[1].split(",")))


def vs_ref(R, zo, arm, ref):
    """0r0: paired u CRPS arm - ref on 36-70 km (mean, CI) and the 36-46 km band ratio arm / ref."""
    kk = (zo >= SEL[0]) & (zo <= SEL[1])
    a, b = R[ref]["u"]["crps"], R[arm]["u"]["crps"]
    d = np.nanmean(b[:, kk], 1) - np.nanmean(a[:, kk], 1)
    k3 = (zo >= 36_000) & (zo <= 46_000)
    return {"d_ci": boot(d), "r3646": float(np.nanmean(b[:, k3]) / np.nanmean(a[:, k3]))}


def verdict_var(per_seed, v):
    ok = True
    for S in per_seed:
        c = S[v]["crps"]
        ok &= c["d_ci"][0] < 0 and c["d_ci"][2] < 0
        ok &= all(b[1] <= 1.02 * b[0] for b in c["bands"].values())
    return bool(ok)


def verdict(per_seed):
    return verdict_var(per_seed, "u") and verdict_var(per_seed, "v")


def selftest():
    r = np.random.default_rng(0)
    x = r.standard_normal((4000, 3))
    c = crps(x, np.zeros(3))
    assert np.allclose(c, (np.sqrt(2) - 1) / np.sqrt(np.pi), atol=0.02)       # N(0,1) at 0: 0.2337
    Bw = {"z_km": np.tile(np.arange(10.0, 100.0, 5.0)[None, :, None], (1, 1, 2)), "uc": np.zeros((1, 18, 2, 5)),
          "vc": np.zeros((1, 18, 2, 5))}
    Bw["uc"][0, :, 1, 0], Bw["uc"][0, :, 1, 1] = 10.0, 5.0
    t = truth_at(Bw, 0, 1, 0.0, np.array([40_000.0, 120_000.0]))
    assert np.isclose(t[0, 0], 15.0) and np.isnan(t[0, 1]) and t[1, 0] == 0.0
    S = {v: {"crps": {"d_ci": (-1.0, -1.2, -0.8), "bands": {"a": [1.0, 0.9], "b": [1.0, 1.01]}}} for v in ("u", "v")}
    assert verdict([S, S])
    S["v"]["crps"]["bands"]["b"] = [1.0, 1.03]
    assert not verdict([S])
    assert parse_arm("h:0.5,0") == ("h", ("w", (0.5, 0.0)))
    assert parse_arm("r:ramp:40000,50000,0,1") == ("r", ("ramp", (40000.0, 50000.0, 0.0, 1.0)))
    zo = np.array([36_000.0, 50_000.0, 80_000.0])
    Rt = {"a": {"u": {"crps": np.ones((5, 3))}}, "b": {"u": {"crps": np.full((5, 3), 0.9)}}}
    q = vs_ref(Rt, zo, "b", "a")
    assert np.isclose(q["d_ci"][0], -0.1) and np.isclose(q["r3646"], 0.9)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out")
    ap.add_argument("--n", type=int, default=48)
    ap.add_argument("--cases", type=int, default=400)
    ap.add_argument("--seeds", default="0,1")
    ap.add_argument("--arms", default="f1a:1,1", help="name:wu,wv[;...] F1A_WIND_W arms vs the layer")
    ap.add_argument("--ref", help="arm name for the paired u comparison (0r0)")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    selftest()
    if a.test:
        print("selftest ok")
        return
    if not a.out or os.path.exists(a.out):
        sys.exit("give a new --out")
    from tempest_arknet import api
    from tempest.output import upper_f1a as uf
    with np.load(BAL) as z:
        Bw = {k: z[k] for k in z.files}
    zo = uf.Z[uf.OUT_K].astype(float)
    zg = uf.geometric(zo)
    C = cases(Bw, a.cases, 0)
    Y = np.array([truth_at(Bw, i, j, lon, zg) for i, j, lon, _ in C])            # (cases, 2, L)
    print(f"{len(C)} cases, truth finite {np.isfinite(Y).mean():.2f}", flush=True)
    arms = [("layer", None)] + [parse_arm(x) for x in a.arms.split(";")]
    per_seed = {name: [] for name, _ in arms[1:]}
    for seed in [int(s) for s in a.seeds.split(",")]:
        R = {arm: {v: {"crps": [], "ae": []} for v in ("u", "v")} for arm, _ in arms}
        for k, (i, j, lon, t) in enumerate(C):
            site = api.LaunchSite("judge", float(Bw["lat"][j]), lon, 0.0)
            for arm, w in arms:
                api.F1A_WINDS, w0, r0 = w is not None, api.F1A_WIND_W, api.F1A_WIND_U_RAMP
                if w is not None:
                    api.F1A_WIND_W, api.F1A_WIND_U_RAMP = (w[1], None) if w[0] == "w" else ((0.5, 0.0), w[1])
                try:
                    mc = api.monte_carlo(site, t, tz="UTC", n=a.n, seed=seed, top_m=80_000, step_m=1000, extension="balloon_msis_f1a")
                finally:
                    api.F1A_WINDS, api.F1A_WIND_W, api.F1A_WIND_U_RAMP = False, w0, r0
                alt = mc.mean["alt_m"].to_numpy()
                for q, v in enumerate(("u", "v")):
                    x = np.array([np.interp(zg, alt, r) for r in mc.values(v)])
                    R[arm][v]["crps"].append(crps(x, Y[k, q]))
                    R[arm][v]["ae"].append(np.abs(x.mean(0) - Y[k, q]))
            if k % 50 == 0:
                print(f"  seed {seed} {k + 1}/{len(C)}", flush=True)
        R = {arm: {v: {key: np.array(val) for key, val in d.items()} for v, d in A.items()} for arm, A in R.items()}
        for name, _ in arms[1:]:
            S = summarize(R, zo, name)
            S["seed"] = seed
            if a.ref and name != a.ref:
                S["vs_ref"] = vs_ref(R, zo, name, a.ref)
                print(f"seed {seed} {name} vs {a.ref} u: d {S['vs_ref']['d_ci'][0]:+.3f} [{S['vs_ref']['d_ci'][1]:+.3f}, "
                      f"{S['vs_ref']['d_ci'][2]:+.3f}]  36-46 ratio {S['vs_ref']['r3646']:.3f}", flush=True)
            per_seed[name].append(S)
            for v in ("u", "v"):
                c, e = S[v]["crps"], S[v]["ae"]
                print(f"seed {seed} {name} {v}: CRPS layer {c['layer']:.3f} f1a {c['f1a']:.3f} d {c['d_ci'][0]:+.3f} [{c['d_ci'][1]:+.3f}, {c['d_ci'][2]:+.3f}]"
                      f"  MAE {e['layer']:.2f} -> {e['f1a']:.2f}  bands " + " ".join(f"{b} {p[0]:.2f}/{p[1]:.2f}" for b, p in c["bands"].items()), flush=True)
    res = {name: {"w": w, "per_seed": per_seed[name], "pass_u": verdict_var(per_seed[name], "u"),
                  "pass_v": verdict_var(per_seed[name], "v")} for name, w in arms[1:]}
    for name, r in res.items():
        print(f"arm {name} w {r['w']}: u {'PASS' if r['pass_u'] else 'FAIL'}  v {'PASS' if r['pass_v'] else 'FAIL'}", flush=True)
    ok = any(r["pass_u"] and r["pass_v"] for r in res.values())
    with open(a.out, "w") as f:
        json.dump({"n": a.n, "cases": len(C), "arms": res, "pass": ok}, f, indent=1)
    print("verdict", "PASS" if ok else "FAIL", "(any arm both components) ->", a.out, flush=True)


if __name__ == "__main__":
    main()
