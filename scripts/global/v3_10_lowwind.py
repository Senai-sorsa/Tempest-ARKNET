"""V3-10 (docs/plans/V3_WORKPLAN.md): climate mode (StackAtmosphere V2) low-level wind clim blend below 2 km + RA28 turning.

Arm LW: V2 already puts whole station launches (1991-2020) in the last round((1 - w) M) = 15 members (CM1c, w 0.85). LW gives
u / v a larger clim share below 2 km: members M - k1 .. M - k0 - 1 (k1 = round((1 - w_low) M)) take a further clim launch with
weight a(z) = 1 at z <= 1 km, cosine to 0 at 2 km, model above. T untouched. w_low FIT ON B5 2021 ONLY (grid below, min u + v
0-1 km CRPS), 2019-20 shown for stability. Judged once on DEV 2022-23.
Rule (set before the DEV run): u and v 0-1 km CRPS better with the 95 % station-block CI excluding 0, and no u / v / T x band
cell worse with CI excluding 0 -> serve as opt-in (StackAtmosphere(low_w=...)); default flip only if that holds.

RA28 (re-implemented; the 2026-12-06 scratch is gone): rotate each member's u / v departure from the ensemble mean below 1.5 km
by theta(z, hemisphere) = median balloon turning (10 m -> z) - median member turning, both from B5 2019-21 (no DEV truth);
tropics (abs(lat) <= 15) untouched, mean kept. Check: DEV member turning 10 m -> 1.5 km vs DEV balloons, CRPS change (expected
neutral, rule: no cell worse with CI excluding 0 -> opt-in realism option).
Fair-free CRPS as cmp_score (EG.crps), bands RE.BAND.  python -I scripts/global/v3_10_lowwind.py"""
import os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
os.chdir(ROOT)
import earthgram_global as EG
import rebuild_exp as RE
from tempest.output.stack_atmosphere import shrink, mix
import json

V, BAND = ("u", "v", "T"), RE.BAND
H = np.asarray(json.load(open("models/global/bundle_v3_gx22le/stack.json"))["heights_m"])
CFG = json.load(open("models/global/bundle_v3_gx22le/stack.json"))
K = {v: np.asarray(CFG["k"][v]) for v in "uv"}; W, MINL = float(CFG["w"]), int(CFG["min_launches"])
GRID = tuple(float(x) for x in os.environ.get("LW_GRID", "0.85,0.80,0.75,0.70,0.65,0.60,0.55,0.50,0.40").split(","))
Z1, Z2 = float(os.environ.get("LW_Z1", 1000)), float(os.environ.get("LW_Z2", 2000))   # variants (0ow tuning): env, logged by tag


def ramp(z1=None, z2=None):
    z1, z2 = Z1 if z1 is None else z1, Z2 if z2 is None else z2
    return np.where(H <= z1, 1.0, np.where(H >= z2, 0.0, 0.5 * (1 + np.cos(np.pi * (H - z1) / (z2 - z1)))))


def final(raw, C):
    Y = dict(raw)
    for v in "uv":
        with np.errstate(invalid="ignore"):
            cm = np.nanmean(C[v], 1)
        Y[v] = shrink(raw[v], np.where(np.isfinite(cm), cm, np.nanmean(raw[v], 1)), K[v])
    return mix(Y, C, W, MINL)


def lowmix(F, C, w_low, a=None):
    """F = final (CM1c already applied), C clim banks -> u / v with members M-k1..M-k0-1 blended toward further clim launches."""
    a = ramp() if a is None else a
    M = F["u"].shape[1]; k0, k1 = int(round((1 - W) * M)), int(round((1 - w_low) * M))
    out = {v: F[v].copy() for v in V}
    if k1 <= k0:
        return out
    ok = np.logical_and.reduce([np.isfinite(C[v]).any(2) for v in V])
    order = np.argsort(~ok, 1, kind="stable"); nv = ok.sum(1)
    for i in np.flatnonzero(nv >= MINL):
        kk = min(k1, nv[i])
        if kk <= k0:
            continue
        mem = np.arange(M - kk, M - k0)                    # model members that take a low-level clim launch
        lau = order[i, k0:kk][::-1]                        # launches not already used by CM1c
        for v in "uv":
            c_ = C[v][i, lau]
            good = np.isfinite(c_)
            out[v][i, mem] = np.where(good, a * c_ + (1 - a) * F[v][i, mem], F[v][i, mem])
    return out


