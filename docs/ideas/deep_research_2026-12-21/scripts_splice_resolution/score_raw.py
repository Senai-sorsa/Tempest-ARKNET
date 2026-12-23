"""Paired DEV 2022-23 comparison of the de-lagged weights against the saved EMA weights (same cases, same noise seeds). usage: DIR REFNAME NAME..."""
from common import *
S=sys.argv[1]; c=pd.read_csv(f"{S}/dev_le2023.csv"); assert c.year.max()<=2023; st=c.station.to_numpy(); sel=np.arange(len(c)); W=boot_idx(st)
def g(p): z=np.load(p,allow_pickle=True); i=pd.Series(range(len(z["case"])),index=z["case"]).reindex(c.case); assert i.notna().all(); i=i.to_numpy(int); return {v:z[v][i].astype(np.float32) for v in V}
y=g(f"{K}/dev_truth.npz"); X={n:g(f"{S}/dev_{n}.npz") for n in sys.argv[2:]}; off=g(f"{K}/gxs_lr4nf4ksn_s100.npz")
r=X[sys.argv[2]]; print("cases",len(c),"check vs the existing bench of the same file: T17 sd here / there",[round(float(np.sqrt(q["T"][:,:,42].var(1,ddof=1).mean())),3) for q in(r,off)])
J=[int(np.argmin(abs(H-h))) for h in(9000,11000,12500,14000,15000,16000,17000,18000)]
for n,x in {**X,"base":g(f"{K}/i5e_base.npz")}.items():
    for v in V: e=y[v]-x[v].mean(1); print(f"{n:8s} {v} error/spread at 9 11 12.5 14 15 16 17 18 km",np.round(np.sqrt(np.nanmean(e**2,0)/x[v].var(1,ddof=1).mean(0)/(1+1/x[v].shape[1])),2)[J].tolist())
sc=lambda x:{**RE.scores(x,y,sel),**RE.tails(x,y,sel,st)}; B=sc(r); o={}
for n in sys.argv[3:]:
    A=sc(X[n])
    for k in B:
        ok=np.isfinite(A[k]+B[k]); d=lambda w:100*((w[...,ok]@A[k][ok])/(w[...,ok]@B[k][ok])-1); lo,hi=np.percentile(d(W),[2.5,97.5]); o[(k,n)]=f"{d(np.ones(len(ok))):+.2f} [{lo:+.2f},{hi:+.2f}]{'*' if lo>0 or hi<0 else ''}"
print("% change against",sys.argv[2],"(negative = better)"); print(pd.Series(o).unstack().reindex(list(B)).to_string())
