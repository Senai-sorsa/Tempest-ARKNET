"""V3-15b (2026-12-16, F-T24): parsimonious Mode F spread fixes after V3-15 (0p2 FAIL: per var x lead x band static
scales gained <= 0.3 % and were unstable across folds; the served stack is under-dispersed, cov90 0.84-0.86, T miss 0.21 at
24 h in 2024). Same bench and base as v3_15_spread.py (RK2 2023 DEV case-leads, SM.build, s150 + T10e). Fewer free
parameters, so the fitted factors should hold across folds:
  S1  one static scale per variable (pooled over leads and bands)
  S2  scale per variable x lead (pooled over bands)
  S3  scale per variable x band (pooled over leads)
  S4  V3-15 arm B (var x lead x band) shrunk half-way to 1
  S5  additive spread floor per variable x band (pooled leads): member deviations x sqrt(1 + (a sd_b)^2 / var), with sd_b
      the band's median member sd and a on 0 .. 1 step 0.05 (representativeness-like extra variance, not a ratio)
All arms 2-fold out-of-fold by valid time (fold 0 < median <= fold 1), fair CRPS, 400-case bootstrap.
Rule (set before the run, as V3-15 B): an arm is served as opt-in if out-of-fold CRPS is lower in all 3 variables
pooled, CI < 0 in >= 2, and no var x band cell worse with CI > 0. Default-flip candidate only if also cov90 closer to
0.90 in 3 of 3 and the two folds' factors agree within 0.06 (a within 0.10) in every cell. The best passing arm (lowest
mean CRPS change) is the F-T24 answer; if none passes, F-T24 is closed for the served stack and moves to the rebuild
(C1 in-model calibration). Also printed: T at 24 h CRPS and cov90 per arm (the F-T24 cell).
Read-only, CPU.  python -I scripts/global/v3_15b_spread_pooled.py ROOT [--selfcheck]"""
import os, sys
R = sys.argv[1]
sys.path[:0] = [os.path.join(R, "scripts", "global")]
import numpy as np
import pandas as pd
import mf_layer_port_check as P
import v3_15_spread as B
SM, RB = P.SM, P.RB
H, V, nh = P.H, P.V, P.nh
GRID, LEADS, scale = B.GRID, B.LEADS, B.scale
AGRID = np.round(np.arange(0.0, 1.0001, 0.05), 2)


def fit_g(x, y, rows, cols):
    """one grid scale for x[rows][:, :, cols] (fair CRPS)."""
    xs, ys = x[rows][:, :, cols], y[rows][:, cols]
    c = [np.nanmean(P.fair_crps(scale(xs, g), ys)) for g in GRID]
    return float(GRID[int(np.nanargmin(c))])


def floor_apply(x, a, sdb):
    """member deviations x sqrt(1 + (a sdb)^2 / var) per case and column (var = member variance)."""
    mu = x.mean(1, keepdims=True)
    var = np.maximum(x.var(1, keepdims=True), 1e-12)
    return mu + (x - mu) * np.sqrt(1.0 + (a * sdb) ** 2 / var)


def fit_a(x, y, rows, cols):
    xs, ys = x[rows][:, :, cols], y[rows][:, cols]
    sdb = float(np.nanmedian(xs.std(1)))
    c = [np.nanmean(P.fair_crps(floor_apply(xs, a, sdb), ys)) for a in AGRID]
    return float(AGRID[int(np.nanargmin(c))]), sdb


def bands():
    return [(bn, (H >= lo) & (H < hi)) for bn, (lo, hi) in SM.BANDS.items()]


def selfcheck():
    r = np.random.default_rng(0); n, M = 300, 60
    x = r.standard_normal((n, M, nh)) * 0.7; y = r.standard_normal((n, nh))
    allr, allc = np.ones(n, bool), np.ones(nh, bool)
    assert abs(fit_g(x, y, allr, allc) - 1 / 0.7) < 0.08
    a, sdb = fit_a(x, y, allr, allc)
    assert 0.6 <= a <= 1.0 and abs(sdb - 0.7) < 0.05, (a, sdb)          # var 0.49 + (a 0.7)^2 ~ 1 -> a ~ 1.02
    assert np.allclose(floor_apply(x, 0.0, 1.0), x)
    print("selfcheck ok")


