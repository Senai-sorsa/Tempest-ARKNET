"""Scores the drawn arrays of w17_tide_joint.py against the joint draw as it stands (rule there). Usage: w17_score.py <dir with w17_<VW>_<TIDE>.npz>"""
import sys, numpy as np
D = sys.argv[1]; A = {}; Z0 = np.load(f"{D}/w17_0_0.npz"); Z0 = {k: Z0[k] for k in Z0.files if k != "served"}
names = {"tide": "0_1", "w.25": ".25_0", "tide+w.25": ".25_1", "tide+w.5": ".5_1", "full tide+w.25": ".25_2", "full tide+w.5": ".5_2", "served form": ".25_3"}
for k, v in names.items(): A[k] = np.load(f"{D}/w17_{v}.npz")["joint"]
A["now"] = Z0["joint"]; yh, st, la, mon, lst, hi, SE, wt = (Z0[k] for k in ("yh", "st", "la", "mon", "lst", "hi", "SE", "wt")); N, n = len(la), 24; rng = np.random.default_rng(1)
blk = np.unique(np.array([f"{p}{q}" for p, q in zip(st, mon)]), return_inverse=True)[1]; nb = blk.max() + 1; wB = rng.multinomial(nb, np.full(nb, 1 / nb), 1000)
def crps(x, y): x = np.sort(x, 1); w = 2 * np.arange(1, n + 1) - n - 1; return np.abs(x - y[:, None]).mean(1) - (x * w[None, :, None]).sum(1) / (n * (n - 1))
def rat(a, b, m=None):
    q = np.isfinite(a) & np.isfinite(b); q &= True if m is None else m[:, None]; f = lambda v: np.bincount(blk, np.where(q, v, 0).sum(1), nb); a, b = f(a), f(b); t = (wB @ a) / (wB @ b) - 1; return f"{100*(a.sum()/b.sum()-1):6.2f} [{100*np.quantile(t,.025):6.2f},{100*np.quantile(t,.975):6.2f}]"
night = (lst >= 20) | (lst < 6); print("flights", N, "night", night.sum(), "| local hour quartiles", np.quantile(lst, [.05, .25, .5, .75, .95]).round(1))
g = (hi >= 36) & (hi <= 70); SC = {k: crps(x[:, 1], yh[:, 1]) for k, x in A.items()}; SU = {k: crps(x[:, 0], yh[:, 0]) for k, x in A.items()}; S1 = {k: crps(np.diff(x[:, 1], axis=-1), np.diff(yh[:, 1], axis=-1)) for k, x in A.items()}
S24 = {k: crps(x[:, 1][..., 24:] - x[:, 1][..., :-24], yh[:, 1][:, 24:] - yh[:, 1][:, :-24]) for k, x in A.items()}
for k in names:
    s = SC[k][:, g]; b = SC["now"][:, g]; w = [np.nanmean(s[st == q]) / np.nanmean(b[st == q]) - 1 for q in np.unique(st) if np.isfinite(b[st == q]).sum() > 1000]
    q0, q1 = np.quantile(A[k][:, 1], [.05, .95], 1); h = (hi >= 40) & (hi <= 66); ok = np.isfinite(yh[:, 1]); cv = lambda m: ((yh[:, 1] >= q0) & (yh[:, 1] <= q1))[m][:, h][ok[m][:, h]].mean()
    print(f"{k:15s} v 36-70 {rat(s, b)} % stations better {sum(x < 0 for x in w)}/{len(w)} | range 40-66 {cv(np.ones(N, bool)):.3f} night {cv(night):.3f} | u {rat(SU[k][:, g], SU['now'][:, g])} | 1 km step {rat(S1[k][:, g[1:]], S1['now'][:, g[1:]])} | 24 km change {rat(S24[k], S24['now'])}")
    print("     bands", " ".join(f"{z}-{z+8}: {rat(SC[k][:, (hi >= z) & (hi < z + 8)], SC['now'][:, (hi >= z) & (hi < z + 8)])}" for z in range(36, 76, 8)))
    print("     <15 deg", rat(s, b, la < 15), "| 15-35", rat(s, b, (la >= 15) & (la < 35)), "| 35-55", rat(s, b, (la >= 35) & (la < 55)), "| >55", rat(s, b, la >= 55), "| night", rat(s, b, night), "| winter", rat(s, b, SE == 0), "| summer", rat(s, b, SE == 1))
print("mean miss of v (seen - drawn mean) by local hour, 44-60 km, and what the tide says")
i = (hi >= 44) & (hi <= 60)
for h0 in range(0, 24, 3):
    m = (lst >= h0) & (lst < h0 + 3)
    if m.sum() < 60: print(h0, "too few", m.sum()); continue
    print(f"  {h0:02d}-{h0+3:02d} h n {m.sum():5d} now {np.nanmean((yh[:,1]-A['now'][:,1].mean(1))[m][:, i]):5.2f} | tide table {wt[m][:, i].mean():5.2f} | left with tide {np.nanmean((yh[:,1]-A['tide'][:,1].mean(1))[m][:, i]):5.2f}, tide+w.25 {np.nanmean((yh[:,1]-A['tide+w.25'][:,1].mean(1))[m][:, i]):5.2f}, tide+w.5 {np.nanmean((yh[:,1]-A['tide+w.5'][:,1].mean(1))[m][:, i]):5.2f}")
