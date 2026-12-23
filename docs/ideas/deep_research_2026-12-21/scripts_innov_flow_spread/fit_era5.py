"""Does the flow of days t-9..t-5 predict spread, skew, tails or layer-to-layer correlation at a place and date? ERA5 daily, 544 places (44 stations + 500 random), u, v, T at 7 levels.
Mean model (same form as the mean shift: year/day cycle + slow drivers + 20 lagged patterns, all x season) is fitted <= 2018; fit-year residuals are cross-fitted in 6 year groups.
z = residual / (place x season sd). Targets per variable and band: spread (log of band-mean z^2, or band-mean z^2 - 1), skew He3 = z^3 - 3z, tails He4 = z^4 - 6z^2 + 3 (|z| clipped at 3.5), products of two layers.
Predictors: pat = 20 lagged scores x season, ridge per place; loc = lagged local values of the 10-degree cell, slopes pooled per zone; both. References: same-day values (not usable). Placebo: predictors of 2 years earlier.
All fits <= 2018, all choices on 2019-21; nothing after 2021 is scored here. Gain = CRPS of a Gaussian with sd x factor against factor 1.
Usage (repo root): python fit_era5.py <scratch>   (reads the review folder's cached fields read-only, writes maps to <scratch>/spread)"""
import os, sys, time; t0 = time.time()
D = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(D, "..", "scripts_flow_review")]
import flow as Q, numpy as np
from scipy.special import erf
O = sys.argv[1] + "/spread/"; os.makedirs(O, exist_ok=True); say = lambda *a: print(*a, "[%.0f s]" % (time.time() - t0), flush=True)
N, NY, NP, NF, yr = Q.N, Q.NY, Q.NP, Q.NF, Q.yr; fit = np.flatnonzero(Q.FIT); sel = np.flatnonzero(Q.SEL)
an = Q.anom(); a3 = Q.sel_fields(an, ["z500", "u850", "u200"]); U, _ = Q.eof(Q.window(a3, 0, 4), 20)
P5 = Q.std_(Q.window(a3, 5, 9) @ U); P0 = Q.std_(a3 @ U)
def back(x, n=730): r = np.zeros_like(x); r[n:] = x[:-n]; return r
# local predictors: the cell that holds the place; season cycle removed, unit sd per place
la, lo = Q.Z["lat"].astype(float), Q.Z["lon"].astype(float) % 360; cell = np.minimum((la + 90) // 10, 17).astype(int) * 36 + (lo // 10).astype(int); cx = np.searchsorted(Q.Z["cell"], cell); assert (Q.Z["cell"][cx] == cell).all()
F_ = Q.Z["F"]; raw = {n: F_[:, Q.FN.index(n) * Q.nc + cx] for n in Q.FN}; dn = {n: an[:, Q.FN.index(n) * Q.nc + cx] for n in Q.FN}; F_ = None
def local(lag):
    w = (lambda x: Q.window(x, 5, 9)) if lag else (lambda x: Q.window(x, 0, 0)); f = {n: w(dn[n]) for n in Q.FN}
    act = lambda x, a, b: np.log(Q.window(x ** 2, a, b) - Q.window(x, a, b) ** 2 + 1e-3); o = 5 if lag else 0
    f.update({"speed200": np.abs(w(raw["u200"])), "shear": np.abs(w(raw["u200"] - raw["u850"])), "|z500|": np.abs(f["z500"]), "|T850|": np.abs(f["T850"]), "thick": w(raw["z200"] - raw["z500"]),
        "act z500 10d": act(dn["z500"], o, o + 9), "act z500 30d": act(dn["z500"], o, o + 29), "act u200 30d": act(dn["u200"], o, o + 29)})
    r = []
    for x in f.values():
        g = Q.FIT & np.isfinite(x[:, 0]); x = x - Q.cyc @ np.linalg.lstsq(Q.cyc[g], x[g], rcond=None)[0]; r.append(np.nan_to_num(x / np.nanstd(x[g], 0)).astype(np.float32))
    return list(f), np.stack(r, 2)          # (day, place, feature)
ln, L5 = local(True); _, L0 = local(False); say("predictors", P5.shape, L5.shape)
y = Q.target(); say("targets loaded", y.shape); S0 = Q.sx(Q.SLOW)
lam = Q.fit_maps(y, [P5])[3]; say("mean maps, penalties", sorted(set(lam)))
X = np.concatenate([Q.cyc, S0, Q.sx(P5)], 1).astype(np.float32); grp = ((yr - 1991) // 2) % 6; n0, n1 = Q.cyc.shape[1], Q.cyc.shape[1] + S0.shape[1]
r = np.empty_like(y)
for g in range(7):
    tr = fit[grp[fit] != g] if g < 6 else fit; te = fit[grp[fit] == g] if g < 6 else sel; G = X[tr].T.astype(float) @ X[tr]; h = (X[tr].T @ y[tr]).astype(float).reshape(-1, NF, NP)
    for l in set(lam):
        q = np.flatnonzero(lam == l); c = np.linalg.solve(G + np.diag(np.r_[np.full(n0, 1.), np.full(n1 - n0, 3000.), np.full(X.shape[1] - n1, l)]), h[:, q].reshape(len(h), -1)).astype(np.float32)
        ix = (q[:, None] * NP + np.arange(NP)).ravel(); r[np.ix_(te, ix)] = y[np.ix_(te, ix)] - X[te] @ c
y = None; w = 2 * np.pi * Q.doy / 365.25; C = np.stack([np.ones(N), np.cos(w), np.sin(w), np.cos(2 * w), np.sin(2 * w)], 1).astype(np.float32); pinv = np.linalg.pinv(C[fit])
v = r[fit] ** 2; vb = pinv @ v; m = v.mean(0); v = None; r /= np.sqrt(np.maximum(C[:NY] @ vb, .2 * m)); z = r.reshape(NY, 3, 7, NP)
say("z^2 mean, fit years %.3f, 2019-21 %.3f" % ((z[fit] ** 2).mean(), (z[sel] ** 2).mean()))
BL = {"1-5": [0, 1, 2], "5-12": [3, 4, 5], "12-18": [6]}; CE = [(vn, bn) for vn in "uvT" for bn in BL]; VI = "uvT".index
def cen(t): return t - C[:NY] @ (pinv @ t[fit])      # (day, cell * place), place x season mean removed
def tgt(f, g=lambda t: t): return cen(np.concatenate([g(f(z[:, vi][:, l]).mean(1)) for vi in range(3) for l in BL.values()], 1))
c35 = lambda x: np.clip(x, -3.5, 3.5)
pr = [(a, i, j) for a in "uvT" for i, j in ((1, 4), (4, 6))]
MK = {"spread log": lambda: tgt(np.square, lambda t: np.log(t + 1e-4)), "spread lin": lambda: tgt(np.square), "skew": lambda: tgt(lambda x: c35(x) ** 3 - 3 * c35(x)), "tails": lambda: tgt(lambda x: c35(x) ** 4 - 6 * c35(x) ** 2 + 3),
      "pairs": lambda: cen(np.concatenate([z[:, VI(a)][:, i] * z[:, VI(a)][:, j] for a, i, j in pr], 1))}
zone = np.where(np.abs(la) < 23.5, 0, np.where(la > 0, 1, 2)); sea = Q.SEA.astype(np.float32); LAM = (1000., 3000., 10000., 30000., 100000.)
sx = lambda s: Q.sx(s).astype(np.float32)
def pat(tg, s):     # ridge per place, slopes for every penalty
    x = sx(s); G = x[fit].T.astype(float) @ x[fit]; h = (x[fit].T @ tg[fit]).astype(float); return [np.linalg.solve(G + l * np.eye(len(G)), h).astype(np.float32) for l in LAM]
des = lambda L, p, days: (L[days, p][:, :, None] * sea[days][:, None]).reshape(len(days), -1)
def loc(tg, L):     # slopes pooled over the places of a zone -> (zone, feature x season, cell)
    k = L.shape[2]; nc_ = tg.shape[1] // NP; o = np.zeros((3, 3 * k, nc_), np.float32); tt = tg.reshape(NY, nc_, NP)
    for a in range(3):
        G, h = 0, 0
        for p in np.flatnonzero(zone == a): x = des(L, p, fit); G = G + x.T.astype(float) @ x; h = h + x.T @ tt[fit, :, p]
        o[a] = np.linalg.solve(G + 1000 * np.eye(3 * k), h)
    return o
def ploc(o, L, days): return np.stack([des(L, p, days) @ o[zone[p]] for p in range(NP)], 2).reshape(len(days), -1)
def crps(s, x): a = x / s; return s * (a * erf(a / np.sqrt(2)) + np.sqrt(2 / np.pi) * np.exp(-a * a / 2) - 1 / np.sqrt(np.pi))
mo = yr[sel] * 12 + Q.T.month.to_numpy()[sel]; mu, mi = np.unique(mo, return_inverse=True); R = np.random.default_rng(0).integers(0, len(mu), (2000, len(mu)))
def ci(a, b): a, b = (np.bincount(mi, q) for q in (a, b)); return "%+.3f [%+.3f,%+.3f]" % (100 * (a.sum() / b.sum() - 1), *np.percentile(100 * (a[R].sum(1) / b[R].sum(1) - 1), [2.5, 97.5]))
zs = [z[sel][:, VI(vn)][:, BL[bn]] for vn, bn in CE]; base = [crps(1., q).sum((1, 2)) for q in zs]; save = {}
def gain(p, kind, st):       # per cell: daily sums of CRPS with the factor (mean factor 1 per place)
    p = p.reshape(len(sel), 9, NP); f = np.exp(st * p / 2) if kind == "spread log" else np.clip(1 + st * p, .25, 4) ** .5; o = []
    for i, q in enumerate(zs): g = f[:, i] / f[:, i].mean(0); o.append((crps(g[:, None], q).sum((1, 2)), np.log(g).std()))
    return o
STG = (.25, .5, .75, 1., 1.5)
for kind in ("spread log", "spread lin"):
    tg = MK[kind](); X5, X0, XB = (sx(q)[sel] for q in (P5, P0, back(P5))); B5, B0 = pat(tg, P5), pat(tg, P0); o5, o0 = loc(tg, L5), loc(tg, L0); pl = ploc(o5, L5, sel); LB = back(L5)
    Bb = pat(tg - ploc(o5, L5, np.arange(NY)), P5); arms = {}
    arms["pat"] = [X5 @ q for q in B5]; arms["loc"] = [pl]; arms["both"] = [pl + X5 @ q for q in Bb]; arms["ref same-day pat"] = [X0 @ q for q in B0]; arms["ref same-day loc"] = [ploc(o0, L0, sel)]
    arms["placebo pat"] = [XB @ q for q in B5]; arms["placebo loc"] = [ploc(o5, LB, sel)]; say("\n== " + kind + ": CRPS change %, 2019-21, best penalty and strength per cell | sd of log factor | [penalty no, strength]")
    for an_, ps in arms.items():
        res = [(gain(p, kind, s), k, s) for k, p in enumerate(ps) for s in STG]; txt = []
        for i, ce in enumerate(CE):
            g0, k, s = min(((q[0][i], q[1], q[2]) for q in res), key=lambda q: q[0][0].sum()); txt.append("%s %s %s sd %.3f [%d, %.2f]" % (*ce, ci(g0[0], base[i]), g0[1], k, s)); save[f"{kind}|{an_}|{i}"] = [k, s, 100 * (g0[0].sum() / base[i].sum() - 1)]
        print(an_, *txt, sep="\n   ", flush=True)
    np.savez(O + f"maps_{kind.split()[1]}.npz", B5=np.stack(B5), Bb=np.stack(Bb), o5=o5)
    if kind == "spread log": print("pooled local slopes (season mean) in tropics, north, south, averaged over cells:", {n: ["%.3f" % q for q in o5.reshape(3, -1, 3, 9)[:, i, 0].mean(1)] for i, n in enumerate(ln)})
np.savez(O + "pred.npz", P5=P5, L5=L5, LAM=LAM, ln=ln, zone=zone, choice_keys=list(save), choice=np.array(list(save.values()), float))
for kind, names in (("skew", CE), ("tails", CE), ("pairs", [(a, "%dx%d hPa" % (Q.Z["LEV"][i], Q.Z["LEV"][j])) for a, i, j in pr])):
    tg = MK[kind](); say("\n== " + kind + ": squared error change % against place x season mean, 2019-21, best penalty | sd of the prediction (sd of target)"); o5, o0 = loc(tg, L5), loc(tg, L0); T2 = tg[sel].reshape(len(sel), -1, NP); B5 = pat(tg, P5)
    for an_, ps in {"pat": [X5 @ q for q in B5], "loc": [ploc(o5, L5, sel)], "ref same-day pat": [X0 @ q for q in pat(tg, P0)], "ref same-day loc": [ploc(o0, L0, sel)], "placebo pat": [XB @ q for q in B5], "placebo loc": [ploc(o5, LB, sel)]}.items():
        ps = [p.reshape(T2.shape) for p in ps]; e = [((T2 - p) ** 2).sum(2) for p in ps]; e0 = (T2 ** 2).sum(2); txt = []
        for i, n in enumerate(names): k = min(range(len(ps)), key=lambda k: e[k][:, i].sum()); txt.append("%s %s %s sd %.3f (%.2f)" % (*n, ci(e[k][:, i], e0[:, i]), ps[k][:, i].std(), T2[:, i].std()))
        print(an_, *txt, sep="\n   ", flush=True)
say("done")
