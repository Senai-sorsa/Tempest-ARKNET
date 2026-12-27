"""dr.14: fit the part of the balloon - ERA5 departure that the row's own ERA5 profile explains, per 30-degree zone, and write (1) the table for the train.py key
depart_cond and (2) the residual bank that must be used with it as depart_bank. Same soundings as data/train/depart_bank.npz (checked row by row). Years <= 2021. CPU.
usage: python fit_depart_cond.py --out-table T.npz --out-bank B.npz [--patterns 20] [--ridge 0.01]"""
import argparse
import hashlib
import os

import numpy as np

from tempest.generator.train import _load_one, depart_key
from tempest.profiles.to_heights import HEIGHTS

NH, YMAX, CAP = len(HEIGHTS), 2021, 200_000


def cell_mean(x, key, n):
    c = np.maximum(np.bincount(key, minlength=n), 1)[:, None]
    return np.stack([np.bincount(key, x[:, j], n) for j in range(x.shape[1])], 1) / c


def fit(X, D, key, ridge):
    """X (n, p) profile patterns minus their cell mean, D (n, 132) departures: one ridge per zone, on the departure minus its cell mean -> W (6, p, 132)"""
    Y = D - cell_mean(D, key, 72)[key]
    W = np.zeros((6, X.shape[1], D.shape[1]))
    for z in range(6):
        q = key // 12 == z
        if q.sum() > 50 * X.shape[1]:
            S = X[q].T @ X[q] / q.sum()
            W[z] = np.linalg.solve(S + ridge * np.diag(np.diag(S)), X[q].T @ Y[q] / q.sum())
    return W


