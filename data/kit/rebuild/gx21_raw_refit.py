"""FR-3 (Fixing-realism.md R1-S2, 2026-12-11): refit GX21 on raw high-resolution BUFR sondes (1-2 s, ~5-10 m), not the
~100 m smoothed GRUAN wind. Opt-in, new; nothing reads it by default. tempest_arknet/subgrid.py PARAMS stay unchanged.

    python -E -P data/kit/rebuild/gx21_raw_refit.py extract data/raw/dl_bufr_seasonal_1719/*.tar.gz [--per-tar 1500]
    python data/kit/rebuild/gx21_raw_refit.py judge --tag T [--fit-scales 100,200,300,500] [--noise] [--fit-years 2017,2018]

extract: one streaming pass per tar -> data/kit/rebuild/gx21_raw/<tar>.npz (u, v on the 10 m FINE grid to 18 km, median raw
spacing, sonde type). Same station rules as scripts/global/bufr_to_heights (store WMO stations, holdouts and the locked radius
dropped, years <= 2021). Resumable: an existing file is skipped.
judge: fit (beta, amp, s) per band on the fit-year flights, then compare the structure function D(dz) = mean (x(z+dz)-x(z))^2
of grid + GX21 draws with raw truth on the other years (time split: 2019 held out).
Rule (set before the run): PASS when, in each band, D ratio model/truth is in [0.9, 1.1] at dz 30, 50, 100, 200, 300, 500 m
and the log-log slope ratio over 30-100 m and 100-500 m is in [0.9, 1.1]. --noise: truth is noise-corrected first
(D - 2 sn^2, sn^2 from the intercept of a linear fit of D at 10-30 m); reported both ways.
"""
import argparse
import glob
import math
import os
import sys
import tarfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "scripts", "global"))
sys.path.insert(0, HERE)
import gx21_subgrid as gx  # noqa: E402

OUT = os.path.join(HERE, "gx21_raw")
DZS = [30, 50, 100, 200, 300, 500]
LAST_YEAR = 2021


def to_fine(h, u, v, t=None):
    """raw ascent (h above ground, u, v[, T]) -> (2 or 3, NF) on gx.FINE, as gx21_subgrid.flight: monotone, stop at the first gap > 60 m."""
    ok = np.isfinite(h) & np.isfinite(u) & np.isfinite(v) & (np.isfinite(t) if t is not None else True)
    h, u, v = h[ok], u[ok], v[ok]
    t = t[ok] if t is not None else None
    if len(h) < 500:
        return None, np.nan
    keep = h > np.concatenate([[-np.inf], np.maximum.accumulate(h)[:-1]])
    h, u, v = h[keep], u[keep], v[keep]
    t = t[keep] if t is not None else None
    if len(h) < 500:
        return None, np.nan
    dz = float(np.median(np.diff(h[h < 18000]))) if (h < 18000).sum() > 2 else np.nan
    gap = np.diff(h) > 60.0
    top = h[np.argmax(gap)] if gap.any() else h[-1]
    m = gx.FINE <= top
    if m.sum() < 200:
        return None, dz
    out = np.full((2 if t is None else 3, gx.NF), np.nan)
    out[0, m] = np.interp(gx.FINE[m], h, u)
    out[1, m] = np.interp(gx.FINE[m], h, v)
    if t is not None:
        out[2, m] = np.interp(gx.FINE[m], h, t)
    return out, dz


