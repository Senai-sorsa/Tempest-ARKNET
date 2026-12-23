"""Result 2: T near the ground blended with the station's own balloon climatology. Own bank: all balloons of the station, same month, launch hour within 2 h, 100 mid-quantiles per height (>= 10 values).
Bank years: 1991-2018 for the refit on the 2019-21 cases (so no judged year is inside), 1991-2020 for DEV.
RULES, written before the run. Refit: weight w0 and fade (full up to z1, zero at z2) with the lowest mean of the relative change of fair CRPS in T 0-1 and 1-5 km, 2019-21, raw swap benches b5, mean of a, b, c.
DEV once with that choice. SURVIVES if, on top of the full post stack and on each of a, b, c: T 0-1 km gains >= 1 % with station-block CI < 0 and the same sign in 2022 and 2023; no scored T cell, tail or path > 0.5 % worse with CI > 0;
and with the lapse cap last the share above 10.5 K/km (500-1000 m) is <= the share of the balloons + 0.2 points and not above the full stack without the blend by more than 0.1 points.
Usage: python clim.py"""
import os, sys
D = "docs/ideas/deep_research_2026-12-21/"; sys.path[:0] = [".", "scripts/global", D + "scripts_verify_post_stack"]
from common import *
def fair(x, y): x = np.sort(x, 1); m = x.shape[1]; q = (2 * np.arange(1, m + 1) - m - 1)[None, :, None]; return np.abs(x - y[:, None]).mean(1) - (q * x).sum(1) / (m * (m - 1))
def bank(c, last):
    out = np.full((len(c), 100, len(H)), np.nan)
    for s, g in c.groupby("station"):
        t, _, _, _, p = EG.load_station(os.path.join(EG.ROOT, "data", "igra_heights", s + ".npz")); m = np.asarray(t.year <= last); t, T = t[m], p["T"][m]; assert t.year.max() <= last; memo = {}
        for i, q in zip(g.index, pd.to_datetime(g.time_utc)):
            if (q.month, q.hour) not in memo:
                z = T[(t.month == q.month) & (np.abs((t.hour - q.hour + 12) % 24 - 12) <= 2)]; memo[q.month, q.hour] = np.where(np.isfinite(z).sum(0) >= 10, np.nanquantile(z, (np.arange(100) + .5) / 100, axis=0), np.nan) if len(z) >= 10 else np.full((100, len(H)), np.nan)
            out[i] = memo[q.month, q.hour]
    return out
def mix(x, q, w0, z1, z2): d = np.take_along_axis(q, rk(x), 1) - x; return x + w0 * np.clip((z2 - H) / (z2 - z1), 0, 1) * np.where(np.isfinite(d), d, 0)
b01, b15 = H <= 1000, (H > 1000) & (H <= 5000)
# ---- refit, 2019-21
FAD = [(500, 1000), (500, 1500), (1000, 2000), (1000, 3000), (2000, 4000), (3000, 6000)]; WS = np.arange(0, 1.01, .1); tot = np.zeros((3, len(FAD), len(WS), 2)); yrs = None
for a_ in "abc":
    c, y, x = load("b5_cases.csv", "b5_truth.npz", f"b5_lr4nf4k_msw3{a_}.npz", 2021); assert c.year.min() == 2019; j = H <= 6000
    if yrs is None: Q = bank(c, 2018); yrs = c.year.to_numpy(); print("2019-21 cases with a climatology at 500 m: %.3f" % np.isfinite(Q[:, 0, np.argmin(abs(H - 500))]).mean())
    q = np.sort(x["T"], 1); d = np.where(np.isfinite(Q), Q - q, 0)
    for fi, (z1, z2) in enumerate(FAD):
        pw = np.clip((z2 - H) / (z2 - z1), 0, 1)
        for wi, w0 in enumerate(WS):
            e = fair((q + w0 * pw * d)[..., j], y["T"][:, j])
            for u in range(3): m = yrs == 2019 + u; tot[u, fi, wi] += [np.nansum(np.nanmean(e[m][:, b[j]], 1)) for b in (b01, b15)]
