"""Q5: does the random T departure cause the too-unstable layers at 500-1000 m? Balloon profiles (44 stations, <= 2021; the training table's T is balloon up to ~1 km)
+ departures drawn from the recipe's own depart_tables, against the members (b5, DEV). No file over 200 MB is read."""
from common import *
import tomllib
from tempest.generator import train as tr
c0 = tomllib.load(open("configs/rebuild/gxs_lr4nf4k_s100.toml", "rb")); nh = len(H); rg = np.random.default_rng(0); LO = np.flatnonzero(H <= 5000)
P = [(300, 500), (500, 750), (750, 1000), (1000, 1250), (1500, 2000), (2000, 3000)]; ij = [(int(np.flatnonzero(H == a)[0]), int(np.flatnonzero(H == b)[0])) for a, b in P]
def share(T, lim=10.5): return [float(np.nanmean(np.where(np.isfinite(T[..., a] + T[..., b]), -(T[..., b] - T[..., a]) / (H[b] - H[a]) * 1000 > lim, np.nan))) for a, b in ij]
F = lambda a: " ".join("%6.3f" % x for x in a)
z = np.load(SC + "/st_T.npz"); X, TT, S, N = z["x"], pd.DatetimeIndex(z["t"]), z["s"], z["names"].tolist(); fr = frame("b5"); la = fr.groupby("station").lat.first(); lat = np.array([la.get(n, np.nan) for n in N])[S]
q = np.flatnonzero(np.isfinite(X[:, LO]).all(1) & np.isfinite(lat) & (TT.year.to_numpy() >= 2005) & (TT.year.to_numpy() <= 2021)); q = np.sort(rg.choice(q, min(60000, len(q)), replace=False)); Y = X[q].astype(np.float64); lt = lat[q]; dy = TT.dayofyear.to_numpy()[q].astype(float); zn = zone(lt)
kw = dict(var_scale={"T": c0["depart_var_scale"]["T"]}, scale_anom=True, scale_zmax={"T": c0["depart_scale_zmax"]["T"]}, scale_zmin={"T": c0["depart_scale_zmin"]["T"]}, scale_smooth=c0["depart_scale_smooth"])
u = rg.random(len(q)); on = rg.random(len(q)) < c0["depart_prob"]; nt = 3 * nh
def dep(**k):
    t = tr.depart_tables(c0["depart_bank"], ["T"], np.ones(nt), lt, dy, nt, **k); key = t["key"]; return np.cumsum(t["bank"][t["start"][key] + (u * t["cnt"][key]).astype(int)][:, 2 * nh:3 * nh].astype(float), 1)
print("share of layers steeper than 10.5 K/km; layers", P); A = {"balloon": Y, "+ raw bank x0.7 prob": Y + dep() * on[:, None], "+ recipe departure": Y + dep(**kw) * on[:, None]}
DZ = {zm: dep(**kw, var_zmin={"T": float(zm)}) * on[:, None] for zm in (2000, 3000)}
for zm, d in DZ.items(): A[f"+ recipe, T zmin {zm}"] = Y + d
R = A["+ recipe departure"] - Y; low = np.array([.4, 1, 1.])[zn][:, None]; A["+ recipe, low .4 tropics"] = Y + R * (low + (1 - low) * np.clip((H - 1000) / 1000, 0, 1))
off = R - DZ[3000]; con = Y + R[:, :1] * 1.; A["+ constant offset (10 m value)"] = con
import torch
def adj(T, zmin): t = torch.zeros((len(T), nt), dtype=torch.float64); t[:, 2 * nh:] = torch.as_tensor(np.nan_to_num(np.diff(T, axis=1, prepend=0))); return np.cumsum(tr.stab_adjust(t, torch.zeros(nt).double(), torch.ones(nt).double(), 2, nh, 0.0, zmin).numpy()[:, 2 * nh:], 1)
fin = np.isfinite(Y).all(1)
for n, T in list(A.items()): print(f"  {n:32s}all {F(share(T))} | tropics {F(share(T[zn == 0])[1:3])} mid {F(share(T[zn == 1])[1:3])} polar {F(share(T[zn == 2])[1:3])}")
for zm in (1500., 500.): T = adj(A["+ recipe departure"][fin], zm); print(f"  recipe + depart_stab N2>=0 zmin {zm:5.0f}      all {F(share(T))} (finite to 18 km only, n {fin.sum()}; same rows unadjusted {F(share(A['+ recipe departure'][fin])[1:3])})")
mem = {}
for tag, b in (("b5", "b5_truth"), ("b5", "b5_t59p_b5f"), ("b5", "b5_gxs_lr4nf4k_s100"), ("b5", "b5_lr4nf4k_msw3a"), ("dev", "dev_truth"), ("dev", "i5e_base"), ("dev", "gxs_lr4nf4k_s100"), ("dev", "lr4nf4k_msw3a_lqm70s50_sshigh_uv")):
    T = load(tag, b, lev=slice(None)).astype(float); mem[b] = T; w = zone(frame(tag).lat.to_numpy()); print(f"  {tag:4s}{b:28.28s}all {F(share(T))} | tropics {F(share(T[w == 0])[1:3])} mid {F(share(T[w == 1])[1:3])} polar {F(share(T[w == 2])[1:3])}")
