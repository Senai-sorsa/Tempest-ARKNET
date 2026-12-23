"""Items 1 + 3: rebuild the fine-tune target the trainer sees (table + drawn departure, below the splice) and compare with the balloon itself.
Table rows <= 2021. Table T is balloon only up to ~1 km (then fades to ERA5 by 3 km); u, v are balloon at every height."""
import numpy as np, torch, tomllib
from tempest.generator import train as tr
H=np.asarray(tr.HEIGHTS,float); nh=len(H); rng=np.random.default_rng(0)
D=tr._load("data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz")
yr=np.asarray(D["year"]); print("rows",len(yr),"years",yr.min(),yr.max(),"| correction:",str(D["correction"]))
ok=np.flatnonzero(yr<=2021); s=np.sort(rng.choice(ok,60000,replace=False))
n=[str(x) for x in D["cond_names"]]
cond=np.asarray(D["cond"][s][:, [n.index("lat"),n.index("doy_sin"),n.index("doy_cos")]],float); lat=cond[:,0]
doy=np.mod(np.arctan2(cond[:,1],cond[:,2])/(2*np.pi)*365.25,365.25)
t=np.asarray(D["target"][s],np.float64); nt=t.shape[1]
c=tomllib.load(open("configs/rebuild/gxs_lr4nf4k_s100.toml","rb"))
b=tomllib.load(open("configs/rebuild/i5e_base.toml","rb"))
kw=dict(var_scale=c["depart_var_scale"],var_zmin=c["depart_var_zmin"],scale_anom=True,scale_zmax=c["depart_scale_zmax"],scale_zmin=c["depart_scale_zmin"],scale_smooth=c["depart_scale_smooth"])
raw=tr.depart_tables(c["depart_bank"],c["depart_vars"],np.ones(nt),lat,doy,nt)
rec=tr.depart_tables(c["depart_bank"],c["depart_vars"],np.ones(nt),lat,doy,nt,**kw)
key=rec["key"]; U=rng.random(len(s)); on=(rng.random(len(s))<c["depart_prob"])[:,None]
def draw(tab): 
    j=tab["start"][key]+(U*tab["cnt"][key]).astype(int); return tab["bank"][j].astype(np.float64)
def win(x,g):
    m=np.stack([np.bincount(g,x[:,k],72) for k in range(x.shape[1])],1)/np.maximum(np.bincount(g,minlength=72),1)[:,None]; return x-m[g]
hs=[10,50,100,200,300,500,750,1000,1500,2000,3000,5000,8000,10000]; hs=[h for h in hs if h in H]; ix=[int(np.flatnonzero(H==h)[0]) for h in hs]
Z={"tropics":np.abs(lat)<23.5,"mid":(np.abs(lat)>=23.5)&(np.abs(lat)<60),"polar":np.abs(lat)>=60}
F=lambda a:" ".join(f"{x:6.2f}" for x in a)
print("heights        ",F(hs))
dr,dc=draw(raw),draw(rec)
for i,v in enumerate("uvT"):
    sl=slice(i*nh,(i+1)*nh); L=np.cumsum(t[:,sl],1)[:,ix]; R=np.cumsum(dr[:,sl],1)[:,ix]; C=np.cumsum(dc[:,sl],1)[:,ix]
    for z,m in Z.items():
        a=win(L[m],key[m]); q=win((L+C*on)[m],key[m])
        print(f"{v} {z:8s} n {m.sum()}")
        print("  sd table      ",F(a.std(0))); print("  sd target/tab ",F(q.std(0)/a.std(0)))
        print("  sd bank raw   ",F(win(R[m],key[m]).std(0))); print("  sd recipe dep ",F(win(C[m],key[m]).std(0)))
        print("  mean added x.7",F((C*on)[m].mean(0))); print("  mean full     ",F(C[m].mean(0)))
