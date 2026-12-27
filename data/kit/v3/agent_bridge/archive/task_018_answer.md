# Answer to task_018

answered 2026-12-25 06:41; check it before use

# Answer to task_018 (iss.51)

## 1. Answer
Two causes. **Tropics, 15-18 km: the target makes the tail**; about half from the factor 1.3 on u, v, half from adding a random day that ignores the row's own ERA5 wind. Tying the departure to the row (dr.14) with factor 1 removes it in the target count (+.108 -> -.004 m/s).
**Poleward of 60 deg: the net makes it, not the target**, and part of it is the reference: balloons that reach 18 km are the calm ones. I found no loss term, step count, width or noise shape that causes it, so I propose no fix there.

## 2. Evidence
Excess = mean of max(speed - q90, 0), m/s, 12-15 | 15-18 km. "vs balloons" is the difference on the same rows, station bootstrap. q90 = .9 quantile of balloon speed 2019-21 per station and level (as `tempest/scoring/tail_thresholds.py`, but stations with 60 or more balloons complete to 18 km: 452 stations, 44,402 rows; not the 1,538 scored cases). No locked stations.

**Q1, source count, 2019-21**

| | <30 | 30-60 | >60 |
|---|---|---|---|
| balloons | .497, .401 | .623, .550 | .555, .676 |
| ERA5 alone | .349, .262 | .500, .461 | .531, .652 |
| target as trained (70 % of rows, x1.3), vs balloons | +.018, **+.165** [.139, .195] | +.010, +.036 | +.054, +.038 |
| same, factor 1 | -.050, +.084 | -.040, -.001 | +.020, +.018 |
| `mr16_base` draws, vs balloons | +.101, **+.210** | +.057, +.088 | **+.283, +.296** |

- Bank departure alone (factor 1, other sample of 4,000 rows per belt) is almost never above q90: excess .011, .083 / .001, .005 / .011, .011. It matters only added to ERA5.
- Fit years 2010-18 (own q90) repeat it: tropics 15-18 target +.186, base +.281; >60 target +.035, +.015, base +.237, +.292.
- Base net on its own grid rows (<= 2018, winter, q90 of the target in 8 x 40 deg cells): tropics net = target (.62, .55 against .60, .53); >60 N net .69, .64 against .52, .53; >60 S .63, .61 against .47, .52. So the polar excess exists without any balloon.

**Q2, tropics: which part of the target**
- Factor: .165 -> .084 at 15-18 km. Departure sd at 15-18 km: real 4.78, bank x1.3 5.44, x1 4.61. The factor makes it too wide.
- Zone cell too wide: no. Random day from the same station and month (every row, factor 1) gives +.180, zone cell +.183.
- Independence: yes. Correlation of ERA5 wind with the real departure is -.12 at 15-18 km; the bank has 0 by construction.
- Test of the cure in the target (own-level u, v regression per 10 deg band x month, fit 2005-18, factor 1, 70 % of rows), vs balloons, 15-18 km: random day +.108 [.080, .135], **tied -.004 [-.027, .018]**. At 12-15 km -.050 and -.014. 30-60: -.006 -> -.053 (slightly short). >60: +.012 -> -.011. Variance explained is small: 7.4 % tropics 15-18, 1-3 % elsewhere.

**Q2, poleward of 60: what in the net**
- Not the cause, tested on trained pairs (excess over target .18-.25 in all): 8k, 12k, 16k steps; width 512, 768; layer loss (lx6_lw3 slightly less, .15-.18); base seed.
- Not the Student-t noise: near-normal noise at draw time leaves +.300, +.329 of +.321, +.340. Not a spread between the four members. Not year, ONI or QBO inputs: shuffled, no change.
- Shape: net sd too large in winter (1.05-1.09 of the target in fit years). Correcting sd removes about 60 % of the excess, mean and sd about 80 %. This describes the error, it does not name its cause.
- **Survivor effect.** >60, 2007-18: 57.7 % of launches have wind all the way to 18 km (winter 49.2 %). ERA5 excess on those launches .52, .59; on the others 1.12, 2.00. The lost ones are the windy ones.
- Counted level by level as the scorer does, weighted back to all launches (logistic on ERA5 speed, T, season, station rate), `mr16_base` minus balloons at >60: complete balloons +.28, +.30; all that reach the level +.19, +.14; all launches **+.17, +.10**. So the reference explains part, clearly at 15-18 km, little at 12-15 km.

**The line that arm J missed, on more cases** (threshold score 12-18 km, % against `mr16_s100`, 6,000 launches per belt, all pair stations)

| | <30 | 30-60 | >60 |
|---|---|---|---|
| arm I s100 | +.97 [-.62, 2.60] | -.67 [-2.38, 1.13] | -.76 [-2.88, 1.35] |
| arm I s200 | +1.09 [-.66, 2.69] | -.05 [-1.64, 1.60] | +.02 [-2.10, 2.03] |
| arm J s100 | **+1.94 [.45, 3.38]** | +.67 [-1.03, 2.50] | -.86 [-3.80, 1.73] |
| `mr16_s200` (seed only) | +.20 [-.88, 1.32] | +.14 [-1.12, 1.55] | -1.79 [-3.38, -.20] |

The polar cost of +2.6 to +2.9 % in iss.51 does not repeat on more stations; a seed alone moves that belt by 1.8 %. At the scored stations only, >60: arm J +1.99 [-1.86, 6.62], weighted back -.98 [-7.44, 5.45]: undecided. What does repeat for arm J is a tropical cost, where the target is wrong. This does not change arm J's verdict under its written rule.

## 3. What could make it wrong
- The step from target to net is not tested for dr.14. The net adds +.045 of its own in the tropics at 15-18 km, so expect about +.05 left, not 0.
- My regression (own level, 10 deg band x month, 3 coefficients) is not the one of `fit_depart_cond.py` (20 profile patterns, 30 deg zones). Its strength in the source count is unmeasured.
- About 2 of 3 belts gain nothing from dr.14 and 30-60 loses a little. task_007: CRPS gain about 0.
- Weighting back assumes loss depends only on the listed predictors, and q90 itself was not weighted. Weights capped at 10.
- Intervals are over stations, one training seed per arm except arm I. Several belts, layers and nets were read, so one interval just off 0 is weak evidence.
- Discarded runs, for the record: my first grid-row count used a wrong scale and let in training-file rows of 2019-23 (base net against its own training file, no balloon, no score). Redone with <= 2018; only that is quoted. A first station x season count had cells of 8 rows, also discarded. A first threshold run printed excess as 0 (q90 subtracted twice); scores were not affected and reproduced exactly in the rerun.
- Not checked: polar vortex position by itself; the 1,538 scored cases (only 40 match rows of the pair file); T; 2022-23.

