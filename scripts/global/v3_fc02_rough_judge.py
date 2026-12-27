"""V3 fc.02 with fc.06: ties of u, v, T inside a forecast column (GlobalForecast.set_ties), fit of the table files and the judge with balloons. CPU.

  fit    balloons minus the served mean, in units of the served spread, at half of the stations (crc32 of the id even), days 1-10, 2016..until ->
         one npz per --until year: ties (lead group, zone, 132, 132), noise (balloon minus ERA5), size (how rough and smooth layers alternate).
  judge  the real GlobalForecast.sample() (served balloon layers on) at the other half of the stations, days 4-10, one arm per switch setting.
         --year 2022 needs the table fitted through 2021, --year 2021 the one fitted through 2020.
RULES (V3_SPRINT_PLAN "Forecast-mode research", unchanged)
  fc.02  largest 1 km shear, 0-12 and 0-18 km: CRPS >= 5 % better; 95 % limit passed in <= 10 % of soundings; no layer mean and no strongest wind
         worse by > 1 %.
  fc.06  v-T correlation (0-2 km, poleward v) within .05 of balloons in both hemispheres, days 1-3, 4-6, 7-10; no layer mean or shear worse than .5 %.
"Worse" = centre above the limit. Intervals: whole valid times resampled. A pass needs the same sign on 2021 and 2022.
  python scripts/global/v3_fc02_rough_judge.py fit --until 2020 2021 --tables DIR --out OUT.json
  python scripts/global/v3_fc02_rough_judge.py judge --year 2021 --tables DIR --out OUT.json"""
import argparse
import json
import os
import sys
import time
import zlib

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
import v3_fc01_places_judge as J                              # noqa: E402  (stores, balloons, document, CRPS: one copy)
from tempest.forecast import modeF_global as mf               # noqa: E402
from tempest.geo import global_store as gs                    # noqa: E402
from tempest.output import global_forecast as G               # noqa: E402

H, NH, NT = J.H, G.NH, G.NT
J.LOW = np.arange(NH)                                         # all 44 heights here
J.COL = {v: J.PROFILE.index(v) * NH + J.LOW for v in J.V}
ARMS = {                                                      # name -> set_ties(...)
    "served": {}, "A": dict(rough="A"), "B": dict(rough="B"), "mirror": dict(mirror=True), "A+mirror": dict(rough="A", mirror=True),
    "B+mirror": dict(rough="B", mirror=True), "A+mirror+patches": dict(rough="A", mirror=True, patches=True), "B+mirror+patches": dict(rough="B", mirror=True, patches=True)}
KM, TOP = [], []                                              # wind 1 km higher minus wind here
for i_, h_ in enumerate(H):
    if h_ + 1000 <= H[-1]:
        j_ = int(np.searchsorted(H, h_ + 1000)); a_ = (h_ + 1000 - H[j_ - 1]) / (H[j_] - H[j_ - 1])
        r_ = np.zeros(NH); r_[j_] += a_; r_[j_ - 1] += 1 - a_; r_[i_] -= 1
        KM.append(r_); TOP.append(h_ + 1000)
KM, TOP = np.array(KM), np.array(TOP)
BANDS = {"0-2": (0, 2000), "2-6": (2000, 6000), "6-12": (6000, 12000), "12-18": (12000, 18000)}


def fit_station(s):
    return zlib.crc32(s.encode()) % 2 == 0


def table_path(folder, until):
    return os.path.join(folder, f"fc02_ties_2016_{until}.npz")


def pair_corr(z):
    """Correlation (k, k) of (n, k) with gaps: each pair from the rows that have both, then made positive definite."""
    f = np.isfinite(z)
    x, f = np.where(f, z, 0).astype(float), f.astype(float)
    n = np.maximum(f.T @ f, 1)
    m = (x.T @ f) / n                                         # mean of column i over the rows that have j
    m2 = ((x ** 2).T @ f) / n
    s = np.sqrt(np.maximum(m2 - m ** 2, 1e-12))
    return G.nearest_corr(((x.T @ x) / n - m * m.T) / (s * s.T))


