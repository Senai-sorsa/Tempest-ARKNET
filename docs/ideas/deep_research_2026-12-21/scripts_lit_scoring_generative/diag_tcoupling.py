"""T tropo x strato residual coupling by model lineage, B5 (2019-21) only; plus DEV 2022-23 for the recipe. Station-block CI for truth minus model."""
import sys, os, numpy as np, pandas as pd
exec(open(os.path.join(os.path.dirname(__file__), "diag_year_gap.py")).read().split("res = {}")[0])
from tempest.profiles.to_heights import HEIGHTS
Z = np.asarray(HEIGHTS)/1000; lo, mi, hi = [(Z>=a)&(Z<b) for a,b in ((1,5),(5,10),(12.5,17))]; col = Z >= 1
def go(tag, cs, tr, f):
    c = pd.read_csv(R+cs); keep = (c.year <= 2023).values; y = stream(R+tr,"T",keep); u = stream(R+tr,"u",keep); x = stream(f,"T",keep); xu = stream(f,"u",keep); st = c.station.values[keep]
    ok = np.isfinite(y[:,col]).all(1)&np.isfinite(u[:,col]).all(1); y,u,x,xu,st = y[ok],u[ok],x[ok],xu[ok],st[ok]
    def feats(r, ru, sd, su): z = r/sd; zu = ru/su; return [z[...,lo].mean(-1), z[...,mi].mean(-1), z[...,hi].mean(-1), zu[...,mi].mean(-1), r[...,col].mean(-1)]
    m, sd, mu, su = x.mean(1), x.std(1,ddof=1), xu.mean(1), xu.std(1,ddof=1)
    t = feats(y-m, u-mu, sd, su); q = feats(x-m[:,None], xu-mu[:,None], sd[:,None], su[:,None])
    cc = lambda a,b: np.corrcoef(a.ravel(), b.ravel())[0,1]; P = [(0,2),(1,2),(0,1),(0,3)]
    G = [np.where(st==s)[0] for s in np.unique(st)]; rng = np.random.default_rng(0); B = []
    for _ in range(400):
        i = np.concatenate([G[k] for k in rng.integers(0,len(G),len(G))]); B.append([cc(t[a][i],t[b][i])-cc(q[a][i],q[b][i]) for a,b in P])
    ci = np.quantile(B,[.025,.975],0)
    print(f"{tag:28} n{ok.sum()} "+" | ".join(f"{n} tru {cc(t[a],t[b]):+.2f} mod {cc(q[a],q[b]):+.2f} [{ci[0,j]:+.2f},{ci[1,j]:+.2f}]" for j,((a,b),n) in enumerate(zip(P,("Tlo-Thi","Tmid-Thi","Tlo-Tmid","Tlo-Umid"))))+f" | column-T var truth/model {np.mean(t[4]**2)/np.mean(q[4]**2):.2f}", flush=True)
for n in sys.argv[1:]: go(n, "b5_cases.csv", "b5_truth.npz", R+f"b5_{n}.npz")
for s in (100,300): go(f"DEV lr4nf4k_s{s}", "dev_cases.csv", "dev_truth.npz", R+f"gxs_lr4nf4k_s{s}.npz")