## 4. Next experiment
**dr.14 for u, v above 12 km only, one base net.** It changes what is learned, no clip, no shrink, no step after the net.
1. Table and residual bank from `fit_depart_cond.py`, with: `--bank data/train/depart_bank_le2018.npz`, `YMAX` 2018 (now 2021, line of `NH, YMAX, CAP`), `W` set to 0 for T and for u, v below 11 km, linear ramp to full at 13 km. Set it inside `solve`, so table and residual bank stay consistent (the bank hash is checked by `load_depart_cond`). `train.py` needs no change.
2. Base config = `mr16_base` + the two files + `depart_scale_zmax = {u = 10000.0, v = 10000.0}` (per-variable dict exists, `train.py:147`; it fades to 1 over the 2 km above). T keeps its factor and height: put T's present cap in the dict too if it has one.
3. **Before training (CPU, minutes): source count with the real files.** Go on only if the target at <30, 15-18 km is within +-.05 of balloons and no belt or layer is below -.08. If not, drop it.

**Rule for the base net, written now** (2019-21, raw, seed 0 against `mr16_base`, all pair stations, script below):
- Excess at <30, 15-18 km falls by at least .08 (target count predicts about .16).
- Excess at 30-60 and >60 not below balloons by more than .05, in both layers.
- Threshold score 12-18 km, all belts: upper end of the interval below +1 %; <30: point value below 0.
- CRPS u, v 12-18 km not worse than +.5 %; below 11 km no line worse than +1 %.
All four: run seed 100 with the same rule, then one fine-tune by the arm J recipe under arm J's own rule. Any miss: stop.

**Drop it if** step 3 fails, or if the base target is corrected and the net's tropical excess falls by less than half of what the target's did (then the net, not the target, sets the tail).

**A read to add, not a new rule:** print the threshold line once more weighted back to all launches, and per belt, next to the registered one. Polar wind above 15 km is judged on the calmer launches; a net that is right for the atmosphere is charged for it there.

Risk to weigh: this costs one base net for one belt and three km. If the GPU is short, it can wait behind the 64-noise base run; step 3 alone is nearly free.

## 5. Script text
Run as `python - ARGS < script` from the repo root, no GPU, 4 threads; the later ones take the path of `w1.py` as argument 2. All read only.
Args: w1 `6000`; w9 `4000 w1.py`; w8 `6000 w1.py net,net,...` (a further argument = scored stations only).

### w1.py
```python
# iss.51 source count: wind speed above each station's q90, 12-15 and 15-18 km. No writes.
import sys,time,numpy as np,torch
sys.path[:0]=['.']; torch.set_num_threads(4); t0=time.time()
from tempest.generator import train as TR
from tempest.generator.sample import Sampler
from tempest.geo.holdout import locked_mask
NH=44; W=132; H=np.asarray(TR.HEIGHTS,float); N=int(sys.argv[1]); M=8; R=8; rng=np.random.default_rng(3); torch.manual_seed(3)
BB={'12-15':(H>=12000)&(H<15000),'15-18':(H>=15000)}; hi=H>=12000
p=TR._load_one('data/train/balloon_pairs.npz'); t=np.asarray(p['time']); y=t.astype('M8[Y]').astype(int)+1970; pt=np.asarray(p['point'])
F=TR.load_npz('data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle2018.npz'); names=[str(x) for x in F['cond_names']]; FC=F['cond']
ft=np.asarray(F['row_time']).astype('M8[h]').astype(np.int64); fp=np.asarray(F['row_point']).astype(np.int64); la=np.asarray(FC[:,names.index('lat')]); lo=np.asarray(FC[:,names.index('lon')])
key=lambda a,b:a.astype(np.int64)*10_000_000+b
kf=key(fp,ft); o=np.argsort(kf); kp=key(pt,t.astype('M8[h]').astype(np.int64)); s=np.searchsorted(kf[o],kp).clip(0,len(o)-1); fr=o[s]; hit=kf[fr]==kp
print('pairs',len(t),'found in fine-tune file',hit.sum())
lat=np.where(hit,la[fr],np.nan); lon=np.where(hit,lo[fr],np.nan); mon=t.astype('M8[M]').astype(int)%12+1; doy=(t.astype('M8[D]')-t.astype('M8[Y]')).astype(int)+1.
new=np.flatnonzero(hit&(y>=2019)&(y<=2021)); new=new[~locked_mask(lat[new],lon[new])]
E=np.asarray(p['era'][new][:,:2]).astype(np.float32); O=np.asarray(p['obs'][new][:,:2]).astype(np.float32); g=np.isfinite(E).all((1,2))&(np.isfinite(O[:,:,hi]).mean((1,2))==1); new,E,O=new[g],E[g],O[g]
print('2019-21 rows complete above 12 km',len(new),'stations',len(np.unique(pt[new])))
sp=lambda x:np.hypot(x[...,0,:],x[...,1,:])[...,hi]
SO=sp(O); st=pt[new]; Q=np.full(SO.shape,np.nan)
for k in np.unique(st):
    q=st==k
    if q.sum()>=60: Q[q]=np.quantile(SO[q],.9,0)
ok=np.isfinite(Q).all(1); new,E,O,SO,Q,st=[a[ok] for a in (new,E,O,SO,Q,st)]; al=np.abs(lat[new]); print('stations with 60 or more',len(np.unique(st)),len(new))
CK=torch.load('models/rebuild/mr16_base.pt',map_location='cpu',weights_only=True); k0=CK['members'][0]; cfg=k0['cfg']; ts=k0['norm']['ts'].numpy().astype(float); S=Sampler(CK,device='cpu'); ci=[names.index(c) for c in k0['cond_names']]
def tab(vs,anom=True): return TR.depart_tables(cfg['depart_bank'],['u','v','T'],ts,lat[new],doy[new],179,vs,None,False,cfg['depart_var_zmin'],anom,cfg['depart_scale_zmax'] if vs else 0.,{},cfg['depart_scale_zmin'] if vs else None,{},{},{},[],[],0.,{})
T={'as trained':tab(cfg['depart_var_scale']),'factor 1':tab(None)}
def bankdraw(d,j,r): kk=d['key'][j]; e=d['bank'][d['start'][kk][:,None]+(r.random((len(j),R))*d['cnt'][kk][:,None]).astype(int),:88].astype(float)*ts[:88]; return e.reshape(len(j),R,2,NH).cumsum(-1)
# own-station random day: departures of the same station and calendar month through 2018
old=np.flatnonzero(hit&(y>=2005)&(y<=2018)); ko=pt[old].astype(np.int64)*12+mon[old]-1; oo=np.argsort(ko,kind='stable'); ko=ko[oo]; old=old[oo]
def owndraw(j,r):
    k=st[j].astype(np.int64)*12+mon[new[j]]-1; a=np.searchsorted(ko,k); c=np.searchsorted(ko,k,side='right')-a; i=a[:,None]+(r.random((len(j),R))*np.maximum(c,1)[:,None]).astype(int); ro=old[i.clip(0,len(old)-1)]
    u,inv=np.unique(ro,return_inverse=True); d=np.asarray(p['obs'][u][:,:2]).astype(float)-p['era'][u][:,:2]; d=d[inv.reshape(ro.shape)]; d[c<8]=np.nan; return d
def meas(s,q):      # s (case, member, level) -> case x (share, excess) x band
    x=s-q[:,None]; hh=H[hi]; o=[]
    for b in BB.values(): z=b[hi]; a=x[...,z]; f=np.isfinite(a).all(-1); n=np.maximum(f.sum(1),1)[:,None]; o.append(np.stack([np.where(f[...,None],a>0,0).sum((1,2))/(n[:,0]*z.sum()),np.where(f[...,None],np.maximum(a,0),0).sum((1,2))/(n[:,0]*z.sum())],1))
    o=np.stack(o,-1); o[~np.isfinite(s).all(-1).any(1)]=np.nan; return o
def show(tag,m,b,ref):
    d=m-ref; f=np.isfinite(d).all((1,2)); u,inv=np.unique(b[f],return_inverse=True); q=[]
    for i in range(301):
        w=np.ones(f.sum()) if i==0 else np.random.default_rng(i).multinomial(len(u),np.ones(len(u))/len(u))[inv]; q.append(np.einsum('i,ijk->jk',w,d[f])/w.sum())
    q=np.array(q); l,h=np.quantile(q[1:],[.025,.975],0); a=m[f].mean(0); print('  %-38s'%tag,' | '.join('%s share .%03d excess %.3f, against balloons %+.3f [%+.3f, %+.3f]'%(n,round(a[0,i]*1000),a[1,i],q[0,1,i],l[1,i],h[1,i]) for i,n in enumerate(BB)),'n',f.sum(),flush=True)
for zn,(a,b) in {'<30':(0,30),'30-60':(30,60),'>60':(60,91)}.items():
    j=np.flatnonzero((al>=a)&(al<b)); j=np.sort(rng.choice(j,min(N,len(j)),False)); q=Q[j]; bl=st[j]; e=E[j].astype(float); print(zn,'cases',len(j),'stations',len(np.unique(bl))); ref=meas(SO[j][:,None],q); show('balloons',ref,bl,ref)
    show('ERA5',meas(sp(e)[:,None],q),bl,ref)
    r=np.random.default_rng(1); on=r.random((len(j),R,1,1))<cfg['depart_prob']; D={}
    for n,d in T.items(): D[n]=bankdraw(d,j,np.random.default_rng(2)); show('ERA5 + bank, '+n+', on 70 %',meas(sp(e[:,None]+D[n]*on),q),bl,ref); show('ERA5 + bank, '+n+', every row',meas(sp(e[:,None]+D[n]),q),bl,ref)
    D['own station']=owndraw(j,np.random.default_rng(2)); show('ERA5 + own-station random day, every row',meas(sp(e[:,None]+D['own station']),q),bl,ref)
    x=np.array(FC[fr[new[j]]])[:,ci]; o=np.concatenate([S(np.repeat(x[i:i+250],M,0))[:,:88].astype(np.float32) for i in range(0,len(j),250)]).reshape(len(j),M,2,NH).cumsum(-1); show('mr16_base',meas(sp(o),q),bl,ref)
    dd=O[j]-e; f=lambda z:' '.join('%.2f'%np.sqrt(np.nanmean(((z-np.nanmean(z,tuple(range(z.ndim-2)),keepdims=True))**2)[...,b])) for b in BB.values())
    c=[np.mean([np.corrcoef(e[:,i,l],dd[:,i,l])[0,1] for i in (0,1) for l in np.flatnonzero(b)]) for b in BB.values()]
    print('   departure sd m/s 12-15 15-18: real',f(dd),'| bank as trained',f(D['as trained']),'| factor 1',f(D['factor 1']),'| own station',f(D['own station']),'| corr(ERA5, real departure)',np.round(c,2),'| mean speed: balloon',np.round([SO[j][:,b[hi]].mean() for b in BB.values()],2),'ERA5',np.round([sp(e)[:,b[hi]].mean() for b in BB.values()],2),'| wind sd balloon',f(O[j].astype(float)),'ERA5',f(e),'net',f(o.astype(float)),flush=True)
print('%.0f s'%(time.time()-t0))
```

