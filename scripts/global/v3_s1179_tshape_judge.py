"""s1.179: end-to-end judge of the opt-in learned T noise shape above 34 km (api.UPPER_T_SHAPE, t_shape.npz) on served members.

Arms (all extension balloon_msis_f1a, everything else at its default):
  base = today,  CK = s1.177 curve + sd factor (UPPER_T_CURVE, UPPER_T_CURVE_SD True; the reference of the row),
  S = UPPER_T_SHAPE (curve + per-cell covariance, 9.8 K/km limit; replaces the 6 km correlation and the sd factor).
api.monte_carlo(n=96 default, seeds 0 and 1, top 80 km, 1 km step) at each truth profile; T draws interpolated to the
geometric heights of the F1a output levels (geopotential 36-76 km, 2 km apart).

Truth (no 2024+; shape and curve were fit on SABER 2016-21): same sets as the s1.177 judge, SABER DEV 2022-23 (600),
lidar 2000-2021 (<= 600 nights per site, sites equal), reported only lidar DEV (300) and MLS DEV (300).

Rule (V3_SPRINT_PLAN s1.179, set before the run; S PASSes only if every point holds on both seeds):
  1. SABER DEV: CRPS of the 2 km T step (output levels, both ends in 36-70 km) S/CK - 1 <= -5 %, bootstrap 95 % CI of
     the per-profile S - CK with upper end < 0.
  2. T CRPS 36-70 km S/CK - 1 <= +0.5 % on SABER DEV and on lidar (sites equal).
  3. energy score of T 36-70 km (each level weighted by 1 / sd of the set's truth; profiles with >= 8 finite levels),
     S - CK: CI lower end > 0 = fail, on SABER DEV and on lidar.
  4. no member layer between output levels 36-76 km steeper than 9.8 K/km (share 0 on every set); the 74-76 km layer
     share and the count per layer are also reported (the 70-85 km MSIS fairing is part of the served column).
  5. SABER DEV: pooled 2 km step variance drawn / seen (mean member variance of the step over mean squared truth minus
     member-mean step, steps 36-70 km, a7_shape_rocket.py) within .7-1.3; the 34-36 km step is reported apart.
  6. u and v draws bit for bit identical to base on every case; no failed cases.
Reported, not judged: lidar steps, lidev, MLS, cov90 48-70 km next to the value a perfect n-member ensemble reaches
(np.quantile 5-95 %), steep share of the truth (SABER 2 km layers about 0.24 %), 1 km steep share 34-80 km, S vs base.
The default stays off either way (the user's choice).

    PYTHONPATH=. python scripts/global/v3_s1179_tshape_judge.py --out data/kit/v3/upper/laneE/s1179_judge_v1.json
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
SHAPE = "docs/ideas/upper_levels_2026-12-22/scripts_any_date/t_shape.npz"
ARMS = {"base": (None, True, None), "CK": (CURVE, True, None), "S": (None, True, SHAPE)}
STEEP = 9.8 + 1e-6                 # K/km; members held exactly at the 9.8 limit are not steeper (float ties)
SETS = (("saber", False), ("lidar", True), ("lidev", True), ("mls", False))


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


K = _mod("v3_s1177_tcurve_judge")
crps_ens = K.crps_ens
boot_strat, gmean = K.boot_strat, K.gmean


def set_arm(api, arm):
    api.UPPER_T_CURVE, api.UPPER_T_CURVE_SD, api.UPPER_T_SHAPE = ARMS[arm]
    api._upper_t_curve.cache_clear()
    api._upper_t_shape.cache_clear()


def energy(x, y, w):
    """energy score of members x (m, k) at truth y (k,) with level weights w; nan when fewer than 8 finite levels."""
    g = np.isfinite(y)
    if g.sum() < 8:
        return np.nan
    xs, ys = x[:, g] * w[g], y[g] * w[g]
    a = np.sqrt(((xs - ys) ** 2).sum(1)).mean()
    b = np.sqrt(((xs[:, None] - xs[None]) ** 2).sum(2)).mean()
    return float(a - 0.5 * b)


def perfect_cov(n, reps=20000, seed=0):
    """share of truth inside np.quantile 5-95 % of n members drawn from the truth's own distribution."""
    r = np.random.default_rng(seed).standard_normal((reps, n + 1))
    q = np.quantile(r[:, :n], [0.05, 0.95], axis=1)
    return float(((r[:, n] >= q[0]) & (r[:, n] <= q[1])).mean())