def size_law(z, C):
    """Covariance (NH, NH) of the log size of the noise in u, v, from the squares of the part of each height that the heights before it do not
    explain: for a log-normal size with mean square 1, E[a^2 b^2] = exp(4 K). One number per distance in height steps. Heights 150 m to 16 km."""
    k = np.arange(3, 40); c = np.r_[k, NH + k]
    x = z[:, c]; x = x[np.isfinite(x).all(1)].astype(float)
    y = np.linalg.solve(np.linalg.cholesky(C[np.ix_(c, c)] + 1e-6 * np.eye(len(c))), ((x - x.mean(0)) / x.std(0)).T).T
    y = np.clip(y / y.std(0), -6, 6); y /= y.std(0)           # a few bad records must not set the law
    e = (y ** 2).reshape(len(y), 2, len(k))
    q = np.einsum("nai,nbj->ij", e, e) / len(e) / 4
    q[np.diag_indices(len(k))] = (e[:, 0] * e[:, 1]).mean(0)  # same height: u with v, not u with itself
    lag = np.abs(np.subtract.outer(k, k)); L = np.log(np.maximum(q, 1)) / 4
    f = np.array([L[lag == d].mean() for d in range(30)]); f = np.r_[f, np.full(NH - 30, f[-1])]
    w, v = np.linalg.eigh(f[np.abs(np.subtract.outer(np.arange(NH), np.arange(NH)))])
    return (v * np.maximum(w, 0)) @ v.T, len(x)


def served_stats(gf, fc, pts, oro, valid, lead):
    """Served mean and sd (place, D) for many places: correct() + the balloon layers of apply_layers(), vectorised."""
    X = mf.inputs(dict(fc=np.nan_to_num(fc), lat=pts["lat"], lon=pts["lon"], oro=oro, valid=np.full(len(fc), valid), lead_h=np.full(len(fc), lead)))
    x = ((X - gf.xm) / gf.xs).astype(np.float32)
    o = np.stack([s.run(None, {"x": x})[0] for s in [gf.sess, *gf.members]])
    mu, sd = o[..., :mf.D] * gf.ys, np.exp(np.clip(o[..., mf.D:], -7, 5)) * gf.ys
    mu, sd = mu.mean(0) + gf.rep_bias, np.sqrt((sd ** 2).mean(0) + mu.var(0) + gf.rep_sd ** 2)
    zero, one = np.zeros((1, mf.D)), np.ones((1, mf.D))
    m = np.stack([G.apply_layers(fc[p] + mu[p], sd[p], zero, gf.s150, gf.t10e)[0] for p in range(len(fc))])
    return m, np.stack([G.apply_layers(zero[0], sd[p], one, gf.s150, None)[0] * (1 if gf.t10e is None else np.r_[np.ones(2 * NH), np.exp(gf.t10e[1]), np.ones(NH)]) for p in range(len(fc))])


