"""V3-20 (0pd): 4D corridor groundwork. Spatially correlated generator codes between columns + VP-kriging check.

Phase A (fit, ERA5 store 2018-21): truth anomaly correlation between store-point pairs (value minus its year-month mean,
per u / v / T / RH column) vs the generator's member correlation when the two columns share a code with correlation c
(eps_Q = c eps_P + sqrt(1 - c^2) fresh, chi shared). Fit c(d) = exp(-d / L) or exp(-(d / L)^2) to the truth.
Phase B (DEV 2022-23): new pairs; arms c = 0 (independent), 1 (shared), fitted. Along-track difference CRPS (Q - P) and
cross-site variogram score, pair-bootstrap CIs.
Phase C (DEV 2022-23): midpoint triples; at M: own column (ceiling), VP blend of P / Q, linear blend, nearest anchor.

Run: PYTHONPATH=. python -I scripts/global/v3_20_corridor.py <repo> [--selfcheck]
"""
import json
import os
import sys
import time

import numpy as np

ROOT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "."
os.chdir(ROOT)
sys.path.insert(0, os.path.abspath("."))

from tempest.geo import global_store as gs  # noqa: E402
from tempest.profiles.vp_kriging import vp_blend  # noqa: E402
from tempest.scoring.score import HEIGHTS, coverage90, crps_ensemble  # noqa: E402

OUT = "data/kit/v3"
TAG = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else "v3_20_corridor"   # v3_20r: NaN-aware rerun (the store truth is 0.4 % NaN at the top heights over high ground)
R_KM = 6371.0
NH = len(HEIGHTS)
VARS = ["u", "v", "T", "RH"]
CGRID = np.array([0.0, 0.3, 0.6, 0.85, 1.0])


def gc_km(la1, lo1, la2, lo2):
    a, b, c, d = map(np.radians, (la1, lo1, la2, lo2))
    h = np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((d - b) / 2) ** 2
    return 2 * R_KM * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def kernel(d, L, kind):
    d = np.asarray(d, float)
    return np.exp(-d / L) if kind == "exp" else np.exp(-(d / L) ** 2)


def pick_pairs(pts, rng, bins, per_bin, exclude=()):
    la, lo = pts["lat"], pts["lon"]
    out, used = [], set(exclude)
    for b0, b1 in bins:
        k = 0
        while k < per_bin:
            p = int(rng.integers(len(la)))
            if p in used:
                continue
            d = gc_km(la[p], lo[p], la, lo)
            cand = np.flatnonzero((d >= b0) & (d < b1))
            cand = [c for c in cand if c not in used]
            if not cand:
                continue
            q = int(rng.choice(cand))
            out.append((p, q, float(d[q])))
            used.update((p, q))
            k += 1
    return out


def load_truth(months, idx):
    """-> x (T, P', 176) u v T RH at the store points idx, valid times (T,)."""
    pts = gs.points()
    xs, ts = [], []
    for mname in months:
        m = gs.month(mname)
        prof, _ = gs.profiles(m, pts, idx)
        xs.append(np.concatenate([prof[v] for v in VARS], -1).astype(np.float32))
        ts.append(m["valid_time"])
    return np.concatenate(xs), np.concatenate(ts)


def truth_corr(x, times, ip, iq):
    """Anomaly correlation (per column) between points ip and iq: anomalies from each year-month mean. NaN-aware
    (v3_20r2): a time counts for a column only where both points have a value; NaN where a column has < 30 such times."""
    ym = times.astype("datetime64[M]")
    pq = x[:, [ip, iq]].astype(np.float64)
    ok = np.isfinite(pq).all(1)                                       # (T, 176)
    pq = np.where(ok[:, None], pq, np.nan)
    a = np.empty_like(pq)
    for u in np.unique(ym):
        s = ym == u
        a[s] = pq[s] - np.nanmean(pq[s], 0)
    p, q = np.nan_to_num(a[:, 0]), np.nan_to_num(a[:, 1])
    num = (p * q).sum(0)
    den = np.sqrt((p * p).sum(0) * (q * q).sum(0))
    r = np.where(den > 0, num / np.maximum(den, 1e-12), 0.0)
    return np.where(ok.sum(0) >= 30, r, np.nan)