def turning(u, v, j):
    """direction change (deg, + = veering clockwise) from height 0 (10 m) to height index j; u, v (..., L)."""
    d0, d1 = np.arctan2(u[..., 0], v[..., 0]), np.arctan2(u[..., j], v[..., j])
    return (np.degrees(d1 - d0) + 180) % 360 - 180


J15 = int(np.flatnonzero(H == 1500.0)[0])


def ra28_fit(F, y, lat):
    """theta (2, L) per hemisphere: median balloon turning - median member turning per height below 1.5 km (others 0)."""
    th = np.zeros((2, len(H)))
    for hk, sel in enumerate((lat > 15, lat < -15)):
        for j in range(1, J15 + 1):
            tb = turning(y["u"][sel], y["v"][sel], j)
            tm = turning(F["u"][sel], F["v"][sel], j)
            th[hk, j] = np.nanmedian(tb) - np.nanmedian(tm)
    return th


def ra28_apply(F, lat, th):
    out = {v: F[v].copy() for v in V}
    for hk, sel in enumerate((lat > 15, lat < -15)):
        idx = np.flatnonzero(sel)
        mu_u, mu_v = np.nanmean(F["u"][idx], 1, keepdims=True), np.nanmean(F["v"][idx], 1, keepdims=True)
        du, dv = F["u"][idx] - mu_u, F["v"][idx] - mu_v
        t = -np.radians(th[hk])[None, None]                 # + theta = veer = clockwise rotation of the (u, v) vector
        ru, rv = du * np.cos(t) - dv * np.sin(t), du * np.sin(t) + dv * np.cos(t)
        out["u"][idx], out["v"][idx] = mu_u + ru, mu_v + rv
    return out


def cells(e, y):
    out = {}
    for v in V:
        cr = EG.crps(e[v], y[v])
        for b, j in BAND.items():
            out[(v, b)] = np.nanmean(cr[:, j], 1)
    return out


def compare(base, cand, y, st, tag, seed=5):
    cb, cc = cells(base, y), cells(cand, y)
    rng = np.random.default_rng(seed); worse = better = []
    worse, better = [], []
    print(f"\n== {tag}: % CRPS vs V2 (* CI < 0, ! CI > 0)")
    print("  " + " ".join(f"{b:>10s}" for b in BAND))
    for v in V:
        row = []
        for b in BAND:
            d = cc[(v, b)] - cb[(v, b)]
            m, lo, hi = EG.boot(d, st, rng, 1000)
            ref = np.nanmean(cb[(v, b)])
            mk = "*" if hi < 0 else "!" if lo > 0 else " "
            (better if hi < 0 else worse if lo > 0 else []).append((v, b))
            row.append(f"{100 * m / ref:+8.2f}{mk}")
        print(f"{v} " + " ".join(row))
    return better, worse


def load(prefix_raw, clim, truth, cases, years):
    c = pd.read_csv(cases)
    r, cl, t = (np.load(f) for f in (prefix_raw, clim, truth))
    assert list(r["case"]) == list(cl["case"]) == list(t["case"]) == c.case.tolist()
    sel = c.year.isin(years).to_numpy()
    g = lambda z: {v: z[v][sel].astype(float) for v in V}
    return c[sel].reset_index(drop=True), g(r), g(cl), g(t)


