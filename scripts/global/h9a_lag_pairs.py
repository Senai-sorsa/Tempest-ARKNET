"""H9a (MASTER_PLAN §4.3b, = T51 / F1 pilot): CorrMonte-style time-correlated profile pairs from the global generator.

Two draws at one place, t0 and t0 + lag, share their noise: eps2 = rho * eps1 + sqrt(1 - rho^2) * e (chi shared).
rho = 0 is what two separate calls give today (independent draws). For same-station IGRA sounding pairs (years <= 2021
only, no locked holdout places), score the lag difference x(t0 + lag) - x(t0) per height: ensemble CRPS of the observed
difference against the member differences, and the spread ratio (mean member SD / RMS of the observed difference).
The best rho per band is the CorrMonte setting; the gate later is this CRPS against GRAM 2024b CorrMonte.
Pilot shortcuts: no clim blend and no site shift (both near-identical at t0 and t0 + lag, so they mostly cancel in the
difference; shortcut: add them if rho is adopted for the API). Nothing is read from 2022 on.
    python scripts/global/h9a_lag_pairs.py [--lag 12] [--pairs 400] [--out results/H9/h9a_lag12.csv]
"""
import argparse, glob, os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG

RHOS = [0.0, 0.3, 0.5, 0.7, 0.8, 0.9, 0.95]
BANDS = [(0, 1000), (1000, 5000), (5000, 12000), (12000, 18001)]


def crps_ens(X, y):
    """X (m, ...) members, y (...) obs -> CRPS (...), NaN where y is NaN (sorted-member formula)."""
    m = X.shape[0]
    Xs = np.sort(X, 0)
    w = (2 * np.arange(1, m + 1) - m - 1).reshape((m,) + (1,) * (X.ndim - 1))
    return np.abs(X - y).mean(0) - (w * Xs).sum(0) / (m * m)


def find_pairs(lag, n_pairs, per_station, seed):
    """-> list of (file, i0, i1, lat, lon, t0) same-station sounding pairs exactly lag hours apart, years <= 2021."""
    from tempest.geo import holdout
    from tempest.ingest.igra_to_heights import load
    rng = np.random.default_rng(seed)
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "igra_heights", "*.npz"))):
        d = load(f)
        t = d["time"]
        ok = t < np.datetime64("2022-01-01")                           # firewall: DEV 2022-23 and later never read
        if not ok.any() or holdout.locked_mask(d["lat"][:1], d["lon"][:1]).any():
            continue
        th = t.astype(np.int64)
        j = np.searchsorted(th, th + lag)
        j = np.minimum(j, len(t) - 1)
        i0 = np.flatnonzero(ok & (th[j] == th + lag) & ok[j])
        if not len(i0):
            continue
        i0 = rng.choice(i0, min(per_station, len(i0)), replace=False)
        out += [(f, int(i), int(j[i]), float(d["lat"][i]), float(d["lon"][i]), pd.Timestamp(t[i])) for i in i0]
    rng.shuffle(out)
    return out[:n_pairs]


def raw_eps(ga, cond, e, x):
    """GlobalAtmosphere.raw with the noise given (same padding and sp offset)."""
    from tempest.generator.sample import standard_pressure
    n = len(cond)
    pad = -n % ga.K
    if pad:
        cond, e, x = (np.concatenate([a, a[:pad]]) for a in (cond, e, x))
    out = ga.sess.run(None, {"cond": cond, "eps": e, "chi": x})[0][:n]
    if ga.sp_offset is not None:
        jj, ec = ga.sp_offset
        out[:, jj] += standard_pressure(cond[:n, ec].astype(np.float64)).astype(np.float32)
    return out


