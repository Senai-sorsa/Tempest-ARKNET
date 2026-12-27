# proactive_026: Base wind target above 12 km: tie to ERA5, extra spread only on the fine part; polar excess is mostly launch selection

written 2026-12-25 06:48; check it before use

## 1. id_and_title
id: dr14-fine-factor
title: Base wind departures above 12 km: tied to the row's own ERA5, extra spread only on the fine vertical part

## 2. target_bottleneck
target: iss.51, wind speed above the station's q90 at 15-18 km, tropics
gap: mean excess over the station's q90 against the balloons, 2019-21, 15-18 km below 30 deg: training target +.163 m/s [.134, .197]. This is the target itself, before any net

## 3. thinking_move
move: ASSUMPTION_DELETER
deleted_assumption: the target assumes that the ERA5 error is independent of the ERA5 wind of the day, and that the x1.3 repair of too little spread is needed equally at all vertical wavelengths. Above 12 km the first is false in the tropics (9-11 % of the departure variance is explained at 15-18 km) and the second puts the extra spread into the broad part, where it only makes strong winds stronger

## 4. exact_math_and_mechanism
equation: target = ERA5 + m_cell + W(row) + a + (f - 1) k(h) (a - S a); a = residual departure of a random bank day after its own W is removed; W = dr.14 regression on 20 ERA5 patterns, ramp 11-13 km; S = running mean over +-1500 m; f = 1.3; k rises 0 to 1 from 10 to 12 km; below 10 km the present rule
shapes: per variable u and v, (bank rows, 44); S is (44, 44), rows sum to 1
fixes: FIXES. It changes the training target of the base net itself.  Proof: the excess is measured in the target before any net, and falls there (section 10). No clipping, no shrinking, no blend, nothing after sampling

## 5. code_insertion_point_and_shipping
insertion: tempest/generator/train.py:672, in depart_tables, next to the `depart_scale_smooth` branch (that key does the reverse: extra factor on the smooth part). The tie is the existing `depart_cond` with a file for u and v only
flag: new `depart_fine_zmin = {}` (off = bit for bit as now); arm uses { u = 10000.0, v = 10000.0 }
onnx: no change to the graph
bundle_mb: 0 added (training only)
latency_ms: 0 added (training only)
parity: the existing parity test, plus one test that an empty dict gives an identical bank

## 6. graveyard_clearance
nearest: dr.14 (s1.147, open, not run), T59n `depart_scale_smooth` (adopted then, T only), T26 `depart_scale_zmax` (one height cap for all three variables)
difference: dr.14 keeps the full factor or drops it. Dropping it costs 9-12 points of level-to-level wind change (section 10). Here only the broad part loses the factor

## 7. falsifiable_prediction
metric: threshold-weighted CRPS of wind speed above q90, 12-18 km, and the excess count of iss.51, tropics
flight: 15-18 km winds in the tropics, 15 m/s and up; drift and loads near the top of the climb
why: the excess in the target falls from +.163 to +.046 m/s [.018, .082] while the wind step ratio above 13.5 km rises from .88 to .94. If the base net does not follow its target, the idea is wrong

## 8. discriminating_screen_2019_21
data: 2019-21 balloon rows, fit through 2018. Step 1 CPU: the same count with the real files (bank through 2018, real `depart_cond` file). Step 2 only if step 1 passes: one base net, seed 0, against mr16_base
hours: 0.1 (step 1, CPU, my estimate). Step 2 comes after the screen: one base training, as long as mr16_base_train took
pass: step 1: tropics 15-18 km excess at most +.08, no belt or layer below -.08, wind step ratio in every belt and layer at least that of the present target minus .02. Step 2: tropical excess of the base net at least .05 below mr16_base, and no line of the rule S table worse
fail: any of these missed. Then close it; no second dose

## 9. Cause
Three separate things were mixed in iss.51.

