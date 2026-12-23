"""V3 s1.183: learned links between heights for the 19-34 km sampler (opt-in: StratExt(links=...), api.STRAT_LINKS).

RULE (plan s1.183, set 2026-12-23 before any served run):
  Part A, the s1.138 test bed (scripts/global/v3_dr28_check.py: DEV 2022-23 balloons above 18 km, bench stacks a, b, c, seed 11,
  50 members; base = strat_v2_fit2021 (one matrix), s1.138 = strat_v2_fit2021_sd3 (three), links = strat_v2_fit2021 + strat_links.npz),
  in each stack:
    A1 2 km step CRPS at 24-30 and 30-34 km below base for u, v, T, station-block CI upper end below 0;
    A2 and not worse than s1.138: the mean over u, v, T of the % change against s1.138 <= 0, in each band;
    A3 per-height CRPS within .3 % of base for u, v, T;
    A4 2 km step size drawn / seen (ensemble spread of the step, times (1 + 1/M), over the error of the mean step; steps 24-34 km)
       in .90-1.10 in each belt (<25, 25-50, >50 deg) for u, v, T; one miss of up to .05 allowed (one belt and variable).
  Part B, the served path (api.monte_carlo, extension balloon_msis_f1a, n 96, seeds 4 and 5, STRAT_LINKS off vs on):
    B1 F1a T CRPS at 36-60 km not worse than off by over .5 % on SABER and MLS DEV 2022-23 and NDACC lidar 2019-23 nights;
    B2 F1a u CRPS at 36-60 km not worse than off by over .5 % against the balance wind (DEV 2022-23, |lat| >= 15).
  Printed, not a rule (plan proposal): pressure and density size seen / drawn at 24, 30, 34 km by belt and season, from the drawn T
  (hydrostatic from 19 km, cases with T at every height 19-34 km).
Usage: PYTHONPATH=. python -W ignore scripts/global/v3_s1183_strat_links_judge.py --out FILE.json [--skip-b] [--n-saber N ...]"""
import argparse
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, HERE]
import strat_ext as SE  # noqa: E402
import v3_dr28_check as D  # noqa: E402
from earthgram_global import heights  # noqa: E402
from tempest.output.strat_ext import EXT_M, VARS, StratExt  # noqa: E402
from v3_u2_strat_e2e import match, REB  # noqa: E402

LINKS = "docs/ideas/upper_levels_2026-12-22/scripts_short_waves/strat_links.npz"
BENCH = {"a": "lr4nf4k_msw3a_lqm70s50_sshigh_uv", "b": "lr4nf4k_msw3b_lqm70s50_sshigh_uv", "c": "lr4nf4k_msw3c_lqm70s50_sshigh_uv"}
BASE, S138 = "models/global/strat_v2_fit2021", "models/global/strat_v2_fit2021_sd3"
BELTS = ("<25", "25-50", ">50")
STEP_LO = (24000, 26000, 28000, 30000, 32000)   # 2 km steps 24-26 ... 32-34 km
G, RD = 9.80665, 287.05


def bed(bench, members):
    """dr.28 test bed: cases, obs, the three arms' draws (n, M, ne) per variable."""
    c = pd.read_csv(os.path.join(REB, "dev_cases.csv"))
    b = np.load(os.path.join(REB, bench + ".npz"))
    assert (b["case"] == c.case.to_numpy(str)).all()
    dev = c.year.isin([2022, 2023]).to_numpy()
    H = heights()
    ic = [int(np.flatnonzero(H == h)[0]) for h in SE.COND]
    d = SE.load_rows()
    ri = match(d, c)
    k = dev & (ri >= 0)
    cc, ri = c[k].reset_index(drop=True), ri[k]
    assert set(pd.to_datetime(cc.time_utc).dt.year) <= {2022, 2023}
    n, M = len(cc), members
    obs = {v: d[v + "_e"][ri].astype(np.float64) for v in VARS}
    top = {v: b[v][k][:, :M][:, :, ic].astype(np.float64) for v in VARS}
    good = np.all([np.isfinite(top[v].reshape(n * M, 3)).all(1) for v in VARS], 0)
    tab = SE.qbo_table()
    rep = lambda x: np.repeat(np.asarray(x), M)
    when = pd.DatetimeIndex(pd.to_datetime(cc.time_utc)).floor("h").to_numpy("datetime64[h]")
    out = {}
    for arm, (bundle, lk) in {"base": (BASE, None), "s1138": (S138, None), "links": (BASE, LINKS)}.items():
        ext = StratExt(os.path.join(ROOT, bundle), links=None if lk is None else os.path.join(ROOT, lk))
        assert (ext.sd3 is not None) == (arm == "s1138") and (ext.links is not None) == (arm == "links")
        s = {v: np.full((n * M, len(EXT_M)), np.nan) for v in VARS}
        o = SE.sample_ext(ext, rep(cc.lat)[good], rep(cc.lon)[good], rep(when)[good], rep(cc.elev)[good],
                          {v: top[v].reshape(n * M, 3)[good] for v in VARS}, tab, seed=11)
        for v in VARS:
            s[v][good] = o[v]
        out[arm] = {v: s[v].reshape(n, M, -1) for v in VARS}
    # base 18 km T of each member, for the hydrostatic print
    t18 = top["T"][:, :, 2]
    return cc, obs, out, t18