def member_corr(xp, xq):
    p, q = xp - xp.mean(0), xq - xq.mean(0)
    den = np.sqrt((p * p).sum(0) * (q * q).sum(0))
    return np.where(den > 0, (p * q).sum(0) / np.maximum(den, 1e-12), 0.0)


class Gen:
    def __init__(self):
        from tempest.output.global_atmosphere import M_CAL, GlobalAtmosphere
        self.g, self.m = GlobalAtmosphere(threads=4), M_CAL

    def codes(self, rng, k):
        """k independent N(0, 1) codes (M, noise_dim) and one shared chi (M, chi_dims)."""
        g = self.g
        z = rng.standard_normal((k, self.m, g.noise_dim)).astype(np.float32)
        chi = (rng.chisquare(g.nu, (self.m, g.chi_dims)) if g.nu else np.ones((self.m, 1))).astype(np.float32)
        return z, chi

    def __call__(self, lat, lon, t, eps, chi):
        x, _ = self.g.sample(float(lat), float(lon), str(t), self.m, 0, noise=(eps, chi))
        return x[:, :4 * NH].astype(np.float64)


def boot_ci(d, rng, n=4000):
    d = np.asarray(d, float)
    d = d[np.isfinite(d)]                            # v3_20r: pairs with no valid truth drop out
    i = rng.integers(len(d), size=(n, len(d)))
    m = d[i].mean(1)
    return float(d.mean()), float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))


def phase_a(gen, pts, rng, log):
    bins = [(100, 300), (300, 600), (600, 1200)]
    pairs = pick_pairs(pts, rng, bins, 30)
    idx = sorted({i for p, q, _ in pairs for i in (p, q)})
    pos = {v: k for k, v in enumerate(idx)}
    months = [f"{y}-{m:02d}" for y in range(2018, 2022) for m in range(1, 13)]
    t0 = time.time()
    x, times = load_truth(months, idx)
    log(f"A truth {x.shape} in {time.time() - t0:.0f} s")
    rho_t = np.stack([truth_corr(x, times, pos[p], pos[q]) for p, q, _ in pairs])        # (pairs, 176)
    rho_g = np.zeros((len(pairs), len(CGRID), 4 * NH))
    for k, (p, q, d) in enumerate(pairs):
        days = rng.choice(len(times), 4, replace=False)
        for t in times[days]:
            z, chi = gen.codes(rng, 2)
            xp = gen(pts["lat"][p], pts["lon"][p], t, z[0], chi)
            for j, c in enumerate(CGRID):
                eq = (c * z[0] + np.sqrt(1 - c * c) * z[1]).astype(np.float32)
                rho_g[k, j] += member_corr(xp, gen(pts["lat"][q], pts["lon"][q], t, eq, chi)) / 4
        if k % 15 == 0:
            log(f"A pair {k}/{len(pairs)} d {d:.0f} km  truth rho T {np.nanmean(rho_t[k, 2 * NH:3 * NH]):.2f}  gen c=1 {rho_g[k, -1, 2 * NH:3 * NH].mean():.2f}")
    d = np.array([d for _, _, d in pairs])
    cf = np.linspace(0, 1, 101)
    # rho_hat(c) per pair x column by linear interpolation over CGRID
    err = np.empty((len(pairs), len(cf)))
    for k in range(len(pairs)):
        rh = np.stack([np.interp(cf, CGRID, rho_g[k, :, j]) for j in range(4 * NH)], 1)   # (cf, 176)
        err[k] = np.nanmean((rh - rho_t[k]) ** 2, 1)
    fits = {}
    for kind in ("exp", "gauss"):
        best = None
        for L in np.geomspace(50, 20000, 200):
            c = kernel(d, L, kind)
            e = np.array([np.interp(c[k], cf, err[k]) for k in range(len(pairs))]).mean()
            if best is None or e < best[1]:
                best = (float(L), float(e))
        fits[kind] = best
    e0 = float(err[:, 0].mean())
    e1 = float(err[:, -1].mean())
    cstar = cf[err.argmin(1)]
    kind = min(fits, key=lambda k: fits[k][1])
    by_bin = {f"{b0}-{b1}": dict(truth_rho=np.nanmean(rho_t[(d >= b0) & (d < b1)].reshape(-1, 4, NH), (0, 2)).round(3).tolist(),
                                 gen_rho_c1=rho_g[(d >= b0) & (d < b1), -1].reshape(-1, 4, NH).mean((0, 2)).round(3).tolist(),
                                 cstar=float(np.median(cstar[(d >= b0) & (d < b1)])))
              for b0, b1 in bins}
    res = dict(pairs=len(pairs), fits=fits, kind=kind, L_km=fits[kind][0], err_c0=e0, err_c1=e1, err_fit=fits[kind][1], by_bin=by_bin)
    log("A " + json.dumps(res))
    return res, pairs