print("\n== variance budget, b5 recipe seed 100: spread / error now, and if the departure variance below zmin is taken away (independent, additive)")
hs = [10, 100, 300, 500, 750, 1000, 1500, 2000, 3000]; ix = [int(np.flatnonzero(H == h)[0]) for h in hs]; x, y = mem["b5_gxs_lr4nf4k_s100"], mem["b5_truth"]; m = x.mean(1); w = zone(fr.lat.to_numpy()); st = fr.station.to_numpy(); print("  heights     ", F(hs)); V = x.var(1, ddof=1); y2 = {}
def cv(d):   # variance and mean of the added departure within zone x month
    g = zn * 12 + TT.month.to_numpy()[q] - 1; o = np.stack([[np.average([d[(g == zz * 12 + mo)].var(0), ][0:1], axis=0) if (g == zz * 12 + mo).sum() > 20 else np.zeros(nh) for mo in range(12)] for zz in range(3)]); mu = np.stack([[d[g == zz * 12 + mo].mean(0) if (g == zz * 12 + mo).sum() > 20 else np.zeros(nh) for mo in range(12)] for zz in range(3)]); return o, mu
vr, mr = cv(R); mo = fr.mon.to_numpy() - 1; new = {}
vl, ml = cv(A["+ recipe, low .4 tropics"] - Y)
for n, (v, mu) in {"T zmin 3000": cv(DZ[3000]), "T zmin 2000": cv(DZ[2000]), "low .4 tropics": (vl, ml)}.items():
    f = np.sqrt(np.clip(V - (vr - v)[w, mo], .15 * V, None) / V); new[n] = m[:, None] - (mr - mu)[w, mo][:, None] + (x - m[:, None]) * f[:, None]; new[n + " (spread only)"] = m[:, None] + (x - m[:, None]) * f[:, None]
for i, zz in enumerate(ZN):
    k = w == i; e2 = np.nanmean((y - m)[k] ** 2, 0); print(f"  {zz:11s} departure sd in target", F(np.sqrt(vr[i].mean(0))[ix])); print(f"  {'':11s} departure mean        ", F(mr[i].mean(0)[ix])); print(f"  {'':11s} ratio now             ", F(np.sqrt(1.01 * V[k].mean(0) / e2)[ix]))
    for n in ("T zmin 3000", "T zmin 2000", "low .4 tropics"): t = new[n]; print(f"  {'':11s} ratio {n:16s}", F(np.sqrt(1.01 * t[k].var(1, ddof=1).mean(0) / np.nanmean((y - t.mean(1))[k] ** 2, 0))[ix]))
print("\n== imitation of the retrained model: members' anomalies shrunk by that ratio (b5, fair CRPS change %; not a gate)")
F0 = fair(x, y); B1 = [("0-1 km", H <= 1000), ("300-1000 m", (H >= 300) & (H <= 1000)), ("1-5 km", (H > 1000) & (H < 5000))]
for n, t in new.items(): ff = fair(t, y); print(f"  {n:32s}", " | ".join(f"{l} {ch(cm(ff, j), cm(F0, j), st)}" for l, j in B1)); print("      0-1 km by zone:", " | ".join(f"{ZN[i]} {ch(cm(ff, H <= 1000)[w == i], cm(F0, H <= 1000)[w == i], st[w == i])}" for i in range(3)), "| share > 10.5:", F(share(t)[1:3]))