def extract(a):
    import eccodes as ec
    import bufr_to_heights as bh
    from inspect_bufr_trial import bufr_messages, gc_deg, unwrap
    from tempest.profiles.to_heights import G0, geometric_height
    smap, places, radius = bh.station_map(a.points, a.holdout, a.igra_list)
    out_dir = OUT + "_t" if a.with_t else OUT   # FR-4: (u, v, T) kept apart from the wind-only FR-3 files
    os.makedirs(out_dir, exist_ok=True)
    for tar in a.tars:
        base = os.path.basename(tar)
        ym = base.split("_d")[1][:6]
        if int(ym[:4]) > LAST_YEAR:
            raise SystemExit(f"{base}: after {LAST_YEAR}, not read")
        dst = os.path.join(out_dir, base.split(".")[0] + ".npz")
        if os.path.exists(dst):
            print(f"{base}: exists, skipped", flush=True)
            continue
        rows, per_st, n_bad = {}, {}, 0
        with tarfile.open(tar, "r:*") as t:
            for mem in t:
                if len(rows) >= a.per_tar:
                    break
                if not mem.isfile():
                    continue
                for _, data in unwrap(mem.name, t.extractfile(mem).read()):
                    for raw in bufr_messages(data):
                        h = ec.codes_new_from_message(raw)
                        try:
                            if ec.codes_get(h, "dataCategory") != 2:
                                continue
                            ec.codes_set(h, "unpack", 1)
                            ns = ec.codes_get(h, "numberOfSubsets")
                            for k in range(1, ns + 1):
                                pre = f"/subsetNumber={k}/" if ns > 1 else ""
                                try:
                                    wmo = f"{ec.codes_get_array(h, pre + 'blockNumber')[0]:02d}{ec.codes_get_array(h, pre + 'stationNumber')[0]:03d}"
                                except Exception:  # noqa: BLE001 - no station id
                                    continue
                                if wmo not in smap or per_st.get(wmo, 0) >= a.per_station:
                                    continue
                                v = [bh._f(ec.codes_get_array(h, pre + key)) for key in bh.KEYS]
                                if len(v[0]) < a.min_levels or len({len(x) for x in v}) != 1:
                                    continue
                                la, lo = (float(bh._f(ec.codes_get_array(h, pre + q))[0]) for q in ("latitude", "longitude"))
                                sid, sla, slo = smap[wmo]
                                if not (math.isfinite(la) and math.isfinite(lo)) or gc_deg(la, lo, sla, slo) > 1.0:
                                    continue
                                if any(gc_deg(la, lo, pa, pb) <= radius for _, pa, pb in places):
                                    continue
                                tt = [int(bh._f(ec.codes_get_array(h, pre + q))[0]) for q in ("year", "month", "day", "hour", "minute")]
                                if tt[0] > LAST_YEAR:
                                    continue
                                zs = float(bh._f(ec.codes_get_array(h, pre + "heightOfStationGroundAboveMeanSeaLevel"))[0])
                                if not math.isfinite(zs):
                                    continue
                                try:
                                    st = int(bh._f(ec.codes_get_array(h, pre + "radiosondeType"))[0])
                                except Exception:  # noqa: BLE001 - type not reported
                                    st = -1
                                hh = geometric_height(v[1] * G0) - geometric_height(zs * G0)
                                d = np.deg2rad(np.where(v[4] <= 360, v[4], np.nan))
                                x, dz = to_fine(hh, -v[5] * np.sin(d), -v[5] * np.cos(d), v[2] if a.with_t else None)
                                if x is None or not (dz <= a.max_dz):
                                    continue
                                key = (sid, tuple(tt))
                                if key not in rows:
                                    rows[key] = (x, dz, st, la, tt[0], tt[1])
                                    per_st[wmo] = per_st.get(wmo, 0) + 1
                        except Exception:  # noqa: BLE001 - one malformed message (missing key) is skipped
                            n_bad += 1
                        finally:
                            ec.codes_release(h)
        q = list(rows.values())
        tmp = dst + ".part.npz"
        np.savez_compressed(tmp, X=np.float32([r[0] for r in q]).reshape(-1, 3 if a.with_t else 2, gx.NF), dz=np.float32([r[1] for r in q]),
                            stype=np.int32([r[2] for r in q]), lat=np.float32([r[3] for r in q]), year=np.int32([r[4] for r in q]),
                            month=np.int32([r[5] for r in q]), sid=np.array([k[0] for k in rows]))
        os.replace(tmp, dst)
        print(f"{base}: {n_bad} messages skipped, {len(q)} flights at {len(per_st)} stations, median dz {np.median([r[1] for r in q]):.1f} m", flush=True)


def sfun(X, dzs, band):
    """structure function D(dz) of u and v pooled over band (a, b): pairs with z and z + dz inside it."""
    a, b = band
    out = []
    for s in dzs:
        k = s // 10
        dx = (X[..., k:] - X[..., :-k])[..., (gx.FINE[:-k] >= a) & (gx.FINE[:-k] + s <= b)]
        out.append(float(np.nanmean(dx ** 2)))
    return np.array(out)


