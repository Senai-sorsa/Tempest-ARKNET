"""s1.173 test, step 2: scores. Usage: g2_score.py DIR_OF_ROWS
RULE (written before the first run; from plan row s1.173 and winter-pole proposal A)
  A (T): the blend beats the chain on MLS T at 34-50 km by >= 5 % at 24 h AND 120 h, better on >= 80 % of dates, balloons 20-34 km not worse.
     KILL: under 5 % at 120 h, or balloons worse. (Lidar is not in these rows; it stays open.)
  B (pole, |lat| >= 50 in local winter, 36-70 km), per lead: >= 5 % on T of MLS and SABER, and on u or v of the balance wind, 95 % interval below 0,
     no band worse by > 1 %. KILL: < 2 %, or worse on either satellite.
  "Not worse" = the point change is <= 0 or its 95 % interval contains 0.
Arms: chain (served any-date chain fed with the GFS 16-18 km), gfs34 (GFS 18-34 km into F1a, no fitted weight),
  blend = chain + b + w1 (gfs - chain at min(z, 46 km)) + w2 (gfs34 - chain at z); per height and lead; ridge 0.05 on w1, w2, none on b.
  Everything fitted leaves the judged date out AND all dates within 45 days of it. Each arm gets one fitted spread factor per height the same way,
  so no arm wins by spread alone. Spread shape: F1a's own sd above 34 km (chain: s_chain), constant at and below 34 km.
  T is fitted on MLS + SABER (and balloons at and below 34 km); u, v on the MERRA-2 rows for the MERRA-2 score and on balance wind for its score.
Score: Gaussian CRPS, weight cos(lat) for satellites, 1 for balloons; change in % of the chain, dates resampled (2000)."""
import sys, os, glob, re, numpy as np
from math import erf
from scipy.special import ndtr
D = sys.argv[1]; Z = np.arange(18, 77, 2.); NZ = len(Z); i46 = int(np.flatnonzero(Z == 46)[0]); LOW = Z <= 34
BANDS = [(20, 34), (34, 50), (50, 60), (60, 70), (36, 70)]
crps = lambda y, m, s: s * ((y - m) / s * (2 * ndtr((y - m) / s) - 1) + 2 * np.exp(-.5 * ((y - m) / s) ** 2) / np.sqrt(2 * np.pi) - 1 / np.sqrt(np.pi))
def load(ld):
    fs = sorted(glob.glob(f"{D}/r_*_{ld}.npz")); R = [dict(np.load(f)) for f in fs]; dt = [re.search(r"r_(\d{8})_", f)[1] for f in fs]
    assert max(dt) < "2022"; d = {k: np.concatenate([r[k] for r in R]).astype(float) for k in R[0]}
    d["date"] = np.repeat(np.arange(len(fs)), [len(r["lat"]) for r in R]); return d, dt
def fit(P, y, w):                                  # y - chain on (1, p1, p2), ridge on the weights only
    k = np.isfinite(y) & np.isfinite(P).all(1)
    if k.sum() < 60: return np.zeros(P.shape[1])
    A, b, w = P[k], y[k], w[k] / w[k].sum(); G = (A * w[:, None]).T @ A; r = np.diag(G).copy(); r[0] = 0
    return np.linalg.solve(G + .05 * np.diag(r) + 1e-9 * np.eye(len(G)), (A * w[:, None]).T @ b)
FAC = np.exp(np.linspace(np.log(.4), np.log(3.), 25))
def spread(e, s, w):                               # factor with the lowest mean CRPS on the fit rows
    k = np.isfinite(e) & np.isfinite(s)
    if k.sum() < 60: return 1.
    if k.sum() > 6000: q = np.random.default_rng(0).choice(np.flatnonzero(k), 6000, replace=False); k = np.zeros(len(e), bool); k[q] = True
    return FAC[np.argmin([np.average(crps(e[k], 0., f * s[k]), weights=w[k]) for f in FAC])]
