"""T6 (idea 7 second half, judged on balloons): do QBO winds at 10, 15, 20, 40 and 70 hPa (monthly, Singapore) help tropical u at 19-34 km beyond QBO 30 and 50 hPa?
Known before: a sibling report says "small net -8 to -13 %, but on the shipped net +0.5, DEV -1.5: FAIL". So the test has two parts:
A ridge from the balloon's own 16-18 km column + index; B a correction added to the shipped net strat_v2_fit2021.
Index of the PREVIOUS month (no future days) and, for comparison, of the same month (leaks later days).
PASS RULE (before the first run): fit 1991-2014, |lat| <= 20, tropical balloons that are not comparison stations. Pass if in B, previous month, CRPS is at least 5 % below
the net + the same correction built from QBO 30/50 only ("refit"), in 2015-21, interval over months below 0. KILL: under 2 %. Part A alone is not a pass.
Weak point: the net's weights saw 2015-20 at these stations; only 2021 is unseen by them (shown apart)."""
import sys, numpy as np
sys.path[:0] = ["."]
from scipy.special import erf
from tempest.output.strat_ext import EXT_M, VARS, StratExt, features
z = np.load(sys.argv[1]); g = z["grp"]; la = z["lat"]; t = z["time"]; yr = t.astype("datetime64[Y]").astype(int) + 1970
I = np.flatnonzero((g <= 1) & (abs(la) <= 20) & (yr <= 2021)); R = np.random.default_rng(0); Hh = z["heights"]; ix = lambda hs: [int(np.flatnonzero(Hh == h)[0]) for h in hs]
get = lambda v, h: (lambda a: np.where(a == -32768, np.nan, a / 10.).astype("f4"))(z[v][I][:, ix(h)])
top = {v: get(v, (16000, 17000, 18000)) for v in VARS}; E = get("u", EXT_M); la, lo, el, t, yr, st, q0 = la[I].astype(float), z["lon"][I].astype(float), z["elev"][I], t[I], yr[I], z["st"][I], z["qbo"][I]
F = features(la, lo, t, el, top, q0); good = np.isfinite(F).all(1); Y = E - top["u"][:, -1:]
mu, sd = StratExt("models/global/strat_v2_fit2021").predict(np.nan_to_num(F)); ne = len(EXT_M); mu, sd = mu[:, :ne], sd[:, :ne]
q = np.load("data/kit/v3/indices/qbo_f107_to2023.npz"); mon = t.astype("datetime64[M]").astype(int); i0 = mon + 1970 * 12 - int(q["ym"][0]); Q = lambda ls, k: np.column_stack([q[f"u{l}"][i0 - k] / 20. for l in ls])
doy = 2 * np.pi * (mon % 12 + .5) / 12; mod = np.column_stack([np.ones(len(t)), np.sin(doy), np.cos(doy), np.sin(2 * doy), np.cos(2 * doy), (la / 15) ** 2, la / 15 * np.sin(doy), la / 15 * np.cos(doy)])
X = lambda a: (a[:, :, None] * mod[:, None]).reshape(len(a), -1)
own = np.column_stack([top["u"] / 10, top["v"] / 10, (top["T"] - 200) / 5]); A2, A7 = (30, 50), (30, 50, 10, 15, 20, 40, 70)
sets = {"refit prev": (A2, 1), "levels prev": (A7, 1), "refit same": (A2, 0), "levels same": (A7, 0)}; ok = good & np.all([np.isfinite(Q(A7, k)).all(1) for k in (0, 1)], 0)
tr, te = ok & (yr <= 2014), ok & (yr >= 2015); print("balloons fit", tr.sum(), "judge", te.sum(), "stations", len(set(st[tr])), len(set(st[te])))
def crps(e, s): r = e / s; return s * (r * erf(r / 2 ** .5) + 2 * np.exp(-r * r / 2) / (2 * np.pi) ** .5 - np.pi ** -.5)
def ridge(G, y, w=1.):
    G = np.nan_to_num(np.c_[mod, G]).astype(float); p = np.full(y.shape, np.nan); s = np.full(y.shape, np.nan)
    for j in range(ne):
        m = tr & np.isfinite(y[:, j]); a = G[m]; b = np.linalg.solve(a.T @ a + .01 * len(a) * np.diag(a.var(0) + 1e-6), a.T @ y[m, j]); p[:, j] = G @ b
        s[:, j] = (y[m, j] - p[m, j]).std()
    return p, s
C = {"net": crps(Y - mu, sd)}
for nm, (L, k) in sets.items():
    p, s = ridge(X(np.c_[own, Q(L, k)]), Y); C["A " + nm] = crps(Y - p, s)
    p, _ = ridge(X(Q(L, k)), Y - mu); C["B " + nm] = crps(Y - mu - p, sd)
for per, m in (("2015-21", te), ("2015-20", te & (yr < 2021)), ("2021", te & (yr == 2021))):
    for b, (h0, h1) in {"19-22": (19e3, 22e3), "23-26": (23e3, 26e3), "27-34": (27e3, 34e3), "19-34": (19e3, 34e3)}.items():
        j = (EXT_M >= h0) & (EXT_M <= h1); u, k = np.unique(mon[m], return_inverse=True); w = R.integers(0, len(u), (1000, len(u))); val = np.isfinite(Y[m][:, j])
        S = {n: np.bincount(k, np.where(val, c[m][:, j], 0).sum(1)) for n, c in C.items()}; print(f"{per} {b} km u, balloons {m.sum()}, months {len(u)}: net CRPS {S['net'].sum()/val.sum():.2f} m/s")
        for a, r in (("A refit prev", "net"), ("A levels prev", "A refit prev"), ("A levels same", "A refit same"), ("B refit prev", "net"), ("B levels prev", "B refit prev"), ("B levels prev", "net"), ("B levels same", "B refit same"), ("B levels same", "net")):
            bs = 100 * (S[a][w].sum(1) / S[r][w].sum(1) - 1); print(f"    {a:14s} vs {r:13s} {100*(S[a].sum()/S[r].sum()-1):+6.1f} % [{np.percentile(bs,2.5):+.1f}, {np.percentile(bs,97.5):+.1f}]")
