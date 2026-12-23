"""V3 s1.40 (2026-12-18): member low-level lapse quantile map (BR17b recipe, rebuilt for the V3 bench; the BR17 source was not kept).
Per class (cold / warm half-year x night / day, hemisphere-aware) the member distribution of dT = T(200 m) - T(10 m) is mapped to the
sonde distribution, both fitted on the b5 set (2019-21, <= 2021). Applied to members: dT' = dT + w (Q_sonde(F_member(dT)) - dT); the
change goes to T(10 m) with a linear taper to 0 at 200 m (T at 200 m and above, u, v unchanged). Training-free, opt-in.
Usage (repo root): python scripts/global/v3_lapse_map.py BASE --w 0.7 [--keep-mean] [--split A] [--lat] [--out NAME]
  --lat (V3 s1.94a, opt-in): 12 classes = the 4 above x latitude band (|lat| < 23.5 / 23.5-55 / > 55); a band class with
  fewer than MIN_N fit cases uses its pooled (all-latitude) class table.
  fits on data/kit/rebuild/b5_BASE.npz + b5_truth.npz, writes data/kit/rebuild/<NAME or BASE_lqmW>.npz (dev case layout) and the
  table data/kit/v3/e0/lqm_<BASE>.npz; score with v3_bl_score.py / v3_e_score.py.   --test: self-check only."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
import pandas as pd

P = np.linspace(0.0, 1.0, 101)
MIN_N = 300


def classes(c, by_lat=False):
    """cases frame -> (n,) class 0..3 = 2 * cold + night; cold = Oct-Mar north / Apr-Sep south; night = local solar hour 18-06."""
    t = pd.to_datetime(c.time_utc)
    m = t.dt.month.to_numpy(); lat = c.lat.to_numpy(float)
    cold = np.where(lat >= 0, (m >= 10) | (m <= 3), (m >= 4) & (m <= 9))
    sh = (t.dt.hour.to_numpy() + t.dt.minute.to_numpy() / 60 + c.lon.to_numpy(float) / 15.0) % 24
    night = (sh >= 18) | (sh < 6)
    k = 2 * cold.astype(int) + night.astype(int)
    return k + 4 * np.digitize(np.abs(lat), [23.5, 55.0]) if by_lat else k


def fit(dm, dy, k):
    """member dT (n, M), sonde dT (n,), class (n,) -> {class: (qm, qs)} quantiles on P."""
    tab = {}
    for j in np.unique(k):
        if (k == j).sum() < MIN_N:   # thin class (any --lat band, tropics included) -> pooled class; plain classes 0-3 pool to themselves
            s = k % 4 == j % 4
            a, b = dm[s].ravel(), dy[s]
            a, b = a[np.isfinite(a)], b[np.isfinite(b)]
            tab[int(j)] = (np.quantile(a, P), np.quantile(b, P))
            continue
        a, b = dm[k == j].ravel(), dy[k == j]
        a, b = a[np.isfinite(a)], b[np.isfinite(b)]
        tab[int(j)] = (np.quantile(a, P), np.quantile(b, P))
    return tab


def apply(T, H, k, tab, w, off=None, split=0.0, ztop=1000.0):
    """T (n, M, L) members -> copy with the 10-200 m lapse mapped; off {class: mean 10 m shift} is subtracted (--keep-mean).
    split: share of the dT change taken by warming T(200 m) (taper to 0 at ztop) instead of cooling T(10 m); 0 = all at 10 m."""
    i10, i200 = int(np.flatnonzero(H == 10)[0]), int(np.flatnonzero(H == 200)[0])
    T = T.copy()
    d = T[..., i200] - T[..., i10]
    new = d.copy()
    for j, (qm, qs) in tab.items():
        s = k == j
        qm = qm + np.arange(len(qm)) * 1e-9          # strictly increasing knots for interp
        new[s] = d[s] + w * (np.interp(np.interp(d[s], qm, P), P, qs) - d[s])
    shift = np.where(np.isfinite(new), d - new, 0.0)  # added at 10 m, so T200 - T10 becomes new
    if off is not None:                              # shape only: the class mean of the 10 m shift (fit set) removed
        shift = shift - np.vectorize(off.get)(k)[:, None]
    taper = np.clip((H[i200] - H) / (H[i200] - H[i10]), 0.0, 1.0)
    if not split:
        return T + shift[..., None] * taper
    up = np.clip((ztop - H) / (ztop - H[i200]), 0.0, 1.0)  # 1 up to 200 m, 0 from ztop
    return T + shift[..., None] * (taper - split * up)


def table_matches(tf, tab):
    """saved lqm table == fitted {class: (qm, qs)} (tables before s1.94a have no cls: classes 0..3 in order)."""
    z = np.load(tf); cls = z["cls"] if "cls" in z.files else np.arange(len(z["qm"]))
    return sorted(int(j) for j in cls) == sorted(tab) and all(
        np.allclose(z["qm"][i], tab[int(j)][0]) and np.allclose(z["qs"][i], tab[int(j)][1]) for i, j in enumerate(cls))


def selftest():
    H = np.array([10.0, 50, 100, 150, 200, 300])
    rng = np.random.default_rng(0)
    T = 290 - 0.0065 * H + rng.normal(0, 1, (40, 5, 1)) * np.array([1, .8, .6, .4, 0, 0])
    k = np.repeat(np.arange(4), 10)
    d = T[..., 4] - T[..., 0]
    same = fit(d, d[:, 0], k)
    tab = {j: (qm, qm) for j, (qm, _) in same.items()}               # member quantiles = sonde quantiles -> identity
    assert np.allclose(apply(T, H, k, tab, 0.7), T, atol=1e-6)
    tab2 = {j: (qm, qm + 2.0) for j, (qm, _) in same.items()}        # sonde 2 K more stable -> dT +2w, above 200 m untouched
    T2 = apply(T, H, k, tab2, 0.5)
    assert np.allclose(T2[..., 4:], T[..., 4:]) and np.allclose((T2[..., 4] - T2[..., 0]) - d, 1.0, atol=1e-6)
    c = pd.DataFrame({"time_utc": ["2022-01-10 00:00", "2022-07-10 12:00", "2022-07-10 00:00"], "lat": [40.0, 40.0, -30.0], "lon": [0.0, 0.0, 150.0]})
    T3 = apply(T, H, k, tab2, 0.5, off={j: 0.0 for j in range(4)})
    assert np.allclose(T3, T2)                                       # zero offsets = plain map
    T4 = apply(T, H, k, tab2, 0.5, split=0.5, ztop=300.0)          # half the change at 200 m: same dT change, top untouched
    assert np.allclose((T4[..., 4] - T4[..., 0]) - d, 1.0, atol=1e-6) and np.allclose(T4[..., 5], T[..., 5])
    assert np.allclose(T4[..., 0] - T[..., 0], -0.5, atol=1e-6) and np.allclose(T4[..., 4] - T[..., 4], 0.5, atol=1e-6)
    assert classes(c).tolist() == [3, 0, 2]                         # N winter night; N summer noon; S winter, 10 h local = day
    assert classes(c, by_lat=True).tolist() == [7, 4, 6]               # all mid-latitude (band 1)
    kl = np.repeat([0, 4, 9], [400, 400, 10]); dl = rng.normal(0, 1, (810, 3))
    tl = fit(dl, dl[:, 0], kl)
    assert sorted(tl) == [0, 4, 9] and np.allclose(tl[9][1], np.quantile(dl[kl % 4 == 1, 0], P))   # thin class 9 -> pooled class 1
    kt = np.repeat([1, 5], [10, 400]); dt = rng.normal(0, 1, (410, 3))   # thin tropical class 1 must pool too (was skipped for j < 4)
    assert np.allclose(fit(dt, dt[:, 0], kt)[1][1], np.quantile(dt[:, 0], P))
    import tempfile                                                  # table_matches: equal table, changed class, missing class
    tt = {0: (np.arange(101.0), np.arange(101.0) + 1), 2: (np.zeros(101), np.ones(101))}
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "t.npz")
        np.savez(f, P=P, cls=np.array([0, 2]), qm=np.stack([tt[0][0], tt[2][0]]), qs=np.stack([tt[0][1], tt[2][1]]))
        assert table_matches(f, tt) and not table_matches(f, {0: tt[0]}) and not table_matches(f, {**tt, 2: (tt[2][0], tt[2][1] * 1.1)})
    print("v3_lapse_map selftest ok")


def main():
    selftest()
    if "--test" in sys.argv or len(sys.argv) < 2:
        return
    import rebuild_bench as RB, earthgram_global as EG
    base = sys.argv[1]
    w = float(sys.argv[sys.argv.index("--w") + 1]) if "--w" in sys.argv else 0.7
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else f"{base}_lqm{round(w * 100)}"
    split = float(sys.argv[sys.argv.index("--split") + 1]) if "--split" in sys.argv else 0.0
    if split and "--out" not in sys.argv:
        out += f"s{round(split * 100)}"
    H = EG.heights(); i10, i200 = int(np.flatnonzero(H == 10)[0]), int(np.flatnonzero(H == 200)[0])
    cb = pd.read_csv(os.path.join(RB.OUT, "b5_cases.csv"))
    assert cb.year.max() <= 2021
    zb = np.load(os.path.join(RB.OUT, f"b5_{base}.npz")); yb = np.load(os.path.join(RB.OUT, "b5_truth.npz"))
    assert list(zb["case"]) == cb.case.tolist() == list(yb["case"])
    lat = "--lat" in sys.argv
    if lat and "--out" not in sys.argv:
        out += "lat"
    kb = classes(cb, lat)
    tab = fit(zb["T"][..., i200] - zb["T"][..., i10], yb["T"][:, i200] - yb["T"][:, i10], kb)
    for j in sorted(tab):
        qm, qs = tab[j]; s = kb == j
        print(f"fit class {j} (cold {j % 4 // 2}, night {j % 2}, lat band {j // 4}) n {s.sum()}: member q10/50/90 {qm[10]:+.2f}/{qm[50]:+.2f}/{qm[90]:+.2f} K, "
              f"sonde {qs[10]:+.2f}/{qs[50]:+.2f}/{qs[90]:+.2f} K; inv share member {(qm > 0).mean():.2f} sonde {(qs > 0).mean():.2f}")
    off = None
    if "--keep-mean" in sys.argv:
        sb = apply(zb["T"].astype(float), H, kb, tab, w)[..., i10] - zb["T"][..., i10]
        off = {j: float(np.nanmean(sb[kb == j])) for j in tab}
        out += "km" if "--out" not in sys.argv else ""
        print("keep-mean offsets (fit set, K): " + ", ".join(f"{j} {v:+.3f}" for j, v in off.items()))
    tf = os.path.join(ROOT, "data", "kit", "v3", "e0", f"lqm_{base}{'_lat' if lat else ''}.npz")
    if not os.path.exists(tf):
        np.savez_compressed(tf, P=P, cls=np.array(sorted(tab)),
                            qm=np.stack([tab[j][0] for j in sorted(tab)]), qs=np.stack([tab[j][1] for j in sorted(tab)]))
    elif not table_matches(tf, tab):   # never overwritten: a refit (new b5 bench, fit change) would leave the runtime on the old table
        print(f"WARNING: {tf} differs from this fit; the bench file uses the new fit, the runtime (v3_post) the old table")
    c = pd.read_csv(RB.CASES)
    z = np.load(os.path.join(RB.OUT, base + ".npz")); assert list(z["case"]) == c.case.tolist()
    f = os.path.join(RB.OUT, out + ".npz")
    assert not os.path.exists(f), f"{f} exists (new tag needed)"
    T2 = apply(z["T"].astype(float), H, classes(c, lat), tab, w, off, split)
    np.savez_compressed(f, case=z["case"], u=z["u"], v=z["v"], T=T2.astype(z["T"].dtype))
    dev = c.year.isin([2022, 2023]).to_numpy()
    print(f"wrote {f}: w {w}; DEV member inv share {np.nanmean(z['T'][dev][..., i200] - z['T'][dev][..., i10] > 0):.3f} -> "
          f"{np.nanmean(T2[dev][..., i200] - T2[dev][..., i10] > 0):.3f}; mean 10 m T shift {np.nanmean(T2[dev][..., i10] - z['T'][dev][..., i10]):+.3f} K")


if __name__ == "__main__":
    main()
