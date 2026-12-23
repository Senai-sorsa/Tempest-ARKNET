"""s1.193: served judge of the opt-in ozone month slide (api.MONTH_SLIDE_O3, with MONTH_SLIDE + MONTH_SLIDE_F1A).

Arms (everything else at its default, extension balloon_msis_f1a):
  base = today (all slide flags off)
  abc  = s1.188 (a)+(b)+(c): MONTH_SLIDE + MONTH_SLIDE_F1A (reference, reported)
  abco = abc + MONTH_SLIDE_O3: F1a's ozone input as a keep=True line in month and a cosine between the 00 / 12 UTC tables
Judged arm: abco. Rule (V3_SPRINT_PLAN s1.193, set 2026-12-23 before any judge run, after the offline runs b6 / b7 were
seen, so this checks the wiring and is not fresh evidence; limits are s1.188's, only the T sample is larger):
  0. flags off bit for bit (one _sample before any arm change equals one after all arms ran).
  1. whole tool, one seed (8 places, 2019, 12 members, seed 7): month end / mid-month rms change over one hour <= 1.3 for
     u, v, T, every reported height 22-76 km.
  2. tropical balloons as in s1.188 (19-34 km, the ozone slide does not reach them: the s1.188 (a) cells, re-run).
  3. rockets u 40-64 km (.5 F1a mean + .5 MLS layer) MAE below base, CI upper end < 0; the abco arm feeds F1a the slid
     ozone column (the rocket inputs are asserted to be o3_column at the calendar month and nearest hour).
  4. T CRPS 36-76 km (api.monte_carlo, n 96, seeds 4 and 5) not worse than base by over .5 % on SABER DEV 2022-23 (3,000),
     MLS DEV 2022-23 (3,000) and lidar 2019-2023 (all nights).
Miss = (a)+(b) stay the proposal.

    PYTHONPATH=. python scripts/global/v3_s1193_o3_slide_judge.py --out data/kit/v3/upper/laneE/s1193_judge_v1.json
"""
import argparse
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import v3_s1188_month_slide_judge as J   # noqa: E402

ARMS = {"base": (False, False, False), "abc": (True, True, False), "abco": (True, True, True)}
J.ARMS = ARMS                                   # J.whole_tool and J.prof loop over / use J.ARMS and J.set_arm


def set_arm(api, arm):
    api.MONTH_SLIDE, api.MONTH_SLIDE_F1A, api.MONTH_SLIDE_O3 = ARMS[arm]


J.set_arm = set_arm


