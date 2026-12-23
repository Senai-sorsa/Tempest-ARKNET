"""Goal 3: pull the lowest levels part of the way to the site's own recent past, member ranks kept (so the pairing with other heights stays).
Past = the site's own balloons, same hour +-1.5 h, +-30 days, last 7 years before the case set (at least 40). For each of u, v, T and height 10-1000 m:
member value -> member + w (past quantile at the member's rank - member). Then the 10 m to 300 m wind SPEED is blended the same way with its own weight, direction kept.
w is fitted on 2019-21 (past 2012-18), then used once on 2022-23 (past 2015-21).
Rules, set before the 2022-23 run: (1) speed at 10 m at least 5 % better, range below 0, on the balloon truth; (2) u, v, T at 10-300 m no range above 0, on both truths; (3) speed step 10-100 m, 10-300 m and T step 10-300 m no range above 0;
(4) share under 2 m/s nearer the observed one or within .02; (5) 5-95 % coverage at 10 m between .86 and .93.
Usage: python z2_site_blend.py <2019-21 recipe npz path> <2022-23 recipe name>"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd()
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
from earthgram_global import boot, heights  # noqa: E402

R, NZ = "data/kit/rebuild/", 9
H = np.asarray(heights(), float)[:NZ]
WS = np.arange(0, 1.01, .1)
V = ("u", "v", "T", "speed")


def crps(x, y):
    x, m = np.sort(x, 1), x.shape[1]
    r = (2 * np.arange(1, m + 1) - m - 1).reshape((1, m) + (1,) * (x.ndim - 2))
    return np.abs(x - y[:, None]).mean(1) - (x * r).sum(1) / (m * (m - 1))


def load(path, cases, truth, keep):
    z, t = np.load(path), np.load(R + truth)
    c = pd.read_csv(R + cases)[keep].reset_index(drop=True)
    x = {v: z[v][keep][..., :NZ].astype(float) for v in "uvT"}
    y = {v: t[v][keep][:, :NZ].astype(float) for v in "uvT"}
    for q in (x, y):
        q["speed"] = np.hypot(q["u"], q["v"])
    y["speed"][y["speed"] > 60] = np.nan
    return c, x, y


def past(c, last):
    """quantiles (case, 100, height) of the site's own balloons"""
    lev = (np.arange(100) + .5) / 100
    P = {v: np.full((len(c), 100, NZ), np.nan) for v in V}
    t = pd.to_datetime(c.time_utc)
    for s in c.station.unique():
        f = f"data/igra_heights/{s}.npz"
        if not os.path.exists(f):
            continue
        with np.load(f, allow_pickle=True) as q:
            w = pd.DatetimeIndex(q["time"])
            k = np.asarray((w.year <= last) & (w.year > last - 7))
            if not k.any():
                continue
            assert np.allclose(q["heights"][:NZ], H)
            w = w[k]
            o = {v: np.where(q[v][k][:, :NZ] < -9000, np.nan, q[v][k][:, :NZ] / 10.) for v in "uvT"}
        o["speed"] = np.hypot(o["u"], o["v"])
        dy, h = w.dayofyear.to_numpy(), w.hour.to_numpy() + w.minute.to_numpy() / 60
        for i in np.flatnonzero(c.station == s):
            dd, dh = np.abs(dy - t[i].dayofyear), np.abs(h - t[i].hour)
            m = (np.minimum(dd, 365 - dd) <= 30) & (np.minimum(dh, 24 - dh) <= 1.5)
            if m.sum() < 40:
                continue
            for v in V:
                a = o[v][m]
                ok = np.isfinite(a).sum(0) >= 40
                if ok.any():
                    P[v][i][:, ok] = np.nanquantile(a[:, ok], lev, axis=0)
    return P


def blend(x, p, w):
    r = np.argsort(np.argsort(x, 1), 1)
    q = np.take_along_axis(p, r, 1)
    return np.where(np.isfinite(q), x + w * (q - x), x)


def smooth(w):
    k = np.exp(-.5 * (np.arange(NZ)[:, None] - np.arange(NZ)) ** 2)
    return (k / k.sum(1, keepdims=True)) @ w


def fit(x, p, y):
    s = np.stack([np.nanmean(np.where(np.isfinite(p[:, 0]), crps(blend(x, p, w), y), np.nan), 0) for w in WS])
    return smooth(WS[s.argmin(0)]), s


def apply(x, P, W):
    n = {v: blend(x[v], P[v], W[v]) for v in "uvT"}
    s0 = np.hypot(n["u"], n["v"])
    s1 = np.maximum(blend(s0, P["speed"], W["speed"]), 0)
    g = s1 / np.maximum(s0, 1e-6)
    n["u"], n["v"] = n["u"] * g, n["v"] * g
    n["speed"] = np.hypot(n["u"], n["v"])
    return n