### w9.py
```python
# iss.51, ninth count: departure tied to the row's own ERA5 (dr.14 form, own-level u and v, fit through 2018) in the target. No writes.
import sys
exec(open(sys.argv[2],encoding='utf8').read().split("for zn,(a,b) in")[0])
zb=lambda x:np.floor((x+90)/10).clip(0,17).astype(int); ce=lambda i:zb(lat[i])*12+mon[i]-1
oldr=np.flatnonzero(hit&(y>=2005)&(y<=2018)); oldr=oldr[~locked_mask(lat[oldr],lon[oldr])]
Eo=np.asarray(p['era'][oldr][:,:2]).astype(np.float32); Do=np.asarray(p['obs'][oldr][:,:2]).astype(np.float32)-Eo; g=np.isfinite(Do[...,hi]).all((1,2))&np.isfinite(Eo).all((1,2)); oldr,Eo,Do=oldr[g],Eo[g][...,hi],Do[g][...,hi]; co=ce(oldr); cn=ce(new); nl=int(hi.sum())
for zn,(a,b) in {'<30':(0,30),'30-60':(30,60),'>60':(60,91)}.items():
    j=np.flatnonzero((al>=a)&(al<b)); j=np.sort(rng.choice(j,min(N,len(j)),False)); q=Q[j]; bl=st[j]; e=E[j][...,hi].astype(float)
    r=np.random.default_rng(1); on=r.random((len(j),R,1,1))<cfg['depart_prob']; dI=np.full((len(j),R,2,nl),np.nan); dC=dI.copy(); vr=[]
    for c in np.unique(cn[j]):
        s_=np.flatnonzero(co==c); k=np.flatnonzero(cn[j]==c)
        if len(s_)<200: continue
        x=Eo[s_].astype(float); d=Do[s_].astype(float); pick=r.integers(0,len(s_),(len(k),R)); dI[k]=d[pick]; res=np.empty_like(d); prd=np.empty((len(k),2,nl))
        for l in range(nl):
            f=lambda z:np.stack([np.ones(len(z)),z[:,0,l],z[:,1,l]],1); A=f(x); w=np.linalg.solve(A.T@A+np.diag([0,1.,1.]),A.T@d[:,:,l]); res[:,:,l]=d[:,:,l]-A@w; prd[:,:,l]=f(e[k])@w
        dC[k]=prd[:,None]+res[pick]; vr.append(1-res.var(0).mean(0)/d.var(0).mean(0))
    ms=lambda v:meas(np.hypot(v[:,:,0],v[:,:,1]),q); print(zn,'cases',len(j),'departure variance explained by own ERA5, 12-15 15-18:',[round(np.mean(vr,0)[z[hi]].mean(),3) for z in BB.values()]); ref=meas(SO[j][:,None],q); show('balloons',ref,bl,ref)
    show('departure alone',ms(dI),bl,ref); show('random day, x1, 70 %',ms(e[:,None]+dI*on),bl,ref); show('random day, x1, every row',ms(e[:,None]+dI),bl,ref); show('tied to own ERA5, x1, 70 %',ms(e[:,None]+dC*on),bl,ref); show('tied to own ERA5, x1, every row',ms(e[:,None]+dC),bl,ref)
    sd=lambda v:[round(float(np.sqrt(np.nanvar(v,(0,1)).mean(0)[z[hi]].mean())),2) for z in BB.values()]; print('   wind sd balloon',sd(O[j][:,None][...,hi].astype(float)),'random day 70 %',sd(e[:,None]+dI*on),'tied 70 %',sd(e[:,None]+dC*on),'tied every row',sd(e[:,None]+dC),flush=True)
print('%.0f s'%(time.time()-t0))
```

