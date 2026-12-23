"""V3-15 (2026-12-15): spread calibration variants for Mode F after 0ox (tau-DACI PASS, opt-in, gamma 0.05).
Same bench as v3_07_tau_daci.py (RK2 2023 DEV case-leads, base = SM.build, s150 + T10e). Arms:
  A  tau-DACI gamma 0.02 / 0.10 (one scale per var x lead), and banded tau-DACI (gamma 0.05, one scale per var x lead x band)
  B  static scale s per var x lead x band, 2-fold time split of DEV 2023 (fit s on one half by valid time on a grid
     0.80..1.50 step 0.02 minimising fair CRPS, score the other half; both folds pooled out-of-fold).
Rules (set before, V3_WORKPLAN):
  A  a variant replaces gamma 0.05 as the recommended opt-in setting only if its CRPS is lower than gamma 0.05 in 3 of 3
     variables and its cov90 is at least as close to 0.90 in 3 of 3.
  B  serve as opt-in if out-of-fold CRPS lower in all 3 variables pooled, CI < 0 (400 case bootstrap) in >= 2, and no
     var x band cell worse with CI > 0. Default-flip candidate only if also cov90 closer in 3 of 3 and the two folds'
     fitted scales agree within 0.06 per cell (stable), else opt-in only.
Read-only, CPU.  python -I scripts/global/v3_15_spread.py ROOT"""
import os, sys
R = sys.argv[1]
sys.path[:0] = [os.path.join(R, "scripts", "global")]
import numpy as np
import pandas as pd
import mf_layer_port_check as P
import v3_07_tau_daci as D
SM, RB = P.SM, P.RB
H, V, nh = P.H, P.V, P.nh
GRID = np.round(np.arange(0.80, 1.5001, 0.02), 2)
LEADS = (24, 120, 240)


def scale(x, s):
    """x (n, M, L) -> mean + s (x - mean); s scalar or (L,)."""
    mu = x.mean(1, keepdims=True)
    return mu + np.asarray(s)[None, None] * (x - mu) if np.ndim(s) else mu + s * (x - mu)


def cov90(x, y):
    lo, hi = np.nanpercentile(x, 5, 1), np.nanpercentile(x, 95, 1)
    g = np.isfinite(y) & np.isfinite(lo)
    return float(np.mean((y[g] >= lo[g]) & (y[g] <= hi[g])))


def fit_static(x, y, mask):
    """best grid s per band (fair CRPS) using rows mask -> (nh,) scale vector."""
    out = np.ones(nh)
    for lo, hi in SM.BANDS.values():
        k = (H >= lo) & (H < hi)
        xs, ys = x[mask][:, :, k], y[mask][:, k]
        c = [np.nanmean(P.fair_crps(scale(xs, g), ys)) for g in GRID]
        out[k] = GRID[int(np.nanargmin(c))]
    return out


def selfcheck():
    r = np.random.default_rng(0); n, M = 300, 60
    x = r.standard_normal((n, M, nh)) * 0.7; y = r.standard_normal((n, nh))      # under-dispersed by 1/0.7
    s = fit_static(x, y, np.ones(n, bool))
    assert np.all(np.abs(s - 1 / 0.7) < 0.12), s
    assert np.allclose(scale(x, 1.0), x)
    print("selfcheck ok")