def noise_var(X, band):
    """sensor-noise variance sn^2: D(dz) = 2 sn^2 + c dz near 0, intercept of a line through D at 10, 20, 30 m (>= 0)."""
    d = sfun(X, [10, 20, 30], band)
    return max(0.0, float(np.polyfit([10, 20, 30], d, 1)[1]) / 2)


def fit(X, rng, scales, noise):
    """per band (beta, amp, s) as gx21_subgrid.fit, with the slope fit on `scales` and optional noise correction."""
    G = gx.node_interp(X)
    R = X - G
    params = []
    for b, band in enumerate(gx.BANDS):
        sel = gx.BAND_OF_SEG[gx.SEG] == b
        sf = sfun(X, scales, band)
        sn2 = noise_var(X, band) if noise else 0.0
        sf = np.maximum(sf - 2 * sn2, 1e-6)
        beta = float(np.clip(np.polyfit(np.log(scales), np.log(sf), 1)[0], 0.2, 1.9))
        rv = max(np.nanmean(R[..., sel] ** 2) - (sn2 if noise else 0.0), 1e-6)
        sim = gx.delta([(beta, 1.0, 0.0)] * 3, 400, rng, False)[:, sel]
        params.append([beta, float(np.sqrt(rv / np.mean(sim ** 2))), 0.0])
    tk = [gx.incr_stats(X, sc) for sc in gx.GATE]
    for b in range(3):
        best = (np.inf, 0.0)
        for s in np.arange(0.0, 1.41, 0.2):
            p = [list(q) for q in params]
            p[b][2] = s
            Y = G + np.stack([gx.delta(p, len(X), rng, True), gx.delta(p, len(X), rng, True)], 1)
            e = np.mean([abs(gx.incr_stats(Y, sc)[b][1] - tk[i][b][1]) for i, sc in enumerate(gx.GATE)])
            best = min(best, (e, s))
        params[b][2] = float(best[1])
    return params


def spectral2(bs, bl, lb, n, rng):
    """n unit draws on FINE, broken power law: structure-function slope ~bl above the break length lb (m), ~bs below."""
    N = 4096
    k = np.fft.rfftfreq(N, d=10.0)
    kb = 1.0 / lb
    a = np.zeros_like(k)
    a[1:] = np.where(k[1:] <= kb, k[1:] ** (-(bl + 1) / 2), kb ** (-(bl + 1) / 2) * (k[1:] / kb) ** (-(bs + 1) / 2))
    z = (rng.standard_normal((n, len(k))) + 1j * rng.standard_normal((n, len(k)))) * a
    return np.fft.irfft(z, n=N)[:, :gx.NF]


def delta2(params, n, rng, patchy):
    """as gx21_subgrid.delta, per band (bs, bl, lb, amp, s) with the broken power-law spectrum; zero at the nodes."""
    d = np.zeros((n, gx.NF))
    for b, (bs, bl, lb, amp, s) in enumerate(params):
        w = spectral2(bs, bl, lb, n, rng)
        w = (w - gx.node_interp(w)) * amp
        if patchy and s > 0:
            w = w * np.exp(s * rng.standard_normal((n, len(gx.H) - 1)) - s * s)[:, gx.SEG]
        sel = gx.BAND_OF_SEG[gx.SEG] == b
        d[:, sel] = w[:, sel]
    return d


def fit2(X, rng, s_single):
    """broken power law per band: grid over (bs, bl, lb), amp by 1-D search, least squares of log D(grid + amp^2 D_unit) vs
    log D(fit flights) at DZS. Patchiness s kept from the single-slope fit (the lognormal factor leaves mean D unchanged)."""
    G = gx.node_interp(X)
    amps = np.exp(np.linspace(np.log(0.01), np.log(1.0), 120))
    best = [(np.inf, None)] * 3
    for bs in (1.6, 1.9, 2.2, 2.5, 2.8, 3.1, 3.4):
        for bl in np.arange(0.7, 1.81, 0.1):
            for lb in (200.0, 400.0, 600.0, 800.0, 1000.0, 1500.0):   # wavelength; the D-slope break sits well below it
                w = spectral2(bs, bl, lb, 200, rng)
                w = w - gx.node_interp(w)
                Du = np.stack([w, w], 1)
                for b, band in enumerate(gx.BANDS):
                    dt, dg, du = np.log(sfun(X, DZS, band)), sfun(G, DZS, band), sfun(Du, DZS, band)
                    e = ((np.log(dg[None] + amps[:, None] ** 2 * du[None]) - dt[None]) ** 2).sum(1)
                    i = int(np.argmin(e))
                    if e[i] < best[b][0]:
                        best[b] = (e[i], [bs, float(bl), lb, float(amps[i]), s_single[b]])
    return [q for _, q in best]


