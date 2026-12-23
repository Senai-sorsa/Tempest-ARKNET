"""GX21: sub-grid wind below the 44-level grid, checked against GRUAN RS41 1 s flights (smoothed wind, ~20 s = ~100 m resolution).
Grid-only = truth sampled at the 44 HEIGHTS and linearly re-interpolated (the ideal resolved profile, isolates the sub-grid part).
G = grid-only + delta, delta = w - lininterp_nodes(w) (zero at every node, so grid values are untouched), w = 1-D fBm-like spectral
draw, slope beta (structure function ~ dz^beta, 100-500 m) and amplitude fitted per band on 2017-21. P = G with a patchy per-segment
lognormal amplitude exp(s xi - s^2) (E m^2 = 1), s fitted per band on 2017-21 to the increment kurtosis.
Rule (set before the run): candidate PASS if, in 2022 and in 2023 separately, the wind-increment sd ratio (u, v pooled) is in
[0.9, 1.1] in all 9 cells (bands 0-2 / 2-10 / 10-18 km x scales 200 / 300 / 500 m) and the mean |excess-kurtosis error| over the
9 cells is smaller than grid-only's. 50 / 100 m reported only (below the smoothing scale). Holdout WMO ids skipped.
v2 (opt-in 3rd arg smooth): arm Ps = P with draws smoothed over 110 m like the GRUAN wind, own fit. Rule v2 (set before the run): Ps passes
the rule above in both years and its mean |kurt error| over all 15 cells (50 / 100 m included) is below P's in both years.
usage: gx21_subgrid.py [fit per site-year=25] [judge per site-year=40] [smooth]"""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
import numpy as np
from tempest.profiles.to_heights import HEIGHTS
from tempest.ingest.gruan_to_heights import read_flight, latest_versions, parse_name

H = np.asarray(HEIGHTS, float); FINE = np.arange(10.0, 18000.1, 10.0); NF = len(FINE)
BANDS = [(0, 2000), (2000, 10000), (10000, 18000)]; SCALES = [50, 100, 200, 300, 500]; GATE = [200, 300, 500]
SEG = np.clip(np.searchsorted(H, FINE, side="right") - 1, 0, len(H) - 2)        # segment index of each fine point
BAND_OF_SEG = np.array([next(i for i, (a, b) in enumerate(BANDS) if a <= 0.5 * (H[s] + H[s + 1]) < b) for s in range(len(H) - 1)])
NODE_IDX = np.searchsorted(FINE, H)   # H values all lie on the 10 m grid


def node_interp(x):
    """x (..., NF) on FINE -> linear interpolation through its values at the grid nodes (NaN where a node is NaN)."""
    xn = x[..., NODE_IDX]; s = SEG; t = (FINE - H[s]) / (H[s + 1] - H[s])
    return xn[..., s] * (1 - t) + xn[..., s + 1] * t


def flight(path):
    r = read_flight(path); z, u, v = r["z"], r["u"], r["v"]
    ok = np.isfinite(z) & np.isfinite(u) & np.isfinite(v)
    if ok.sum() < 500:
        return None, r["wmo"]
    z0 = z[np.flatnonzero(np.isfinite(z))[0]]; h, u, v = z[ok] - z0, u[ok], v[ok]
    keep = h > np.concatenate([[-np.inf], np.maximum.accumulate(h)[:-1]]); h, u, v = h[keep], u[keep], v[keep]   # monotone ascent
    out = np.full((2, NF), np.nan)
    gap = np.diff(h) > 60.0; top = h[np.argmax(gap)] if gap.any() else h[-1]   # stop at the first raw gap > 60 m
    m = FINE <= top
    if m.sum() < 200:
        return None, r["wmo"]
    out[0, m] = np.interp(FINE[m], h, u); out[1, m] = np.interp(FINE[m], h, v)
    return out, r["wmo"]


def spectral(beta, n, rng):
    """n unit-scale 1-D draws on FINE with power spectrum ~ k^-(beta + 1) (structure function ~ dz^beta)."""
    N = 4096; k = np.fft.rfftfreq(N, d=10.0); a = np.zeros_like(k); a[1:] = k[1:] ** (-(beta + 1) / 2)
    z = (rng.standard_normal((n, len(k))) + 1j * rng.standard_normal((n, len(k)))) * a
    return np.fft.irfft(z, n=N)[:, :NF]


