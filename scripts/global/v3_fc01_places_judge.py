"""V3 fc.01: several places at once (GlobalForecast.sample_places), fit of the tie by distance and the judge with balloons. CPU, month by month.

  fit    ERA5 minus HRES minus the served nets, 0-12 km mean of u, v, T in units of its own spread, at the balloon places; tie per
         distance class -> c exp(-(d/a)^p) per lead group, for each --until year (fit years 2016..until). Checks PLACE_TIE when it is there.
  judge  the real GlobalForecast.sample() (served balloon layers on) for all places with a balloon at that hour, three ways: tied (sample_places),
         one seed for all, separate seeds. Fair CRPS of the difference of the 0-12 km mean between two places. --year 2022 uses the table fitted
         through 2021, --year 2021 the table fitted through 2020.
         RULE (V3_SPRINT_PLAN fc.01): days 7-10, 0-600 km, >= 3 % better than one seed AND than separate seeds, interval below 0, for 2 of u, v, T;
         one place alone unchanged bit for bit.
Intervals: whole valid times and places resampled. The disk cache of sample() is bypassed (the document comes from the archive) and each document is converted once for the three ways; nothing else.
  python scripts/global/v3_fc01_places_judge.py fit --until 2020 2021 --out OUT.json
  python scripts/global/v3_fc01_places_judge.py judge --year 2022 --out OUT.json"""
import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from tempest.forecast import modeF_global as mf
from tempest.geo import global_store as gs, holdout
from tempest.output import global_forecast as G
from tempest.profiles.to_heights import HEIGHTS, PROFILE

BUNDLE = "models/global/modeF_v2_full"
H = np.asarray(HEIGHTS, float)
LOW = np.flatnonzero(H <= 12000)
GW = np.gradient(H)[LOW]
V = ("u", "v", "T")
COL = {v: PROFILE.index(v) * len(H) + LOW for v in V}
MAXD = dict(u=40.0, v=40.0, T=20.0)                        # a balloon further than this from ERA5 is a bad record (as the offline check)
GROUPS = {"d1-3": (1, 3), "d4-6": (4, 6), "d7-10": (7, 10)}
EDGES = np.array([0, 50, 100, 200, 300, 450, 600, 800, 1000, 1300, 1600, 2000, 2500.0])