ARMS = ("chain", "gfs34", "blend", "blendpole")
def run(d, dt, v, truth, fitrows, pole):
    """CRPS per arm (rows, heights), out-of-date. truth (n, NZ)."""
    n = len(d["lat"]); C, F3, GF = d["m_chain"][:, v], d["m_gfs34"][:, v], d["m_gfs"][:, v]; w0 = np.where(d["kind"] == 2, 1., np.cos(np.deg2rad(d["lat"])))
    p1 = (GF - C)[:, np.minimum(np.arange(NZ), i46)]; p2 = F3 - C; out = {a: np.full((n, NZ), np.nan) for a in ARMS}; cov = {a: np.full((n, NZ), np.nan) for a in ARMS}; W = np.full((len(dt), NZ, 3), np.nan)
    day = np.array([np.datetime64(f"{x[:4]}-{x[4:6]}-{x[6:]}") for x in dt])
    for q in range(len(dt)):
        te = d["date"] == q; near = np.flatnonzero(np.abs((day - day[q]).astype(int)) <= 45); tr = fitrows & ~np.isin(d["date"], near)
        for k in range(NZ):
            y = truth[:, k]
            if not np.isfinite(y[te]).any(): continue
            P = np.stack([np.ones(n), p1[:, k], p2[:, k]], 1)
            if LOW[k]: P[:, 2] = 0
            for a in ARMS:
                t = tr & pole if a == "blendpole" else tr
                if a == "chain": m = C[:, k]; s = d["s_chain"][:, v, k]
                elif a == "gfs34": m = F3[:, k]; s = d["s_gfs34"][:, v, k]
                else:
                    B = fit(P[t], (y - C[:, k])[t], w0[t]); m = C[:, k] + P @ B; s = d["s_gfs34"][:, v, k]
                    if a == "blend": W[q, k] = B
                if LOW[k]: s = np.ones(n)
                f = spread((y - m)[t], s[t], w0[t]) if not LOW[k] else max(np.sqrt(np.nanmean((y - m)[t] ** 2)), .1)
                out[a][te, k] = crps(y[te], m[te], f * s[te]); cov[a][te, k] = np.where(np.isfinite(y[te]) & np.isfinite(m[te]), np.abs(y[te] - m[te]) <= 1.645 * f * s[te], np.nan)
    ok = np.isfinite(np.stack([out[a] for a in ARMS])).all(0)
    for a in ARMS: out[a][~ok] = np.nan; cov[a][~ok] = np.nan
    return out, cov, W, w0
rng = np.random.default_rng(0)
def table(name, d, out, cov, w0, sel):
    for lo, hi in BANDS:
        kz = (Z >= lo) & (Z <= hi); nd = int(d["date"].max()) + 1
        S = {a: np.array([np.nansum((out[a] * w0[:, None])[sel & (d["date"] == q)][:, kz]) for q in range(nd)]) for a in ARMS}
        N = np.array([np.nansum((np.isfinite(out["chain"]) * w0[:, None])[sel & (d["date"] == q)][:, kz]) for q in range(nd)]); g = N > 0
        if g.sum() < 5: continue
        b = rng.choice(np.flatnonzero(g), (2000, g.sum())); s = f"  {name:22s} {lo}-{hi} km dates {g.sum():2d} chain {S['chain'].sum() / N.sum():5.2f} cov {np.nanmean(cov['chain'][sel][:, kz]):.2f}"
        for a in ARMS[1:]:
            r = 100 * (S[a][b].sum(1) / S["chain"][b].sum(1) - 1); c = 100 * (S[a].sum() / S["chain"].sum() - 1); lo_, hi_ = np.percentile(r, [2.5, 97.5])
            s += f" | {a} {c:+6.1f} [{lo_:+.1f}, {hi_:+.1f}] {np.mean(S[a][g] < S['chain'][g]) * 100:3.0f}% cov {np.nanmean(cov[a][sel][:, kz]):.2f}"
        print(s, flush=True)
for ld in (24, 120):
    d, dt = load(ld); mon = d["mon"].astype(int); la = d["lat"]; K = d["kind"]; pole = (np.abs(la) >= 50) & np.where(la > 0, np.isin(mon, [10, 11, 0, 1, 2]), np.isin(mon, [4, 5, 6, 7, 8]))
    print(f"\n##### lead {ld} h, dates {len(dt)}, rows MLS {np.sum(K == 0)} SABER {np.sum(K == 1)} balloons {np.sum(K == 2)}, winter-pole rows {np.sum(pole & (K < 2))}", flush=True)
    sat = K < 2; al = np.ones(len(la), bool); res = {}
    o = run(d, dt, 0, d["y"][:, 0], al, pole); print("T"); res["T"] = o
    for nm, s in (("MLS", K == 0), ("SABER", K == 1), ("balloons", K == 2), ("balloons, test stations", (K == 2) & (d["test"] > 0)), ("MLS winter pole", (K == 0) & pole), ("SABER winter pole", (K == 1) & pole)): table(nm, d, o[0], o[1], o[3], s)
    print("  blend weights, mean over dates: " + "; ".join(f"{Z[k]:.0f} km b {W_[0]:+.1f} w1 {W_[1]:.2f} w2 {W_[2]:.2f}" for k in range(1, NZ, 4) for W_ in [np.nanmean(o[2][:, k], 0)]))
    for v, c in ((1, "u"), (2, "v")):
        for nm, tr in (("balance", d["bal"][:, v - 1]), ("MERRA-2", d["mer"][:, v])):
            t = np.where((K == 0)[:, None], tr, np.nan); o = run(d, dt, v, t, K == 0, pole); print(c, nm)
            table(nm, d, o[0], o[1], o[3], K == 0); table(nm + " winter pole", d, o[0], o[1], o[3], (K == 0) & pole)
        t = np.where((K == 2)[:, None], d["y"][:, v], np.nan); o = run(d, dt, v, t, K == 2, pole); print(c, "balloons"); table("balloons", d, o[0], o[1], o[3], K == 2); table("balloons, test st.", d, o[0], o[1], o[3], (K == 2) & (d["test"] > 0))
