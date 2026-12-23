"""Minimal-change copula repair, cross-fitted on fit years: members' z-departures get the Monge (least-squares) linear map from the member
covariance to the observed residual correlation, then every level is rank-reordered so its margin (thus every CRPS u/v/T cell) is untouched.
Fit on two of 2019/20/21, scored on the third, and also with held-out station halves. args: vars alpha"""
import csv, sys, numpy as np
R="data/kit/rebuild/"; vs=sys.argv[1]; al=float(sys.argv[2])
t=np.load(R+"b5_truth.npz"); m=np.load(R+"b5_lr4nf4k_msw3b.npz"); meta={r["case"]:r for r in csv.DictReader(open(R+"b5_cases.csv"))}
it={c:i for i,c in enumerate(t["case"])}; ix=[it[c] for c in m["case"]]
lat=np.array([float(meta[c]["lat"]) for c in m["case"]]); yr=np.array([int(meta[c]["year"]) for c in m["case"]]); st=np.array([meta[c]["station"] for c in m["case"]])
H=np.array([10,50,100,150,200,300,500,750,1000,1250,1500]+list(range(2000,18001,500)),float); V="uvT"
Y=np.stack([t[v][ix] for v in V],1).astype(float); X=np.stack([m[v] for v in V],2).astype(float)      # (n,3,44), (n,M,3,44)
ok=np.isfinite(Y).all((1,2)); Y,X,lat,yr,st=Y[ok],X[ok],lat[ok],yr[ok],st[ok]; n,M=X.shape[:2]
mu,sd=X.mean(1),X.std(1); z=(X-mu[:,None])/sd[:,None]; r=(Y-mu)/sd
sel=[i for i,v in enumerate(V) if v in vs]; k=len(sel)*44
zz=z[:,:,sel].reshape(n,M,k); rr=r[:,sel].reshape(n,k)
reg=np.digitize(lat,[-25,25]); us=np.unique(st); half=dict(zip(us,np.random.default_rng(0).integers(0,5,len(us)))); h=np.array([half[s] for s in st])
def sq(C,p): w,U=np.linalg.eigh(C); return (U*np.clip(w,1e-4,None)**p)@U.T
W=np.empty_like(zz)
for g in range(3):
    for y in np.unique(yr):
        for b in range(5):
            te=(reg==g)&(yr==y)&(h==b); tr=(reg==g)&(yr!=y)&(h!=b)
            if not te.any(): continue
            Cm=np.corrcoef(zz[tr][:, ::2].reshape(-1,k).T); rk=np.clip(rr[tr],-4,4); Co=np.corrcoef(rk.T)
            Dl=Co-Cm; w,U=np.linalg.eigh(Dl); K=int(sys.argv[3]) if len(sys.argv)>3 else k; j=np.argsort(-abs(w))[:K]; Ct=Cm+(1-al)*(U[:,j]*w[j])@U[:,j].T; s=sq(Cm,.5); si=sq(Cm,-.5); A=si@sq(s@Ct@s,.5)@si
            W[te]=zz[te]@A
            if len(sys.argv)>4:   # seam shift: only T above ~10 km moves, by a smooth b(z) x the member's own 5-9 km mean departure (T only)
                lo=(H>=5000)&(H<9000); a=lambda q:q[...,lo].mean(-1); f=lambda q:(a(q).ravel()@q.reshape(-1,44))/(a(q).ravel()**2).sum()
                G=(f(rk-rk.mean(0))-f(zz[tr]))*np.clip((H-9000)/3000,0,1); G=np.convolve(np.pad(G,2,mode="edge"),np.ones(5)/5,"valid"); G[H<9500]=0
                q=lambda w:w+a(w)[...,None]*G; W[te]=q(zz[te])/np.sqrt((q(zz[tr])**2).mean((0,1))/(zz[tr]**2).mean((0,1)))
# rank reorder: level margin of the raw members in the order of W
new=zz.copy(); o=np.argsort(np.argsort(W,1),1); new=np.take_along_axis(np.sort(zz,1),o,1)
X2=X.copy(); X2[:,:,sel]=(new.reshape(n,M,len(sel),44)*sd[:,None][:,:,sel]+mu[:,None][:,:,sel])
import os
if os.environ.get('NOREORDER'): X2[:,:,sel]=(W-W.mean(1,keepdims=True)).reshape(n,M,len(sel),44)*sd[:,None][:,:,sel]+mu[:,None][:,:,sel]; print('NO REORDER')
else: assert np.allclose(np.sort(X2,1),np.sort(X,1))
def crps(x,y): s=np.sort(x,1); w=(2*np.arange(1,M+1)-M-1)/(M*(M-1)); return abs(x-y[:,None]).mean(1)-(s*w.reshape((1,-1)+(1,)*(x.ndim-2))).sum(1)
def vario(x,y):
    q=np.zeros(len(x))
    for a in range(44):
        q+=((abs(y[:,a:a+1]-y)**.5-(abs(x[...,a:a+1]-x)**.5).mean(1))**2).sum(1)
    return q
