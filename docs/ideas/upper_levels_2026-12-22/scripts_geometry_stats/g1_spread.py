"""G1 (ideas 10.1, 9.1, 10.2) and G6 (10.3). usage: g1_spread.py <work dir>
Spread above 34 km from FIVE numbers per variable, sized by the state of the day:
 log sd = a0 + a1 (z-55)/20 + b1 log(|F1a - layer| + 3) + b2 (34 km wind speed / 30) + b3 log(net's own sd). For T: |F1a - layer| -> size of the
 34 km wind departure from the layer climatology is not at hand, so |34 km wind speed| and |v at 34 km| are used.
Compared with served spread, one sd per level (const, 21 numbers) and the zone x season table (336 numbers, already proposed for v).
Fit 2016-21 (minimum CRPS, truth MERRA-2 for wind, SABER/MLS for T), test DEV 2022-23 once.
RULE (before the run): PASS if 36-70 km CRPS beats the zone x season table, day CI < 0, on MERRA-2 AND on MLS balance wind (T: on SABER/MLS),
and no band > 1 % worse than the table on MERRA-2. Breakthrough: >= 5 % better than the table, or for u (no spread repair passed so far) >= 5 % better
than served on both truths. G6: u mean weight w = w0 + w1 exp(-(|F1a-layer|/20)^2) (2 numbers), with a refitted 5-number sd: PASS if better than the
5-number spread with weight .5, CI < 0 on both truths. One repair allowed."""
from gs import *
from scipy.optimize import minimize
w = sys.argv[1]; f, e = rows(w, "fit"), rows(w, "dev"); h = (ZO / 1e3 - 55) / 20


def feat(d, i):
    sp = np.hypot(d["Xm"][:, 1, 8], d["Xm"][:, 2, 8])[:, None] / 30 * np.ones(21)
    a = np.abs(d["F"][:, i] - d["L"][:, i - 1]) if i else np.abs(d["Xm"][:, 2, 8])[:, None] * np.ones(21)
    return np.stack([np.ones_like(a), np.broadcast_to(h, a.shape), np.log(a + 3), sp, np.log(d["S"][:, i])], -1)


def fit(F, r, sub=3):
    ok = np.isfinite(r); ok &= (np.arange(len(r)) % sub == 0)[:, None]; A, y = F[ok], r[ok]
    x0 = np.r_[np.log(np.std(y)), 0, 0, 0, 0]
    g = lambda b: crps_g(y, 0.0, np.exp(np.clip(A @ b, -2, 5))).mean()
    return minimize(g, x0, method="Powell", options=dict(maxiter=40, xtol=1e-3, ftol=1e-6)).x


sdv = lambda F, b: np.exp(np.clip(F @ b, -2, 5))
for i, c in ((1, "u"), (2, "v"), (0, "T")):
    if i:
        mean = lambda d: (0.5 * d["F"][:, 1] + 0.5 * d["L"][:, 0]) if i == 1 else d["L"][:, 1]
        Yf, tr = f["Y"][:, i - 1], (("MERRA-2", e["Y"][:, i - 1]), ("balance", e["yb"][:, i - 1])); srv = e["su"] if i == 1 else np.sqrt(e["Lv"][:, 1])
    else:
        mean = lambda d: d["F"][:, 0]; Yf, tr = f["yT"], (("SABER/MLS", e["yT"]),); srv = np.sqrt(e["Fv"][:, 0])
    mf, me = mean(f), mean(e); r = Yf - mf
    b = fit(feat(f, i), r); s5 = sdv(feat(e, i), b); tab, con = table(f, r * r, e)
    print(f"\n{c}: five numbers", np.round(b, 3), "| sd 5-95 %% of rows at 50 km %.1f-%.1f" % tuple(np.percentile(s5[:, 7], [5, 95])))
    if i == 1:
        D = lambda d: np.exp(-((d["F"][:, 1] - d["L"][:, 0]) / 20) ** 2)
        x, y, k = f["F"][:, 1] - f["L"][:, 0], f["Y"][:, 0] - f["L"][:, 0], np.isfinite(f["Y"][:, 0])
        A = np.stack([x[k], (x * D(f))[k]], 1); wt = np.linalg.lstsq(A / sdv(feat(f, 1), b)[k][:, None], y[k] / sdv(feat(f, 1), b)[k], rcond=None)[0]
        mw = lambda d: d["L"][:, 0] + (wt[0] + wt[1] * D(d)) * (d["F"][:, 1] - d["L"][:, 0])
        bw = fit(feat(f, 1), f["Y"][:, 0] - mw(f)); print("  weight: far %.2f, near %.2f" % (wt[0], wt.sum()))
    for tn, y in tr:
        C = {"served": score(y, me, srv), "const": score(y, me, con), "table": score(y, me, tab), "five": score(y, me, s5)}
        print(f" truth {tn}: rows {np.isfinite(y[:, 10]).sum()} days {len(np.unique(e['day']))}, served CRPS", " ".join("%.2f" % np.nanmean(C["served"][:, bi(*B)]) for B in BANDS))
        S = dict(served=srv, const=con, table=tab, five=s5)
        for k in ("const", "table", "five"): line(k + " vs served", C[k], C["served"], e["day"], cover(y, me, S[k]))
        print("  served", cover(y, me, srv)); line("five vs table", C["five"], C["table"], e["day"]); line("five vs const", C["five"], C["const"], e["day"])
        if i == 1: line("G6 weight vs five", score(y, mw(e), sdv(feat(e, 1), bw)), C["five"], e["day"])
        eq = np.abs(e["lat"]) < 15
        if np.isfinite(y[eq]).any(): print("  |lat|<15 five vs served %.1f %%, table vs served %.1f %%" % tuple(100 * np.nanmean(C[k][eq][:, Q]) / np.nanmean(C["served"][eq][:, Q]) - 100 for k in ("five", "table")))