def part_a(bench, members):
    cc, obs, A, _ = bed(bench, members)
    n, M = len(cc), members
    us, gi = np.unique(cc.station.to_numpy(), return_inverse=True)
    R = np.random.default_rng(0).integers(0, len(us), (2000, len(us)))
    at = lambda h: int(np.flatnonzero(EXT_M == h)[0])
    belt = np.digitize(np.abs(cc.lat.to_numpy(float)), [25, 50])
    res, ok = {"bench": bench, "n": n, "stations": len(us), "members": M, "belt_n": np.bincount(belt, minlength=3).tolist()}, {}
    for v in VARS:
        t = obs[v]
        cr = {a: D.crps(A[a][v], t) for a in A}
        ph = D.change(np.nanmean(cr["links"], 1), np.nanmean(cr["base"], 1), gi, R)
        res[f"{v} per-height vs base"] = ph
        ok[f"A3 {v} per-height |.| <= .3"] = abs(ph[0]) <= 0.3
        for nm, lo in D.STEPS.items():
            st = lambda q: np.stack([q[..., at(h + 2000)] - q[..., at(h)] for h in lo], -1)
            tt = st(t)
            S = {a: st(A[a][v]) for a in A}
            c_ = {a: np.nanmean(D.crps(S[a], tt), 1) for a in A}
            vb, v38 = D.change(c_["links"], c_["base"], gi, R), D.change(c_["links"], c_["s1138"], gi, R)
            res[f"{v} steps {nm}"] = {"vs base": vb, "vs s1138": v38, "s1138 vs base": D.change(c_["s1138"], c_["base"], gi, R)}
            ok[f"A1 {v} {nm} CI < 0"] = vb[2] < 0
        print(f"[{bench[-28:-21]}] {v} per-height {ph[0]:+.2f} [{ph[1]:+.2f}, {ph[2]:+.2f}] | steps vs base "
              + " ".join(f"{nm} {res[f'{v} steps {nm}']['vs base'][0]:+.2f} [{res[f'{v} steps {nm}']['vs base'][1]:+.2f}, "
                         f"{res[f'{v} steps {nm}']['vs base'][2]:+.2f}]" for nm in D.STEPS)
              + " | vs s1138 " + " ".join(f"{nm} {res[f'{v} steps {nm}']['vs s1138'][0]:+.2f}" for nm in D.STEPS), flush=True)
    for nm in D.STEPS:
        m = float(np.mean([res[f"{v} steps {nm}"]["vs s1138"][0] for v in VARS]))
        res[f"mean uvT vs s1138 {nm}"] = m
        ok[f"A2 {nm} mean vs s1138 <= 0"] = m <= 0
    # A4: step size drawn / seen by belt
    size, miss = {}, []
    for a in A:
        size[a] = {}
        for v in VARS:
            st = lambda q: np.stack([q[..., at(h + 2000)] - q[..., at(h)] for h in STEP_LO], -1)
            s, tt = st(A[a][v]), st(obs[v])
            var = np.nanvar(s, 1, ddof=1) * (1 + 1 / M)
            err = tt - np.nanmean(s, 1)
            w = np.isfinite(err) & np.isfinite(var)
            size[a][v] = [float(np.sqrt(var[w & (belt[:, None] == g)].mean() / (err[w & (belt[:, None] == g)] ** 2).mean()))
                          for g in range(3)]
    res["step size drawn/seen 24-34 km by belt"] = size
    for v in VARS:
        for g, x in enumerate(size["links"][v]):
            if not 0.90 <= x <= 1.10:
                miss.append((v, BELTS[g], x))
    ok["A4 size .90-1.10, one miss <= .05"] = len(miss) == 0 or (len(miss) == 1 and 0.85 <= miss[0][2] <= 1.15)
    for a in A:
        print(f"  step size {a:6s} " + " | ".join(f"{v} " + " ".join(f"{x:.2f}" for x in size[a][v]) for v in VARS), flush=True)
    res["A4 misses"] = [list(map(str, m)) for m in miss]
    res["pressure_density_seen_over_drawn"] = press(cc, obs, A, M)
    res["checks"] = {k: bool(x) for k, x in ok.items()}
    return res


