"""Zonal mean T by calendar month, 5 deg latitude and ln p for MLS and SABER, 2004-2021 (days 1, 11, 21). Usage: zm.py <out.npz>
Up- and downgoing half orbits are averaged with equal weight, so the daily tide drops out; a 12 h tide does not."""
import sys, glob, os, numpy as np
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); G = np.linspace(np.log(20.), np.log(.02), 47); LAT = np.arange(-80, 81, 5.)
def one(a):
    q, f = a; d = np.load(f); la = d["lat"].astype(float); T = d["T"].astype("f8")
    if q == "mls":
        ok = (d["status"] % 2 == 0) & (d["quality"] > .9) & (d["convergence"] < 1.03); T = np.where((d["T_prec"] > 0) & ok[:, None], T, np.nan)
        x = np.log(d["p_hpa"].astype(float)); P = np.stack([np.interp(-G, -x, t) for t in T])
    else:
        L = d["lnp_hpa"].astype(float); P = np.full((len(T), len(G)), np.nan)
        for i in range(len(T)):
            o = np.isfinite(T[i]) & np.isfinite(L[i])
            if o.sum() > 40: P[i] = np.interp(-G, -L[i][o], T[i][o], left=np.nan, right=np.nan)
    P[(P < 130) | (P > 340)] = np.nan
    up = np.gradient(la) > 0; b = np.round((la + 80) / 5).astype(int); out = np.full((2, len(LAT), len(G)), np.nan)
    for s in (0, 1):
        for j in range(len(LAT)):
            m = (b == j) & (up == s)
            if m.sum() >= 6: out[s, j] = np.nanmean(P[m], 0)
    n = os.path.basename(f); y, dd = int(n[:4]), int(n[5:8]); mo = (np.datetime64(f"{y}-01-01") + dd - 1).astype("M8[M]").astype(int) % 12
    return y, mo, out.mean(0)
o = {"G": G, "LAT": LAT}
for q in ("mls", "saber"):
    fs = [f for f in sorted(glob.glob(f"{ROOT}/data/raw/sat_d8/{q}/*.npz")) if 2004 <= int(os.path.basename(f)[:4]) <= 2021]
    with ThreadPoolExecutor(6) as ex: R = list(ex.map(one, [(q, f) for f in fs]))
    mo = np.array([r[1] for r in R]); X = np.stack([r[2] for r in R]); n = np.stack([np.isfinite(X[mo == m]).sum(0) for m in range(12)])
    M = np.stack([np.nanmean(X[mo == m], 0) for m in range(12)]); M[n < 12] = np.nan; o[q] = M; o[q + "_n"] = n; print(q, len(fs), np.isfinite(M).mean().round(2), flush=True)
np.savez(sys.argv[1], **o)
d = o["saber"] - o["mls"]; print("SABER - MLS, K, year mean; rows = latitude, columns = hPa", np.exp(G[4::7]).round(2))
for j in range(0, len(LAT), 2): print(int(LAT[j]), np.nanmean(d[:, j, 4::7], 0).round(1))