def rel(t): return 100 * (t / t[:, :1] - 1)
A = rel(tot.sum(0)); J = A.mean(-1); fi, wi = np.unravel_index(J.argmin(), J.shape); (z1, z2), w0 = FAD[fi], WS[wi]
print("change of CRPS %, T 0-1 / 1-5 km, 2019-21, by weight", WS.round(1)); [print("  fade", f, " ".join("%+.1f/%+.1f" % tuple(v) for v in A[i])) for i, f in enumerate(FAD)]
print("CHOSEN w0 %.1f fade %s-%s m; weight chosen by each single year at fade 1-2 km: %s" % (w0, z1, z2, [WS[rel(tot[u])[2].mean(-1).argmin()].round(1) for u in range(3)]), "0-1 km only:", [WS[rel(tot[u])[2][:, 0].argmin()].round(1) for u in range(3)], flush=True)
# ---- DEV, once
src = open(D + "scripts_main/full_post_stack.py", encoding="utf-8").read().split("def sc(x):")[0]; QD = None
def share(T, a, b, lim=10.5): j = np.flatnonzero((H >= a) & (H <= b)); q = -1000 * np.diff(T[..., j], axis=-1) / np.diff(H[j]); q = q[np.isfinite(q)]; return 100 * (q > lim + .01).mean()
for a_ in "abc":
    sys.argv = ["x", a_]; n = {"__file__": os.path.abspath(D + "scripts_main/full_post_stack.py"), "__name__": "part"}; exec(src, n); cd, Y, X, F, x3, cap = (n[k] for k in ("cd", "Y", "X", "x4", "x3", "cap")); sd = n["sd"]; assert cd.year.min() == 2022 and cd.year.max() == 2023
    if QD is None: QD = bank(cd, 2020); print("DEV cases with a climatology at 500 m: %.3f" % np.isfinite(QD[:, 0, np.argmin(abs(H - 500))]).mean())
    ch, cl = (w0, z1, z2), (.3, 1000, 2000); T = {"stack": X["T"], "stack+chosen": mix(X["T"], QD, *ch), "stack+claim": mix(X["T"], QD, *cl), "full": F["T"], "full+chosen, cap first": mix(F["T"], QD, *ch), "full+chosen, cap last": cap(mix(x3["T"], QD, *ch)), "full+claim, cap last": cap(mix(x3["T"], QD, *cl))}
    def sc(t):
        x = {"u": F["u"].astype(np.float32), "v": F["v"].astype(np.float32), "T": t.astype(np.float32)}; o = {}
        for s in range(0, len(cd), 128):
            for k, q in RE.scores(x, Y, np.arange(s, min(len(cd), s + 128))).items(): o.setdefault(k, []).append(q)
        o = {k: np.concatenate(q) for k, q in o.items() if "T" in k}; o.update({k: q for k, q in RE.tails(x, Y, np.arange(len(cd)), sd).items() if "T" in k}); e = fair(t, Y["T"]); o.update({"fair T 0-1": np.nanmean(e[:, b01], 1), "fair T 1-5": np.nanmean(e[:, b15], 1)})
        for a, b in ((0, 5000), (1000, 18000)): o[f"path {a//1000}-{b//1000}"] = cr(lay(t, a, b), lay(Y["T"], a, b))
        lo, hi = np.percentile(t, [5, 95], axis=1); cv[id(t)] = np.nanmean(np.where(np.isfinite(Y["T"]), (Y["T"] >= lo) & (Y["T"] <= hi), np.nan)[:, b01]); return o
    cv = {}; S = {k: sc(t) for k, t in T.items()}; f = boots(sd); yv = cd.year.to_numpy(); print()
    for k, r in (("stack+chosen", "stack"), ("stack+claim", "stack"), ("full+chosen, cap first", "full"), ("full+chosen, cap last", "full"), ("full+claim, cap last", "full")):
        o = {m: f(S[k][m], S[r][m]) for m in S[k]}; bad = [m for m, q in o.items() if q != "n/a" and float(q.split()[0]) > .5 and float(q.split("[")[1].split(",")[0]) > 0]
        print(a_, f"{k:24s} vs {r:5s} 0-1 {o['fair T 0-1']} years", " ".join("%+.2f" % (100 * (np.nanmean(S[k]["fair T 0-1"][yv == u]) / np.nanmean(S[r]["fair T 0-1"][yv == u]) - 1)) for u in (2022, 2023)), "| 1-5", o["fair T 1-5"], "| path 0-5", o["path 0-5"], "| path 1-18", o["path 1-18"], "| worse:", {m: o[m] for m in bad})
    print(a_, "share > 10.5 K/km at 0-1000 | 500-1000 m, 90 %% cover 0-1 km: balloons %.2f | %.2f ;" % (share(Y["T"], 0, 1000), share(Y["T"], 500, 1000)), "; ".join("%s %.2f | %.2f, %.3f" % (k, share(t, 0, 1000), share(t, 500, 1000), cv[id(t)]) for k, t in T.items()), flush=True)
