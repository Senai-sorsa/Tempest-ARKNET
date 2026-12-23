"""T 14-18 km spread: same 3000 training rows <= 2021 and same noise seed through checkpoints that differ in one thing. CPU.
within = sd over noise inside one member; between = fair sd of the member means; resid = fair RMSE of the pooled mean to the present splice target (2 draws)."""
import numpy as np, torch, tomllib, os
from tempest.generator import train as T, s25_models
torch.set_num_threads(4); rng=np.random.default_rng(3)
D=T._load("data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz"); yr=np.asarray(D["year"]); assert yr.max()<=2021
ix=np.sort(rng.choice(len(yr),3000,replace=False)); C=np.asarray(D["cond"][ix],np.float32); lat=abs(C[:,[str(x) for x in D["cond_names"]].index("lat")]); tg=np.asarray(D["target"][ix],np.float32)
H=np.asarray(T.HEIGHTS,float); J=[int(np.argmin(abs(H-z))) for z in(9000,14000,16000,17000,18000)]; M=24; s=int(np.searchsorted(H,11000.)); w=torch.as_tensor((1-(H-H[s])/4500).clip(0,1)).float()
def norm(f): c=torch.load(f,map_location="cpu",weights_only=True); m=c.get("members",[c])[0]; return {k:v.float() for k,v in m["norm"].items()},m["n_cond"]
def levs(y,n): return (y[...,:176]*n["ts"][:176]+n["tm"][:176]).reshape(*y.shape[:-1],4,44).cumsum(-1)[...,[0,2],:]
@torch.inference_mode()
def run(f):
    n,nc=norm(f); t=s25_models.load_teacher(f,n,"cpu"); c=(torch.from_numpy(C[:,:nc])-n["cm"])/n["cs"]; torch.manual_seed(11); mu=[];va=[]
    for m in t.models:
        L=torch.cat([levs(m(c[i:i+500],M).float(),n)[...,J] for i in range(0,len(c),500)]); mu.append(L.mean(1)); va.append(L.var(1))
    return torch.stack(mu),torch.stack(va)
B="models/rebuild/i5e_base.pt"; nb,nc=norm(B); tb=s25_models.load_teacher(B,nb,"cpu"); cb=(torch.from_numpy(C[:,:nc])-nb["cm"])/nb["cs"]; tt=(torch.from_numpy(tg)-nb["tm"])/nb["ts"]; torch.manual_seed(7)
with torch.inference_mode():
    Y=[]
    for _ in range(2):
        a=torch.cat([tb(cb[i:i+500],4).float()[:,torch.randint(0,4*0+4,(1,)).item()] for i in range(0,3000,500)]); Y.append(levs(T.anchor_splice(tt,a,s,nb["tm"],nb["ts"],4,44,[0,1,2],w),nb)[...,J])
names=["i5e_base","gxs_lr4nf4ksn_s100_step2500","gxs_lr4nf4ksn_s100_step3000","gxs_lr4nf4ksn_s100_step3500","gxs_lr4nf4ksn_s100","gxs_lr4nf4ksn_s100_soup3","gxs_lr4nf4ksn_s100_soup4","gxs_lr4nf4kpol_s100","gxs_lr4nf2k_s100","gxs_lr3nf_s100","gxs_lr6nf_s100","gxs_lr4nf6k_s100","gxs_stkCnf_s100","i5e_base16k","gxs_lr4nf4kb16_s100"]
b0=None
for f in names:
    p=f"models/rebuild/{f}.pt"
    if not os.path.exists(p): print("missing",p); continue
    mu,va=run(p); k=len(mu); W=va.mean(0); Bt=(mu.var(0)-W/M).clamp_min(0) if k>1 else 0*W; tot=W+Bt; mm=mu.mean(0); R=torch.stack([(y-mm)**2 for y in Y]).mean(0)-W/(M*k)
    if b0 is None: b0=tot
    q=torch.quantile(b0[:,1,3],torch.tensor([1/3,2/3])); g=torch.bucketize(b0[:,1,3],q)
    r=lambda x:" ".join(f"{float(v):5.2f}" for v in x.mean(0).clamp_min(0).sqrt())
    z=[torch.as_tensor(m) for m in(lat<30,(lat>=30)&(lat<50),lat>=50)]; rat=lambda m:float((tot[m][:,1,3].mean()/b0[m][:,1,3].mean()).sqrt())
    print(f"{f:30s} n={k} T 9/14/16/17/18: within {r(W[:,1])} | between {r(Bt[:,1])} | resid {r(R[:,1])} | T17 sd/base by zone {' '.join(f'{rat(m):.2f}' for m in z)} by base-spread third {' '.join(f'{rat(g==i):.2f}' for i in range(3))} | u within {r(W[:,0])}",flush=True)