def peak_gb():
    """Peak RAM of this process (Windows and Linux)."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes as w
        class P(ctypes.Structure):
            _fields_ = [("cb", w.DWORD), ("faults", w.DWORD)] + [(k, ctypes.c_size_t) for k in ("peak", "ws", "a", "b", "c", "d", "pf", "ppf")]
        p = P(); p.cb = ctypes.sizeof(P)
        k = ctypes.WinDLL("kernel32"); k.GetCurrentProcess.restype = w.HANDLE
        f = ctypes.WinDLL("psapi").GetProcessMemoryInfo; f.argtypes = [w.HANDLE, ctypes.POINTER(P), w.DWORD]
        return p.peak / 2 ** 30 if f(k.GetCurrentProcess(), ctypes.byref(p), p.cb) else None
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20


def places():
    """Store points with a balloon file, without the held-out stations -> (store index, station ids)."""
    pts = gs.points(gs.STORE)
    with np.load(os.path.join(gs.HRES, "points.npz")) as d:
        ids, held = d["igra"].astype(str), set(d["held_igra"].astype(str).tolist())
    i = np.array([k for k, s in enumerate(ids) if s and s not in held and os.path.exists(f"data/igra_heights/{s}.npz")])
    holdout.check(pts["lat"][i], pts["lon"][i], what="fc.01 places")
    return {k: v[i] for k, v in pts.items()}, i, ids[i]


def cut(path, code, idx, skip=()):
    """One month of a store at the points idx only, decoded; array by array, so that the full month is never held."""
    out = {}
    with np.load(path) as d:
        code = code or gs._code(d)
        for k in d.files:
            if k == "code" or k in skip:
                continue
            x = d[k]
            if k in code:
                s, o = code[k]
                x = x[..., idx].astype(np.float32) * np.float32(s) + np.float32(o)
            out[k] = x
    return out


def hres(ym, idx):
    h = cut(os.path.join(gs.HRES, f"{ym}.npz"), None, idx)
    holdout.check(times=h["valid"], what=f"HRES month {ym}", max_year=2022)
    return h


def era5(ym, pts, idx, oro, t):
    """ERA5 profiles (t, place, D) at the valid times t."""
    from tempest.ingest.fetch_global import CODE
    e = cut(os.path.join(gs.STORE, f"{ym[:4]}-{ym[4:]}.npz"), CODE, idx)
    holdout.check(times=e["valid_time"], what=f"ERA5 month {ym}", max_year=2022)
    e["r"] = np.maximum(e["r"], 0)
    ev = np.asarray(e["valid_time"], "datetime64[h]")
    j = np.array([int(np.flatnonzero(ev == x)[0]) if (ev == x).any() else -1 for x in t])
    if (j < 0).any():
        raise SystemExit(f"{ym}: ERA5 has no row at {t[j < 0]}")
    p, _ = gs.profiles(e, pts, t=j, oro_m=oro)
    return np.concatenate([p[v] for v in PROFILE], -1)


def geometry(lat, lon, dmax=EDGES[-1]):
    d = G.place_km(lat, lon)
    i, j = np.triu_indices(len(lat), 1)
    k = d[i, j] < dmax
    return i[k], j[k], d[i, j][k]


def tie_curve(d, c, a, p):
    return c * np.exp(-(d / a) ** p)


def fit_step(a, gf):
    from scipy.optimize import least_squares
    from tempest.geo.statics import statics
    pts, idx, _ = places()
    oro = statics(pts["lat"], pts["lon"])["oro_m"]
    I, J, dist = geometry(pts["lat"], pts["lon"])
    b = np.digitize(dist, EDGES) - 1
    nb, C = len(EDGES) - 1, [L @ L.T for L in gf.chol]
    S = {}                                                 # (year, group, variable) -> sums per distance class: ab, (a2 + b2) / 2, n
    for y in range(a.first, max(a.until) + 1):
        for mo in a.months:
            ym, t0 = f"{y}{mo:02d}", time.time()
            h = hres(ym, idx)
            m, _ = mf.hres_month(h, pts, gf.r_mixed)
            valid = np.asarray(h["valid"], "datetime64[h]")
            t = np.unique(valid)
            ob = era5(ym, pts, idx, oro, t)
            for r in range(len(valid)):
                L = int(h["lead_h"][r])
                g = [k for k, (lo, hi) in GROUPS.items() if lo <= round(L / 24) <= hi]
                if not g or L % 24 > 6:                    # one run per day of lead
                    continue
                fc, _ = gs.profiles(m, pts, t=slice(r, r + 1), oro_m=oro)
                fc = np.concatenate([fc[v][0] for v in PROFILE], -1).astype(np.float32)
                ok = np.isfinite(fc).all(1)
                X = mf.inputs(dict(fc=np.nan_to_num(fc), lat=pts["lat"], lon=pts["lon"], oro=oro, valid=np.full(len(fc), valid[r]), lead_h=np.full(len(fc), L)))
                x = ((X - gf.xm) / gf.xs).astype(np.float32)
                o = np.stack([s.run(None, {"x": x})[0] for s in [gf.sess, *gf.members]])
                mu, sd = o[..., :mf.D] * gf.ys, np.exp(np.clip(o[..., mf.D:], -7, 5)) * gf.ys
                mu, sd = mu.mean(0), np.sqrt((sd ** 2).mean(0) + mu.var(0))
                res = ob[int(np.searchsorted(t, valid[r]))] - fc - mu
                w = GW / GW.sum()
                K = C[1 + list(GROUPS).index(g[0])]
                for v in V:
                    q = sd[:, COL[v]] * w
                    z = res[:, COL[v]] @ w / np.sqrt(np.einsum("ni,ij,nj->n", q, K[np.ix_(COL[v], COL[v])], q))
                    f = np.isfinite(z) & ok
                    f = f[I] & f[J]
                    za, zb, bb = z[I][f], z[J][f], b[f]
                    s = S.setdefault((y, g[0], v), np.zeros((3, nb)))
                    s += np.stack([np.bincount(bb, q_, nb) for q_ in (za * zb, .5 * (za ** 2 + zb ** 2), np.ones(len(za)))])
            print(ym, f"{time.time() - t0:.1f} s, peak {peak_gb():.2f} GB", flush=True)
    dm = np.array([dist[b == k].mean() if (b == k).any() else np.nan for k in range(nb)])
    out = {}
    for u in a.until:
        tab = {}
        for g in GROUPS:
            tv = {v: sum(S[(y, g, v)] for y in range(a.first, u + 1)) for v in V}
            tie = np.array([tv[v][0] / np.maximum(tv[v][1], 1e-9) for v in V])
            n, k = tv["u"][2], tv["u"][2] > 0
            k &= dm < 1300                                 # every class counts the same; past this the ties are near 0 or below, which the curve cannot follow
            f = least_squares(lambda q: tie_curve(dm[k], *q) - tie[:, k].mean(0), [.95, 700., 1.3], bounds=([0, 50, .3], [.995, 5000, 2]))
            tab[g] = dict(c=round(float(f.x[0]), 3), a_km=round(float(f.x[1]), 0), p=round(float(f.x[2]), 2), km=dm.round(0).tolist(),
                          tie={v: tie[i].round(3).tolist() for i, v in enumerate(V)}, fitted=tie_curve(dm, *f.x).round(3).tolist(), pairs=n.tolist())
            print(f"{a.first}-{u} {g}: c {f.x[0]:.3f} a {f.x[1]:.0f} km p {f.x[2]:.2f}\n   km     {dm.round(0)}\n   mean   {tie.mean(0).round(2)}\n   fitted {tie_curve(dm, *f.x).round(2)}"
                  + "".join(f"\n   {v}      {tie[i].round(2)}" for i, v in enumerate(V)), flush=True)
        have = getattr(G, "PLACE_TIE", {}).get(f"{a.first}-{u}")
        if have:
            q = np.array([[tab[g]["c"], tab[g]["a_km"], tab[g]["p"]] for g in GROUPS])
            gap = max(float(np.abs(tie_curve(dm, *q[i]) - tie_curve(dm, *have[i])).max()) for i in range(3))
            tab["largest_gap_to_PLACE_TIE"] = round(gap, 4)
            print(f"   largest gap to the table in global_forecast.py: {gap:.4f}")
        out[f"{a.first}-{u}"] = tab
    return dict(step="fit", months=a.months, places=len(idx), tables=out, sums={f"{y} {g} {v}": s.tolist() for (y, g, v), s in S.items()})


# ------------------------------------------------------------------------------------------------------------------- judge

def doc_of(h, r, p, mixed):
    """HRES record r at place p as the Open-Meteo document sample() reads (tests/test_global_forecast.om_doc)."""
    lev = np.asarray(h["level"], float)
    t = h["t"][r, :, p].astype(float)
    rh = gs.q_to_rh(h["q"][r, :, p], t, lev, mixed=mixed)
    H_ = {"time": [str(np.datetime64(h["valid"][r], "h")) + ":00"]}
    ws = lambda a, b: (float(np.hypot(a, b)), float(np.degrees(np.arctan2(-a, -b)) % 360))
    for k, L in enumerate(lev.astype(int)):
        s, d = ws(h["u"][r, k, p], h["v"][r, k, p])
        H_[f"temperature_{L}hPa"], H_[f"relative_humidity_{L}hPa"] = [float(t[k] - 273.15)], [float(rh[k])]
        H_[f"wind_speed_{L}hPa"], H_[f"wind_direction_{L}hPa"] = [s], [d]
        H_[f"geopotential_height_{L}hPa"] = [float(h["z"][r, k, p] / 9.80665)]
    s, d = ws(h["u10"][r, p], h["v10"][r, p])
    H_.update(temperature_2m=[float(h["t2m"][r, p] - 273.15)], wind_speed_10m=[s], wind_direction_10m=[d], surface_pressure=[float(h["sp"][r, p] / 100)])
    start = np.datetime64(h["valid"][r], "s") - np.timedelta64(int(h["lead_h"][r]), "h")
    return {"hourly": H_, "tempest_run_start": int(start.astype("datetime64[s]").astype(int))}


def read_balloons(ids, year):
    """Per station: time, elev, u, v, T of that year's launches (each file is read once)."""
    from tempest.ingest.igra_to_heights import load
    out = []
    for s in ids:
        q = load(f"data/igra_heights/{s}.npz")
        tm = np.asarray(q["time"]).astype("datetime64[h]")
        f = tm.astype("datetime64[Y]").astype(int) + 1970 == year
        out.append(dict(time=tm[f], elev=np.asarray(q["elev"])[f], **{v: q[v][f, :len(H)] for v in V}))
    return out


