"""FR-10 R3-S3 (2026-12-11): mountain-wave w from linear theory vs IGRA2 balloon rise-rate residuals. Read-only.

Perfect-node test: each ascent's own U, V, T (IGRA2 levels) drive a single-wavenumber linear wave forced by the
ERA5 sub-grid orography at the station (tempest.geo.statics: sdor, slor, anor, isor):
  low layer 0..max(500, 2 sdor) m AGL -> U0 (Lott-Miller anisotropy factor B cos^2 psi + C sin^2 psi), N0
  h = H_FAC * sdor, Froude blocking h_eff = min(h, U0/N0), k = K_FAC * slor / sdor, w0 = U0 k h_eff
  up: Up = wind along the low-level direction (critical level Up < 0.5 -> 0 above), Scorer l^2 = N^2/Up^2 - Up''/Up,
      m^2 = l^2 - k^2 > 0 propagates with w^2 ~ 1/(rho m) (WKB flux), else evanescent exp(-int sqrt(k^2 - l^2) dz),
      saturation cap w <= CAP * k Up^2 / N (displacement <= Up/N).
Predicted variance per bin = w^2 / 2 (phase unknown). Truth: rise rate rr between ETIME levels, residual
w_obs = rr - median_flight(rr) * shape_station(z) (shape from the dev years). Excess over the flat-station floor.
Years: dev 2015-17 (shape + variant choice), judge 2018-21. Never reads past 2021 (files are date-sorted; stop at 2022).
Holdout stations dropped. shortcut: no trapped resonant lee waves (single k, no phase), no DEM ridge direction beyond anor.

  python -E -P -W ignore data/kit/rebuild/fr10_mwave.py check
  python -E -P -W ignore data/kit/rebuild/fr10_mwave.py run --tag dev
"""
import argparse
import glob
import io
import os
import sys
import zipfile

import numpy as np

sys.path.insert(0, os.getcwd())
RAW = "data/raw/dl_igra2_c8"
G, CP = 9.80665, 1004.0
ZG = np.arange(0, 10001, 250.0)          # AGL grid
JB = (ZG >= 2000) & (ZG <= 10000)        # judged bins 2-10 km AGL
DEV, JUDGE = (2015, 2017), (2018, 2021)
VARIANTS = {"v0": dict(h=2.0, k=1.0, cap=1.0), "v1": dict(h=1.0, k=1.0, cap=1.0), "v2": dict(h=2.0, k=0.5, cap=1.0),
            "v3": dict(h=2.0, k=2.0, cap=1.0), "v4": dict(h=2.0, k=1.0, cap=0.5), "v5": dict(h=1.0, k=0.5, cap=1.0)}


def _num(s):
    try:
        v = int(s)
    except ValueError:
        return np.nan
    return np.nan if v in (-9999, -8888) else float(v)


def head(path):
    """First header of a station file -> (id, lat, lon) or None."""
    with zipfile.ZipFile(path) as z, z.open(z.namelist()[0]) as f:
        h = f.readline().decode("ascii", "replace")
    try:
        return h[1:12], int(h[55:62]) / 1e4, int(h[63:71]) / 1e4
    except ValueError:
        return None


