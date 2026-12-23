"""CPU diagnostic (nothing written): do the lapse map and SimSchaake gains survive when the scored station is left out of the fit set? Fit b5 (2019-21), read DEV 2022-23."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np, pandas as pd
import earthgram_global as EG, rebuild_bench as RB, rebuild_exp as RE, v3_simschaake as SS, v3_lapse_map as LM
KIT = SS.KIT; H = EG.heights(); B = "lr4nf4k_msw3a"; F = "b5_gxs_lr4nf4k_s100"
c = pd.read_csv(RB.CASES); dv = np.flatnonzero(c.year.isin([2022, 2023]).to_numpy()); cd = c.iloc[dv]; st = cd.station.to_numpy()
cb = pd.read_csv(os.path.join(RB.OUT, "b5_cases.csv")); assert cb.year.max() <= 2021; sb = cb.station.to_numpy()
L = lambda f, vs="uvT", ix=slice(None): (lambda z: {v: z[v][ix].astype(np.float32) for v in vs})(np.load(f"{KIT}/{f}.npz"))
y = L("dev_truth", ix=dv); x = L(B, ix=dv); yb = L("b5_truth"); bT = L("b5_" + B, "T")["T"]
i10, i200 = int(np.flatnonzero(H == 10)[0]), int(np.flatnonzero(H == 200)[0])
kb, k = LM.classes(cb), LM.classes(cd); dm, dy = bT[..., i200] - bT[..., i10], yb["T"][:, i200] - yb["T"][:, i10]
full = LM.apply(x["T"].astype(float), H, k, LM.fit(dm, dy, kb), 0.7, split=0.5)
ref = L(B + "_lqm70s50", "T", dv)["T"]; print("parity lapse map max |diff|", np.nanmax(np.abs(full - ref)))
lo = np.full_like(full, np.nan)
for s in np.unique(st):
    a, b = st == s, sb != s; tab = LM.fit(dm[b], dy[b], kb[b]); lo[a] = LM.apply(x["T"][a].astype(float), H, k[a], tab, 0.7, split=0.5)
print("stations", len(np.unique(st)), "in b5 too", np.isin(np.unique(st), sb).sum())
rate = lambda T: float(np.nanmean(((T[..., :-1] - T[..., 1:]) / np.diff(H))[..., (H[:-1] >= i200 * 0 + 200) & (H[1:] <= 1000)] > 0.0105))
print("share of 200-1000 m member layers steeper than 10.5 K/km: before %.4f after %.4f; sonde %.4f" % (rate(x["T"]), rate(full), rate(y["T"])))
Tb = {v: SS.fill_h(yb[v].astype(float), H) for v in "uvT"}; ok = np.flatnonzero(np.all([np.isfinite(Tb[v]).all(1) for v in "uvT"], 0))
fz = L(F); mb = np.concatenate([np.nanmean(fz[v], 1) for v in "uvT"], 1); mu, sd = mb.mean(0), mb.std(0) + 1e-6
mq = (np.concatenate([np.nanmean(q, 1) for q in (x["u"], x["v"], full)], 1) - mu) / sd
lev = np.flatnonzero(H >= 10000); an = int(np.flatnonzero(H == 9500)[0])
def ss(mask):
    out = {v: x[v].astype(float).copy() for v in "uv"}; own = []
    for i in range(len(dv)):
        bk = ok[mask(st[i])[ok]]; nb = bk[SS.neighbours(mq[i:i + 1], (mb[bk] - mu) / sd, 100)][0]; own.append((sb[nb] == st[i]).mean())
        for v in "uv":
            if np.isfinite(out[v][i][:, lev]).all(): out[v][i] = SS.shuffle(out[v][i], Tb[v][nb], lev, an)
    print("own-station share of templates %.3f" % np.mean(own)); return out
al, ls = ss(lambda s: np.ones(len(sb), bool)), ss(lambda s: sb != s)
def rep(n, a, b):
    q = EG.boot(a - b, st, np.random.default_rng(3)); m = np.nanmean(b); print(f"  {n:34s} " + "{:+.2%} [{:+.2%}, {:+.2%}]".format(*(z / m for z in q)))
low = H <= 1000; ct = lambda T: np.nanmean(EG.crps(T[..., low], y["T"][:, low]), 1); dt = lambda T: EG.crps((T[..., i200] - T[..., i10])[..., None], (y["T"][:, i200] - y["T"][:, i10])[:, None])[:, 0]
for n, f in (("crps T 0-1", ct), ("crps dT 10-200 m", dt), ("vario T", lambda T: RE.vario(T, y["T"]))):
    b = f(x["T"]); rep(n + " as shipped", f(full), b); rep(n + " station out", f(lo), b)
for v in "uv":
    b = RE.vario(x[v], y[v]); rep(f"vario {v} as shipped", RE.vario(al[v], y[v]), b); rep(f"vario {v} station out", RE.vario(ls[v], y[v]), b)