def balloons(bank, oro, t, era):
    """(t, place, 3, low heights): u, v, T of the balloon within 1 h, heights above the grid ground, NaN where it has none (offline rules)."""
    o = np.full((len(t), len(bank), 3, len(LOW)), np.nan, np.float32)
    for p, q in enumerate(bank):
        tm = q["time"]
        for i, w in enumerate(t):
            if not len(tm):
                break
            k = int(np.argmin(np.abs((tm - w).astype(int))))
            dz = float(q["elev"][k]) - float(oro[p])
            if abs(int((tm[k] - w).astype(int))) > 1 or not abs(dz) <= 150:
                continue
            for n, c in enumerate(V):
                x = np.asarray(q[c][k], float)
                f = np.isfinite(x)
                if f.sum() < 5:
                    continue
                hh = H[LOW] - dz
                y = np.interp(hh, H[f], x[f], left=np.nan, right=np.nan)
                y[np.abs(H[f][None] - hh[:, None]).min(1) > np.maximum(300, .1 * hh)] = np.nan
                if dz > 0:
                    y[H[LOW] < dz + 10] = np.nan
                y[np.abs(y - era[i, p, COL[c]]) > MAXD[c]] = np.nan
                o[i, p, n] = y
    return o


def fair_crps(x, y):
    """x (pairs, members), y (pairs,) -> fair CRPS."""
    n = x.shape[1]
    s = np.sort(x, 1)
    return np.abs(x - y[:, None]).mean(1) - (s * (2 * np.arange(1, n + 1) - n - 1)).sum(1) / (n * (n - 1))


