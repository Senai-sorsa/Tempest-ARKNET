"""s1.187: end-to-end judge of wider, better-linked T above 34 km without moving the mean (opt-in).

Arms (extension balloon_msis_f1a, everything else at its default):
  base = today (UPPER_T_SHAPE None)
  S    = UPPER_T_SHAPE = t_shape_nocurve.npz (the s1.179 matrices, height curve 0) + UPPER_T_SHAPE_SMOOTH = True
api.monte_carlo(n=96, seeds 8 and 9, top 80 km, 1 km step) at each truth profile; T and p draws interpolated to the
geometric heights of the F1a output levels (geopotential 36-76 km, 2 km apart), as in s1.177 / s1.181.

Fresh cases (none used by the s1.177, s1.179 or s1.181 judges, rebuilt with their own calls and seeds; no 2024+;
the matrices were fitted on SABER up to 2021, so SABER DEV, lidar and MLS are out of sample for them):
  SABER DEV 2022-23   600 profiles (seed 11) of scripts_upper_34_80/cache2/saber_{2022,2023}.npz
  lidar 2000-2021     up to 120 nights per site (seed 12), sites equal
  MLS DEV 2022-23     600 profiles (seed 13) of scripts_upper_34_80/cache2/mls_{2022,2023}.npz (the s1.179 MLS cases came
                      from shift_mls_cache_2223.npz; any of them found here is dropped by position and time)
Truth p (SABER, MLS) = exp(ln rho) * Rd * T at the same levels. Truth T outside 150-330 K is not scored (as p4).

Rule (V3_SPRINT_PLAN s1.187, set 2026-12-23 before any served run; S PASSes only if every point holds on both seeds):
  1. T CRPS 36-76 km below base on SABER, lidar (sites equal) AND MLS, bootstrap 95 % CI of S - base upper end < 0.
  2. CRPS of the 2 km T step (output levels, both ends in 36-76 km) below base on SABER and lidar.
  3. cov90 (truth inside the members' 5-95 % range, 36-76 km) within .832-.932 on SABER and lidar, at most .94 on MLS.
  4. share of truth 36-76 km beyond the members' 0.1-99.9 % range at most half of base on SABER and lidar.
  5. no member layer steeper than 9.8 K/km (1 km served layers, 34-80 km; above 9.8 + 1e-6 counts), every set.
  6. p CRPS at 56, 66, 74 km (nearest output level): S/base - 1 <= +1 % on SABER and MLS.
  7. u and v draws bit for bit identical to base on every case.
The default stays off (the user's choice).

    PYTHONPATH=. python scripts/global/v3_s1187_tshape_smooth_judge.py --out data/kit/v3/upper/laneE/s1187_judge_v1.json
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
SHAPE = "docs/ideas/upper_levels_2026-12-22/scripts_density/t_shape_nocurve.npz"
CACHE = "docs/ideas/upper_levels_2026-12-22/scripts_upper_34_80/cache2"
ARMS = {"base": (None, False), "S": (SHAPE, True)}
STEEP = 9.8 + 1e-6
COV_LO, COV_HI, COV_MLS = 0.832, 0.932, 0.94
P_H = (56_000, 66_000, 74_000)
RD = 287.05


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


M = _mod("v3_s1177_tcurve_judge")
R81 = _mod("v3_s1181_tcurve_recheck_judge")
fresh, _key = R81.fresh, R81._key


def sat_cases(kind):
    """every SABER / MLS DEV profile of cache2 as (src, lat, lon, time, T (21,), p (21,)); keys as M.saber_cases."""
    out = []
    for y in (2022, 2023):
        c = np.load(os.path.join(CACHE, f"{kind}_{y}.npz"))
        if int(c["year"].max()) > 2023:
            sys.exit(f"{kind} cache holds years > 2023 (locked)")
        T = c["T"][:, 1:22].astype(float)
        P = np.exp(c["lnrho"][:, 1:22].astype(float)) * RD * T
        bad = ~((T > 150) & (T < 330))
        T, P = np.where(bad, np.nan, T), np.where(bad, np.nan, P)
        for i in range(len(T)):
            t = pd.Timestamp("1970-01-01") + pd.Timedelta(days=int(c["day"][i])) + pd.Timedelta(hours=int(c["hour"][i]))
            out.append((kind, float(c["lat"][i]), float(((c["lon"][i] + 180.0) % 360.0) - 180.0), t, T[i], P[i]))
    return out


def set_arm(api, arm):
    api.UPPER_T_SHAPE, api.UPPER_T_SHAPE_SMOOTH = ARMS[arm]
    api._upper_t_shape.cache_clear()


def run_case(api, uf, zo, case, n, seeds):
    la, lo, t, y = case[1], case[2], case[3], case[4]
    yp = case[5] if len(case) > 5 else None
    site = api.LaunchSite("judge", la, lo, 0.0)
    zg = uf.geometric(zo)
    jp = [int(np.argmin(abs(zo - h))) for h in P_H]
    ys = np.diff(y)
    res, uv = {}, {}
    for arm in ARMS:
        set_arm(api, arm)
        for sd in seeds:
            mc = api.monte_carlo(site, t, tz="UTC", n=n, seed=sd, top_m=80_000, step_m=1000, extension="balloon_msis_f1a")
            alt = mc.mean["alt_m"].to_numpy()
            T = np.asarray(mc.values("temp"), float)
            x = np.array([np.interp(zg, alt, r) for r in T])
            q = np.quantile(x, [0.05, 0.95], axis=0)
            inside = ((y >= q[0]) & (y <= q[1])).astype(float)
            inside[~np.isfinite(y)] = np.nan
            q9 = np.quantile(x, [0.001, 0.999], axis=0)
            out9 = ((y < q9[0]) | (y > q9[1])).astype(float)
            out9[~np.isfinite(y)] = np.nan
            step = M.crps_ens(np.diff(x, axis=1), ys)
            hi = alt >= 34_000 - 1e-6
            lap = -np.diff(T[:, hi], axis=1) / (np.diff(alt[hi]) / 1000.0)
            r = dict(crps=M.crps_ens(x, y), step=step, cov=inside, out9=out9, steep=(int((lap > STEEP).sum()), int(lap.size)),
                     pmax=float(np.max(lap)))
            if yp is not None:
                P = np.asarray(mc.values("p"), float)
                lpz = np.array([np.interp(zg, alt, np.log(r_)) for r_ in P])
                r["pcrps"] = np.array([float(M.crps_ens(np.exp(lpz[:, [j]]), yp[[j]])[0]) for j in jp])
            res[(arm, sd)] = r
            uv[(arm, sd)] = (np.asarray(mc.values("u"), float), np.asarray(mc.values("v"), float))
    set_arm(api, "base")
    same = all(np.array_equal(uv[(a, sd)][i], uv[("base", sd)][i], equal_nan=True)
               for a in ARMS for sd in seeds for i in (0, 1))
    return res, same


def summarise(rec, seeds, setname, site_equal):
    S = {}
    for sd in seeds:
        src = np.array(rec[("base", sd)]["src"])
        sel = np.array([s.startswith(setname) for s in src])
        if not sel.any():
            S[sd] = {"n": 0}
            continue
        grp = src[sel] if site_equal else np.array(["all"] * int(sel.sum()))
        pp = {a: np.nanmean(np.array(rec[(a, sd)]["crps"])[sel], 1) for a in ARMS}
        ps = {a: np.nanmean(np.array(rec[(a, sd)]["step"])[sel], 1) for a in ARMS}
        row = {"n": int(sel.sum()), "sites": {s: int((grp == s).sum()) for s in sorted(set(grp))}}
        for a in ARMS:
            R = rec[(a, sd)]
            st = np.array(R["steep"])[sel]
            row[a] = {"crps_36_76": M.gmean(pp[a], grp), "step2": M.gmean(ps[a], grp),
                      "cov90_36_76": float(np.nanmean(np.array(R["cov"])[sel])),
                      "out998_36_76": float(np.nanmean(np.array(R["out9"])[sel])),
                      "steep_n": int(st[:, 0].sum()), "steep_share": float(st[:, 0].sum() / max(st[:, 1].sum(), 1)),
                      "max_cooling_K_km": float(np.max(np.array(R["pmax"])[sel]))}
            if R["pcrps"] and len(R["pcrps"]) == len(src):
                pc = np.array(R["pcrps"])[sel]
                row[a]["p_crps"] = {f"{h // 1000}": float(np.nanmean(pc[:, k])) for k, h in enumerate(P_H)}
        A, B = row["S"], row["base"]
        m, lo, hi = M.boot_strat(pp["S"] - pp["base"], grp)
        A["rel"], A["d_ci"] = A["crps_36_76"] / B["crps_36_76"] - 1.0, [m, lo, hi]
        m, lo, hi = M.boot_strat(ps["S"] - ps["base"], grp)
        A["step2_rel"], A["step2_ci"] = A["step2"] / B["step2"] - 1.0, [m, lo, hi]
        if "p_crps" in A:
            A["p_rel"] = {k: A["p_crps"][k] / B["p_crps"][k] - 1.0 for k in A["p_crps"]}
        if site_equal:
            A["site_rel"] = {s: float(np.nanmean(pp["S"][grp == s]) / np.nanmean(pp["base"][grp == s]) - 1.0) for s in sorted(set(grp))}
        S[sd] = row
    return S


def judge(out, seeds, uv_same, nbad):
    why = []
    for sd in seeds:
        sets = {nm: out["sets"][nm][sd] for nm in ("saber", "lidar", "mls")}
        if not all(s.get("n") for s in sets.values()):
            why.append(f"s{sd}: empty set")
            continue
        for nm, S in sets.items():
            A, B = S["S"], S["base"]
            if not (A["rel"] < 0 and A["d_ci"][2] < 0):
                why.append(f"s{sd} {nm} T crps {A['rel']:+.2%} ci_hi {A['d_ci'][2]:+.4f}")
            if A["steep_n"]:
                why.append(f"s{sd} {nm} {A['steep_n']} layers steeper than 9.8 K/km")
            if nm in ("saber", "lidar"):
                if not A["step2_rel"] < 0:
                    why.append(f"s{sd} {nm} 2 km step crps {A['step2_rel']:+.2%}")
                if not COV_LO <= A["cov90_36_76"] <= COV_HI:
                    why.append(f"s{sd} {nm} cov90 {A['cov90_36_76']:.3f}")
                if not A["out998_36_76"] <= 0.5 * B["out998_36_76"]:
                    why.append(f"s{sd} {nm} beyond 99.8 % {A['out998_36_76']:.4f} vs base {B['out998_36_76']:.4f}")
            elif A["cov90_36_76"] > COV_MLS:
                why.append(f"s{sd} mls cov90 {A['cov90_36_76']:.3f} > {COV_MLS}")
            if nm in ("saber", "mls"):
                for k, v in A["p_rel"].items():
                    if not v <= 0.01:
                        why.append(f"s{sd} {nm} p{k} crps {v:+.2%}")
    if not uv_same:
        why.append("winds not bit for bit")
    if nbad:
        why.append(f"{nbad} failed cases")
    return {"pass": not why, "why": why}


def selftest():
    R81.selftest()
    base = {"steep_n": 0, "out998_36_76": 0.06}
    good = {"rel": -0.03, "d_ci": [-1, -2, -0.1], "steep_n": 0, "step2_rel": -0.01, "cov90_36_76": 0.86, "out998_36_76": 0.01,
            "p_rel": {"56": 0.0, "66": 0.005, "74": -0.01}}
    o = {"sets": {nm: {8: {"n": 5, "base": dict(base), "S": dict(good)}} for nm in ("saber", "lidar", "mls")}}
    o["sets"]["mls"][8]["S"]["cov90_36_76"] = 0.93
    assert judge(o, [8], True, 0)["pass"]
    for nm, k, v in (("mls", "cov90_36_76", 0.95), ("saber", "out998_36_76", 0.031), ("lidar", "cov90_36_76", 0.83),
                     ("mls", "rel", 0.001), ("lidar", "step2_rel", 0.0), ("saber", "steep_n", 1)):
        o2 = {"sets": {s: {8: {"n": 5, "base": dict(base), "S": dict(o["sets"][s][8]["S"])}} for s in o["sets"]}}
        o2["sets"][nm][8]["S"][k] = v
        assert not judge(o2, [8], True, 0)["pass"], (nm, k, v)
    o2 = {"sets": {s: {8: {"n": 5, "base": dict(base), "S": dict(o["sets"][s][8]["S"], p_rel={"56": 0.011, "66": 0, "74": 0})}}
                   for s in o["sets"]}}
    assert not judge(o2, [8], True, 0)["pass"]
    o2["sets"]["saber"][8]["S"]["p_rel"] = o2["sets"]["mls"][8]["S"]["p_rel"] = good["p_rel"]
    assert judge(o2, [8], True, 0)["pass"]                       # lidar has no pressure rule
    assert not judge(o, [8], False, 0)["pass"] and not judge(o, [8], True, 1)["pass"]
    t = pd.Timestamp("2022-01-01")
    a = [("saber", 1.0, 2.0, t, None), ("saber", 1.0, 2.0, t + pd.Timedelta(hours=12), None)]
    assert len(fresh(a, a[:1], 0, 0, 0)) == 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out")
    ap.add_argument("--lidar", default="data/raw/ndacc_lidar_T.npz")
    ap.add_argument("--mls-cache", default="data/kit/v3/f1a/shift_mls_cache_2223.npz")
    ap.add_argument("--n-saber", type=int, default=600)
    ap.add_argument("--lidar-per-site", type=int, default=120)
    ap.add_argument("--n-mls", type=int, default=600)
    ap.add_argument("--n", type=int, default=96)
    ap.add_argument("--seeds", type=int, nargs="+", default=[8, 9])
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
    if api.UPPER_T_CURVE is not None or api.UPPER_T_SHAPE is not None or api.UPPER_T_SHAPE_SMOOTH:
        sys.exit("UPPER_T_CURVE / UPPER_T_SHAPE / UPPER_T_SHAPE_SMOOTH on by default: the base arm would not be today")
    zo = uf.Z[uf.OUT_K].astype(float)
    # the s1.177 / s1.179 judges' cases (same calls and seeds in both) and the s1.181 judge's, so none is used again
    s_all = M.saber_cases(10 ** 9, 0)
    l_all = M.lidar_cases(a.lidar, zo, 2000, 2021, 0, 0, 1)
    s77 = M.saber_cases(600, 0)
    l77 = M.lidar_cases(a.lidar, zo, 2000, 2021, 600, 0, 1)
    m79 = M.J.mls_cases(a.mls_cache, 300, 0)
    s81 = fresh(s_all, s77, 0, 600, 3)
    l81 = fresh(l_all, l77, 120, 0, 4)
    cases = fresh(sat_cases("saber"), s77 + s81, 0, a.n_saber, 11)
    lid = fresh(l_all, l77 + l81, a.lidar_per_site, 0, 12)
    cases += lid
    mls_all = sat_cases("mls")
    cases += fresh(mls_all, m79, 0, a.n_mls, 13)
    gone = sorted({c[0] for c in l_all} - {c[0] for c in lid})
    cnt = pd.Series([c[0].split(":")[0] for c in cases]).value_counts().to_dict()
    per_site = pd.Series([c[0] for c in lid]).value_counts().sort_index().to_dict()
    print(f"cases {cnt}; lidar per site {per_site}; sites with no fresh night {gone}; arms {list(ARMS)}; seeds {a.seeds}; n {a.n}",
          flush=True)
    keys = ("crps", "step", "cov", "out9", "steep", "pmax", "pcrps")
    rec = {(arm, sd): {k: [] for k in keys + ("src",)} for arm in ARMS for sd in a.seeds}
    t0, nbad, uv_same = time.time(), 0, True
    for k, case in enumerate(cases):
        try:
            r, same = run_case(api, uf, zo, case, a.n, a.seeds)
        except Exception as e:                                   # one bad case must not kill the run; counted below
            set_arm(api, "base")
            nbad += 1
            print(f"  case {k} {case[0]} {case[3]} failed: {type(e).__name__}: {e}", flush=True)
            continue
        uv_same &= same
        for key, d in r.items():
            R = rec[key]
            for kk in keys:
                if kk in d:
                    R[kk].append(d[kk])
                elif kk == "pcrps":
                    R[kk].append(np.full(len(P_H), np.nan))
            R["src"].append(case[0])
        if k % 50 == 0:
            print(f"  {k + 1}/{len(cases)} {time.time() - t0:.0f}s winds same so far {uv_same}", flush=True)
    out = {"n_cases": len(cases), "failed_cases": nbad, "n": a.n, "seeds": a.seeds, "arms": {k: list(map(str, v)) for k, v in ARMS.items()},
           "lidar_per_site": per_site, "sites_without_fresh": gone, "zo": zo.tolist(), "winds_bit_for_bit": bool(uv_same),
           "rule": {"cov90": [COV_LO, COV_HI], "cov90_mls_max": COV_MLS, "perfect_cov90_n96": 0.882, "p_heights_m": list(P_H)},
           "sets": {}}
    for setname, se in (("saber", False), ("lidar", True), ("mls", False)):
        out["sets"][setname] = summarise(rec, a.seeds, setname, se)
    v = judge(out, a.seeds, uv_same, nbad)
    out["verdict"] = {"S": v, "s1187": "PASS" if v["pass"] else "FAIL"}
    for nm, S in out["sets"].items():
        for sd, row in S.items():
            if not row.get("n"):
                continue
            A, B = row["S"], row["base"]
            print(f"{nm} seed {sd} n {row['n']}: base CRPS {B['crps_36_76']:.3f} step2 {B['step2']:.3f} cov {B['cov90_36_76']:.3f} "
                  f"out99.8 {B['out998_36_76']:.4f} steep {B['steep_n']}", flush=True)
            print(f"   S: {A['rel']:+.2%} ci [{A['d_ci'][1]:+.4f}, {A['d_ci'][2]:+.4f}] step2 {A['step2_rel']:+.2%} "
                  f"cov {A['cov90_36_76']:.3f} out99.8 {A['out998_36_76']:.4f} steep {A['steep_n']} max cooling {A['max_cooling_K_km']:.2f}"
                  + (" p " + " ".join(f"{k}:{x:+.2%}" for k, x in A["p_rel"].items()) if "p_rel" in A else "")
                  + ("  sites " + " ".join(f"{s.split(':')[-1]}:{x:+.1%}" for s, x in A["site_rel"].items()) if "site_rel" in A else ""),
                  flush=True)
    print("winds bit for bit:", uv_same, " failed cases:", nbad, flush=True)
    print("s1.187 verdict:", json.dumps(out["verdict"]), flush=True)
    tmp = a.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, indent=1)
    os.replace(tmp, a.out)


if __name__ == "__main__":
    main()