def run_case(api, uf, zo, case, n, seeds, wts):
    src, la, lo, t, y = case
    site = api.LaunchSite("judge", la, lo, 0.0)
    zg = uf.geometric(zo)
    z34 = float(uf.geometric(np.array([34_000.0]))[0])
    band = (zo >= 36_000) & (zo <= 70_000)
    sb = band[:-1] & band[1:]                                    # 2 km steps with both ends in 36-70 km
    w = wts[src.split(":")[0]]
    res, uv = {}, {}
    for arm in ARMS:
        set_arm(api, arm)
        for sd in seeds:
            mc = api.monte_carlo(site, t, tz="UTC", n=n, seed=sd, top_m=80_000, step_m=1000, extension="balloon_msis_f1a")
            alt = mc.mean["alt_m"].to_numpy()
            T = np.asarray(mc.values("temp"), float)
            x = np.array([np.interp(zg, alt, r) for r in T])
            x34 = np.array([np.interp(z34, alt, r) for r in T])
            q = np.quantile(x, [0.05, 0.95], axis=0)
            inside = ((y >= q[0]) & (y <= q[1])).astype(float)
            inside[~np.isfinite(y)] = np.nan
            dx, dy = np.diff(x, axis=1), np.diff(y)
            stc = np.where(sb, crps_ens(dx, dy), np.nan)
            g = np.isfinite(dy) & sb
            vd = float(dx.var(0)[g].sum()), float(((dy - dx.mean(0)) ** 2)[g].sum()), int(g.sum())
            d34 = x[:, 0] - x34                                      # 34-36 km step of the members (truth has no 34 km)
            lap = -np.diff(x, axis=1) / (np.diff(zg) / 1000.0)
            b1 = (alt >= 34_000) & (alt <= 80_000)
            lap1 = -np.diff(T[:, b1], axis=1) / (np.diff(alt[b1]) / 1000.0)
            res[(arm, sd)] = dict(crps=crps_ens(x, y), step=stc, inside=inside, vd=vd, es=energy(x[:, band], y[band], w[band]),
                                  steep=(int((lap > STEEP).sum()), int(lap.size)),
                                  steep_top=(int((lap[:, -1] > STEEP).sum()), int(lap.shape[0])),
                                  steep_layer=(lap > STEEP).sum(0).astype(int).tolist(), steep1=(int((lap1 > STEEP).sum()), int(lap1.size)),
                                  d34=(float(d34.var()), float(d34.mean())))
            uv[(arm, sd)] = (np.asarray(mc.values("u"), float), np.asarray(mc.values("v"), float))
    set_arm(api, "base")
    same = all(np.array_equal(uv[(a, sd)][i], uv[("base", sd)][i], equal_nan=True)
               for a in ARMS for sd in seeds for i in (0, 1))
    return res, same