def fit_step(a, gf):
    from tempest.geo.statics import statics
    pts, idx, ids = J.places()
    k = np.array([fit_station(s) for s in ids])
    pts, idx, ids = {q: v[k] for q, v in pts.items()}, idx[k], ids[k]
    oro = statics(pts["lat"], pts["lon"])["oro_m"]
    zone = np.array([G.tie_zone(x) for x in pts["lat"]])
    Z, N = [], []                                             # (year, group, zone per row, z), (year, noise)
    for y in range(a.first, max(a.until) + 1):
        bank = J.read_balloons(ids, y)
        for mo in a.months:
            ym, t0 = f"{y}{mo:02d}", time.time()
            h = J.hres(ym, idx)
            m, _ = mf.hres_month(h, pts, gf.r_mixed)
            valid = np.asarray(h["valid"], "datetime64[h]")
            t = np.unique(valid); t = t[np.isin(t.astype(int) % 24, (0, 12))]
            if not len(t):
                continue
            era = J.era5(ym, pts, idx, oro, t)
            ob = J.balloons(bank, oro, t, era).reshape(len(t), len(idx), NT)
            use = np.isfinite(ob).sum(-1) >= 60
            N.append((y, ((ob - era[..., :NT]) / gf.rep_sd[:NT])[use].astype(np.float32)))
            top = h["z"][:, np.argmin(h["level"])] / 9.80665 - oro
            for r in range(len(valid)):
                L, i = int(h["lead_h"][r]), np.flatnonzero(t == valid[r])
                g = [n for n, (lo, hi) in enumerate(J.GROUPS.values()) if lo <= round(L / 24) <= hi]
                if not len(i) or not g or L % 24:
                    continue
                fc, _ = gs.profiles(m, pts, t=slice(r, r + 1), oro_m=oro)
                fc = np.concatenate([fc[v][0] for v in J.PROFILE], -1).astype(np.float32)
                p = np.flatnonzero(use[i[0]] & np.isfinite(fc).all(1) & (top[r] > H[-1]))
                if len(p):
                    mm, ss = served_stats(gf, fc[p], {q: v[p] for q, v in pts.items()}, oro[p], valid[r], L)
                    Z.append((y, g[0], zone[p], ((ob[i[0]][p] - mm[:, :NT]) / ss[:, :NT]).astype(np.float32)))
            print(ym, f"{time.time() - t0:.1f} s, peak {J.peak_gb():.2f} GB", flush=True)
    os.makedirs(a.tables, exist_ok=True)
    out = {}
    pole = np.ones(NT, np.float32); pole[NH:2 * NH] = -1
    for u in a.until:
        ties, size, count = np.zeros((3, 4, NT, NT), np.float32), np.zeros((3, 4, NH, NH), np.float32), np.zeros((3, 4), int)
        for g in range(3):
            q = [r for r in Z if r[0] <= u and r[1] == g]
            zn, z = np.concatenate([r[2] for r in q]), np.concatenate([r[3] for r in q])
            for k in range(4):
                x = z[zn == k] if k < 3 else np.concatenate([z[zn == 1], z[zn == 2] * pole])
                C = pair_corr(x)
                ties[g, k], count[g, k] = C, len(x)
                size[g, k], used = size_law(x, C)
                print(f"2016-{u} group {g} zone {k}: {len(x)} rows, {used} complete, size covariance at 0, 1, 2, 4, 8, 16 steps {size[g, k][10, [10, 11, 12, 14, 18, 26]].round(3)}", flush=True)
        n = np.concatenate([r[1] for r in N if r[0] <= u])
        path = table_path(a.tables, u)
        if os.path.exists(path):
            raise SystemExit(f"{path} exists, not overwritten")
        np.savez_compressed(path, ties=ties, noise=pair_corr(n).astype(np.float32), size=size, rows=count, stations=ids, years=f"{a.first}-{u}", bundle_sha256=gf.sha256)
        out[f"{a.first}-{u}"] = dict(file=path, rows=count.tolist(), noise_rows=len(n), stations=len(ids))
    return dict(step="fit", months=a.months, tables=out)


# ------------------------------------------------------------------------------------------------------------------- judge