### w8.py
```python
# iss.51, eighth count: scored cases and all launches 2019-21; threshold score weighted back to all launches. No writes.
import sys,csv
exec(open(sys.argv[2],encoding='utf8').read().split("Q=np.full(SO.shape")[0].replace("&(np.isfinite(O[:,:,hi]).mean((1,2))==1)","")); M=8; s=lambda z:np.hypot(z[...,0,:],z[...,1,:]); zh=H[hi]; BL=[zh<15000,zh>=15000]
la,lo_,mo,st=lat[new],lon[new],mon[new],pt[new]; al=np.abs(la); eh=E[...,hi].astype(float); oh=O[...,hi].astype(float); fin=np.isfinite(oh).all(1); se,so=s(eh),s(oh); wn=np.isin((mo-1+6*(la<0))%12+1,[12,1,2])
# 1. scored cases
b5=np.load('data/kit/rebuild/b5_truth.npz'); cs=list(csv.DictReader(open('data/kit/rebuild/b5_cases.csv'))); bla=np.abs([float(r['lat']) for r in cs]); bf=np.isfinite(b5['u'][:,hi])
bt=np.array([r['time_utc'][:13].replace(' ','T') for r in cs],'M8[h]').astype(np.int64); bo=np.array([float(r['lon']) for r in cs]); bl_=np.array([float(r['lat']) for r in cs])
th=t[new].astype('M8[h]').astype(np.int64); m_=np.full(len(cs),-1); from_=np.zeros(len(new),bool)
for i in range(len(cs)):
    q=np.flatnonzero((th==bt[i])&(np.abs(la-bl_[i])<.15)&(np.abs((lo_-bo[i]+180)%360-180)<.15/max(np.cos(np.radians(bl_[i])),.05)))
    if len(q): m_[i]=q[0]
sites=np.zeros(len(new),bool)
for a_,o_ in {(a,b) for a,b in zip(bl_.round(1),bo.round(1))}: sites|=(np.abs(la-a_)<.15)&(np.abs((lo_-o_+180)%360-180)<.15/max(np.cos(np.radians(a_)),.05))
print('scored cases',len(cs),'matched to pair rows',(m_>=0).sum(),'| launches in the pair file at the scored stations',sites.sum())
for zn,(a,b) in {'<30':(0,30),'30-60':(30,60),'>60':(60,91)}.items():
    k=(bla>=a)&(bla<b); g=k&(m_>=0); al_=sites&(al>=a)&(al<b); print('  ',zn,'cases',k.sum(),'with wind at 12-15 %.2f, 15-18 %.2f'%tuple(bf[k][:,z].mean() for z in BL),'| pair launches',al_.sum(),'with wind %.2f %.2f'%tuple(fin[al_][:,z].mean() for z in BL),'| ERA5 mean speed: matched cases',[round(se[m_[g]][:,z].mean(),2) for z in BL],'all launches',[round(se[al_][:,z].mean(),2) for z in BL])
# 2. every pair station: q90 per level from whatever arrived (as tail_thresholds), arrival per level
Q=np.full(so.shape,np.nan)
for z in np.unique(st):
    q=st==z; n=fin[q].sum(0); k=n>=20
    if k.any(): Q[np.ix_(np.flatnonzero(q),k)]=np.nanquantile(so[q][:,k],.9,0)
def prop(l,k):   # chance that the balloon arrives at level l from ERA5 speed, temperature, season and station rate (ridge logistic)
    yy=fin[k,l].astype(float); T_=np.asarray(ET[k][:,hi][:,l]); un,iv=np.unique(st[k],return_inverse=True); r0=(np.bincount(iv,yy)+2*yy.mean())/(np.bincount(iv)+2); f=np.stack([np.ones(k.sum()),np.log(r0/(1-r0+1e-3))[iv],(se[k,l]-se[k,l].mean())/10,((se[k,l]-se[k,l].mean())/10)**2,(T_-T_.mean())/10,np.sin(2*np.pi*mo[k]/12)*np.sign(la[k]),np.cos(2*np.pi*mo[k]/12)*np.sign(la[k])],1); w=np.zeros(f.shape[1])
    for _ in range(15): p_=1/(1+np.exp(-f@w)); w+=np.linalg.solve((f*(p_*(1-p_))[:,None]).T@f+1e-2*np.eye(len(w)),f.T@(yy-p_)-1e-2*w)
    return np.clip(1/(1+np.exp(-f@w)),.1,1)
ET=np.asarray(p['era'][new][:,2]); fl=sys.argv[3].split(',')
def twc(z,yy,qq): z=np.sort(np.maximum(z,qq[:,None]),1); m=z.shape[1]; c=(2*np.arange(1,m+1)-m-1)[None,:]; return np.abs(z-np.maximum(yy,qq)[:,None]).mean(1)-(c*z).sum(1)/(m*(m-1))
for zn,(a,b) in {'<30':(0,30),'30-60':(30,60),'>60':(60,91)}.items():
    k0_=np.flatnonzero((al>=a)&(al<b)&np.isfinite(Q).all(1)&(sites if len(sys.argv)>4 else True)); k0_=np.sort(rng.choice(k0_,min(N,len(k0_)),False)); K=np.zeros(len(new),bool); K[k0_]=1; W=np.stack([prop(l,K) for l in range(len(zh))],1); f=fin[K]; iw=np.where(f,1/W,0); qk=Q[K]; un,iv=np.unique(st[K],return_inverse=True)
    ex=lambda v,w:[round((np.where(np.isfinite(v),np.maximum(v-qk,0),0)*w)[:,z].sum()/w[:,z].sum(),3) for z in BL]; one=np.ones_like(W)
    print(zn,'launches',K.sum(),'arrival 12-15 %.2f 15-18 %.2f'%tuple(f[:,z].mean() for z in BL),'| excess: ERA5 all launches',ex(se[K],one),'arrived',ex(se[K],f*1.),'arrived, weighted back',ex(se[K],iw),'| balloon arrived',ex(so[K],f*1.),'weighted back',ex(so[K],iw)); ref=None
    for n in fl:
        c=torch.load('models/rebuild/%s.pt'%n,map_location='cpu',weights_only=True); S=Sampler(c,device='cpu'); x=np.array(FC[fr[new[K]]])[:,[names.index(v) for v in c['members'][0]['cond_names']]]; torch.manual_seed(7)
        o=s(np.concatenate([S(np.repeat(x[i:i+250],M,0))[:,:88].astype(np.float32) for i in range(0,len(x),250)]).reshape(len(x),M,2,NH).cumsum(-1)[...,hi].astype(float)); v=np.maximum(o-qk[:,None],0).mean(1); sc=np.stack([np.where(f[:,l],twc(o[...,l],np.nan_to_num(so[K][:,l]),qk[:,l]),0) for l in range(len(zh))],1); ref=sc if ref is None else ref; out=[]
        for w in (f*1.,iw):
            A=np.bincount(iv,((sc-ref)*w).sum(1)); B=np.bincount(iv,(ref*w).sum(1)); bs=[(lambda q:100*A[q].sum()/B[q].sum())(np.random.default_rng(i).integers(0,len(un),len(un))) for i in range(400)]; out.append('%+.2f %% [%+.2f, %+.2f]'%(100*A.sum()/B.sum(),*np.quantile(bs,[.025,.975])))
        print('   %-20s excess all launches %s arrived %s | threshold score against %s: arrived %s, weighted back %s'%(n,ex(v+qk,one),ex(v+qk,f*1.),fl[0],*out),flush=True)
print('%.0f s'%(time.time()-t0))
```

