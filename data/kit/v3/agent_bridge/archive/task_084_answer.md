# Answer to task_084

answered 2026-12-26 16:11; check it before use

## 1. Answer
**MISS on three of seven lines (joint share, share above 10 m/s, thin classes). `depart-state-turn` (dr.45) closes: no patch, no config, no rows, no tuning.**
The tie itself comes back and is not only the shift and turn (lift 1.20 -> 1.51, balloons 1.65; shuffled labels 1.30). But the target gets 27 % too many calm inversions and holds a quarter of the balloons' strong wind.
Side finding: **today's target also lacks strong 10 m wind over land** (.28 of balloons in 1991-94, .42 in 2019-21). Other rows will meet this.

## 2. Evidence
### The sets, and one correction to the packet's wording
- 1991-94 never entered answer 083 (its data hold 2009-21 only). Holdout stations: 0 rows in either set.
- **"Unused half of the places" is not strictly true.** 083 used both halves: one as donors 2009-18, the other as judge 2019-21. I took the half that was never *judged*. Donors come from the other half, 2009-18; no place is in both sets.
- Places that never entered 083 in any year: only 2 (128 rows), too few to say anything.
- Decisive set: 7,103 land rows, 205 places. Donors: 63,678. The rule was in the script before the first run. First I repeated 083 on its own set: lift 1.13 / 1.46 / 1.50, joint .041 / .071 / .075, as published.

### Rule A
Ranges by place, 1000 draws. Ratios are to balloons.

| Line | Asked | Land, 1991-94 | |
|---|---|---|---|
| 1 Lift, arm / balloon | >= .85 | .917 [.837, 1.012] (today .729) | pass |
| 2 Lift, arm - today | range above 0 | [+.248, +.375] | pass |
| 3 Joint share | .80-1.20 | **1.273 [1.080, 1.544]** (today .750) | **miss** |
| 4 Share above 10 m/s | .80-1.20 | **.250 [.186, .333]** (today .277; factor 1: .457) | **miss** |
| 5 sd of u, v at 1, 3, 6, 10 km against today | within 2 % | worst -1.1 % | pass |
| 6 Shuffled labels must not bring the lift | < .85, arm - control above 0 | .791 [.716, .881]; [+.170, +.248] | pass |
| 7 Rows asking a class with < 20 donors | <= 5 % | **5.6 %** (all fall back to cell x speed class) | **miss** |

- For line 6 I fixed "must not bring the lift" as: the control stays below line 1's bar and clearly below the arm. The control does bring about a third of the gain (1.20 -> 1.30), from the shift and the turn.
- Shown only: with the sea points added (10,404 rows) the same three lines miss (1.300, .643, 5.6 %).
- On 083's own set (2019-21, all points) the new lines miss too: control .854, thin rows 7.6 %. So the added lines would have stopped it there as well.

### Why lines 3 and 4 miss
**Line 3 is at least partly the years.** Same places, seasons and 6-hour slots, land, 375 places, later years weighted to the 1991-94 mix:

| | Calm, balloon | Calm, ERA5 | Joint, balloon | Lift, balloon |
|---|---|---|---|---|
| 1991-94 | .234 | .263 | .072 | 1.54 |
| 2009-18 | .343 | .284 | .108 | 1.60 |
| 2019-21 | .371 | .288 | .113 | 1.54 |

ERA5 hardly moves and balloons report many more calms later. A change in reporting or instruments is likely, but I did not prove it. Donors from 2009-18 carry the later calm share into 1991-94. On land in 2019-21 the arm's joint ratio is .995 [.897, 1.102].
This does not reopen the idea: line 4 misses on land in both periods, and line 7 misses everywhere places are split.
**Warning for other rows:** 1991-94 is not a neutral judge for calm share when donors are from later years. The lift is stable (1.54-1.60) and safer.

**Line 4 is not the years.**

| Share above 10 m/s, land | Balloon | ERA5 | Today's target | Arm | Arm, factor 1 |
|---|---|---|---|---|---|
| 1991-94 | .0239 | .0053 | .0066 | .0060 | .0109 |
| 2019-21, 083's judge places | .0139 | .0041 | .0059 | .0068 | .0121 |
| Windy fifth, 1991-94 | .0712 | .0155 | .0175 | .0155 | .0234 |
| Windy fifth, 2019-21 | .0571 | .0094 | .0142 | .0154 | .0249 |

