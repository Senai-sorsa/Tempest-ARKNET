"""DEV diagnostic (2022-23), nothing fitted.
1 target algebra: two independent base members of a case play 'data' and 'anchor'; sd of taper / fade / random-switch targets over sd of a member.
2 month-block variance of the T error (shared by all stations of a zonal belt), with sampling noise removed.
3 rank transplant: keep the fine-tune's member order, take the base's sorted values for T above z0."""
import numpy as np, pandas as pd, sys
sys.path[:0]=[".","scripts/global"]
import earthgram_global as EG
H=np.asarray(EG.heights()).astype(float); K="data/kit/rebuild/"; t=np.load(K+"dev_truth.npz"); cs=pd.read_csv(K+"dev_cases.csv"); keep=(cs.year<=2023).to_numpy(); C=cs[keep].reset_index(drop=True); st=C.station.to_numpy()
print("columns",list(C.columns),"n",len(C))
g=lambda n,v:np.load(K+n+".npz")[v][keep].astype(np.float64)
b=g("i5e_base","T"); y=t["T"][keep].astype(float)
hi=int(np.searchsorted(H,11000.)); print("seam",H[hi],"levels",len(H))
r=np.random.default_rng(0); p=r.permutation(b.shape[1]); d,a=b,b[:,p]
w=np.clip(1-(H-H[hi])/4500,0,1); w[:hi]=0
sp=np.where(H>=H[hi],a+w*(d[:,:,hi-1:hi]-a[:,:,hi-1:hi]),d)
f=np.clip(1-(H-H[hi])/3000,0,1); f[:hi]=0   # weight of the anchor in the fade
fd=np.where(H>=H[hi],d+f*(sp-d),d); sw=np.where((H>=H[hi])&(r.random(b.shape[:2])[:,:,None]<f),sp,d)
s0=np.sqrt(b.var(1).mean(0)); q=[int(np.argmin(abs(H-z))) for z in (10000,11000,12000,13000,14000,15000,16000,17000)]
for n,x in (("taper",sp),("taper+fade3",fd),("taper+switch",sw)): print(f"{n:13s}",[f"{H[i]/1e3:.1f}km {np.sqrt(x.var(1).mean(0))[i]/s0[i]:.2f}" for i in q])
i17=q[-1]; col={k.lower():k for k in C.columns}
if "month" in col: mo=C[col["month"]]
else: mo=pd.to_datetime(C[[k for k in C.columns if k.lower() in("date","time","valid","datetime","time_utc")][0]]).dt.month
C["mo"]=np.asarray(mo); lat=C[col["lat"]]; C["belt"]=np.digitize(lat,[-30,30,60])
for n in ("i5e_base","gxs_lr4nf4k_s100"):
    x=g(n,"T")[:,:,i17]; C["e"]=y[:,i17]-x.mean(1); E=C.dropna(subset=["e"]); s=E.groupby(["belt","year","mo"]).e.agg(["mean","var","count"]); s=s[s["count"]>=5]
    tau=(s["mean"]**2-s["var"]/s["count"]).mean(); print(n,"month-belt shared error var share of MSE",round(tau/(E.e**2).mean(),3),"blocks",len(s),"model var/MSE",round(x.var(1,ddof=1).mean()/(E.e**2).mean(),3))
def crps(x,y):
    x=np.sort(x,1); M=x.shape[1]; W=(2*np.arange(1,M+1)-M-1)[None,:,None]; return np.abs(x-y[:,None]).mean(1)-(W*x).sum(1)/M**2
def ci(n,o,mode="mean"):
    m=np.isfinite(n)&np.isfinite(o); n=np.where(m,n,0);o=np.where(m,o,0); u=np.unique(st); A=np.array([n[st==s].sum() for s in u]);B=np.array([o[st==s].sum() for s in u]); i=np.random.default_rng(0).integers(0,len(u),(2000,len(u))); z=(A[i].sum(1)/B[i].sum(1)-1)*100; return f"{(A.sum()/B.sum()-1)*100:+.2f} [{np.percentile(z,2.5):+.2f},{np.percentile(z,97.5):+.2f}]"
def vario(x,y):
    k=[int(np.argmin(abs(H-z))) for z in range(1000,18001,1000)]; out=0
    for i in range(len(k)):
        for j in range(i): out=out+(np.abs(y[:,k[i]]-y[:,k[j]])**.5-(np.abs(x[:,:,k[i]]-x[:,:,k[j]])**.5).mean(1))**2/(i-j)
    return out
B=(H>=12000)&(H<=18000)
for n in ("gxs_lr4nf_s100","gxs_lr4nf4k_s100","gxs_lr4nf4k_s200"):
    x=g(n,"T"); M=x.shape[1]; assert M==b.shape[1]
    tr=np.take_along_axis(np.sort(b,1),x.argsort(1).argsort(1),1); av=(tr+x)/2
    for lab,z in (("transplant",tr),("half",av)):
        for kind,W in (("hard12",(H>=12000)*1.),("ramp11-14",np.clip((H-11000)/3000,0,1))):
            m=x+W*(z-x); print(n,lab,kind,"crps T12-18",ci(crps(m[:,:,B],y[:,B]).sum(1),crps(x[:,:,B],y[:,B]).sum(1)),"vario T",ci(vario(m,y),vario(x,y)),flush=True)
