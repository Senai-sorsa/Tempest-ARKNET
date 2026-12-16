"""V3-06 (2026-12-15): Dalcher-Kalnay (DK) lead weights for the Mode F station router vs the GX1 cosine ramp 8-14 d.
Fit (<= 2021 only): per variable x band, the DK logistic dE/dt = (a E + s)(1 - E) to the GEFS 2019 Q/clim CRPS ratio by day
(data/kit/info/i1_lead_curve.log, 0l5 corrected). Weight w(t) = clip((E(t) - E(8 d)) / (1 - E(8 d)), 0, 1): same start as GX1,
cell-wise saturation. Score: RK2 2023 DEV case-leads, the served stack s150 + T10e + router, DK vs GX1 (only 240 h moves).
Rule (set before, V3_WORKPLAN): no 240 h var x band cell (u v T, 0-1 / 1-5 / 5-12 / 12-18 km) worse with CI > 0 and >= 1 better
with CI < 0 -> serve as opt-in; flip only if all cells <= GX1. Read-only, CPU.
  python -I scripts/global/v3_06_dk_router.py ROOT"""
import os, re, sys
R = sys.argv[1]
sys.path[:0] = [os.path.join(R, "scripts", "global")]
import numpy as np
from scipy.optimize import least_squares
import mf_layer_port_check as P   # sets cwd and paths, br10_rev stub
SM, RB, G = P.SM, P.RB, P.G
H, V, nh = P.H, P.V, P.nh
A_DAY = float(os.environ.get("DK_A_DAY", 8))   # variants (tune rule): ramp start day; 8 = judged arm


def dk_curve(t, a, s, e0):
    """E(t) from E(0) = e0 by RK4, dt 0.05 d."""
    t = np.asarray(t, float); out = np.empty_like(t); e, tt, dt = e0, 0.0, 0.05
    f = lambda x: (a * x + s) * (1 - x)
    for k in np.argsort(t):
        while tt < t[k] - 1e-12:
            h = min(dt, t[k] - tt)
            k1 = f(e); k2 = f(e + h / 2 * k1); k3 = f(e + h / 2 * k2); k4 = f(e + h * k3)
            e += h / 6 * (k1 + 2 * k2 + 2 * k3 + k4); tt += h
        out[k] = e
    return out


def fit_curves(path="data/kit/info/i1_lead_curve.log"):
    cur = {}
    for line in open(path, encoding="utf-8"):
        m = re.match(r"^(u|v|T|RH)(\S+)\s+Q/clim ((?:[0-9.]+ ){10})", line)
        if m:
            cur[(m.group(1), m.group(2))] = np.array(m.group(3).split(), float)
    t = np.arange(10) + 0.5
    fits = {}
    for key, e in cur.items():
        if key[0] not in V:
            continue
        r = least_squares(lambda p: dk_curve(t, *p) - e, [0.3, 0.05, max(e[0] * 0.8, 0.05)],
                          bounds=([0, 0, 0.01], [5, 2, 0.99]))
        fits[key] = (r.x, float(np.sqrt(np.mean(r.fun ** 2))))
    return fits


def dk_weight(lead_h, fits, v, a_day=A_DAY):
    """(n,) leads -> (n, 1, nh) weights for variable v (piecewise constant per band)."""
    w = np.zeros((len(lead_h), 1, nh))
    for bn, (lo, hi) in SM.BANDS.items():
        p, _ = fits[(v, bn)]
        ea = dk_curve([a_day], *p)[0]
        et = dk_curve(np.asarray(lead_h) / 24.0, *p)
        wb = np.clip((et - ea) / (1 - ea), 0, 1)
        k = (H >= lo) & (H < hi)
        w[:, 0, k] = wb[:, None]
    return w


def selfcheck(fits):
    p = fits[("u", "0-1")][0]
    e = dk_curve(np.array([0.5, 5, 30]), *p)
    assert e[0] < e[1] < e[2] <= 1 and e[2] > 0.99
    w = dk_weight(np.array([24.0, 24.0 * A_DAY, 240.0, 2400.0]), fits, "u")
    assert np.all(w[:2] == 0) and np.all(w[2] > 0) and np.allclose(w[3], 1, atol=1e-3)
    print("selfcheck ok")


