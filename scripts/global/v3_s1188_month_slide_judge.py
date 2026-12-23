"""s1.188: served judge of the opt-in month slide (monthly tables read as lines between mid-month values, no jump on the 1st).

Arms (everything else at its default, extension balloon_msis_f1a):
  base = today (api.MONTH_SLIDE False, api.MONTH_SLIDE_F1A False)
  ab   = MONTH_SLIDE: (a) QBO index of the 19-34 km extension, (b) MLS wind table of _upper_wind_clim (keep=True)
  abc  = ab + MONTH_SLIDE_F1A: (c) the same keep=True line for the relax climatology inside F1a (no refit)
(d) TIDI 82.5-90 km and (e) the opt-in tropics table are not built (not judged here).

Parts (rule of V3_SPRINT_PLAN s1.188, set 2026-12-23 before any served run):
  0. flag off bit for bit: one _sample before any arm change equals one after all arms ran with the flags back off (the
     unit tests in tests/test_v3_s1188_month_slide.py check the off paths against the step-read code).
  1. whole tool, one seed (b4_whole_tool.py: 8 places, 2019, 12 members, seed 7): rms change over one hour across a month
     end (23:30 -> 00:30 on the 1st) at most 1.3 times the change over the same hour at mid-month (the 15th), u, v, T,
     every reported height 22-76 km.
  2. tropical balloons 2020-21 (data/train/strat_rows.npz, true 16-18 km inputs, the served bundle models/global/strat_v1,
     which was fitted on 1991-2022, so 2020-21 is inside its fit for both arms): u CRPS 19-34 km within 20 deg of the
     equator below base, 10-day-block bootstrap 95 % CI upper end < 0; no belt (<20, 20-50, >50) x variable (u, v, T)
     worse than base by over .3 %. The served month_slide.qbo is checked against the vectorised line used here.
  3. rockets 1969-88 (data/kit/v3/upper/laneE/rocket_served2.npz, b2/b3 inputs, station 051 out): served u at 40-64 km
     (.5 F1a mean + .5 MLS layer) MAE below base, station x month block bootstrap CI upper end < 0. The layer tables are
     asserted equal to the api bundle's.
  4. T CRPS 36-76 km (api.monte_carlo, n 96, seeds 4 and 5) on SABER DEV 2022-23 (300), lidar 2000-2021 (40 nights a
     site, sites equal) and MLS DEV 2022-23 (300): arm / base - 1 <= +.5 % on each set and seed.
Reading: an arm PASSes if 0-4 hold. Row: if (c) alone breaks the T rule, (a), (b) [, (d), (e)] ship without it. The
offline work expects ab to miss part 1 above 34 km (F1a's own month step stays; that is (c)'s part): reported honestly.

    PYTHONPATH=. python scripts/global/v3_s1188_month_slide_judge.py --out data/kit/v3/upper/laneE/s1188_judge_v1.json
"""
import argparse
import importlib.util
import json
import os
import sys
import time

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
UL = os.path.join(ROOT, "docs/ideas/upper_levels_2026-12-22")
ARMS = {"base": (False, False), "ab": (True, False), "abc": (True, True)}
ZW = np.array([1, 5, 10, 14, 18, 22, 28, 34, 40, 50, 60, 70, 76])
STEP_RATIO = 1.3
BELT_WORSE = 0.003
T_WORSE = 0.005