def outputs(x, f):
    """x (..., NT), f (NT,) heights the balloon has -> {name: (...)}, only names the sounding covers to 80 %."""
    u, v, T = x[..., :NH], x[..., NH:2 * NH], x[..., 2 * NH:]
    fw = f[:NH] & f[NH:2 * NH]
    out = {}
    have = np.array([fw[np.abs(k) > 0].all() for k in KM])
    sh = np.hypot(u @ KM.T, v @ KM.T)
    for nm, top in (("shear 0-12", 12000), ("shear 0-18", 18000)):
        if (have & (TOP <= top)).sum() >= .8 * (TOP <= top).sum():
            out[nm] = sh[..., have & (TOP <= top)].max(-1)
    for nm, top in (("strongest wind 0-12", 12000), ("strongest wind 0-18", 18000)):
        if (fw & (H <= top)).sum() >= .8 * (H <= top).sum():
            out[nm] = np.hypot(u, v)[..., fw & (H <= top)].max(-1)
    gw = np.gradient(H)
    for nm, (lo, hi) in {"0-12": (0, 12000), **BANDS}.items():
        b = (H >= lo) & (H <= hi)
        for c, q, ff in (("u", u, f[:NH]), ("v", v, f[NH:2 * NH]), ("T", T, f[2 * NH:])):
            if (gw * (b & ff)).sum() >= .8 * (gw * b).sum():
                w = gw * (b & ff)
                out[f"mean {c} {nm}"] = q @ (w / w.sum())
    return out


def vt_pair(z, f, lat):
    """0-2 km means of poleward v and of T, both in units of the served spread (NaN when the balloon lacks a third of the heights)."""
    b = H <= 2000
    r = []
    for o in (NH, 2 * NH):
        k = o + np.flatnonzero(b & f[o:o + NH])
        r.append(z[..., k].mean(-1) if len(k) >= 2 / 3 * b.sum() else np.full(z.shape[:-1], np.nan))
    return np.stack([r[0] * (1 if lat >= 0 else -1), r[1]], -1)


