"""Fit-year (2019-21) structure check: current-recipe members vs sondes. Obs residual = y - ens mean; member dev = m - ens mean."""
import csv, numpy as np
R="data/kit/rebuild/"
t=np.load(R+"b5_truth.npz"); m=np.load(R+"b5_lr4nf4k_msw3b.npz")
meta={r["case"]:r for r in csv.DictReader(open(R+"b5_cases.csv"))}
it={c:i for i,c in enumerate(t["case"])}; idx=np.array([it[c] for c in m["case"]])
lat=np.array([float(meta[c]["lat"]) for c in m["case"]]); yr=np.array([int(meta[c]["year"]) for c in m["case"]])
elev=np.array([float(meta[c]["elev"]) for c in m["case"]]); assert yr.max()<=2021
H=np.array([10,50,100,150,200,300,500,750,1000,1250,1500]+list(range(2000,18001,500)),float); assert len(H)==44
S=slice(0,40); V="uvT"
Y={v:t[v][idx].astype(float) for v in V}; M={v:m[v][:,S].astype(float) for v in V}
mu={v:np.nanmean(m[v],1).astype(float) for v in V}
O={v:Y[v]-mu[v] for v in V}; D={v:M[v]-mu[v][:,None] for v in V}
lev=lambda z:int(np.argmin(abs(H-z)))
reg={"NHex":lat>25,"trop":abs(lat)<=25,"SHex":lat<-25}
ok=np.all([np.isfinite(Y[v]).all(1) for v in V],0); print("cases",len(lat),"complete",ok.sum(),{k:int((r&ok).sum()) for k,r in reg.items()})
def cc(a,b): a=a.ravel()-a.mean(); b=b.ravel()-b.mean(); return (a*b).mean()/np.sqrt((a*a).mean()*(b*b).mean())
bands={"0-1":(0,1000),"1-3":(1000,3000),"3-5":(3000,5000),"5-9":(5000,9000),"9-12":(9000,12000),"12-15":(12000,15000),"15-18":(15000,18000)}
bi={k:np.where((H>=a)&(H<b+(b==18000)))[0] for k,(a,b) in bands.items()}
def bm(X,g): return np.stack([X[v][g][...,i].mean(-1) for v in V for i in bi.values()],-1)
names=[v+k for v in V for k in bi]
for k,r in reg.items():
    g=r&ok; o=bm(O,g); d=bm(D,g); d=d.reshape(-1,d.shape[-1])
    # per-case standardised so big-variance cases do not rule
    sd=d.reshape(g.sum(),-1,d.shape[-1]).std(1); oz=o/sd; dz=(d.reshape(g.sum(),-1,d.shape[-1])/sd[:,None]).reshape(-1,d.shape[-1])
    Co=np.corrcoef(oz.T); Cd=np.corrcoef(dz.T); n=g.sum(); se=(1-Co**2)/np.sqrt(n)
    df=Co-Cd; print(f"\n== {k} n={n} | obs-resid/member spread ratio per band:"," ".join(f"{a}:{x:.2f}" for a,x in zip(names,np.sqrt((oz**2).mean(0)))))
    iu=[(i,j) for i in range(len(names)) for j in range(i)]; iu.sort(key=lambda p:-abs(df[p])/se[p])
    for i,j in iu[:22]: print(f"  {names[j]:>6} x {names[i]:<6} obs {Co[i,j]:+.2f} mem {Cd[i,j]:+.2f} diff {df[i,j]:+.2f} z {df[i,j]/se[i,j]:+.1f}")
    # block summaries: rms correlation error by variable pair
    for a in range(3):
        for b in range(a,3):
            s=[(i,j) for i in range(7*a,7*a+7) for j in range(7*b,7*b+7) if (a<b or i<j)]
            print(f"  block {V[a]}{V[b]}: rms obs {np.sqrt(np.mean([Co[p]**2 for p in s])):.3f} mem {np.sqrt(np.mean([Cd[p]**2 for p in s])):.3f} rms diff {np.sqrt(np.mean([df[p]**2 for p in s])):.3f} noise {np.sqrt(np.mean([se[p]**2 for p in s])):.3f}")
