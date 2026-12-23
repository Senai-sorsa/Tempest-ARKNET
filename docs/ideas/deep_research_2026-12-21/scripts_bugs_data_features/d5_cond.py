"""How much of the upper-level departure is predictable from the row's own ERA5 profile? Ridge per output height, fit on half the stations, checked on the other half; years <= 2021."""
import numpy as np
from tempest.generator.train import _load
from tempest.geo import global_store as gs
from tempest.profiles.to_heights import HEIGHTS
H=np.asarray(HEIGHTS); d=_load("data/train/balloon_pairs.npz"); pts=gs.points()
s=np.sort(np.random.default_rng(2).choice(len(d["point"]),60000,replace=False)); p=np.asarray(d["point"])[s]
la=np.asarray(pts["lat"])[p]; mon=np.asarray(d["time"])[s].astype("datetime64[M]").astype(int)%12
E=np.array(d["era"][s],np.float64); O=np.array(d["obs"][s],np.float64)
tr=np.isin(p,np.random.default_rng(3).permutation(np.unique(p))[::2]); hi=np.flatnonzero(H>=11000); lo=np.flatnonzero(H<=1500)
for zn,m in (("tropics",np.abs(la)<23.5),("mid",(np.abs(la)>=23.5)&(np.abs(la)<60))):
    for v,nm in enumerate("uvT"):
        for j in np.flatnonzero(np.isin(H,[10,50,100,200,500,14000,15000,15500,16000,16500,17000,17500,18000])):
            b=hi if H[j]>9000 else lo
            X=np.concatenate([E[:,v][:,b],E[:,2][:,b] if v!=2 else E[:,0][:,b]],1); S=np.stack([np.sin(2*np.pi*mon/12),np.cos(2*np.pi*mon/12),la/90,(la/90)**2],1)
            y=O[:,v,j]-E[:,v,j]; k=m&np.isfinite(y)&np.isfinite(X).all(1); a,t=k&tr,k&~tr
            r=[]
            for Q in (S,np.concatenate([S,X],1)):
                mu,sd=Q[a].mean(0),Q[a].std(0)+1e-9; A=np.c_[(Q[a]-mu)/sd,np.ones(a.sum())]; w=np.linalg.solve(A.T@A+a.sum()*1e-3*np.eye(A.shape[1]),A.T@y[a])
                e=y[t]-np.c_[(Q[t]-mu)/sd,np.ones(t.sum())]@w; r.append((e,e.std()))
            o=O[:,v,j][t]; pred=y[t]-r[1][0]
            print(zn,nm,int(H[j]),"n",t.sum(),"sd season/lat only %.2f  +profile %.2f  R2 gain %.2f | sd ratio to obs: random %.2f  conditional %.2f"%(r[0][1],r[1][1],1-(r[1][1]/r[0][1])**2,np.sqrt(E[:,v,j][t].var()+r[0][1]**2)/o.std(),np.sqrt((E[:,v,j][t]+pred).var()+r[1][1]**2)/o.std()))