def es(x,y): # both pair halves
    s=sd_clim[None]; d=np.sqrt((((x-y[:,None])/s)**2).sum(-1)).mean(1)
    return d-.5*np.mean([np.sqrt((((x-np.roll(x,j,1))/s)**2).sum(-1)).mean(1) for j in range(1,50,3)],0)
def boot(a,b):
    G=np.unique(st,return_inverse=True)[1]; A=np.bincount(G,a); B=np.bincount(G,b); rg=np.random.default_rng(1); q=[]
    for _ in range(1000): i=rg.integers(0,len(A),len(A)); q.append(100*(B[i].sum()/A[i].sum()-1))
    lo,hi=np.percentile(q,[2.5,97.5]); return f"{100*(b.sum()/a.sum()-1):+.2f}% [{lo:+.2f},{hi:+.2f}]"
L=lambda z:int(np.argmin(abs(H-z)))
def psfc(T): # log(p18/p0) hypsometric from T profile (g/R * integral dz/T)
    return (-9.80665/287.05)*((2/(T[...,1:]+T[...,:-1]))*np.diff(H)[:T.shape[-1]-1]).sum(-1)
def rho(T,i): return psfc(T[...,:i+1])-np.log(T[...,i])
met={}
for i,v in enumerate(V):
    met["vario "+v]=lambda x,y,i=i:vario(x[:,:,i],y[:,i]); 
    sd_clim=Y[:,i].std(0); met["ES "+v]=(lambda x,y,i=i,c=sd_clim:(globals().__setitem__("sd_clim",c),es(x[:,:,i],y[:,i]))[1])
b5=(H>=5000); 
met["minT 5-18"]=lambda x,y:crps(x[:,:,2][...,b5].min(-1),y[:,2][:,b5].min(-1))
met["z cold point"]=lambda x,y:crps(H[b5][x[:,:,2][...,b5].argmin(-1)],H[b5][y[:,2][:,b5].argmin(-1)])
for zt in (5000,10000,18000):
    met[f"ln p({zt//1000}km)|sfc"]=lambda x,y,i=L(zt):crps(psfc(x[:,:,2,:i+1]),psfc(y[:,2,:i+1]))
for zt in (5000,9000,12000,16000):
    met[f"ln rho({zt//1000}km)"]=lambda x,y,i=L(zt):crps(rho(x[:,:,2],i),rho(y[:,2],i))
sp=lambda x:np.hypot(x[...,0,:],x[...,1,:]); met["jet max 5-16"]=lambda x,y:crps(sp(x)[...,(H>=5000)&(H<=16000)].max(-1),sp(y)[...,(H>=5000)&(H<=16000)].max(-1))
q=(H>=5000)&(H<=16000)
met["qbar proxy max 5-16"]=lambda x,y:crps((np.stack([rho(x[:,:,2],i) for i in np.where(q)[0]],-1)+2*np.log(sp(x)[...,q]+300)).max(-1),(np.stack([rho(y[:,2],i) for i in np.where(q)[0]],-1)+2*np.log(sp(y)[...,q]+300)).max(-1))
crT=lambda x,y,a,b:crps(x[:,:,2],y[:,2])[:,(H>=a)*(H<b)].mean(1)
for a,b in ((0,1000),(1000,5000),(5000,12000),(12000,18001)): met[f"crps T {a}-{b}"]=lambda x,y,a=a,b=b:crT(x,y,a,b)
print("vars",vs,"alpha",al,"n",n,"(CRPS of every level unchanged by construction)")
for k_,f in met.items(): print(f"  {k_:22s} {boot(f(X,Y),f(X2,Y))}")
ss=lambda x,y:(((y-x.mean(1))**2).mean()/x.var(1,ddof=1).mean())**.5
for zt in (5000,10000,18000): i=L(zt); print(f"  err/spread ln p({zt//1000}km): before {ss(psfc(X[:,:,2,:i+1]),psfc(Y[:,2,:i+1])):.3f} after {ss(psfc(X2[:,:,2,:i+1]),psfc(Y[:,2,:i+1])):.3f}")
g=9.81
for nm,x in (("obs",Y),("raw",X),("new",X2)):
    T=x[...,2,:]; d=np.diff(T)/np.diff(H)+.0098; s=H[:-1]>=2000; S2=((np.diff(x[...,:2,:])/np.diff(H))**2).sum(-2); N2=g/T[...,1:]*d
    print(f"  {nm}: superadiabatic >2km {100*(d[...,s]<0).mean():.2f}%  Ri<.25 >2km {100*(N2[...,s]<.25*S2[...,s]).mean():.2f}%")
