"""V3 s1.94e (2026-12-19, Gemini 48h plan 2.8): SimSchaake empirical-copula reordering of bench members.
Per level and variable the member values are kept (marginals untouched); only which member gets which value changes, so that the
members' vertical and cross-variable rank structure copies M historical sonde profiles. Templates = b5 sonde profiles (2019-21,
<= 2021 only; NaN levels filled along height for ranking), chosen per case as the M nearest by standardised ensemble-mean profile
(u, v, T; the member mean of the b5 bench of the same model gives the template's state).
  zone full  : every level reordered; template j -> member j (cross-variable coupling from the template).
  zone low   : levels <= 3 km; zone high: 10-18 km. Outside the zone members keep their order; templates are paired to members by
               rank at the anchor level next to the zone (per variable), so the profile stays continuous across the zone edge.
Usage (repo root): python scripts/global/v3_simschaake.py BASE [--zone full|low|high] [--k 100] [--out NAME] [--featbase B5BASE] [--vars u,v]
  --vars (opt-in, review 2026-12-20): reorder only these variables (default u,v,T); the others keep their member order.
  --complete-zone (opt-in, review 2026-12-21): templates must have raw (unfilled) values at every zone level of the reordered vars
               (fill_h gives burst-truncated sondes a constant top whose ranks copy the burst level); out name gets _cz.
  writes data/kit/rebuild/<NAME or BASE_ss{zone}>.npz (dev case layout). Never overwrites.   --test: self-check only."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np

KIT = os.path.join(ROOT, "data", "kit", "rebuild")
VARS = ("u", "v", "T")
ZONES = {"full": (0.0, 18000.0, None), "low": (0.0, 3000.0, 3500.0), "high": (10000.0, 18000.0, 9500.0)}


def fill_h(y, H):
    """(n, L) with NaNs -> filled by linear interpolation along height (nearest at the ends); all-NaN rows stay NaN."""
    y = y.copy()
    for i in np.flatnonzero(np.isnan(y).any(1)):
        ok = np.isfinite(y[i])
        if ok.sum() >= 2:
            y[i] = np.interp(H, H[ok], y[i, ok])
    return y


def ranks(a, axis):
    return np.argsort(np.argsort(a, axis=axis, kind="stable"), axis=axis, kind="stable")


def shuffle(x, t, lev, anchor=None):
    """members x (M, L), templates t (M, L) -> x reordered at levels lev: the member that holds rank r at level l gets the value of
    rank rank_t(j, l) where j is the template paired with it. Pairing: j -> member j (anchor None) or by rank at the anchor level."""
    M = x.shape[0]; out = x.copy()
    if anchor is None:
        pair = np.arange(M)                                    # template j -> member j
    else:
        pair = np.empty(M, int); pair[np.argsort(t[:, anchor], kind="stable")] = np.argsort(x[:, anchor], kind="stable")
    rt = ranks(t[:, lev], 0)                                   # template ranks (M, len(lev))
    xs = np.sort(x[:, lev], 0)                                 # member values in order
    out[pair[:, None], lev[None, :]] = np.take_along_axis(xs, rt, 0)
    return out


def zone_complete(y, rv, lev):
    """truth {v: (n, L)} -> (n,) bool: raw values at every zone level for every reordered variable (--complete-zone)."""
    return np.all([np.isfinite(np.asarray(y[v], float)[:, lev]).all(1) for v in rv], 0)


def neighbours(fq, fb, k):
    """query features (nq, F), bank (nb, F) -> (nq, k) indices of the k nearest (Euclidean)."""
    d = (fq ** 2).sum(1)[:, None] + (fb ** 2).sum(1)[None, :] - 2 * fq @ fb.T
    return np.argsort(d, 1)[:, :k]


def selftest():
    rng = np.random.default_rng(0)
    M, L = 20, 6
    x = rng.normal(0, 1, (M, L)); lev = np.arange(L)
    y = shuffle(x, x, lev)                                     # templates = members -> unchanged
    assert np.allclose(y, x)
    t = rng.normal(0, 1, (M, L)); y = shuffle(x, t, lev)
    assert np.allclose(np.sort(y, 0), np.sort(x, 0))           # marginals kept exactly
    assert (ranks(y, 0) == ranks(t, 0)).all()                  # rank structure = template
    lz = np.arange(3, 6); y2 = shuffle(x, t, lz, anchor=2)
    assert np.allclose(y2[:, :3], x[:, :3]) and np.allclose(np.sort(y2, 0), np.sort(x, 0))
    pair_ok = ranks(y2[:, lz], 0)                              # member with anchor rank r carries the template with anchor rank r
    tr = ranks(t[:, [2]], 0)[:, 0]; xr = ranks(x[:, [2]], 0)[:, 0]
    for j in range(M):
        assert (pair_ok[np.flatnonzero(xr == tr[j])[0]] == ranks(t[:, lz], 0)[j]).all()
    H = np.array([0., 1, 2, 3]); f = fill_h(np.array([[1., np.nan, 3, np.nan]]), H); assert np.allclose(f, [[1, 2, 3, 3]])
    assert neighbours(np.array([[0., 0]]), np.array([[5., 5], [0.1, 0], [1, 1]]), 2).tolist() == [[1, 2]]
    yz = {"u": np.array([[1.0, 2, 3], [1, np.nan, 3]]), "v": np.array([[1.0, 2, np.nan], [1, 2, 3]]), "T": np.full((2, 3), np.nan)}
    assert zone_complete(yz, ("u",), np.array([0, 2])).tolist() == [True, True] and zone_complete(yz, ("u", "v"), np.array([1, 2])).tolist() == [False, False]
    assert zone_complete(yz, ("v",), np.array([0, 1])).tolist() == [True, True]   # T all-NaN ignored unless reordered
    print("v3_simschaake selftest ok")


def main():
    selftest()
    if "--test" in sys.argv or len(sys.argv) < 2:
        return
    import pandas as pd, rebuild_bench as RB, earthgram_global as EG
    base = sys.argv[1]
    arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    zone = arg("--zone", "full"); k = int(arg("--k", "100")); fb = arg("--featbase", base)  # b5 bench for the analog features
    rv = tuple(arg("--vars", "u,v,T").split(",")); assert set(rv) <= set(VARS) and rv, rv
    cz = "--complete-zone" in sys.argv
    out = arg("--out", f"{base}_ss{zone}" + ("" if k == 100 else f"k{k}") + ("" if set(rv) == set(VARS) else "_" + "".join(rv)) + ("_cz" if cz else ""))
    f = os.path.join(KIT, out + ".npz"); assert not os.path.exists(f), f"{f} exists (new tag needed)"
    H = EG.heights(); lo, hi, za = ZONES[zone]
    lev = np.flatnonzero((H >= lo) & (H <= hi)); anchor = None if za is None else int(np.flatnonzero(H == za)[0])
    cb = pd.read_csv(os.path.join(RB.OUT, "b5_cases.csv")); assert cb.year.max() <= 2021
    yb = np.load(os.path.join(KIT, "b5_truth.npz")); zb = np.load(os.path.join(KIT, f"b5_{fb}.npz"))
    assert list(yb["case"]) == list(zb["case"]) == cb.case.tolist()
    T = {v: fill_h(yb[v].astype(float), H) for v in VARS}
    okb = np.all([np.isfinite(T[v]).all(1) for v in VARS], 0)
    if cz:
        okb &= zone_complete(yb, rv, lev)
    mb = np.concatenate([np.nanmean(zb[v], 1) for v in VARS], 1)            # b5 state = member mean of the same model
    mu, sd = mb.mean(0), mb.std(0) + 1e-6
    c = pd.read_csv(RB.CASES); z = np.load(os.path.join(KIT, base + ".npz")); assert list(z["case"]) == c.case.tolist()
    M = z["u"].shape[1]; assert k == M, "k must equal the member count (one template per member)"
    mq = np.concatenate([np.nanmean(z[v], 1) for v in VARS], 1)
    bank = np.flatnonzero(okb)
    nb = bank[neighbours((mq - mu) / sd, (mb[bank] - mu) / sd, k)]           # (n, k) template cases
    res = {v: z[v].astype(float).copy() for v in VARS}
    for i in range(len(c)):
        for v in rv:
            x = res[v][i]
            if np.isfinite(x[:, lev]).all():
                res[v][i] = shuffle(x, T[v][nb[i]], lev, anchor)
    np.savez_compressed(f, case=z["case"], **{v: res[v].astype(z[v].dtype) for v in VARS})
    dev = c.year.isin([2022, 2023]).to_numpy()
    i10, i200 = int(np.flatnonzero(H == 10)[0]), int(np.flatnonzero(H == 200)[0])
    print(f"wrote {f}: zone {zone} ({len(lev)} levels, anchor {za}), k {k}, bank {len(bank)} b5 profiles; DEV member inv share "
          f"{np.nanmean(z['T'][dev][..., i200] - z['T'][dev][..., i10] > 0):.3f} -> {np.nanmean(res['T'][dev][..., i200] - res['T'][dev][..., i10] > 0):.3f}")


if __name__ == "__main__":
    main()
