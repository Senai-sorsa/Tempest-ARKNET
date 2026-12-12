"""FR-0 (Fixing-realism.md §1, 2026-12-11): flight-realism scorecard. Read-only: it reads a model, cached balloon cases and a
copula, draws members and prints member-vs-truth ratios against pass bands fixed in advance. No model or default changes.

Truth: IGRA balloons at the 44 model heights, paired with HRES at the nearest store point (modeF_balloons.cases). Year 2021
only (the Mode F validation year; 2022 balloons are the gated test year there, so they are never read here). Holdout
stations are not in data/igra_heights.

    python scripts/flight_realism_card.py build --year 2021                   # cache cases once -> results/realism/cases_2021.npz
    python scripts/flight_realism_card.py card --tag base_s0 --seed 0         # card for the shipped copula draw
    python scripts/flight_realism_card.py card --tag indep --draw indep        # reference defect: independent columns
    python scripts/flight_realism_card.py card --tag dev --light               # dev only: the few cases in the train rows

Metrics (by band 0-1 / 1-5 / 5-12 / 12-18 km, and for groups all / day / night / trop / mid / polar):
  shear |dV| over dz = 50, 250, 500, 1000, 2000 m at p50 / p90 / p99 (ratio), structure functions D(dz) of u, v, T (ratio),
  kurtosis of du and the top-10 % share of dV^2 (ratio), u'-v' correlation of the dz differences (difference),
  Ri < 0.25 and < 1 shares, superadiabatic and inversion shares, lapse p10 / p50 / p90 in 1-5 km (ratio or difference),
  10 m -> 1 km turning by hemisphere (difference, deg), tropopause height p50 (difference, m), jet core speed p50 / p90 (ratio)
  and height p50 (difference), 4 km lag correlation of the residual (difference), q-alpha proxy rho V^2 |dV/dz| over 8-14 km
  p50 / p90 / p99 (ratio). Members use the truth's missing-level mask, so both sides see the same levels.
Pass bands (set before any run): ratios in [0.9, 1.1] (p99 shear [0.85, 1.15]); correlations +-0.05; turning +-5 deg;
heights +-250 m; lapse percentiles +-0.5 K/km.
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]

from tempest.forecast import modeF_global as mf                    # noqa: E402
from tempest.forecast import modeF_global_eval as ev               # noqa: E402
from tempest.profiles.to_heights import HEIGHTS                    # noqa: E402

H = np.asarray(HEIGHTS, float)
NH = len(H)
OUT = os.path.join(ROOT, "results", "realism")
BANDS = {"0-1km": (0, 1000), "1-5km": (1000, 5000), "5-12km": (5000, 12000), "12-18km": (12000, 18001)}
DZS = (50, 250, 500, 1000, 2000)
G, CP = 9.80665, 1004.0


def pairs(dz):
    """level index pairs (i, j) with H[j] - H[i] == dz, and their mid heights."""
    p = [(i, j) for i in range(NH) for j in range(i + 1, NH) if abs(H[j] - H[i] - dz) < 1e-3]
    i, j = (np.array(a, int) for a in zip(*p))
    return i, j, (H[i] + H[j]) / 2


def _band(mid, b):
    lo, hi = BANDS[b]
    return (mid >= lo) & (mid < hi)


def _q(x, q):
    x = x[np.isfinite(x)]
    return float(np.percentile(x, q)) if len(x) > 20 else np.nan


def _share(x, cond):
    x = x[np.isfinite(x)]
    return float(cond(x).mean()) if len(x) > 20 else np.nan


def _kurt(x):
    x = x[np.isfinite(x)]
    if len(x) < 50:
        return np.nan
    x = x - x.mean()
    return float((x ** 4).mean() / (x ** 2).mean() ** 2)


def metrics(U, V, T, R, lat):
    """U, V, T (n, 44) absolute (NaN = missing), R dict u/T -> residual (n, 44), lat (n,) -> {(name, band): value}."""
    out = {}
    for dz in DZS:
        i, j, mid = pairs(dz)
        du, dv, dT = U[:, j] - U[:, i], V[:, j] - V[:, i], T[:, j] - T[:, i]
        s = np.hypot(du, dv)
        for b in BANDS:
            k = _band(mid, b)
            if not k.any():
                continue
            S, uu, vv, tt = s[:, k].ravel(), du[:, k].ravel(), dv[:, k].ravel(), dT[:, k].ravel()
            for q in (50, 90, 99):
                out[(f"shear{dz}_p{q}", b)] = _q(S, q)
            out[(f"Du{dz}", b)] = float(np.nanmean(uu ** 2))
            out[(f"Dv{dz}", b)] = float(np.nanmean(vv ** 2))
            out[(f"DT{dz}", b)] = float(np.nanmean(tt ** 2))
            out[(f"kurt_du{dz}", b)] = _kurt(uu)
            e = S[np.isfinite(S)] ** 2
            if len(e) > 50:
                out[(f"top10_dV2_{dz}", b)] = float(np.sort(e)[-max(1, len(e) // 10):].sum() / e.sum())
            ok = np.isfinite(uu) & np.isfinite(vv)
            if ok.sum() > 50:
                out[(f"corr_dudv{dz}", b)] = float(np.corrcoef(uu[ok], vv[ok])[0, 1])
            # stability over this layer: N^2 ~ g/T (dT/dz + g/cp), Ri = N^2 / S^2 (dry; no moisture)
            if dz in (250, 500):
                Tm = (T[:, j] + T[:, i])[:, k].ravel() / 2
                n2 = G / Tm * (tt / dz + G / CP)
                ri = n2 / np.maximum((S / dz) ** 2, 1e-10)
                out[(f"Ri<0.25_{dz}", b)] = _share(ri, lambda x: x < 0.25)
                out[(f"Ri<1_{dz}", b)] = _share(ri, lambda x: x < 1)
                lapse = -tt / dz * 1000                                  # K/km
                out[(f"superadiab_{dz}", b)] = _share(lapse, lambda x: x > 9.8)
                out[(f"inversion_{dz}", b)] = _share(lapse, lambda x: x < 0)
                if b == "1-5km":
                    for q in (10, 50, 90):
                        out[(f"lapse{dz}_p{q}", b)] = _q(lapse, q)
    # turning 10 m -> 1 km (deg, positive = veering clockwise), by hemisphere
    a0, a1 = H.tolist().index(10.0), H.tolist().index(1000.0)
    d = np.degrees(np.arctan2(U[:, a0] * V[:, a1] - V[:, a0] * U[:, a1], U[:, a0] * U[:, a1] + V[:, a0] * V[:, a1]))
    d = -d                                                                # math angle (ccw) -> veering (cw) positive
    for hem, k in (("NH", lat >= 0), ("SH", lat < 0)):
        x = d[k & (np.hypot(U[:, a0], V[:, a0]) > 2)]
        out[(f"turning_{hem}", "0-1km")] = float(np.nanmedian(x)) if np.isfinite(x).sum() > 20 else np.nan
    # tropopause: lowest level >= 5 km where the lapse over the next 2 km stays <= 2 K/km (simplified WMO)
    i, j, _ = pairs(2000)
    lap2 = -(T[:, j] - T[:, i]) / 2.0
    ok = (H[i] >= 5000) & (H[j] <= 18000)
    tp = np.where(lap2[:, ok] <= 2, 1, 0)
    has = tp.any(1) & np.isfinite(lap2[:, ok]).all(1)
    th = H[i[ok]][np.argmax(tp, 1)]
    out[("tropo_h_p50", "5-18km")] = float(np.median(th[has])) if has.sum() > 20 else np.nan
    # jet core 5-18 km
    jk = (H >= 5000) & (H <= 18000)
    sp = np.hypot(U[:, jk], V[:, jk])
    okj = np.isfinite(sp).all(1)
    if okj.sum() > 20:
        out[("jet_speed_p50", "5-18km")] = float(np.median(sp[okj].max(1)))
        out[("jet_speed_p90", "5-18km")] = float(np.percentile(sp[okj].max(1), 90))
        out[("jet_h_p50", "5-18km")] = float(np.median(H[jk][sp[okj].argmax(1)]))
    # 4 km lag correlation of the residual (x - fc), u and T, base heights in each band
    for v, X in R.items():
        for b in ("1-5km", "5-12km"):
            cs = []
            for a in np.flatnonzero(_band(H, b)):
                z = H.tolist().index(H[a] + 4000) if H[a] + 4000 in H else None
                if z is None:
                    continue
                ok = np.isfinite(X[:, a]) & np.isfinite(X[:, z])
                if ok.sum() > 50:
                    cs.append(np.corrcoef(X[ok, a], X[ok, z])[0, 1])
            out[(f"lag4km_{v}", b)] = float(np.mean(cs)) if cs else np.nan
    # q-alpha proxy rho V^2 |dV/dz| over 1 km, 8-14 km (rho: scale-height 8.5 km atmosphere)
    i, j, mid = pairs(1000)
    k = (mid >= 8000) & (mid <= 14000)
    Vm = np.hypot((U[:, i] + U[:, j]) / 2, (V[:, i] + V[:, j]) / 2)[:, k]
    dV = np.hypot(U[:, j] - U[:, i], V[:, j] - V[:, i])[:, k]
    qa = 1.225 * np.exp(-mid[k] / 8500.0) * Vm ** 2 * dV / 1000.0
    qmax = np.nanmax(np.where(np.isfinite(qa), qa, -np.inf), 1)
    qmax = qmax[np.isfinite(qmax)]
    for q in (50, 90, 99):
        out[(f"qalpha_p{q}", "8-14km")] = float(np.percentile(qmax, q)) if len(qmax) > 20 else np.nan
    return out


DIFF = {"corr_dudv": 0.05, "lag4km": 0.05, "turning": 5.0, "tropo_h": 250.0, "jet_h": 250.0, "lapse": 0.5}


def band_rule(name):
    """-> ('diff', tol) or ('ratio', lo, hi)."""
    for p, tol in DIFF.items():
        if name.startswith(p):
            return ("diff", tol)
    if name.startswith("shear") and name.endswith("p99"):
        return ("ratio", 0.85, 1.15)
    return ("ratio", 0.9, 1.1)


def compare(mem, tru):
    rows = []
    for key, t in tru.items():
        m = mem.get(key, np.nan)
        rule = band_rule(key[0])
        if rule[0] == "diff":
            val = m - t
            ok = abs(val) <= rule[1]
        else:
            val = m / t if t not in (0, np.nan) and np.isfinite(t) and t != 0 else np.nan
            ok = rule[1] <= val <= rule[2]
        rows.append(dict(metric=key[0], band=key[1], truth=t, member=m, kind=rule[0], value=val,
                         inside=bool(ok) if np.isfinite(val) else None))
    return rows


# ---------------------------------------------------------------- cases and members

def build(year):
    if year != 2021:
        raise SystemExit("cases are built for 2021 only (2022 balloons are the gated test year; 2023+ never here)")
    path = os.path.join(OUT, f"cases_{year}.npz")
    if os.path.exists(path):
        raise SystemExit(f"{path} exists: never overwritten")
    import modeF_balloons as B
    os.makedirs(OUT, exist_ok=True)
    r = B.cases(year)
    np.savez(path, **{k: np.asarray(v) for k, v in r.items()})
    print(f"{path}: {len(r['lat'])} cases, {len(np.unique(r['station']))} stations")


def light_cases():
    """dev only: the 2021 rows of the train-row file that fall on a balloon hour at a comparison station."""
    from earthgram_global import load_station
    from tempest.geo import global_store as gs
    import modeF_balloons as B
    z = np.load(os.path.join(ROOT, "data", "train", "mfg_rows_p100.npz"))
    k = np.flatnonzero(z["year"] == 2021)
    lat, lon, val = z["lat"][k], z["lon"][k], z["valid"][k]
    pts, st = gs.points(gs.STORE), pd.read_csv(B.STATIONS)
    parts = []
    for s in st.itertuples():
        t, _, _, _, p = load_station(os.path.join(ROOT, "data", "igra_heights", f"{s.station}.npz"))
        m = t.year == 2021
        hr, first = np.unique(np.asarray(t[m].round("h"), "datetime64[h]"), return_index=True)
        q = B.nearest(pts, s.lat, s.lon)
        sel = np.flatnonzero((np.abs(lat - pts["lat"][q]) < 1e-4) & (np.abs(lon - pts["lon"][q]) < 1e-4) & np.isin(val, hr))
        if not len(sel):
            continue
        jj = np.searchsorted(hr, val[sel])
        parts.append(dict(fc=z["fc"][k[sel]], lead_h=z["lead_h"][k[sel]], valid=val[sel], lat=lat[sel], lon=lon[sel],
                          oro=z["oro"][k[sel]], station=np.full(len(sel), s.station),
                          **{f"obs_{v}": p[v][m][first][jj] for v in ("u", "v", "T")}))
    return {key: np.concatenate([q[key] for q in parts]) for key in parts[0]}


def draws(ck, r, kind, m, seed, C):
    """members (n, m, D) of the full profile: fc + mu + sd z."""
    mu, sd = mf.predict(ck, mf.inputs(r))
    rng = np.random.default_rng(seed)
    n, D = mu.shape
    if kind == "fc":
        return (r["fc"] + mu)[:, None]
    if kind == "indep":
        z = rng.standard_normal((n, m, D)).astype(np.float32)
    else:
        lb = ev.lead_bin_index(np.round(r["lead_h"] / 24.0).astype(int))
        z = ev.correlated_normals(C, lb, m, rng)
    return r["fc"][:, None] + mu[:, None] + sd[:, None] * z


def joint_scores(x, obs, fc, mask, chunk=500):
    """energy score (u, v, T residuals standardised per column by the truth sd, missing levels dropped) and variogram
    score p = 0.5 (per variable, every second height). Lower is better."""
    cols = {v: ev.var_cols(v) for v in ("u", "v", "T")}
    y = np.concatenate([obs[v] - fc[:, c] for v, c in cols.items()], 1)
    xr = np.concatenate([x[:, :, c] - fc[:, None, c] for c in cols.values()], 2)
    mk = np.tile(mask, 3)
    sd = np.nanstd(np.where(mk, y, np.nan), 0)
    sd = np.where(np.isfinite(sd) & (sd > 0), sd, 1.0)
    y, xr = np.where(mk, y / sd, 0.0), np.where(mk[:, None], xr / sd, 0.0)
    es, vs = [], []
    sub = np.arange(0, NH, 2)
    for i in range(0, len(y), chunk):
        a, b = xr[i:i + chunk], y[i:i + chunk]
        t1 = np.linalg.norm(a - b[:, None], axis=2).mean(1)
        t2 = np.linalg.norm(a[:, :, None] - a[:, None], axis=3).mean((1, 2))
        es.append(t1 - 0.5 * t2)
        v_ = 0.0
        for k in range(3):
            cc = k * NH + sub
            ya, xa = b[:, cc], a[:, :, cc]
            ok = mk[i:i + chunk][:, cc]
            ob = np.abs(ya[:, :, None] - ya[:, None]) ** 0.5
            ex = (np.abs(xa[:, :, :, None] - xa[:, :, None]) ** 0.5).mean(1)
            w = ok[:, :, None] & ok[:, None]
            v_ = v_ + np.where(w, (ob - ex) ** 2, 0).sum((1, 2))
        vs.append(v_)
    return {"energy_score": float(np.concatenate(es).mean()), "variogram_score": float(np.concatenate(vs).mean())}


def pava(y, w):
    """weighted pool-adjacent-violators: non-decreasing fit of y (k,) with weights w; block means keep sum(w*y)."""
    v, ww, n = [], [], []
    for yi, wi in zip(y, w):
        v.append(yi); ww.append(wi); n.append(1)
        while len(v) > 1 and v[-2] > v[-1]:
            wt = ww[-2] + ww[-1]
            v[-2] = (ww[-2] * v[-2] + ww[-1] * v[-1]) / wt; ww[-2] = wt; n[-2] += n[-1]
            v.pop(); ww.pop(); n.pop()
    return np.repeat(v, n)


def adjust(x, cT, mode, sun_up, cap=None, cap_zmin=0.0, cap_zmax=np.inf):
    """R3-S1 (c) dry convective adjustment of member T (opt-in --adjust): theta = T + g/cp z made non-decreasing with
    height by weighted PAVA (weights = layer thickness, so the layer-mean theta is kept). a0 everywhere; a1 not inside
    a sunlit surface CBL (levels below the member's own parcel zi, theta >= theta(10 m) + 0.5 K); a2 only lapse beyond
    9.8 + 2 K/km; a3 = a1 + a2. cap (K/km, optional) replaces the mode's lapse limit: below 9.77 the pooled layers end
    slightly stable (N^2 > 0) instead of neutral. x (n, m, D) -> adjusted copy; returns (x, columns changed)."""
    tol = 2e-3 if mode in ("a2", "a3") else 0.0
    if cap is not None:
        tol = cap / 1000.0 - G / CP                                     # theta + tol z non-decreasing <=> lapse <= cap
    base = 2e-3 if mode in ("a2", "a3") else 0.0
    tz = np.where((H[1:] > cap_zmin) & (H[1:] <= cap_zmax), tol, base)  # limit per layer; cap only in (cap_zmin, cap_zmax] (m)
    off = np.r_[0.0, np.cumsum(tz * np.diff(H))]                        # theta + off non-decreasing <=> layer lapse <= limit
    w = np.gradient(H)
    th = x[:, :, cT].astype(np.float64) + G / CP * H
    thp = th + off
    k0 = np.zeros(th.shape[:2], int)
    if mode in ("a1", "a3"):
        above = th >= th[:, :, :1] + 0.5
        k0 = np.where(above.any(2), above.argmax(2), NH)
        k0 = np.where(sun_up[:, None], k0, 0)
    bad = np.zeros(th.shape[:2], bool)
    d = np.diff(thp, axis=2) < 0
    for k in np.unique(k0):
        if k < NH - 1:
            sel = k0 == k
            bad[sel] = d[sel][:, k:].any(1)
    out = x.copy()
    for i, j in zip(*np.nonzero(bad)):
        k = k0[i, j]
        thp[i, j, k:] = pava(thp[i, j, k:], w[k:])
    out[:, :, cT] = (thp - off - G / CP * H).astype(x.dtype)
    return out, int(bad.sum())


def groups(r):
    solar = (np.asarray(r["valid"], "datetime64[h]").astype(np.int64) % 24 + np.asarray(r["lon"]) / 15.0) % 24
    al = np.abs(r["lat"])
    return {"all": np.ones(len(al), bool), "day": (solar >= 8) & (solar < 18), "night": (solar < 6) | (solar >= 20),
            "trop": al < 23.5, "mid": (al >= 23.5) & (al < 60), "polar": al >= 60}


def card(g):
    import torch
    out = os.path.join(OUT, f"fr0_{g.tag}")
    if os.path.exists(os.path.join(out, "card.csv")):
        raise SystemExit(f"{out} already holds a card: use a new --tag")
    if g.light:
        r = light_cases()
    else:
        with np.load(g.cases, allow_pickle=True) as z:
            r = {k: z[k] for k in z.files}
    assert np.all(np.asarray(r["valid"], "datetime64[Y]").astype(int) + 1970 == 2021), "card cases must be 2021 only"
    ck = torch.load(g.model, map_location="cpu", weights_only=False)
    if ck.get("clim"):
        raise SystemExit("clim-prior models are not supported here")
    C = np.load(g.copula)["C"]
    x = draws(ck, r, g.draw, g.members, g.seed, C)                     # (n, m, D)
    if g.reorder_w is not None:                                         # R4-S1 balloon-rank reorder (opt-in)
        from tempest.calibrate import balloon_ranks as br
        if g.tmpl == "smooth":                                          # rank by the members' own vertically smoothed profile
            tm, flag = br.smooth_template(x, H, g.smooth_km * 1000.0), np.ones(len(x), np.int8)
        elif g.tmpl == "gauss":                                         # R6-S2 copula map toward IGRA correlations
            alat = np.abs(np.asarray(r["lat"], float))
            band = np.digitize(alat, [23.5, 60.0])
            mon = np.asarray(r["valid"], "datetime64[M]").astype(int) % 12
            seas = (mon % 12 + 1) // 3 % 4 if g.cb_season else np.zeros(len(alat), int)
            grp = band * 10 + seas
            pool, cb = br.Pool(g.before_year), {}
            for gk in np.unique(grp):
                b, sn = divmod(int(gk), 10)
                lo, hi = ((0, 23.5), (23.5, 60), (60, 91))[b]
                months = [mm for mm in range(12) if (mm + 1) // 3 % 4 == sn] if g.cb_season else None
                cb[gk] = br.balloon_corr(pool, lo, hi, months, kind=g.cb_kind, n_stations=g.cb_stations, seed=g.seed, lag_h=g.cb_lag)
                if g.cb_lag_t is not None:                              # T rows/columns from a second lag, then made PSD
                    ct, it = br.balloon_corr(pool, lo, hi, months, kind="diff", n_stations=g.cb_stations, seed=g.seed,
                                             lag_h=g.cb_lag_t), slice(2 * NH, 3 * NH)
                    c = cb[gk].copy(); c[it, :] = ct[it, :]; c[:, it] = ct[:, it]
                    cb[gk] = br.nearest_corr(c)
            tm, flag = br.gauss_template(x, grp, cb, shrink=g.cb_shrink), np.ones(len(x), np.int8)
        else:
            tm, flag = br.templates(br.Pool(g.before_year), np.asarray(r["lat"]), np.asarray(r["lon"]),
                                    np.asarray(r["valid"], "datetime64[h]"), x.mean(1), x.shape[1],
                                    np.random.default_rng(g.seed + 100), analog=g.tmpl == "analog", max_km=g.tmpl_km)
        tm[:, :, np.tile(H > g.tmpl_zmax, 4)] = np.nan                  # above zmax: own order kept
        for vi, v in enumerate(("u", "v", "T", "RH")):                  # variables not reordered keep their own order
            if v[0] not in g.tmpl_vars:
                tm[:, :, vi * NH:(vi + 1) * NH] = np.nan
        x0 = x
        x = br.reorder(x, tm, g.reorder_w)
        print(f"reorder w {g.reorder_w} ({g.tmpl}, vars {g.tmpl_vars}, smooth {g.smooth_km} km, {g.tmpl_km:.0f} km, z <= {g.tmpl_zmax:.0f} m, years < {g.before_year}):"
              f" templates for {int(flag.sum())}/{len(flag)} cases; node marginals identical: {np.array_equal(np.sort(x, 1), np.sort(x0, 1))}")
    cu, cv, cT = (ev.var_cols(v) for v in ("u", "v", "T"))
    if g.adjust is not None:                                            # R3-S1 (c) convective adjustment (opt-in)
        from dp9_thermals_check import solar_elev
        sun = solar_elev(np.asarray(r["valid"], "datetime64[m]"), np.asarray(r["lat"], float), np.asarray(r["lon"], float)) > 0
        T0 = x[:, :, cT].copy()
        x, nb = adjust(x, cT, g.adjust, sun, g.adjust_cap, g.adjust_cap_zmin, g.adjust_cap_zmax)
        print(f"adjust {g.adjust} cap {g.adjust_cap} in {g.adjust_cap_zmin:.0f}-{g.adjust_cap_zmax:.0f} m: {nb}/{x.shape[0] * x.shape[1]} member columns changed, mean |dT| {np.abs(x[:, :, cT] - T0).mean():.4f} K")
    obs = {v: np.asarray(r[f"obs_{v}"], np.float64) for v in ("u", "v", "T")}
    mask = np.isfinite(obs["u"]) & np.isfinite(obs["v"]) & np.isfinite(obs["T"])
    for v in obs:
        obs[v] = np.where(mask, obs[v], np.nan)
    M = x.shape[1]
    fc = {"u": r["fc"][:, cu], "T": r["fc"][:, cT]}
    mem = {v: np.where(mask[:, None], x[:, :, c], np.nan).reshape(-1, NH) for v, c in (("u", cu), ("v", cv), ("T", cT))}
    rows = []
    for gname, k in groups(r).items():
        if k.sum() < 30:
            continue
        km = np.repeat(k, M)
        lat = np.asarray(r["lat"])
        tru = metrics(obs["u"][k], obs["v"][k], obs["T"][k],
                      {v: obs[v][k] - fc[v][k] for v in ("u", "T")}, lat[k])
        mm = metrics(mem["u"][km], mem["v"][km], mem["T"][km],
                     {v: mem[v][km] - np.repeat(fc[v][k], M, 0) for v in ("u", "T")}, np.repeat(lat[k], M))
        for row in compare(mm, tru):
            rows.append(dict(group=gname, n=int(k.sum()), **row))
    for nm, val in joint_scores(x, obs, r["fc"], mask).items():         # lower is better; ratio to nothing, report raw
        rows.append(dict(group="all", n=len(mask), metric=nm, band="0-18km", truth=np.nan, member=val, kind="score",
                         value=val, inside=None))
    df = pd.DataFrame(rows)
    os.makedirs(out, exist_ok=True)
    df.to_csv(os.path.join(out, "card.csv"), index=False)
    a = df[df.group == "all"]
    pd.set_option("display.width", 220, "display.max_rows", 400)
    print(f"FR-0 card {g.tag}: model {os.path.basename(g.model)}, draw {g.draw}, m {M}, seed {g.seed}, cases {len(mask)}")
    print(a[["metric", "band", "truth", "member", "kind", "value", "inside"]].to_string(index=False, float_format="%.4g"))
    print(f"inside band (all): {int(a.inside.fillna(False).sum())}/{int(a.inside.notna().sum())}")


def _selfcheck():
    """the card of the truth against itself is inside every band; a scaled copy moves shear ratios by the scale."""
    rng = np.random.default_rng(0)
    n = 400
    U = np.cumsum(rng.normal(0, 1, (n, NH)), 1)
    V = np.cumsum(rng.normal(0, 1, (n, NH)), 1)
    T = 290 - 6.5e-3 * H[None] + rng.normal(0, 0.5, (n, NH))
    lat = rng.uniform(-80, 80, n)
    a = metrics(U, V, T, {"u": U, "T": T}, lat)
    assert all(r["inside"] in (True, None) for r in compare(a, a))
    b = metrics(1.2 * U, 1.2 * V, T, {"u": U, "T": T}, lat)
    rr = {(r["metric"], r["band"]): r["value"] for r in compare(b, a)}
    assert abs(rr[("shear500_p50", "5-12km")] - 1.2) < 1e-6 and abs(rr[("Du500", "5-12km")] - 1.44) < 1e-6
    # adjust: stable columns untouched, a superadiabatic kink removed with the weighted theta mean kept, a1 spares a sunlit CBL
    y = np.array([1.0, 3.0, 2.0, 2.0, 5.0]); wv = np.array([1.0, 1.0, 2.0, 1.0, 1.0]); f = pava(y, wv)
    assert np.all(np.diff(f) >= 0) and abs((f * wv).sum() - (y * wv).sum()) < 1e-12 and np.allclose(f, [1, 9 / 4, 9 / 4, 9 / 4, 5])
    cT = np.arange(NH)
    xs = (300.0 + 4e-3 * H - G / CP * H)[None, None].repeat(2, 1)        # stable: theta rises 4 K/km
    assert np.array_equal(adjust(xs, cT, "a0", np.array([True]))[0], xs)
    xb = xs.copy(); xb[0, 0, 5] += 3.0                                    # warm blob at one level -> superadiabatic above it
    ya, nb = adjust(xb, cT, "a0", np.array([False]))
    tha = ya[0, 0] + G / CP * H
    assert nb == 1 and np.all(np.diff(tha) >= -1e-9) and abs((tha * np.gradient(H)).sum() - ((xb[0, 0] + G / CP * H) * np.gradient(H)).sum()) < 1e-6
    xc = xs.copy(); xc[0, 0, :3] += np.array([2.0, 1.0, 0.0])            # sunlit surface superadiabatic layer, below parcel zi
    assert np.array_equal(adjust(xc, cT, "a1", np.array([True]))[0], xc) and not np.array_equal(adjust(xc, cT, "a0", np.array([True]))[0], xc)
    yc = adjust(xb, cT, "a0", np.array([False]), cap=9.0)[0][0, 0]          # capped: every layer lapse <= 9 K/km afterwards
    assert np.all(-np.diff(yc) / np.diff(H) * 1000 <= 9.0 + 1e-6)
    xh = xs.copy(); hi = np.argmax(H > 3000); xh[0, 0, hi] += 3.0            # blob aloft: cap above 1 km only
    yh = adjust(xh, cT, "a0", np.array([False]), cap=9.0, cap_zmin=1000.0)[0][0, 0]
    lap = -np.diff(yh) / np.diff(H) * 1000
    assert np.all(lap[H[1:] > 1000] <= 9.0 + 1e-6) and np.all(lap <= 1000 * G / CP + 1e-6)
    assert np.allclose(adjust(xb, cT, "a0", np.array([False]), cap=9.0, cap_zmin=0.0)[0], adjust(xb, cT, "a0", np.array([False]), cap=9.0)[0])
    yz = adjust(xh, cT, "a0", np.array([False]), cap=9.0, cap_zmin=1000.0, cap_zmax=2000.0)[0][0, 0]   # cap off at the 3 km blob: dry bound only
    lz = -np.diff(yz) / np.diff(H) * 1000
    assert np.all(lz <= 1000 * G / CP + 1e-6) and np.all(lz[(H[1:] > 1000) & (H[1:] <= 2000)] <= 9.0 + 1e-6)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build")
    b.add_argument("--year", type=int, default=2021)
    c = sp.add_parser("card")
    c.add_argument("--tag", required=True)
    c.add_argument("--model", default=os.path.join(ROOT, "results", "MF_global", "ref_p100.pt"))
    c.add_argument("--cases", default=os.path.join(OUT, "cases_2021.npz"))
    c.add_argument("--copula", default=os.path.join(ROOT, "results", "MF_global", "eval_ref_p100_2021", "copula.npz"))
    c.add_argument("--draw", choices=("copula", "indep", "fc"), default="copula")
    c.add_argument("--members", type=int, default=20)
    c.add_argument("--seed", type=int, default=0)
    c.add_argument("--light", action="store_true", help="dev: train-row cases only")
    c.add_argument("--reorder-w", type=float, default=None, help="R4-S1 balloon-rank reorder, blend weight (1 = plain shuffle)")
    c.add_argument("--tmpl", choices=("analog", "random", "smooth", "gauss"), default="analog")
    c.add_argument("--cb-kind", default="clim", choices=("clim", "diff"), help="gauss template: IGRA anomaly kind")
    c.add_argument("--cb-season", action="store_true", help="gauss template: C_b per season as well as lat band")
    c.add_argument("--cb-stations", type=int, default=40, help="gauss template: IGRA stations per band")
    c.add_argument("--cb-lag", type=int, default=24, help="gauss template, kind diff: lag in hours")
    c.add_argument("--cb-lag-t", type=int, default=None, help="gauss template: separate diff lag (h) for the T block")
    c.add_argument("--cb-shrink", type=float, default=0.0, help="gauss template: blend the map toward identity")
    c.add_argument("--smooth-km", type=float, default=1.0, help="smooth template: Gaussian sigma in height (km)")
    c.add_argument("--tmpl-km", type=float, default=500.0)
    c.add_argument("--tmpl-zmax", type=float, default=18000.0, help="reorder heights <= this only (R5-S1: 2000)")
    c.add_argument("--tmpl-vars", default="uvTR", help="letters of the variables to reorder (u v T R)")
    c.add_argument("--before-year", type=int, default=2021, help="templates from years < this (2021 for the 2021 card)")
    c.add_argument("--adjust", choices=("a0", "a1", "a2", "a3"), default=None, help="R3-S1 dry convective adjustment of member T")
    c.add_argument("--adjust-cap", type=float, default=None, help="with --adjust: lapse limit in K/km (default: the mode's)")
    c.add_argument("--adjust-cap-zmax", type=float, default=float("inf"), help="with --adjust-cap: apply the cap only to layers at or below this height (m)")
    c.add_argument("--adjust-cap-zmin", type=float, default=0.0, help="with --adjust-cap: apply the cap only to layers above this height (m)")
    sp.add_parser("selfcheck")
    g = ap.parse_args()
    if g.cmd == "build":
        build(g.year)
    elif g.cmd == "card":
        card(g)
    else:
        _selfcheck()
        print("selfcheck ok")


if __name__ == "__main__":
    main()
