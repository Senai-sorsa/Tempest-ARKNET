# Answer to task_019

answered 2026-12-25 07:25; check it before use

# 1. Answer
1. **Tropical T: no new arm.** At 15-18 km the target's excess is factor 1.4 (.06 K each side), old bank (.01 cold, .04 warm), missing mean on the 30 % rows (.045, warm side only) and a leftover of .06 that stays even with the station's own departures. The siteT10 bank and the fine-tune's x1 above 12 km already remove what can be removed; the best remaining fix only moves the excess from warm to cold.
2. **One base net:** always start from `mr33_lx6_lw3` (siteT10 bank, both layer losses). Add the `rtf12` wind and `nd64` if they pass, in ONE stacked training. Leave `bsd1000` out unless `rtf12` passed too. No daily indices belongs to the fine-tune. `rtf12`'s files cannot be used with siteT10 as they are.
3. **Main risk:** the fine-tune sets T at all heights and u, v below 11 km from its own target. A base net can pass its rule on things the final model never inherits.

# 2. Evidence
## Q1. Tropical T, 2019-21, within 30 deg, 6000 complete balloons, 124 stations, holdout masked
Excess = K beyond the station's own q10 / q90, minus the balloons' own (12-15 km .08 / .09; 15-18 km .11 / .14). Ranges: 95 %, stations resampled. "Step" = 500 m T step, station mean out, over the balloons'. "p18" = spread of p18 over cases against the balloons' (NOT Main's error over spread).

| target or net | 12-15 cold / warm | step | 15-18 cold / warm | mean bias | step | T link | p18 |
|---|---|---|---|---|---|---|---|
| balloons | 0 / 0 | 1 | 0 / 0 | 0 | 1 | -.35 | 1 |
| ERA5 alone | +.03 / +.06 | .64 | -.09 / +.11 | +1.40 | .34 | -.38 | .99 |
| A base target as trained | +.18 / +.23 | 1.20 | +.11 [.09, .12] / +.21 [.18, .24] | +.60 | 1.06 | +.09 | 1.50 |
| B: A, factor 1 above 12 km | +.11 / +.16 | .98 | +.05 / +.15 | +.60 | .87 | +.02 | 1.38 |
| F: own-station departure x1, every row | +.01 / +.02 | 1.01 | +.06 / +.06 | +.10 | 1.02 | -.29 | 1.06 |
| G: siteT10 bank, base keys | +.09 / +.13 | 1.14 | +.08 / +.16 | +.48 | 1.01 | -.25 | 1.14 |
| H: siteT10, factor 1 (= arm I's T target) | +.06 / +.10 | .94 | +.03 / +.11 | +.48 | .83 | -.29 | 1.10 |
| I: H, cell mean also on the 30 % | +.06 / +.10 | .94 | +.05 / +.06 | +.09 | .83 | -.28 | 1.10 |
| J: I, random part x.7 | +.04 / +.08 | .81 | .00 / +.01 | +.09 | .64 | -.31 | 1.07 |
| net `mr16_base` | +.14 / +.15 | 1.19 | +.11 / +.17 | +.36 | 1.08 | +.05 | 1.52 |
| net `mr33_siteT10_lw3` | +.11 / +.10 | 1.13 | +.10 / +.13 | +.24 | 1.05 | -.39 | 1.13 |
| net arm I s100 (s200 the same) | +.09 / +.09 | .95 | +.07 [.05, .08] / +.09 [.06, .12] | +.23 | .86 | -.38 | 1.13 |

**The split, paired on the same cases (K):**
| part | 12-15 cold | 12-15 warm | 15-18 cold | 15-18 warm |
|---|---|---|---|---|
| factor 1.4 (A - B) | .071 [.067, .076] | .071 [.068, .076] | .062 [.058, .065] | .063 [.060, .066] |
| old bank against siteT10 (B - H) | .048 [.042, .055] | .059 [.054, .065] | .012 [.007, .016] | .040 [.033, .046] |
| no departure on 30 % of rows (H - I) | .003 | -.002 | -.013 [-.016, -.011] | .045 [.041, .050] |
| zone wide instead of own station (I - F) | .053 [.012, .112] | .085 [.005, .189] | -.010 [-.025, .005] | .003 [-.014, .025] |
| left with own-station departures (F - balloons) | .005 | .017 | .058 [.046, .071] | .060 [.050, .071] |

The order matters a little: each part is taken after the one above it. The columns add up to A within .01.
- 12-15 km: factor, bank and fixed station offsets. The last is mostly out of reach: the net gets no station identity.
- 15-18 km leftover (.06 / .06): the real departure is negatively tied to ERA5's own anomaly (2 cov = -.33 K2, variance ERA5 4.96, departure 4.68, balloons 9.31); a random day cannot carry that.

**1.2 iss.07 and p18.** The bank drives both, not the factor and not the 30 % rows. Old to siteT10: link +.09 -> -.25, p18 1.50 -> 1.14. Factor 1.4 -> 1: link +.09 -> +.02, p18 1.50 -> 1.38. Rows without a departure: no change in either. In the departure alone, within 30 deg, siteT10 cuts the column-mean T spread to .43 of today and the link from +.57 to +.21. This agrees with T27 (x1 everywhere was the wrong shape) and dr.22 / dr.23, and needs no new test.

**1.3 The one candidate, tested before proposing it, and dropped.** Give the 30 % rows the tropical cell-mean T above 12 km (ramp 10-12 km). As a test I moved the finished nets by the change in the target mean (bank through 2018, scored on 2019-21):

| net, 15-18 km | cold excess | warm excess | fair CRPS of T |
|---|---|---|---|
| `mr33_siteT10_lw3` | +.057 [.053, .060] | -.046 [-.050, -.042] | -1.60 % [-2.14, -1.03] |
| arm I s100 | +.053 [.049, .056] | -.042 [-.046, -.038] | -1.60 % [-2.15, -1.04] |
| arm I s200 | +.053 [.049, .056] | -.042 [-.047, -.039] | -1.69 % [-2.28, -1.13] |

As a tail fix it fails: the cold side gains more excess than the warm side loses. The nets are already less warm than their target (+.23 against +.48), so the shift overshoots at 16.5 km, where arm I is already -.29 K; the warm bias that is left sits at 17-18 km (+.15, +.55, +.58). It does look like a real mean gain in CRPS. If Main wants that gain it is a separate mean question with its own rule (section 4), not the cure for this packet. Shrinking the random part (J) is refused: step .83 -> .64.

## Q2.1 Who touches what
Spread of the drawn departure as a ratio to `mr16_base`: level sd / 500 m step sd, u and v, real `depart_tables` with the real banks (30-60 deg; the other belts agree within .03):

| arm | 1-3 km | 3-6 | 6-9 | 9-10.5 | 10.5-12 | 12-15 | 15-18 |
|---|---|---|---|---|---|---|---|
| `bsd1000` | .97/.92 | 1.00/.82 | 1.04/.83 | 1.03/.82 | 1.01/.81 | .98/**.80** | .99/**.85** |
| `rtf12` | 1/1 | 1/1 | 1/1 | 1/1 | .95/1.01 | .89/1.00 | .96/1.07 |
| both, zmax u, v = 10 km | .97/.92 | 1.00/.82 | 1.04/.83 | 1.03/.82 | .94/.89 | .89/.99 | .96/1.07 |
| both, zmax u, v = 16 km | .97/.92 | 1.00/.82 | 1.04/.83 | 1.03/.82 | 1.06/.90 | **1.09**/1.03 | **1.10**/1.10 |

(`rtf12`'s regression shift is not in this table: it is the drawn part only.)
- **bsd1000 x rtf12: they fight for u, v from 10 km up, and the zmax key decides.** With `rtf12`'s `depart_scale_zmax {u, v = 10000}` there is no fight: `bsd1000` acts below 10 km, `rtf12` above 12, a mixed band between. With `bsd1000`'s 16000 the broad factor 1.5 comes back and undoes the cut (.89 -> 1.09). T: no clash, `rtf12` leaves T alone.
- **bsd1000 alone lowers the wind step above 12 km by 15-20 %**, where Main's own count says the target is already at .77-.84 of the balloons. Its rule guards shear at 3-6 km only.
- **bsd1000 x siteT10:** same T rows, all heights. T step falls to .71-.82 of today from 6 km up in every belt.
- **bsd1000 x layer cross loss:** overlap at u 5-12 and T 1-5 km (`LAYER_CROSS`, train.py:511): the loss scores the layer means whose spread `bsd1000` widens (column T spread of the departure +11 / +13 / +13 % by belt).
- **rtf12 x layer cross loss:** overlap only at u 10-12 km. **rtf12 x siteT10:** different variables, but the same bank file, see below.
- **nd64** touches every row and height, adds no key conflict. Its verdict was set on the old bank; siteT10 has less broad T spread, so the count of weak directions must be read again on the stack.
- **No daily indices:** fine-tune inputs only (`ignore_inputs`); no overlap in the base net.

**File block.** `load_depart_cond` refuses any bank but its own (train.py:582-589), and `fit_depart_cond.py` stops on siteT10, because it demands the same rows and the same departures as the pairs file (163,490 rows against 200,000; T replaced). All siteT10 rows are found again by their u, v in the old bank (1.0000 matched), but NOT in the same order. Two ways:
 (a) merge: siteT10 with u, v taken from `_rw12f` by matched row, table W kept, new sha. The wind cell mean then moves by .12 m/s rms (largest .63) at 15-18 km in the tropics, 0 elsewhere, because siteT10 dropped the tropical soundings before 2010;
 (b) **better:** let the fit script take a row list, fit u, v on the siteT10 rows, write siteT10's T unchanged. The cell means then stay exact.

## Q2.2 Smallest set of trainings
Real times (`data/kit/runs.jsonl`): base 1542-1752 s = 26-29 min; fine-tune arms I / J 1138-1160 s = 19 min. The three open trainings are already queued and are not counted.
S = siteT10 + layer loss .3 + cross loss .6, seed 0 (= `mr33_lx6_lw3`, exists).

| rtf12 | nd64 | bsd1000 | base net to train | cost to a two-seed fine-tune |
|---|---|---|---|---|
| fail | fail | any | none: use S; arm I stays the form | 0 |
| pass | fail | fail | S + rtf12 | 1 base + 2 ft, about 65 min |
| fail | pass | any | S + nd64 | about 65 min |
| pass | pass | fail | S + rtf12 + nd64 | about 65 min |
| pass | fail | pass | S + rtf12 + bsd1000 with zmax u, v 10 km, T 16 km | about 65 min |
| pass | pass | pass | all three, same zmax | about 65 min |

- `rtf12` fail and `bsd1000` pass: leave `bsd1000` out, since alone it cuts the wind step above 12 km and that part does reach the final model.
- If the stack misses: take out one change and train once more (+26-29 min, then its fine-tunes), in this order: `bsd1000`, `nd64`, `rtf12`. Not a full grid.
- A second base seed (+26-29 min, +19 min for one fine-tune) only for the stack that passed. The seed 100 base runs after single passes can be dropped: the stack is the net that counts. That changes rules already written in dr.14 and mr.84, so it is Main's decision, to be logged before the verdicts are read.

## Q2.3 Attack: passes every single rule, worse final model
1. **The gain is overwritten.** Arms I and J anchor only u, v from 11 km. T step (2019-21, over balloons, whole step with its mean) after the fine-tune goes to the fine-tune's own target, not the base net's:

| belt, height | base net | fine-tune target | arm I net |
|---|---|---|---|
| under 30, 15-18 km | 1.02 | .93 | .95 |
| 30-60, 12-15 km | 1.00 | .90 | .89 |
| 30-60, 15-18 km | .97 | .81 | .81 |
| over 60, 12-15 km | 1.08 | .82 | .87 |
| over 60, 15-18 km | 1.03 | .78 | .86 |

 So two thirds or more of the way in each. `bsd1000`'s low-Ri gain at 3-6 km rests on T and on u, v below the seam, both unanchored. Forecast: most of it is gone after the fine-tune. I did NOT show this for wind at 3-6 km: there base net and arm I both sit near 1.0, so the step cannot tell them apart. Step 2 of the dr.40 rule is the real test.
2. **The harm is kept.** u, v above 11 km come from the base net. `bsd1000`'s smoother wind there is the part that survives.
3. **Wrong reference.** All three verdicts are against `mr16_base` on the old bank; the stack must be read against `mr33_lx6_lw3`.
4. **Small losses add up.** Each rule allows up to 1 % per cell. Three passes at +.7 % on strong wind 12-18 km give about +2 %, and arm J already failed there at +1.50 % [.18, 2.81].
5. **Seed luck.** `mr16_base` and `mr16_base2` differ by .025 in wind excess and .07 in the T link; a rule asking .05 is two seed gaps, not ten.
6. **Polar p18** is 1.06-1.08 against 1.10 with no room. It is not inherited from the base (T unanchored), so no base verdict protects it.

# 3. What could make it wrong
- The shift test moves the output; a net trained on target I may answer differently, mostly at 16.5 km.
- 124 tropical stations; 12-15 km ranges for the station part are wide ([.005, .189]).
- The departures here are random draws, 8 per case, seeds fixed; parts under .01 K mean nothing.
- "Whole T step" in the attack table includes the mean gradient, so below 10 km it is about 1.0 for everything and says nothing there.
- **Not checked:** low Ri after a fine-tune from `bsd1000_base` (no such net yet); wind excess above q90 for the merged bank; the regression shift inside the Q2 spread table; nd64 on siteT10; DEV; T tails outside the tropics; whether the CRPS gain of the shift holds by season (bias of arm I at 15-18 km: +.28 / +.33 / +.14 / +.17 for DJF / MAM / JJA / SON).
- Side note, no action: gaps in the fine-tune target as a cause of smooth members at 12-18 km are ruled out, since the anchor replaces u, v there. `fill_flags` marks only about half of the 5-12 km gaps, so do not build a mask on it.

# 4. Next experiment, rule first
**Step 0 (CPU, no training): the wind fit on the siteT10 rows (way b).** PASS: siteT10's T, RH, rows and order unchanged bit for bit; u, v cell means kept to 1e-3 m/s; fit through 2018; Main's wind-tail count on the new bank within .02 m/s of the `_rw12f` result at 30-60 and over 60 deg, and the tropical excess at least .05 lower than siteT10's own wind.

**Step 1: `stack_base`, once, after the three verdicts, from the table above.** Raw, 2019-21, against `mr33_lx6_lw3`, seed 0, all lines needed:
1. each change that is in keeps at least half of the gain it showed alone (own reader, range below 0);
2. members' T link within 30 deg not more than .08 weaker (the seed gap); the v-T tie of the cross loss not lower by more than its seed gap;
3. wind step above 13.5 km not lower than the reference by more than .02 in any belt;
4. no cell over 1 % worse with a range clear of 0, AND strong wind 12-18 km at most +.5 % as a point value (stops small losses adding up).

**Step 2: arm J's recipe from it, seeds 100 and 200,** against arm I same seed, under the s1.145 rule: strong wind 12-18 km not over 1 % worse, polar p18 at most 1.10, v-T tie regained. This is the verdict that counts; a base pass alone changes nothing.
Forecast: with `rtf12` in, strong wind falls under the line (55 %); `bsd1000`'s low-Ri gain after the fine-tune under a third of its base gain (70 %); nd64 misses its own rule (75 %).
Drop the stack if Step 2 fails on both seeds: arm I on `mr33_siteT10_lw3` is then the final form.

**Optional, not advised now:** the tropical mean on the 30 % rows. Data side: add the cell mean (ramp 10-12 km) to T of the ERA5 rows within 30 deg and take it out of the bank there; equal to target I only where the T factor is 1. Rule if ever run: T CRPS 15-18 km within 30 deg at least .8 % better with a clear range, T<q10 there not over 1 % worse, T link and p18 as now. I expect the cold line to miss.

# 5. Scripts (CPU, 4 threads, 10-53 s each, no writes)
Run: `python -W ignore FILE 6000 w1.py 0,30` for w16 / w17, `python FILE` for q2 / q3, `python q4.py 4000 w1.py`. w16, w17 and q4 use only the part of w1 above `sp=lambda`.

### w1.py (loading part)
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

```

### w16.py
```python
# task_019 Q1: tropical T above 12 km, parts of the training target, 2019-21, within 30 deg. No writes.
import sys
src=open(sys.argv[2],encoding='utf8').read(); exec(src.split("sp=lambda")[0])
ZN=(0,30) if len(sys.argv)<4 else tuple(map(int,sys.argv[3].split(',')))
R=8; G0,RD=9.80665,287.05; L={'12-15':(H>=12000)&(H<15000),'15-18':H>=15000}
O=np.asarray(p['obs'][new][:,2]).astype(float); Er=np.asarray(p['era'][new][:,:3]).astype(float); al=np.abs(lat[new]); st=pt[new]
g=np.isfinite(O).all(1)&np.isfinite(Er).all((1,2))&(al>=ZN[0])&(al<ZN[1]); new,O,Er,al,st=[a[g] for a in (new,O,Er,al,st)]
u,c=np.unique(st,return_counts=True); g=np.isin(st,u[c>=60]); new,O,Er,st=[a[g] for a in (new,O,Er,st)]
if len(new)>N: j=np.sort(rng.choice(len(new),N,False)); new,O,Er,st=[a[j] for a in (new,O,Er,st)]
u,c=np.unique(st,return_counts=True); g=np.isin(st,u[c>=20]); new,O,Er,st=[a[g] for a in (new,O,Er,st)]; un,iv=np.unique(st,return_inverse=True); n=len(new); ns=len(un); Et=Er[:,2]
print('zone',ZN,'cases',n,'stations',ns,'%.0f s'%(time.time()-t0),flush=True)
q10=np.stack([np.quantile(O[iv==i],.1,0) for i in range(ns)])[iv]; q90=np.stack([np.quantile(O[iv==i],.9,0) for i in range(ns)])[iv]
cfg=torch.load('models/rebuild/mr16_base.pt',map_location='cpu',weights_only=True)['members'][0]; ts=cfg['norm']['ts'].numpy().astype(float); cfg=cfg['cfg']; ft_=torch.load('models/rebuild/mr33_ftI_noix_lr1_s100.pt',map_location='cpu',weights_only=True)['members'][0]['cfg']
def tab(c,bank,vs=None,zmax=None,zmin=None): 
    return TR.depart_tables('data/train/depart_bank_le2018%s.npz'%bank,['u','v','T'],ts,lat[new],doy[new],179,vs or c['depart_var_scale'],None,False,c['depart_var_zmin'],True,c['depart_scale_zmax'] if zmax is None else zmax,{},c['depart_scale_zmin'],c['depart_scale_smooth'],{},{},[],[],0.,{})
def draw(d,every=False):
    r=np.random.default_rng(2); k=d['key']; e=d['bank'][d['start'][k][:,None]+(r.random((n,R))*d['cnt'][k][:,None]).astype(int),88:132].astype(float)*ts[88:132]; e=e.cumsum(-1)
    m=np.zeros((n,44)); 
    for kk in np.unique(k): m[k==kk]=(d['bank'][d['start'][kk]:d['start'][kk]+d['cnt'][kk],88:132].astype(float).mean(0)*ts[88:132]).cumsum()
    return e,m[:,None]
on=np.random.default_rng(1).random((n,R,1))<.7
old=np.flatnonzero(hit&(y>=2005)&(y<=2018)&np.isin(pt,un)); 
if len(old)>60000: old=np.sort(rng.choice(old,60000,False))
Do=np.concatenate([np.asarray(p['obs'][old[i:i+20000]][:,2]).astype(float)-p['era'][old[i:i+20000]][:,2] for i in range(0,len(old),20000)]); g=np.isfinite(Do).all(1); old,Do=old[g],Do[g]; so=np.searchsorted(un,pt[old]); cs=np.bincount(so,minlength=ns); sm=np.stack([Do[so==i].mean(0) if cs[i]>=20 else np.full(44,np.nan) for i in range(ns)]); oo=np.argsort(so,kind='stable'); s0=np.r_[0,np.cumsum(cs)[:-1]]
print('old own-station soundings, stations with 20 or more',(cs>=20).sum(),'%.0f s'%(time.time()-t0),flush=True)
has=(cs>=20)[iv]; pick=oo[(s0[iv][:,None]+(np.random.default_rng(2).random((n,R))*cs[iv][:,None]).astype(int)).clip(0,len(oo)-1)]; own=Do[pk] if False else Do[pick]; own[~has]=np.nan
hr=np.clip((H-10000)/2000,0,1)
nets={}
for nn in ('mr16_base','mr16_base2','mr33_siteT10_lw3','mr33_ftI_noix_lr1_s100','mr33_ftI_noix_lr1_s200'):
    CK=torch.load('models/rebuild/%s.pt'%nn,map_location='cpu',weights_only=True); S=Sampler(CK,device='cpu'); x=np.array(FC[fr[new]])[:,[names.index(v) for v in CK['members'][0]['cond_names']]]; torch.manual_seed(7)
    nets[nn]=np.concatenate([S(np.repeat(x[i:i+250],R,0))[:,88:132].astype(np.float32) for i in range(0,n,250)]).reshape(n,R,44).cumsum(-1).astype(float)
nm=nets['mr16_base'].mean(1); print('nets %.0f s'%(time.time()-t0),flush=True)
E3=Et[:,None]; a0,m0=draw(tab(cfg,'')); a1,m1=draw(tab(cfg,'',zmax=10000.)); s4,ms=draw(tab(cfg,'_siteT10')); s1,_=draw(tab(cfg,'_siteT10',zmax=10000.)); f1,mf=draw(tab(ft_,'_siteT10')); f0,mf0=draw(tab(ft_,''))
smv=sm[iv][:,None]
V={'balloons':O[:,None],'ERA5 alone':E3,
 'A base target as trained':E3+a0*on,'B A, factor 1 above 12 km':E3+a1*on,'C A, departure on every row':E3+a0,'D A, mean offset on the other 30 %':E3+np.where(on,a0,m0),
 'E A, station mean for cell mean':E3+(a0-m0+smv)*on,'E0 ERA5 + cell mean only':E3+m0,'E1 ERA5 + station mean only':E3+smv,'F own station random day x1, every row':E3+own,
 'G siteT10 bank as trained':E3+s4*on,'H siteT10, factor 1 above 12':E3+s1*on,'I H + mean on the 30 %':E3+np.where(on,s1,ms),
 'J I, random part x.7 above 12':E3+ms+(np.where(on,s1,ms)-ms)*(1-.3*hr),'K fine-tune arm I target':E3+f1*on,'K0 same, old bank':E3+f0*on,**{'net '+k:v for k,v in nets.items()}}
def cc(T):
    d=T-nm[:,None]; d=d-np.stack([np.nanmean(d[iv==i],(0,1)) if np.isfinite(d[iv==i]).any() else np.zeros(44) for i in range(ns)])[iv][:,None]; d=d[np.isfinite(d).all((1,2))].reshape(-1,44); return np.corrcoef(d.T),d
def link(C): a=(H>=5000)&(H<=10000); b=(H>=12500)&(H<=17000); m=lambda p_,q_:C[p_][:,q_].mean(); return m(a,b)/np.sqrt(m(a,a)*m(b,b))
j18=(H>=1000)&(H<=18000); f18=lambda T:np.exp(-G0/RD*np.trapezoid(1/T[...,j18],H[j18],axis=-1))
def sta(x): return x-np.stack([np.nanmean(x[iv==i],(0,1)) for i in range(ns)])[iv][:,None]
def boot(d):
    f=np.isfinite(d); a=np.bincount(iv[f],d[f],ns); b=np.bincount(iv[f],minlength=ns); k=np.random.default_rng(4).integers(0,ns,(400,ns)); return a.sum()/b.sum(),*np.quantile(a[k].sum(1)/b[k].sum(1),[.025,.975])
co=np.maximum(q10[:,None]-O[:,None],0); wa=np.maximum(O[:,None]-q90[:,None],0)
rms=lambda x:np.sqrt(np.nanmean(x**2,(0,1))); so_=rms(sta(O[:,None])); dz=np.diff(H); hm=H[1:]; so2=rms(sta(np.diff(O[:,None],axis=-1))); p8=f18(O[:,None]); s8=np.sqrt(np.nanmean(sta(p8[...,None])**2))
for k,T in V.items():
    s=[]
    for l,b in L.items():
        cx=np.maximum(q10[:,None]-T,0); wx=np.maximum(T-q90[:,None],0); a=boot((cx.mean(1)-co[:,0])[:,b].mean(1)); w=boot((wx.mean(1)-wa[:,0])[:,b].mean(1)); hb=b[1:]
        s.append('%s cold %.2f %+.2f[%+.2f,%+.2f] warm %.2f %+.2f[%+.2f,%+.2f] bias %+.2f sd %.2f step %.2f'%(l,np.nanmean(cx[...,b]),*a,np.nanmean(wx[...,b]),*w,np.nanmean((np.nanmean(T,1)-O)[:,b]),(rms(sta(T))/so_)[b].mean(),(rms(sta(np.diff(T,axis=-1)))/so2)[hb].mean()))
    C,_=cc(T); print('%-40s'%k,' | '.join(s),'| link %+.2f'%link(C),'| p18 sd ratio %.2f mean diff %.2f sd'%(np.sqrt(np.nanmean(sta(f18(T)[...,None])**2))/s8,np.nanmean(np.nanmean(f18(T),1)-p8[:,0])/s8),flush=True)
de=(O-Et)[:,None]; ea=sta(E3)[:,0]; da=sta(de)[:,0]
for l,b in L.items(): print(l,'station anomalies: var balloon %.2f ERA5 %.2f departure %.2f 2cov %.2f | drawn anomalies: bank x1.4 %.2f, x1 %.2f, siteT10 x1 %.2f, own station %.2f | real departure about station mean, all levels'%(*[float(x[b].mean()) for x in ((sta(O[:,None])**2).mean((0,1)),(ea**2).mean(0),(da**2).mean(0),2*(ea*da).mean(0))],*[float(np.nanmean((x-np.nanmean(x,(0,1)))[...,b]**2)) for x in (a0,a1,s1,own-smv)]))
print('%.0f s'%(time.time()-t0))

```

### w17.py = w16.py up to the line before V={, then:
```python
# paired size of each part, per-level bias, and the nets shifted by the target change
dE=dict(A=E3+a0*on,B=E3+a1*on,G=E3+s4*on,H=E3+s1*on,I=E3+np.where(on,s1,ms),F=E3+own)
def ex(T): return {(l,q):x[...,b].mean((1,2)) for l,b in L.items() for q,x in (('cold',np.maximum(q10[:,None]-T,0)),('warm',np.maximum(T-q90[:,None],0)))}
X={k:ex(T) for k,T in dE.items()}; X['O']=ex(O[:,None])
def boot(d):
    f=np.isfinite(d); a=np.bincount(iv[f],d[f],ns); b=np.bincount(iv[f],minlength=ns); k=np.random.default_rng(4).integers(0,ns,(400,ns)); return '%+.3f [%+.3f, %+.3f]'%(a.sum()/b.sum(),*np.quantile(a[k].sum(1)/b[k].sum(1),[.025,.975]))
for nm_,a,b in (('factor 1.4 (A-B)','A','B'),('old bank against siteT10 (B-H)','B','H'),('missing mean on 30 % (H-I)','H','I'),('zone random day against own station (I-F)','I','F'),('left with own station (F-balloon)','F','O')):
    print('%-44s'%nm_,' | '.join('%s %s %s'%(*k,boot(X[a][k]-X[b][k])) for k in X['A']),flush=True)
z=np.flatnonzero(H>=12000); print('heights',H[z].astype(int)); pr=lambda n_,v:print('  %-34s'%n_,np.round(v[z],2))
bi=lambda T:np.nanmean(np.nanmean(T,1)-O,0)
pr('ERA5 minus balloon',bi(E3)); pr('target G/H minus balloon',bi(dE['H'])); pr('target I minus balloon',bi(dE['I']))
for k,v in nets.items(): pr('net '+k,bi(v))
mo=mon[new]
for ss,mm in {'DJF':(12,1,2),'MAM':(3,4,5),'JJA':(6,7,8),'SON':(9,10,11)}.items():
    w=np.isin(mo,mm); b=L['15-18']; print(ss,'bias 15-18: ERA5 %+.2f target H %+.2f I %+.2f net ftI %+.2f'%tuple(float(np.nanmean((np.nanmean(T,1)-O)[w][:,b])) for T in (E3,dE['H'],dE['I'],nets['mr33_ftI_noix_lr1_s100'])))
sh=.3*ms*np.clip((H-10000)/2000,0,1)   # expected change of the target mean
crps=lambda T:np.abs(T-O[:,None]).mean(1)-.5*np.abs(T[:,:,None]-T[:,None]).mean((1,2))*R/(R-1)
for k in ('mr33_siteT10_lw3','mr33_ftI_noix_lr1_s100','mr33_ftI_noix_lr1_s200'):
    a,b=nets[k],nets[k]+sh; xa,xb=ex(a),ex(b); ca,cb=crps(a),crps(b); print(k,'shifted by the 30 % mean:',' | '.join('%s %s %s'%(*q,boot(xb[q]-xa[q])) for q in xa),'| fair CRPS change, % of mean:',{l:boot((cb-ca)[:,q].mean(1)/ca[:,q].mean()*100) for l,q in L.items()},flush=True)
print('%.0f s'%(time.time()-t0))

```

### q2.py
```python
# task_019 Q2: spread of the drawn u, v, T departure by height for the base arms and their stacks, ratio to mr16_base. No writes.
import sys,numpy as np,torch,time
sys.path[:0]=['.']; t0=time.time()
from tempest.generator import train as TR
H=np.asarray(TR.HEIGHTS,float); NH=44
k=torch.load('models/rebuild/mr16_base.pt',map_location='cpu',weights_only=True)['members'][0]; c=k['cfg']; ts=k['norm']['ts'].numpy().astype(float); D0=dict(c['depart_var_scale']); print('mr16_base keys',D0,c['depart_scale_zmax'],c['depart_scale_smooth'],c['depart_scale_zmin'],c['depart_var_zmin'])
S1={v:1000. for v in 'uvT'}; V1=dict(u=1.5,v=1.5,T=1.6); Z10=dict(u=1e4,v=1e4,T=16e3)
A={'mr16_base':('',D0,16e3,{}),'bsd1000':('',V1,16e3,S1),'rtf12':('_rw12f',D0,Z10,{}),'bsd+rtf, zmax u,v 10 km':('_rw12f',V1,Z10,S1),'bsd+rtf, zmax u,v 16 km':('_rw12f',V1,16e3,S1),'siteT10':('_siteT10',D0,16e3,{}),'siteT10+bsd':('_siteT10',V1,16e3,S1)}
BND=[(1,3),(3,6),(6,9),(9,10.5),(10.5,12),(12,15),(15,18.1)]; ref={}
print('ratio to mr16_base: level sd / 500 m step sd; bands km',BND)
for n,(b,vs,zm,sm) in A.items():
    lat=np.array([0.]);d=TR.depart_tables('data/train/depart_bank_le2018%s.npz'%b,['u','v','T'],ts,lat,np.array([15.]),179,vs,None,False,c['depart_var_zmin'],True,zm,{},c['depart_scale_zmin'],sm,{},{},[],[],0.,{})
    cell=np.repeat(np.arange(72),d['cnt']); x=d['bank'][:,:132].astype(np.float32)*ts[:132].astype(np.float32)
    m=np.stack([np.bincount(cell,x[:,j],72) for j in range(132)],1)/np.maximum(d['cnt'],1)[:,None]; x-=m[cell].astype(np.float32); z=np.array([2,1,0,0,1,2])[cell//12]
    for zi,zn in enumerate(('<30','30-60','>60')):
        for vn,cols in (('u,v',(0,1)),('T',(2,))):
            if vn=='T' and 'rtf' in n: continue
            if vn=='u,v' and 'siteT10' == n: continue
            r=[]
            for lo,hi in BND:
                w=(H>=lo*1e3)&(H<hi*1e3); s=np.sqrt(np.mean([(x[z==zi][:,i*44:(i+1)*44].cumsum(1)[:,w]**2).mean() for i in cols])); q=np.sqrt(np.mean([(x[z==zi][:,i*44:(i+1)*44][:,w]**2).mean() for i in cols])); r.append((s,q))
            r=np.array(r); 
            if n=='mr16_base': ref[zi,vn]=r
            print('%-26s %-5s %-3s'%(n,zn,vn),'  '.join('%.2f/%.2f'%tuple(a/b_) for a,b_ in zip(r,ref[zi,vn])),flush=True)
    d=x=None
print('%.0f s'%(time.time()-t0))

```

### q3.py
```python
# task_019 Q2: (a) column T spread (what p18 sees) and T link of the drawn departure alone; (b) can rtf12's wind be put into the siteT10 bank? No writes.
import sys,numpy as np,torch,time
sys.path[:0]=['.']; t0=time.time()
from tempest.generator import train as TR
H=np.asarray(TR.HEIGHTS,float); P='data/train/depart_bank_le2018%s.npz'
k=torch.load('models/rebuild/mr16_base.pt',map_location='cpu',weights_only=True)['members'][0]; c=k['cfg']; ts=k['norm']['ts'].numpy().astype(float); D0=dict(c['depart_var_scale'])
lay=[(H>=1000)&(H<=18000),(H>=5000)&(H<=10000),(H>=12500)&(H<=17000)]; ref={}
for n,b,vs,sm in (('mr16_base','',D0,{}),('bsd1000','',dict(D0,T=1.6),{'T':1000.}),('siteT10','_siteT10',D0,{}),('siteT10+bsd','_siteT10',dict(D0,T=1.6),{'T':1000.}),('siteT10+bsd, T 1.4','_siteT10',D0,{'T':1000.})):
    d=TR.depart_tables(P%b,['T'],ts,np.array([0.]),np.array([15.]),179,{'T':vs['T']},None,False,{},True,16e3,{},c['depart_scale_zmin'],sm,{},{},[],[],0.,{}) if False else TR.depart_tables(P%b,['T'],ts,np.array([0.]),np.array([15.]),179,{'T':vs['T']},None,False,{},True,16e3,{},{'T':c['depart_scale_zmin']['T']},sm,{},{},[],[],0.,{})
    cell=np.repeat(np.arange(72),d['cnt']); x=(d['bank'][:,88:132].astype(np.float32)*ts[88:132].astype(np.float32)).cumsum(1); m=np.stack([np.bincount(cell,x[:,j],72) for j in range(44)],1)/np.maximum(d['cnt'],1)[:,None]; x-=m[cell].astype(np.float32); z=np.array([2,1,0,0,1,2])[cell//12]; out=[]
    for zi in range(3):
        L=np.stack([x[z==zi][:,l].mean(1) for l in lay]); s=L[0].std(); ref.setdefault(zi,s); out.append('col %.2f link %+.2f'%(s/ref[zi],np.corrcoef(L[1],L[2])[0,1]))
    print('%-22s <30 | 30-60 | >60: '%n,' | '.join(out),flush=True); d=x=None
g={b:np.load(P%b) for b in ('','_rw12f','_siteT10')}; A=g['']['depart'][:,:2]; S=g['_siteT10']; B=S['depart']; la,ls=g['']['lat'],S['lat']; ma,ms=g['']['month'],S['month']; print('rows',len(A),len(B),'keys',S.files,'tropical rows',(abs(la)<30).sum(),(abs(ls)<30).sum())
h=lambda a,l,m:np.array([hash(r.tobytes()) for r in np.concatenate([np.nan_to_num(a.reshape(len(a),-1)).astype(np.float32),l[:,None].astype(np.float32),m[:,None].astype(np.float32)],1)])
ha,hb=h(A,la,ma),h(B[:,:2],ls,ms); o=np.argsort(ha,kind='stable'); q=np.searchsorted(ha[o],hb).clip(0,len(o)-1); i=o[q]; print('siteT10 rows found by u,v in the old bank: %.4f, in the same order %s, old rows with a twin %d'%((ha[i]==hb).mean(),bool((np.diff(i)>0).all()),len(ha)-len(np.unique(ha))))
W=g['_rw12f']['depart'][:,:2][i].astype(float); O=B[:,:2].astype(float); key=TR.depart_key(ls,(ms-1)*30.44+15); print('_rw12f and old bank have the same rows',np.array_equal(la,g['_rw12f']['lat']),np.array_equal(ma,g['_rw12f']['month']))
cm=lambda x:np.stack([np.bincount(key,x[:,j],72) for j in range(x.shape[1])],1)/np.maximum(np.bincount(key,minlength=72),1)[:,None]
for l,w in (('10.5-12',(H>=10500)&(H<12000)),('12-15',(H>=12000)&(H<15000)),('15-18',H>=15000)):
    e=np.concatenate([cm(W[:,j])-cm(O[:,j]) for j in (0,1)],1)[:,np.r_[w,w]]; print(l,'wind cell mean moved by the merge, m/s: rms by belt',[round(float(np.sqrt((e[np.isin(np.arange(72)//12,zz)]**2).mean())),2) for zz in ((2,3),(1,4),(0,5))],'largest %.2f'%abs(e).max())
print('%.0f s'%(time.time()-t0))

```

### q4.py
```python
# task_019 Q2: how much of what the base net learned below the seam is left after the fine-tune? 500 m step rms, 2019-21 balloons, all belts. No writes.
import sys
src=open(sys.argv[2],encoding='utf8').read(); exec(src.split("sp=lambda")[0])
R=4; O=np.asarray(p['obs'][new][:,:3]).astype(float); Er=np.asarray(p['era'][new][:,:3]).astype(float); g=np.isfinite(O).all((1,2))&np.isfinite(Er).all((1,2)); new,O,Er=new[g],O[g],Er[g]; j=np.sort(rng.choice(len(new),min(N,len(new)),False)); new,O,Er=new[j],O[j],Er[j]; n=len(new); al=np.abs(lat[new])
B3=[('3-6',(H>=3000)&(H<6000)),('6-10',(H>=6000)&(H<10000)),('12-15',(H>=12000)&(H<15000)),('15-18',H>=15000)]; belt=[al<30,(al>=30)&(al<60),al>=60]; print('cases',[int(b.sum()) for b in belt])
L_=lambda f:torch.load('models/rebuild/%s.pt'%f,map_location='cpu',weights_only=True)
k0=L_('mr16_base')['members'][0]; ts=k0['norm']['ts'].numpy().astype(float)
def tgt(f):
    c=L_(f)['members'][0]['cfg']; d=TR.depart_tables(c['depart_bank'],['u','v','T'],ts,lat[new],doy[new],179,c['depart_var_scale'],None,False,c['depart_var_zmin'],True,c['depart_scale_zmax'],{},c['depart_scale_zmin'],c['depart_scale_smooth'],{},{},[],[],0.,{}); r=np.random.default_rng(2); kk=d['key']
    e=d['bank'][d['start'][kk][:,None]+(r.random((n,R))*d['cnt'][kk][:,None]).astype(int),:132].astype(np.float32)*ts[:132]; return Er[:,None]+(e*(r.random((n,R,1))<c['depart_prob'])).reshape(n,R,3,44).cumsum(-1)
def net(f):
    CK=L_(f); S=Sampler(CK,device='cpu'); x=np.array(FC[fr[new]])[:,[names.index(v) for v in CK['members'][0]['cond_names']]]; torch.manual_seed(7); return np.concatenate([S(np.repeat(x[i:i+250],R,0))[:,:132].astype(np.float32) for i in range(0,n,250)]).reshape(n,R,3,44).cumsum(-1).astype(float)
def st(X): d=np.diff(X,axis=-1)**2; return np.array([[[np.sqrt(d[b][:,:,v][...,w[1:]].mean()) for _,w in B3] for v in (slice(0,2),slice(2,3))] for b in belt])
o=st(O[:,None]); T={}
for nm,f in (('target base','mr33_siteT10_lw3'),('net base','mr33_siteT10_lw3'),('target ft','mr33_ftI_noix_lr1_s100'),('net ft','mr33_ftI_noix_lr1_s100')): T[nm]=st(tgt(f) if 'target' in nm else net(f))/o; print(nm,'%.0f s'%(time.time()-t0),flush=True)
for b,bn in enumerate(('<30','30-60','>60')):
    for v,vn in enumerate(('u,v','T')):
        print(bn,vn,' | '.join('%s: base tgt %.2f net %.2f, ft tgt %.2f net %.2f'%(l,*[T[k][b,v,i] for k in ('target base','net base','target ft','net ft')]) for i,(l,_) in enumerate(B3)))

```
