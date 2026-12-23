"""s1.181: fair re-check of s1.177 (opt-in F1a T height curve, api.UPPER_T_CURVE + sd factor = arm CK) on fresh served cases.

Same bundle as s1.177 (curve_fit.npz), no refit. Arms base and CK (extension balloon_msis_f1a, everything else default).
api.monte_carlo(n=96, seeds 2 and 3, top 80 km, 1 km step); T draws interpolated to the geometric heights of the F1a output
levels (geopotential 36-76 km, 2 km apart), as in s1.177.

Fresh cases (none of the s1.177 judge's cases; no 2024+):
  SABER DEV 2022-23   600 profiles drawn (seed 3) from those s1.177 did not use
  lidar 2000-2021     up to 120 nights per site (seed 4) from those s1.177 did not use, sites equal (a site with none left
                      drops out and is listed)
  reported only:      lidar DEV 2022-23, up to 300 nights s1.177 did not use (seed 5)

Rule (V3_SPRINT_PLAN s1.181, set 2026-12-23 before the run; a changed rule, a proposal: the user decides if it counts;
CK PASSes only if every point holds on both seeds):
  1. T CRPS 36-70 km: CK/base - 1 <= -5 % on SABER and on lidar (sites equal), bootstrap 95 % CI upper end < 0.
  2. lidar, sites equal: no band of (36-46, 48-56, 58-66, 68-76 km) worse than base by over 1 %.
  3. SABER cov90 (truth inside the members' 5-95 % range) at 48-70 km within .832-.932 (.05 around .882, the value for
     96 perfect members with np.quantile).
  4. share of member 2 km layers (F1a output levels, 36-76 km) steeper than 9.8 K/km not above the observed SABER share,
     0.24 %; checked on SABER and lidar, lidar DEV reported. A layer counts above 9.8 + 1e-6 K/km (float ties not).
  5. kink where the MSIS blend starts: arm - base <= 1 K/km (SABER, lidar, lidar DEV).
  6. u and v draws bit for bit identical to base on every case.
Reported only (not a rule): share of truth values 36-76 km outside the members' 0.1-99.9 % range (right is .002).
The s1.177 verdict (FAIL 0x3) does not change whatever this gives.

    PYTHONPATH=. python scripts/global/v3_s1181_tcurve_recheck_judge.py --out data/kit/v3/upper/laneE/s1181_judge_v1.json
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


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


M = _mod("v3_s1177_tcurve_judge")
ARMS = {"base": M.ARMS["base"], "CK": M.ARMS["CK"]}
BANDS = M.BANDS
STEEP = 9.8 + 1e-6
COV_LO, COV_HI = 0.832, 0.932
OBS_STEEP = 0.0024


def _key(c):
    return (c[0], round(c[1], 6), round(c[2], 6), pd.Timestamp(c[3]))


def fresh(pool, used, per_group, total, seed):
    """cases of pool not in used; up to per_group per source (sorted), then up to total, drawn with seed."""
    u = {_key(c) for c in used}
    left = [c for c in pool if _key(c) not in u]
    r = np.random.default_rng(seed)
    if per_group:
        keep = []
        for s in sorted({c[0] for c in left}):
            k = [j for j, c in enumerate(left) if c[0] == s]
            keep += sorted(r.choice(k, min(per_group, len(k)), replace=False).tolist())
        left = [left[j] for j in sorted(keep)]
    if total and len(left) > total:
        left = [left[j] for j in np.sort(r.choice(len(left), total, replace=False))]
    return left


def set_arm(api, arm):
    api.UPPER_T_CURVE, api.UPPER_T_CURVE_SD = ARMS[arm]
    api._upper_t_curve.cache_clear()


def run_case(api, uf, zo, case, n, seeds, zb):
    src, la, lo, t, y = case
    site = api.LaunchSite("judge", la, lo, 0.0)
    zg = uf.geometric(zo)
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
            q9 = np.quantile(x, [0.001, 0.999], axis=0)                 # reported only: truth outside the 99.8 % range
            out9 = ((y < q9[0]) | (y > q9[1])).astype(float)
            out9[~np.isfinite(y)] = np.nan
            lap = -np.diff(x, axis=1) / (np.diff(zg) / 1000.0)
            Tb = np.array([np.interp([zb - 2000, zb, zb + 2000], alt, r) for r in T])
            kink = abs(float(np.mean((Tb[:, 2] - Tb[:, 1]) / 2.0 - (Tb[:, 1] - Tb[:, 0]) / 2.0)))
            res[(arm, sd)] = (M.crps_ens(x, y), inside, int((lap > STEEP).sum()), int(lap.size), kink, out9)
            uv[(arm, sd)] = (np.asarray(mc.values("u"), float), np.asarray(mc.values("v"), float))
    set_arm(api, "base")
    same = all(np.array_equal(uv[(a, sd)][i], uv[("base", sd)][i], equal_nan=True)
               for a in ARMS for sd in seeds for i in (0, 1))
    return res, same


def summarise(rec, zo, seeds, setname, site_equal):
    S = {}
    band = (zo >= 36_000) & (zo <= 70_000)
    cov_k = (zo >= 48_000) & (zo <= 70_000)
    for sd in seeds:
        src = np.array(rec[("base", sd)]["src"])
        sel = np.array([s.startswith(setname) for s in src])
        if not sel.any():
            S[sd] = {"n": 0}
            continue
        grp = src[sel] if site_equal else np.array(["all"] * int(sel.sum()))
        C = {a: np.array(rec[(a, sd)]["crps"])[sel] for a in ARMS}
        pp = {a: np.nanmean(np.where(band[None], C[a], np.nan), 1) for a in ARMS}
        row = {"n": int(sel.sum()), "sites": {s: int((grp == s).sum()) for s in sorted(set(grp))}}
        for a in ARMS:
            cov = np.array(rec[(a, sd)]["cov"])[sel]
            o9 = np.array(rec[(a, sd)]["out9"])[sel]
            st = np.array(rec[(a, sd)]["steep"])[sel]
            row[a] = {"crps_36_70": M.gmean(pp[a], grp), "cov90_48_70": float(np.nanmean(cov[:, cov_k])),
                      "steep_share": float(st[:, 0].sum() / max(st[:, 1].sum(), 1)),
                      "kink": float(np.mean(np.array(rec[(a, sd)]["kink"])[sel])),
                      "out998_36_76": float(np.nanmean(o9)),
                      "bands": {f"{z0 // 1000}-{z1 // 1000}": M.gmean(np.nanmean(np.where(((zo >= z0) & (zo <= z1))[None], C[a], np.nan), 1), grp)
                                for z0, z1 in BANDS}}
            if a != "base":
                m, lo, hi = M.boot_strat(pp[a] - pp["base"], grp)
                row[a]["rel"] = row[a]["crps_36_70"] / row["base"]["crps_36_70"] - 1.0
                row[a]["d_ci"] = [m, lo, hi]
                row[a]["band_rel"] = {b: row[a]["bands"][b] / row["base"]["bands"][b] - 1.0 for b in row["base"]["bands"]}
                if site_equal:
                    row[a]["site_rel"] = {s: float(np.nanmean(pp[a][grp == s]) / np.nanmean(pp["base"][grp == s]) - 1.0)
                                          for s in sorted(set(grp))}
        S[sd] = row
    return S


def judge(out, seeds, uv_same, nbad):
    why = []
    for sd in seeds:
        Sb, L = out["sets"]["saber"][sd], out["sets"]["lidar"][sd]
        if not Sb.get("n") or not L.get("n"):
            why.append(f"s{sd}: empty set")
            continue
        for nm, S in (("SABER", Sb), ("lidar", L)):
            if not (S["CK"]["rel"] <= -0.05 and S["CK"]["d_ci"][2] < 0):
                why.append(f"s{sd} {nm} {S['CK']['rel']:+.1%} ci_hi {S['CK']['d_ci'][2]:+.3f}")
        for b, v in L["CK"]["band_rel"].items():
            if v > 0.01:
                why.append(f"s{sd} lidar band {b} {v:+.1%}")
        if not COV_LO <= Sb["CK"]["cov90_48_70"] <= COV_HI:
            why.append(f"s{sd} SABER cov90 {Sb['CK']['cov90_48_70']:.3f}")
        for nm in ("saber", "lidar"):
            S = out["sets"][nm][sd]
            if S["CK"]["steep_share"] > OBS_STEEP:
                why.append(f"s{sd} {nm} steep {S['CK']['steep_share']:.4f} > {OBS_STEEP}")
        for nm in ("saber", "lidar", "lidev"):
            S = out["sets"][nm][sd]
            if S.get("n") and S["CK"]["kink"] - S["base"]["kink"] > 1.0:
                why.append(f"s{sd} {nm} kink +{S['CK']['kink'] - S['base']['kink']:.2f} K/km")
    if not uv_same:
        why.append("winds not bit for bit")
    if nbad:
        why.append(f"{nbad} failed cases")
    return {"pass": not why, "why": why}


def selftest():
    M.selftest()
    t = pd.Timestamp("2022-01-01")
    pool = [("lidar:a", 1.0, 2.0, t + pd.Timedelta(days=i), None) for i in range(10)] + \
           [("lidar:b", 3.0, 4.0, t + pd.Timedelta(days=i), None) for i in range(3)]
    used = pool[:4] + pool[10:13]
    f = fresh(pool, used, 120, 0, 4)
    assert len(f) == 6 and all(c[0] == "lidar:a" for c in f) and not ({_key(c) for c in f} & {_key(c) for c in used})
    assert len(fresh(pool, used, 2, 0, 4)) == 2 and len(fresh(pool, [], 0, 5, 4)) == 5
    o = {"sets": {nm: {2: {"n": 5, "base": {"kink": 0.0}, "CK": {"rel": -0.06, "d_ci": [-1, -2, -0.1], "kink": 0.5,
                                                                  "band_rel": {"36-46": 0.0}, "cov90_48_70": 0.85, "steep_share": 0.001}}}
                  for nm in ("saber", "lidar", "lidev")}}
    assert judge(o, [2], True, 0)["pass"]
    o["sets"]["saber"][2]["CK"]["cov90_48_70"] = 0.83
    assert not judge(o, [2], True, 0)["pass"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out")
    ap.add_argument("--lidar", default="data/raw/ndacc_lidar_T.npz")
    ap.add_argument("--n-saber", type=int, default=600)
    ap.add_argument("--lidar-per-site", type=int, default=120)
    ap.add_argument("--n-lidar-dev", type=int, default=300)
    ap.add_argument("--n", type=int, default=96)
    ap.add_argument("--seeds", type=int, nargs="+", default=[2, 3])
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
    if api.UPPER_T_CURVE is not None:
        sys.exit("UPPER_T_CURVE is on by default: the base arm would not be today")
    zo = uf.Z[uf.OUT_K].astype(float)
    zb = float(uf.geometric(np.array([zo[-1]]))[0])
    # the s1.177 judge's cases, rebuilt with its own calls and seeds, so none is used again
    s_all = M.saber_cases(10 ** 9, 0)
    l_all = M.lidar_cases(a.lidar, zo, 2000, 2021, 0, 0, 1)
    d_all = M.lidar_cases(a.lidar, zo, 2022, 2023, 0, 0, 2)
    s77 = M.saber_cases(600, 0)
    l77 = M.lidar_cases(a.lidar, zo, 2000, 2021, 600, 0, 1)
    d77 = M.lidar_cases(a.lidar, zo, 2022, 2023, 0, 300, 2)
    cases = fresh(s_all, s77, 0, a.n_saber, 3)
    lid = fresh(l_all, l77, a.lidar_per_site, 0, 4)
    cases += lid
    cases += [("lidev" + c[0][5:],) + c[1:] for c in fresh(d_all, d77, 0, a.n_lidar_dev, 5)]
    gone = sorted({c[0] for c in l_all} - {c[0] for c in lid})
    cnt = pd.Series([c[0].split(":")[0] for c in cases]).value_counts().to_dict()
    per_site = pd.Series([c[0] for c in lid]).value_counts().sort_index().to_dict()
    print(f"cases {cnt}; lidar per site {per_site}; sites with no fresh night {gone}; arms {list(ARMS)}; seeds {a.seeds}; n {a.n}",
          flush=True)
    rec = {(arm, sd): {"crps": [], "cov": [], "steep": [], "kink": [], "out9": [], "src": []} for arm in ARMS for sd in a.seeds}
    t0, nbad, uv_same = time.time(), 0, True
    for k, case in enumerate(cases):
        try:
            r, same = run_case(api, uf, zo, case, a.n, a.seeds, zb)
        except Exception as e:                                   # one bad case must not kill the run; counted below
            set_arm(api, "base")
            nbad += 1
            print(f"  case {k} {case[0]} {case[3]} failed: {type(e).__name__}: {e}", flush=True)
            continue
        uv_same &= same
        for key, (c, cv, ns, nl, kk, o9) in r.items():
            R = rec[key]
            R["out9"].append(o9); R["crps"].append(c); R["cov"].append(cv); R["steep"].append((ns, nl)); R["kink"].append(kk); R["src"].append(case[0])
        if k % 50 == 0:
            print(f"  {k + 1}/{len(cases)} {time.time() - t0:.0f}s winds same so far {uv_same}", flush=True)
    out = {"n_cases": len(cases), "failed_cases": nbad, "n": a.n, "seeds": a.seeds, "arms": {k: list(map(str, v)) for k, v in ARMS.items()},
           "lidar_per_site": per_site, "sites_without_fresh": gone, "zo": zo.tolist(), "winds_bit_for_bit": bool(uv_same),
           "rule": {"cov90": [COV_LO, COV_HI], "perfect_cov90_n96": 0.882, "obs_steep_saber": OBS_STEEP}, "sets": {}}
    for setname, se in (("saber", False), ("lidar", True), ("lidev", True)):
        out["sets"][setname] = summarise(rec, zo, a.seeds, setname, se)
    v = judge(out, a.seeds, uv_same, nbad)
    out["verdict"] = {"CK": v, "s1181": "PASS" if v["pass"] else "FAIL", "note": "a changed rule (proposal); s1.177 verdict unchanged"}
    for nm, S in out["sets"].items():
        for sd, row in S.items():
            if not row.get("n"):
                continue
            A, B = row["CK"], row["base"]
            print(f"{nm} seed {sd} n {row['n']}: base CRPS {B['crps_36_70']:.3f} cov {B['cov90_48_70']:.3f} (perfect n96 .882) "
                  f"steep {B['steep_share']:.4f} kink {B['kink']:.2f} out99.8 {B['out998_36_76']:.4f} (right .002)", flush=True)
            print(f"   CK: {A['rel']:+.1%} ci [{A['d_ci'][1]:+.3f}, {A['d_ci'][2]:+.3f}] cov {A['cov90_48_70']:.3f} "
                  f"steep {A['steep_share']:.4f} (obs SABER {OBS_STEEP}) kink {A['kink']:.2f} out99.8 {A['out998_36_76']:.4f} bands "
                  + " ".join(f"{b}:{x:+.1%}" for b, x in A["band_rel"].items())
                  + ("  sites " + " ".join(f"{s.split(':')[-1]}:{x:+.1%}" for s, x in A["site_rel"].items()) if "site_rel" in A else ""),
                  flush=True)
    print("winds bit for bit:", uv_same, " failed cases:", nbad, flush=True)
    print("s1.181 verdict:", json.dumps(out["verdict"]), flush=True)
    tmp = a.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, indent=1)
    os.replace(tmp, a.out)


if __name__ == "__main__":
    main()