### w7.py
```python
# iss.51, seventh count: are balloons that reach 18 km a calmer sample? and net against ERA5 at grid rows near the same stations. No writes.
import sys
Y0,Y1=int(sys.argv[3]),int(sys.argv[4])
exec(open(sys.argv[2],encoding='utf8').read().split("for zn,(a,b) in")[0].replace("(y>=2019)&(y<=2021)","(y>=%d)&(y<=%d)"%(Y0,Y1)))
print('years',Y0,Y1); s=lambda z:np.hypot(z[...,0,:],z[...,1,:]); M=8
qs={k:Q[st==k][0] for k in np.unique(st)}   # station q90 from complete balloons
A=np.flatnonzero(hit&(y>=Y0)&(y<=Y1)&(np.abs(lat)>=60)&np.isin(pt,list(qs))); A=np.sort(rng.choice(A,min(40000,len(A)),False)); eA=np.asarray(p['era'][A][:,:2]).astype(float)[...,hi]; ob=np.isfinite(np.asarray(p['obs'][A][:,:2])[...,hi]); g=np.isfinite(eA).all((1,2)); A,eA,ob=A[g],eA[g],ob[g]; full=ob.all((1,2)); qa=np.stack([qs[k] for k in pt[A]]); wn=np.isin((mon[A]-1+6*(lat[A]<0))%12+1,[12,1,2])
print('polar rows',len(A),'balloon complete to 18 km %.3f, winter %.3f'%(full.mean(),full[wn].mean()))
ex=lambda k:' '.join('%.2f'%np.maximum(s(eA[k])-qa[k],0)[:,b[hi]].mean() for b in BB.values()); sd=lambda k:' '.join('%.2f'%s(eA[k])[:,b[hi]].std(0).mean() for b in BB.values())
for n,k in {'all seasons':np.ones(len(A),bool),'winter':wn}.items(): print('  ERA5 excess over q90 12-15 15-18,',n,': all rows',ex(k),'| balloon complete',ex(k&full),'| balloon incomplete',ex(k&~full) if (k&~full).sum()>30 else '-','| speed sd all',sd(k),'complete',sd(k&full))
# net draws on ALL those rows and on the complete ones, against ERA5 + bank of the same rows, station x season cells
xs=np.array(FC[fr[A]])[:,ci]; sub=np.sort(rng.choice(len(A),min(14000,len(A)),False)); torch.manual_seed(7); dr=lambda x:np.concatenate([S(np.repeat(x[i:i+250],M,0))[:,:88].astype(np.float32) for i in range(0,len(x),250)]).reshape(len(x),M,2,NH).cumsum(-1)[...,hi].astype(float)
o=dr(xs[sub]); new=A; r=np.random.default_rng(1); T=tab(cfg['depart_var_scale']) ; on=r.random((len(sub),R,1,1))<cfg['depart_prob']; tg=eA[sub][:,None]+bankdraw(T,sub,np.random.default_rng(2))[...,hi]*on
ce=pt[A[sub]].astype(np.int64)*4+(mon[A[sub]]%12)//3
def ratio(k,z,w,c,mn=25):
    v=[]
    for i in np.unique(c[k]):
        a=k&(c==i)
        if a.sum()>=mn: v.append((z[a].reshape(-1,2,hi.sum()).std(0)/w[a].reshape(-1,2,hi.sum()).std(0)).mean())
    return '%.3f (%d cells)'%(np.mean(v),len(v)) if v else '-'
al_=np.ones(len(sub),bool); print('  net/target sd by station and season: all rows',ratio(al_,o,tg,ce),'| complete balloons only',ratio(full[sub],o,tg,ce)); d=lambda k:' '.join('%+.3f'%(np.maximum(s(o[k])-qa[sub][k][:,None],0)[...,b[hi]].mean()-np.maximum(s(tg[k])-qa[sub][k][:,None],0)[...,b[hi]].mean()) for b in BB.values()); print('  net minus target excess: all rows',d(al_),'| complete only',d(full[sub]))
if Y1<=2018:
    G=TR.load_npz('data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25_tle2018.npz'); nm=[str(v) for v in G['cond_names']]; X=G['cond']; gl,go=np.asarray(X[:,nm.index('lat')]),np.asarray(X[:,nm.index('lon')]); yr=np.asarray(G['year']); gi=[nm.index(c) for c in k0['cond_names']]; gm=(np.arctan2(np.asarray(X[:,nm.index('doy_sin')]),np.asarray(X[:,nm.index('doy_cos')]))/(2*np.pi)*12)%12
    near=[];ck=[]
    for z in np.unique(pt[A]):
        i=np.flatnonzero(pt[A]==z)[0]; a0,l0=lat[A][i],lon[A][i]; q=np.flatnonzero((np.abs(gl-a0)<1.5)&(yr<=2018)&(np.abs((go-l0+180)%360-180)*np.cos(np.radians(a0))<1.5)); near.append(q); ck.append(z.astype(np.int64)*4+(((gm[q].astype(int)+1)%12)//3))
    near=np.concatenate(near); ck=np.concatenate(ck); pick=np.sort(rng.choice(len(near),min(14000,len(near)),False)); near,ck=near[pick],ck[pick]; uq,iu=np.unique(near,return_inverse=True)
    eg=np.asarray(G['target'][uq]).astype(float)[:,:88].reshape(-1,2,NH).cumsum(-1)[iu][...,hi]; xg=np.asarray(X[uq])[iu][:,gi].astype(np.float32); la2,do2=gl[near],((np.arctan2(xg[:,k0['cond_names'].index('doy_sin')],xg[:,k0['cond_names'].index('doy_cos')])/(2*np.pi)*365.25)%365.25)+.5
    TG=TR.depart_tables(cfg['depart_bank'],['u','v','T'],ts,la2,do2,179,cfg['depart_var_scale'],None,False,cfg['depart_var_zmin'],True,cfg['depart_scale_zmax'],{},cfg['depart_scale_zmin'],{},{},{},[],[],0.,{}); bk=bankdraw(TG,np.arange(len(near)),np.random.default_rng(3))[...,hi]*(r.random((len(near),R,1,1))<cfg['depart_prob']); og=dr(xg)
    print('  grid rows within 1.5 deg of those stations',len(near),'net/target sd',ratio(np.ones(len(near),bool),og,eg[:,None]+bk,ck))
    # inputs: same place, balloon row against nearest grid row
    cn=list(k0['cond_names']); d_=[]
    for i,c in enumerate(cn): d_.append(abs(xs[:,i].mean()-xg[:,i].mean())/(xg[:,i].std()+1e-9))
    t5=np.argsort(d_)[::-1][:8]; print('  inputs that differ most (mean gap in grid sd):',[(cn[i],round(float(d_[i]),2)) for i in t5])
print('%.0f s'%(time.time()-t0))
```

