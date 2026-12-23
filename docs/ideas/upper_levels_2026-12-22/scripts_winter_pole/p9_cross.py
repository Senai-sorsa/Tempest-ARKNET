"""T6 (follows from the side finding of T4): is the gain of a linear corrector on the planned winter-pole wind real, or does it only copy the truth it was fitted on? Mode C (no live data).
Written before the run. Planned mean: u = half F1a + half layer, v = 1/4 F1a + 3/4 layer (no tide). Correction = ridge (.03 x rows, per level, per hemisphere) of truth - planned mean on
 S: season and latitude only;  W: S + F1a mean + layer mean (= better weights);  O: W + own 18-34 km column.
Fitted on the balance wind (B), on MERRA-2 (M), or the mean of the two corrections (BM); winters 2006-21, |lat| >= 45, winter half. No hour as input (rows are at 0 and 12 UTC only).
Judges: the truth NOT used for the fit (judged winter left out; perfect 34 km column), and ROCKETSONDES 1969-88 poleward of 50 N in winter with the poor inputs of g0_prep (8 members' mean, launches of other decades, nobody fitted on them).
Spread: every arm gets its own honest rms: per level from the other winters / the other stations. CRPS % at 36-70 km against the planned mean with its own honest rms.
PASS (u and v apart): one arm of kind BM is >= 5 % better on rockets, interval over station-winters below 0, better at >= 5 of 6 stations; AND the same arm fitted on one truth is better on the other, both ways, interval over winters below 0.
KILL: rockets < 2 % better or worse. In between: weak. Usage: p9_cross.py WP rock.npz"""
from p3_ceiling import *
from common import predict, uf
import w1_wind as W1
def sea(la, doy): w = 2 * np.pi * doy / 365.25; g = abs(la) / 60; return np.stack([f(k * w) * h for k in (1, 2) for f in (np.cos, np.sin) for h in (np.ones(len(la)), g)] + [g, g ** 2], 1)
NT, LY, MR = [], [], []
for y in range(2006, 2024):
    if not os.path.exists(f"{WP}/f_{y}.npz"): continue
    with np.load(f"{WP}/wp_{y}.npz") as z: d = {k: z[k] for k in ("X", "lat", "lon", "month", "doy", "hour", "year")}
    NT.append(np.concatenate([predict({k: v[i:i + 1500] for k, v in d.items()})[1][:, 1:3] for i in range(0, len(d["lat"]), 1500)]).astype("f4")); MR.append(d["X"][:, 1:3][:, :, uf.OUT_K])
    LY.append(np.stack([W1.layer(d, c, d["X"][:, i, uf.K34].astype(float))[0] for i, c in ((1, "u"), (2, "v"))], 1).astype("f4"))
NT, LY, MR = map(np.concatenate, (NT, LY, MR)); S0 = sea(M["lat"].astype(float), M["doy"].astype(float))
R = {k: v for k, v in np.load(sys.argv[2]).items()}; rl = R["lat"].astype(float); qr = (rl >= 50) & (np.cos(2 * np.pi * (R["doy"] - 10) / 365.25) > .5); R = {k: v[qr] for k, v in R.items()}; rl = rl[qr]
rw = R["year"].astype(int) + (R["month"].astype(int) >= 6); ru = np.unique(np.char.add(R["st"].astype(str), rw.astype(str)), return_inverse=True)[1]; sts = np.unique(R["st"])
print("rockets", len(rl), "station-winters", ru.max() + 1, "stations", dict(zip(*[a.tolist() for a in np.unique(R["st"], return_counts=True)])))
def solve(F, Y, w, qs):
    """normal equations per winter; returns left-out prediction for all rows of this hemisphere and a function for new rows"""
    m, s = F.mean(0), F.std(0) + 1e-6; g = np.c_[np.ones(len(F)), (F - m) / s]; P = np.full(Y.shape, np.nan); I = np.eye(g.shape[1]); I[0, 0] = 0; C = np.zeros((g.shape[1], 21))
    for k in range(21):
        ok = np.isfinite(Y[:, k]) & qs
        if ok.sum() < 500: continue
        A = g[ok].T @ g[ok]; b = g[ok].T @ Y[ok, k]; n_ = ok.sum()
        for v in np.unique(w):
            i = ok & (w == v); P[w == v, k] = g[w == v] @ np.linalg.solve(A - g[i].T @ g[i] + .03 * (n_ - i.sum()) * I, b - g[i].T @ Y[i, k])
        C[:, k] = np.linalg.solve(A + .03 * n_ * I, b)
    return P, lambda x: np.c_[np.ones(len(x)), (x - m) / s] @ C