def selftest():
    K.selftest()
    rng = np.random.default_rng(0)
    y = rng.standard_normal(21)
    x = y[None] + 0.0 * rng.standard_normal((50, 21))
    assert abs(energy(x, y, np.ones(21))) < 1e-12                     # all members on the truth: score 0
    yb = y.copy()
    yb[:15] = np.nan
    assert np.isnan(energy(x, yb, np.ones(21)))
    assert 0.80 < perfect_cov(24, 4000) < 0.86                       # finite-member coverage, peer value .831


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
        pp, ps, pe = {}, {}, {}
        for a in ARMS:
            R = rec[(a, sd)]
            C = np.array(R["crps"])[sel]
            pp[a] = np.nanmean(np.where(band[None], C, np.nan), 1)
            ps[a] = np.nanmean(np.array(R["step"])[sel], 1)
            pe[a] = np.array(R["es"])[sel]
        row = {"n": int(sel.sum())}
        for a in ARMS:
            R = rec[(a, sd)]
            vd = np.array(R["vd"])[sel]
            st, st1, stt = np.array(R["steep"])[sel], np.array(R["steep1"])[sel], np.array(R["steep_top"])[sel]
            d34 = np.array(R["d34"])[sel]
            row[a] = {"crps_36_70": gmean(pp[a], grp), "step2": gmean(ps[a], grp), "energy": gmean(pe[a], grp),
                      "cov90_48_70": float(np.nanmean(np.array(R["inside"])[sel][:, cov_k])),
                      "var_ratio2": float(vd[:, 0].sum() / max(vd[:, 1].sum(), 1e-12)),
                      "steep_share": float(st[:, 0].sum() / max(st[:, 1].sum(), 1)),
                      "steep_share_74_76": float(stt[:, 0].sum() / max(stt[:, 1].sum(), 1)),
                      "steep_by_layer": np.array(R["steep_layer"])[sel].sum(0).astype(int).tolist(),
                      "steep1_share_34_80": float(st1[:, 0].sum() / max(st1[:, 1].sum(), 1)),
                      "step34_36_sd": float(np.sqrt(np.mean(d34[:, 0])))}
            for ref in {"S": ("CK", "base"), "CK": ("base",)}.get(a, ()):
                for key, P in (("crps_36_70", pp), ("step2", ps), ("energy", pe)):
                    m, lo, hi = boot_strat(P[a] - P[ref], grp)
                    row[a][f"{key}_rel_{ref}"] = row[a][key] / gmean(P[ref], grp) - 1.0
                    row[a][f"{key}_ci_{ref}"] = [m, lo, hi]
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
    ap.add_argument("--n", type=int, default=96)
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
    if api.UPPER_T_CURVE is not None or api.UPPER_T_SHAPE is not None:
        sys.exit("UPPER_T_CURVE / UPPER_T_SHAPE on by default: the base arm would not be today")
    zo = uf.Z[uf.OUT_K].astype(float)
    cases = K.saber_cases(a.n_saber, 0)
    cases += K.lidar_cases(a.lidar, zo, 2000, 2021, a.lidar_per_site, 0, 1)
    cases += [("lidev" + c[0][5:],) + c[1:] for c in K.lidar_cases(a.lidar, zo, 2022, 2023, 0, a.n_lidar_dev, 2)]
    cases += K.J.mls_cases(a.mls_cache, a.n_mls, 0)
    kinds = sorted({c[0].split(":")[0] for c in cases})
    wts, obs_steep = {}, {}
    for k in kinds:
        Y = np.array([c[4] for c in cases if c[0].split(":")[0] == k], float)
        s = np.nanstd(Y, 0)
        wts[k] = 1.0 / np.where(np.isfinite(s) & (s > 0), s, 1.0)
        dy = -np.diff(Y, axis=1) / (np.diff(uf.geometric(zo)) / 1000.0)
        obs_steep[k] = float((dy > STEEP)[np.isfinite(dy)].mean())
    pc = perfect_cov(a.n)
    cnt = pd.Series([c[0].split(":")[0] for c in cases]).value_counts().to_dict()
    print(f"cases {cnt}; arms {list(ARMS)}; seeds {a.seeds}; n {a.n}; perfect-ensemble cov90 at n {a.n}: {pc:.3f}; "
          f"truth steep share (2 km layers) {json.dumps({k: round(v, 4) for k, v in obs_steep.items()})}", flush=True)
    keys = ("crps", "step", "inside", "vd", "es", "steep", "steep_top", "steep_layer", "steep1", "d34")
    rec = {(arm, sd): {**{k: [] for k in keys}, "src": []} for arm in ARMS for sd in a.seeds}
    t0, nbad, uv_same = time.time(), 0, True
    for k, case in enumerate(cases):
        try:
            r, same = run_case(api, uf, zo, case, a.n, a.seeds, wts)
        except Exception as e:                                   # one bad case must not kill the run; counted below
            set_arm(api, "base")
            nbad += 1
            print(f"  case {k} {case[0]} {case[3]} failed: {type(e).__name__}: {e}", flush=True)
            continue
        uv_same &= same
        for key, v in r.items():
            for kk in keys:
                rec[key][kk].append(v[kk])
            rec[key]["src"].append(case[0])
        if k % 50 == 0:
            print(f"  {k + 1}/{len(cases)} {time.time() - t0:.0f}s winds same so far {uv_same}", flush=True)
    out = {"n_cases": len(cases), "failed_cases": nbad, "n": a.n, "seeds": a.seeds, "arms": {k: list(map(str, v)) for k, v in ARMS.items()},
           "perfect_cov90": pc, "truth_steep_share": obs_steep, "winds_bit_for_bit": bool(uv_same), "sets": {}}
    for setname, se in SETS:
        out["sets"][setname] = summarise(rec, zo, a.seeds, setname, se)
    why = []
    for sd in a.seeds:
        Sb, L = out["sets"]["saber"][sd], out["sets"]["lidar"][sd]
        if not Sb.get("n") or not L.get("n"):
            why.append(f"s{sd}: empty set")
            continue
        A = Sb["S"]
        if not (A["step2_rel_CK"] <= -0.05 and A["step2_ci_CK"][2] < 0):
            why.append(f"s{sd} SABER 2 km step {A['step2_rel_CK']:+.1%} ci_hi {A['step2_ci_CK'][2]:+.3f}")
        for nm, X in (("SABER", Sb), ("lidar", L)):
            if X["S"]["crps_36_70_rel_CK"] > 0.005:
                why.append(f"s{sd} {nm} T CRPS {X['S']['crps_36_70_rel_CK']:+.2%}")
            if X["S"]["energy_ci_CK"][1] > 0:
                why.append(f"s{sd} {nm} energy {X['S']['energy_rel_CK']:+.2%} ci_lo {X['S']['energy_ci_CK'][1]:+.4f}")
        for nm, _ in SETS:
            X = out["sets"][nm][sd]
            if X.get("n") and X["S"]["steep_share"] > 0:
                why.append(f"s{sd} {nm} steep {X['S']['steep_share']:.5f} > 0")
        if not 0.7 <= A["var_ratio2"] <= 1.3:
            why.append(f"s{sd} SABER step var ratio {A['var_ratio2']:.2f}")
    if not uv_same:
        why.append("winds not bit for bit")
    if nbad:
        why.append(f"{nbad} failed cases")
    out["verdict"] = {"s1179": "PASS" if not why else "FAIL", "why": why}
    for nm, S in out["sets"].items():
        for sd, row in S.items():
            if not row.get("n"):
                continue
            print(f"{nm} seed {sd} n {row['n']} (perfect cov90 {pc:.3f}, truth steep {obs_steep.get(nm, float('nan')):.4f}):", flush=True)
            for arm in ARMS:
                X = row[arm]
                line = (f"   {arm:4s} T {X['crps_36_70']:.3f} step2 {X['step2']:.3f} ES {X['energy']:.4f} cov {X['cov90_48_70']:.3f} "
                        f"var2 {X['var_ratio2']:.2f} steep {X['steep_share']:.5f} top {X['steep_share_74_76']:.5f} steep1km {X['steep1_share_34_80']:.5f} sd34-36 {X['step34_36_sd']:.2f}")
                for ref in ("CK", "base"):
                    if f"crps_36_70_rel_{ref}" in X:
                        line += (f" | vs {ref}: T {X[f'crps_36_70_rel_{ref}']:+.2%} step2 {X[f'step2_rel_{ref}']:+.1%} "
                                 f"[{X[f'step2_ci_{ref}'][1]:+.3f}, {X[f'step2_ci_{ref}'][2]:+.3f}] ES {X[f'energy_rel_{ref}']:+.2%} "
                                 f"[{X[f'energy_ci_{ref}'][1]:+.4f}, {X[f'energy_ci_{ref}'][2]:+.4f}]")
                print(line, flush=True)
    print("winds bit for bit:", uv_same, " failed cases:", nbad, flush=True)
    print("s1.179 verdict:", json.dumps(out["verdict"]), flush=True)
    tmp = a.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, indent=1)
    os.replace(tmp, a.out)


if __name__ == "__main__":
    main()
