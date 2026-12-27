"""s1.217 judge (plan row s1.217, rule written before the build).

(b) screen, table fit <= 2018, judged on 2019-21 (--years); (c) long test: --table fit <= 2021, --years 2022 2023, 2 seeds.
  1. airports: share of the 10 m daily cycle = sum(a . b) / sum(a . a) over site x month-group cells, a / b = first daily
     harmonic of the real / model cycle over the 8 solar-hour bins; off ~ .02, PASS needs on in [.5, 1.2] (95 % by site).
  2. airports: CRPS of 10 m speed per 3 h solar bin (199 members, reports within +-.75 h of the bin centre against the
     day-15 ensemble of their year and month): a bin fails when on/off - 1 > +1 % and its 95 % range (bootstrap by site) is above 0.
  3. Lindenberg mast (Tall Tower, CC BY-NC, judge only, --mast-years, read from the zip, nothing copied): June-August at
     40/60/80/98 m the share is closer to 1 on than off, and at 80 and 98 m the on peak (solar hour) is within 3 h of the real one.
     Other seasons and 10/20 m reported only. The height part is judged only in belt 2 (23.5-55 N); every other belt and
     every height above 10 m elsewhere is named untested in the verdict.
The off and on members are the same draws (near_ground_cycle.apply moves speeds only; tests check apply == the speed formula).
Rulebook §2 blend rule (2026-12-23): every arm is also scored raw (the same draws, climatology blend off) and the 0-1 km wind
blend weights are recorded; raw >> served points at the blend, not the model. The three 100 m forms of the fit are judged on the
same draws (the 2019-21 screen is the choosing set); the best passing one goes to the long test.
usage: v3_s1217_judge.py OUT [--table ...] [--years 2019 2020 2021] [--mast-years 2019 2020] [--seed 0] [--smoke]
"""
import argparse
import io
import json
import os
import sys
import time
import zipfile

import numpy as np
import pandas as pd

sys.path[:0] = [os.getcwd(), os.path.dirname(os.path.abspath(__file__))]
from tempest.geo.holdout import locked_mask
from tempest.output import near_ground_cycle as ngc
import v3_s1217_fit_cycle as fc

MAST = (52.17, 14.12)
MAST_Z = np.array([10, 20, 40, 60, 80, 98])
GATE_Z = (40, 60, 80, 98)
PEAK_Z = (80, 98)
NB = fc.NB


def harm(h, x):
    """first daily harmonic (cos, sin) of x at solar hours h"""
    w = 2 * np.pi * np.asarray(h, float) / 24
    A = np.c_[np.ones_like(w), np.cos(w), np.sin(w)]
    return np.linalg.lstsq(A, np.asarray(x, float), rcond=None)[0][1:]


def peak(a):
    return float(np.degrees(np.arctan2(a[1], a[0])) / 15 % 24)


def hdist(a, b):
    d = abs(a - b) % 24
    return min(d, 24 - d)


def crps_many(x, y):
    """x (m,) members, y (k,) truths -> (k,) CRPS (m^2 form)"""
    x = np.sort(np.asarray(x, float)); m = len(x)
    i = np.arange(1, m + 1)
    spread = 2 * ((2 * i - m - 1) * x).sum() / m ** 2
    return np.abs(x[None, :] - np.asarray(y, float)[:, None]).mean(1) - spread / 2


def boot(num, den, rng, B=1000):
    """per-site sums -> ratio point and 95 % range of sum(num)/sum(den) (bootstrap by site)"""
    num, den = np.asarray(num, float), np.asarray(den, float)
    p = num.sum() / den.sum()
    ix = rng.integers(0, len(num), (B, len(num)))
    r = num[ix].sum(1) / den[ix].sum(1)
    return float(p), float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))