### w6.py
```python
# iss.51, sixth count: same polar cells, trained base-net pairs. No writes.
import sys
s0=open(sys.argv[6],encoding='utf8').read().split("r=np.random.default_rng(1)")[0]; exec(s0.replace("M=16","M=8"))
r=np.random.default_rng(1); on=r.random((len(j),R,1,1))<cfg['depart_prob']; tg=(e[:,None]+bankdraw(T['as trained'],j,np.random.default_rng(2))*on)[...,hi]
def mom(z): return np.stack([z[inv==i].reshape(-1,2,hi.sum()).mean(0) for i in range(len(u))]),np.stack([z[inv==i].reshape(-1,2,hi.sum()).std(0) for i in range(len(u))])
mt,s1=mom(tg); X_=np.array(FC[fr[new[j]]]); yo=SO[j]; w=sn==0; mT=meas(s(tg),q)
def tw(o):
    z=np.maximum(s(o),q[:,None]); yy=np.maximum(yo,q)[:,None]; zz=np.sort(z,1); m=z.shape[1]; g=(2*np.arange(1,m+1)-m-1)[None,:,None]; return (np.abs(z-yy).mean(1)-(g*zz).sum(1)/(m*(m-1))).mean(-1)
ref0=None; L=[]
for f in sys.argv[7].split(','):
    c=torch.load('models/rebuild/%s.pt'%f,map_location='cpu',weights_only=True); S=Sampler(c,device='cpu'); x=X_[:,[names.index(n) for n in c['members'][0]['cond_names']]]; torch.manual_seed(7)
    o=np.concatenate([S(np.repeat(x[i:i+250],M,0))[:,:88].astype(np.float32) for i in range(0,len(x),250)]).reshape(len(x),M,2,NH).cumsum(-1)[...,hi].astype(float); m=meas(s(o),q); mo,so=mom(o); t_=tw(o); ref0=t_ if ref0 is None else ref0
    un,iv=np.unique(bl,return_inverse=True); d=(m-mT)[:,1].mean(1); A=np.bincount(iv,d); B=np.bincount(iv,t_-ref0); C=np.bincount(iv,ref0); n=np.bincount(iv); bs=[]
    for i in range(400): k=np.random.default_rng(i).integers(0,len(un),len(un)); bs.append((A[k].sum()/n[k].sum(),100*B[k].sum()/C[k].sum()))
    a1,a2=np.quantile(bs,[.025,.975],0); wi=np.array([i for i in range(len(u)) if u[i]%4==0])
    print('%-18s excess over target %+.3f [%+.3f, %+.3f], winter %+.2f | sd ratio all %.3f winter %.3f | rms mean error %.2f | threshold score against first %+.1f %% [%+.1f, %+.1f]'%(f,d.mean(),a1[0],a2[0],d[w].mean(),(so/s1).mean(),(so/s1)[wi].mean(),np.sqrt(((mo-mt)**2).mean()),100*(t_-ref0).sum()/ref0.sum(),a1[1],a2[1]),flush=True)
print('%.0f s'%(time.time()-t0))
```

### w5.py
```python
# iss.51, fifth count: polar excess of the base net split into mean, spread, shape at station x season; year inputs swapped. No writes.
import sys
Y0,Y1=int(sys.argv[3]),int(sys.argv[4])
src=open(sys.argv[2],encoding='utf8').read(); exec(src.split("for zn,(a,b) in")[0].replace("(y>=2019)&(y<=2021)","(y>=%d)&(y<=%d)"%(Y0,Y1)))
M=16; print('years',Y0,Y1)
def draws(x): torch.manual_seed(7); return np.concatenate([S(np.repeat(x[i:i+250],M,0))[:,:88].astype(np.float32) for i in range(0,len(x),250)]).reshape(len(x),M,2,NH).cumsum(-1)[...,hi].astype(float)
s=lambda z:np.hypot(z[...,0,:],z[...,1,:])
CM=int(sys.argv[5]); j=np.flatnonzero(al>=60); j=rng.permutation(j); cell=st[j].astype(np.int64)*4+(mon[new[j]]%12)//3
o_=np.argsort(cell,kind='stable'); j,cell=j[o_],cell[o_]; u,first,c=np.unique(cell,return_index=True,return_counts=True); rk=np.arange(len(cell))-np.repeat(first,c); k=(np.repeat(c,c)>=CM)&(rk<120)&((cell%4==0)|(rk<40)); j=np.sort(j[k]); sn=(mon[new[j]]%12)//3; cell=st[j].astype(np.int64)*4+sn
u,inv=np.unique(cell,return_inverse=True); q=Q[j]; bl=st[j]; e=E[j].astype(float); ref=meas(SO[j][:,None],q)
print('rows',len(j),'station x season cells',len(u),'stations',len(np.unique(bl)),'winter rows',(sn==0).sum())
r=np.random.default_rng(1); on=r.random((len(j),R,1,1))<cfg['depart_prob']; tg=(e[:,None]+bankdraw(T['as trained'],j,np.random.default_rng(2))*on)[...,hi]
x=np.array(FC[fr[new[j]]])[:,ci]; o=draws(x); cn=list(k0['cond_names'])
def mom(z): return np.stack([z[inv==i].reshape(-1,2,hi.sum()).mean(0) for i in range(len(u))]),np.stack([z[inv==i].reshape(-1,2,hi.sum()).std(0) for i in range(len(u))])
mt,s1=mom(tg); mo,so=mom(o); a=o-mo[inv][:,None]; V={'target':tg,'net':o,'net, target mean':a+mt[inv][:,None],'net, target sd':a*(s1/so)[inv][:,None]+mo[inv][:,None],'net, target mean and sd':a*(s1/so)[inv][:,None]+mt[inv][:,None]}
# year inputs: whole tuple (year, oni, wwv, qbo30, qbo50) from another row of the same calendar month; and climatology-average year
sl=[cn.index(n) for n in ('year','oni','wwv','qbo30','qbo50')]; x2=x.copy(); mj=mon[new[j]]
for m in range(1,13):
    w=np.flatnonzero(mj==m); x2[np.ix_(w,sl)]=x[np.ix_(rng.permutation(w),sl)]
V['net, year inputs shuffled']=draws(x2); x3=x.copy(); x3[:,sl]=np.mean(np.asarray(FC[::50])[:,ci][:,sl],0); V['net, year inputs at their mean']=draws(x3)
for n,z in V.items():
    m=meas(s(z),q); show(n,m,bl,ref); w=sn==0; print('      winter excess %.2f %.2f'%tuple(np.nanmean(m[w][:,1],0)),flush=True)
f=lambda z:'12-15 %.2f, 15-18 %.2f'%tuple(np.sqrt((z**2)[...,b[hi]].mean()) for b in BB.values())
w=np.array([i for i in range(len(u)) if u[i]%4==0]); print('winter cells: sd net/target u',np.round([(so/s1)[w][:,0][:,b[hi]].mean() for b in BB.values()],2),'v',np.round([(so/s1)[w][:,1][:,b[hi]].mean() for b in BB.values()],2),'| spread of that ratio over cells %.2f'%(so/s1)[w].std(0).mean(),'| rms mean error m/s',f((mo-mt)[w]),'| mean speed net %.2f target %.2f balloon %.2f'%(s(o)[sn==0].mean(),s(tg)[sn==0].mean(),SO[j][sn==0].mean()))
m1=meas(s(o),q)[:,1]-meas(s(tg),q)[:,1]; la_,lo_=lat[new[j]],lon[new[j]]%360
print('winter excess over target by sector (12-15, 15-18):',{n:(int(g.sum()),)+tuple(np.round(np.nanmean(m1[g],0),2)) for n,g in {'0-60E':(la_>0)&(lo_<60)&(sn==0),'60-120E':(la_>0)&(lo_>=60)&(lo_<120)&(sn==0),'120-180E':(la_>0)&(lo_>=120)&(lo_<180)&(sn==0),'180-300E':(la_>0)&(lo_>=180)&(lo_<300)&(sn==0),'300-360E':(la_>0)&(lo_>=300)&(sn==0)}.items() if g.sum()>40})
print('%.0f s'%(time.time()-t0))
```