1. **Tropics, 15-18 km: the target.** The present target is +.163; without the factor and with random days +.082; with the tie and no factor -.034 [-.060, -.007]. So about half is the factor and the rest is the random day.
2. **Poleward of 60: mostly which launches are counted, not the net.** See section 11. I withdraw the "cause unnamed" part of the task_018 answer.
3. **Tropical temperature has its own version of the problem.** See section 12; not part of this arm.

## 10. Toy check (target only, no training)
Excess against the balloons in m/s, 12-15 | 15-18 km; below it the ratio of the wind step between levels to the balloons', 11-13.5 km | above. Rows complete in u, v, T; 3,000 per belt, 2,075 poleward of 60.

| target | below 30 | 30-60 | above 60 |
|---|---|---|---|
| as trained: step ratio | 1.06, .88 | .98, .84 | .97, .80 |
| tie, factor 1: excess | -.023, -.034 | -.051, -.052 | +.005, -.048 |
| tie, factor 1: step ratio | .95, .79 | .86, .73 | .85, .68 |
| tie, factor on fine part: excess | +.012, +.046 | -.021, -.021 | +.026, -.032 |
| tie, factor on fine part: step ratio | 1.05, .94 | .96, .88 | .96, .84 |

As trained, excess below 30: +.000, +.163. This changes the task_018 plan: its step 3 passes with the real regression form, but "factor 1 above 12 km" should not be run as written, because it removes real wind shear.

The +-1500 m width was the first value tried, not tuned. In this check T was tied and split the same way; the arm changes only u and v.

## 11. Poleward of 60: do not train against this excess
mr16_base minus ERA5, mean wind speed in m/s on the same rows, winter, 12-15 | 15-18 km:

| launches | 2015-18 | 2019-21 |
|---|---|---|
| all | +.49, +.36 | +1.32, +1.22 |
| wind complete above 12 km, T complete | -.17, +1.03 | +1.13, +1.34 |
| wind complete, T has a gap | +2.98, +3.05 | +3.72, +4.46 |
| wind has a gap above 12 km | -.96, -1.80 | -.35, -1.23 |

- ERA5 itself says launches with a wind gap flew in stronger wind: 20.5 against 14.5-17.9 m/s at 15-18 km in 2019-21. Counting only complete launches therefore keeps calm days, and a correct net looks too windy.
- The pattern is the same in 2005-09 and 2010-14, so it is not a drift of the net.
- What is left over all launches is small. In 2015-18 the interval includes 0. In 2019-21 it is +1.2 in winter [.29, 2.16] and -.6 in the other months [-.92, -.25]; single winters swing from -3.4 (2015) to +4.4 (2019) at 15-18 km, so three years do not separate a fault from weather.
- Consequence for the judge: the polar part of the q90 cell counts observed heights only, so it favours nets that are calmer than the real polar winter. The balloon fine-tune learns from the same selection. I would not add a polar arm, and would read that cell with a count on the ERA5 of all launches beside it. Whether the rule changes is your decision; nothing already judged should be re-judged by this.
- The southern polar zone rests on 5 stations here.

## 12. Tropical temperature above 12 km (lead, no arm asked)
Mean overshoot beyond the station's own q10 and q90, in K, 12-15 | 15-18 km:

| | cold | warm | mean minus balloon |
|---|---|---|---|
| balloons | .079, .119 | .089, .142 | 0 |
| ERA5 alone | .108, .025 | .135, .318 | +.02, +1.43 |
| target as trained | .240, .238 | .276, .396 | +.05, +.59 |
| target, tie and factor 1 | .182, .162 | .220, .324 | |
| mr16_base | .237, .261 | .239, .366 | -.03, +.34 |

The tails are two to three times the balloons'. The factor x1.4 is one part, the 30 % of rows without a departure (they keep the ERA5 warm bias) another. T27 (factor 1 in the tropics at all heights) was rejected, with a loss at 0-1 km, so any later try must act above 12 km only. `depart_scale_zmax` cannot do that by zone.

