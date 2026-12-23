"""V3 s2.14: DoL-Surface, a pad-only day-of-launch mode (no retraining).

The shipping sampler's members (GlobalAtmosphere.sample, M = 100, heights above the site, full 179 state: u / v / T / RH at
44 levels + t2m, sp, rh2m) are conditioned on a pad weather meter: T 2 m, RH 2 m, station pressure (IGRA surface level),
u / v 10 m (the sounding's 10 m level), by the 0sab machinery (tempest.calibrate.engmf.hybrid_update: EnGMF near the pad,
EnKF aloft, OBS_Z blend, beta OBS_BETA, update taper OBS_LOC_Z 10-14 km on Sigma H').
The 3 h pressure tendency is NOT used: IGRA soundings are >= 12 h apart and no 3-hourly ERA5 surface series per station is
on disk (stated in the log).
Reading error / bias per channel from FIT B5 2021 innovations (y - ensemble mean): bias = mean, r^2 = var - mean ensemble
variance, floored at the instrument sd (T 0.5 K, RH 3 %, p 50 Pa, u / v 1 m/s). DEV readings are debiased with the FIT bias.
Arms on DEV 2022-23 (dev_cases rows of 2022/2023 only): uncond (members as sampled), surface (5 readings), and for context
uvT (u / v 10 m + T 2 m only, the observe_pad set).
Gate (V3_SPRINT_PLAN s2.14, set before): surface vs uncond, CRPS on unobserved truth (10 m level masked):
  0-3 km CRPS CI < 0 (station block bootstrap, every one of u / v / T); cov90 (5-95 % member interval, all unobserved
  u / v / T) in [0.85, 0.94]; no band above 3 km worse by more than 0.5 %.
Opt-in --rtps-pick (variation after s214 failed on cov90 alone, rule set before its run): FIT 2021 split, even cases
calibrate the readings, odd cases pick the RTPS alpha (posterior spread relaxed to (1-a) sd_post + a sd_prior per state
element): the smallest a in RTPS_GRID with FIT-pick cov90 >= 0.87, else 1.0; DEV scored once, same gate on surface+RTPS.
    python -I scripts/global/v3_s214_dol_surface.py --tag s214 [--selfcheck] [--max N] [--fit-max N] [--rtps-pick]"""
import os, sys, json, argparse, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
os.chdir(ROOT)
import numpy as np
import pandas as pd

V = ("u", "v", "T")
FLOOR = {"t2m": 0.5, "rh2m": 3.0, "sp": 50.0, "u10": 1.0, "v10": 1.0}
CH = ("t2m", "rh2m", "sp", "u10", "v10")
RTPS_GRID = (0.25, 0.5, 0.75, 1.0)
RTPS_COV = 0.87
BAND = {"0-3 km": (0, 3000), "3-5 km": (3000, 5000), "5-12 km": (5000, 12000), "12-18 km": (12000, 18001)}


def layout():
    from tempest.scoring.score import physical_names, HEIGHTS
    n = physical_names(); H = np.asarray(HEIGHTS, float); nh = len(H)
    idx = {"t2m": n.index("t2m"), "rh2m": n.index("rh2m"), "sp": n.index("sp"), "u10": n.index("u_10"), "v10": n.index("v_10")}
    assert n[:nh][0] == "u_10" and n[2 * nh] == "T_10" and len(n) == 179
    return H, nh, idx


def blend_and_loc(H, nh, obs):
    from tempest.output.stack_atmosphere import OBS_Z, OBS_LOC_Z
    a = np.where(H <= OBS_Z[0], 1.0, np.where(H >= OBS_Z[1], 0.0, 0.5 * (1 + np.cos(np.pi * (H - OBS_Z[0]) / (OBS_Z[1] - OBS_Z[0])))))
    t = np.where(H <= OBS_LOC_Z[0], 1.0, np.where(H >= OBS_LOC_Z[1], 0.0,
                                                   0.5 * (1 + np.cos(np.pi * (H - OBS_LOC_Z[0]) / (OBS_LOC_Z[1] - OBS_LOC_Z[0])))))
    a = np.concatenate([np.tile(a, 4), np.ones(3)])                       # u, v, T, RH levels + t2m, sp, rh2m (at the pad)
    t = np.concatenate([np.tile(t, 4), np.ones(3)])
    return a, t[:, None] * np.ones((1, len(obs)))