def scale_terms(a):
    """(cases, 176) -> (cases, 4) mean over heights per variable."""
    return np.nanmean(a.reshape(len(a), 4, NH), -1)


def phase_b(gen, pts, rng, fit, exclude, log):
    bins = [(150, 300), (300, 600), (600, 1200)]
    pairs = pick_pairs(pts, rng, bins, 30, exclude)
    idx = sorted({i for p, q, _ in pairs for i in (p, q)})
    pos = {v: k for k, v in enumerate(idx)}
    months = [f"{y}-{m:02d}" for y in (2022, 2023) for m in range(1, 13)]
    x, times = load_truth(months, idx)
    arms = ["c0", "c1", "fit"]
    dcrps = {a: [] for a in arms}
    vs = {a: [] for a in arms}
    dist = []
    for k, (p, q, d) in enumerate(pairs):
        cfit = float(kernel(d, fit["L_km"], fit["kind"]))
        days = rng.choice(len(times), 8, replace=False)
        acc_c = {a: [] for a in arms}
        acc_v = {a: [] for a in arms}
        for t_i in days:
            t = times[t_i]
            yp, yq = x[t_i, pos[p]].astype(np.float64), x[t_i, pos[q]].astype(np.float64)
            z, chi = gen.codes(rng, 2)
            xp = gen(pts["lat"][p], pts["lon"][p], t, z[0], chi)
            for a, c in zip(arms, (0.0, 1.0, cfit)):
                eq = (c * z[0] + np.sqrt(1 - c * c) * z[1]).astype(np.float32)
                xq = gen(pts["lat"][q], pts["lon"][q], t, eq, chi)
                dc = crps_ensemble((xq - xp)[None], (yq - yp)[None])[0]
                v = (np.abs(yq - yp) ** 0.5 - (np.abs(xq - xp) ** 0.5).mean(0)) ** 2
                acc_c[a].append(scale_terms(dc[None])[0])
                acc_v[a].append(scale_terms(v[None])[0])
        acc_c = {a: np.nanmean(acc_c[a], 0) for a in arms}
        acc_v = {a: np.nanmean(acc_v[a], 0) for a in arms}
        for a in arms:
            dcrps[a].append(acc_c[a]), vs[a].append(acc_v[a])
        dist.append(d)
        if k % 15 == 0:
            log(f"B pair {k}/{len(pairs)} d {d:.0f} c_fit {cfit:.2f} dCRPS T c0 {acc_c['c0'][2]:.3f} c1 {acc_c['c1'][2]:.3f} fit {acc_c['fit'][2]:.3f}")
    dist = np.array(dist)
    dc = {a: np.array(dcrps[a]) for a in arms}
    vv = {a: np.array(vs[a]) for a in arms}
    sc = np.nanmean(dc["c0"], 0)                     # per-variable scale (c = 0 mean) so u / v / T weigh alike
    sv = np.nanmean(vv["c0"], 0)
    uvT = slice(0, 3)
    tot = {a: np.nanmean((dc[a] / sc)[:, uvT], 1) for a in arms}
    totv = {a: np.nanmean((vv[a] / sv)[:, uvT], 1) for a in arms}
    res = dict(pairs=len(pairs))
    for ref in ("c0", "c1"):
        res[f"dcrps_fit_vs_{ref}"] = boot_ci(tot["fit"] - tot[ref], rng)
        res[f"vs_fit_vs_{ref}"] = boot_ci(totv["fit"] - totv[ref], rng)
    res["dcrps_rel"] = {a: float(np.nanmean(tot[a])) for a in arms}
    res["vs_rel"] = {a: float(np.nanmean(totv[a])) for a in arms}
    res["dcrps_rel_by_var"] = {a: np.nanmean(dc[a] / sc, 0).round(4).tolist() for a in arms}
    res["by_bin"] = {f"{b0}-{b1}": {a: float(np.nanmean(tot[a][(dist >= b0) & (dist < b1)])) for a in arms} for b0, b1 in bins}
    ok = (res["dcrps_fit_vs_c0"][2] < 0 and res["dcrps_fit_vs_c1"][2] < 0 and res["vs_fit_vs_c0"][0] < 0)
    res["pass"] = bool(ok)
    log("B " + json.dumps(res))
    return res, pairs