## 13. Ceiling, cost, risks
- CRPS gain for wind about 0 (task_007). This repairs one tail in one belt and should be judged as that.
- The balloon fine-tune already removes part of the excess at full learning rate; the gain matters mainly for the forms with lr 1e-4 (arms I and J).
- The base net may not follow the target. Only step 2 shows it.

## 14. Not checked
- No net trained; real bank and real `depart_cond` file not used (own bank in memory, rows complete in u, v, T, through 2018).
- 15-18 km below 30 deg is still +.046 with an interval above 0: reduced, not removed.
- The southern polar zone has only 590 fit rows, so no tie there.
- 2022-23 not read.

## 15. Scripts
Both read the first part of w1.py from the task_018 answer. w11: arguments `- 3000 w1.py 330000`, 43 s. w13: `- 8500 w1.py`, 8 s. CPU, 4 threads.

### w11.py

```python
# dr.14 as fit_depart_cond.py builds it (20 profile patterns, 30 deg zone x month, ridge .01), fit <= 2018, u, v (and T) ramped in 11-13 km; counts in the target 2019-21. No writes.
import sys
src=open(sys.argv[2],encoding="utf8").read(); exec(src.split("CK=torch.load")[0]); exec("def meas"+src.split("def meas")[1].split("for zn,(a,b) in")[0])
r=np.random.default_rng(5); NF=int(sys.argv[3]); o_=np.flatnonzero(hit&(y>=1991)&(y<=2018)); o_=o_[~locked_mask(lat[o_],lon[o_])]; o_=np.sort(r.choice(o_,NF,False))
Eo=[];Do=[];kp_=[]
for i in range(0,len(o_),20000):
    c=o_[i:i+20000]; e=np.asarray(p['era'][c][:,:3]).astype(np.float32); d=np.asarray(p['obs'][c][:,:3]).astype(np.float32)-e; f=np.isfinite(d).all((1,2))&np.isfinite(e).all((1,2)); Eo.append(e[f].reshape(-1,132)); Do.append(d[f].reshape(-1,132)); kp_.append(c[f])
Eo=np.concatenate(Eo);Do=np.concatenate(Do);io=np.concatenate(kp_); key_=lambda i:np.asarray(TR.depart_key(lat[i],doy[i])).astype(int); ko=key_(io); kn=key_(new)
cm_=lambda x,k:np.stack([np.bincount(k,x[:,j],72) for j in range(x.shape[1])],1)/np.maximum(np.bincount(k,minlength=72),1)[:,None]
mu,sd=Eo.mean(0,dtype=float),Eo.std(0,dtype=float); Z=((Eo-mu)/sd).astype(np.float32); An=Z-cm_(Z,ko)[ko].astype(np.float32); val,vec=np.linalg.eigh((An.T@An/len(An)).astype(float)); PP=vec[:,::-1][:,:20].T; X=<email>; cx=cm_(X,ko); X=X-cx[ko]; Y=Do-cm_(Do,ko)[ko]
W_=np.zeros((6,20,132))
for z in range(6):
    q=ko//12==z
    if q.sum()>1000: S_=X[q].T@X[q]/q.sum(); W_[z]=np.linalg.solve(S_+.01*np.diag(np.diag(S_)),X[q].T@Y[q]/q.sum())
W_[np.ix_([2,3],range(20),88+np.flatnonzero((H>=15000)&(H<=16000)))]=0
ramp=np.clip((H-11000)/2000,0,1); rw=np.concatenate([ramp,ramp,ramp]); 
Et=np.asarray(p['era'][new][:,:3]).astype(np.float32); Ot=np.asarray(p['obs'][new][:,:3]).astype(np.float32); print('fit rows',len(io),'zones',np.bincount(ko//12,minlength=6),'%.0f s'%(time.time()-t0),flush=True)
od=np.argsort(ko,kind='stable'); st_=np.searchsorted(ko[od],np.arange(73)); mD=cm_(Do,ko)
fac=lambda c,top:np.where(H<=top,c,1+(c-1)*np.clip((top+2000-H)/2000,0,1))
fz=lambda uv,tt:np.concatenate([uv,uv,tt]); A0=fz(fac(1.3,16000),fac(1.4,16000)); A1=fz(fac(1.3,10000),fac(1.4,16000)); A2=fz(fac(1.3,10000),fac(1.4,10000)); uv=np.r_[np.ones(88),np.zeros(44)]
A3=fz(fac(1.3,10000),np.ones(44)); V={'ERA5 alone':None,'as trained':(A0,0*rw),'all tied, factor 1':(A2,rw),'all tied, T factor 1 at every height':(A3,rw),'tied, factor on fine part only':'fine'}; NETS=[(n,torch.load('models/rebuild/%s.pt'%n,map_location='cpu',weights_only=True)) for n in ('mr16_base','mr16_base2','mr16_s100','mr33_ftI_noix_lr1_s100')]
box=np.array([[(abs(H[a]-H[b])<=1500) for a in range(44)] for b in range(44)],float); box/=box.sum(1,keepdims=True)
bd={'12-15':BB['12-15'],'15-18':BB['15-18']}
for zn,(a,b) in {'<30':(0,30),'30-60':(30,60),'>60':(60,91)}.items():
    j=np.flatnonzero((al>=a)&(al<b)&np.isfinite(Et).all((1,2))&np.isfinite(Ot).all((1,2))&((st_[1:]-st_[:-1])[kn]>50)); j=np.sort(r.choice(j,min(N,len(j)),False)); bl=st[j]; q=Q[j]; e=Et[j].reshape(-1,132).astype(float); kk=kn[j]
    xe=((e-mu)/sd)@PP.T-cx[kk]; sh=np.einsum('np,nph->nh',xe,W_[kk//12]); pk=od[(st_[kk][:,None]+(np.random.default_rng(2).random((len(j),R))*(st_[kk+1]-st_[kk])[:,None]).astype(int))]
    dr=Do[pk].astype(float); res_sh=np.einsum('nrp,nph->nrh',X[pk].astype(float),W_[kk//12]); on=np.random.default_rng(1).random((len(j),R,1))<.7; ob=Ot[j].astype(float); cm=mD[kk][:,None]
    dt=(ob.reshape(-1,132)-e); ycen=dt-mD[kk]; ev=1-((ycen-sh)**2).mean(0)/(ycen**2).mean(0); print(zn,'cases',len(j),'stations',len(np.unique(bl)),'| departure variance explained 2019-21, 12-15 15-18:',{v:[round(ev[i*44:(i+1)*44][z].mean(),3) for z in bd.values()] for i,v in enumerate('uvT')}); ref=meas(SO[j][:,None],q); show('balloons',ref,bl,ref)
    To=ob[:,2]; un,iv=np.unique(bl,return_inverse=True); lo_q=np.stack([np.quantile(To[iv==i],.1,0) if (iv==i).sum()>=10 else np.full(44,np.nan) for i in range(len(un))])[iv]; hi_q=np.stack([np.quantile(To[iv==i],.9,0) if (iv==i).sum()>=10 else np.full(44,np.nan) for i in range(len(un))])[iv]; m=np.isfinite(lo_q).all(1)
    tb=lambda T:' '.join('cold %.3f warm %.3f'%(np.maximum(lo_q[m][:,None]-T[m],0)[...,z].mean(),np.maximum(T[m]-hi_q[m][:,None],0)[...,z].mean()) for z in bd.values()); sdT=lambda T:np.array([np.sqrt(((T-np.stack([T[iv==i].mean((0,1)) for i in range(len(un))])[iv][:,None])**2).mean((0,1)))[z].mean() for z in bd.values()]); so_=sdT(To[:,None]); mT=lambda T:[round(float((T.mean(1)-To)[:,z].mean()),2) for z in bd.values()]
    ds=lambda w:np.hypot(*np.moveaxis(np.diff(w,axis=-1),-2,0)); g=(H[1:]>=11000)&(H[1:]<=13500); g2=H[1:]>13500; w0=ds(ob[:,None,:2]); print('      T balloons beyond own q10, q90:',tb(To[:,None]),'| wind step between levels 11-13.5 %.2f above %.2f m/s'%(w0[...,g].mean(),w0[...,g2].mean()))
    xc=np.array(FC[fr[new[j]]]); L=[(n,None) for n in V]+NETS
    for n,c in L:
        if c is not None:
            S=Sampler(c,device='cpu'); x=xc[:,[names.index(v) for v in c['members'][0]['cond_names']]]; torch.manual_seed(7); t_=np.concatenate([S(np.repeat(x[i:i+250],R,0))[:,:132].astype(np.float32) for i in range(0,len(x),250)]).reshape(len(j),R,3,44).cumsum(-1).astype(float)
        else:
            fw=V[n]
            if fw is None: dd=np.zeros((len(j),1,132)); o1=1
            elif fw=='fine':
                an=(dr-rw*res_sh-cm).reshape(len(j),R,3,44); sm=<email>; hh=(H>=11000); a2=an*A1.reshape(3,44); k_=np.clip((H-10000)/2000,0,1); a3=sm+(an-sm)*np.array([1.3,1.3,1.4])[:,None]; an=a2*(1-k_)+a3*k_; dd=cm+an.reshape(len(j),R,132)+(rw*sh)[:,None]; o1=on
            else: fa,w=fw; dd=cm+(dr-w*res_sh-cm)*fa+(w*sh)[:,None]; o1=on
            t_=(e[:,None]+dd*o1).reshape(len(j),-1,3,44)
        show(n,meas(np.hypot(t_[:,:,0],t_[:,:,1])[...,hi],q),bl,ref); w1_=ds(t_[:,:,:2]); print('      T',tb(t_[:,:,2]),'mean T minus balloon',mT(t_[:,:,2]),'sd ratio %.3f %.3f'%tuple(sdT(t_[:,:,2])/so_),'| wind step ratio 11-13.5 %.3f above %.3f'%(w1_[...,g].mean()/w0[...,g].mean(),w1_[...,g2].mean()/w0[...,g2].mean()),flush=True)
print('%.0f s'%(time.time()-t0))
```