def judge_step(a, gf):
    from tempest.geo.statics import statics
    fit_years = f"2016-{a.year - 1}"
    table = G.PLACE_TIE[fit_years]
    pts, idx, ids = places()
    oro = statics(pts["lat"], pts["lon"])["oro_m"]
    lat, lon = pts["lat"], pts["lon"]
    I, J, dist = geometry(lat, lon, 1500.0)
    box = {}
    G._cached = lambda la, lo, day, el, now, fetch: (box[(round(la, 4), round(lo, 4))], None)     # the archive document instead of network and disk
    real, memo = G.profile_from_doc, {}

    def once(doc, *q):                                     # the three ways read the same document: convert it once
        if id(doc) not in memo:
            memo[id(doc)] = real(doc, *q)
        return memo[id(doc)]
    G.profile_from_doc = once
    bank = read_balloons(ids, a.year)
    R, same_bits, first_same, runs, calls = [], True, True, {}, 0
    for mo in a.months:
        ym, t0 = f"{a.year}{mo:02d}", time.time()
        h = hres(ym, idx)
        valid = np.asarray(h["valid"], "datetime64[h]")
        t = np.unique(valid)
        t = t[np.isin(t.astype(int) % 24, (0, 12))]
        if not len(t):
            continue
        era = era5(ym, pts, idx, oro, t)
        ob = balloons(bank, oro, t, era)
        for r in range(len(valid)):
            L, i = int(h["lead_h"][r]), np.flatnonzero(t == valid[r])
            if not len(i) or L not in a.leads:
                continue
            o = ob[i[0]]
            cover = ((np.isfinite(o) * GW).sum(-1) >= .8 * GW.sum()).any(-1)
            top = h["z"][r, np.argmin(h["level"])] / 9.80665 - oro                                 # sample() refuses places where 50 hPa is below 18 km
            use = np.flatnonzero(cover & (top > H[-1]) & np.isfinite(top))
            pr = np.isin(I, use) & np.isin(J, use)
            if not pr.any():
                continue
            box.clear(); memo.clear()
            box.update({(round(float(lat[p]), 4), round(float(lon[p]), 4)): doc_of(h, r, p, gf.r_mixed) for p in use})
            when, now, seed = str(valid[r]) + ":00", str(valid[r]) + ":00", 1000 * int(valid[r].astype(int)) + L
            tied, info = gf.sample_places(lat[use], lon[use], when, n=a.n, seed=seed, now=now, tie=table)
            one = np.stack([gf.sample(lat[p], lon[p], when, n=a.n, seed=seed, now=now)[0] for p in use])
            sep = np.stack([gf.sample(lat[p], lon[p], when, n=a.n, seed=(seed, 7, int(p)), now=now)[0] for p in use])
            calls += 3 * len(use)
            first_same &= np.array_equal(tied[0], one[0])
            same_bits &= np.array_equal(gf.sample_places(lat[use[-1:]], lon[use[-1:]], when, n=a.n, seed=seed, now=now, tie=table)[0][0], one[-1])
            at = np.full(len(idx), -1); at[use] = np.arange(len(use))
            ii, jj = I[pr], J[pr]
            for k, v in enumerate(V):
                both = np.isfinite(o[ii, k]) & np.isfinite(o[jj, k])
                f = (both * GW).sum(1) >= .8 * GW.sum()
                w = both[f] * GW; w = (w / w.sum(1, keepdims=True)).astype(np.float32)
                y = (np.nan_to_num(o[jj[f], k] - o[ii[f], k]) * w).sum(1)
                cr = []
                for x in (tied, one, sep):
                    s = x[:, :, COL[v]]
                    cr.append(np.concatenate([fair_crps(np.einsum("pnh,ph->pn", s[at[jj[f][q:q + 512]]] - s[at[ii[f][q:q + 512]]], w[q:q + 512]), y[q:q + 512])
                                              for q in range(0, len(y), 512)] or [np.empty(0)]))
                R.append(np.column_stack([np.full(len(y), int(valid[r].astype(int))), np.full(len(y), L), np.full(len(y), k), ii[f], jj[f], dist[pr][f], *cr]))
        runs[ym] = round(time.time() - t0, 1)
        print(ym, f"{runs[ym]} s, {calls} sample() calls so far, peak {peak_gb():.2f} GB", flush=True)
    R = np.concatenate(R)
    rng, NB = np.random.default_rng(0), 1000
    out = {}
    for g, (lo, hi) in GROUPS.items():
        for d0, d1 in ((0, 300), (300, 600), (0, 600), (600, 1000), (1000, 1500)):
            for k, v in enumerate(V):
                q = R[(R[:, 2] == k) & (R[:, 5] >= d0) & (R[:, 5] < d1) & (np.round(R[:, 1] / 24) >= lo) & (np.round(R[:, 1] / 24) <= hi)]
                nt = len(np.unique(q[:, [0, 3, 4]], axis=0)) if len(q) else 0
                if nt < 30:
                    continue
                tu, ti = np.unique(q[:, 0], return_inverse=True)
                i1, i2 = q[:, 3].astype(int), q[:, 4].astype(int)
                m = {}
                bs = {"one_seed": [], "separate": []}
                for _ in range(NB):
                    w = np.bincount(rng.integers(len(tu), size=len(tu)), minlength=len(tu))[ti] * (wp := np.bincount(rng.integers(len(idx), size=len(idx)), minlength=len(idx)))[i1] * wp[i2]
                    if w.sum():
                        c = w @ q[:, 6:9]
                        bs["one_seed"].append(c[0] / c[1]); bs["separate"].append(c[0] / c[2])
                for z, nm in ((7, "one_seed"), (8, "separate")):
                    m["vs_" + nm] = dict(pct=round(100 * (q[:, 6].sum() / q[:, z].sum() - 1), 2), ci=(100 * (np.quantile(bs[nm], [.025, .975]) - 1)).round(2).tolist())
                out[f"{g} {d0}-{d1} km {v}"] = dict(pair_times=nt, dates=len(tu), pairs=len(np.unique(q[:, 3:5], axis=0)), **m)
    good = [v for v in V if all((c := out.get(f"d7-10 0-600 km {v}", {}).get(k)) and c["pct"] <= -3 and c["ci"][1] < 0 for k in ("vs_one_seed", "vs_separate"))]
    verdict = "PASS" if len(good) >= 2 and same_bits and first_same else "FAIL"
    for k, m in out.items():
        print(f"{k:24s} pair-times {m['pair_times']:6d} dates {m['dates']:3d} | vs one seed {m['vs_one_seed']['pct']:+.1f} {m['vs_one_seed']['ci']} | vs separate {m['vs_separate']['pct']:+.1f} {m['vs_separate']['ci']}")
    print(f"{verdict}: {good} meet the rule; one place alone bit for bit: {same_bits}; first place of a list bit for bit: {first_same}")
    return dict(step="judge", year=a.year, fit_years=fit_years, table=table, n=a.n, leads=a.leads, sample_calls=calls, scores=out, variables_that_pass=good,
                one_place_bits=bool(same_bits), first_place_bits=bool(first_same), verdict=verdict, seconds=runs)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=("fit", "judge"))
    ap.add_argument("--year", type=int, choices=(2021, 2022))
    ap.add_argument("--until", type=int, nargs="+", default=[2020, 2021], choices=(2016, 2017, 2018, 2019, 2020, 2021))
    ap.add_argument("--first", type=int, default=2016, choices=range(2016, 2022))
    ap.add_argument("--months", type=int, nargs="+", default=list(range(1, 13)))
    ap.add_argument("--leads", type=int, nargs="+", default=[48, 120, 168, 192, 216, 240])
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.step == "judge" and a.year is None:
        ap.error("judge needs --year")
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists, not overwritten")
    gf = G.GlobalForecast(BUNDLE)
    res = fit_step(a, gf) if a.step == "fit" else judge_step(a, gf)
    res.update(bundle_sha256=gf.sha256, peak_gb=round(peak_gb(), 2))
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print("wrote", a.out, "| peak", res["peak_gb"], "GB")


if __name__ == "__main__":
    main()