def judge_arm(name, Y, X, noise):
    """print D ratio and slope ratio per band; True when every cell is inside [0.9, 1.1]."""
    ok = True
    for b, band in enumerate(gx.BANDS):
        dt = sfun(X, DZS, band)
        if noise:
            dt = np.maximum(dt - 2 * noise_var(X, band), 1e-6)
        dm = sfun(Y, DZS, band)
        r = dm / dt
        sl = lambda d, i, j: np.log(d[j] / d[i]) / np.log(DZS[j] / DZS[i])  # noqa: E731
        sr = [sl(dm, 0, 2) / sl(dt, 0, 2), sl(dm, 2, 5) / sl(dt, 2, 5)]
        good = bool(np.all((r >= 0.9) & (r <= 1.1)) and all(0.9 <= x <= 1.1 for x in sr))
        ok &= good
        print(f"  {name:6s} band {band[0] // 1000:2d}-{band[1] // 1000:2d} km: D ratio " + " ".join(f"{s}:{x:.3f}" for s, x in zip(DZS, r))
              + f" | slope ratio 30-100 {sr[0]:.3f} 100-500 {sr[1]:.3f} | truth slope {sl(dt, 0, 2):.2f} / {sl(dt, 2, 5):.2f}"
              + ("" if good else "  out"), flush=True)
    return ok


def judge(a):
    fs = sorted(glob.glob(os.path.join(OUT, "*.npz")))
    if not fs:
        raise SystemExit("no extracted files: run extract first")
    d = [np.load(f) for f in fs]
    X = np.concatenate([x["X"] for x in d]).astype(np.float64)
    yr = np.concatenate([x["year"] for x in d])
    st = np.concatenate([x["stype"] for x in d])
    fy = [int(y) for y in a.fit_years.split(",")]
    assert max(fy) <= LAST_YEAR
    fm, jm = np.isin(yr, fy), ~np.isin(yr, fy)
    if a.stype is not None:
        keep = np.isin(st, [int(s) for s in a.stype.split(",")])
        fm, jm = fm & keep, jm & keep
    rng = np.random.default_rng(a.seed)
    scales = [int(s) for s in a.fit_scales.split(",")]
    print(f"[{a.tag}] fit {fm.sum()} flights ({a.fit_years}), judge {jm.sum()} (other years); fit scales {scales}, noise {a.noise}", flush=True)
    p = fit(X[fm], rng, scales, a.noise)
    for b, (beta, amp, s) in enumerate(p):
        print(f"  band {gx.BANDS[b]}: beta {beta:.2f} amp {amp:.3g} patchy s {s:.1f}", flush=True)
    Xj = X[jm]
    G = gx.node_interp(Xj)
    cur = [list(q) for q in ((1.04, 0.279, 0.6), (0.89, 0.408, 0.4), (1.18, 0.211, 0.4))]   # tempest_arknet/subgrid.py PARAMS
    arms = {"grid": G, "cur": G + np.stack([gx.delta(cur, len(Xj), rng, True) for _ in range(2)], 1),
            "new": G + np.stack([gx.delta(p, len(Xj), rng, True) for _ in range(2)], 1)}
    if a.broken:
        p2 = fit2(X[fm], rng, [q[2] for q in p])
        print("  broken params (bs, bl, lb, amp, s) " + repr([[round(float(x), 3) for x in q] for q in p2]), flush=True)
        arms["brk"] = G + np.stack([delta2(p2, len(Xj), rng, True) for _ in range(2)], 1)
    res = {}
    for nz in (False, True):
        print(f" truth {'noise-corrected' if nz else 'raw'}:", flush=True)
        for k, Y in arms.items():
            res[(k, nz)] = judge_arm(k, Y, Xj, nz)
    prim = a.noise
    if a.broken:
        print(f"[{a.tag}] rule (truth {'noise-corrected' if prim else 'raw'}): brk {'PASS' if res[('brk', prim)] else 'FAIL'}", flush=True)
    print(f"[{a.tag}] rule (truth {'noise-corrected' if prim else 'raw'}): new {'PASS' if res[('new', prim)] else 'FAIL'}, "
          f"cur {'PASS' if res[('cur', prim)] else 'FAIL'}", flush=True)
    print("  params " + repr([[round(x, 3) for x in q] for q in p]), flush=True)


