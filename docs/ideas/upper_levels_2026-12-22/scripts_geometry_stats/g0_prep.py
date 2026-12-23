"""Rows for the tests: served chain above 34 km emulated with poor inputs (8 members, w2_noisy.run). usage: g0_prep.py <work dir>
Fit rows 2016-21 (1 in 3), DEV 2022-23 (1 in 2). Saves F1a and layer member statistics, truths (MERRA-2 u, v; instrument T; balance wind),
and the member-mean noisy 18-34 km input that a served forecast would really have (no clean MERRA-2 value is used as a feature)."""
import os, sys
W = os.path.abspath(sys.argv[1]); os.makedirs(W, exist_ok=True)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
from common import load, np, uf, ZO
from w1_wind import join, layer, S34
import w2_noisy as w2


def members(d, seed):
    """as w2_noisy.run, but T too, and the noisy inputs kept (same random stream)."""
    rng = np.random.default_rng(seed); n = len(d["lat"]); com = {c: w2.eps(rng, n) for c in "tuv"}; r = np.linspace(0, 1, 9)
    A = {k: [] for k in ("F", "S", "L", "X")}
    for m in range(w2.M):
        X = d["X"].astype(float).copy()
        for i, c in ((0, "t"), (1, "u"), (2, "v")):
            X[:, i, :9] += (com[c] + w2.eps(rng, n)) * (w2.S0[c] + (w2.S1[c] - w2.S0[c]) * r)
        _, mu, sd = uf.predict(w2.B0, dict(d, X=X, month=d["month"].astype(int), hour=d["hour"].astype(float)))
        L = np.stack([layer(d, c, X[:, i, 8])[0] for i, c in ((1, "u"), (2, "v"))], 1)
        for k, v in (("F", mu), ("S", sd), ("L", L), ("X", X[:, :3, :9])):
            A[k].append(v.astype("f4"))
    A = {k: np.stack(v) for k, v in A.items()}
    F, L = A["F"], A["L"]; mix = 0.5 * F[:, :, 1] + 0.5 * L[:, :, 0]
    return dict(F=F.mean(0), Fv=F.var(0, ddof=1) + (A["S"] ** 2).mean(0), S=np.sqrt((A["S"] ** 2).mean(0)), L=L.mean(0), Lv=L.var(0, ddof=1),
                su=np.sqrt(mix.var(0, ddof=1) + .25 * (A["S"][:, :, 1] ** 2).mean(0)), Xm=A["X"].mean(0))


for nm, y0, y1, step, seed in (("fit", 2016, 2021, 3, 1), ("dev", 2022, 2023, 2, 2)):
    d = {k: v[::step] for k, v in join(load("saber", y0, y1), load("mls", y0, y1)).items()}
    o = members(d, seed)
    bw = dict(np.load(f"data/kit/v3/d8/balance_wind_{nm}_v2.npz", allow_pickle=False)); pos = {int(a): b for b, a in enumerate(bw["day"])}
    lo = np.deg2rad(d["lon"].astype(float)); Bf = np.stack([np.ones_like(lo), np.cos(lo), np.sin(lo), np.cos(2 * lo), np.sin(2 * lo)], 1)
    jb = np.argmin(np.abs(bw["lat"][:, None] - d["lat"][None]), 0); key = d["year"].astype(int) * 1000 + d["doy"].astype(int) + 1
    yb = np.full((len(lo), 2, 21), np.nan, "f4")
    for r in np.flatnonzero(np.abs(d["lat"]) >= 15):
        p = pos.get(int(key[r]))
        for i, c in enumerate("uv"):
            if p is not None:
                x, z = bw[c + "c"][p, :, jb[r]] @ Bf[r], bw["z_km"][p, :, jb[r]] * 1e3; k = np.isfinite(x) & np.isfinite(z)
                if k.sum() > 3: yb[r, i] = np.interp(uf.geometric(ZO), z[k], x[k], left=np.nan, right=np.nan)
    np.savez(os.path.join(W, nm + ".npz"), **{k: v.astype("f4") for k, v in o.items()}, Y=d["X"][:, 1:3, uf.OUT_K].astype("f4"), yb=yb, yT=d["y"].astype("f4"),
             **{k: d[k] for k in ("lat", "lon", "month", "year", "doy", "hour", "day")})
    print(nm, len(lo), "rows, years", d["year"].min(), d["year"].max(), "balance rows", int(np.isfinite(yb[:, 0, 10]).sum()), "T rows", int(np.isfinite(d["y"][:, 10]).sum()), flush=True)