b = pd.read_csv(R + "b5_cases.csv")
cb, xb, yb = load(sys.argv[1], "b5_cases.csv", "b5_truth.npz", np.ones(len(b), bool))
Pb = past(cb, 2018)
W = {}
for v in "uvT":
    W[v], s = fit(xb[v], Pb[v], yb[v])
n = {v: blend(xb[v], Pb[v], W[v]) for v in "uv"}
W["speed"], s = fit(np.hypot(n["u"], n["v"]), Pb["speed"], yb["speed"])
W["speed"][H > 300] = 0
print("weights fitted on 2019-21, by height", H.astype(int).tolist())
for v in V:
    print(f"  {v:6s}", np.round(W[v], 2).tolist())

d = pd.read_csv(R + "dev_cases.csv")
keep = d.year.isin((2022, 2023)).to_numpy()
cd, xd, yd = load(R + sys.argv[2] + ".npz", "dev_cases.csv", "dev_truth.npz", keep)
air = cd[["case"]].merge(pd.concat([pd.read_csv(R + f"ra77_asos_pad_{q}_d25.csv") for q in (2022, 2023)]).drop_duplicates("case"), on="case", how="left")
ya = {v: air[v].to_numpy(float)[:, None] for v in "uvT"}
ya["speed"] = np.hypot(ya["u"], ya["v"])
i100, i300 = int(np.argmin(abs(H - 100))), int(np.argmin(abs(H - 300)))
steps = {"speed 100-10": ("speed", i100), "speed 300-10": ("speed", i300), "T 300-10": ("T", i300)}
for nm, c, x, y, P in (("2019-21 (fit years)", cb, xb, yb, Pb), ("2022-23 (judge)", cd, xd, yd, past(cd, 2021))):
    N, g = apply(x, P, W), c.station.to_numpy()
    has = np.isfinite(P["speed"][:, 0, 0]) | np.isfinite(P["T"][:, 0, 0])
    lat = np.abs(c.lat.to_numpy())
    print(f"\n== {nm}: {has.sum()} of {len(c)} cases with own past, {len(set(g[has]))} sites; blended minus recipe, CRPS %, below 0 = better")

    def line(a, bb, t, k):
        f0, f1 = crps(a, t), crps(bb, t)
        k = k & np.isfinite(f0) & np.isfinite(f1)
        q = 100 * np.array(boot((f1 - f0)[k], g[k], np.random.default_rng(1), 1000)) / f0[k].mean()
        return f"{q[0]:+.1f} [{q[1]:+.1f},{q[2]:+.1f}]"

    for v in V:
        print(f"  {v:6s} balloon " + " ".join(f"| {int(H[j])} m {line(x[v][..., j], N[v][..., j], y[v][:, j], has)}" for j in range(NZ)))
        print("         at 10 m " + " ".join(f"| {bn} {line(x[v][..., 0], N[v][..., 0], y[v][:, 0], has & w)}" for bn, w in (("0-23.5", lat < 23.5), ("23.5-50", (lat >= 23.5) & (lat < 50)), ("50-90", lat >= 50))))
        if c is cd:
            print(f"         airport report {line(x[v][..., 0], N[v][..., 0], ya[v][:, 0], has)}")
    for q, (v, j) in steps.items():
        print(f"  step {q:13s} {line(x[v][..., j] - x[v][..., 0], N[v][..., j] - N[v][..., 0], y[v][:, j] - y[v][:, 0], has)}")
    for tn, t in (("balloon", y),) + ((("airport", ya),) if c is cd else ()):
        k = has & np.isfinite(t["speed"][:, 0])
        o = t["speed"][k, 0]
        s = f"  {tn}: observed/recipe/blended share " + " ".join(f"{l} {np.mean(f(o)):.2f}/{np.mean(f(x['speed'][k][..., 0])):.2f}/{np.mean(f(N['speed'][k][..., 0])):.2f}" for l, f in (("<1", lambda a: a < 1), ("<2", lambda a: a < 2), (">8", lambda a: a > 8), (">12", lambda a: a > 12)))
        for v in V:
            kk = has & np.isfinite(t[v][:, 0])
            r = []
            for e in (x, N):
                lo, hi = np.percentile(e[v][kk][..., 0], [5, 95], axis=1)
                r.append(np.mean((t[v][kk, 0] >= lo) & (t[v][kk, 0] <= hi)))
            s += f" | {v} cov {r[0]:.2f}->{r[1]:.2f}"
        print(s)