def main():
    fits = fit_curves()
    print("DK fits on GEFS 2019 Q/clim (a, s, E0; rmse); weight at 240 h vs GX1 0.250")
    for (v, bn), (p, rm) in sorted(fits.items()):
        w = dk_weight(np.array([240.0]), fits, v)[0, 0, (H >= SM.BANDS[bn][0]) & (H < SM.BANDS[bn][1])][0]
        print(f"  {v}{bn:6s} a {p[0]:.3f} s {p[1]:.3f} E0 {p[2]:.3f} rmse {rm:.3f}  w240 {w:.3f}")
    selfcheck(fits)
    c, y, _, cl = RB.load()
    f2 = dict(np.load(P.K + "final_combo/mf_mf2r_rec_ens2.npz"))
    ii = f2["idx"].astype(int); lead = f2["lead"].astype(float); n = len(ii)
    assert set(c.year.to_numpy()[ii]) == {2023}
    rep = np.load(P.K + "rk2/rep_sd_2016_2021_uvtrh.npz")["rep_sd"].reshape(-1)
    rb = np.load(P.K + "rk2/rep_bias_2016_2021_uvtrh.npz")["rep_bias"].reshape(-1)
    pz = np.load(P.K + "rk2/br10e_params.npz")
    tp = {"c": pz["A_Tonly_c"], "d": pz["A_Tonly_d"]}; s = SM.s150()
    z = np.random.default_rng(11).standard_normal((n, 100, f2["mu"].shape[1]))
    clm = {v: cl[v][ii] for v in V}; yy = {v: y[v][ii] for v in V}
    mu0, sd0 = f2["fc"] + f2["mu"] + rb[None], np.sqrt(f2["sd"] ** 2 + rep[None] ** 2)
    base = SM.build(mu0, sd0, z, lead, clm, ("s150", "T10e"), s, tp)
    gx = SM.build(mu0, sd0, z, lead, clm, SM.LAYERS, s, tp)
    dk = {v: SM.router(base[v], clm[v], dk_weight(lead, fits, v)) for v in V}
    sel = lead == 240
    if A_DAY >= 8:
        for v in V:
            assert np.array_equal(dk[v][~sel], gx[v][~sel])
    print(f"DK start day {A_DAY:g}; scored at 240 h")
    arms = {"GX1": gx, "DK": dk, "none": base}
    sc = {a: {v: P.fair_crps(d[v], yy[v]) for v in V} for a, d in arms.items()}
    boot = [np.random.default_rng(5 + j).integers(0, n, n) for j in range(400)]
    worse, better = [], []
    print("\n== 240 h fair CRPS % vs GX1 (* CI < 0, ! CI > 0)")
    for a in ("DK", "none"):
        row = []
        for v in V:
            for bn, (lo, hi) in P.BANDS.items():
                k = (H >= lo) & (H < hi)
                ok = sel & np.all([np.isfinite(sc[x][v][:, k]).any(1) for x in arms], 0)
                p, q = np.nanmean(sc[a][v][:, k], 1), np.nanmean(sc["GX1"][v][:, k], 1)
                est = 100 * (p[ok].mean() / q[ok].mean() - 1)
                lo_, hi_ = np.percentile([100 * (p[j][ok[j]].mean() / q[j][ok[j]].mean() - 1) for j in boot], [2.5, 97.5])
                row.append(f"{v}{bn} {est:+.1f}{'*' if hi_ < 0 else '!' if lo_ > 0 else ''}")
                if a == "DK" and bn != "all":
                    if lo_ > 0: worse.append((v, bn, round(est, 1)))
                    if hi_ < 0: better.append((v, bn, round(est, 1)))
        print(f"  {a:5s} " + "  ".join(row))
    passed = not worse and bool(better)
    print(f"\nDK cells worse CI > 0: {worse or 'none'}; better CI < 0: {better or 'none'}; "
          f"RULE {'PASS: serve DK as opt-in' if passed else 'FAIL: GX1 stays'}")


if __name__ == "__main__":
    main()