def mast_obs(years):
    """-> (4, 24, len(MAST_Z)) hourly (UTC) mean cycles per month group from full days (>= 20 of 24 h), counts (4,)"""
    import h5py
    zf = zipfile.ZipFile("data/raw/tall_towers/lindenberg.zip")
    names = zf.namelist()
    X = np.full((4, 24, len(MAST_Z)), np.nan); N = np.zeros((4, len(MAST_Z)), int)
    for j, q in enumerate(MAST_Z):
        per = [[] for _ in range(4)]
        for y in years:
            for mo in range(1, 13):
                n = [i for i in names if f"/windagl{q}S1/" in i and i.endswith(f"_{y}{mo:02d}.nc")]
                if not n:
                    continue
                g = h5py.File(io.BytesIO(zf.read(n[0])))
                s = g[f"windagl{q}S1"][:].astype(float); s[(s < 0) | (s > 60)] = np.nan
                nd = len(s) // 144
                d = np.nanmean(s[:nd * 144].reshape(nd, 24, 6), 2)
                per[(mo % 12) // 3].append(d[np.isfinite(d).sum(1) >= 20])
        for g_ in range(4):
            if per[g_]:
                d = np.concatenate(per[g_]); N[g_, j] = len(d)
                X[g_, :, j] = np.nanmean(d, 0)
    return X, N


def tables_for(base):
    """the fit writes three 100 m forms: base (scaled), base_era5, base_diff"""
    out = {"scaled": base}
    for f in ("era5", "diff"):
        p = base[:-4] + f"_{f}.npz"
        if os.path.exists(p):
            out[f] = p
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--table", default="data/kit/v3/s1217/cycle_le2018.npz", help="the scaled table; _era5 / _diff beside it are judged too")
    ap.add_argument("--years", type=int, nargs="+", default=[2019, 2020, 2021])
    ap.add_argument("--mast-years", type=int, nargs="+", default=[2019, 2020])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    if max(a.years) > 2023 or max(a.mast_years) > 2020:
        raise SystemExit("judge years end by 2023 (never 2024-26); the mast file ends 2020")
    t0 = time.time()
    tabs = {f: ngc.load(p) for f, p in tables_for(a.table).items()}
    for f, tab in tabs.items():
        fl = tab["meta"].get("fit_last")
        if fl is None or fl >= min(a.years):
            raise SystemExit(f"table {f} fit_last {fl} must be before the judged years {a.years}")
    from tempest.output import global_atmosphere as gam
    if gam.NEAR_GROUND_CYCLE is not None:
        raise SystemExit("judge draws with the flag off and applies the tables itself")
    ga = gam.GlobalAtmosphere(threads=int(os.environ.get("THREADS", "4")))
    rng = np.random.default_rng(0)
    st = fc.stations()
    if a.smoke:
        st = st.sample(4, random_state=1)
    ARMS = ["served", "raw"] + [f"on_{f}" for f in tabs]
    R = dict(table=a.table, forms={f: t["meta"] for f, t in tabs.items()}, years=a.years, seed=a.seed, smoke=a.smoke, arms=ARMS,
             note="served = blend on (the shipped output); raw = the same draws with the climatology blend off (rulebook §2 blend rule); on_<form> = served + table")
    H = {k: [] for k in ["obs"] + ARMS}; BL = []
    C = {k: np.zeros((len(st), NB)) for k in ARMS}; NR = np.zeros((len(st), NB), int)
    W = []
    for i, r in enumerate(st.itertuples()):
        rep = fc.airport_reports(r.id, r.lon, a.years)
        if rep is None or not len(rep):
            continue
        sd = a.seed * 7919 + 5
        wl = []
        _, E = fc.model_speeds(ga, r.lat, r.lon, a.years, seed=sd, members=True, wlog=wl)
        _, Er = fc.model_speeds(ga, r.lat, r.lon, a.years, seed=sd, members=True, raw=True)
        W.append((ngc.belt(r.lat), *np.mean(wl, 0)))
        ens = {"served": E, "raw": Er}
        for f, tab in tabs.items():
            off10 = np.zeros((12, NB))
            for mo in range(12):
                for b, h in enumerate(ngc.BIN_H):
                    d0 = pd.Timestamp(a.years[0], mo + 1, 15) + pd.Timedelta(hours=float((h - r.lon / 15) % 24))
                    off10[mo, b] = ngc.offsets(tab, r.lat, r.lon, d0)[0]
            ens[f"on_{f}"] = np.maximum(E + off10[None, :, :, None], 0)
        o, _ = fc.obs_cycle(rep)
        cyc = {k: fc.season_cycle(v.mean(3)[..., None])[..., 0] for k, v in ens.items()}
        for q in range(4):
            if np.isfinite(o[q]).all():
                H["obs"].append(harm(ngc.BIN_H, o[q]))
                for k in ARMS:
                    H[k].append(harm(ngc.BIN_H, cyc[k][q]))
                BL.append((i, ngc.belt(r.lat)))
        for (y, mo, b), g in rep.groupby(["year", "month", "bin"]):
            iy = a.years.index(int(y))
            for k in ARMS:
                C[k][i, b] += crps_many(ens[k][iy, mo - 1, b], g.speed).sum()
            NR[i, b] += len(g)
        if i % 20 == 0:
            print(f"site {i} {r.id} {time.time() - t0:.0f} s", flush=True)
    H = {k: np.array(v) for k, v in H.items()}; BL = np.array(BL); W = np.array(W)
    AO = H["obs"]

    def share(arm, sel=None):
        k = np.ones(len(AO), bool) if sel is None else sel
        s_ = BL[k, 0]; us = np.unique(s_)
        num = np.array([(AO[k][s_ == u] * H[arm][k][s_ == u]).sum() for u in us])
        den = np.array([(AO[k][s_ == u] ** 2).sum() for u in us])
        return boot(num, den, rng)
    R["share_10m"] = {k: share(k) for k in ARMS}
    R["share_10m_by_belt"] = {int(bb): {k: share(k, BL[:, 1] == bb) for k in ARMS} | {"sites": int(len(np.unique(BL[BL[:, 1] == bb, 0])))}
                              for bb in np.unique(BL[:, 1])}
    R["blend_w_0_1km_wind"] = {int(bb): [float(x) for x in W[W[:, 0] == bb, 1:].mean(0)] for bb in np.unique(W[:, 0])} | {"all": [float(x) for x in W[:, 1:].mean(0)], "bands": list(fc.WBANDS)}
    print("10 m share:", {k: round(v[0], 3) for k, v in R["share_10m"].items()}, flush=True)
    for bb, v in R["share_10m_by_belt"].items():
        print(f"  belt {bb} sites {v['sites']}: " + " ".join(f"{k} {v[k][0]:+.2f}" for k in ARMS), flush=True)
    print("blend (climatology) share, 0-1 km wind u/v:", R["blend_w_0_1km_wind"], flush=True)
    ok = NR.sum(1) > 0
    R["crps_by_bin"] = {}; R["crps_all"] = {}
    for k in ARMS[1:]:
        R["crps_by_bin"][k] = {}
        for b in range(NB):
            p, lo, hi = boot(C[k][ok, b], C["served"][ok, b], rng)
            R["crps_by_bin"][k][int(ngc.BIN_H[b])] = [100 * (p - 1), 100 * (lo - 1), 100 * (hi - 1), int(NR[:, b].sum())]
        p, lo, hi = boot(C[k][ok].sum(1), C["served"][ok].sum(1), rng)
        R["crps_all"][k] = [100 * (p - 1), 100 * (lo - 1), 100 * (hi - 1)]
        print(f"  CRPS {k} vs served: all {100 * (p - 1):+.2f} % [{100 * (lo - 1):+.2f}, {100 * (hi - 1):+.2f}]; by bin "
              + " ".join(f"{h}h {v[0]:+.1f}" for h, v in R["crps_by_bin"][k].items()), flush=True)
    # ---- mast (judge only)
    assert not np.any(locked_mask(np.array([MAST[0]]), np.array([MAST[1]]))), "locked place"
    X, N = mast_obs(a.mast_years)
    sd = a.seed * 7919 + 11
    Mm, _ = fc.model_speeds(ga, MAST[0], MAST[1], a.mast_years, seed=sd)
    Mr, _ = fc.model_speeds(ga, MAST[0], MAST[1], a.mast_years, seed=sd, raw=True)
    mm = {"served": Mm, "raw": Mr}
    for f, tab in tabs.items():
        on = np.array(Mm)
        for mo in range(12):
            for b, h in enumerate(ngc.BIN_H):
                d0 = pd.Timestamp(a.mast_years[0], mo + 1, 15) + pd.Timedelta(hours=float((h - MAST[1] / 15) % 24))
                on[:, mo, b] += ngc.offsets(tab, *MAST, d0)[None, :]   # mean speed shift (members rarely clip near 0)
        mm[f"on_{f}"] = on
    lz = np.log10(ngc.Z)

    def at_mast(c):  # (4, NB, NZ) -> (4, NB, len(MAST_Z)) log-height interpolation
        return np.stack([[np.interp(np.log10(MAST_Z), lz, c[q, b]) for b in range(NB)] for q in range(4)])
    mc = {k: at_mast(fc.season_cycle(v)) for k, v in mm.items()}
    sh_obs = (np.arange(24) + .5 + MAST[1] / 15) % 24
    R["mast"] = {}
    for q, qn in enumerate(("DJF", "MAM", "JJA", "SON")):
        R["mast"][qn] = {}
        for j, z in enumerate(MAST_Z):
            if N[q, j] < 12:
                R["mast"][qn][int(z)] = dict(days=int(N[q, j])); continue
            ao = harm(sh_obs, X[q, :, j] - np.nanmean(X[q, :, j]))
            d = dict(days=int(N[q, j]), peak_obs=peak(ao), amp_obs=float(np.hypot(*ao)))
            for k in ARMS:
                am = harm(ngc.BIN_H, mc[k][q, :, j])
                d[f"share_{k}"] = float(am @ ao / (ao @ ao)); d[f"peak_{k}"] = peak(am)
            R["mast"][qn][int(z)] = d
            print(f"  mast {qn} {z:3d} m days {d['days']} peak obs {d['peak_obs']:.1f} h: "
                  + " ".join(f"{k} {d['share_' + k]:+.2f}/{d['peak_' + k]:.1f}h" for k in ARMS), flush=True)
    # ---- verdict per form (gates on on_<form> vs served); raw is reported, not gated
    tested = list(map(bool, tabs["scaled"]["tested"]))
    untested = [f"belt {bb} ({ngc.BELTS[bb]:g}..{ngc.BELTS[bb + 1]:g}): " + ("no table (too few fit airports)" if not tested[bb] else "heights above 10 m untested")
                for bb in range(len(tested)) if bb != 2 or not tested[bb]]
    R["untested"] = untested
    R["by_form"] = {}
    for f in tabs:
        k = f"on_{f}"; why = []
        s_ = R["share_10m"][k][0]
        if not .5 <= s_ <= 1.2:
            why.append(f"(b1) 10 m share {s_:.2f} outside [.5, 1.2]")
        for h, v in R["crps_by_bin"][k].items():
            if v[0] > 1 and v[1] > 0:
                why.append(f"(b2) CRPS {h} h worse {v[0]:+.2f} %")
        jja = R["mast"]["JJA"]
        for z in GATE_Z:
            d = jja.get(int(z), {})
            if f"share_{k}" not in d:
                why.append(f"(b3) mast JJA {z} m: too few full days"); continue
            if not abs(d[f"share_{k}"] - 1) < abs(d["share_served"] - 1):
                why.append(f"(b3) mast JJA {z} m share {d[f'share_{k}']:+.2f} not closer to 1 than served {d['share_served']:+.2f}")
            if z in PEAK_Z and hdist(d[f"peak_{k}"], d["peak_obs"]) > 3:
                why.append(f"(b3) mast JJA {z} m peak {d[f'peak_{k}']:.1f} h vs real {d['peak_obs']:.1f} h")
        R["by_form"][f] = dict(pass_=not why, why=why, share=R["share_10m"][k], crps_all=R["crps_all"][k])
    passing = [f for f in tabs if R["by_form"][f]["pass_"]]
    best = min(passing or list(tabs), key=lambda f: (abs(R["share_10m"][f"on_{f}"][0] - 1), R["crps_all"][f"on_{f}"][0]))
    R["best"] = best
    R["pass"] = bool(passing)
    R["why"] = [] if passing else R["by_form"][best]["why"]
    R["raw_vs_served"] = dict(share_raw=R["share_10m"]["raw"], share_served=R["share_10m"]["served"], crps_raw_vs_served=R["crps_all"]["raw"],
                              read="raw share >> served share = the blend (climatology tables / weights) removes the cycle: model-side target first (rulebook §2 blend rule)")
    R["secs"] = round(time.time() - t0)
    tmp = a.out + ".json.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(R, fh, indent=1, default=str)
    os.replace(tmp, a.out + ".json")
    print("s1.217 verdict:", json.dumps({"pass": R["pass"], "best": best, "why": R["why"],
                                         "share": {k: round(v[0], 3) for k, v in R["share_10m"].items()},
                                         "crps_all": {k: round(v[0], 2) for k, v in R["crps_all"].items()},
                                         "blend_w_0_1km": R["blend_w_0_1km_wind"]["all"], "untested": untested}), flush=True)


if __name__ == "__main__":
    main()