### w13.py

```python
# net vs ERA5 on the same balloon rows north of 60 N, 2005-2021: year, winter, T gap, station. No writes.
import sys
exec(open(sys.argv[2],encoding='utf8').read().split("new=np.flatnonzero(hit&(y>=2019)")[0])
CK=torch.load('models/rebuild/mr16_base.pt',map_location='cpu',weights_only=True); k0=CK['members'][0]; S=Sampler(CK,device='cpu'); ci=[names.index(c) for c in k0['cond_names']]
print('net inputs that change with the day:',[c for c in k0['cond_names'] if c in ('year','oni','wwv','qbo30','qbo50','vf50','eesc','ad','nao','pna','rmm1','rmm2','am','hour')],'years in pairs',y.min(),y.max())
a=np.flatnonzero(hit&(lat>=60)&(y>=2005)&(y<=2021)); a=a[~locked_mask(lat[a],lon[a])]
# equal rows from every year
a=np.sort(np.concatenate([rng.choice(a[y[a]==k],min(N//17,(y[a]==k).sum()),False) for k in range(2005,2022)]))
E=np.asarray(p['era'][a]).astype(np.float32); O=np.asarray(p['obs'][a]).astype(np.float32); g=np.isfinite(E).all((1,2)); a,E,O=a[g],E[g],O[g]; st=pt[a]
sp=lambda x:np.hypot(x[...,0,:],x[...,1,:])
x=np.array(FC[fr[a]])[:,ci]; nt=sp(np.concatenate([S(np.repeat(x[i:i+250],M,0))[:,:88].astype(np.float32) for i in range(0,len(a),250)]).reshape(len(a),M,2,NH).cumsum(-1)); er=sp(E[:,:2])
b=[(H>=12000)&(H<15000),H>=15000]; f=lambda v:np.stack([v[...,z].mean(-1) for z in b],-1); en=f(er); nn=f(nt)
wO=np.isfinite(O[:,:2][...,hi]).all((1,2)); tO=np.isfinite(O[:,2]).all(1); W=np.isin(mon[a],[12,1,2]); Y=y[a]; vf=x[:,k0['cond_names'].index('vf50')] if 'vf50' in k0['cond_names'] else np.zeros(len(a))
print('rows',len(a),'stations',len(np.unique(st)),'T complete share per year',{int(k):round(float(tO[(Y==k)&wO].mean()),2) for k in np.unique(Y)})
def line(n,g):
    if g.sum()<80: return print('%-34s n %d'%(n,g.sum()))
    m=nn[g].mean(1); d=m-en[g]; u,iv=np.unique(st[g],return_inverse=True); bs=[]
    for i in range(200): w=np.random.default_rng(i).multinomial(len(u),np.ones(len(u))/len(u))[iv]; bs.append((d*w[:,None]).sum(0)/w.sum())
    lo_,hi_=np.quantile(bs,[.025,.975],0); q=lambda v:np.quantile(v.reshape(-1,2),.9,0)
    print('%-34s n %4d st %3d mean ERA5 %4.1f|%4.1f net-ERA5 %+.2f [%+.2f,%+.2f] | %+.2f [%+.2f,%+.2f]  q90 ERA5 %4.1f|%4.1f net %4.1f|%4.1f'%(n,g.sum(),len(u),*en[g].mean(0),d[:,0].mean(),lo_[0],hi_[0],d[:,1].mean(),lo_[1],hi_[1],*q(en[g]),*q(nn[g])),flush=True)
for w,wn in ((W,'winter'),(~W,'not winter')):
    for a0,a1 in ((2005,2009),(2010,2014),(2015,2018),(2019,2021)):
        z=w&(Y>=a0)&(Y<=a1); line('%s %d-%d all'%(wn,a0,a1),z); line('   wind whole, T whole',z&wO&tO); line('   wind whole, T gap',z&wO&~tO); line('   wind gap above 12 km',z&~wO)
for k in range(2015,2022): line('winter months of %d'%k,W&(Y==k))
q=np.quantile(vf[W],[1/3,2/3])
for n,g in (('winter vf50 low',vf<=q[0]),('winter vf50 mid',(vf>q[0])&(vf<=q[1])),('winter vf50 high',vf>q[1])): line(n+' <=2018',W&g&(Y<=2018)); line(n+' 2019-21',W&g&(Y>=2019))
# same station, same winter flag: T gap minus T whole, 2019-21 and before
for a0,a1 in ((2005,2018),(2019,2021)):
    z=wO&(Y>=a0)&(Y<=a1); o=[]
    for s_ in np.unique(st[z]):
        for w in (0,1):
            r=z&(st==s_)&(W==w); A,B_=r&~tO,r&tO
            if A.sum()>=3 and B_.sum()>=3: o.append((((nn[A].mean(1)-en[A]).mean(0)-(nn[B_].mean(1)-en[B_]).mean(0)),min(A.sum(),B_.sum())))
    if o: print('same station and season, (T gap) - (T whole) of net-ERA5, %d-%d: pairs %d'%(a0,a1,len(o)),np.round(np.average([v for v,_ in o],axis=0,weights=[c for _,c in o]),2))
print('%.0f s'%(time.time()-t0))
```