def main():
    rk = lambda k: f"{k[0]}{k[1]}"
    # ---- fit on B5 (2019-21 rows; w_low from 2021 only)
    B = "data/kit/rebuild/"
    cb, rb, clb, yb = load(B + "b5_gx22le_s100.npz", B + "b5_clim_le2018.npz", B + "b5_truth.npz", B + "b5_cases.csv", (2019, 2020, 2021))
    assert cb.year.max() <= 2021
    Fb = final(rb, clb)
    yr = cb.year.to_numpy()
    print("== B5 fit: u + v 0-1 km CRPS by w_low (2021 = fit year; 2019 / 2020 shown)")
    best, bs = None, np.inf
    for wl in GRID:
        L = lowmix(Fb, clb, wl)
        s = {}
        for y_ in (2019, 2020, 2021):
            m = yr == y_
            s[y_] = sum(np.nanmean(np.nanmean(EG.crps(L[v][m], yb[v][m])[:, BAND["0-1 km"]], 1)) for v in "uv")
        print(f"  w_low {wl:.2f}: 2021 {s[2021]:.4f}   2019 {s[2019]:.4f}   2020 {s[2020]:.4f}")
        if s[2021] < bs - 1e-9:
            best, bs = wl, s[2021]
    print(f"chosen w_low = {best:.2f} (2021)")
    th = ra28_fit(Fb, yb, cb.lat.to_numpy())
    print("RA28 theta (deg) NH / SH at 100 m, 500 m, 1 km, 1.5 km:",
          [f"{th[0, j]:+.1f}/{th[1, j]:+.1f}" for j in (2, 6, 8, J15)])

    # ---- DEV 2022-23, once
    D = "data/kit/cmp/"
    c, raw, C, y = load(D + "cmp_v2raw.npz", D + "cmp_clim.npz", D + "cmp_truth.npz", D + "cmp_cases.csv", (2022, 2023))
    assert set(c.year) <= {2022, 2023}
    zf = np.load(D + "cmp_v2.npz"); cc_ = pd.read_csv(D + "cmp_cases.csv"); s = cc_.year.isin((2022, 2023)).to_numpy()
    F = final(raw, C)
    for v in V:   # selfcheck: the saved V2 equals final(raw, clim) as served
        assert np.allclose(F[v], zf[v][s].astype(float), atol=1e-4, equal_nan=True), v
    assert all(np.array_equal(lowmix(F, C, W)[v], F[v], equal_nan=True) for v in V)   # w_low = w: identity
    print(f"\nselfcheck ok: DEV {len(c)} cases, {c.station.nunique()} stations; saved V2 == final(raw, clim)")
    st = c.station.to_numpy()
    L = lowmix(F, C, best)
    better, worse = compare(F, L, y, st, f"LW w_low {best:.2f}")
    ok = ("u", "0-1 km") in better and ("v", "0-1 km") in better and not worse
    print(f"RULE LW {'PASS' if ok else 'FAIL'}: better {[rk(k) for k in better]}, worse {[rk(k) for k in worse]}")

    lat = c.lat.to_numpy()
    R = ra28_apply(F, lat, th)
    for tag, E in (("V2", F), ("V2+RA28", R)):
        for hk, sel in enumerate((lat > 15, lat < -15)):
            print(f"  {tag:8s} {'NH' if hk == 0 else 'SH'} member turning 10 m -> 1.5 km median {np.nanmedian(turning(E['u'][sel], E['v'][sel], J15)):+.1f} deg"
                  f" (DEV balloons {np.nanmedian(turning(y['u'][sel], y['v'][sel], J15)):+.1f}; ens mean {np.nanmedian(turning(np.nanmean(E['u'][sel], 1), np.nanmean(E['v'][sel], 1), J15)):+.1f})")
    b2, w2 = compare(F, R, y, st, "RA28 turning")
    print(f"RULE RA28 {'PASS (neutral or better)' if not w2 else 'FAIL'}: better {[rk(k) for k in b2]}, worse {[rk(k) for k in w2]}")
    tag = os.environ.get("LW_TAG", "")
    np.savez(f"data/kit/v3/v3_10_params{tag}.npz", w_low=best, z1=Z1, z2=Z2, ra28_theta=th, heights=H)


if __name__ == "__main__":
    main()
