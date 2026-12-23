"""Guard test for the balloon-fitted correlation table (arm B of verify_zone_balloons.py, which passed on the largest 1 km shear).
Does it hold at stations it never saw, does it repair the 95 % limit, and does it harm other outputs? Same data, layers and random numbers as that script (its first part is run as is).
Arms: S served table | H balloon residuals 2021 per lead group x zone, two-fold over stations: every station is scored with a table fitted on the other half.
Outputs, days 4-10, 2022 balloons: largest 1 km shear 0-12 and 0-18 km, strongest wind 0-12 km, 0-12 km mean u and v, wind change between about 0.5 and 6 km. Heights the balloon lacks are left out of both sides.
RULE (before the run): the table is a candidate fix when H/S <= -5 % for the largest 1 km shear 0-12 km with the interval below 0, the share of balloons above the 95 % limit is .10 or less there,
and no other output is worse by more than 1 % (upper end of the interval above +1 % and centre above +1 %). If only the limit misses, it is a partial repair. 2022 has been used before: the stations are new to the table, the year is not."""
import os
src = open(os.path.join(os.path.dirname(__file__), "verify_zone_balloons.py"), encoding="utf-8").read().split("\ndef out(")[0]
exec(src)


def crps(x, y):
    x = np.sort(x, 1); n = x.shape[1]; return np.abs(x - y[:, None]).mean(1) - (x * (2 * np.arange(1, n + 1) - n - 1)).sum(1) / (n * (n - 1))


half = np.random.default_rng(5).permutation(400) % 2; TH = {}
for h in (0, 1):
    for gi in (1, 2, 3):
        q = [i for i in range(10) if grp(i) == gi]; fit = half[A["p"]] != h; g = ch(corr(zb[fit][:, q].reshape(-1, 88)))
        for k in range(3):
            w = fit & (A["z"] == k); TH[h, gi, k] = ch(corr(zb[w][:, q].reshape(-1, 88))) if w.sum() >= 80 else g
            if gi == 1: print("half", h, "zone", k, "fit soundings", int(w.sum()))
f = np.isfinite(B["ob"][:, :44]) & np.isfinite(B["ob"][:, 44:]); o0 = np.nan_to_num(B["ob"])[:, None]; need = np.abs(W) > 0
have = np.stack([f[:, w].all(1) for w in need], 1); low = H <= 12000; gw = np.gradient(H) * low; fw = f * gw; a, b = np.argmin(abs(H - 500)), np.argmin(abs(H - 6000))


def outs(x):
    u, v = x[..., :44], x[..., 44:]; sh = np.hypot(u @ W.T, v @ W.T); n = np.maximum(fw.sum(1), 1)[:, None]
    return {"shear 0-12": np.where((have & (TOP <= 12000))[:, None], sh, -1).max(-1), "shear 0-18": np.where((have & (TOP <= 18000))[:, None], sh, -1).max(-1),
            "max wind 0-12": np.where((f & low)[:, None], np.hypot(u, v), -1).max(-1), "mean u 0-12": np.einsum("cmh,ch->cm", u, fw) / n, "mean v 0-12": np.einsum("cmh,ch->cm", v, fw) / n,
            "change .5-6": np.hypot(u[..., b] - u[..., a], v[..., b] - v[..., a])}


ok12 = (f & low).sum(1) >= .8 * low.sum(); KEEP = {k: ok12 for k in ("max wind 0-12", "mean u 0-12", "mean v 0-12")}
KEEP["change .5-6"] = f[:, a] & f[:, b]
for k, top in (("shear 0-12", 12000), ("shear 0-18", 18000)): KEEP[k] = (have & (TOP <= top)).sum(1) >= .8 * (TOP <= top).sum()
Y0 = {k: v[:, 0] for k, v in outs(o0).items()}; R = {}; rng = np.random.default_rng(2022)
for l in range(10):
    g = rng.standard_normal((len(B["n"]), M, 88))
    for arm in "SH":
        z = np.empty_like(g)
        if arm == "S": z = g @ T["S", l][0].T
        else:
            for h in (0, 1):
                for k in range(3):
                    w = (half[B["p"]] == h) & (B["z"] == k); z[w] = g[w] @ TH[h, grp(l), k].T
        for k, x in outs(B["m"][:, l, None] + B["s"][:, l, None] * z).items():
            R[arm, l, k] = crps(x, Y0[k]), Y0[k] > np.quantile(x, .95, 1), (Y0[k] >= np.quantile(x, .05, 1)) & (Y0[k] <= np.quantile(x, .95, 1))
for tx, ls in (("d1-3", range(3)), ("d4-10", range(3, 10))):
    for k in Y0:
        for zn, zw in (("all", B["z"] >= 0), ("tropics", B["z"] == 0), ("north", B["z"] == 1), ("south", B["z"] == 2)):
            w = KEEP[k] & zw; s = lambda arm: np.bincount(B["n"][w], np.mean([R[arm, l, k][0][w] for l in ls], 0), 61)[:, None]
            r = 100 * (np.array(F.boot(s("H"), s("S"))) - 1); m = lambda arm, i: np.mean([R[arm, l, k][i][w].mean() for l in ls])
            print(f"{tx:6s}{k:14s}{zn:8s} n={w.sum():4d} H/S {r[0]:+.1f} [{r[1]:+.1f},{r[2]:+.1f}] | above 95 % limit S {m('S', 1):.3f} H {m('H', 1):.3f} | inside 90 % range S {m('S', 2):.3f} H {m('H', 2):.3f}", flush=True)