def press(cc, obs, A, M):
    """ln p and ln rho at 24, 30, 34 km relative to 19 km (hydrostatic, trapezoid on EXT_M from the T profile): rms error of the
    ensemble mean / ensemble spread x sqrt(1 + 1/M), by belt x (winter: DJF north, JJA south | rest). Cases with T at every height."""
    T = obs["T"]
    full = np.isfinite(T).all(1)
    dz = np.diff(EXT_M)

    def lnp(TT):
        f = G / (RD * TT)
        return np.concatenate([np.zeros(TT.shape[:-1] + (1,)), -np.cumsum(0.5 * (f[..., 1:] + f[..., :-1]) * dz, -1)], -1)
    hk = [int(np.flatnonzero(EXT_M == h)[0]) for h in (24000, 30000, 34000)]
    lat = cc.lat.to_numpy(float)
    mo = pd.to_datetime(cc.time_utc).dt.month.to_numpy()
    wint = np.where(lat >= 0, np.isin(mo, [12, 1, 2]), np.isin(mo, [6, 7, 8]))
    belt = np.digitize(np.abs(lat), [25, 50])
    groups = {"all": np.ones(len(lat), bool), "<25": belt == 0}
    for g, nm in ((1, "25-50"), (2, ">50")):
        groups[nm + " winter"] = (belt == g) & wint
        groups[nm + " rest"] = (belt == g) & ~wint
    out = {}
    for arm in A:
        Tm = A[arm]["T"]
        ok = full & np.isfinite(Tm).all((1, 2))
        lp_o, lp_m = lnp(T[ok]), lnp(Tm[ok])
        q = {"p": (lp_o, lp_m), "rho": (lp_o - np.log(T[ok]), lp_m - np.log(Tm[ok]))}
        out[arm] = {}
        for qn, (yo, ym) in q.items():
            for gn, gs in groups.items():
                sel = gs[ok]
                if sel.sum() < 20:
                    continue
                e = yo[sel] - ym[sel].mean(1)
                sp = ym[sel].var(1, ddof=1) * (1 + 1 / M)
                out[arm][f"{qn} {gn}"] = [float(np.sqrt((e[:, j] ** 2).mean() / sp[:, j].mean())) for j in hk]
        print(f"  seen/drawn {arm:6s} (24, 30, 34 km) " + " | ".join(f"{k} " + ",".join(f"{x:.2f}" for x in v)
                                                                  for k, v in out[arm].items()), flush=True)
    out["n_full"] = int(full.sum())
    return out