### w4.py
```python
# iss.51, fourth count: base net on balloon rows 2019-21 with its Student-t numbers as trained / clipped / Gaussian at draw time (diagnosis only, not a proposal). No writes.
import sys
src=open(sys.argv[2],encoding='utf8').read(); exec(src.split("for zn,(a,b) in")[0])
def draws(x): torch.manual_seed(7); return np.concatenate([S(np.repeat(x[i:i+250],M,0))[:,:88].astype(np.float32) for i in range(0,len(x),250)]).reshape(len(x),M,2,NH).cumsum(-1)
def ku(z,j):   # kurtosis of u, v at 12-18 km about the station-season mean, pooled
    g=st[j].astype(np.int64)*4+(mon[new[j]]%12)//3; u,inv=np.unique(g,return_inverse=True); out=[]
    for i in (0,1):
        y=z[:,:,i][...,hi]; n=np.bincount(inv)*y.shape[1]; m=np.stack([np.bincount(inv,y[...,l].sum(1)) for l in range(y.shape[-1])],1)/n[:,None]; a=y-m[inv][:,None]; s2=np.stack([np.bincount(inv,(a[...,l]**2).sum(1)) for l in range(y.shape[-1])],1)/n[:,None]; k=n[inv]>=30*y.shape[1]; w=a[k]/np.sqrt(s2[inv][k])[:,None]; out.append((w**4).mean())
    return '%.2f %.2f'%tuple(out)
mods=[m for m,_ in S.members]; base=[dict(m.noise_t) for m in mods]; tails=[m.tail.weight.data.clone() for m in mods]
for zn,(a,b) in {'<30':(0,30),'>60':(60,91)}.items():
    j=np.flatnonzero((al>=a)&(al<b)); j=np.sort(rng.choice(j,min(N,len(j)),False)); q=Q[j]; bl=st[j]; e=E[j].astype(float); ref=meas(SO[j][:,None],q); r=np.random.default_rng(1); on=r.random((len(j),R,1,1))<cfg['depart_prob']
    x=np.array(FC[fr[new[j]]])[:,ci]; tg=e[:,None]+bankdraw(T['as trained'],j,np.random.default_rng(2))*on; print(zn,'kurtosis u v within station and season: balloons',ku(O[j][:,None].astype(float),j),'ERA5',ku(e[:,None],j),'target',ku(tg,j)); show('target',meas(sp(tg),q),bl,ref)
    for n,kw in {'as trained':{},'clip 3':{'clip':3.0},'near Gaussian (nu 1000)':{'nu':1000.0},'t head off':None}.items():
        for m,b0,w in zip(mods,base,tails):
            m.noise_t=dict(b0,**(kw or {})); m.tail.weight.data=w*(0 if kw is None else 1)
        o=draws(x); show('net, '+n,meas(sp(o),q),bl,ref); print('     kurtosis',ku(o.astype(float),j),'sd %.2f'%np.sqrt(o[...,hi].var(1,ddof=1).mean()),flush=True)
print('%.0f s'%(time.time()-t0))
```

