"""Recipe against Earth-GRAM 2016/2026 and the station climatology in the lowest 500 m, on all DEV rows and on rows whose low winds (or T) were really measured. DEV 2022-23, look only, ratios only.
Straight = u and v (or T) at 10-300 m lie on one line within .16. The impossible 10 m reports (> 25 m/s and > 2.5 times the wind at 100-300 m) are left out of the measured set."""
import os; S0 = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "h1_weak_cells.py"), encoding="utf8").read()
exec(S0.split("al = d.lat.abs()")[0].replace('S = {}', 'S = {}; Q0 = {}').replace("    o = quant(q)\n", "    o = quant(q); g0 = np.hypot(q['u'], q['v']); o['gain 10 m up'] = g0 - g0[..., :1]\n").replace("to = quant(Y);", "to = quant(Y); g0 = np.hypot(Y['u'], Y['v']); to['gain 10 m up'] = g0 - g0[..., :1];"))
Z = H[:6]; f = (Z - 10) / (Z[-1] - 10); print("heights", Z.tolist())
ln = lambda a: abs(a[:, :6] - (a[:, :1] + (a[:, 5:6] - a[:, :1]) * f)).max(1); sw = np.maximum(ln(Y["u"]), ln(Y["v"])) < .16; sT = ln(Y["T"]) < .16
sp = np.hypot(Y["u"], Y["v"]); bad = (sp[:, 0] > 25) & (sp[:, 0] > 2.5 * np.nanmax(sp[:, 2:6], 1)); print("rows", len(d), "straight wind", sw.mean().round(3), "straight T", sT.mean().round(3), "impossible", bad.sum())
for r in ("g16", "g26", "clim"):
    print(f"== recipe against {r}: score difference %, all rows | measured rows")
    for n, L in (("u", (0, 1, 2, 3, 5)), ("v", (0, 1, 2, 3, 5)), ("speed", (0, 1, 2, 3, 5)), ("gain 10 m up", (1, 2, 3, 5)), ("T", (0, 1, 2, 3, 5))):
        for j in L:
            o = []
            for w in (np.ones(len(d), bool), ~sT if n == "T" else ~sw & ~bad):
                p, q = S["recipe", n][:, j], S[r, n][:, j]; k = np.isfinite(p) & np.isfinite(q) & w; P, Q = (np.array([x[k & (st == s)].sum() for s in us]) for x in (p, q)); h = 100 * (P[bt].sum(1) / Q[bt].sum(1) - 1); o.append(f"{100 * (P.sum() / Q.sum() - 1):+6.1f} [{np.nanquantile(h, .025):+.1f},{np.nanquantile(h, .975):+.1f}] n={k.sum()}")
            print(f"  {n:13s}{H[j]:5.0f} m ", " | ".join(o), flush=True)
