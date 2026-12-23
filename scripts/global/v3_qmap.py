"""V3 s1.90e (2026-12-19): post-hoc member quantile map for 12-18 km T (cold point) and 5-12 km wind speed (jet maximum).
Per height level and latitude band (|lat| < 25, 25-55, >= 55) the member distribution is mapped to the sonde distribution, both
fitted on the b5 set (2019-21, <= 2021), like s1.40 v3_lapse_map. Applied to members: x' = x + w (Q_sonde(F_member(x)) - x);
T is mapped directly, wind as speed with u, v scaled by speed' / speed (direction kept). Training-free, opt-in.
Usage (repo root): python scripts/global/v3_qmap.py BASE [--w 0.5] [--what T|W|TW] [--out NAME]
  fits on data/kit/rebuild/b5_BASE.npz + b5_truth.npz, writes data/kit/rebuild/<NAME or BASE_qm{what}{W}>.npz (dev case layout);
  score with v3_e_score.py.   --test: self-check only."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np

P = np.linspace(0.0, 1.0, 101)
T_BAND, W_BAND = (12000.0, 18000.0), (5000.0, 12000.0)


def bands(lat):
    a = np.abs(np.asarray(lat, float))
    return np.where(a < 25, 0, np.where(a < 55, 1, 2))


def fit(xm, xy, k, lev):
    """member (n, M, L), sonde (n, L), band (n,), level indices -> {(band, level): (qm, qs)}."""
    tab = {}
    for j in range(3):
        for l in lev:
            a, b = xm[k == j][..., l].ravel(), xy[k == j][:, l]
            a, b = a[np.isfinite(a)], b[np.isfinite(b)]
            if len(b) >= 30:
                tab[(j, l)] = (np.quantile(a, P), np.quantile(b, P))
    return tab


def qmap(x, tab, k, w):
    """x (n, M, L) -> copy mapped where tab has (band, level); other cells unchanged."""
    x = x.copy()
    for (j, l), (qm, qs) in tab.items():
        s = k == j
        qm = qm + np.arange(len(qm)) * 1e-9          # strictly increasing knots for interp
        v = x[s, :, l]
        x[s, :, l] = np.where(np.isfinite(v), v + w * (np.interp(np.interp(v, qm, P), P, qs) - v), v)
    return x


def wind(u, v, tab, k, w):
    s = np.hypot(u, v); s2 = qmap(s, tab, k, w)
    r = np.where(s > 1e-6, np.clip(s2, 0, None) / np.where(s > 1e-6, s, 1.0), 1.0)
    return u * r, v * r


def selftest():
    rng = np.random.default_rng(0)
    n, M, L = 90, 6, 4
    k = np.repeat(np.arange(3), 30)
    x = rng.normal(220, 3, (n, M, L)); y = x[:, 0, :]
    same = fit(x, x.reshape(n * M, L)[:n], k, [1, 2])
    tab = {key: (qm, qm) for key, (qm, _) in same.items()}         # identity map
    assert np.allclose(qmap(x, tab, k, 1.0), x, atol=1e-6)
    tab2 = {key: (qm, qm - 1.0) for key, (qm, _) in same.items()}  # sonde 1 K colder -> -w at mapped levels only
    x2 = qmap(x, tab2, k, 0.5)
    assert np.allclose(x2[..., 1:3] - x[..., 1:3], -0.5, atol=1e-6) and np.allclose(x2[..., [0, 3]], x[..., [0, 3]])
    u, v = rng.normal(10, 3, (n, M, L)), rng.normal(0, 3, (n, M, L)); s = np.hypot(u, v)
    ts = {key: (qm, qm * 1.1) for key, (qm, _) in fit(s, s[:, 0, :], k, [1, 2]).items()}
    u2, v2 = wind(u, v, ts, k, 1.0)
    assert np.allclose(np.arctan2(v2, u2), np.arctan2(v, u)) and np.allclose(u2[..., 0], u[..., 0])
    assert abs(np.nanmean(np.hypot(u2, v2)[..., 1]) / np.nanmean(s[..., 1]) - 1.1) < 0.02
    assert bands([0, -30, 60, 24.9, -55]).tolist() == [0, 1, 2, 0, 2]
    print("v3_qmap selftest ok")


def main():
    selftest()
    if "--test" in sys.argv or len(sys.argv) < 2:
        return
    import pandas as pd
    import rebuild_bench as RB, earthgram_global as EG
    base = sys.argv[1]
    w = float(sys.argv[sys.argv.index("--w") + 1]) if "--w" in sys.argv else 0.5
    what = sys.argv[sys.argv.index("--what") + 1] if "--what" in sys.argv else "TW"
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else f"{base}_qm{what}{round(w * 100)}"
    H = EG.heights()
    lt = np.flatnonzero((H >= T_BAND[0]) & (H <= T_BAND[1])); lw = np.flatnonzero((H >= W_BAND[0]) & (H <= W_BAND[1]))
    cb = pd.read_csv(os.path.join(RB.OUT, "b5_cases.csv"))
    assert cb.year.max() <= 2021
    zb = np.load(os.path.join(RB.OUT, f"b5_{base}.npz")); yb = np.load(os.path.join(RB.OUT, "b5_truth.npz"))
    assert list(zb["case"]) == cb.case.tolist() == list(yb["case"])
    kb = bands(cb.lat)
    c = pd.read_csv(RB.CASES)
    z = np.load(os.path.join(RB.OUT, base + ".npz")); assert list(z["case"]) == c.case.tolist()
    f = os.path.join(RB.OUT, out + ".npz")
    assert not os.path.exists(f), f"{f} exists (new tag needed)"
    k = bands(c.lat); u, v, T = z["u"].astype(float), z["v"].astype(float), z["T"].astype(float)
    dev = c.year.isin([2022, 2023]).to_numpy()
    if "T" in what:
        tt = fit(zb["T"].astype(float), yb["T"].astype(float), kb, lt)
        T2 = qmap(T, tt, k, w)
        print(f"T map {len(tt)} cells; DEV mean shift 12-18 km {np.nanmean(T2[dev][..., lt] - T[dev][..., lt]):+.3f} K; "
              f"min-T (cold point) member mean {np.nanmean(np.nanmin(T[dev][..., lt], -1)):.2f} -> {np.nanmean(np.nanmin(T2[dev][..., lt], -1)):.2f} K")
        T = T2
    if "W" in what:
        tw = fit(np.hypot(zb["u"], zb["v"]).astype(float), np.hypot(yb["u"], yb["v"]).astype(float), kb, lw)
        s0 = np.hypot(u, v); u, v = wind(u, v, tw, k, w)
        print(f"wind map {len(tw)} cells; DEV 5-12 km max-speed member mean {np.nanmean(np.nanmax(s0[dev][..., lw], -1)):.2f} -> "
              f"{np.nanmean(np.nanmax(np.hypot(u, v)[dev][..., lw], -1)):.2f} m/s")
    np.savez_compressed(f, case=z["case"], u=u.astype(z["u"].dtype), v=v.astype(z["v"].dtype), T=T.astype(z["T"].dtype))
    print(f"wrote {f}: w {w}, what {what}")


if __name__ == "__main__":
    main()