def rcrps(E):
    c = np.full(E.shape, np.nan)
    for a in sts: i = R["st"] == a; c[i] = crps_g(E[i], 0 * E[i], np.sqrt(np.nanmean(E[~i] ** 2, 0)))
    return c
fitr = ~dev & (M["kind"] == 0)
for c, i, wt in (("u", 0, .5), ("v", 1, .25)):
    net, ly = NT[:, i], LY[:, i]; pl = wt * net + (1 - wt) * ly; T = {"B": M["e" + c] + net - pl, "M": MR[:, i] - pl}
    rn, rL = R["F"][:, i + 1].astype(float), R["L"][:, i].astype(float); rp = wt * rn + (1 - wt) * rL; RE = R["Y"][:, i] - rp
    sets = {"S": (S0, sea(rl, R["doy"])), "W": (np.c_[S0, net[:, C3], ly[:, C3]], np.c_[sea(rl, R["doy"]), rn[:, C3], rL[:, C3]])}
    sets["O"] = (np.c_[sets["W"][0], M["own"]], np.c_[sets["W"][1], R["Xm"].reshape(len(rl), -1)])
    print(f"\n{c}: rocket rms and mean error of the planned mean by band " + " ".join("%.1f(%+.1f)" % (np.sqrt(np.nanmean(RE[:, K] ** 2)), np.nanmean(RE[:, K])) for K in B)); r0 = rcrps(RE)
    for a, (F, G) in sets.items():
        P = {t: np.full(net.shape, np.nan) for t in T}; rq = {}
        for t in T:
            for h in (False, True):
                j = np.flatnonzero(fitr & (S == h)); P[t][j], f = solve(F[j].astype(float), T[t][j].astype(float), win[j], np.ones(len(j), bool))
                if not h: rq[t] = f(G.astype(float))
        for t, o in (("B", "M"), ("M", "B"), ("B", "B"), ("M", "M")):
            Y = T[o]; q = fitr & pole; k = np.isfinite(P[t]) & np.isfinite(Y); Yk = np.where(k, Y, np.nan); x, b = crps(Yk, P[t], q)[q], crps(Yk, 0 * Y, q)[q]
            print(f"  {a} fit {t} judge {o}{'  (own truth)' if t == o else ''}: " + " ".join("%+6.1f" % (100 * np.nanmean(x[:, K]) / np.nanmean(b[:, K]) - 100) for K in B) + " | 36-70 %+.1f [%+.1f, %+.1f]" % boot(np.nanmean(x[:, Q], 1), np.nanmean(b[:, Q], 1), win[q]), flush=True)
        for t in ("B", "M", "BM"):
            p = (rq["B"] + rq["M"]) / 2 if t == "BM" else rq[t]; x = rcrps(RE - p); m = boot(np.nanmean(x[:, Q], 1), np.nanmean(r0[:, Q], 1), ru); s = [100 * np.nanmean(x[R["st"] == e][:, Q]) / np.nanmean(r0[R["st"] == e][:, Q]) - 100 for e in sts]
            print(f"  {a} fit {t} ROCKETS: " + " ".join("%+6.1f" % (100 * np.nanmean(x[:, K]) / np.nanmean(r0[:, K]) - 100) for K in B) + " | 36-70 %+.1f [%+.1f, %+.1f]" % m + " | stations " + " ".join("%+.0f" % v for v in s), flush=True)
