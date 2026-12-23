"""How much CRPS can spread/bias recalibration buy? Factors fitted on B5 (<=2021) by var x level, applied to DEV 2022-23; and a DEV oracle (diagnostic ceiling, never to ship).
Also cross-level dependence: residual correlation of truth vs members by level-pair block."""
import sys, numpy as np, pandas as pd, importlib.util, os
src = open(os.path.join(os.path.dirname(__file__), "diag_year_gap.py")).read().split("res = {}")[0]; exec(src)
from tempest.profiles.to_heights import HEIGHTS
Z = np.asarray(HEIGHTS) / 1000; bands = [(1,5),(5,12),(12,18)]
ks = np.array([.8,.85,.9,.95,1,1.05,1.1,1.15,1.2,1.25,1.3,1.4])
M = 100; w = (2*np.arange(1,M+1)-M-1)[None,:,None]
def curves(x, y):      # CRPS of m + k (x-m) for each k, per case/level
    m = x.mean(1, keepdims=True); a = x - m; g = (np.sort(a,1)*w).sum(1)/(M*(M-1)); e = (y[:,None]-m)
    return np.stack([np.abs(k*a - e).mean(1) - k*g for k in ks])
S = (100,200,300); C = {}; dep = {}
for t, cs, pre, tr in (("B5","b5_cases.csv","b5_gxs_lr4nf4k_s%d.npz","b5_truth.npz"),("DEV","dev_cases.csv","gxs_lr4nf4k_s%d.npz","dev_truth.npz")):
    c = pd.read_csv(R+cs); keep = (c.year <= 2023).values
    X = {}; Y = {}
    for v in "uvT":
        y = stream(R+tr, v, keep); cur = 0
        for s in S:
            x = stream(R+pre % s, v, keep); cur = cur + curves(x, y)/3
        C[t, v] = cur; Y[v] = y; X[v] = x[:, :40]
    y = np.concatenate([Y[v] for v in "uvT"], 1); x = np.concatenate([X[v] for v in "uvT"], 2)
    m = x.mean(1); sd = x.std(1, ddof=1); zt = (y-m)/sd; ok = np.isfinite(zt).all(1); zt = zt[ok]
    zm = ((x[ok]-m[ok][:,None])/sd[ok][:,None]).reshape(-1, 132)
    dep[t] = (np.corrcoef(zt.T), np.corrcoef(zm.T), ok.sum())
print("CRPS change from spread rescale by level: fitted B5 -> DEV | DEV oracle")
for v in "uvT":
    kb = np.nanmean(C["B5",v],1).argmin(0); kd = np.nanmean(C["DEV",v],1).argmin(0); c = np.nanmean(C["DEV",v],1); i = np.arange(44); b0 = c[4]
    for b in bands:
        L = (Z>=b[0])&(Z<b[1]+(b[1]==18)); r = lambda q: 100*(c[q,i][L].sum()/b0[L].sum()-1)
        print(f"{v} {b}: {r(kb):+.2f}% | {r(kd):+.2f}%   median k B5 {np.median(ks[kb][L]):.2f} DEV {np.median(ks[kd][L]):.2f}")
print("residual correlation truth vs members, mean over level pairs")
names = [(v,b) for v in range(3) for b in bands]
idx = lambda q: np.where((Z>=q[1][0])&(Z<q[1][1]))[0]+44*q[0]
for i,p in enumerate(names):
    for q in names[i:]:
        a, b = idx(p), idx(q); f = lambda K: (K[np.ix_(a,b)][~np.eye(len(a),dtype=bool)] if p==q else K[np.ix_(a,b)]).mean()
        o = [f(dep[t][k]) for t in ("B5","DEV") for k in (0,1)]
        if max(abs(o[0]-o[1]), abs(o[2]-o[3])) > .04: print("uvT"[p[0]],p[1],"x","uvT"[q[0]],q[1],"B5 truth %.2f model %.2f | DEV truth %.2f model %.2f"%tuple(o))
print("n complete", dep["B5"][2], dep["DEV"][2])
# adjacent-level roughness: std of first difference of standardised residual
for v in range(3):
    for b in bands:
        a = idx((v,b)); print("uvT"[v], b, "adjacent corr  B5 truth %.3f model %.3f | DEV truth %.3f model %.3f" % tuple(np.mean([dep[t][k][i,i+1] for i in a[:-1]]) for t in ("B5","DEV") for k in (0,1)))