def _mod(name, path=HERE):
    spec = importlib.util.spec_from_file_location(name, os.path.join(path, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def set_arm(api, arm):
    api.MONTH_SLIDE, api.MONTH_SLIDE_F1A = ARMS[arm]


def crps_g(z, s):
    return s * (z * (2 * norm.cdf(z) - 1) + 2 * norm.pdf(z) - 1 / np.sqrt(np.pi))


# ---- part 1: whole tool -------------------------------------------------------------------------------------------
def prof(api, la, lo, t):
    c = api._sample(api.LaunchSite("p", la, lo, 0.), t, None, 12, 7, 80000., 500., dict(extension="balloon_msis_f1a", obs=False))
    alt, cols = np.asarray(c[1]), c[2]
    k = [int(np.argmin(abs(alt - z * 1e3))) for z in ZW]
    return np.stack([np.asarray(cols[v])[:, k] for v in ("u", "v", "T" if "T" in cols else "temp")])


def whole_tool(api):
    out = {}
    for arm in ARMS:
        set_arm(api, arm)
        ch = {"end": [], "mid": []}
        for la, lo in ((60, 60), (45, 90), (30, 20), (10, 0), (-5, 30), (-25, 130), (-45, -70), (68, -110)):
            for m in range(1, 13):
                for nm, a in (("end", pd.Timestamp(2019, m, 1, tz="UTC")), ("mid", pd.Timestamp(2019, m, 15, tz="UTC"))):
                    h = pd.Timedelta(minutes=30)
                    ch[nm].append(prof(api, la, lo, a + h) - prof(api, la, lo, a - h))
        r = {k: np.sqrt(np.mean(np.square(v), axis=(0, 2))) for k, v in ch.items()}      # (3 vars, heights)
        out[arm] = {"end": r["end"].tolist(), "mid": r["mid"].tolist(), "ratio": (r["end"] / r["mid"]).tolist()}
    set_arm(api, "base")
    return out


# ---- part 2: tropical balloons ------------------------------------------------------------------------------------
def qbo_line(tab, t):
    """vectorised month_slide.qbo for observed months (t naive datetime64 inside the record)."""
    s0 = tab.index.values.astype("datetime64[m]").astype(float)
    mid = s0 + tab.index.days_in_month.values * 24 * 60 / 2.0
    h = np.asarray(t, "datetime64[m]").astype(float)
    V = tab[["qbo30", "qbo50"]].to_numpy(float)
    return np.stack([np.interp(h, mid, V[:, j]) for j in (0, 1)], 1)


def qbo_hard(tab, t):
    s0 = tab.index.values.astype("datetime64[m]").astype(float)
    V = tab[["qbo30", "qbo50"]].to_numpy(float)
    return V[np.searchsorted(s0, np.asarray(t, "datetime64[m]").astype(float), "right") - 1]


def balloons(api, n_boot=400):
    from tempest.output import strat_ext as se
    from tempest.output import month_slide as ms
    tab = api._qbo_table()
    ext = api._strat_ext(api.STRAT_BUNDLE)
    d = dict(np.load(os.path.join(ROOT, "data/train/strat_rows.npz")))
    H, t = d["heights"], d["time"]
    yr = t.astype("datetime64[Y]").astype(int) + 1970
    day = t.astype("datetime64[D]").astype(int)
    hj = [int(np.flatnonzero(H == h)[0]) for h in (16e3, 17e3, 18e3, *se.EXT_M)]
    rng = np.random.default_rng(0)
    la = np.abs(d["lat"])
    k = np.flatnonzero((yr >= 2020) & (yr <= 2021) & ((la < 20) | (rng.random(len(t)) < .12)))
    Y = np.stack([d[v][k][:, hj].astype(np.float32) for v in "uvT"], 1)
    Y[Y < -9000] = np.nan
    Y /= 10
    g = np.isfinite(Y[:, :, :3]).all((1, 2))
    Y, k = Y[g], k[g]
    del d["u"], d["v"], d["T"], d["lnp"]
    top = {v: Y[:, i, :3].astype(float) for i, v in enumerate("uvT")}
    tru = (Y[:, :, 3:] - Y[:, :, 2:3]).reshape(len(k), -1)
    tt = t[k].astype("datetime64[m]")
    # the served QBO line equals the vectorised one (300 rows)
    chk = np.random.default_rng(1).choice(len(k), 300, replace=False)
    served = np.stack([ms.qbo(tab, pd.Timestamp(tt[i]), 1, 0)[0][0] for i in chk])
    gap = float(np.abs(served - qbo_line(tab, tt[chk])).max())
    assert gap < 1e-6, f"served month_slide.qbo differs from the line by {gap}"
    ne = len(se.EXT_M)
    C = {}
    for arm, q in (("base", qbo_hard(tab, tt)), ("ab", qbo_line(tab, tt))):
        mu, sd = ext.predict(se.features(d["lat"][k].astype(float), d["lon"][k].astype(float), tt, d["elev"][k].astype(float), top, q))
        C[arm] = crps_g((tru - mu) / sd, sd)
    st = tt.astype("datetime64[M]").astype("datetime64[m]")
    near = np.minimum((tt - st).astype(float), ((tt.astype("datetime64[M]") + 1).astype("datetime64[m]") - tt).astype(float)) < 5 * 1440
    ud, inv = np.unique(day[k] // 10, return_inverse=True)
    wt = rng.multinomial(len(ud), np.full(len(ud), 1 / len(ud)), n_boot)
    lk = la[k]
    res = {"rows": int(len(k)), "tropics": int((lk < 20).sum()), "qbo_check_max_gap": gap, "bundle": api.STRAT_BUNDLE, "cells": {}}
    for zn, m in (("<20", lk < 20), ("<20 near ends", (lk < 20) & near), ("20-50", (lk >= 20) & (lk < 50)), (">50", lk >= 50)):
        for i, v in enumerate("uvT"):
            p, r = (np.nan_to_num(np.where(m[:, None], c[:, i * ne:(i + 1) * ne], 0)).sum(1) for c in (C["ab"], C["base"]))
            P, R = np.bincount(inv, p), np.bincount(inv, r)
            b = (wt @ P) / (wt @ R) - 1
            res["cells"][f"{zn} {v}"] = [float(P.sum() / R.sum() - 1), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]
    return res


# ---- part 3: rockets ----------------------------------------------------------------------------------------------
def rockets(api, n_boot=1000):
    sys.path[:0] = [os.path.join(UL, "scripts_density"), os.path.join(UL, "scripts_upper_34_80")]
    b2 = _mod("b2_month_slide", os.path.join(UL, "scripts_density"))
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
    z = uf.geometric(w1.ZO) / 1e3
    g = (z >= 40) & (z <= 64)
    q = dict(dd, X=X, month=V["month"].astype(int), hour=V["hour"].astype(float))
    mu_h = uf.predict(B, q)[1]
    wk = ms.weights(np.floor(V["doy"].astype(float)) + V["hour"] / 24, True)   # as b3: whole day + hour
    mu_s = uf.predict(B, dict(q, clim_w=wk))[1]
    own = np.eye(12)[V["month"].astype(int)]
    wl = ms.weights(doy, True)
    P = {"base": .5 * mu_h[:, 1] + .5 * b2.layer(dd, "u", X[:, 1, 8], own),
         "ab": .5 * mu_h[:, 1] + .5 * b2.layer(dd, "u", X[:, 1, 8], wl),
         "abc": .5 * mu_s[:, 1] + .5 * b2.layer(dd, "u", X[:, 1, 8], wl)}
    ck = .5 * mu_h[:, 1] + .5 * w1.layer(dd, "u", X[:, 1, 8])[0]
    gap = float(np.abs(ck - P["base"]).max())
    Y = V["Y"][:, 0]
    e = {a: np.abs(p - Y)[:, g] for a, p in P.items()}
    fin = np.isfinite(e["base"])
    blk = np.unique([f"{a}{b}" for a, b in zip(V["st"], V["month"])], return_inverse=True)[1]
    nb = blk.max() + 1
    wB = np.random.default_rng(0).multinomial(nb, np.full(nb, 1 / nb), n_boot)
    dist = np.abs(doy[:, None] - np.r_[b2.start, 365.25]).min(1)
    res = {"flights": int(n), "base_vs_plain_layer_max_gap": gap, "mae_base": float(e["base"][fin].mean())}
    for nm, sel in (("all", dist >= 0), ("near ends", dist < 5)):
        f = lambda x: np.bincount(blk, np.where(fin & sel[:, None], x, 0).sum(1), nb)
        Hh = f(e["base"])
        for a in ("ab", "abc"):
            A = f(e[a]); b = (wB @ A) / (wB @ Hh) - 1
            res[f"{a} {nm}"] = [float(A.sum() / Hh.sum() - 1), float(np.quantile(b, .025)), float(np.quantile(b, .975))]
    return res


# ---- part 4: T on SABER, lidar, MLS -------------------------------------------------------------------------------
def t_part(api, uf, n, seeds, a):
    M = _mod("v3_s1177_tcurve_judge")
    zo = uf.Z[uf.OUT_K].astype(float)
    zg = uf.geometric(zo)
    cases = M.saber_cases(a.n_saber, 11)
    cases += M.lidar_cases(a.lidar, zo, 2000, 2021, a.lidar_per_site, 0, 12)
    cases += M.J.mls_cases(a.mls_cache, a.n_mls, 13)
    cnt = pd.Series([c[0].split(":")[0] for c in cases]).value_counts().to_dict()
    print(f"T part cases {cnt}", flush=True)
    rec = {(arm, sd): [] for arm in ARMS for sd in seeds}
    src, near, nbad, t0 = [], [], 0, time.time()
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
        d = tu.tz_convert(None)
        ms0 = d.to_period("M").to_timestamp()
        near.append(min((d - ms0).total_seconds(), (ms0 + pd.DateOffset(months=1) - d).total_seconds()) < 5 * 86400)
        if k % 100 == 0:
            print(f"  {k + 1}/{len(cases)} {time.time() - t0:.0f}s", flush=True)
    src, near = np.array(src), np.array(near)
    out = {"n_cases": len(src), "failed": nbad, "sets": {}}
    for nm, pre, site_eq in (("saber", "saber", False), ("lidar", "lidar", True), ("mls", "mls", False)):
        sel = np.array([x.startswith(pre) for x in src])
        grp = src[sel] if site_eq else np.array(["all"] * int(sel.sum()))
        S = {"n": int(sel.sum()), "near_ends": int((near & sel).sum())}
        for sd in seeds:
            pp = {arm: np.nanmean(np.array(rec[(arm, sd)])[sel], 1) for arm in ARMS}
            row = {"base": M.gmean(pp["base"], grp)}
            for arm in ("ab", "abc"):
                m, lo, hi = M.boot_strat(pp[arm] - pp["base"], grp)
                nr = near[sel]
                row[arm] = {"rel": M.gmean(pp[arm], grp) / row["base"] - 1.0, "d_ci": [m, lo, hi],
                            "rel_near_ends": (float(np.nanmean(pp[arm][nr]) / np.nanmean(pp["base"][nr]) - 1.0) if nr.any() else None)}
            S[str(sd)] = row
        out["sets"][nm] = S
    return out


def verdict(res, seeds):
    v = {}
    for arm in ("ab", "abc"):
        why = []
        if not res["off_bit_for_bit"]:
            why.append("off not bit for bit")
        W = res["whole_tool"][arm]
        hk = [i for i, z in enumerate(ZW) if 22 <= z <= 76]
        for i, c in enumerate("uvT"):
            bad = [f"{ZW[j]}:{W['ratio'][i][j]:.2f}" for j in hk if W["ratio"][i][j] > STEP_RATIO]
            if bad:
                why.append(f"step {c} " + " ".join(bad))
        Bc = res["balloons"]["cells"]
        if not (Bc["<20 u"][0] < 0 and Bc["<20 u"][2] < 0):
            why.append(f"tropical u {Bc['<20 u'][0]:+.2%} ci_hi {Bc['<20 u'][2]:+.2%}")
        for key, x in Bc.items():
            if "near" not in key and x[0] > BELT_WORSE:
                why.append(f"belt {key} {x[0]:+.2%}")
        R = res["rockets"][f"{arm} all"]
        if not (R[0] < 0 and R[2] < 0):
            why.append(f"rocket u {R[0]:+.2%} ci_hi {R[2]:+.2%}")
        if res.get("T"):
            for nm, S in res["T"]["sets"].items():
                for sd in seeds:
                    x = S[str(sd)][arm]["rel"]
                    if x > T_WORSE:
                        why.append(f"T {nm} s{sd} {x:+.2%}")
            if res["T"]["failed"]:
                why.append(f"{res['T']['failed']} failed T cases")
        else:
            why.append("T part not run")
        v[arm] = {"pass": not why, "why": why}
    return v


def selftest():
    idx = pd.date_range("2020-01-01", "2020-04-01", freq="MS")
    tab = pd.DataFrame({"qbo30": [0., 10., 20., 30.], "qbo50": [1., 1., 1., 1.]}, index=idx)
    mid_feb = np.datetime64("2020-02-01") + np.timedelta64(int(29 * 24 * 60 / 2), "m")
    assert np.allclose(qbo_line(tab, [mid_feb])[0], [10., 1.])
    assert np.allclose(qbo_hard(tab, [np.datetime64("2020-02-29T23:00")])[0], [10., 1.])
    W = {"ratio": [[1.0] * len(ZW)] * 3}
    res = {"off_bit_for_bit": True, "whole_tool": {"ab": W, "abc": W},
           "balloons": {"cells": {"<20 u": [-.01, -.02, -.001], "<20 v": [0, 0, 0], ">50 T": [.002, 0, .01]}},
           "rockets": {"ab all": [-.02, -.03, -.01], "abc all": [-.02, -.03, -.01]},
           "T": {"failed": 0, "sets": {"saber": {"4": {"ab": {"rel": .004}, "abc": {"rel": .006}}}}}}
    v = verdict(res, [4])
    assert v["ab"]["pass"] and not v["abc"]["pass"], v
    res["balloons"]["cells"][">50 T"][0] = .004
    assert not verdict(res, [4])["ab"]["pass"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out")
    ap.add_argument("--lidar", default="data/raw/ndacc_lidar_T.npz")
    ap.add_argument("--mls-cache", default="data/kit/v3/f1a/shift_mls_cache_2223.npz")
    ap.add_argument("--n-saber", type=int, default=300)
    ap.add_argument("--lidar-per-site", type=int, default=40)
    ap.add_argument("--n-mls", type=int, default=300)
    ap.add_argument("--n", type=int, default=96)
    ap.add_argument("--seeds", type=int, nargs="+", default=[4, 5])
    ap.add_argument("--skip-t", action="store_true", help="smoke only: parts 0-3")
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
    if api.MONTH_SLIDE or api.MONTH_SLIDE_F1A:
        sys.exit("a month-slide flag is on by default: the base arm would not be today")
    t0 = time.time()
    before = prof(api, 10, 0, pd.Timestamp(2019, 3, 1, 0, 30, tz="UTC"))
    res = {"arms": {k: list(v) for k, v in ARMS.items()}, "heights_km": ZW.tolist()}
    res["whole_tool"] = whole_tool(api)
    for arm, W in res["whole_tool"].items():
        for i, c in enumerate("uvT"):
            print(f"whole tool {arm:4s} {c} end/mid " + " ".join(f"{z}:{r:.2f}" for z, r in zip(ZW, W["ratio"][i])), flush=True)
    print(f"  {time.time() - t0:.0f}s", flush=True)
    res["rockets"] = rockets(api)
    print("rockets", json.dumps(res["rockets"]), flush=True)
    res["balloons"] = balloons(api)
    for key, x in res["balloons"]["cells"].items():
        print(f"balloons 2020-21 {key:16s} ab {x[0]:+.2%} [{x[1]:+.2%}, {x[2]:+.2%}]", flush=True)
    print(f"  {time.time() - t0:.0f}s", flush=True)
    if not a.skip_t:
        res["T"] = t_part(api, uf, a.n, a.seeds, a)
        for nm, S in res["T"]["sets"].items():
            for sd in a.seeds:
                r = S[str(sd)]
                print(f"T {nm} n {S['n']} (near ends {S['near_ends']}) seed {sd}: base {r['base']:.3f} | "
                      + " | ".join(f"{arm} {r[arm]['rel']:+.2%} ci [{r[arm]['d_ci'][1]:+.4f},{r[arm]['d_ci'][2]:+.4f}]"
                                   + (f" near ends {r[arm]['rel_near_ends']:+.2%}" if r[arm]['rel_near_ends'] is not None else "")
                                   for arm in ("ab", "abc")), flush=True)
    set_arm(api, "base")
    after = prof(api, 10, 0, pd.Timestamp(2019, 3, 1, 0, 30, tz="UTC"))
    res["off_bit_for_bit"] = bool(np.array_equal(before, after, equal_nan=True))
    res["verdict"] = verdict(res, a.seeds)
    ok = [k for k, v in res["verdict"].items() if v["pass"]]
    res["s1188"] = "PASS " + "+".join(ok) if ok else "FAIL"
    res["secs"] = round(time.time() - t0)
    print("off bit for bit:", res["off_bit_for_bit"], flush=True)
    print("s1.188 verdict:", res["s1188"], json.dumps(res["verdict"]), flush=True)
    tmp = a.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump(res, f, indent=1)
    os.replace(tmp, a.out)


if __name__ == "__main__":
    main()
