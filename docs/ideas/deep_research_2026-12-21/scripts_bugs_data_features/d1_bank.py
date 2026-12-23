"""Bank cell means (zone x month): size of the mean offset that depart_prob gates. Years <= 2021 by construction of the bank."""
import numpy as np
from tempest.generator.train import _load_one
H=np.array([10,50,100,150,200,300,500,750,1000,1250,1500]+list(range(2000,18001,500)))
d=_load_one("data/train/depart_bank.npz"); print({k:(v.shape,v.dtype) for k,v in d.items()})
D=np.asarray(d["depart"]); lat=np.asarray(d["lat"]); mon=np.asarray(d["month"])
z=np.clip((lat+90)//30,0,5).astype(int); print("n per zone",np.bincount(z))
show=[10,200,1000,3000,5000,8000,11000,12000,13000,14000,15000,16000,17000,18000]
ix=[int(np.flatnonzero(H==h)[0]) for h in show]
for v,n in enumerate("uvT"):
    print("\n",n,"mean by zone S->N; heights",show)
    for k in range(6):
        x=D[z==k][:,v]; print(k," ".join(f"{a:+6.2f}" for a in x[:,ix].mean(0))," | sd"," ".join(f"{a:5.2f}" for a in x[:,ix].std(0)))
    cm=np.array([[D[(z==k)&(mon==m)][:,v].mean(0) for m in range(1,13)] for k in range(6)])
    print("rms cell mean"," ".join(f"{a:6.2f}" for a in np.sqrt((cm[...,ix]**2).mean((0,1)))))
    print("max |cell mean|"," ".join(f"{a:6.2f}" for a in np.abs(cm[...,ix]).max((0,1))))
# constant held top share: last two levels equal
for v,n in enumerate("uvT"):
    print(n,"share with depart held flat at top (17.5==18km)",(D[:,v,-1]==D[:,v,-2]).mean().round(3),"15.5==18",(D[:,v,-1]==D[:,v,-6]).mean().round(3))
