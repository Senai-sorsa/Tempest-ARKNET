"""I17 (MASTER_PLAN §4): do daily weather-pattern indices carry information the generator's 72 inputs lack?
The H3a analog ensemble (k nearest training rows, years <= 2021) is rerun with index dimensions appended to the
input space: NAO, PNA, AO, AAO (CPC daily) and MJO RMM1/RMM2 (BoM), each a 5-day mean ending on the case day.
Paired against the same analog without indices (same k, same rows), so only the indices differ.
Rule (set before the run): a variant passes if v CRPS 1-5 or 5-12 km is >= 1 % better with station-block CI < 0 on
DEV 2022-23; the idea closes if every variant fails. Index files are cut at <= 2023 on load (no 2024-26 values read).
Diagnostic only, nothing is fit on DEV.
    PYTHONPATH=. python scripts/global/i17_index_analog.py [--k 100]
"""
import argparse, os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG
import rebuild_bench as RB
from h3a_ceiling import knn, DATA

IDX = os.path.join(ROOT, "data", "raw", "indices_i17")
TELE = ["nao", "pna", "ao", "aao"]


def load_indices(last="2023-12-31"):
    """Daily table (date index) of the six indices, 5-day trailing mean, standardised on 1991-2020."""
    cols = {}
    for n in TELE:
        t = pd.read_csv(os.path.join(IDX, f"{n}_daily.csv"))
        cols[n] = pd.Series(t.iloc[:, 3].to_numpy(float), pd.to_datetime(t[["year", "month", "day"]]))
    r = pd.read_csv(os.path.join(IDX, "rmm.txt"), sep=r"\s+", skiprows=2, header=None, usecols=range(5))
    d = pd.to_datetime(dict(year=r[0], month=r[1], day=r[2]))
    for j, n in ((3, "rmm1"), (4, "rmm2")):
        x = r[j].to_numpy(float, copy=True); x[np.abs(x) > 100] = np.nan
        cols[n] = pd.Series(x, d)
    T = pd.DataFrame(cols).loc[:last]
    T = T.reindex(pd.date_range("1990-01-01", last)).interpolate(limit=5).rolling(5, min_periods=3).mean()
    ref = T.loc["1991":"2020"]
    return ((T - ref.mean()) / ref.std()).fillna(0.0)


def crps(X, y):
    # audit AUD-114: weights and normaliser from the finite count k (sort puts NaN last), NaN below 2 members
    M = X.shape[1]; Xs = np.sort(X, 1); k = np.isfinite(X).sum(1)
    w = 2 * np.arange(1, M + 1)[None, :, None] - k[:, None] - 1
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(k >= 2, np.nanmean(np.abs(X - y[:, None]), 1) - np.nansum(w * Xs, 1) / (k * (k - 1)), np.nan)


