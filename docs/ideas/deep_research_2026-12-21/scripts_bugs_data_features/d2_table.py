"""Fine-tune / base tables: meta, column stats on 5000 sampled rows (memory-mapped, nothing loaded whole), duplicates, years."""
import sys,numpy as np
from tempest.generator.train import _load
for p in sys.argv[1:]:
    d=_load(p); print("\n=====",p)
    for k,v in d.items(): print(k,v.shape,v.dtype, str(np.asarray(v))[:700] if v.ndim==0 and k!="ple_edges" else "")
    yr=np.asarray(d["year"]).astype(int); print("years",yr.min(),yr.max(),np.bincount(yr-1990))
    n=[str(x) for x in d["cond_names"]]
    ok=np.flatnonzero(yr<=2021); rng=np.random.default_rng(0)
    s=np.sort(rng.choice(ok,5000,replace=False)); C=np.array(d["cond"][s],np.float64)
    print(len(n),"columns; name min max mean sd nunique")
    for i,k in enumerate(n):
        x=C[:,i]; print(f"{i:3d} {k:16s} {x.min():10.3f} {x.max():10.3f} {x.mean():10.3f} {x.std():9.3f} {len(np.unique(x))}")
    sd=C.std(0); live=np.flatnonzero(sd>1e-9); print("CONSTANT",[n[i] for i in np.flatnonzero(sd<=1e-9)])
    R=np.corrcoef(C[:,live].T)
    for a in range(len(live)):
        for b in range(a+1,len(live)):
            if abs(R[a,b])>.97: print("corr",n[live[a]],n[live[b]],R[a,b].round(4))
    if "row_point" in d:
        rp=np.asarray(d["row_point"]).astype(np.int64); rt=np.asarray(d["row_time"]).astype("datetime64[h]").astype(np.int64)
        u,c=np.unique(rp*10_000_000+rt,return_counts=True)
        print("rows",len(rp),"points",len(np.unique(rp)),"dup rows",(c-1).sum(),"rows/point q",np.quantile(np.bincount(rp)[np.unique(rp)],[0,.1,.5,.9,1]))
        print("hour hist",np.bincount(rt%24,minlength=24))
    if "fill_top_idx" in d:
        f=np.asarray(d["fill_top_idx"][s]); print("fill_top_idx share <43",(f<43).mean(0),"min",f.min(0))
    if "row_group" in d: print("groups",np.unique(np.asarray(d["row_group"]),return_counts=True))