- 083 showed .98 for today's target because it pooled land with sea and coast points, where ERA5 has far more strong wind. The two errors cancelled. **That line in answer 083 was misleading, and it was mine.**
- Factor .75 costs strong wind, as you feared. Factor 1 is better but still misses in 1991-94 (.457). It passes 2019-21 land (.872), which is not the decisive set.
- ERA5 against balloons at 10 m, land 2009-18: median 1.06, 90 % point .90, 98 % point .82. It is not a few stations: 1,810 rows above 10 m/s from 292 places, the top ten hold 23 %.

### By group (lift; not decisive)

| 1991-94 land | n | Balloon | Today | Arm | Control |
|---|---|---|---|---|---|
| Night | 3,349 | 1.41 | 1.09 | 1.30 | 1.17 |
| Day | 3,754 | 2.05 | 1.26 | 1.82 | 1.44 |
| Coast < 50 km | 2,702 | 1.69 | 1.11 | 1.54 | 1.27 |
| Inland | 4,401 | 1.69 | 1.21 | 1.47 | 1.29 |
| 60-30 S | 328 | 1.30 | 1.01 | 1.22 | 1.11 |
| 0-30 N | 1,071 | 1.52 | 1.09 | 1.32 | 1.24 |
| 30-60 N | 5,016 | 1.77 | 1.27 | 1.61 | 1.38 |
| 60-90 N | 671 | 1.59 | 1.14 | 1.38 | 1.21 |

- 30 S-0 and 90-60 S have too few land rows here (300 or less).
- Windy places alone: calm share of the arm .223, balloons .082, today .130. The arm makes windy pads far too calm.
- v-T correlation 0-1 km: balloon .196, today .180, arm .178. No change.
- Low Ri 1-3 km, per 1000 layers: balloon 26.1, today 89.9, arm 89.2. No change. That excess is not touched by this idea.

## 3. What could make it wrong
- 1991-94 differs from later balloons near the ground (table above), so line 3 alone would be a weak reason to close. Lines 4 and 7 carry the decision.
- Line 7 depends on the donor count. With all places as donors the 2 unused places gave 3.9 %, so a full bank might pass it. I cannot test that fairly without judging on donor places.
- The target is rebuilt from the files at 17 levels, not taken from `train.py`. It uses today's plain departure, **not** the donor swap (`dr25_swap`), which I did not test.
- Complete rows only: 196,925 of 435,397.
- Nothing was trained. What a net would do with this target is unknown.

## 4. What else could restore the tie, and the next experiment
**Teach it where the target is already right: the balloon fine-tune (arm I).** Its targets are real balloons, with the full tie. It still has a lift of 1.18, because its loss scores each quantity alone. In answer 083 that loss was blind to the tie (+.12 % [-.20, +.44]) and a pair score saw it (+.97 % [+.62, +1.33]; noise check +.04 %). Ledger 0x9e's reason for holding a tie loss (the base target lacks the tie) does not apply there: no departure is drawn. It needs no donor classes, no turning and no ground factor, so lines 4 and 7 cannot arise.

Pass rule, written now. One seed, same base net, rows and length as arm I; the only change is the pair score on (10 m speed, T300-T10), sum and difference, each scaled by its spread:
1. Lift, raw, 2019-21: at least 1.45 and above arm I of the same seed with a range clear of 0 (arm I 1.18, balloons 2.25 on those cases).
2. Joint share ratio at least .30 (now .25), paired gain clear of 0.
3. Calm share in the 719 cases outside the seven stations not above balloons by more than 10 %.
4. Share above 10 m/s, **land and sea apart**, not lower than arm I by more than 5 %.
5. No Rule S cell more than 1 % worse with a clear range. Any miss closes it.

Before a GPU hour: check on a few batches that the weighted pair term gives 5-20 % of the gradient of the main loss, and fix the weight from that, not from scores.
What it cannot fix: 32 % of the joint miss is too few inversions. I expect a better lift, not a full joint share.

**Separate lead: strong 10 m wind over land in the target.** Not a proposal yet. First question for the CPU: does the donor-swap target (`dr25_swap`, already trained) hold it? If yes, that row already mends it. Whatever the answer, print share above 10 m/s for land and sea apart in future target checks.