### w3.py
```python
# iss.51, third count: base net on its OWN training rows (ERA5 grid, 2018 and earlier), poleward of 60 and tropics. No writes.
import sys,time,numpy as np,torch
sys.path[:0]=['.']; torch.set_num_threads(4); t0=time.time()
from tempest.generator import train as TR
from tempest.generator.sample import Sampler
H=np.asarray(TR.HEIGHTS,float); NH=44; hi=H>=12000; BB=[H[hi]<15000,H[hi]>=15000]; rng=np.random.default_rng(4); torch.manual_seed(4); M=8
G=TR.load_npz('data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25_tle2018.npz'); print([k for k in G][:30])
nm=[str(x) for x in G['cond_names']]; X=G['cond']; tk=[k for k in ('target','x','y','data') if k in G][0]; Y=G[tk]; print(tk,Y.shape)
CK=torch.load('models/rebuild/mr16_base.pt',map_location='cpu',weights_only=True); k0=CK['members'][0]; cfg=k0['cfg']; ts=k0['norm']['ts'].numpy().astype(float); ci=[nm.index(c) for c in k0['cond_names']]
lat=np.asarray(X[:,nm.index('lat')]); lon=np.asarray(X[:,nm.index('lon')]); a=np.arctan2(np.asarray(X[:,nm.index('doy_sin')]),np.asarray(X[:,nm.index('doy_cos')])); doy=(a/(2*np.pi)*365.25)%365.25+.5
yr=np.asarray(G['year']) if 'year' in G else None; pass
Ss=[Sampler({**CK,'members':[m]},device='cpu') for m in CK['members']]
def tab(l,d): return TR.depart_tables(cfg['depart_bank'],['u','v','T'],ts,l,d,179,cfg['depart_var_scale'],None,False,cfg['depart_var_zmin'],True,cfg['depart_scale_zmax'],{},cfg['depart_scale_zmin'],{},{},{},[],[],0.,{})
sea=lambda l,d:np.isin((((d+(l<0)*182.6)%365.25)//30.44).astype(int),[0,1,11])
for zn,(lo_,hi_) in {'>60 N winter':(60,85),'>60 S winter':(-85,-60),'<30 winter':(0,30)}.items():
    j=np.flatnonzero((lat>=lo_)&(lat<hi_)&sea(lat,doy)&(yr<=2018)); j=np.sort(rng.choice(j,min(6000,len(j)),False)); l,d=lat[j],doy[j]
    e=np.asarray(Y[j]).astype(float)[:,:88]; e=e.reshape(-1,2,NH).cumsum(-1)[...,hi]; T=tab(l,d)
    kk=T['key']; i=T['start'][kk]+(rng.random(len(j))*T['cnt'][kk]).astype(int); b=T['bank'][i,:88].astype(float)*ts[:88]; on=rng.random(len(j))<cfg['depart_prob']; w=e+b.reshape(-1,2,NH).cumsum(-1)[...,hi]*on[:,None,None]
    x=np.asarray(X[j])[:,ci].astype(np.float32); O=[np.concatenate([s(np.repeat(x[q:q+500],M//4,0))[:,:88].astype(np.float32) for q in range(0,len(x),500)]).reshape(len(x),M//4,2,NH).cumsum(-1)[...,hi].astype(float) for s in Ss]; o=np.concatenate(O,1)
    cell=(np.floor(l/8)*1000+np.floor(((lon[j]%360))/40)).astype(int); s=lambda z:np.hypot(z[...,0,:],z[...,1,:]); Q=np.full((len(j),hi.sum()),np.nan); mu=np.full((len(j),2,hi.sum()),np.nan); mo=mu.copy(); so=mu.copy(); sw=mu.copy()
    for c in np.unique(cell):
        q=cell==c
        if q.sum()<40: continue
        Q[q]=np.quantile(s(w[q]),.9,0); mu[q]=w[q].mean(0); mo[q]=o[q].mean((0,1)); sw[q]=w[q].std(0); so[q]=o[q].reshape(-1,2,hi.sum()).std(0)
    f=np.isfinite(Q).all(1)
    def r(z): z=z[f] if z.ndim==4 else z[f][:,None]; y=s(z)-Q[f][:,None]; return ' '.join('.%03d/%.2f'%(round((y[...,k]>0).mean()*1000),np.maximum(y[...,k],0).mean()) for k in BB)
    n=lambda z:z-mo[:,None]
    print(zn,'rows',f.sum(),'| share/excess 12-15, 15-18: ERA5',r(e),'| target',r(w),'| net',r(o),'| net, mean corrected',r(n(o)+mu[:,None]),'| net, mean and sd corrected',r(n(o)*(sw/so)[:,None]+mu[:,None]),'| single members',[r(q) for q in O],flush=True)
    g=lambda z:' '.join('%.2f'%np.nanmean(z[...,k]) for k in BB); print('    sd net/target u',g((so/sw)[:,0]),'v',g((so/sw)[:,1]),'| rms mean error',g(np.abs(mo-mu)),'| target sd',g(sw),flush=True)
print('%.0f s'%(time.time()-t0))
```

### w2.py
```python
# iss.51, second count: fit years against 2019-21, by season, base net and fine-tuned net. No writes.
import sys,time
src=open(sys.argv[2],encoding='utf8').read()
Y0,Y1=int(sys.argv[3]),int(sys.argv[4])
head=src.split("for zn,(a,b) in")[0].replace("(y>=2019)&(y<=2021)","(y>=%d)&(y<=%d)&(np.random.default_rng(9).random(len(y))<%s)"%(Y0,Y1,sys.argv[5])).replace("'2019-21 rows","'rows")
exec(head)
print('years',Y0,Y1)
C2=torch.load('models/rebuild/mr16_s100.pt',map_location='cpu',weights_only=True); S2=Sampler(C2,device='cpu')
ci2=[names.index(c) for c in C2['members'][0]['cond_names']]
def draws(Z,x): return np.concatenate([Z(np.repeat(x[i:i+250],M,0))[:,:88].astype(np.float32) for i in range(0,len(x),250)]).reshape(len(x),M,2,NH).cumsum(-1)
mm=mon[new]; south=lat[new]<0; ms=np.where(south,(mm+5)%12+1,mm)   # month shifted to northern season
sea={'winter':np.isin(ms,[12,1,2]),'spring':np.isin(ms,[3,4,5]),'summer':np.isin(ms,[6,7,8]),'autumn':np.isin(ms,[9,10,11])}
for zn,(a,b) in {'<30':(0,30),'30-60':(30,60),'>60':(60,91)}.items():
    j=np.flatnonzero((al>=a)&(al<b)); j=np.sort(rng.choice(j,min(N,len(j)),False)); q=Q[j]; bl=st[j]; e=E[j].astype(float); r=np.random.default_rng(1); on=r.random((len(j),R,1,1))<cfg['depart_prob']
    x=np.array(FC[fr[new[j]]])[:,ci]; A={'balloons':SO[j][:,None],'ERA5':sp(e)[:,None],'target':sp(e[:,None]+bankdraw(T['as trained'],j,np.random.default_rng(2))*on)}
    o=draws(S,x); A['mr16_base']=sp(o); A['mr16_s100']=sp(draws(S2,np.array(FC[fr[new[j]]])[:,ci2])); mt={k:meas(v,q) for k,v in A.items()}
    print(zn,'cases',len(j),'stations',len(np.unique(bl)),'south',south[j].mean().round(2))
    for k in A: show(k,mt[k],bl,mt['balloons'])
    sub={k:v[j] for k,v in sea.items()}
    if zn=='>60': sub.update({'north':~south[j],'south':south[j]})
    for n,w in sub.items():
        if w.sum()<100: continue
        print('    %-7s n %4d'%(n,w.sum()),' | '.join('%s '%k+' '.join('%.2f'%np.nanmean(v[w][:,1,i]) for i in (0,1)) for k,v in mt.items()),flush=True)
    c=np.stack([np.sqrt(np.maximum(o[:,:,:,hi].var(1,ddof=1),0).mean((0,1))) ,np.sqrt(((o[:,:,:,hi].mean(1)-O[j][:,:,hi])**2).mean((0,1)))])
    print('    net spread within a case m/s, and error of its mean, 12-18 km:',c.mean(1).round(2),flush=True)
print('%.0f s'%(time.time()-t0))
```
