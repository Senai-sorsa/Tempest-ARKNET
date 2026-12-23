"""Goal 3 (0-100 ft): where the recipe stands at the lowest level, 2022-23 (look only), launches within 25 km of an airport report.
Truth A = the airport report (10 m wind, 2 m T) within 40 min; truth B = the balloon's own 10 m level.
Rivals: Earth-GRAM 2016 and 2026 (ratios only), the bench climatology, and the airport's own 2016-21 reports (same hour +-1 h, +-20 days).
Limits: 2 m T is compared with every rival's 10 m T, except the airport climatology which is 2 m (an advantage for it).
Reading rule, set first: a loss = CI above 0 on either truth for wind speed, u, v or T; goal = at least 5 % better on wind and T.
Usage: python z1_low_evidence.py <recipe name>"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd()
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
from earthgram_global import boot  # noqa: E402
from ra77_asos_pairs import wind_uv  # noqa: E402
from tempest.geo.holdout import locked_mask  # noqa: E402

R = "data/kit/rebuild/"
c = pd.read_csv(R + "dev_cases.csv")
p = pd.concat([pd.read_csv(R + f"ra77_asos_pad_{y}_d25.csv") for y in (2022, 2023)]).drop_duplicates("case")
idx = c[c.year.isin((2022, 2023))].reset_index().merge(p, on="case", suffixes=("", "_o"))
idx = idx[~np.asarray(locked_mask(idx.lat.to_numpy(), idx.lon.to_numpy()))].reset_index(drop=True)
ix, g, t = idx["index"].to_numpy(), idx.station.to_numpy(), pd.to_datetime(idx.time_utc)


def get(f):
    z = np.load(R + f + ".npz")
    x = {v: z[v][ix][..., 0].astype(float) for v in "uvT"}
    x["speed"] = np.hypot(x["u"], x["v"])
    return x


def airport():
    """members drawn from each airport's own past, fit years only"""
    out = {v: np.full((len(idx), 100), np.nan) for v in ("u", "v", "T", "speed")}
    rng = np.random.default_rng(0)
    for s in idx.asos.unique():
        fs = [f"data/raw/asos_global/{s}/{y}.csv" for y in range(2016, 2022)]
        fs = [f for f in fs if os.path.exists(f)]
        if not fs:
            continue
        o = pd.concat([pd.read_csv(f, na_values=["M", "VRB", "T"], usecols=["valid", "sknt", "drct", "tmpf"], low_memory=False) for f in fs])
        for k in ("sknt", "drct", "tmpf"):
            o[k] = pd.to_numeric(o[k], errors="coerce")
        w = pd.to_datetime(o.valid)
        dy, h = w.dt.dayofyear.to_numpy(), (w.dt.hour + w.dt.minute / 60).to_numpy()
        u, v = wind_uv(o.sknt, np.where(o.sknt == 0, 0, o.drct))
        T = ((o.tmpf - 32) / 1.8 + 273.15).to_numpy()
        for i in np.flatnonzero(idx.asos == s):
            dd, dh = np.abs(dy - t[i].dayofyear), np.abs(h - t[i].hour)
            near = (np.minimum(dd, 365 - dd) <= 20) & (np.minimum(dh, 24 - dh) <= 1)
            for q, a in (("w", u), ("T", T)):
                j = np.flatnonzero(near & np.isfinite(a) & (np.isfinite(v) if q == "w" else True))
                if len(j) < 100:
                    continue
                j = rng.choice(j, 100, replace=False)
                if q == "w":
                    out["u"][i], out["v"][i] = u[j], v[j]
                else:
                    out["T"][i] = T[j]
    out["speed"] = np.hypot(out["u"], out["v"])
    return out


def crps(x, y):
    f = np.full(len(y), np.nan)
    for i in range(len(y)):
        z = np.sort(x[i][np.isfinite(x[i])])
        m = len(z)
        if m >= 50 and np.isfinite(y[i]):
            f[i] = np.abs(z - y[i]).mean() - ((2 * np.arange(1, m + 1) - m - 1) * z).sum() / (m * (m - 1))
    return f


rec = get(sys.argv[1])
riv = {"Earth-GRAM 2016": get("dev_gram"), "Earth-GRAM 2026": get("dev_gram26m"), "bench clim": get("dev_clim"), "airport's own past": airport()}
z = np.load(R + "dev_truth.npz")
bal = {v: z[v][ix, 0].astype(float) for v in "uvT"}
air = {v: idx[v + "_o"].to_numpy(float) if v + "_o" in idx else idx[v].to_numpy(float) for v in "uvT"}
for y in (bal, air):
    y["speed"] = np.hypot(y["u"], y["v"])
a = np.abs(idx.lat.to_numpy())
belts = {"all": a >= 0, "0-23.5": a < 23.5, "23.5-50": (a >= 23.5) & (a < 50), "50-90": a >= 50}
print(f"{len(idx)} launches, {len(set(g))} sites; recipe minus rival, CRPS %, below 0 = recipe better; [95 % range by site]")
for tn, y in (("airport report", air), ("balloon 10 m", bal)):
    print(f"\n== truth: {tn}")
    for v in ("speed", "u", "v", "T"):
        fr = crps(rec[v], y[v])
        for rn, x in riv.items():
            fx, s = crps(x[v], y[v]), f"{v:6s} vs {rn:19s}"
            for bn, b in belts.items():
                w = b & np.isfinite(fr) & np.isfinite(fx)
                q = 100 * np.array(boot((fr - fx)[w], g[w], np.random.default_rng(1), 1000)) / fx[w].mean() if len(set(g[w])) > 2 else [np.nan] * 3
                s += f" | {bn} n{w.sum()} {q[0]:+.1f} [{q[1]:+.1f},{q[2]:+.1f}]"
            print(s)
print("\n== recipe's own shape (no rival): observed share vs member share, mean error, 5-95 % coverage")
for tn, y in (("airport", air), ("balloon", bal)):
    for bn, b in belts.items():
        w = b & np.isfinite(y["speed"])
        sp, m = y["speed"][w], rec["speed"][w]
        s = f"{tn:8s}{bn:8s}" + "".join(f" {l} {np.mean(o):.2f}/{np.mean(e):.2f}" for l, o, e in (("<1", sp < 1, m < 1), ("<2", sp < 2, m < 2), (">8", sp > 8, m > 8), (">12", sp > 12, m > 12)))
        for v in ("speed", "u", "v", "T"):
            k = b & np.isfinite(y[v])
            lo, hi = np.percentile(rec[v][k], [5, 95], axis=1)
            s += f" | {v} err {np.mean(rec[v][k].mean(1) - y[v][k]):+.2f} cov {np.mean((y[v][k] >= lo) & (y[v][k] <= hi)):.2f}"
        print(s)
k = np.isfinite(air["speed"]) & np.isfinite(bal["speed"])
print(f"\nthe two truths against each other: speed mean diff balloon - airport {np.mean((bal['speed'] - air['speed'])[k]):+.2f}, rms {np.sqrt(np.mean((bal['speed'] - air['speed'])[k] ** 2)):.2f} m/s; "
      f"T {np.nanmean(bal['T'] - air['T']):+.2f}, rms {np.sqrt(np.nanmean((bal['T'] - air['T']) ** 2)):.2f} K")