def selfcheck(T):
    assert T.index.max() <= pd.Timestamp("2023-12-31") and list(T.columns) == TELE + ["rmm1", "rmm2"]
    assert np.allclose(T.loc["1991":"2020"].mean(), 0, atol=1e-6) and T.notna().all().all()
    Zr = np.random.default_rng(0).normal(size=(500, 3)).astype(np.float32)
    assert (np.sort(knn(Zr[:4], Zr, 1)[:, 0]) == np.arange(4)).all()   # each row is its own nearest neighbour
    print("selfcheck ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=100)
    a = ap.parse_args()
    T = load_indices(); selfcheck(T)
    from tempest.output.global_atmosphere import GlobalAtmosphere
    from tempest.output import site_shift as ss
    from tempest.generator.sample import to_physical
    from tempest.scoring.score import physical_names
    ga = GlobalAtmosphere("models/global/bundle_v3"); f = ga.aoa
    d = np.load(DATA, mmap_mode="r")
    assert list(d["cond_names"]) == list(ga.names)
    keep = np.flatnonzero(d["year"][:] <= 2021)
    Zr = ((d["cond"][keep].astype(np.float64) - f["mu"]) / f["sd"] * f["w"]).astype(np.float32)
    scale = float(np.median(np.abs(Zr).std(0)[np.abs(Zr).std(0) > 0]))   # typical spread of one input dimension
    Ir = T.reindex(pd.to_datetime(d["row_time"][keep]).normalize()).to_numpy(np.float32)
    assert np.isfinite(Ir).all()
    c, y, _, _ = RB.load(); dev = c.year.isin([2022, 2023]).to_numpy(); rows = np.flatnonzero(dev)
    names = physical_names(); H = EG.heights(); col = {v: [names.index(f"{v}_{int(h)}") for h in H] for v in EG.VARS}
    Zq, z0s = [], []
    for i in rows:
        r = c.iloc[i]; t = pd.Timestamp(r.time_utc)
        drv, _ = ga.drivers(t, 1, np.random.default_rng(0)); cond, z0 = ga.cond(r.lat, r.lon, t, drv)
        Zq.append(((cond[0] - f["mu"]) / f["sd"] * f["w"]).astype(np.float32)); z0s.append(z0)
    Zq = np.array(Zq); Iq = T.reindex(pd.to_datetime(c.time_utc.iloc[rows]).dt.tz_localize(None).dt.normalize()).to_numpy(np.float32)
    print(f"DEV {len(rows)} cases; one-input scale {scale:.3f}", flush=True)
    sel = {"tele": [0, 1, 2, 3], "mjo": [4, 5], "all": list(range(6))}
    variants = {"base": None, "all x0.5": ("all", .5), "all x1": ("all", 1.), "all x2": ("all", 2.), "tele x1": ("tele", 1.), "mjo x1": ("mjo", 1.)}
    st = c.station.to_numpy()[rows]; res = {}
    for name, sp in variants.items():
        if sp is None:
            nb = knn(Zq, Zr, a.k)
        else:
            j = sel[sp[0]]; g = sp[1] * scale
            nb = knn(np.hstack([Zq, g * Iq[:, j]]), np.hstack([Zr, g * Ir[:, j]]), a.k)
        cr = {}
        for v in EG.VARS:
            X = np.empty((len(rows), a.k, len(H)), np.float32)
            for jj, i in enumerate(rows):
                x = to_physical(d["target"][np.sort(keep[nb[jj]])].astype(np.float32)); dz = float(c.elev.iloc[i]) - z0s[jj]
                if dz:
                    x = ss.apply(x.astype(np.float64), dz, ss.DEFAULT).astype(np.float32)
                X[jj] = x[:, col[v]]
            cr[v] = crps(X, y[v][rows])
        res[name] = cr; print(f"{name}: done", flush=True)
    rng = np.random.default_rng(0); us = np.unique(st); ix = [np.flatnonzero(st == s) for s in us]
    bands = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}
    for name in variants:
        if name == "base":
            continue
        out, ok = [], False
        for v in EG.VARS:
            for b, (lo, hi) in bands.items():
                m = (H >= lo) & (H < hi); A = np.nanmean(res[name][v][:, m], 1); B = np.nanmean(res["base"][v][:, m], 1)
                pt = 100 * (np.nanmean(A) / np.nanmean(B) - 1); bs = []
                for _ in range(1000):
                    jx = np.concatenate([ix[q] for q in rng.integers(0, len(us), len(us))]); bs.append(100 * (np.nanmean(A[jx]) / np.nanmean(B[jx]) - 1))
                l, h = np.percentile(bs, [2.5, 97.5])
                ok |= v == "v" and b in ("1-5", "5-12") and pt <= -1 and h < 0
                out.append(f"{v}{b} {pt:+.2f}[{l:+.2f},{h:+.2f}]")
        print(f"\n== {name}: {'PASS' if ok else 'FAIL'}\n  " + "\n  ".join("  ".join(out[i:i + 4]) for i in range(0, len(out), 4)))


if __name__ == "__main__":
    main()