def _check():
    rng = np.random.default_rng(0)
    w = gx.spectral(1.0, 300, rng)
    w = w / np.sqrt(np.mean((w[:, 10:] - w[:, :-10]) ** 2))          # D(100 m) = 1, so the 0.25 noise is measurable
    X = np.stack([w, w], 1)
    d = sfun(X, [100, 200, 400], (2000, 10000))
    assert abs(np.polyfit(np.log([100, 200, 400]), np.log(d), 1)[0] - 1.0) < 0.15
    Xn = X + 0.5 * rng.standard_normal(X.shape)        # white noise sd 0.5 -> sn^2 = 0.25
    sn2 = noise_var(Xn, (2000, 10000)) - noise_var(X, (2000, 10000))
    assert abs(sn2 - 0.25) < 0.05, sn2
    h = np.arange(0, 12000, 7.0)
    x, dz = to_fine(h, np.sin(h / 500), np.cos(h / 500))
    assert abs(dz - 7.0) < 1e-6 and np.nanmax(np.abs(x[0, :1000] - np.sin(gx.FINE[:1000] / 500))) < 1e-3
    x3, _ = to_fine(h, np.sin(h / 500), np.cos(h / 500), 288.0 - 0.0065 * h)
    assert x3.shape[0] == 3 and np.allclose(x3[:2], x, equal_nan=True) and abs(x3[2, 500] - (288.0 - 0.0065 * gx.FINE[500])) < 1e-6
    w2 = spectral2(2.2, 1.0, 600.0, 300, rng)
    d2 = [np.mean((w2[:, k:] - w2[:, :-k]) ** 2) for k in (2, 3, 5, 20, 50)]   # 20, 30, 50, 200, 500 m
    s_lo, s_hi = np.log(d2[2] / d2[0]) / np.log(2.5), np.log(d2[4] / d2[3]) / np.log(2.5)
    assert s_lo > s_hi + 0.25, (s_lo, s_hi)                                     # steeper below the break
    assert np.allclose(delta2([(1.8, 1.2, 100.0, 1.0, 0.5)] * 3, 3, rng, True)[:, gx.NODE_IDX], 0, atol=1e-12)
    print("self-check ok", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract")
    e.add_argument("tars", nargs="+")
    e.add_argument("--points", default=os.path.join(ROOT, "data", "raw", "era5_global", "points.npz"))
    e.add_argument("--holdout", default=os.path.join(ROOT, "configs", "global_holdout.toml"))
    e.add_argument("--igra-list", default=os.path.join(ROOT, "data", "raw", "igra_list", "igra2-station-list.txt"))
    e.add_argument("--min-levels", type=int, default=1000)
    e.add_argument("--max-dz", type=float, default=15.0, help="median raw spacing below 18 km (m); 1-2 s data is ~5-10 m")
    e.add_argument("--per-tar", type=int, default=1500)
    e.add_argument("--per-station", type=int, default=30)
    e.add_argument("--with-t", action="store_true", help="FR-4: also keep airTemperature (K) -> gx21_raw_t/")
    j = sub.add_parser("judge")
    j.add_argument("--tag", required=True)
    j.add_argument("--fit-years", default="2017,2018")
    j.add_argument("--fit-scales", default="100,200,300,500")
    j.add_argument("--noise", action="store_true")
    j.add_argument("--broken", action="store_true", help="also fit and judge a broken power-law arm (R1-S2 two-slope)")
    j.add_argument("--stype", default=None, help="comma list of BUFR radiosondeType codes to keep")
    j.add_argument("--seed", type=int, default=0)
    sub.add_parser("selfcheck")
    a = p.parse_args()
    if a.cmd == "selfcheck":
        _check()
    elif a.cmd == "extract":
        extract(a)
    else:
        judge(a)