def surface_obs(cases):
    """IGRA surface level (T K, p Pa, RH %) per case from data/igra_heights; NaN when missing. Years 2019-2023 only."""
    from tempest.ingest.igra_to_heights import load
    out = np.full((len(cases), 3), np.nan)
    for st, g in cases.groupby("station"):
        d = load(f"data/igra_heights/{st}.npz")
        t = pd.DatetimeIndex(d["time"]); k = (t.year >= 2019) & (t.year <= 2023)
        s = pd.Series(np.arange(k.sum()), index=t[k])
        s = s[~s.index.duplicated()]
        for i, when in zip(g.index, pd.to_datetime(g.time_utc)):
            j = s.get(when)
            if j is not None:
                out[i] = d["sfc"][k][j]
    return out


def members(ga, cases, M):
    X = np.empty((len(cases), M, 179))
    for i, r in enumerate(cases.itertuples()):
        X[i] = ga.sample(r.lat, r.lon, r.time_utc, n=M, seed=int(i), elevation=float(r.elev))[0]
    return X


def readings(cases, truth, sfc):
    """(n, 5) t2m, rh2m, sp, u10, v10."""
    return np.column_stack([sfc[:, 0], sfc[:, 2], sfc[:, 1], truth["u"][:, 0], truth["v"][:, 0]])


def calibrate(X, Y, idx):
    cal = {}
    for k, c in enumerate(CH):
        x = X[:, :, idx[c]]; d = Y[:, k] - x.mean(1); ok = np.isfinite(d)
        b = float(np.mean(d[ok])); r2 = float(np.var(d[ok]) - np.mean(x[ok].var(1, ddof=1)))
        cal[c] = {"bias": b, "sd": float(max(np.sqrt(max(r2, 0.0)), FLOOR[c])), "n": int(ok.sum())}
    return cal


def condition(X, Y, idx, cal, chans, H, nh, seed=21):
    from tempest.calibrate.engmf import hybrid_update
    from tempest.output.stack_atmosphere import OBS_BETA
    obs = [idx[c] for c in chans]; k = [CH.index(c) for c in chans]
    a, loc = blend_and_loc(H, nh, obs)
    r = np.array([cal[c]["sd"] for c in chans]); b = np.array([cal[c]["bias"] for c in chans])
    out = X.copy()
    for i in range(len(X)):
        y = Y[i, k] - b
        if np.isfinite(y).all():
            out[i] = hybrid_update(X[i], obs, y, r, OBS_BETA, np.random.default_rng([seed, i]), a, loc=loc)
    return out


def rtps(Z, X, alpha):
    """Relax the posterior spread to the prior's per case and state element; cases left alone (Z == X) are unchanged."""
    mz = Z.mean(1, keepdims=True); sz = Z.std(1, ddof=1, keepdims=True); sx = X.std(1, ddof=1, keepdims=True)
    f = np.where(sz > 0, (1 - alpha) + alpha * sx / np.where(sz > 0, sz, 1.0), 1.0)
    return mz + (Z - mz) * f


def split(X, nh):
    return {v: X[:, :, j * nh:(j + 1) * nh] for j, v in enumerate(V)}


def score(E, truth, H):
    import earthgram_global as EG
    y = {v: truth[v].astype(float).copy() for v in V}
    for v in V:
        y[v][:, 0] = np.nan                                               # the 10 m level is (or is next to) a reading
    out = {}
    for v in V:
        cr = EG.crps(E[v], y[v])
        for b, (z0, z1) in BAND.items():
            j = (H >= z0) & (H < z1)
            out[(v, b)] = np.nanmean(cr[:, j], 1)
    hit = n = 0
    for v in V:
        lo, hi = np.percentile(E[v], 5, 1), np.percentile(E[v], 95, 1)
        ok = np.isfinite(y[v]); hit += int(((y[v] >= lo) & (y[v] <= hi) & ok).sum()); n += int(ok.sum())
    return out, hit / n