def part_b(a):
    from tempest_arknet import api
    from tempest.output import upper_f1a as uf
    M = D_mod("v3_s1177_tcurve_judge")
    links = os.path.join(ROOT, LINKS)
    zo = uf.Z[uf.OUT_K].astype(float)
    zg = uf.geometric(zo)
    zb = (zo >= 36_000) & (zo <= 60_000)
    cases = M.saber_cases(a.n_saber, 11)
    cases += M.lidar_cases(a.lidar, zo, a.lidar_y0, a.lidar_y1, 0, a.lidar_total, 12)
    cases += M.J.mls_cases(a.mls_cache, a.n_mls, 13)
    for c in cases:
        assert pd.Timestamp(c[3]).year <= 2023 and (c[0].startswith("lidar") or pd.Timestamp(c[3]).year >= 2022)
    T_cases = [("T",) + c for c in cases]
    # u: SABER DEV profiles on the balance-wind days, |lat| >= 15, truth = balance u (Fourier in lon) on the F1a heights
    bw = dict(np.load(os.path.join(ROOT, "data/kit/v3/d8/balance_wind_dev_v2.npz")))
    pos = {int(x): i for i, x in enumerate(bw["day"])}
    pool = []
    for s, la, lo, t, _ in M.saber_cases(10 ** 9, 21):
        t = pd.Timestamp(t)
        p = pos.get(t.year * 1000 + t.dayofyear)
        if p is None or abs(la) < 15:
            continue
        L = np.deg2rad(lo)
        jb = int(np.argmin(np.abs(bw["lat"] - la)))
        x = bw["uc"][p, :, jb] @ np.array([1, np.cos(L), np.sin(L), np.cos(2 * L), np.sin(2 * L)])
        z = bw["z_km"][p, :, jb] * 1e3
        k = np.isfinite(x) & np.isfinite(z)
        if k.sum() > 3:
            y = np.interp(zg, z[k][np.argsort(z[k])], x[k][np.argsort(z[k])], left=np.nan, right=np.nan)
            if np.isfinite(y[zb]).sum() > 5:
                pool.append(("balance", la, lo, t, y))
    pick = np.sort(np.random.default_rng(22).choice(len(pool), min(a.n_bal, len(pool)), replace=False))
    U_cases = [("u",) + pool[i] for i in pick]
    allc = T_cases + U_cases
    print(f"part B cases: T {len(T_cases)} ({pd.Series([c[1].split(':')[0] for c in T_cases]).value_counts().to_dict()}), "
          f"u balance {len(U_cases)} of {len(pool)}", flush=True)
    arms = {"off": None, "on": links}
    rec = {(arm, sd): [] for arm in arms for sd in a.seeds}
    src, nbad, t0 = [], 0, time.time()
    for k, (var, s, la, lo, t, y) in enumerate(allc):
        site = api.LaunchSite("judge", la, lo, 0.0)
        tu = pd.Timestamp(t).tz_localize("UTC") if pd.Timestamp(t).tzinfo is None else pd.Timestamp(t)
        try:
            r = {}
            for arm, lk in arms.items():
                api.STRAT_LINKS = lk
                for sd in a.seeds:
                    mc = api.monte_carlo(site, tu, tz="UTC", n=a.n, seed=sd, top_m=80_000, step_m=1000, extension="balloon_msis_f1a")
                    alt = mc.mean["alt_m"].to_numpy()
                    X = np.asarray(mc.values("temp" if var == "T" else "u"), float)
                    r[(arm, sd)] = M.crps_ens(np.array([np.interp(zg, alt, row) for row in X]), y)
        except Exception as e:
            nbad += 1
            print(f"  case {k} {s} {t} failed: {type(e).__name__}: {e}", flush=True)
            continue
        finally:
            api.STRAT_LINKS = None
        for key, c in r.items():
            rec[key].append(c)
        src.append(f"{var}|{s}")
        if k % 250 == 0:
            print(f"  {k + 1}/{len(allc)} {time.time() - t0:.0f}s", flush=True)
    src = np.array(src)
    out = {"n_cases": len(src), "failed": nbad, "sets": {}}
    for nm, pre, site_eq in (("T saber", "T|saber", False), ("T lidar", "T|lidar", True), ("T mls", "T|mls", False),
                             ("u balance", "u|balance", False)):
        sel = np.array([x.startswith(pre) for x in src])
        grp = src[sel] if site_eq else np.array(["all"] * int(sel.sum()))
        S = {"n": int(sel.sum())}
        for sd in a.seeds:
            pp = {arm: np.nanmean(np.array(rec[(arm, sd)])[sel][:, zb], 1) for arm in arms}
            base = M.gmean(pp["off"], grp)
            m, lo, hi = M.boot_strat(pp["on"] - pp["off"], grp)
            S[str(sd)] = {"off": base, "rel": M.gmean(pp["on"], grp) / base - 1.0, "d_ci": [m, lo, hi]}
            print(f"  {nm:10s} seed {sd}: on vs off {100 * S[str(sd)]['rel']:+.2f} % (d {m:+.4f} [{lo:+.4f}, {hi:+.4f}]) n {S['n']}",
                  flush=True)
        out["sets"][nm] = S
    return out