## Code
Data: `balloon_pairs.npz`, years 1991-94 and 2009-21, locked places out, complete rows, 10-3000 m plus 6, 10 and 15 km, with `lsm` and `coast_km` from `tempest.geo.statics`. Last argument 985 = highest place number, for the same split as 083.

```python
"""Rule A of 0xe5, fixed before the first run on 1991-94. Decisive set: land places (lsm >= .5) of the half that 083 used for donors
only (never judged there), 1991-94; donors 2009-18 from the other half (30 deg S-N: from 2010), as in 083. M = 8 members, 70 % of rows take a departure.
Arm = shift by the row + donor turned + class (speed x T300-T10), ground factor .75; classes, ridge 200, fade: as in 083 shift.py.
1 lift arm / balloon >= .85      2 lift arm - today: 95 % range by place above 0      3 joint share arm / balloon .80-1.20
4 share > 10 m/s arm / balloon .80-1.20      5 sd of u, v at 1, 3, 6, 10 km within 2 % of today's
6 control (class labels shuffled inside zone x month, same sizes; shift and turn kept): lift / balloon < .85 AND arm - control range above 0
7 at most 5 % of rows ask for a class with < 20 donors; those rows fall back to cell x speed class, then to the cell
Shown only: windy places (top fifth by balloon mean speed), factor .75 and 1; the places that never entered 083 (any year)."""
import sys, numpy as np
z=np.load(sys.argv[1]); mode=sys.argv[2]; o,e,t,pt,lat,lon,H,lsm,coast=[z[k] for k in ("o","e","t","pt","lat","lon","H","lsm","coast")]; H=H.astype(float)
yr=t.astype("datetime64[Y]").astype(int)+1970; mon=t.astype("datetime64[M]").astype(int)%12; R=np.radians
doy=(t-t.astype("datetime64[Y]")).astype("timedelta64[h]").astype(float)/24; dec=-23.44*np.cos(2*np.pi*(doy+10)/365)
el=np.degrees(np.arcsin(np.sin(R(lat))*np.sin(R(dec))+np.cos(R(lat))*np.cos(R(dec))*np.cos(R(15*(t.astype(int)%24-12)+lon)))); al=np.abs(lat)
half=(np.random.default_rng(7).random(int(sys.argv[3])+1)<.5); L=lambda h:int(np.flatnonzero(H==h)[0])
don=(yr>=2009)&(yr<=2018)&((al>=30)|(yr>=2010)); land=lsm>=.5; used=np.unique(pt[yr>=2009])
if mode=="check": D=np.flatnonzero(don&half[pt]); J=np.flatnonzero((yr>=2019)&~half[pt])
elif mode=="A": D=np.flatnonzero(don&~half[pt]); J=np.flatnonzero((yr<=1994)&half[pt]&land)
elif mode=="Aall": D=np.flatnonzero(don&~half[pt]); J=np.flatnonzero((yr<=1994)&half[pt])
elif mode=="new": D=np.flatnonzero(don); J=np.flatnonzero((yr<=1994)&~np.isin(pt,used))
print("MODE",mode,"donors",len(D),"judge",len(J),"places",len(np.unique(pt[J])),"shared places",len(np.intersect1d(pt[D],pt[J])),"years",np.unique(yr[J]),np.unique(yr[D])[[0,-1]])
zone=np.clip((lat+90)//30,0,5).astype(int); cell=zone*12+mon; d0=(o[D].astype(float)-e[D])
def gm(x,k): n=np.bincount(k); return np.stack([np.bincount(k,x[:,i]) for i in range(x.shape[1])],1)[k]/n[k][:,None]
d0[:,2]+=gm(d0[:,2],zone[D])-gm(d0[:,2],pt[D])
E_,O=e[J].astype(float),o[J].astype(float)
f=lambda a:np.stack([a[:,v,L(h)] for h in (10,100,300,1000) for v in (0,1)]+[a[:,2,L(300)]-a[:,2,0],a[:,2,L(1000)]-a[:,2,0]],1)
xD,xJ=f(e[D].astype(float)),f(E_); fade=np.clip((3000-H)/2000,0,1); sD=np.zeros_like(d0); sJ=np.zeros_like(E_)
for c in np.unique(cell[D]):
    a=cell[D]==c; b=cell[J]==c; m=xD[a].mean(0); q=xD[a]-m; y=d0[a].reshape(a.sum(),-1)
    B=np.linalg.solve(q.T@q+200*np.diag(q.var(0)),q.T@(y-y.mean(0))); sD[a]=(q@B).reshape(-1,3,len(H))*fade; sJ[b]=((xJ[b]-m)@B).reshape(-1,3,len(H))*fade
def shaped(d,g0):
    q=d.copy(); q[:,:2]*=np.clip(g0+(1-g0)*(H/1000),0,1); a=np.clip((H-1000)/2000,0,1)*.3
    for v in range(3):
        c=gm(q[:,v],cell[D]); s=1+a if v<2 else np.where(al[D][:,None]>=30,1.4,1+.4*np.clip((H-4000)/2000,0,1)); q[:,v]=c+s*(q[:,v]-c)
    return q
th=np.arctan2(e[:,1,0],e[:,0,0]).astype(float); sp=np.searchsorted([1.5,3,5],np.hypot(e[:,0,0],e[:,1,0])); st=np.searchsorted([-1.5,0,2],e[:,2,L(300)]-e[:,2,0])
def pool(kD,kJ):
    s=np.argsort(kD,kind="stable"); ks=kD[s]; a=np.searchsorted(ks,kJ); return s,a,np.searchsorted(ks,kJ,"right")-a
def draws(kDs,kJs,seed=1,M=8):   # keys fine -> coarse; first with >= 20 donors
    T=[pool(a,b) for a,b in zip(kDs,kJs)]; rng=np.random.default_rng(seed); lev=np.full(len(J),len(T)-1)
    for i in range(len(T)-2,-1,-1): lev[T[i][2]>=20]=i
    thin=(T[0][2]<20).mean(); out=[]
    for _ in range(M):
        r=rng.random(len(J)); j=np.stack([s[np.minimum(a+(r*n).astype(int),len(s)-1)] for s,a,n in T])[lev,np.arange(len(J))]; out.append((j,rng.random(len(J))<.7))
    return out,thin,np.bincount(lev,minlength=len(T))/len(J),np.quantile(T[0][2],[.01,.05,.5])
def make(q,dr,tr,sh):
    X=np.empty((len(dr),)+E_.shape,np.float32)
    for m,(j,on) in enumerate(dr):
        r=q[j]
        if tr:
            a=th[J]-th[D][j]; c,s=np.cos(a)[:,None],np.sin(a)[:,None]; r=r.copy(); r[:,0],r[:,1]=c*q[j][:,0]-s*q[j][:,1],s*q[j][:,0]+c*q[j][:,1]
        X[m]=E_+(r+(sJ if sh else 0))*on[:,None,None]
    return X
u,pi=np.unique(pt[J],return_inverse=True); n=np.bincount(pi).astype(float); W=np.random.default_rng(3).multinomial(len(u),np.ones(len(u))/len(u),1000); one=np.ones((1,len(u)))
ws=np.bincount(pi,np.hypot(O[:,0,0],O[:,1,0]))/n; windy=(ws>=np.quantile(ws,.8))[pi]; night=el[J]<0; dz=np.diff(H); mid=(H[1:]+H[:-1])/2; lay=(mid>1000)&(mid<3000); lo=H<=1000; sg=np.sign(lat[J])
S={}
def stats(name,X):
    w=np.hypot(X[:,:,0,0],X[:,:,1,0]); c=w<2; i=X[:,:,2,L(300)]-X[:,:,2,0]>2
    S[name]={k:v.mean(0).astype(float) for k,v in dict(c=c,i=i,j=c&i,w=w>10).items()}
    dT=np.diff(X[:,:,2],axis=-1)/dz; N=9.80665/((X[:,:,2,1:]+X[:,:,2,:-1])/2)*(dT+9.80665/1004.7); s2=(np.diff(X[:,:,0],axis=-1)**2+np.diff(X[:,:,1],axis=-1)**2)/dz**2; S[name]["ri"]=((N<.25*s2)|(N<=0))[...,lay].mean((0,2)).astype(float)
    S[name]["sd"]=np.array([[X[:,:,v,L(h)].std() for h in (1000,3000,6000,10000)] for v in (0,1)])
    vv,TT=X[:,:,1][...,lo].mean(-1)*sg,X[:,:,2][...,lo].mean(-1)
    an=lambda x:(x-(np.bincount(cell[J],x.mean(0),72)/np.maximum(np.bincount(cell[J],minlength=72),1))[cell[J]]).ravel()
    S[name]["vT"]=np.corrcoef(an(vv),an(TT))[0,1]
    dd=X-X.mean(0) if len(X)>1 else None
def ag(name,k,Wt,m=None):
    x=S[name][k]; x=x if m is None else x*m; return <email>(pi,x,len(u))
def share(name,k,m=None,Wt=one): return ag(name,k,Wt,m)/(<email>(pi,np.ones(len(pi)) if m is None else m.astype(float),len(u)))
def lift(name,m=None,Wt=one): return share(name,"j",m,Wt)/share(name,"c",m,Wt)/share(name,"i",m,Wt)
rg=lambda x:f"[{np.nanquantile(x,.025):.3f}, {np.nanquantile(x,.975):.3f}]"
k1,k2,k3=cell*16+sp*4+st,cell*4+sp,cell; dres=d0-sD
stats("balloon",O[None].astype(np.float32)); stats("ERA5",E_[None].astype(np.float32))
stats("today",make(shaped(d0,.5),draws([cell[D]],[cell[J]])[0],0,0))
dr,thin,lev,qn=draws([k1[D],k2[D],k3[D]],[k1[J],k2[J],k3[J]]); q75=shaped(dres,.75); stats("arm",make(q75,dr,1,1)); stats("arm g1",make(shaped(dres,1.),dr,1,1))
g=np.random.default_rng(11); lab=(sp*4+st)[D].copy(); o_=np.lexsort((g.random(len(D)),cell[D])); s_=np.argsort(cell[D],kind="stable"); lab[s_]=(sp*4+st)[D][o_]
assert (np.bincount(cell[D]*16+lab)==np.bincount(k1[D])).all()
stats("control",make(q75,draws([cell[D]*16+lab,cell[D]*4+lab//4,cell[D]],[k1[J],k2[J],k3[J]])[0],1,1))
print(f"thin rows {thin:.4f}; share by level class / speed / cell {lev.round(4)}; donors in the asked class 1, 5, 50 %: {qn}")
A=[("all",None),("night",night),("day",~night),("coast<50km",np.abs(coast[J])<50),("inland",np.abs(coast[J])>=50)]+[(f"zone{(k*30-90)}",zone[J]==k) for k in range(6) if (zone[J]==k).sum()>300]+[("windy",windy)]
for nm,m in A:
    print(f"-- {nm} n={len(J) if m is None else int(m.sum())}")
    for s in ("balloon","ERA5","today","arm","arm g1","control"):
        print(f"   {s:8s} calm {share(s,'c',m)[0]:.3f} inv {share(s,'i',m)[0]:.3f} joint {share(s,'j',m)[0]:.4f} lift {lift(s,m)[0]:.2f} {rg(lift(s,m,W))} >10 {share(s,'w',m)[0]:.4f} lowRi1-3 {1000*share(s,'ri',m)[0]:.1f}"+(f" vT {S[s]['vT']:.3f}" if m is None else ""))
b="balloon"; r=lambda s,k,Wt=one:share(s,k,None,Wt)/share(b,k,None,Wt); LA,LC,LT,LB=[lift(s,None,W) for s in ("arm","control","today",b)]
sd=S["arm"]["sd"]/S["today"]["sd"]; l=lambda s:(lift(s)/lift(b))[0]
P=[("1 lift ratio",l("arm")>=.85,f"{l('arm'):.3f} {rg(LA/LB)} (today {l('today'):.3f}, ERA5 {l('ERA5'):.3f})"),("2 arm-today",np.quantile(LA-LT,.025)>0,rg(LA-LT)),
 ("3 joint",.8<=r("arm","j")[0]<=1.2,f"{r('arm','j')[0]:.3f} {rg(r('arm','j',W))} (today {r('today','j')[0]:.3f})"),("4 >10",.8<=r("arm","w")[0]<=1.2,f"{r('arm','w')[0]:.3f} {rg(r('arm','w',W))} (today {r('today','w')[0]:.3f}, g1 {r('arm g1','w')[0]:.3f})"),
 ("5 sd",np.abs(sd-1).max()<=.02,str(sd.round(4).tolist())),("6 control",l("control")<.85 and np.quantile(LA-LC,.025)>0,f"{l('control'):.3f} {rg(LC/LB)}, arm-control {rg(LA-LC)}"),("7 thin",thin<=.05,f"{thin:.4f}")]
for a,ok,x in P: print("PASS" if ok else "MISS",a,x)

```