def judge_step(a, gf):
    from tempest.geo.statics import statics
    path = table_path(a.tables, a.year - 1)
    with np.load(path) as t:
        table = {k: t[k] for k in t.files}
    if str(table["years"]) != f"2016-{a.year - 1}":
        raise SystemExit(f"{path}: fit years {table['years']}, needs 2016-{a.year - 1}")
    pts, idx, ids = J.places()
    k = ~np.isin(ids, table["stations"].astype(str))
    pts, idx, ids = {q: v[k] for q, v in pts.items()}, idx[k], ids[k]
    if any(fit_station(s) for s in ids):
        raise SystemExit("a station of the fit half is missing from the table")
    oro = statics(pts["lat"], pts["lon"])["oro_m"]
    lat, lon = pts["lat"], pts["lon"]
    box = {}
    G._cached = lambda la, lo, day, el, now, fetch: (box["doc"], None)          # the archive document instead of network and disk
    real, memo = G.profile_from_doc, {}

    def once(doc, *q):                                                          # the arms read the same document: convert it once
        if id(doc) not in memo:
            memo[id(doc)] = real(doc, *q)
        return memo[id(doc)]
    G.profile_from_doc = once
    stats, seen = gf.correct, {}

    def correct_once(*q):
        if "c" not in seen:
            seen["c"] = stats(*q)
        return seen["c"]
    gf.correct = correct_once
    arms = {n: ARMS[n] for n in a.arms}
    ties = {n: gf.set_ties(table, **kw).ties for n, kw in arms.items()}         # built once, so that the factors are kept
    bank = J.read_balloons(ids, a.year)
    R, P, rh_same, layers, runs, calls = {}, {n: [] for n in ["balloon", *arms]}, True, 0.0, {}, 0
    for mo in a.months:
        ym, t0 = f"{a.year}{mo:02d}", time.time()
        h = J.hres(ym, idx)
        valid = np.asarray(h["valid"], "datetime64[h]")
        t = np.unique(valid); t = t[np.isin(t.astype(int) % 24, (0, 12))]
        if not len(t):
            continue
        era = J.era5(ym, pts, idx, oro, t)
        ob = J.balloons(bank, oro, t, era).reshape(len(t), len(idx), NT)
        for r in range(len(valid)):
            L, i = int(h["lead_h"][r]), np.flatnonzero(t == valid[r])
            if not len(i) or L not in a.leads:
                continue
            o = ob[i[0]]
            top = h["z"][r, np.argmin(h["level"])] / 9.80665 - oro
            for p in np.flatnonzero((np.isfinite(o).sum(1) >= 60) & (top > H[-1])):
                f = np.isfinite(o[p])
                y = outputs(np.where(f, o[p], 0.0), f)
                box["doc"] = J.doc_of(h, r, p, gf.r_mixed); memo.clear(); seen.clear()
                when, seed = str(valid[r]) + ":00", [int(valid[r].astype(int)), L, int(idx[p])]
                day, key, z0 = round(L / 24), (int(valid[r].astype(int)), int(p), L), None
                for n in arms:
                    gf.ties = ties[n]
                    x = gf.sample(lat[p], lon[p], when, n=a.n, seed=seed, now=when)[0].astype(np.float64)
                    calls += 1
                    if n == "served":
                        rh0 = x[:, NT:4 * NH]
                    else:
                        rh_same &= np.array_equal(x[:, NT:4 * NH], rh0)
                    if day >= 4 and y:                                          # y is empty when the balloon gives none of the outputs
                        q = outputs(np.where(f, x[:, :NT], 0.0), f)
                        nm = list(y)
                        X, Y = np.stack([q[s] for s in nm]), np.array([y[s] for s in nm])
                        cr, hi, lo = J.fair_crps(X, Y), Y > np.quantile(X, .95, 1), Y < np.quantile(X, .05, 1)
                        for s, c_, h_, l_ in zip(nm, cr, hi, lo):
                            R.setdefault((s, n), []).append((*key, c_, h_, l_))
                    if z0 is None:                                              # served mean and spread of this case, the units of the v-T tie
                        m0, s0 = served_stats(gf, memo[id(box["doc"])][0][None], {q_: v_[p:p + 1] for q_, v_ in pts.items()}, oro[p:p + 1], valid[r], L)
                        z0 = lambda q_: (q_ - m0[0, :NT]) / s0[0, :NT]
                        P["balloon"].append((*key, *vt_pair(z0(o[p]), f, lat[p])))
                    zz = vt_pair(z0(x[:, :NT]), f, lat[p])
                    P[n].append((*key, *zz.mean(0), *np.cov(zz.T, bias=True)[[0, 1, 0], [0, 1, 1]]))
        runs[ym] = round(time.time() - t0, 1)
        print(ym, f"{runs[ym]} s, {calls} sample() calls so far, peak {J.peak_gb():.2f} GB", flush=True)
    rng = np.random.default_rng(0)
    out, zone = {}, np.array([G.tie_zone(x) for x in lat])
    for (s, n), rows in R.items():
        q, b = np.array(rows, float), np.array(R[(s, "served")], float)
        tu, ti = np.unique(q[:, 0], return_inverse=True)
        num, den = np.bincount(ti, q[:, 3]), np.bincount(ti, b[:, 3])
        w = rng.integers(len(tu), size=(1000, len(tu)))
        bs = num[w].sum(1) / den[w].sum(1)
        z_ = zone[q[:, 1].astype(int)]
        out.setdefault(s, {})[n] = dict(cases=len(q), dates=len(tu), crps=round(q[:, 3].mean(), 4), pct=round(100 * (num.sum() / den.sum() - 1), 2),
                                        ci=(100 * (np.quantile(bs, [.025, .975]) - 1)).round(2).tolist(), above95=round(q[:, 4].mean(), 4), below5=round(q[:, 5].mean(), 4),
                                        above95_by_zone=[round(float(q[z_ == j, 4].mean()), 3) if (z_ == j).any() else None for j in range(3)],
                                        above95_by_day={int(d): round(float(q[np.round(q[:, 2] / 24) == d, 4].mean()), 3) for d in np.unique(np.round(q[:, 2] / 24))})
    tie = {}
    for g, (lo, hi) in J.GROUPS.items():
        for j, nm in ((1, "north"), (2, "south")):
            for n, rows in P.items():
                q = np.array(rows, float)
                d = np.round(q[:, 2] / 24)
                q = q[(d >= lo) & (d <= hi) & (zone[q[:, 1].astype(int)] == j) & np.isfinite(q[:, 3:]).all(1)]
                if len(q) < 50:
                    continue
                if n == "balloon":
                    c = np.corrcoef(q[:, 3:5].T)[0, 1]
                else:                                                           # every member counts as one state: spread inside a case plus the case means
                    m_ = q[:, 3:5] - q[:, 3:5].mean(0)
                    vv, tt, vt = q[:, 5].mean() + (m_[:, 0] ** 2).mean(), q[:, 6].mean() + (m_[:, 1] ** 2).mean(), q[:, 7].mean() + (m_[:, 0] * m_[:, 1]).mean()
                    c = vt / np.sqrt(vv * tt)
                tie.setdefault(f"{g} {nm}", {})[n] = round(float(c), 3)
                tie[f"{g} {nm}"]["cases"] = len(q)
    verdict = {}
    for n in arms:
        if n == "served":
            continue
        sh = [out[s][n] for s in ("shear 0-12", "shear 0-18")]
        rest = {s: out[s][n]["pct"] for s in out if not s.startswith("shear")}
        gap = max(abs(t_[n] - t_["balloon"]) for t_ in tie.values()) if tie else None
        l2 = dict(crps_5pct=all(c["pct"] <= -5 and c["ci"][1] < 0 for c in sh), limit_10pct=all(c["above95"] <= .10 for c in sh), harm_1pct=max(rest.values()) <= 1.0)
        l6 = dict(tie_05=gap is not None and gap <= .05, harm_half_pct=max(v for s, v in rest.items() if s.startswith("mean")) <= .5 and max(c["pct"] for c in sh) <= .5)
        verdict[n] = dict(fc02=l2, fc02_pass=all(l2.values()), fc06=l6, fc06_pass=all(l6.values()), worst=max(rest, key=rest.get), worst_pct=max(rest.values()), largest_tie_gap=gap)
    for s in out:
        for n, c in out[s].items():
            print(f"{s:20s} {n:17s} n {c['cases']:6d} | vs served {c['pct']:+6.2f} % {c['ci']} | above 95 % limit {c['above95']:.3f} below 5 % {c['below5']:.3f}")
    for s, c in tie.items():
        print("v-T tie", s, c)
    for n, v in verdict.items():
        print(n, v)
    print("RH members equal bit for bit in all arms:", bool(rh_same))
    return dict(step="judge", year=a.year, table=path, fit_years=str(table["years"]), n=a.n, leads=a.leads, stations=len(ids), sample_calls=calls, scores=out, vt_tie=tie,
                verdict=verdict, rh_bits=bool(rh_same), seconds=runs)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=("fit", "judge"))
    ap.add_argument("--tables", required=True, help="folder of the table files")
    ap.add_argument("--year", type=int, choices=(2021, 2022))
    ap.add_argument("--until", type=int, nargs="+", default=[2020, 2021], choices=range(2016, 2022))
    ap.add_argument("--first", type=int, default=2016, choices=range(2016, 2022))
    ap.add_argument("--months", type=int, nargs="+", default=list(range(1, 13)))
    ap.add_argument("--leads", type=int, nargs="+", default=[48, 96, 120, 144, 192, 240])
    ap.add_argument("--arms", nargs="+", default=list(ARMS), choices=list(ARMS))
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.step == "judge" and (a.year is None or a.arms[0] != "served"):
        ap.error("judge needs --year, and served as the first arm")
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists, not overwritten")
    gf = G.GlobalForecast(J.BUNDLE)
    res = fit_step(a, gf) if a.step == "fit" else judge_step(a, gf)
    res.update(bundle_sha256=gf.sha256, peak_gb=round(J.peak_gb(), 2))
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, default=lambda o: o.item())    # numpy numbers
    print("wrote", a.out, "| peak", res["peak_gb"], "GB")


if __name__ == "__main__":
    main()
