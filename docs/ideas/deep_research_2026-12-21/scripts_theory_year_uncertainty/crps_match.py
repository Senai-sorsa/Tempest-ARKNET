"""DEV diagnostic, nothing fitted to truth: give a fine-tuned arm the base model's per-case spread of T above 11 km, x' = mu + (x - mu) * sd_base / sd_ft.
Prints standard-CRPS change (%) with a station-block bootstrap, and the within / between net split of the variance (4 nets pooled in blocks if the bench stores them so)."""
import numpy as np, pandas as pd, sys
sys.path[:0]=[".","scripts/global"]
import earthgram_global as EG
H=np.asarray(EG.heights()); K="data/kit/rebuild/"; t=np.load(K+"dev_truth.npz"); cs=pd.read_csv(K+"dev_cases.csv"); keep=(cs.year<=2023).to_numpy(); st=cs.station.to_numpy()[keep]
band=(H>=12000)&(H<=18000)
def crps(x,y):
    x=np.sort(x,1); M=x.shape[1]; w=(2*np.arange(1,M+1)-M-1)[None,:,None]
    return np.abs(x-y[:,None]).mean(1)-(w*x).sum(1)/M**2
def boot(d,b):
    u=np.unique(st); D=np.array([np.nansum(d[st==s]) for s in u]); B=np.array([np.nansum(b[st==s]) for s in u]); r=np.random.default_rng(0); i=r.integers(0,len(u),(2000,len(u)))
    q=np.percentile(D[i].sum(1)/B[i].sum(1)*100,[2.5,97.5]); return f"{D.sum()/B.sum()*100:+.2f} [{q[0]:+.2f},{q[1]:+.2f}]"
for v in ("T","u","v"):
    y=t[v][keep][:,band].astype(float); g=lambda n:np.load(K+n+".npz")[v][keep][:,:,band].astype(np.float64)
    b=g("i5e_base"); cb=crps(b,y); m=np.isfinite(y); cb[~m]=np.nan; sb=b.std(1,ddof=1)
    for n in ("gx22h_ssruv_s100","gxs_lr4_s100","gxs_lr4nf_s100","gxs_lr4nf4k_s100","gxs_lr4nf4k_s200","gxs_lr4nf4kb16_s100","gxs_stkCnf_s100"):
        try: x=g(n)
        except FileNotFoundError: continue
        c=crps(x,y); c[~m]=np.nan; mu=x.mean(1,keepdims=True); s=x.std(1,ddof=1)
        z=mu+(x-mu)*(sb/s)[:,None]; cz=crps(z,y); cz[~m]=np.nan
        gl=np.sqrt((sb**2).mean(0)/(s**2).mean(0)); z2=mu+(x-mu)*gl[None,None]; c2=crps(z2,y); c2[~m]=np.nan
        P=lambda a:a.reshape(len(a),-1).tolist()
        print(f"{v} {n:22s} vs base {boot(c-cb,cb):24s} base spread/case vs self {boot(cz-c,c):24s} base spread/level vs self {boot(c2-c,c):24s} level ratio {gl.min():.2f}-{gl.max():.2f}",flush=True)
