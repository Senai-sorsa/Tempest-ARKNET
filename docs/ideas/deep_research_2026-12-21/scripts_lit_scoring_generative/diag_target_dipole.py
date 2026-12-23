"""Where does the T tropo x strato coupling go? Balloon/ERA5 pairs <= 2021 (memory-mapped, strided), anomalies from point x month mean:
real sonde, ERA5, ERA5 + random-day departure (x1.0 and x1.7 below 10 km, prob 0.7), then the 11 km splice with an independent draw (4.5 km taper)."""
import zipfile, struct, numpy as np
from numpy.lib import format as F
from tempest.profiles.to_heights import HEIGHTS
P = "data/train/balloon_pairs.npz"; H = np.asarray(HEIGHTS, float); Z = H/1000
def mm(name):
    with zipfile.ZipFile(P) as z: i = z.getinfo(name+".npy"); assert i.compress_type == 0
    with open(P,"rb") as f:
        f.seek(i.header_offset+26); a,b = struct.unpack("<HH", f.read(4)); f.seek(i.header_offset+30+a+b)
        v = F.read_magic(f); s,_,d = (F.read_array_header_1_0 if v==(1,0) else F.read_array_header_2_0)(f); o = f.tell()
    return np.memmap(P, d, "r", o, s)
t = np.array(mm("time")); pt = np.array(mm("point")); idx = np.arange(0,len(t),12); idx = idx[t[idx].astype("M8[Y]").astype(int)+1970 <= 2021]
g = lambda n: np.array(mm(n)[idx][:,2], "f8")
o, e = g("obs"), g("era"); ok = np.isfinite(o[:,Z>=1]).all(1)&np.isfinite(e[:,Z>=1]).all(1); o,e = o[ok],e[ok]; idx = idx[ok]; print("rows", len(o), "T units mean", o[:,20].mean().round(1))
mo = t[idx].astype("M8[M]").astype(int)%12; k = np.unique(pt[idx].astype(int)*12+mo, return_inverse=True)[1]; n = np.bincount(k); use = n[k] >= 8
def an(x):
    m = np.stack([np.bincount(k,x[:,j])/n for j in range(x.shape[1])],1); return (x-m[k])*np.sqrt(n/np.maximum(n-1,1))[k][:,None]
rng = np.random.default_rng(0); x = np.nan_to_num(o-e); d = x-x.mean(0); pm = rng.permutation(len(d)); on = (rng.random(len(d))<.7)[:,None]; w = np.clip((12000-H)/2000,0,1)*np.clip((H-1000)/2000,0,1)
e0 = np.nan_to_num(e); t1 = e0+d[pm]*on; t17 = e0+d[pm]*on*(1+.7*w)
def within(k):                                             # another day of the same point and month = independent draw given the condition
    q = np.lexsort((rng.random(len(k)),k)); r = q.copy(); s = np.r_[0,np.cumsum(n)]
    for a,b in zip(s[:-1],s[1:]): r[a:b] = np.roll(q[a:b],1)
    p = np.empty(len(k),int); p[q] = r; return p
sm = np.searchsorted(H,11000); tw = np.clip(1-(H-H[sm])/4500,0,1); a = e0[within(k)]; sp = t17.copy(); sp[:,sm:] = a[:,sm:]+tw[sm:]*(t17[:,sm-1:sm]-a[:,sm-1:sm])
lo,mi,hi,c = [(Z>=p)&(Z<q) for p,q in ((1,5),(5,10),(12.5,17),(1,18.1))]
for nm,y in (("sonde",o),("ERA5",e),("ERA5 + random departure x1",t1),("... x1.7 below 10 km",t17),("... + 11 km splice = target",sp)):
    y = an(np.nan_to_num(y))[use]; s = y/np.sqrt((y**2).mean(0)).clip(1e-9); f = [s[:,b].mean(1) for b in (lo,mi,hi)]; cc = np.corrcoef(f)
    print(f"{nm:30} Tlo-Thi {cc[0,2]:+.2f}  Tmid-Thi {cc[1,2]:+.2f}  Tlo-Tmid {cc[0,1]:+.2f}  sd 1-5 {y[:,lo].std():.2f} 5-10 {y[:,mi].std():.2f} 12.5-17 {y[:,hi].std():.2f}  column-mean var {y[:,c].mean(1).var():.3f}")