def main():
    selfcheck()
    if "--selfcheck" in sys.argv:
        return
    c, y, _, cl = RB.load()
    f2 = dict(np.load(P.K + "final_combo/mf_mf2r_rec_ens2.npz"))
    ii = f2["idx"].astype(int); lead = f2["lead"].astype(float); n = len(ii)
    assert set(c.year.to_numpy()[ii]) == {2023}   # DEV 2023 only (as v3_06_dk_router)
    valid = pd.to_datetime(c.time_utc.to_numpy()[ii]).to_numpy().astype("datetime64[h]")
    rep = np.load(P.K + "rk2/rep_sd_2016_2021_uvtrh.npz")["rep_sd"].reshape(-1)
    rb = np.load(P.K + "rk2/rep_bias_2016_2021_uvtrh.npz")["rep_bias"].reshape(-1)
    pz = np.load(P.K + "rk2/br10e_params.npz")
    tp = {"c": pz["A_Tonly_c"], "d": pz["A_Tonly_d"]}; s150 = SM.s150()
    z = np.random.default_rng(11).standard_normal((n, 100, f2["mu"].shape[1]))
    clm = {v: cl[v][ii] for v in V}; yy = {v: y[v][ii] for v in V}
    mu0, sd0 = f2["fc"] + f2["mu"] + rb[None], np.sqrt(f2["sd"] ** 2 + rep[None] ** 2)
    base = SM.build(mu0, sd0, z, lead, clm, SM.LAYERS, s150, tp)
    boot = [np.random.default_rng(5 + j).integers(0, n, n) for j in range(400)]
    med = np.sort(valid)[n // 2]
    fold = (valid >= med).astype(int)
    allc = np.ones(nh, bool)
    print(f"cases {n}, fold split at {med}")

    arms, factors = {}, {}
    for name in ("S1", "S2", "S3", "S4", "S5"):
        oof = {v: base[v].copy() for v in V}; fac = {}
        for v in V:
            for f in (0, 1):
                fit, app = fold == f, fold == 1 - f
                if name == "S1":
                    g = fit_g(base[v], yy[v], fit, allc); fac[(v, f)] = [g]
                    oof[v][app] = scale(base[v][app], g)
                elif name == "S2":
                    fac[(v, f)] = []
                    for L in LEADS:
                        g = fit_g(base[v], yy[v], fit & (lead == L), allc); fac[(v, f)].append(g)
                        k = app & (lead == L); oof[v][k] = scale(base[v][k], g)
                elif name == "S3":
                    sv = np.ones(nh); fac[(v, f)] = []
                    for bn, hb in bands():
                        g = fit_g(base[v], yy[v], fit, hb); sv[hb] = g; fac[(v, f)].append(g)
                    oof[v][app] = scale(base[v][app], sv)
                elif name == "S4":
                    fac[(v, f)] = []
                    for L in LEADS:
                        sv = 1.0 + 0.5 * (B.fit_static(base[v], yy[v], fit & (lead == L)) - 1.0)
                        fac[(v, f)] += [float(sv[hb][0]) for _, hb in bands()]
                        k = app & (lead == L); oof[v][k] = scale(base[v][k], sv)
                else:
                    fac[(v, f)] = []
                    out = oof[v][app]
                    for bn, hb in bands():
                        a, sdb = fit_a(base[v], yy[v], fit, hb); fac[(v, f)].append(a)
                        out[:, :, hb] = floor_apply(base[v][app][:, :, hb], a, sdb)
                    oof[v][app] = out
        arms[name], factors[name] = oof, fac
        print(f"  {name} fitted", flush=True)

    crps = lambda d, v: P.fair_crps(d[v], yy[v])
    print("\n== per arm (out-of-fold, pooled leads and heights; CRPS vs base)")
    best, summary = None, {}
    k24 = lead == 24
    for name, oof in arms.items():
        tol = 0.10 if name == "S5" else 0.06
        stable = all(np.max(np.abs(np.subtract(factors[name][(v, 0)], factors[name][(v, 1)]))) <= tol for v in V)
        nci, allbetter, closer3, worse, ds = 0, True, True, False, []
        print(f"-- {name}: factors fold0/fold1 " + "; ".join(
            f"{v} " + " ".join(f"{a:.2f}/{b:.2f}" for a, b in zip(factors[name][(v, 0)], factors[name][(v, 1)])) for v in V))
        for v in V:
            p, q = crps(oof, v), crps(base, v)
            okr = np.isfinite(p) & np.isfinite(q)
            pm, qm = np.nanmean(np.where(okr, p, np.nan), 1), np.nanmean(np.where(okr, q, np.nan), 1)
            d = 100 * (np.nanmean(pm) / np.nanmean(qm) - 1)
            lo_, hi_ = np.percentile([100 * (np.nanmean(pm[j]) / np.nanmean(qm[j]) - 1) for j in boot], [2.5, 97.5])
            cb, ca = B.cov90(base[v], yy[v]), B.cov90(oof[v], yy[v])
            allbetter &= d < 0; nci += hi_ < 0; closer3 &= abs(ca - 0.9) < abs(cb - 0.9); ds.append(d)
            cells = []
            for bn, hb in bands():
                pb, qb = np.nanmean(p[:, hb], 1), np.nanmean(q[:, hb], 1)
                bl, bh = np.percentile([100 * (np.nanmean(pb[j]) / np.nanmean(qb[j]) - 1) for j in boot], [2.5, 97.5])
                worse |= bl > 0
                cells.append(f"{bn} {100 * (np.nanmean(pb) / np.nanmean(qb) - 1):+.2f}{'!' if bl > 0 else ('*' if bh < 0 else '')}")
            print(f"   {v}: CRPS {d:+.2f} % (CI {lo_:+.2f} .. {hi_:+.2f}); cov90 {cb:.3f} -> {ca:.3f}; " + ", ".join(cells))
        pt, qt = np.nanmean(crps(oof, "T")[k24]), np.nanmean(crps(base, "T")[k24])
        t24 = (100 * (pt / qt - 1), B.cov90(base["T"][k24], yy["T"][k24]), B.cov90(oof["T"][k24], yy["T"][k24]))
        ok = allbetter and nci >= 2 and not worse
        flip = ok and closer3 and stable
        summary[name] = dict(pass_=bool(ok), flip=bool(flip), mean_d=float(np.mean(ds)), ci_lt0=int(nci), stable=bool(stable),
                             T24_crps=float(t24[0]), T24_cov90=[float(t24[1]), float(t24[2])])
        print(f"   T 24 h: CRPS {t24[0]:+.2f} %, cov90 {t24[1]:.3f} -> {t24[2]:.3f}")
        print(f"   RULE {name}: {'PASS' if ok else 'FAIL'} (all better {allbetter}, CI<0 in {nci}, worse cell {worse}); "
              f"flip candidate {flip} (cov90 closer 3/3 {closer3}, stable {stable})")
        if ok and (best is None or summary[name]["mean_d"] < summary[best]["mean_d"]):
            best = name
    print(f"\nRESULT {summary}")
    print(f"DONE best {best}" + ("" if best else " (none pass: F-T24 closed for the served stack -> rebuild C1)"))


if __name__ == "__main__":
    main()
