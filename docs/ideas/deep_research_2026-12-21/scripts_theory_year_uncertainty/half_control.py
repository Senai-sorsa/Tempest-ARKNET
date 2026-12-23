"""DEV diagnostic (2022-23), nothing fitted (weights fixed at 0.5 / 1). Quantile average above 11 km (ramp 11-14 km) of a bench with the frozen base,
against the control: the same average with another fine-tuned seed. % change of CRPS, twCRPS (belt truth q10/q90; pinned diagnostic thresholds) and variogram; station-block CI."""
import numpy as np, pandas as pd, sys, os
sys.path[:0]=[".","scripts/global"]
import earthgram_global as EG
H=np.asarray(EG.heights()).astype(float); K="data/kit/rebuild/"; t=np.load(K+"dev_truth.npz"); cs=pd.read_csv(K+"dev_cases.csv"); keep=(cs.year<=2023).to_numpy(); C=cs[keep]; st=C.station.to_numpy(); yr=C.year.to_numpy(); belt=np.digitize(C.lat,[-30,30,60])
g=lambda n,v:np.load(K+n+".npz")[v][keep].astype(np.float64)
def crps(x,y):
    x=np.sort(x,1); M=x.shape[1]; W=(2*np.arange(1,M+1)-M-1)[None,:,None]; return np.abs(x-y[:,None]).mean(1)-(W*x).sum(1)/M**2
def ci(n,o,s=slice(None)):
    m=np.isfinite(n)&np.isfinite(o); n=np.where(m,n,0)[s];o=np.where(m,o,0)[s]; q=st[s]; u=np.unique(q); A=np.array([n[q==k].sum() for k in u]);B=np.array([o[q==k].sum() for k in u]); i=np.random.default_rng(0).integers(0,len(u),(2000,len(u))); z=(A[i].sum(1)/B[i].sum(1)-1)*100; return f"{(A.sum()/B.sum()-1)*100:+.2f}[{np.percentile(z,2.5):+.2f},{np.percentile(z,97.5):+.2f}]"
def vario(x,y):
    k=[int(np.argmin(abs(H-z))) for z in range(1000,18001,1000)]; out=0
    for i in range(len(k)):
        for j in range(i): out=out+(np.abs(y[:,k[i]]-y[:,k[j]])**.5-(np.abs(x[:,:,k[i]]-x[:,:,k[j]])**.5).mean(1))**2/(i-j)
    return out
W=np.clip((H-11000)/3000,0,1); B=(H>=12000)&(H<=18000)
STK="lr4nf4k_msw3a_lqm70s50_sshigh_uv"
for v in ("T","u","v"):
    y=t[v][keep].astype(float); yb=y[:,B]; lo=np.zeros((len(y),B.sum())); hi=lo.copy()
    for b in np.unique(belt): lo[belt==b]=np.nanquantile(yb[belt==b],.1,0); hi[belt==b]=np.nanquantile(yb[belt==b],.9,0)
    for n in ("gxs_lr4nf4k_s100",STK):
        if not os.path.exists(K+n+".npz"): print("missing",n); continue
        x=g(n,v); rk=x.argsort(1).argsort(1); xb=x[:,:,B]
        for p in ("i5e_base","gxs_lr4nf4k_s200","gxs_lr4nf4k_s300"):
            o=g(p,v)
            if o.shape!=x.shape: print("shape",p,o.shape,x.shape); continue
            tr=np.take_along_axis(np.sort(o,1),rk,1); z=x+0.5*W*(tr-x); zb=z[:,:,B]
            a,c=crps(zb,yb).sum(1),crps(xb,yb).sum(1)
            f=lambda x:(crps(np.minimum(x,lo[:,None]),np.minimum(yb,lo)).sum(1),crps(np.maximum(x,hi[:,None]),np.maximum(yb,hi)).sum(1)); A,O=f(zb),f(xb)
            print(f"{v} {n[:22]:22s} +half {p:17s} crps {ci(a,c)} 2022 {ci(a,c,yr==2022)} 2023 {ci(a,c,yr==2023)} tw<q10 {ci(A[0],O[0])} tw>q90 {ci(A[1],O[1])} vario {ci(vario(z,y),vario(x,y))} sd x{np.sqrt(zb.var(1).mean()/xb.var(1).mean()):.2f}",flush=True)