def phase_c(gen, pts, rng, fit, exclude, log):
    la, lo = pts["lat"], pts["lon"]
    trip, used = [], set(exclude)
    while len(trip) < 60:
        p = int(rng.integers(len(la)))
        d = gc_km(la[p], lo[p], la, lo)
        cand = np.flatnonzero((d >= 300) & (d < 800))
        if not len(cand):
            continue
        q = int(rng.choice(cand))
        # midpoint on the great circle
        a, b, c2, e = map(np.radians, (la[p], lo[p], la[q], lo[q]))
        v = np.array([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)]) + np.array([np.cos(c2) * np.cos(e), np.cos(c2) * np.sin(e), np.sin(c2)])
        v /= np.linalg.norm(v)
        mla, mlo = np.degrees(np.arcsin(v[2])), np.degrees(np.arctan2(v[1], v[0]))
        dm = gc_km(mla, mlo, la, lo)
        mi = int(dm.argmin())
        if dm[mi] > 60 or mi in (p, q) or {p, q, mi} & used:
            continue
        trip.append((p, mi, q, float(d[q])))
        used.update((p, q, mi))
    idx = sorted({i for t in trip for i in t[:3]})
    pos = {v: k for k, v in enumerate(idx)}
    months = [f"{y}-{m:02d}" for y in (2022, 2023) for m in range(1, 13)]
    x, times = load_truth(months, idx)
    arms = ["own", "vp", "linear", "nearest"]
    cr = {a: [] for a in arms}
    cv = {a: [] for a in arms}
    for k, (p, mi, q, d) in enumerate(trip):
        P = np.array([[la[p], lo[p]], [la[mi], lo[mi]], [la[q], lo[q]]])
        D = gc_km(P[:, None, 0], P[:, None, 1], P[None, :, 0], P[None, :, 1])
        Lc = np.linalg.cholesky(kernel(D, fit["L_km"], fit["kind"]) + 1e-9 * np.eye(3))
        near = p if D[1, 0] <= D[1, 2] else q
        days = rng.choice(len(times), 8, replace=False)
        ac = {a: [] for a in arms}
        av = {a: [] for a in arms}
        for t_i in days:
            t = times[t_i]
            z, chi = gen.codes(rng, 3)
            e = np.einsum("ij,jmn->imn", Lc, z).astype(np.float32)
            xs = {i: gen(la[i], lo[i], t, e[j], chi) for j, i in enumerate((p, mi, q))}
            y = x[t_i, pos[mi]].astype(np.float64)
            ens = dict(own=xs[mi], vp=vp_blend(np.stack([xs[p], xs[q]]), np.array([0.5, 0.5])),
                       linear=0.5 * (xs[p] + xs[q]), nearest=xs[near])
            for a in arms:
                cov = coverage90(ens[a][None], y[None]).astype(float)
                cov[~np.isfinite(y[None])] = np.nan                   # a missing truth is not a miss
                ac[a].append(scale_terms(crps_ensemble(ens[a][None], y[None]))[0])
                av[a].append(scale_terms(cov)[0])
        ac = {a: np.nanmean(ac[a], 0) for a in arms}
        av = {a: np.nanmean(av[a], 0) for a in arms}
        for a in arms:
            cr[a].append(ac[a]), cv[a].append(av[a])
        if k % 15 == 0:
            log(f"C triple {k}/{len(trip)} d {d:.0f} CRPS T own {ac['own'][2]:.3f} vp {ac['vp'][2]:.3f} lin {ac['linear'][2]:.3f} near {ac['nearest'][2]:.3f}")
    cr = {a: np.array(cr[a]) for a in arms}
    cv = {a: np.array(cv[a]) for a in arms}
    sc = np.nanmean(cr["own"], 0)
    tot = {a: np.nanmean(cr[a] / sc, 1) for a in arms}
    res = dict(triples=len(trip), crps_rel_own={a: float(np.nanmean(tot[a])) for a in arms},
               crps_rel_by_var={a: np.nanmean(cr[a] / sc, 0).round(4).tolist() for a in arms},
               cov90={a: np.nanmean(cv[a], 0).round(3).tolist() for a in arms},
               vp_vs_linear=boot_ci(tot["vp"] - tot["linear"], rng), vp_vs_nearest=boot_ci(tot["vp"] - tot["nearest"], rng))
    gap = {a: float(np.abs(np.nanmean(cv[a]) - 0.90)) for a in arms}
    res["cov90_gap"] = gap
    res["pass"] = bool(res["vp_vs_linear"][2] < 0 and gap["vp"] < gap["linear"] and gap["vp"] < gap["nearest"])
    log("C " + json.dumps(res))
    return res