def fine_gain(d, key, f, z0, z1, half):
    """d (n, NH) departures of one wind part: cell mean + a + (f - 1) k (a - running mean of a over +-half m); k rises from 0 at z0 to 1 at z1. The cell mean is kept."""
    h = np.asarray(HEIGHTS, float)
    S = (np.abs(h[:, None] - h[None, :]) <= half).astype(float)
    S /= S.sum(1, keepdims=True)
    an = d - cell_mean(d, key, 72)[key]
    return d + (f - 1) * np.clip((h - z0) / (z1 - z0), 0, 1) * (an - an @ S.T)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", default="data/train/balloon_pairs.npz")
    ap.add_argument("--bank", default="data/train/depart_bank.npz")
    ap.add_argument("--out-table", required=True)
    ap.add_argument("--out-bank", required=True)
    ap.add_argument("--patterns", type=int, default=20)
    ap.add_argument("--ridge", type=float, default=0.01)
    ap.add_argument("--year-max", type=int, default=YMAX, help="last year of the fit; must be the one of --bank")
    ap.add_argument("--wind-from", type=float, nargs=2, metavar=("Z0", "Z1"), help="iss.51: u and v only, 0 below Z0 m, full from Z1 m, T never")
    ap.add_argument("--fine-gain", type=float, nargs=4, metavar=("F", "Z0", "Z1", "HALF"),
                    help="iss.51: in the written bank, factor F on the u, v detail finer than +-HALF m, 1 below Z0 m, full from Z1 m; use with depart_scale_zmax u, v = Z0")
    ap.add_argument("--tropics-first-year", type=int, help="dr.14 on a bank of v3_site_banks.py --banks-t (siteT10): redo its row choice (within 30 deg only this year "
                    "and later, sites with 20 or more soundings), check u and v only since its T was cleaned by site, keep its other arrays; needs --wind-from")
    a = ap.parse_args()
    if a.tropics_first_year and not a.wind_from:
        raise SystemExit("--tropics-first-year needs --wind-from: T of a site-cleaned bank must stay as it is")
    for f in (a.out_table, a.out_bank):
        if os.path.exists(f):
            raise SystemExit(f"{f} exists; give a new name")
    pr = _load_one(a.pairs)                                # memory maps: only the chosen rows are read into RAM
    year = np.asarray(pr["time"]).astype("datetime64[Y]").astype(int) + 1970
    cand = np.flatnonzero(year <= min(a.year_max, YMAX))                    # year mask first
    ok = np.zeros(len(cand), bool)
    for i in range(0, len(cand), 20000):                   # the rule of balloon_cov.bank
        r = cand[i:i + 20000]
        ok[i:i + 20000] = (np.isfinite(pr["obs"][r][:, :3] - pr["era"][r][:, :3]).sum(2) >= 36).all(1)
    idx = cand[ok]
    if len(idx) > CAP:
        idx = np.sort(np.random.default_rng(0).choice(idx, CAP, replace=False))
    nv = 3
    if a.tropics_first_year:
        from tempest.geo.global_store import STORE, points
        site, nv = np.asarray(pr["point"])[idx], 2
        k = (np.abs(points(STORE)["lat"][site]) >= 30) | (year[idx] >= a.tropics_first_year)
        k &= np.bincount(site[k], minlength=site.max() + 1)[site] >= 20
        idx = idx[k]
    with np.load(a.bank) as d:
        bank, lat, mon = d["depart"], d["lat"], d["month"]
        more = {k: d[k] for k in d.files if k not in ("depart", "lat", "month")} if a.tropics_first_year else {}
    m2 = np.asarray(pr["time"])[idx].astype("datetime64[M]").astype(int) % 12 + 1
    if len(idx) != len(bank) or not np.array_equal(m2, mon):
        raise SystemExit("the selection does not reproduce the bank (rows or months differ)")
    era = np.empty((len(idx), 3 * NH), np.float32)
    worst = 0.0
    for i in range(0, len(idx), 20000):
        r = idx[i:i + 20000]
        e = pr["era"][r][:, :3]
        dd = pr["obs"][r][:, :3] - e
        f = np.isfinite(dd[:, :nv])
        worst = max(worst, float(np.abs(dd[:, :nv][f] - bank[i:i + 20000, :nv][f]).max()))
        era[i:i + 20000] = e.reshape(len(r), -1)
    if worst > 1e-4:
        raise SystemExit(f"the selection does not reproduce the bank (departure differs by {worst})")
    good = np.isfinite(era).all(1)
    yr, key = year[idx], depart_key(lat, (mon.astype(float) - 1) * 30.44 + 15)
    print(f"{len(idx)} soundings, years {yr.min()}-{yr.max()}, same rows as the bank (max difference {worst:.1e}); {(~good).sum()} rows with gaps in ERA5 get no regression")
    D = bank[:, :3].reshape(len(bank), -1).astype(np.float64)
    mu, sd = era[good].mean(0, dtype=np.float64), era[good].std(0, dtype=np.float64)
    Z = np.where(good[:, None], (era - mu) / sd, 0.0)
    k_ = key[good]
    An = Z[good] - cell_mean(Z[good], k_, 72)[k_]
    val, vec = np.linalg.eigh(An.T @ An / len(An))
    P = vec[:, ::-1][:, :a.patterns].T
    print(f"{a.patterns} patterns hold {val[::-1][:a.patterns].sum() / val.sum():.3f} of the ERA5 anomaly variance")
    X = Z @ P.T

    def solve(q):
        cm = cell_mean(X[q], key[q], 72)
        W = fit(X[q] - cm[key[q]], D[q], key[q], a.ridge)
        h = np.asarray(HEIGHTS, float)
        t = 2 * NH + np.flatnonzero((h >= 15000) & (h <= 16000))
        W[np.ix_([2, 3], range(a.patterns), t)] = 0        # off for tropical T at 15-16 km (dr.14)
        if a.wind_from:
            ramp = np.clip((h - a.wind_from[0]) / (a.wind_from[1] - a.wind_from[0]), 0, 1)
            W *= np.concatenate([ramp, ramp, 0 * ramp])
        return cm, W
    early, late = good & (yr <= 2014), good & (yr > 2014)  # report on years not used in the fit
    cm, W = solve(early)
    pred = np.einsum("np,nph->nh", X[late] - cm[key[late]], W[key[late] // 12]) if late.sum() < 3000 else np.concatenate(
        [np.einsum("np,nph->nh", X[r] - cm[key[r]], W[key[r] // 12]) for r in np.array_split(np.flatnonzero(late), max(1, late.sum() // 3000))])
    ym = cell_mean(D[early], key[early], 72)[key[late]]
    e0, e1 = ((D[late] - ym) ** 2), ((D[late] - ym - pred) ** 2)
    zl = key[late] // 12
    for nm, zz in (("tropics", (2, 3)), ("30-60", (1, 4)), ("polar", (0, 5))):
        q = np.isin(zl, zz)
        print(f"{nm}: share of departure variance explained, fit <= 2014, years 2015-2021:", {v: {f"{h:.0f} m": round(float(1 - e1[q][:, i * NH + j].mean() / e0[q][:, i * NH + j].mean()), 3)
              for h in (1000, 5000, 10000, 15000, 18000) for j in [int(np.abs(np.asarray(HEIGHTS, float) - h).argmin())]} for i, v in enumerate("uvT")})
    cm, W = solve(good)
    res = D.copy()
    for r in np.array_split(np.flatnonzero(good), max(1, good.sum() // 5000)):
        res[r] -= np.einsum("np,nph->nh", X[r] - cm[key[r]], W[key[r] // 12])
    out = bank.copy()
    out[:, :3] = res.reshape(-1, 3, NH)
    if a.fine_gain:
        for i in (0, 1):
            out[:, i] = fine_gain(res[:, i * NH:(i + 1) * NH], key, *a.fine_gain)
        res = out[:, :3].reshape(-1, 3 * NH).astype(np.float64)
    np.savez(a.out_bank, depart=out, lat=lat, month=mon, **more)
    with open(a.out_bank, "rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    np.savez(a.out_table, mu=mu, sd=sd, P=P, cmean=cm, W=W, heights=np.asarray(HEIGHTS), year_max=int(yr.max()), bank_sha256=sha, ridge=a.ridge, n_rows=int(good.sum()))
    print("cell means kept to", np.abs(cell_mean(res, key, 72) - cell_mean(D, key, 72)).max(), "; wrote", os.path.basename(a.out_table), os.path.basename(a.out_bank))


if __name__ == "__main__":
    main()
