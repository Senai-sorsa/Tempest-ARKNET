"""Balloon minus ERA5 (13-level store) on sampled pairs, years <= 2021: is the departure independent of ERA5, as the random bank assumes?"""
import numpy as np
from tempest.generator.train import _load
from tempest.geo import global_store as gs
from tempest.profiles.to_heights import HEIGHTS
H=np.asarray(HEIGHTS); d=_load("data/train/balloon_pairs.npz"); print({k:(v.shape,str(v.dtype)) for k,v in d.items()})
pts=gs.points(); tm=np.asarray(d["time"]).astype("datetime64[h]"); yr=tm.astype("datetime64[Y]").astype(int)+1970
pt=np.asarray(d["point"]); ok=np.flatnonzero(yr<=2021); rng=np.random.default_rng(0)
s=np.sort(rng.choice(ok,30000,replace=False)); print("pairs total",len(yr),"<=2021",len(ok),"sampled",len(s))
E=np.array(d["era"][s],np.float64); O=np.array(d["obs"][s],np.float64); la=np.asarray(pts["lat"])[pt[s]]; lo=np.asarray(pts["lon"])[pt[s]]
mon=tm[s].astype("datetime64[M]").astype(int)%12; hr=tm[s].astype(np.int64)%24; y=yr[s]
show=[10,100,500,1000,3000,5000,8000,11000,12000,13000,14000,15000,16000,17000,18000]; ix=[int(np.flatnonzero(H==h)[0]) for h in show]
f=lambda a: " ".join(f"{x:+6.2f}" for x in a)
def resid(x,g):          # remove group means, ignoring NaN
    out=x.copy()
    for k in np.unique(g):
        m=g==k; out[m]-=np.nanmean(x[m],0)
    return out
Z=[("tropics",np.abs(la)<23.5),("mid",(np.abs(la)>=23.5)&(np.abs(la)<60)),("polar",np.abs(la)>=60)]
print("heights",show)
for v,nm in enumerate(["u","v","T"]):
    for zn,m in Z:
        e,o=E[m][:,v][:,ix],O[m][:,v][:,ix]; e=np.where(np.isfinite(o),e,np.nan); dd=o-e
        g=(np.clip((la[m]+90)//30,0,5)*12+mon[m]).astype(int)
        ea,da,oa=resid(e,g),resid(dd,g),resid(o,g)
        r=np.nanmean(ea*da,0)/np.sqrt(np.nanmean(ea**2,0)*np.nanmean(da**2,0))
        print(f"\n{nm} {zn} n={m.sum()}"); print(" valid   ",f(np.isfinite(o).mean(0))); print(" bias    ",f(np.nanmean(dd,0))); print(" sd dep  ",f(np.nanstd(da,0)))
        print(" sd obs  ",f(np.nanstd(oa,0))); print(" sd era  ",f(np.nanstd(ea,0))); print(" corr e,d",f(r))
        print(" sd(era+random d)/sd(obs)",f(np.sqrt(np.nanvar(ea,0)+np.nanvar(da,0))/np.nanstd(oa,0)))
        print(" robust sd dep (IQR/1.349)",f((np.nanquantile(da,.75,0)-np.nanquantile(da,.25,0))/1.349))
print("\nT bias at 12..18 km by local day/night and era")
sh=(hr+lo/15)%24; day=(sh>8)&(sh<16); night=(sh<4)|(sh>20)
for zn,m in Z:
    for a,b in ((1991,2000),(2001,2010),(2011,2021)):
        for q,w in (("day",day),("night",night)):
            k=m&w&(y>=a)&(y<=b); x=(O-E)[k][:,2][:,ix[8:]]; print(zn,a,b,q,int(k.sum()),f(np.nanmean(x,0)),"| sd",f(np.nanstd(x,0)))
