"""Pressure and density 40-76 km by belt and season: is the drawn size right? SABER, true-day column below 34 km, hydrostatic from the true 34 km pressure.
Arms: served (F1a sd, 6 km links), factor (s1.177 mean curve + sd factor), learned (s1.179 matrices + curve). Fault = seen / drawn outside .80-1.25 or beyond the drawn 99.8 % range > 1 %.
Usage: p2_above34.py <first year> <last year>; matrices were fitted on 2016-21, so only 2022-23 is unseen for 'learned' and 'factor'."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *

y0, y1 = map(int, sys.argv[1:3])
KIND = sys.argv[3] if len(sys.argv) > 3 else "saber"
d = load(KIND, y0, y1)
_, mu, sd = predict(d)
n = len(mu)
cf = np.load(os.path.join(HERE, "..", "scripts_wind_referee", "curve_fit.npz"))
ts = dict(np.load(os.path.join(HERE, "..", "scripts_any_date", "t_shape.npz")))
mon = d["month"].astype(int)
lat = d["lat"]
win = np.isin((mon + 6 * (lat < 0)) % 12, [10, 11, 0, 1, 2, 3])
cell = np.digitize(abs(lat), [25, 50]) * 2 + win
dz = np.diff(np.r_[34e3, ZO])
y = np.where((d["y"] > 150) & (d["y"] < 330), d["y"], np.nan)
T34 = d["T"][:, 0].astype(float)
lp34 = d["lnrho"][:, 0] + np.log(RD * T34)
lr = np.where(np.isfinite(y), d["lr"], np.nan)
lp = lr + np.log(RD * y)
R6 = np.exp(-.5 * ((ZO[:, None] - ZO[None]) / 6000.) ** 2)
K = np.einsum("cij,ckj->cik", ts["chol"], ts["chol"])
arms = dict(served=(mu[:, 0], sd[:, 0], None), factor=(mu[:, 0] + cf["curve"], sd[:, 0] * cf["sdk"], None), learned=(mu[:, 0] + ts["curve"], sd[:, 0], K))
G = [("all", cell >= 0)] + [(f"{b} {'winter' if w else 'other'}", cell == 2 * i + w) for i, b in enumerate(("<25", "25-50", ">50")) for w in (0, 1)]
print(KIND.upper(), y0, y1, "profiles", n)
for h in (46, 56, 66, 74):
    j = int(np.argmin(abs(ZO - h * 1000)))
    for q in ("p", "rho"):
        out = {}
        for a, (m, s, C) in arms.items():
            Tk = np.concatenate([T34[:, None], m], 1)
            w = np.zeros((n, 21))
            for k in range(j + 1):
                w[:, k] = .5 * (dz[k] + (dz[k + 1] if k < j else 0)) * G0 / RD / m[:, k] ** 2
            pred = lp34 - G0 / RD * np.sum(.5 * (1 / Tk[:, 1:j + 2] + 1 / Tk[:, :j + 1]) * dz[:j + 1], 1)
            t = lp[:, j]
            if q == "rho":
                pred = pred - np.log(RD * m[:, j])
                w[:, j] -= 1 / m[:, j]
                t = lr[:, j]
            v = w * s
            var = np.einsum("ni,ij,nj->n", v, R6, v) if C is None else np.einsum("ni,nij,nj->n", v, C[cell], v)
            out[a] = (t - pred, np.sqrt(var))
        for g, mk in G:
            mk = mk & np.isfinite(out["served"][0])
            r = f"{q:3s} {ZO[j]/1000:.0f} km {g:12s} n {mk.sum():5d}"
            for a in arms:
                e, s = out[a][0][mk], out[a][1][mk]
                sc = crps_g(e, 0., s).mean()
                if a == "served":
                    sc0 = sc
                    r += f" seen rms {100*np.sqrt((e**2).mean()):4.1f} %"
                r += f" | {a}: mean {100*e.mean():+.1f} size {np.sqrt((e**2).mean()/(s**2).mean()):.2f} beyond {100*np.mean(abs(e/s) > 3.09):.1f} % CRPS {100*(sc/sc0-1):+.1f}"
            print(r)