def rockets(api, n_boot=1000):
    """J.rockets with the abco arm: same inputs, ozone column slid (keep=True weights of the whole day + hour, as b3)."""
    sys.path[:0] = [os.path.join(J.UL, "scripts_density"), os.path.join(J.UL, "scripts_upper_34_80")]
    b2 = J._mod("b2_month_slide", os.path.join(J.UL, "scripts_density"))
    from tempest.output import month_slide as ms
    from tempest.output import upper_f1a as uf
    w1 = b2.w1
    WB = api._upper_wind_bundle(str(api.UPPER_WIND_BUNDLE))
    for c in "uv":
        assert np.array_equal(w1.W[f"mls_{c}"], WB[f"mls_{c}"]), f"w1 mls_{c} table is not the api bundle's"
    V, n = b2.V, b2.n
    B = uf.load()
    doy = V["doy"] + V["hour"] / 24
    dd = {k: V[k] for k in ("lat", "lon", "month", "year", "doy", "hour")}
    X = np.zeros((n, 5, uf.Z.size)); X[:, :, :9] = V["X"]; X[:, 4] = V["X"][:, 4, :1]
    for i in range(0, n, max(1, n // 50)):
        a = uf.o3_column(B, float(V["lat"][i]), float(V["lon"][i]), int(V["month"][i]), float(V["hour"][i]))
        assert np.array_equal(a.astype(np.float32), V["X"][i, 3, :9].astype(np.float32)), "rocket O3 input is not o3_column"
    z = uf.geometric(w1.ZO) / 1e3
    g = (z >= 40) & (z <= 64)
    q = dict(dd, X=X, month=V["month"].astype(int), hour=V["hour"].astype(float))
    mu_h = uf.predict(B, q)[1]
    wk = ms.weights(np.floor(V["doy"].astype(float)) + V["hour"] / 24, True)
    mu_s = uf.predict(B, dict(q, clim_w=wk))[1]
    Xo = X.copy()
    Xo[:, 3, :9] = np.stack([uf.o3_column_slid(B, float(V["lat"][i]), float(V["lon"][i]), wk[i], float(V["hour"][i])) for i in range(n)])
    mu_o = uf.predict(B, dict(q, X=Xo, clim_w=wk))[1]
    own = np.eye(12)[V["month"].astype(int)]
    wl = ms.weights(doy, True)
    P = {"base": .5 * mu_h[:, 1] + .5 * b2.layer(dd, "u", X[:, 1, 8], own),
         "abc": .5 * mu_s[:, 1] + .5 * b2.layer(dd, "u", X[:, 1, 8], wl),
         "abco": .5 * mu_o[:, 1] + .5 * b2.layer(dd, "u", X[:, 1, 8], wl)}
    Y = V["Y"][:, 0]
    e = {a: np.abs(p - Y)[:, g] for a, p in P.items()}
    fin = np.isfinite(e["base"])
    blk = np.unique([f"{a}{b}" for a, b in zip(V["st"], V["month"])], return_inverse=True)[1]
    nb = blk.max() + 1
    wB = np.random.default_rng(0).multinomial(nb, np.full(nb, 1 / nb), n_boot)
    dist = np.abs(doy[:, None] - np.r_[b2.start, 365.25]).min(1)
    res = {"flights": int(n), "mae_base": float(e["base"][fin].mean())}
    for nm, sel in (("all", dist >= 0), ("near ends", dist < 5)):
        f = lambda x: np.bincount(blk, np.where(fin & sel[:, None], x, 0).sum(1), nb)
        Hh = f(e["base"])
        for a in ("abc", "abco"):
            A = f(e[a]); b = (wB @ A) / (wB @ Hh) - 1
            res[f"{a} {nm}"] = [float(A.sum() / Hh.sum() - 1), float(np.quantile(b, .025)), float(np.quantile(b, .975))]
    return res


def t_part(api, uf, n, seeds, a):
    M = J._mod("v3_s1177_tcurve_judge")
    zo = uf.Z[uf.OUT_K].astype(float)
    zg = uf.geometric(zo)
    cases = M.saber_cases(a.n_saber, 11)
    cases += M.lidar_cases(a.lidar, zo, a.lidar_y0, a.lidar_y1, 0, 0, 12)
    cases += M.J.mls_cases(a.mls_cache, a.n_mls, 13)
    cnt = pd.Series([c[0].split(":")[0] for c in cases]).value_counts().to_dict()
    print(f"T part cases {cnt}", flush=True)
    rec = {(arm, sd): [] for arm in ARMS for sd in seeds}
    src, nbad, t0 = [], 0, time.time()
    for k, (s, la, lo, t, y) in enumerate(cases):
        site = api.LaunchSite("judge", la, lo, 0.0)
        tu = pd.Timestamp(t).tz_localize("UTC") if pd.Timestamp(t).tzinfo is None else pd.Timestamp(t)
        try:
            r = {}
            for arm in ARMS:
                set_arm(api, arm)
                for sd in seeds:
                    mc = api.monte_carlo(site, tu, tz="UTC", n=n, seed=sd, top_m=80_000, step_m=1000, extension="balloon_msis_f1a")
                    alt = mc.mean["alt_m"].to_numpy()
                    T = np.asarray(mc.values("temp"), float)
                    r[(arm, sd)] = M.crps_ens(np.array([np.interp(zg, alt, row) for row in T]), y)
        except Exception as e:
            set_arm(api, "base"); nbad += 1
            print(f"  case {k} {s} {t} failed: {type(e).__name__}: {e}", flush=True)
            continue
        set_arm(api, "base")
        for key, c in r.items():
            rec[key].append(c)
        src.append(s)
        if k % 250 == 0:
            print(f"  {k + 1}/{len(cases)} {time.time() - t0:.0f}s", flush=True)
    src = np.array(src)
    out = {"n_cases": len(src), "failed": nbad, "sets": {}}
    zb = np.ones(zg.size, bool)                 # all 21 F1a output levels (36-76 km geopotential), as s1.188 and b7
    for nm, pre, site_eq in (("saber", "saber", False), ("lidar", "lidar", True), ("mls", "mls", False)):
        sel = np.array([x.startswith(pre) for x in src])
        grp = src[sel] if site_eq else np.array(["all"] * int(sel.sum()))
        S = {"n": int(sel.sum())}
        for sd in seeds:
            pp = {arm: np.nanmean(np.array(rec[(arm, sd)])[sel][:, zb], 1) for arm in ARMS}
            row = {"base": M.gmean(pp["base"], grp)}
            for arm in ("abc", "abco"):
                m, lo, hi = M.boot_strat(pp[arm] - pp["base"], grp)
                row[arm] = {"rel": M.gmean(pp[arm], grp) / row["base"] - 1.0, "d_ci": [m, lo, hi]}
            S[str(sd)] = row
        out["sets"][nm] = S
    return out


def verdict(res, seeds, arm="abco"):
    why = []
    if not res["off_bit_for_bit"]:
        why.append("off not bit for bit")
    W = res["whole_tool"][arm]
    hk = [i for i, z in enumerate(J.ZW) if 22 <= z <= 76]
    for i, c in enumerate("uvT"):
        bad = [f"{J.ZW[j]}:{W['ratio'][i][j]:.2f}" for j in hk if W["ratio"][i][j] > J.STEP_RATIO]
        if bad:
            why.append(f"step {c} " + " ".join(bad))
    Bc = res["balloons"]["cells"]
    if not (Bc["<20 u"][0] < 0 and Bc["<20 u"][2] < 0):
        why.append(f"tropical u {Bc['<20 u'][0]:+.2%} ci_hi {Bc['<20 u'][2]:+.2%}")
    for key, x in Bc.items():
        if "near" not in key and x[0] > J.BELT_WORSE:
            why.append(f"belt {key} {x[0]:+.2%}")
    R = res["rockets"][f"{arm} all"]
    if not (R[0] < 0 and R[2] < 0):
        why.append(f"rocket u {R[0]:+.2%} ci_hi {R[2]:+.2%}")
    if res.get("T"):
        for nm, S in res["T"]["sets"].items():
            if nm != "lidar" and S["n"] < 3000:
                why.append(f"T {nm} only {S['n']} profiles")
            for sd in seeds:
                x = S[str(sd)][arm]["rel"]
                if x > J.T_WORSE:
                    why.append(f"T {nm} s{sd} {x:+.2%}")
        if res["T"]["failed"]:
            why.append(f"{res['T']['failed']} failed T cases")
    else:
        why.append("T part not run")
    return {"pass": not why, "why": why}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out")
    ap.add_argument("--lidar", default="data/raw/ndacc_lidar_T.npz")
    ap.add_argument("--lidar-y0", type=int, default=2019)
    ap.add_argument("--lidar-y1", type=int, default=2023)
    ap.add_argument("--mls-cache", default="data/kit/v3/f1a/shift_mls_cache_2223.npz")
    ap.add_argument("--n-saber", type=int, default=3000)
    ap.add_argument("--n-mls", type=int, default=3000)
    ap.add_argument("--n", type=int, default=96)
    ap.add_argument("--seeds", type=int, nargs="+", default=[4, 5])
    ap.add_argument("--skip-t", action="store_true", help="smoke only: parts 0-3")
    a = ap.parse_args()
    if a.lidar_y1 > 2023:
        sys.exit("lidar years > 2023 are locked")
    if not a.out or os.path.exists(a.out):
        sys.exit("give a new --out")
    from tempest_arknet import api
    from tempest.output import upper_f1a as uf
    if api.MONTH_SLIDE or api.MONTH_SLIDE_F1A or api.MONTH_SLIDE_O3:
        sys.exit("a month-slide flag is on by default: the base arm would not be today")
    t0 = time.time()
    before = J.prof(api, 10, 0, pd.Timestamp(2019, 3, 1, 0, 30, tz="UTC"))
    res = {"arms": {k: list(v) for k, v in ARMS.items()}, "heights_km": J.ZW.tolist()}
    res["whole_tool"] = J.whole_tool(api)
    for arm, W in res["whole_tool"].items():
        for i, c in enumerate("uvT"):
            print(f"whole tool {arm:4s} {c} end/mid " + " ".join(f"{z}:{r:.2f}" for z, r in zip(J.ZW, W["ratio"][i])), flush=True)
    print(f"  {time.time() - t0:.0f}s", flush=True)
    res["rockets"] = rockets(api)
    print("rockets", json.dumps(res["rockets"]), flush=True)
    res["balloons"] = J.balloons(api)
    for key, x in res["balloons"]["cells"].items():
        print(f"balloons 2020-21 {key:16s} ab {x[0]:+.2%} [{x[1]:+.2%}, {x[2]:+.2%}]", flush=True)
    print(f"  {time.time() - t0:.0f}s", flush=True)
    if not a.skip_t:
        res["T"] = t_part(api, uf, a.n, a.seeds, a)
        for nm, S in res["T"]["sets"].items():
            for sd in a.seeds:
                r = S[str(sd)]
                print(f"T {nm} n {S['n']} seed {sd}: base {r['base']:.3f} | "
                      + " | ".join(f"{arm} {r[arm]['rel']:+.2%} ci [{r[arm]['d_ci'][1]:+.4f},{r[arm]['d_ci'][2]:+.4f}]" for arm in ("abc", "abco")), flush=True)
    set_arm(api, "base")
    after = J.prof(api, 10, 0, pd.Timestamp(2019, 3, 1, 0, 30, tz="UTC"))
    res["off_bit_for_bit"] = bool(np.array_equal(before, after, equal_nan=True))
    res["verdict"] = verdict(res, a.seeds)
    res["verdict_abc_reference"] = verdict(res, a.seeds, "abc")
    res["s1193"] = "PASS" if res["verdict"]["pass"] else "FAIL"
    res["secs"] = round(time.time() - t0)
    print("off bit for bit:", res["off_bit_for_bit"], flush=True)
    print("VERDICT s1193", res["s1193"], json.dumps(res["verdict"]), flush=True)
    tmp = a.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump(res, f, indent=1)
    os.replace(tmp, a.out)


if __name__ == "__main__":
    main()
