"""T error/spread by level: training rows (<=2021), b5 (2019-21), DEV (2022-23). Read only. Pairs are read one array at a time."""
import numpy as np, pandas as pd, sys, os
sys.path[:0]=[".","scripts/global"]
import earthgram_global as EG
H=np.asarray(EG.heights()); K="data/kit/rebuild/"
LV=[int(np.argmin(abs(H-z))) for z in (10,1000,3000,5000,8000,10000,11000,12000,14000,17000,20000,25000)]
print("heights", H[LV])
def show(n,r,sp,bias=None): print(f"{n:26s}"," ".join(f"{a:5.2f}" for a in r)," | sd", " ".join(f"{a:4.1f}" for a in sp))
for p,b in (("b5_","b5_"),("","dev_")):
    cs=pd.read_csv(K+b+"cases.csv"); t=np.load(K+b+"truth.npz"); y=t["T"].astype(float)
    for arm in ("e0_mini","gxs_lr4nf4k_s100","gxs_lr4nf_s100","i5e_base"):
        f=K+p+arm+".npz"
        if not os.path.exists(f): continue
        z=np.load(f); assert list(z["case"])==list(t["case"])==cs.case.tolist()
        x=z["T"].astype(np.float32); M=x.shape[1]; mu=x.mean(1); v=x.var(1,ddof=1)*(1+1/M); e=y-mu
        ok=np.isfinite(e); w=lambda a:np.nanmean(np.where(ok,a,np.nan),0)
        keep = cs.year.to_numpy()<=2023
        for yr in [None]+sorted(cs.year[keep].unique()):
            s=keep if yr is None else (cs.year==yr).to_numpy()
            ee=np.where(ok,e,np.nan)[s]; vv=np.where(ok,v,np.nan)[s]
            r=np.sqrt(np.nanmean(ee**2,0)/np.nanmean(vv,0)); 
            show(f"{p}{arm} {yr or 'all'}",r[LV],np.sqrt(np.nanmean(vv,0))[LV])
        ee=np.where(ok,e,np.nan)[keep]; vv=np.where(ok,v,np.nan)[keep]
        print("   bias", " ".join(f"{a:5.2f}" for a in np.nanmean(ee,0)[LV])," debiased ratio"," ".join(f"{a:5.2f}" for a in np.sqrt(np.nanvar(ee,0)/np.nanmean(vv,0))[LV]))
        # median-based: robust ratio
        zz=np.abs(ee)/np.sqrt(vv); print("   median|z|/.674"," ".join(f"{a:5.2f}" for a in (np.nanmedian(zz,0)/.6745)[LV]))
        la=cs.lat.abs().to_numpy()[keep]
        for lo,hi in((0,30),(30,60),(60,91)):
            s=(la>=lo)&(la<hi); print(f"   |lat| {lo}-{hi} n{s.sum():5d} "," ".join(f"{a:5.2f}" for a in np.sqrt(np.nanmean(ee[s]**2,0)/np.nanmean(vv[s],0))[LV]))