def parse(path, y0, y1):
    """Ascents in years y0..y1 -> list of dict(year, lat, lon, z, et, u, v, t). Stops at the first year > y1."""
    out, cur = [], None
    with zipfile.ZipFile(path) as zf, zf.open(zf.namelist()[0]) as fb:
        for line in io.TextIOWrapper(fb, "ascii", errors="replace"):
            if line[0] == "#":
                yr = int(line[13:17])
                if yr > y1:
                    break
                cur = None
                if yr >= y0:
                    cur = dict(year=yr, lat=int(line[55:62]) / 1e4, lon=int(line[63:71]) / 1e4, rows=[])
                    out.append(cur)
                continue
            if cur is None:
                continue
            et, z, t, wd, ws = (_num(line[3:8]), _num(line[16:21]), _num(line[22:27]),
                                _num(line[40:45]), _num(line[46:51]))
            if np.isfinite(et):
                et = (et // 100) * 60 + et % 100
            cur["rows"].append((et, z, t / 10 if np.isfinite(t) else np.nan, wd, ws / 10 if np.isfinite(ws) else np.nan,
                                line[1] == "1"))
    return [a for a in (_prep(a) for a in out) if a is not None]


def _prep(a):
    r = np.array([x[:5] for x in a["rows"]], float) if a["rows"] else np.zeros((0, 5))
    sfc = [x[1] for x in a["rows"] if x[5] and np.isfinite(x[1])]
    if len(r) < 10 or not sfc:
        return None
    z0 = sfc[0]
    r = r[np.isfinite(r[:, 1])]
    r = r[np.argsort(r[:, 1])]
    zr = r[:, 1] - z0
    out = {}
    for name, col, conv in (("t", 2, None), ("w", 3, None)):
        ok = np.isfinite(r[:, col]) & (np.isfinite(r[:, 4]) if name == "w" else True)
        if ok.sum() < 6 or zr[ok].max() < 9000 or zr[ok].min() > 300:
            return None
        zz, ii = np.unique(zr[ok], return_index=True)
        if np.max(np.diff(np.r_[0, zz])) > 1500:
            return None
        if name == "t":
            out["t"] = np.interp(ZG, zz, r[ok][ii, 2] + 273.15)
        else:
            d, s = np.radians(r[ok][ii, 3]), r[ok][ii, 4]
            out["u"], out["v"] = np.interp(ZG, zz, -s * np.sin(d)), np.interp(ZG, zz, -s * np.cos(d))
    ok = np.isfinite(r[:, 0])
    rr = np.full(ZG.size, np.nan)
    if ok.sum() >= 8:
        zt, et = zr[ok], r[ok, 0]
        keep = np.r_[True, (np.diff(zt) >= 100) & (np.diff(et) >= 20)]
        zt, et = zt[keep], et[keep]
        if len(zt) >= 6 and np.all(np.diff(et) > 0):
            zm, rate = (zt[1:] + zt[:-1]) / 2, np.diff(zt) / np.diff(et)
            good = (rate > 1) & (rate < 15)
            if good.sum() >= 5:
                bins = np.clip(np.round(zm[good] / 250).astype(int), 0, ZG.size - 1)
                s = np.bincount(bins, rate[good], ZG.size)
                c = np.bincount(bins, None, ZG.size)
                rr = np.where(c > 0, s / np.maximum(c, 1), np.nan)
    if np.isfinite(rr[JB]).sum() < 6:
        return None
    return dict(year=a["year"], lat=a["lat"], lon=a["lon"], rr=rr, **out)


def _smooth(x, n=4):
    k = np.ones(n) / n
    return np.convolve(np.pad(x, (n // 2, n - 1 - n // 2), mode="edge"), k, "valid")


def wave(u, v, t, st, h_fac=2.0, k_fac=1.0, cap=1.0):
    """Linear mountain-wave amplitude w(z) [m/s] on ZG for one profile and statics dict (sdor m, slor, anor rad, isor)."""
    sdor, slor = max(st["sdor"], 1.0), max(st["slor"], 1e-5)
    dz = ZG[1] - ZG[0]
    n2 = np.clip(G / t * (np.gradient(t, dz) + G / CP), 1e-5, None)
    top = max(500.0, 2 * sdor)
    low = ZG <= top
    u0, v0 = u[low].mean(), v[low].mean()
    s0, th = np.hypot(u0, v0), np.arctan2(v0, u0)
    gam = np.clip(st["isor"], 0, 1)
    psi = th - st["anor"]
    B, C = 1 - 0.18 * gam - 0.04 * gam ** 2, 0.48 * gam + 0.3 * gam ** 2
    U0 = s0 * np.sqrt(B * np.cos(psi) ** 2 + C * np.sin(psi) ** 2)
    N0 = np.sqrt(n2[low].mean())
    k = k_fac * slor / sdor
    h_eff = min(h_fac * sdor, U0 / N0)
    w0 = U0 * k * h_eff
    up = _smooth(u * np.cos(th) + v * np.sin(th))
    upp = np.gradient(np.gradient(up, dz), dz)
    with np.errstate(divide="ignore", invalid="ignore"):
        l2 = n2 / up ** 2 - upp / up
    rho = np.exp(-ZG / 8000.0)
    w = np.zeros(ZG.size)
    i0 = int(np.searchsorted(ZG, top))
    if w0 <= 0 or s0 < 0.5:
        return w
    m_ref = np.sqrt(max(l2[i0] - k * k, k * k))
    flux = w0 ** 2 * rho[i0] * m_ref         # ~ rho m w^2 conserved while propagating
    decay = 0.0
    for i in range(i0, ZG.size):
        if not np.isfinite(l2[i]) or up[i] < 0.5:
            break                             # critical level: absorbed
        m2 = l2[i] - k * k
        if m2 > 0:
            wi = np.sqrt(flux / (rho[i] * np.sqrt(m2))) * np.exp(-decay)
        else:
            decay += np.sqrt(-m2) * dz
            wi = np.sqrt(flux / (rho[i] * k)) * np.exp(-decay)
        c = cap * k * up[i] ** 2 / np.sqrt(n2[i])
        if wi > c:                            # saturation: amplitude and flux drop to the cap
            wi = c
            flux, decay = wi ** 2 * rho[i] * np.sqrt(max(m2, k * k)), 0.0
        w[i] = wi
    w[:i0] = w0 * ZG[:i0] / max(ZG[i0], 1)
    return w


def residual(rr, shape):
    med = np.nanmedian(rr[JB])
    return rr - med * shape


def station_shape(flights):
    q = np.array([f["rr"] / np.nanmedian(f["rr"][JB]) for f in flights])
    return np.where(np.isfinite(np.nanmedian(q, 0)), np.nanmedian(q, 0), 1.0) if len(q) else np.ones(ZG.size)


def stations(n_each=25, sd_mtn=250.0, sd_flat=25.0):
    from tempest.geo.statics import statics
    from tempest.geo.holdout import locked_mask
    rows = []
    for p in sorted(glob.glob(f"{RAW}/*-data.txt.zip")):
        h = head(p)
        if h is None:
            continue
        sid, la, lo = h
        if bool(np.any(locked_mask(np.array([la]), np.array([lo])))):
            continue
        s = statics(np.array([la]), np.array([lo]))
        if float(s["lsm"][0]) < 0.5:
            continue
        rows.append((p, sid, la, lo, {k: float(np.ravel(s[k])[0]) for k in ("sdor", "slor", "anor", "isor")}))
    mtn = sorted([r for r in rows if r[4]["sdor"] >= sd_mtn], key=lambda r: -r[4]["sdor"])
    flat = sorted([r for r in rows if r[4]["sdor"] <= sd_flat], key=lambda r: r[4]["sdor"])
    return mtn[:n_each * 6], flat[:n_each * 2]


def score(st_rows, var, years, shapes, maxf=400):
    """-> per station (sid, sdor, n, sig2_obs, sig2_pred, flight pairs (pred, obs) per flight)."""
    out = []
    for p, sid, la, lo, st, fl in st_rows:
        fl = [f for f in fl if years[0] <= f["year"] <= years[1]][:maxf]
        if len(fl) < 30 or sid not in shapes:
            continue
        po, pp = [], []
        for f in fl:
            r = residual(f["rr"], shapes[sid])[JB]
            w = wave(f["u"], f["v"], f["t"], st, var["h"], var["k"], var["cap"])[JB]
            ok = np.isfinite(r)
            po.append(np.mean(r[ok] ** 2))
            pp.append(np.mean(w[ok] ** 2) / 2)
        out.append((sid, st["sdor"], len(fl), float(np.mean(po)), float(np.mean(pp)), np.array(pp), np.array(po)))
    return out


def verdict(mtn, flat, rng, nb=2000):
    floor = np.median([s[3] for s in flat])
    R = np.array([np.sqrt(s[4]) / np.sqrt(max(s[3] - floor, 1e-4)) for s in mtn])
    med = float(np.median(R))
    bs = [np.median(R[rng.integers(0, len(R), len(R))]) for _ in range(nb)]
    ci = np.percentile(bs, [5, 95])
    flat_pred = float(np.median([np.sqrt(s[4]) for s in flat]))
    mtn_pred = float(np.median([np.sqrt(s[4]) for s in mtn]))
    from scipy.stats import spearmanr
    allst = mtn + flat
    rho_st = spearmanr([s[4] for s in allst], [s[3] - floor for s in allst])[0]
    rho_fl = float(np.median([spearmanr(s[5], s[6])[0] for s in mtn if np.std(s[5]) > 0]))
    cells = dict(ratio=0.667 <= med <= 1.5, flat=flat_pred <= 0.25 * mtn_pred, st_rank=rho_st > 0.3, flight_rank=rho_fl > 0)
    return dict(floor_rms=float(np.sqrt(floor)), R_med=med, R_ci=ci.tolist(), flat_pred=flat_pred, mtn_pred=mtn_pred,
                rho_st=float(rho_st), rho_fl=rho_fl, cells=cells, PASS=all(cells.values()))


def run(args):
    rng = np.random.default_rng(0)
    mtn, flat = stations(sd_mtn=args.sd_mtn)
    print(f"candidates: {len(mtn)} mountain (sdor >= {args.sd_mtn:.0f} m), {len(flat)} flat (sdor <= 25 m), non-holdout land", flush=True)
    loaded = {}
    for grp, rows in (("mtn", mtn), ("flat", flat)):
        keep = []
        for r in rows:
            fl = parse(r[0], DEV[0], JUDGE[1])
            nd = sum(DEV[0] <= f["year"] <= DEV[1] for f in fl)
            nj = sum(JUDGE[0] <= f["year"] <= JUDGE[1] for f in fl)
            if nd >= 30 and nj >= 30:
                keep.append(r + (fl,))
            if len(keep) >= args.n_each:
                break
        loaded[grp] = keep
        print(f"{grp}: {len(keep)} stations with >= 30 ETIME ascents in dev and judge: "
              + ", ".join(f"{k[1]}({k[4]['sdor']:.0f})" for k in keep), flush=True)
    shapes = {r[1]: station_shape([f for f in r[5] if DEV[0] <= f["year"] <= DEV[1]]) for g in loaded.values() for r in g}
    res = {}
    for vn in (args.variants or VARIANTS):
        var = VARIANTS[vn]
        for yn, yrs in (("dev", DEV), ("judge", JUDGE)):
            m, f = score(loaded["mtn"], var, yrs, shapes), score(loaded["flat"], var, yrs, shapes)
            v = verdict(m, f, rng)
            res[(vn, yn)] = v
            print(f"{vn} {yn}: floor {v['floor_rms']:.2f} m/s  R_med {v['R_med']:.2f} [{v['R_ci'][0]:.2f}, {v['R_ci'][1]:.2f}]  "
                  f"pred mtn {v['mtn_pred']:.3f} flat {v['flat_pred']:.3f}  rho_st {v['rho_st']:.2f} rho_fl {v['rho_fl']:.2f}  "
                  f"{v['cells']} -> {'PASS' if v['PASS'] else 'FAIL'}", flush=True)
            if yn == "judge":
                for s in m:
                    print(f"   {s[0]} sdor {s[1]:5.0f} n {s[2]:4d} obs_exc {np.sqrt(max(s[3] - v['floor_rms']**2, 0)):.3f} "
                          f"pred {np.sqrt(s[4]):.3f}", flush=True)
    dev_loss = {vn: abs(np.log(res[(vn, 'dev')]['R_med'])) for vn in (args.variants or VARIANTS)}
    best = min(dev_loss, key=dev_loss.get)
    print(f"chosen on dev: {best} (|log R| {dev_loss[best]:.3f}); judge verdict: {'PASS' if res[(best, 'judge')]['PASS'] else 'FAIL'}")


def _check():
    st = dict(sdor=300.0, slor=0.03, anor=0.0, isor=0.0)
    u, v, t = np.full(ZG.size, 10.0), np.zeros(ZG.size), 288.0 - 0.0065 * ZG
    w = wave(u, v, t, st)
    k, n0 = 0.03 / 300, np.sqrt(G / 288 * (-0.0065 + G / CP))
    assert np.isclose(w[ZG == 750][0], min(10 * k * min(600, 10 / n0), k * 100 / np.sqrt(G / t[3] * (-0.0065 + G / CP))), rtol=0.05), w[ZG == 750]
    assert w[JB].max() <= k * 100 / np.sqrt(G / t[JB].max() * (-0.0065 + G / CP)) * 1.0001
    st2 = dict(sdor=5.0, slor=0.0005, anor=0.0, isor=0.0)
    assert wave(u, v, t, st2)[JB].max() < 0.02, "flat terrain should give ~0"
    assert wave(-u, v, t, st).max() == wave(u, v, t, st).max(), "direction symmetry"
    shear = np.where(ZG > 4000, 0.1, 10.0)
    assert wave(shear, v, t, st)[ZG > 4750].max() == 0, "critical level absorbs"
    rr = np.full(ZG.size, 5.0) + 0.5 * np.sin(ZG / 1000)
    r = residual(rr, np.ones(ZG.size))
    assert abs(np.nanstd(r[JB]) - 0.5 / np.sqrt(2)) < 0.08
    print("self-check ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "run"])
    ap.add_argument("--tag", default="dev")
    ap.add_argument("--n-each", type=int, default=20)
    ap.add_argument("--variants", nargs="*")
    ap.add_argument("--sd-mtn", type=float, default=250.0)  # sensitivity only; the verdict uses 250
    a = ap.parse_args()
    _check() if a.cmd == "check" else run(a)