# thermal wind: dT/dx,dT/dy unknown at one station; but cross-frame check: T tropo thickness resid vs u at jet level
print("\nturning 10m->1km (deg, + = veer) and speed")
def turn(u,v,i,j): return np.degrees(np.arctan2(u[...,i]*v[...,j]-v[...,i]*u[...,j],u[...,i]*u[...,j]+v[...,i]*v[...,j]))*-1
for k,r in reg.items():
    g=r&ok
    for nm,a,b in (("10m-1km",0,lev(1000)),("1-3km",lev(1000),lev(3000)),("3-5km",lev(3000),lev(5000))):
        f=lambda U,W:(np.hypot(U[...,a],W[...,a])>2)&(np.hypot(U[...,b],W[...,b])>3)
        out=[]
        for U,W in ((Y["u"][g],Y["v"][g]),(M["u"][g],M["v"][g]),(mu["u"][g],mu["v"][g])):
            q=turn(U,W,a,b)[f(U,W)]; out.append(f"mean {q.mean():+5.1f} med {np.median(q):+5.1f} |>90| {100*(abs(q)>90).mean():4.1f}%")
        print(f"  {k} {nm}: obs {out[0]} | mem {out[1]} | ensmean {out[2]}")
# frame: along/across ensemble-mean wind (jet level)
print("\nframe along/across the ensemble-mean wind (|mean|>8 m/s): sd, skew, kurt; and east/north")
def mom(x): x=x-x.mean(); s=x.std(); return f"sd {s:5.2f} sk {(x**3).mean()/s**3:+.2f} ku {(x**4).mean()/s**4-3:+.2f}"
for k in ("NHex","SHex"):
    g=reg[k]&ok
    for z in (5000,9000,11000,14000):
        i=lev(z); a=mu["u"][g][:,i]; b=mu["v"][g][:,i]; sp=np.hypot(a,b); q=sp>8; a,b=(a/sp)[q],(b/sp)[q]
        ou,ov=O["u"][g][q,i],O["v"][g][q,i]; du,dv=D["u"][g][q][...,i],D["v"][g][q][...,i]
        print(f"  {k} {z/1e3:.0f}km n={q.sum()} ALONG obs {mom(ou*a+ov*b)} mem {mom((du*a[:,None]+dv*b[:,None]).ravel())} | ACROSS obs {mom(-ou*b+ov*a)} mem {mom((-du*b[:,None]+dv*a[:,None]).ravel())}")
# spectra: 2-18 km uniform 500 m, 5-18
print("\nrms 2nd-difference ratio member/obs (500 m; roughness) and structure function by lag, 5-18 km")
j0=lev(5000)
for v in V:
    for lag in (1,2,4,8,16):
        so=np.sqrt(((Y[v][ok][:,j0+lag:]-Y[v][ok][:,j0:-lag])**2).mean()); sm=np.sqrt(((M[v][ok][:,:,j0+lag:]-M[v][ok][:,:,j0:-lag])**2).mean())
        dd=np.sqrt(((D[v][ok][:,:,j0+lag:]-D[v][ok][:,:,j0:-lag])**2).mean()); oo=np.sqrt(((O[v][ok][:,j0+lag:]-O[v][ok][:,j0:-lag])**2).mean())
        print(f"  {v} lag {lag*.5:.1f} km full {sm/so:.3f}  departure {dd/oo:.3f}")
# stability
g=9.81
def ri(U,W,T):
    dz=np.diff(H); N2=g/((T[...,1:]+T[...,:-1])/2)*(np.diff(T)/dz+.0098); s2=(np.diff(U)**2+np.diff(W)**2)/dz**2; return N2,s2
for k,r in reg.items():
    q=r&ok; a=ri(Y["u"][q],Y["v"][q],Y["T"][q]); b=ri(M["u"][q],M["v"][q],M["T"][q])
    for nm,z0,z1 in (("0-1.5",0,1500),("2-5",2000,5000),("5-12",5000,12000),("12-18",12000,18000)):
        s=(H[:-1]>=z0)&(H[1:]<=z1); f=lambda N,S2:(100*(N[...,s]<0).mean(),100*(N[...,s]<.25*S2[...,s]).mean())
        print(f"  {k} {nm} N2<0 obs {f(*a)[0]:.2f}% mem {f(*b)[0]:.2f}%   Ri<.25 obs {f(*a)[1]:.2f}% mem {f(*b)[1]:.2f}%")
