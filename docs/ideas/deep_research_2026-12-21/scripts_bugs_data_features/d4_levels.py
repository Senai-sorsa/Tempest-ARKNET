"""Does the balloon - ERA5 departure peak between the stored pressure levels, and how much of it is a linear function of ERA5 itself? years <= 2021."""
import numpy as np
from tempest.generator.train import _load
from tempest.geo import global_store as gs
from tempest.profiles.to_heights import HEIGHTS
H=np.asarray(HEIGHTS); d=_load("data/train/balloon_pairs.npz"); pts=gs.points()
tm=np.asarray(d["time"]).astype("datetime64[h]"); yr=tm.astype("datetime64[Y]").astype(int)+1970; print("years",yr.min(),yr.max())
s=np.sort(np.random.default_rng(1).choice(np.flatnonzero(yr<=2021),40000,replace=False))
la=np.asarray(pts["lat"])[np.asarray(d["point"])[s]]; mon=tm[s].astype("datetime64[M]").astype(int)%12
E=np.array(d["era"][s],np.float64); O=np.array(d["obs"][s],np.float64); g=np.clip((la+90)//30,0,5)*12+mon
def dm(x):
    x=x.copy()
    for k in np.unique(g): x[g==k]-=np.nanmean(x[g==k],0)
    return x
for v,nm in enumerate("uvT"):
    e=np.where(np.isfinite(O[:,v]),E[:,v],np.nan); D=O[:,v]-e; ea,da,oa=dm(e),dm(D),dm(O[:,v])
    for zn,m in (("tropics",np.abs(la)<23.5),("mid",(np.abs(la)>=23.5)&(np.abs(la)<60))):
        print(nm,zn,"height bias sd robust_sd corr(e,d) slope sd_inflation excess_kurt")
        for i in np.flatnonzero((H>=9000)|np.isin(H,[10,50,100,150,200,300,500])):
            x,y,o=ea[m][:,i],da[m][:,i],oa[m][:,i]; k=np.isfinite(x)&np.isfinite(y); x,y,o=x[k],y[k],o[k]
            print(f"{H[i]:6.0f} {np.nanmean(D[m][:,i]):+6.2f} {y.std():5.2f} {np.subtract(*np.percentile(y,[75,25]))/1.349:5.2f} {np.corrcoef(x,y)[0,1]:+5.2f} {np.polyfit(x,y,1)[0]:+5.2f} {np.sqrt(x.var()+y.var())/o.std():5.2f} {(y**4).mean()/y.var()**2-3:6.1f}")