def main():
    selfcheck()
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
    crps = lambda d, v: P.fair_crps(d[v], yy[v])

    # ---- arm A: DACI variants
    arms = {}
    for name, g, banded in (("g0.05", 0.05, False), ("g0.02", 0.02, False), ("g0.10", 0.10, False), ("band", 0.05, True)):
        adj = {v: base[v].copy() for v in V}
        for v in V:
            for L in LEADS:
                k = np.flatnonzero(lead == L)
                if not banded:
                    adj[v][k] = D.daci(base[v][k], yy[v][k], valid[k], L, gamma=g)[0]
                else:
                    for lo, hi in SM.BANDS.values():
                        hb = (H >= lo) & (H < hi)
                        o = D.daci(base[v][k][:, :, hb], yy[v][k][:, hb], valid[k], L, gamma=g)[0]
                        tmp = adj[v][k]; tmp[:, :, hb] = o; adj[v][k] = tmp
        arms[name] = adj
    print("== arm A: tau-DACI variants (pooled leads and heights); CRPS vs base")
    ref = {v: np.nanmean(crps(arms["g0.05"], v)) for v in V}
    for name, adj in arms.items():
        row = []
        for v in V:
            cb, ca = np.nanmean(crps(base, v)), np.nanmean(crps(adj, v))
            row.append(f"{v} cov90 {cov90(adj[v], yy[v]):.3f} CRPS {100 * (ca / cb - 1):+.2f} % (vs g0.05 {100 * (ca / ref[v] - 1):+.2f} %)")
        print(f"  {name:6s} " + " | ".join(row))
    print("  base   " + " | ".join(f"{v} cov90 {cov90(base[v], yy[v]):.3f}" for v in V))
    for name in ("g0.02", "g0.10", "band"):
        better = all(np.nanmean(crps(arms[name], v)) < ref[v] for v in V)
        closer = all(abs(cov90(arms[name][v], yy[v]) - 0.9) <= abs(cov90(arms["g0.05"][v], yy[v]) - 0.9) for v in V)
        print(f"  RULE A {name}: {'PASS (replaces g0.05)' if better and closer else 'FAIL'}")

    # ---- arm B: static scale, 2-fold time split
    med = np.sort(valid)[n // 2]
    fold = (valid >= med).astype(int)
    oof = {v: base[v].copy() for v in V}; scales = {}
    for v in V:
        for L in LEADS:
            for f in (0, 1):
                fitm = (lead == L) & (fold == f)
                sv = fit_static(base[v], yy[v], fitm)
                scales[(v, L, f)] = sv
                k = np.flatnonzero((lead == L) & (fold == 1 - f))
                oof[v][k] = scale(base[v][k], sv)
    print("\n== arm B: static scale per var x lead x band, 2-fold time split (fold 0 < %s <= fold 1)" % med)
    stable = True
    for v in V:
        for L in LEADS:
            a, b = scales[(v, L, 0)], scales[(v, L, 1)]
            bands = [f"{bn} {a[(H >= lo) & (H < hi)][0]:.2f}/{b[(H >= lo) & (H < hi)][0]:.2f}" for bn, (lo, hi) in SM.BANDS.items()]
            stable &= bool(np.max(np.abs(a - b)) <= 0.06)
            print(f"  {v} {L:3d} h scale fold0/fold1: " + ", ".join(bands))
    nci, allbetter, closer3, worse_cell = 0, True, True, False
    for v in V:
        p, q = crps(oof, v), crps(base, v)
        okr = np.isfinite(p) & np.isfinite(q)
        d = 100 * (np.nanmean(np.where(okr, p, np.nan)) / np.nanmean(np.where(okr, q, np.nan)) - 1)
        pm, qm = np.nanmean(np.where(okr, p, np.nan), 1), np.nanmean(np.where(okr, q, np.nan), 1)
        lo_, hi_ = np.percentile([100 * (np.nanmean(pm[j]) / np.nanmean(qm[j]) - 1) for j in boot], [2.5, 97.5])
        cb, ca = cov90(base[v], yy[v]), cov90(oof[v], yy[v])
        allbetter &= d < 0; nci += hi_ < 0; closer3 &= abs(ca - 0.9) < abs(cb - 0.9)
        print(f"  {v}: CRPS {d:+.2f} % (CI {lo_:+.2f} .. {hi_:+.2f}); cov90 {cb:.3f} -> {ca:.3f}")
        for bn, (lo, hi) in SM.BANDS.items():
            k = (H >= lo) & (H < hi)
            pb, qb = np.nanmean(p[:, k], 1), np.nanmean(q[:, k], 1)
            bl, bh = np.percentile([100 * (np.nanmean(pb[j]) / np.nanmean(qb[j]) - 1) for j in boot], [2.5, 97.5])
            db = 100 * (np.nanmean(pb) / np.nanmean(qb) - 1)
            worse_cell |= bl > 0
            print(f"      {bn:5s} {db:+.2f} % (CI {bl:+.2f} .. {bh:+.2f}){'  WORSE' if bl > 0 else ''}")
    passB = allbetter and nci >= 2 and not worse_cell
    print(f"\nRULE B: {'PASS' if passB else 'FAIL'} (all better {allbetter}, CI<0 in {nci}, worse cell {worse_cell}); "
          f"flip candidate: {passB and closer3 and stable} (cov90 closer 3/3 {closer3}, folds stable {stable})")


if __name__ == "__main__":
    main()
