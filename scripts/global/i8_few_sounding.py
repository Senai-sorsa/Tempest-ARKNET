"""I8 (MASTER_PLAN §4.5, INNOVATIVE_IDEAS F8): few-sounding conjugate station adaptation, skill vs N.

A station with only N own soundings: its out-of-time residuals (b5 bench, 2019-21, balloon truth <= 2021) against the
ERA5-trained t46c_wind_half give, per variable x height, a mean offset and a spread factor. Both are shrunk toward 0 /
x1 with a pseudo-count kappa (conjugate Normal / scaled-variance shrinkage: weight N / (N + kappa)) and applied to that
station's DEV forecasts: x' = mean + w*d + (1 + w*(f - 1)) * (x - mean).
kappa per variable is fit on 2022, scored on 2023 (2024 never read). N = 10 / 30 / all (~36); 5 random subsets each.
Reference: E3-style balloon-climatology mixture (cap 0.5, weight per var x band fit on 2022) = the full-record use.
t46c never saw a balloon, so the 2019-21 residuals are representativeness, not overfit.
    python scripts/global/i8_few_sounding.py [--arm t46c_wind_half]
"""
import argparse, os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG
import rebuild_bench as RB

V, H = EG.VARS, EG.heights()
KAPPAS = [1, 3, 10, 30, 100, 1e9]


def stats(r, ens_var):
    """residuals (N, nh), ensemble variance (N, nh) -> mean offset d, spread factor f (sqrt of excess-variance ratio)."""
    d = np.nanmean(r, 0)
    f = np.sqrt(np.nanmean((r - d) ** 2, 0) / np.nanmean(ens_var, 0))
    return np.nan_to_num(d), np.nan_to_num(np.clip(f, 0.5, 2.0), nan=1.0)


