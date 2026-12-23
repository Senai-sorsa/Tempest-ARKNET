"""c1: is each member as alike across the 18 km join as real balloons are? Default served tool vs balloons 2022-23 (look only).
Likeness = correlation of the day-to-day part (station-month mean taken out) between two heights 3 km apart.
Tool: single-site call to 80 km, 100 members, same stations and months. Locked places left out."""
import glob, sys, numpy as np, warnings; warnings.filterwarnings("ignore")
import tempest_arknet.api as a
from tempest.geo.holdout import locked_mask
P=[(13000,16000),(14000,17000),(16000,19000),(17000,20000),(19000,22000)]
rng=np.random.default_rng(0)
def sets(lo,hi,k):
    out=[]
    fs=sorted(glob.glob("data/igra_heights/*.npz")); rng.shuffle(fs)
    for f in fs:
        z=np.load(f)
        if not z.files: continue
        if not len(z["lat"]): continue
        la,lon=float(z["lat"][-1]),float(z["lon"][-1])
        if not lo<=abs(la)<hi or bool(np.ravel(locked_mask(np.array([la]),np.array([lon])))[0]): continue
        t=z["time"]
        if not len(t) or t[-1]<np.datetime64("2022-06-01T00"): continue
        ok=(t>=np.datetime64("2022-01-01T00"))&(t<np.datetime64("2024-01-01T00"))
        if ok.sum()<200: continue
        h=z["heights"]; ix=[(int(np.argmin(abs(h-p))),int(np.argmin(abs(h-q)))) for p,q in P]
        if any(abs(h[i]-p)>1 or abs(h[j]-q)>1 for (i,j),(p,q) in zip(ix,P)): continue
        m=str(rng.integers(1,13)).zfill(2); y=str(rng.integers(2022,2024))
        s=ok&(t.astype("datetime64[M]")==np.datetime64(f"{y}-{m}"))
        w=t[s].astype("datetime64[h]").astype(int)%24
        if not len(w): continue
        hh=np.bincount(w).argmax(); s[np.flatnonzero(s)[w!=hh]]=False
        if s.sum()<12: continue
        out.append((la,lon,float(z["elev"][-1]),f"{y}-{m}-15 {hh:02d}:00",{v:np.where(z[v][s]<-9000,np.nan,z[v][s]/10.) for v in "uvT"},ix)); z.close()
        if len(out)==k: break
    return out
ABOUT=len(sys.argv)>2   # "mean": balloons measured from the tool's own mean (upper bracket: tool bias and year-to-year part left in)
def corr(l,ref=None):
    ref=ref or l
    x=np.concatenate([i-a.mean() for (i,j),(a,b) in zip(l,ref)]);y=np.concatenate([j-b.mean() for (i,j),(a,b) in zip(l,ref)]);return (x*y).mean()/np.sqrt((x*x).mean()*(y*y).mean())
for lo,hi in (((0,15),(15,30),(30,60))[int(sys.argv[1])],):
    ss=sets(lo,hi,12); B={};M={}
    for n,(la,lon,el,w,d,ix) in enumerate(ss):
        try: m=a.monte_carlo(a.LaunchSite("x",la,lon,el),w,"UTC",n=60,seed=100+n,top_m=30000.,step_m=250.,obs=False)
        except Exception as e: print("skip",type(e).__name__,str(e)[:80]); continue
        r=m.run_profile(0); z=r[[c for c in r.columns if c.startswith("alt")][0]].to_numpy(float)
        for v,c in (("u","u"),("v","v"),("T","temp")):
            x=m.values(c).reshape(m.n,-1)
            for q,(i,j) in enumerate(ix):
                o=np.isfinite(d[v][:,i]+d[v][:,j])
                if o.sum()<10: continue
                B.setdefault((v,q),[]).append((d[v][o,i],d[v][o,j])); M.setdefault((v,q),[]).append((x[:,np.argmin(abs(z-P[q][0]))],x[:,np.argmin(abs(z-P[q][1]))]))
    print(f"|lat| {lo}-{hi}: {len(ss)} station-months; tool / balloon [95 % range of tool minus balloon]")
    for v in "uvT":
        o=[]
        for q,(p,r_) in enumerate(P):
            b,mm=B.get((v,q),[]),M.get((v,q),[]); k=len(b)
            if k<4: continue
            bs=[]
            for _ in range(400):
                g=rng.integers(0,k,k); bs.append(corr([mm[i] for i in g])-corr([b[i] for i in g],[mm[i] for i in g] if ABOUT else None))
            o.append(f"{p/1000:g}-{r_/1000:g}: {corr(mm):.2f}/{corr(b,mm if ABOUT else None):.2f} [{np.quantile(bs,.025):+.2f},{np.quantile(bs,.975):+.2f}]")
        print("  ",v," ; ".join(o),flush=True)