def summary(obs, crps, sd, H):
    """(pairs, 3, nh) obs and (rho, pairs, 3, nh) crps / sd -> per var x band x rho table."""
    rows = []
    for vi, v in enumerate(EG.VARS):
        for lo, hi in BANDS:
            b = (H >= lo) & (H < hi)
            o = obs[:, vi, b]
            ok = np.isfinite(o)
            rms = float(np.sqrt(np.nanmean(o ** 2)))
            for r, rho in enumerate(RHOS):
                rows.append(dict(var=v, band=f"{lo // 1000}-{hi // 1000} km", rho=rho, n=int(ok.sum()),
                                 crps=float(crps[r][:, vi, b][ok].mean()), sd_ratio=float(sd[r][:, vi, b][ok].mean()) / rms,
                                 obs_rms=rms))
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lag", type=int, default=12)
    ap.add_argument("--pairs", type=int, default=400)
    ap.add_argument("--per-station", type=int, default=2)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--chi-chain", action="store_true", help="I6: chi follows the chain too (GlobalAtmosphere.chi_step, same rho); default chi shared")
    ap.add_argument("--chi-rho", type=float, default=None, help="I6 v2: chi chain correlation fixed at this value (slower chi persistence than eps); default = the eps rho")
    ap.add_argument("--save-diffs", action="store_true", help="I6 v2: also write OUT.npz with obs and member differences per rho (for tail scores post hoc)")
    ap.add_argument("--stop", type=int, default=None, help="score only the first STOP pairs (same draws as the full run); default all")
    a = ap.parse_args()
    dst = a.out or os.path.join(ROOT, "results", "H9", f"h9a_lag{a.lag}.csv")
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    from tempest.calibrate import spread
    from tempest.generator.sample import to_physical
    from tempest.ingest.igra_to_heights import load
    from tempest.output.global_atmosphere import GlobalAtmosphere, M_CAL
    from tempest.geo import holdout
    from tempest.scoring.score import physical_names
    ga = GlobalAtmosphere("models/global/bundle_v3")
    names = physical_names(); H = EG.heights(); nh = len(H)
    col = np.array([[names.index(f"{v}_{int(h)}") for h in H] for v in EG.VARS])   # (3, 44)
    P = find_pairs(a.lag, a.pairs, a.per_station, a.seed)
    holdout.check(lat=np.array([p[3] for p in P]), lon=np.array([p[4] for p in P]),
                  times=np.array([np.datetime64(p[5]) for p in P]), what="H9a pairs")
    print(f"{len(P)} pairs, lag {a.lag} h, from {len({p[0] for p in P})} stations", flush=True)
    m, rng = M_CAL, np.random.default_rng(a.seed + 1)
    crps = np.full((len(RHOS), len(P), 3, nh), np.nan)
    sd = np.full_like(crps, np.nan)
    obs = np.full((len(P), 3, nh), np.nan)
    Dall = np.full((len(RHOS), len(P), m, 3, nh), np.nan, np.float32) if a.save_diffs else None
    cache = {}
    for k, (f, i0, i1, lat, lon, t0) in enumerate(P):
        if k == a.stop:                                               # same rng stream, so pairs 0..stop-1 match the full run
            obs, crps, sd = obs[:k], crps[:, :k], sd[:, :k]
            break
        d = cache.get(f) or load(f)
        cache = {f: d}
        obs[k] = np.stack([d[v][i1, :nh] - d[v][i0, :nh] for v in EG.VARS])
        t1 = t0 + pd.Timedelta(hours=a.lag)
        c0, _ = ga.cond(lat, lon, t0, ga.drivers(t0, m, rng)[0])
        c1, _ = ga.cond(lat, lon, t1, ga.drivers(t1, m, rng)[0])
        e1 = rng.standard_normal((m, ga.noise_dim)).astype(np.float32)
        e = rng.standard_normal((m, ga.noise_dim)).astype(np.float32)           # common random numbers across rho
        x = (rng.chisquare(ga.nu, (m, ga.chi_dims)) if ga.nu else np.ones((m, 1))).astype(np.float32)
        y0 = spread.apply(ga.cal, to_physical(raw_eps(ga, c0, e1, x))[None])[0][:, col]
        for r, rho in enumerate(RHOS):
            e2 = (rho * e1 + np.sqrt(1 - rho * rho) * e).astype(np.float32)
            x2 = ga.chi_step(x, rho if a.chi_rho is None else a.chi_rho, ga.nu, np.random.default_rng([a.seed, k])) if a.chi_chain else x   # own stream: the eps draws stay those of the run without it
            y1 = spread.apply(ga.cal, to_physical(raw_eps(ga, c1, e2, x2))[None])[0][:, col]
            D = y1 - y0
            crps[r, k] = crps_ens(D, obs[k])
            sd[r, k] = D.std(0)
            if Dall is not None:
                Dall[r, k] = D
        if k % 50 == 0:
            print(f"{k}/{len(P)}", flush=True)
            if k:                                                     # partial table: a killed run keeps its pairs so far
                summary(obs[:k], crps[:, :k], sd[:, :k], H).to_csv(dst.replace(".csv", "_partial.csv"), index=False)
    df = summary(obs, crps, sd, H)
    df.to_csv(dst, index=False)
    if Dall is not None:
        np.savez(dst.replace(".csv", "_diffs.npz"), obs=obs, D=Dall[:, :len(obs)], rhos=np.array(RHOS), H=H)
    piv = df.pivot_table(index=["var", "band"], columns="rho", values="crps", sort=False)
    print((piv.div(piv[0.0], axis=0) - 1).mul(100).round(1).to_string())
    print("spread ratio (1 ideal):")
    print(df.pivot_table(index=["var", "band"], columns="rho", values="sd_ratio", sort=False).round(2).to_string())
    print("wrote", dst)


if __name__ == "__main__":
    assert np.allclose(crps_ens(np.array([[0.0], [2.0]]), np.array([1.0])), [0.5])   # |X-y| = 1, E|X-X'|/2 = 0.5
    main()