# candidate fix: of K independent base draws take the one whose upper block (u, v, T; 11-14, 14-18 km means, standardised) is nearest the row's own data
gu,gv = [np.nan_to_num(np.array(mm("obs")[idx][:,j],"f8")) for j in (0,1)]; eu,ev = [np.nan_to_num(np.array(mm("era")[idx][:,j],"f8")) for j in (0,1)]
B = [(Z>=11)&(Z<14),(Z>=14)&(Z<=18)]; sd = lambda q: an(q)[use].std()
def bl(tt,uu,vv,vs): return np.stack([q[:,b].mean(1)/sd(q[:,b].mean(1)[:,None]) for v,q in (("T",tt),("u",uu),("v",vv)) if v in vs for b in B],1)
big = n[k] >= 12
for vs in ("T","Tuv"):
    for K in (4,16):
        ref = bl(t17,eu,ev,vs); src = bl(e0,eu,ev,vs); best = np.full(len(k),np.inf); pick = np.zeros(len(k),int); own = 0
        for _ in range(K):
            p = within(k); own = np.maximum(own,(p==np.arange(len(k))).mean()); q = ((src[p]-ref)**2).sum(1); q[p==np.arange(len(k))] = np.inf; m = q<best; best[m]=q[m]; pick[m]=p[m]
        a = e0[pick]; sp = t17.copy(); sp[:,sm:] = a[:,sm:]+tw[sm:]*(t17[:,sm-1:sm]-a[:,sm-1:sm]); y = an(sp)[big]; s = y/y.std(0).clip(1e-9); f = [s[:,b].mean(1) for b in (lo,mi,hi)]; cc = np.corrcoef(f)
        r = an(e0)[big]
        print(f"coupled splice, match {vs:3} K={K:2} Tlo-Thi {cc[0,2]:+.2f} Tmid-Thi {cc[1,2]:+.2f} | column-mean var {y[:,c].mean(1).var():.3f} (sonde same rows {an(np.nan_to_num(o))[big][:,c].mean(1).var():.3f}) | sd 12.5-17 {y[:,hi].std():.2f} (base {r[:,hi].std():.2f}), q10 {np.quantile(y[:,hi],.1):.2f} (base {np.quantile(r[:,hi],.1):.2f})  same-day draws {own:.3f}", flush=True)
print("-- splice variants, all rows")
def show(nm,y):
    y = an(y)[use]; s = y/y.std(0).clip(1e-9); cc = np.corrcoef([s[:,b].mean(1) for b in (lo,mi,hi)]); print(f"{nm:44} Tlo-Thi {cc[0,2]:+.2f} Tmid-Thi {cc[1,2]:+.2f} column-mean var {y[:,c].mean(1).var():.2f} sd 11-14 {y[:,B[0]].std():.2f} 14-18 {y[:,B[1]].std():.2f}",flush=True)
a = e0[within(k)]; v = t17.copy(); v[:,sm:] = a[:,sm:]; show("independent draw, no taper",v); v2 = v.copy(); v2[:,sm:] += tw[sm:]*(t17[:,sm-1:sm]-a[:,sm-1:sm]); show("independent draw + 4.5 km taper (recipe)",v2)
v3 = v2.copy(); f = np.clip(1-(H-H[sm])/3000,0,1); v3[:,sm:] = t17[:,sm:]+f[sm:]*(v2[:,sm:]-t17[:,sm:]); show("taper + 3 km fade to data (GX22k)",v3)
mk = lambda x: np.stack([np.bincount(k,x[:,j])/n for j in range(44)],1)[k]
sdl = lambda x: np.sqrt((an(x)[use]**2).mean(0)); mp = t17.copy(); q = mk(e0)+(t17-mk(t17))*(sdl(e0)/sdl(t17))[None]; mp[:,sm:] = q[:,sm:]; show("data levels mapped to base mean and sd",mp); show("base itself",e0)
