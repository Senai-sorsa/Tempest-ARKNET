"""s1.177: end-to-end judge of the opt-in F1a T height curve (api.UPPER_T_CURVE, curve_fit.npz) on served members.

Arms (all extension balloon_msis_f1a, the served default; everything else at its default):
  base = UPPER_T_CURVE None (today),  C = curve only (UPPER_T_CURVE_SD False),  CK = curve + per-level sd factor.
api.monte_carlo(n=24, seeds 0 and 1, top 80 km, 1 km step) at each truth profile; T draws interpolated to the
geometric heights of the F1a output levels (geopotential 36-76 km).

Truth (no 2024+; the curve was fit on SABER 2016-21, so SABER DEV and lidar are out of sample for it):
  SABER DEV 2022-23   600 random profiles of scripts_upper_34_80/cache2/saber_{2022,2023}.npz (time = day + analysis hour)
  lidar 2000-2021     data/raw/ndacc_lidar_T.npz, up to 600 random nights per site (all of a site with fewer), sites equal
  reported only:      lidar DEV 2022-23 (300 random), MLS DEV (300 of shift_mls_cache_2223.npz)

Rule (V3_SPRINT_PLAN s1.177, set before the run; an arm PASSes only if every point holds on both seeds):
  1. T CRPS 36-70 km: arm/base - 1 <= -5 % on SABER DEV and on lidar 2000-2021 (each site's mean, then sites averaged),
     bootstrap 95 % CI of arm - base (per profile; lidar resampled within sites) with upper end < 0.
  2. lidar, sites equal: no band of (36-46, 48-56, 58-66, 68-76 km) worse than base by over 1 %.
  3. SABER cov90 (truth inside the members' 5-95 % range) at 48-70 km within .85-.95.
  4. share of member layers (1 km, 34-80 km) steeper than 9.8 K/km not above base.
  5. kink where the MSIS blend starts (geometric height of 76 km gph): per profile |members' mean of slope above
     minus slope below| (2 km each side), averaged; arm - base <= 1 K/km.
  6. u and v draws bit for bit identical to base on every case.
Reading: s1.177 PASS if C or CK passes; if both, CK is named when its lidar CRPS is lower, else C. The default stays off
(the user's choice). MLS and MERRA-2 hold the pattern, so MLS can only get worse; it is not a rule.
Note (from instrument_pattern.md): the curve's 36-46 km taper was chosen after seeing lidar nights, so lidar 2000-2021 is
not fully clean; lidar DEV 2022-23 is the clean (small) check and is printed next to it.

    PYTHONPATH=. python scripts/global/v3_s1177_tcurve_judge.py --out data/kit/v3/upper/laneE/s1177_judge_v1.json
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
CURVE = "docs/ideas/upper_levels_2026-12-22/scripts_wind_referee/curve_fit.npz"
CACHE = "docs/ideas/upper_levels_2026-12-22/scripts_upper_34_80/cache2"
ARMS = {"base": (None, True), "C": (CURVE, False), "CK": (CURVE, True)}
BANDS = ((36_000, 46_000), (48_000, 56_000), (58_000, 66_000), (68_000, 76_000))


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


J = _mod("f1a_api_judge")
crps_ens = J.crps_ens


def saber_cases(n, seed):
    out = []
    for y in (2022, 2023):
        c = np.load(os.path.join(CACHE, f"saber_{y}.npz"))
        if int(c["year"].max()) > 2023:
            sys.exit("SABER cache holds years > 2023 (locked)")
        for i in range(len(c["T"])):
            t = pd.Timestamp("1970-01-01") + pd.Timedelta(days=int(c["day"][i])) + pd.Timedelta(hours=int(c["hour"][i]))
            out.append(("saber", float(c["lat"][i]), float(((c["lon"][i] + 180.0) % 360.0) - 180.0), t, c["T"][i, 1:22].astype(float)))
    idx = np.sort(np.random.default_rng(seed).choice(len(out), min(n, len(out)), replace=False))
    return [out[i] for i in idx]


def lidar_cases(path, zo, y0, y1, per_site, total, seed):
    LJ = _mod("f1a_lidar_judge")
    lid = LJ.L.load_lidar(path)
    out = []
    for i in np.flatnonzero((lid["year"] >= y0) & (lid["year"] <= y1)):
        g = LJ.lidar_on_gph(lid["z"][lid["s"][i]:lid["e"][i]], lid["T"][lid["s"][i]:lid["e"][i]], zo)
        if np.isfinite(g).sum() < 5:
            continue
        t = pd.Timestamp(lid["time"][i].astype("datetime64[s]"))
        out.append(("lidar:" + str(lid["site"][i]), float(lid["lat"][i]), float(((lid["lon"][i] + 180.0) % 360.0) - 180.0), t, g))
    r = np.random.default_rng(seed)
    if per_site:
        keep = []
        for s in sorted({c[0] for c in out}):
            k = [j for j, c in enumerate(out) if c[0] == s]
            keep += sorted(r.choice(k, min(per_site, len(k)), replace=False).tolist())
        out = [out[j] for j in sorted(keep)]
    if total and len(out) > total:
        out = [out[j] for j in np.sort(r.choice(len(out), total, replace=False))]
    return out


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
            band = (alt >= 34_000) & (alt <= 80_000)
            lap = -np.diff(T[:, band], axis=1) / (np.diff(alt[band]) / 1000.0)
            Tb = np.array([np.interp([zb - 2000, zb, zb + 2000], alt, r) for r in T])
            kink = abs(float(np.mean((Tb[:, 2] - Tb[:, 1]) / 2.0 - (Tb[:, 1] - Tb[:, 0]) / 2.0)))
            res[(arm, sd)] = (crps_ens(x, y), inside, int((lap > 9.8).sum()), int(lap.size), kink)
            uv[(arm, sd)] = (np.asarray(mc.values("u"), float), np.asarray(mc.values("v"), float))
    set_arm(api, "base")
    same = all(np.array_equal(uv[(a, sd)][i], uv[("base", sd)][i], equal_nan=True)
               for a in ARMS for sd in seeds for i in (0, 1))
    return res, same


def boot_strat(d, groups, n=2000, seed=0):
    """mean over groups of the group means of d, with a bootstrap resampling inside each group."""
    gs = sorted(set(groups))
    parts = [d[(groups == g) & np.isfinite(d)] for g in gs]
    parts = [p for p in parts if len(p)]
    r = np.random.default_rng(seed)
    m = np.array([np.mean([p[r.integers(0, len(p), len(p))].mean() for p in parts]) for _ in range(n)])
    return float(np.mean([p.mean() for p in parts])), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def gmean(v, groups):
    gs = sorted(set(groups))
    return float(np.mean([np.nanmean(v[groups == g]) for g in gs if np.isfinite(v[groups == g]).any()]))


def selftest():
    J.selftest()
    d = np.r_[np.full(10, 1.0), np.full(90, 3.0)]
    g = np.array(["a"] * 10 + ["b"] * 90)
    m, lo, hi = boot_strat(d, g)
    assert m == 2.0 and lo == hi == 2.0                                  # sites equal, not nights equal
    assert gmean(d, g) == 2.0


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
            st = np.array(rec[(a, sd)]["steep"])[sel]
            row[a] = {"crps_36_70": gmean(pp[a], grp), "cov90_48_70": float(np.nanmean(cov[:, cov_k])),
                      "steep_share": float(st[:, 0].sum() / max(st[:, 1].sum(), 1)),
                      "kink": float(np.mean(np.array(rec[(a, sd)]["kink"])[sel])),
                      "bands": {f"{z0 // 1000}-{z1 // 1000}": gmean(np.nanmean(np.where(((zo >= z0) & (zo <= z1))[None], C[a], np.nan), 1), grp)
                                for z0, z1 in BANDS}}
            if a != "base":
                m, lo, hi = boot_strat(pp[a] - pp["base"], grp)
                row[a]["rel"] = row[a]["crps_36_70"] / row["base"]["crps_36_70"] - 1.0
                row[a]["d_ci"] = [m, lo, hi]
                row[a]["band_rel"] = {b: row[a]["bands"][b] / row["base"]["bands"][b] - 1.0 for b in row["base"]["bands"]}
                if site_equal:
                    row[a]["site_rel"] = {s: float(np.nanmean(pp[a][grp == s]) / np.nanmean(pp["base"][grp == s]) - 1.0)
                                          for s in sorted(set(grp))}
        S[sd] = row
    return S


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out")
    ap.add_argument("--lidar", default="data/raw/ndacc_lidar_T.npz")
    ap.add_argument("--mls-cache", default="data/kit/v3/f1a/shift_mls_cache_2223.npz")
    ap.add_argument("--n-saber", type=int, default=600)
    ap.add_argument("--lidar-per-site", type=int, default=600)
    ap.add_argument("--n-lidar-dev", type=int, default=300)
    ap.add_argument("--n-mls", type=int, default=300)
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1])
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
    cases = saber_cases(a.n_saber, 0)
    cases += lidar_cases(a.lidar, zo, 2000, 2021, a.lidar_per_site, 0, 1)
    cases += [("lidev" + c[0][5:],) + c[1:] for c in lidar_cases(a.lidar, zo, 2022, 2023, 0, a.n_lidar_dev, 2)]
    cases += J.mls_cases(a.mls_cache, a.n_mls, 0)
    cnt = pd.Series([c[0].split(":")[0] for c in cases]).value_counts().to_dict()
    print(f"cases {cnt}; arms {list(ARMS)}; seeds {a.seeds}; n {a.n}; blend start {zb:.0f} m", flush=True)
    rec = {(arm, sd): {"crps": [], "cov": [], "steep": [], "kink": [], "src": []} for arm in ARMS for sd in a.seeds}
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
        for key, (c, cv, ns, nl, kk) in r.items():
            R = rec[key]
            R["crps"].append(c); R["cov"].append(cv); R["steep"].append((ns, nl)); R["kink"].append(kk); R["src"].append(case[0])
        if k % 50 == 0:
            print(f"  {k + 1}/{len(cases)} {time.time() - t0:.0f}s winds same so far {uv_same}", flush=True)
    out = {"n_cases": len(cases), "failed_cases": nbad, "n": a.n, "seeds": a.seeds, "arms": {k: list(map(str, v)) for k, v in ARMS.items()},
           "zo": zo.tolist(), "winds_bit_for_bit": bool(uv_same), "sets": {}}
    for setname, se in (("saber", False), ("lidar", True), ("lidev", True), ("mls", False)):
        out["sets"][setname] = summarise(rec, zo, a.seeds, setname, se)
    verdict = {}
    for arm in ("C", "CK"):
        why = []
        for sd in a.seeds:
            Sb, L = out["sets"]["saber"][sd], out["sets"]["lidar"][sd]
            if not Sb.get("n") or not L.get("n"):
                why.append(f"s{sd}: empty set")
                continue
            for nm, S in (("SABER", Sb), ("lidar", L)):
                if not (S[arm]["rel"] <= -0.05 and S[arm]["d_ci"][2] < 0):
                    why.append(f"s{sd} {nm} {S[arm]['rel']:+.1%} ci_hi {S[arm]['d_ci'][2]:+.3f}")
            for b, v in L[arm]["band_rel"].items():
                if v > 0.01:
                    why.append(f"s{sd} lidar band {b} {v:+.1%}")
            if not 0.85 <= Sb[arm]["cov90_48_70"] <= 0.95:
                why.append(f"s{sd} SABER cov90 {Sb[arm]['cov90_48_70']:.3f}")
            for nm in ("saber", "lidar", "lidev", "mls"):
                S = out["sets"][nm][sd]
                if S.get("n") and S[arm]["steep_share"] > S["base"]["steep_share"]:
                    why.append(f"s{sd} {nm} steep {S[arm]['steep_share']:.4f} > {S['base']['steep_share']:.4f}")
                if S.get("n") and S[arm]["kink"] - S["base"]["kink"] > 1.0:
                    why.append(f"s{sd} {nm} kink +{S[arm]['kink'] - S['base']['kink']:.2f} K/km")
        if not uv_same:
            why.append("winds not bit for bit")
        if nbad:
            why.append(f"{nbad} failed cases")
        verdict[arm] = {"pass": not why, "why": why}
    ok = [arm for arm in ("C", "CK") if verdict[arm]["pass"]]
    pick = None
    if len(ok) == 2:
        lc = {arm: np.mean([out["sets"]["lidar"][sd][arm]["crps_36_70"] for sd in a.seeds]) for arm in ok}
        pick = "CK" if lc["CK"] < lc["C"] else "C"
    elif ok:
        pick = ok[0]
    out["verdict"] = {"arms": verdict, "s1177": "PASS" if ok else "FAIL", "pick": pick}
    for nm, S in out["sets"].items():
        for sd, row in S.items():
            if not row.get("n"):
                continue
            print(f"{nm} seed {sd} n {row['n']}: base CRPS {row['base']['crps_36_70']:.3f} cov {row['base']['cov90_48_70']:.3f} "
                  f"steep {row['base']['steep_share']:.4f} kink {row['base']['kink']:.2f}", flush=True)
            for arm in ("C", "CK"):
                A = row[arm]
                print(f"   {arm}: {A['rel']:+.1%} ci [{A['d_ci'][1]:+.3f}, {A['d_ci'][2]:+.3f}] cov {A['cov90_48_70']:.3f} "
                      f"steep {A['steep_share']:.4f} kink {A['kink']:.2f} bands "
                      + " ".join(f"{b}:{v:+.1%}" for b, v in A["band_rel"].items())
                      + ("  sites " + " ".join(f"{s.split(':')[-1]}:{v:+.1%}" for s, v in A["site_rel"].items()) if "site_rel" in A else ""),
                      flush=True)
    print("winds bit for bit:", uv_same, " failed cases:", nbad, flush=True)
    print("s1.177 verdict:", json.dumps(out["verdict"]), flush=True)
    tmp = a.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, indent=1)
    os.replace(tmp, a.out)


if __name__ == "__main__":
    main()