def adapt(x, d, f, w):
    mu = x.mean(1, keepdims=True)
    return mu + w * d + (1 + w * (f - 1)) * (x - mu)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--arm", default="t46c_wind_half"); ap.add_argument("--mix", action="store_true"); ap.add_argument("--clim-n", default="", help="v4: E3 recipe with the station climatology cut to N random <= 2020 soundings (comma list); month window widens until >= 3 match"); ap.add_argument("--pool", type=int, default=0, help="v3: residual mixture pooled with the K nearest other stations (all their residuals); own share n/(n+kappa)"); a = ap.parse_args(argv)
    c, y, _, cl = RB.load()
    keep = c.year.isin([2022, 2023]).to_numpy()          # 2024 never scored
    m = RB.load_model(a.arm, c)
    cb = pd.read_csv(os.path.join(RB.OUT, "b5_cases.csv"))
    zb, tb = np.load(os.path.join(RB.OUT, f"b5_{a.arm}.npz")), np.load(os.path.join(RB.OUT, "b5_truth.npz"))
    assert list(zb["case"]) == cb.case.tolist() == list(tb["case"]) and cb.year.max() <= 2021
    res = {v: tb[v].astype(float) - zb[v].astype(float).mean(1) for v in V}
    evar = {v: zb[v].astype(float).var(1, ddof=1) for v in V}
    st, fit, sel = c.station.to_numpy(), (c.year == 2022).to_numpy(), (c.year == 2023).to_numpy()
    band = {b: (H >= lo) & (H < hi) for b, lo, hi in EG.BANDS}
    crps = lambda x, rows, v: EG.crps(x[rows], y[v][rows])                 # (rows, nh)
    base = {v: crps(m[v], keep, v) for v in V}

    def table(name, out):
        cells = []
        for v in V:
            s = crps(out[v], keep, v); b0 = base[v]
            sl = sel[keep]
            cells.append(" ".join(f"{100 * (np.nanmean(s[sl][:, j]) / np.nanmean(b0[sl][:, j]) - 1):+5.1f}" for j in band.values()))
        print(f"{name:22s} " + " | ".join(cells), flush=True)

    print(f"I8 few-sounding adaptation on {a.arm}; % CRPS vs none on 2023 (fit 2022); cols per var: " + " ".join(b for b, *_ in EG.BANDS))
    print(f"{'':22s} " + " | ".join(f"{v:^{6 * len(band) - 1}s}" for v in V))
    for N in (10, 30, 0):
        runs = []
        for seed in range(5 if N else 1):
            rng = np.random.default_rng(seed)
            D = {v: np.zeros((len(c), len(H))) for v in V}; F = {v: np.ones((len(c), len(H))) for v in V}; n = np.zeros(len(c))
            for s in np.unique(st):
                ib = np.flatnonzero(cb.station.to_numpy() == s)
                if N:
                    ib = rng.choice(ib, min(N, len(ib)), replace=False)
                rows = st == s
                n[rows] = len(ib)
                for v in V:
                    D[v][rows], F[v][rows] = stats(res[v][ib], evar[v][ib])
            out = {}
            for v in V:                                    # kappa per variable, fit on 2022
                k = min(KAPPAS, key=lambda k: np.nanmean(crps(adapt(m[v], D[v][:, None], F[v][:, None], (n / (n + k))[:, None, None]), fit, v)))
                out[v] = adapt(m[v], D[v][:, None], F[v][:, None], (n / (n + k))[:, None, None])
                if seed == 0:
                    print(f"  N={N or 'all'} {v}: kappa {k:g}", flush=True)
            runs.append(out)
        cells = []
        for v in V:
            sl = sel[keep]
            per = [crps(r[v], keep, v)[sl] for r in runs]
            b0 = base[v][sl]
            cells.append(" ".join(f"{100 * (np.mean([np.nanmean(p[:, j]) for p in per]) / np.nanmean(b0[:, j]) - 1):+5.1f}" for j in band.values()))
        print(f"{'N=' + str(N or 'all') + ' (' + str(len(runs)) + ' subsets)':22s} " + " | ".join(cells), flush=True)
    ok = np.isfinite(cl["u"]).any((1, 2)); M = m["u"].shape[1]
    e3 = {v: m[v].copy() for v in V}
    for v in V:
        for j in band.values():
            def mix(w, rows):
                k = int(round(w * M)); return np.concatenate([m[v][rows][:, :M - k], cl[v][rows][:, :k]], 1)
            w = min(np.arange(0, 0.51, 0.1), key=lambda w: np.nanmean(EG.crps(mix(w, fit & ok)[..., j], y[v][fit & ok][:, j])))
            e3[v][np.ix_(ok, np.arange(M), np.flatnonzero(j))] = mix(w, ok)[..., j]
    table("E3 mix_cap05 (full)", e3)
    if a.clim_n:   # v4: how many own raw soundings does the E3 climatology mixture need? (no model runs needed: raw profiles)
        good_st = {}
        for s in np.unique(st):
            t, *_, p = EG.load_station(os.path.join(EG.ROOT, "data", "igra_heights", s + ".npz"))
            k = np.flatnonzero((t.year <= 2020) & (EG.good(p) if os.environ.get("I8_GOOD", "1") == "1" else True))
            good_st[s] = (t[k], {v: p[v][k] for v in V})
        tc_all = pd.DatetimeIndex(c.time_utc)
        for N in [int(x) for x in a.clim_n.split(",")]:
            runs = []
            for seed in range(3):
                rng = np.random.default_rng(seed)
                R = {v: np.full((len(c), M, len(H)), np.nan) for v in V}
                for s in np.unique(st):
                    t, p = good_st[s]
                    sub = rng.choice(len(t), min(N, len(t)), replace=False)
                    ts, ps = t[sub], {v: p[v][sub] for v in V}
                    for i in np.flatnonzero(st == s):
                        tc = tc_all[i]
                        dh = np.abs(((ts.hour - tc.hour) + 12) % 24 - 12)
                        dm = np.abs(((ts.month - tc.month) + 6) % 12 - 6)
                        for win in (0, 1, 2, 3, 6):
                            idx = np.flatnonzero((dm <= win) & (dh <= 2))
                            if len(idx) >= 3:
                                break
                        if len(idx) == 0:
                            continue
                        pick = rng.choice(idx, M)
                        for v in V:
                            R[v][i] = ps[v][pick]
                ok = np.isfinite(R["u"]).any((1, 2))
                out = {v: m[v].copy() for v in V}
                for v in V:
                    for j in band.values():
                        def mixr(w, rows):
                            k = int(round(w * M)); return np.concatenate([m[v][rows][:, :M - k], R[v][rows][:, :k]], 1)
                        w = min(np.arange(0, 0.51, 0.1), key=lambda w: np.nanmean(EG.crps(mixr(w, fit & ok)[..., j], y[v][fit & ok][:, j])))
                        out[v][np.ix_(ok, np.arange(M), np.flatnonzero(j))] = mixr(w, ok)[..., j]
                runs.append(out)
            cells = []
            for v in V:
                sl = sel[keep]
                per = [crps(r[v], keep, v)[sl] for r in runs]
                b0 = base[v][sl]
                cells.append(" ".join(f"{100 * (np.mean([np.nanmean(p[:, j]) for p in per]) / np.nanmean(b0[:, j]) - 1):+5.1f}" for j in band.values()))
            print(f"{'clim N=' + str(N):22s} " + " | ".join(cells), flush=True)
    if a.pool:   # v3: a new site borrows its neighbours' residual records (the regional representativeness error)
        cs = cb.groupby("station")[["lat", "lon"]].first()
        la, lo = np.radians(cs.lat.to_numpy()), np.radians(cs.lon.to_numpy())
        dist = np.arccos(np.clip(np.sin(la)[:, None] * np.sin(la) + np.cos(la)[:, None] * np.cos(la) * np.cos(lo[:, None] - lo), -1, 1)) * 6371
        nbr = {s: cs.index[np.argsort(dist[i])[1:a.pool + 1]].tolist() for i, s in enumerate(cs.index)}
        print(f"pool: median distance to the {a.pool} nearest stations {np.median(np.sort(dist, 1)[:, 1:a.pool + 1]):.0f} km", flush=True)
        cst = cb.station.to_numpy()
        for N in (0, 10, 30):
            for kap in (3, 10, 30, 100):
                runs = []
                for seed in range(5 if N else 1):
                    rng = np.random.default_rng(seed)
                    R = {v: np.full((len(c), M, len(H)), np.nan) for v in V}
                    for s in np.unique(st):
                        own = np.flatnonzero(cst == s)
                        own = rng.choice(own, min(N, len(own)), replace=False) if N else own[:0]
                        nb = np.flatnonzero(np.isin(cst, nbr.get(s, [])))
                        rows = np.flatnonzero(st == s)
                        po = len(own) / (len(own) + kap)
                        pick = np.where(rng.random((len(rows), M)) < po, rng.choice(own, (len(rows), M)) if len(own) else 0, rng.choice(nb, (len(rows), M)))
                        for v in V:
                            R[v][rows] = m[v][rows].mean(1, keepdims=True) + res[v][pick]
                    out = {v: m[v].copy() for v in V}
                    for v in V:
                        for j in band.values():
                            def mixr(w, rows):
                                k = int(round(w * M)); return np.concatenate([m[v][rows][:, :M - k], R[v][rows][:, :k]], 1)
                            w = min(np.arange(0, 0.51, 0.1), key=lambda w: np.nanmean(EG.crps(mixr(w, fit)[..., j], y[v][fit][:, j])))
                            out[v][:, :, j] = mixr(w, np.ones(len(c), bool))[..., j]
                    runs.append(out)
                cells = []
                for v in V:
                    sl = sel[keep]
                    per = [crps(r[v], keep, v)[sl] for r in runs]
                    b0 = base[v][sl]
                    cells.append(" ".join(f"{100 * (np.mean([np.nanmean(p[:, j]) for p in per]) / np.nanmean(b0[:, j]) - 1):+5.1f}" for j in band.values()))
                print(f"{'pool N=' + str(N) + ' k=' + str(kap):22s} " + " | ".join(cells), flush=True)
                if N == 0:
                    break                                   # kappa is irrelevant with no own soundings
    if a.mix:   # salvage: N-sounding residual mixture, members k..M replaced by ens mean + own past residuals (shape, not just bias/scale)
        for N in (10, 30, 0):
            runs = []
            for seed in range(5 if N else 1):
                rng = np.random.default_rng(seed)
                R = {v: np.full((len(c), M, len(H)), np.nan) for v in V}
                for s in np.unique(st):
                    ib = np.flatnonzero(cb.station.to_numpy() == s)
                    if N:
                        ib = rng.choice(ib, min(N, len(ib)), replace=False)
                    rows = np.flatnonzero(st == s)
                    pick = rng.choice(ib, (len(rows), M))
                    for v in V:
                        R[v][rows] = m[v][rows].mean(1, keepdims=True) + res[v][pick]
                out = {v: m[v].copy() for v in V}
                for v in V:
                    for j in band.values():
                        def mixr(w, rows):
                            k = int(round(w * M)); return np.concatenate([m[v][rows][:, :M - k], R[v][rows][:, :k]], 1)
                        w = min(np.arange(0, 0.51, 0.1), key=lambda w: np.nanmean(EG.crps(mixr(w, fit)[..., j], y[v][fit][:, j])))
                        out[v][:, :, j] = mixr(w, np.ones(len(c), bool))[..., j]
                runs.append(out)
            cells = []
            for v in V:
                sl = sel[keep]
                per = [crps(r[v], keep, v)[sl] for r in runs]
                b0 = base[v][sl]
                cells.append(" ".join(f"{100 * (np.mean([np.nanmean(p[:, j]) for p in per]) / np.nanmean(b0[:, j]) - 1):+5.1f}" for j in band.values()))
            print(f"{'mix N=' + str(N or 'all'):22s} " + " | ".join(cells), flush=True)


if __name__ == "__main__":
    a_ = np.zeros((3, 4)); d, f = stats(a_ + 1, np.ones((3, 4))); assert np.allclose(d, 1) and np.allclose(f, 0.5)   # zero residual spread -> f clipped at 0.5
    x = np.random.default_rng(0).normal(size=(2, 5, 4)); assert np.allclose(adapt(x, 1.0, 2.0, 0.0), x)
    main()