def D_mod(name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def prof_check(api):
    """served default untouched: a fixed monte_carlo with the flag never set equals itself after the judge; on differs only above 18 km."""
    site = api.LaunchSite("chk", 30.0, -100.0, 0.0)
    t = pd.Timestamp(2019, 3, 1, 0, 30, tz="UTC")
    f = lambda: api.monte_carlo(site, t, tz="UTC", n=8, seed=0, top_m=80_000, step_m=1000, extension="balloon_msis_f1a")
    return f().runs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--members", type=int, default=50)
    ap.add_argument("--stacks", default="abc")
    ap.add_argument("--skip-b", action="store_true", help="smoke only: part A")
    ap.add_argument("--lidar", default="data/raw/ndacc_lidar_T.npz")
    ap.add_argument("--lidar-y0", type=int, default=2019)
    ap.add_argument("--lidar-y1", type=int, default=2023)
    ap.add_argument("--mls-cache", default="data/kit/v3/f1a/shift_mls_cache_2223.npz")
    ap.add_argument("--lidar-total", type=int, default=0, help="0 = every lidar night")
    ap.add_argument("--n-saber", type=int, default=1500)
    ap.add_argument("--n-mls", type=int, default=1500)
    ap.add_argument("--n-bal", type=int, default=1500)
    ap.add_argument("--n", type=int, default=96)
    ap.add_argument("--seeds", type=int, nargs="+", default=[4, 5])
    a = ap.parse_args()
    out = os.path.join(ROOT, a.out)
    if os.path.exists(out):
        sys.exit(f"{a.out} exists; never overwritten - pick a new --out")
    os.environ.pop("TEMPEST_FINAL_GLOBAL", None)
    t0 = time.time()
    res = {"links": LINKS, "base": BASE, "s1138": S138, "stacks": {}}
    for s in a.stacks:
        res["stacks"][s] = part_a(BENCH[s], a.members)
        print(f"stack {s}: " + ", ".join(f"{k} {'ok' if v else 'MISS'}" for k, v in res["stacks"][s]["checks"].items()), flush=True)
    ok = all(all(r["checks"].values()) for r in res["stacks"].values())
    if not a.skip_b:
        from tempest_arknet import api
        assert api.STRAT_LINKS is None
        before = prof_check(api)
        res["served"] = part_b(a)
        after = prof_check(api)
        res["default_bit_for_bit"] = bool(before.equals(after))
        api.STRAT_LINKS = os.path.join(ROOT, LINKS)
        on = prof_check(api)
        api.STRAT_LINKS = None
        lowm = before["alt_m"] <= 18_000 if "alt_m" in before else None
        res["on_same_below_18km"] = bool(lowm is not None and on[lowm].equals(before[lowm]))
        res["on_differs"] = not on.equals(before)
        chk = {}
        for nm, S in res["served"]["sets"].items():
            for sd in a.seeds:
                chk[f"B {nm} seed {sd} <= +.5 %"] = S["n"] > 0 and S[str(sd)]["rel"] <= 0.005
        chk["default bit for bit"] = res["default_bit_for_bit"]
        chk["on differs"] = res["on_differs"]
        res["served_checks"] = chk
        print("served: " + ", ".join(f"{k} {'ok' if v else 'MISS'}" for k, v in chk.items())
              + f" | on same below 18 km {res['on_same_below_18km']}", flush=True)
        ok = ok and all(chk.values())
    res["verdict"] = ("PASS" if ok else "FAIL") + (" (part A only)" if a.skip_b else "")
    res["secs"] = round(time.time() - t0)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out + ".tmp", "w") as f:
        json.dump(res, f, indent=1)
    os.replace(out + ".tmp", out)
    print(f"VERDICT s1183 {res['verdict']} ({res['secs']} s)", flush=True)


if __name__ == "__main__":
    main()