def selfcheck():
    """Kernel / pair geometry / correlation helpers on known cases."""
    assert abs(gc_km(0, 0, 0, 1) - 111.19) < 0.1
    assert kernel(0.0, 300, "exp") == 1.0 and abs(kernel(300.0, 300, "exp") - np.exp(-1)) < 1e-12
    rng = np.random.default_rng(0)
    a = rng.standard_normal((4000, 3))
    b = 0.6 * a + 0.8 * rng.standard_normal((4000, 3))
    assert np.allclose(member_corr(a, b), 0.6, atol=0.05)
    times = np.concatenate([np.arange("2020-01-01", "2020-01-31", dtype="datetime64[D]"),
                            np.arange("2020-02-01", "2020-03-01", dtype="datetime64[D]")]).astype("datetime64[h]")
    n = len(times)
    x = np.zeros((n, 2, 2))
    w = rng.standard_normal(n)
    jump = np.where(times < np.datetime64("2020-02-01"), 0.0, 50.0)
    x[:, 0, 0], x[:, 1, 0] = w + jump, 2 * w - jump                      # month means removed: the jumps do not count
    x[:, 0, 1], x[:, 1, 1] = w, w
    x[: n - 25, 1, 1] = np.nan                                            # only 25 shared times -> NaN
    r = truth_corr(x, times, 0, 1)
    assert np.isclose(r[0], 1.0) and np.isnan(r[1])
    x[:5, 0, 0] = np.nan                                                  # a few missing times are skipped, not zeroed
    assert np.isclose(truth_corr(x, times, 0, 1)[0], 1.0)
    print("selfcheck ok")


def main():
    if "--selfcheck" in sys.argv:
        selfcheck()
        return
    selfcheck()
    path = os.path.join(OUT, f"{TAG}.log")
    if os.path.exists(path):
        raise SystemExit(f"{path} exists: new tag needed")
    fh = open(path, "w", encoding="utf-8")

    def log(s):
        line = f"{time.strftime('%H:%M:%S')} {s}"
        print(line, flush=True)
        fh.write(line + "\n")
        fh.flush()
    pts = gs.points()
    gen = Gen()
    rng = np.random.default_rng(2020)
    fit, pa = phase_a(gen, pts, rng, log)
    used = {i for p, q, _ in pa for i in (p, q)}
    rb, pb = phase_b(gen, pts, np.random.default_rng(2022), fit, used, log)
    used |= {i for p, q, _ in pb for i in (p, q)}
    rc = phase_c(gen, pts, np.random.default_rng(2023), fit, used, log)
    out = dict(fit=fit, B=rb, C=rc)
    with open(os.path.join(OUT, f"{TAG}.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    log(f"DONE A L {fit['L_km']:.0f} km ({fit['kind']}); B pass {rb['pass']}; C pass {rc['pass']}")


if __name__ == "__main__":
    main()