def compare(cu, cs, st, say, label):
    import earthgram_global as EG
    rng = np.random.default_rng(5); res = {}
    say(f"\n== {label}: % CRPS vs uncond (* CI < 0, ! CI > 0)")
    say("     " + " ".join(f"{b:>10s}" for b in BAND))
    for v in V:
        row = []
        for b in BAND:
            d = cs[(v, b)] - cu[(v, b)]
            m, lo, hi = EG.boot(d, st, rng, 1000)
            ref = np.nanmean(cu[(v, b)])
            res[f"{v} {b}"] = dict(pct=100 * m / ref, lo=100 * lo / ref, hi=100 * hi / ref)
            row.append(f"{100 * m / ref:+8.2f}{'*' if hi < 0 else '!' if lo > 0 else ' '}")
        say(f"{v:4s} " + " ".join(row))
    return res


def selfcheck():
    H, nh, idx = layout()
    a, loc = blend_and_loc(H, nh, [0, 1, 2])
    assert a.shape == (179,) and loc.shape == (179, 3) and a[0] == 1 and a[nh - 1] == 0 and a[-3:].tolist() == [1, 1, 1]
    assert loc[nh - 1, 0] == 0 and loc[0, 0] == 1
    rng = np.random.default_rng(0)
    X = rng.standard_normal((40, 20, 179)); X[:, :, idx["sp"]] = 9e4 + 300 * rng.standard_normal((40, 20))
    Y = np.column_stack([X[:, :, idx[c]].mean(1) for c in CH]) + np.array([1.0, 0, 120.0, 0, 0])
    cal = calibrate(X, Y, idx)
    assert abs(cal["t2m"]["bias"] - 1.0) < 1e-9 and abs(cal["sp"]["bias"] - 120.0) < 1e-6 and cal["u10"]["sd"] == 1.0
    Y2 = Y.copy(); Y2[0, 0] = np.nan
    Z = condition(X, Y2, idx, cal, CH, H, nh)
    assert np.array_equal(Z[0], X[0]) and not np.array_equal(Z[1], X[1])    # a case with a missing reading is left alone
    assert np.allclose(rtps(Z, X, 1.0).std(1, ddof=1), X.std(1, ddof=1)) and np.allclose(rtps(Z, X, 0.0), Z)
    assert np.allclose(rtps(Z, X, 0.5).mean(1), Z.mean(1)) and np.allclose(rtps(Z, X, 0.7)[0], X[0])
    print("selfcheck ok", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="s214"); ap.add_argument("--selfcheck", action="store_true")
    ap.add_argument("--max", type=int); ap.add_argument("--fit-max", type=int, default=600); ap.add_argument("--members", type=int, default=100)
    ap.add_argument("--rtps-pick", action="store_true")
    a = ap.parse_args()
    selfcheck()
    if a.selfcheck:
        return
    log = f"data/kit/v3/{a.tag}.log"
    if os.path.exists(log):
        raise SystemExit(f"{log} exists: use a new --tag")
    lines = []
    def say(s=""):
        print(s, flush=True); lines.append(s)
    from tempest.output.global_atmosphere import GlobalAtmosphere
    H, nh, idx = layout(); ga = GlobalAtmosphere("models/global/bundle_v3")
    say(f"V3 s2.14 DoL-Surface; M {a.members}; 0sab hybrid update on t2m / rh2m / sp / u10 / v10; no 3 h tendency "
        "(IGRA >= 12 h apart, no 3-hourly ERA5 surface series on disk)")
    R = "data/kit/rebuild/"
    def bench(cases_csv, truth_npz, years, cap):
        c = pd.read_csv(cases_csv); z = np.load(truth_npz)
        assert list(z["case"]) == c.case.tolist()
        sel = c.year.isin(years).to_numpy().copy()
        if cap and sel.sum() > cap:                                       # evenly spaced (cases are sorted by station)
            keep = np.flatnonzero(sel)[np.linspace(0, sel.sum() - 1, cap).round().astype(int)]
            sel[:] = False; sel[keep] = True
        c = c[sel].reset_index(drop=True); y = {v: z[v][sel] for v in V}
        assert set(c.year) <= set(years)
        return c, y
    t0 = time.time()
    cf, yf = bench(R + "b5_cases.csv", R + "b5_truth.npz", (2021,), a.fit_max)
    Xf = members(ga, cf, a.members); Yf = readings(cf, yf, surface_obs(cf))
    cal = calibrate(Xf, Yf, idx) if not a.rtps_pick else calibrate(Xf[0::2], Yf[0::2], idx)
    alpha = None
    if a.rtps_pick:
        Xp, Yp, yp = Xf[1::2], Yf[1::2], {v: yf[v][1::2] for v in V}
        Zp = condition(Xp, Yp, idx, cal, CH, H, nh)
        covs = {al: score(split(rtps(Zp, Xp, al), nh), yp, H)[1] for al in (0.0,) + RTPS_GRID}
        alpha = next((al for al in RTPS_GRID if covs[al] >= RTPS_COV), 1.0)
        say(f"RTPS pick on FIT odd half ({len(Xp)} cases; readings calibrated on the even half): cov90 "
            + ", ".join(f"a {al:g} {c:.3f}" for al, c in covs.items()) + f"; uncond {score(split(Xp, nh), yp, H)[1]:.3f} -> alpha {alpha:g}")
    say(f"FIT B5 2021 {len(cf)} cases ({time.time() - t0:.0f} s): " + "; ".join(f"{c} bias {v['bias']:+.3g} sd {v['sd']:.3g} (n {v['n']})" for c, v in cal.items()))
    cd, yd = bench(R + "dev_cases.csv", R + "dev_truth.npz", (2022, 2023), a.max)
    Xd = members(ga, cd, a.members); Yd = readings(cd, yd, surface_obs(cd))
    have = np.isfinite(Yd).all(1)
    say(f"DEV 2022-23 {len(cd)} cases, {int(have.sum())} with all 5 readings ({time.time() - t0:.0f} s)")
    st = cd.station.to_numpy()
    cu, covu = score(split(Xd, nh), yd, H)
    res = {"cal": cal, "rtps_alpha": alpha, "n": len(cd), "n_obs": int(have.sum()), "cov90": {"uncond": covu}}
    arms = (("surface", CH, None), ("uvT", ("t2m", "u10", "v10"), None)) if alpha is None else \
        (("surface_noRTPS", CH, None), ("surface", CH, alpha))
    for arm, chans, al in arms:
        Z = condition(Xd, Yd, idx, cal, chans, H, nh)
        Z = Z if al is None else rtps(Z, Xd, al)
        cs, cov = score(split(Z, nh), yd, H)
        res[arm] = compare(cu, cs, st, say, f"{arm} vs uncond")
        res["cov90"][arm] = cov
        say(f"{arm}: cov90 {cov:.3f} (uncond {covu:.3f})")
    s = res["surface"]
    gate = {"0-3 km CI < 0": all(s[f"{v} 0-3 km"]["hi"] < 0 for v in V), "cov90": 0.85 <= res["cov90"]["surface"] <= 0.94,
            "above 3 km <= 0.5 %": all(s[f"{v} {b}"]["pct"] <= 0.5 for v in V for b in BAND if b != "0-3 km")}
    res["gate"] = gate; res["pass"] = all(gate.values())
    say(f"\nRULE {'PASS' if res['pass'] else 'FAIL'}: {gate}")
    os.makedirs("data/kit/v3", exist_ok=True)
    open(log, "w").write("\n".join(lines) + "\n")
    json.dump(res, open(f"data/kit/v3/{a.tag}.json", "w"), indent=1)


if __name__ == "__main__":
    main()