def boxcar(w, k):
    """running mean over k fine points (edge-padded) along the last axis."""
    c = np.cumsum(np.pad(w, [(0, 0)] * (w.ndim - 1) + [(k // 2, k - 1 - k // 2)], mode="edge"), axis=-1)
    c = np.concatenate([np.zeros(c.shape[:-1] + (1,)), c], -1)
    return (c[..., k:] - c[..., :-k]) / k


def delta(params, n, rng, patchy, smooth=0):
    """n sub-grid draws (n, NF): per band fBm residual, zero at nodes; patchy -> per-segment lognormal amplitude."""
    d = np.zeros((n, NF))
    for b, (beta, amp, s) in enumerate(params):
        w = spectral(beta, n, rng); w = (w - node_interp(w)) * amp
        if patchy and s > 0:
            w = w * np.exp(s * rng.standard_normal((n, len(H) - 1)) - s * s)[:, SEG]
        if smooth:   # opt-in v2: same ~100 m smoothing as the GRUAN wind, then re-zero at the nodes
            w = boxcar(w, smooth); w = w - node_interp(w)
        sel = BAND_OF_SEG[SEG] == b; d[:, sel] = w[:, sel]
    return d


def incr_stats(X, scale):
    """X (F, 2, NF) -> per band (sd, excess kurtosis) of increments x(z + scale) - x(z), u and v pooled, NaNs dropped."""
    k = scale // 10; dx = X[..., k:] - X[..., :-k]; zl = FINE[:-k]; out = []
    for a, b in BANDS:
        v = dx[..., (zl >= a) & (zl + scale <= b)].ravel(); v = v[np.isfinite(v)]; v = v - v.mean()
        m2 = (v ** 2).mean(); out.append((np.sqrt(m2), (v ** 4).mean() / m2 ** 2 - 3))
    return out


def files_by(years, per, rng, held):
    fs = latest_versions(glob.glob("data/raw/dl_gruan/RS41-GDP.1/*/*/*.nc")); groups = {}
    for p in fs:
        yr = int(os.path.basename(os.path.dirname(p)))
        if yr in years:
            groups.setdefault((parse_name(p)[0], yr), []).append(p)
    pick = []
    for key in sorted(groups):
        g = sorted(groups[key]); pick += [g[i] for i in rng.choice(len(g), min(per, len(g)), replace=False)]
    X = []
    for p in pick:
        x, wmo = flight(p)
        if x is not None and not (wmo and wmo.zfill(5) in held):
            X.append(x)
    return np.array(X)


def _check():
    rng = np.random.default_rng(0)
    w = spectral(1.0, 200, rng); d = delta([(1.0, 1.0, 0.5)] * 3, 4, rng, True)
    assert np.allclose(d[:, NODE_IDX], 0, atol=1e-12)                       # grid values untouched
    ds = delta([(1.0, 1.0, 0.5)] * 3, 4, rng, True, 11); assert np.allclose(ds[:, NODE_IDX], 0, atol=1e-12)
    assert np.allclose(boxcar(np.ones((2, 50)), 11), 1) and np.allclose(boxcar(np.arange(50.0)[None], 11)[0, 10:40], np.arange(10.0, 40))
    sf = [np.mean((w[:, k:] - w[:, :-k]) ** 2) for k in (10, 20, 40)]       # 100 / 200 / 400 m
    sl = np.polyfit(np.log([100, 200, 400]), np.log(sf), 1)[0]; assert abs(sl - 1.0) < 0.15, sl
    x = rng.standard_normal((3000, 2, NF)); st = incr_stats(x, 200); assert abs(st[1][1]) < 0.05 and abs(st[1][0] - np.sqrt(2)) < 0.02


def fit(X, rng, smooth=0):
    """per band (beta, amp, s) from fit flights X (F, 2, NF)."""
    G = node_interp(X); R = X - G; params = []
    for b, (a, top) in enumerate(BANDS):
        sel = BAND_OF_SEG[SEG] == b
        sf = []
        for sc in (100, 200, 300, 500):
            k = sc // 10; dx = (X[..., k:] - X[..., :-k])[..., sel[:-k] & (FINE[:-k] + sc <= top)]; sf.append(np.nanmean(dx ** 2))
        beta = float(np.clip(np.polyfit(np.log([100, 200, 300, 500]), np.log(sf), 1)[0], 0.2, 1.9))
        rv = np.nanmean(R[..., sel] ** 2)
        sim = delta([(beta, 1.0, 0.0)] * 3, 400, rng, False, smooth)[:, sel]; amp = float(np.sqrt(rv / np.mean(sim ** 2)))
        params.append([beta, amp, 0.0])
    tk = [incr_stats(X, sc) for sc in GATE]
    for b in range(3):   # patchiness: s on a grid, matching the 200-500 m increment kurtosis of the fit flights
        best = (np.inf, 0.0)
        for s in np.arange(0.0, 1.41, 0.2):
            p = [list(q) for q in params]; p[b][2] = s
            Y = G + np.stack([delta(p, len(X), rng, True, smooth), delta(p, len(X), rng, True, smooth)], 1)
            e = np.mean([abs(incr_stats(Y, sc)[b][1] - tk[i][b][1]) for i, sc in enumerate(GATE)])
            best = min(best, (e, s))
        params[b][2] = float(best[1])
    return params


def main(nfit, njudge, smooth=0):
    held = {str(x)[-5:] for x in np.load("data/raw/era5_global/points.npz")["held_igra"]}
    rng = np.random.default_rng(21)
    Xf = files_by(range(2017, 2022), nfit, rng, held); print(f"fit flights 2017-21: {len(Xf)}", flush=True)
    params = fit(Xf, rng)
    if smooth:   # v2 opt-in: arm Ps = P with ~100 m smoothed draws, own fit
        ps = fit(Xf, rng, smooth); print("  Ps params: " + "; ".join(f"beta {b:.2f} amp {a:.3g} s {q:.1f}" for b, a, q in ps), flush=True)
    Xf = None
    for b, (beta, amp, s) in enumerate(params):
        print(f"  band {BANDS[b]}: beta {beta:.2f} amp {amp:.3g} patchy s {s:.1f}", flush=True)
    ok = {"G": True, "P": True} | ({"Ps": True} if smooth else {})
    for yr in (2022, 2023):
        X = files_by([yr], njudge, rng, held); G = node_interp(X); print(f"{yr}: {len(X)} flights", flush=True)
        arms = {"grid": G, "G": G + np.stack([delta(params, len(X), rng, False) for _ in range(2)], 1),
                "P": G + np.stack([delta(params, len(X), rng, True) for _ in range(2)], 1)}
        if smooth:
            arms["Ps"] = G + np.stack([delta(ps, len(X), rng, True, smooth) for _ in range(2)], 1)
        kall = {a: [] for a in arms}
        kerr = {a: [] for a in arms}
        for sc in SCALES:
            tr = incr_stats(X, sc); st = {a: incr_stats(Y, sc) for a, Y in arms.items()}
            for b in range(3):
                line = f"  {sc:3d} m band {BANDS[b][0] // 1000:2d}-{BANDS[b][1] // 1000:2d} km: truth sd {tr[b][0]:.3f} kurt {tr[b][1]:5.2f} |"
                for a in arms:
                    r = st[a][b][0] / tr[b][0]; line += f" {a} sd {r:.3f} kurt {st[a][b][1]:5.2f} |"; kall[a].append(abs(st[a][b][1] - tr[b][1]))
                    if sc in GATE:
                        kerr[a].append(abs(st[a][b][1] - tr[b][1]))
                        if a in ok and not (0.9 <= r <= 1.1):
                            ok[a] = False
                print(line + ("" if sc in GATE else "  (report only)"), flush=True)
        for a in ok:
            print(f"  {yr} all-15-cell mean |kurt error| {a} {np.mean(kall[a]):.3f}", flush=True)
            print(f"  {yr} mean |kurt error| {a} {np.mean(kerr[a]):.3f} vs grid {np.mean(kerr['grid']):.3f}", flush=True)
            ok[a] &= np.mean(kerr[a]) < np.mean(kerr["grid"])
    print("GX21 sub-grid check: " + ", ".join(f"{a} {'PASS' if v else 'FAIL'}" for a, v in ok.items()), flush=True)


if __name__ == "__main__":
    _check(); print("self-check ok", flush=True)
    a = sys.argv[1:]; main(int(a[0]) if a else 25, int(a[1]) if len(a) > 1 else 40, 11 if len(a) > 2 and a[2] == "smooth" else 0)
