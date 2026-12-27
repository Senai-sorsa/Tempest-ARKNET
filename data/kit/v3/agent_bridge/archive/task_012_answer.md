# Answer to task_012

answered 2026-12-25 02:45; check it before use

# 1. Answer

The swap test alone shows only use of the indices. The swap cost on training rows **minus** the cost on 2019-21 shows recall: about 20 points in the Arctic for T 12-18 km, 14 in the Antarctic (arm E).
**F did not help: it memorises as much as E** (Arctic gap 26 points against 28). G against H is not enough by itself, and the next key is `ad`, then `vf50`.
Crucible: b1 REPAIR, c1 REPAIR, c2 KILL, c3 REPAIR for shear and KILL for its 11-18 km goal. c1 and c3 score the spliced target, so above 11 km they mostly copy the start net.

# 2. Evidence

RUN = I ran it (CPU, 4 threads, no file written, 2019-21 and <= 2018 only). READ = from code or records.

## Question 1: recall or use (RUN)

Cost of a swap between rows, T 12-18 km, 4 nets pooled, 1,200 rows per set, in points of `mr16_s100`'s CRPS. Net E.

| Arctic winter | training | held-out blocks | 2019-21 |
|---|---|---|---|
| four indices | +29.9 [25.9, 34.1] | +11.0 [7.3, 15.0] | +8.6 [5.3, 11.9] |
| `ad` | +20.1 [16.5, 23.7] | +8.1 | +9.6 [6.1, 13.2] |
| `vf50` | +22.8 | +10.4 | +18.3 |
| `vf50` + `ad` | +40.3 [31.7, 48.8] | +20.1 | +21.0 [14.1, 27.0] |
| `year` | +.4 | -.5 | -.1 |
| `oni`, `qbo`, `wwv` | +2.9 | +4.0 | +.3 |
| indices + noise of .3 sd | +3.4 [2.5, 4.3] | +.3 | +.4 [-.5, 1.3] |

Antarctic winter (13 stations): indices +12.5 / +5.8 / -1.6 [-7.9, 5.0]; `ad` +10.3 / +4.6 / +4.5; `vf50` +9.7 / +9.1 / +42.4; `year` +1.4 / +.2 / +.3.

- **Your swap numbers do not prove recall by themselves.** A net that uses an input honestly also loses when it is swapped: 8.6 points in new years. A swapped row can also be an impossible pair (index against `ad`), which costs extra.
- **Two things separate them.** (a) Swap cost on training rows minus swap cost on new rows. (b) Small noise: .3 sd hurts only training rows, which an honest smooth response would not show.
- The start net `mr16_s100` has no such excess for T (indices +1.6 / +1.6 / +1.4), as its T above 11 km was spliced.
- **G against H.** Each is one change from E, so each is readable against E. But they do not split key from rate:
  - H at 4,000 steps also learns a quarter as much (rate x steps). A smaller gap in H may only mean less fitting.
  - G can move its recall to `ad` and `vf50`, so a gap left in G does not clear the indices.
  - Judge both by the new-year score, not by the gap. H helped only if the lowest held-out loss is lower than E's, or 2019-21 is better. A smaller gap with an equal new-year score is just less fitting.
  - The missing arm is both changes together. Add it only if G and H each help and neither passes.

**Forecasts, written before G and H exist:** Arctic gap (2019-21 minus training) G 12-18 points, H 15-20. T 12-18 km against `mr16_s100` in 2019-21: G +1 to +4 %, H +2 to +5 %. Polar p18 error over spread stays above 1.10 in both, so both probably FAIL the rule.

## Question 2: the script and its reads (RUN)

First name = reference, then arms. `|sw` = indices swapped between rows. About 1.5 minutes for 3 nets. The bench files are not used; the net file is enough.

```bash
export PYTHONUTF8=1 CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 TEMPEST_RUNINFO=0
.venv/Scripts/python -W ignore - mr16_s100 mr33_ftE_lw3_s100 mr33_ftF_dep16_s100 <<'PY'
# three-set read: REF ARM [ARM ...]; training rows, held-out blocks, 2019-21; nothing is written
import os,sys; sys.path[:0]=[os.getcwd(),"scripts/global"]
import numpy as np,torch
from tempest.generator.train import HEIGHTS,split
import tempest.generator.sample as SM
names=sys.argv[1:];torch.set_num_threads(4);IX=["ixnao","ixpna","ixrmm1","ixrmm2"]
z=np.load("data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle2018.npz",allow_pickle=True);cn=[str(c) for c in z["cond_names"]];C=z["cond"]
b=np.load("data/train/rebuild_balloon_ft_Tgrid.npz",allow_pickle=True);yr,rp,ft,TG=(b[k] for k in("year","row_point","fill_top_idx","target"));assert len(C)==len(yr)
g=lambda n:C[:,cn.index(n)];lat=g("lat");H=np.array(HEIGHTS,float);doy=(np.degrees(np.arctan2(g("doy_sin"),g("doy_cos")))%360)/360*365
kp=np.flatnonzero((yr>=1991)&(yr<=2018));tr,va=split(yr[kp],C[kp],cn,dict(val_block_frac=.1,val_years=3))
sets={k:np.zeros(len(yr),bool) for k in("train","block")};sets["train"][kp[tr]]=1;sets["block"][kp[va]]=1;sets["new"]=(yr>=2019)&(yr<=2021)
nets={n:SM.Sampler(f"models/rebuild/{n}.pt",device="cpu") for n in names};ixc=[cn.index(c) for c in IX]
def draw(n,X,M=4):
    s_=nets[n];cols=[cn.index(str(c)) for c in s_.cond_names];x=torch.from_numpy(X[:,cols].astype(np.float32));al=[]
    for k,mm in enumerate(s_.members):
        net=mm[0].eval();q={a:v.cpu() for a,v in mm[1].items()};torch.manual_seed(k);o=[]
        with torch.no_grad():
            for a in range(0,len(x),500): o.append((net((x[a:a+500]-q["cm"])/q["cs"],M)*q["ts"]+q["tm"])[...,:132].unflatten(-1,(3,44)).cumsum(-1).numpy())
        al.append(np.concatenate(o))
    return np.concatenate(al,1)
def fc(x,y,ok):   # fair CRPS, summed over the band's heights
    x=np.sort(x,1);m=x.shape[1];k=np.arange(m)[None,:,None];return np.where(ok,abs(x-np.where(ok,y,0)[:,None]).mean(1)-(x*(2*k-m+1)).sum(1)/(m*(m-1)),0).sum(1)
cells=(("Arctic winter",(lat>=60)&((doy<91)|(doy>304)),[(2,12e3,18001)]),("Antarctic winter",(lat<=-60)&(doy>120)&(doy<274),[(2,12e3,18001)]),
       ("30-60 deg",(abs(lat)>=30)&(abs(lat)<60),[(0,1e3,5e3),(0,5e3,12001),(1,1e3,5e3),(1,5e3,12001)]))
for nm,m,bands in cells:
    keep={}
    for p,q in sets.items():
        rng=np.random.default_rng(7);i=np.flatnonzero(m&q);i=np.sort(rng.choice(i,min(len(i),1500),replace=False));X=C[i].astype(np.float32)
        Xs=X.copy();Xs[:,ixc]=X[rng.permutation(len(i))][:,ixc];Y=np.cumsum(TG[i][:,:132].astype(float).reshape(-1,3,44),-1);u,s=np.unique(rp[i],return_inverse=True)
        W=np.vstack([np.ones(len(u)),rng.multinomial(len(u),np.ones(len(u))/len(u),500)])
        e={}
        for n in names:
            for tag,x in (("",X),("|sw",Xs)):
                if tag and "ixnao" not in [str(c) for c in nets[n].cond_names]: continue
                D=draw(n,x)
                for v,lo,hi in bands:
                    h=(H>=lo)&(H<hi);ok=(np.flatnonzero(h)[None]<=ft[i][:,v,None])&np.isfinite(Y[:,v][:,h]);e[n+tag,v,lo]=<email>(s,fc(D[:,:,v][...,h].astype(float),Y[:,v][:,h],ok),len(u))
        for (n,v,lo),t in e.items():
            if n!=names[0]: keep[n,v,lo,p]=100*(t/e[names[0],v,lo]-1)
        print(f"{nm} {p}: {len(i)} rows, {len(u)} stations",flush=True)
    f=lambda a:"%+5.1f [%+5.1f,%+5.1f]"%(a[0],*np.percentile(a[1:],[2.5,97.5]))
    for v,lo,hi in bands:
        for n in dict.fromkeys(k[0] for k in keep):
            a,bk,c=(keep[n,v,lo,p] for p in sets)
            print(f"  {'uvT'[v]} {lo/1e3:.0f}-{hi/1e3:.0f} km {n:26s} train {f(a)} | block {f(bk)} | new {f(c)} | new-train {f(c-a)}",flush=True)
PY
```

CRPS against `mr16_s100`, % (95 % range over stations), up to 1,500 rows per set:

| T 12-18 km | training | held-out blocks | 2019-21 | 2019-21 minus training |
|---|---|---|---|---|
| Arctic E | -21.7 [-24.7, -18.5] | +1.3 [-1.4, 3.9] | +6.3 [3.3, 9.3] | +28.0 [24.1, 32.3] |
| Arctic F | -20.7 [-23.6, -17.7] | +.2 [-2.6, 2.9] | +5.4 [2.3, 8.5] | +26.2 [22.2, 30.3] |
| Antarctic E | -15.1 [-17.6, -12.4] | +1.0 [-2.5, 4.5] | +9.3 [4.5, 13.7] | +24.3 [18.5, 29.6] |
| Antarctic F | -15.3 [-18.3, -12.0] | +.6 [-2.9, 4.6] | +8.9 [4.8, 12.9] | +24.2 [18.8, 29.4] |

With the indices swapped, a gap remains: Arctic +6.4 (E), +6.7 (F); Antarctic +9.7 in both. That is recall through other keys.

| 30-60 deg, E | training | held-out blocks | 2019-21 | 2019-21 minus training |
|---|---|---|---|---|
| u 1-5 km | +.4 | +1.5 [.1, 2.9] | +1.1 [-.3, 2.6] | +.7 [-1.3, 2.7] |
| u 5-12 km | -.5 | +.6 | -.6 [-2.0, 1.1] | .0 [-2.4, 2.5] |
| v 1-5 km | -1.1 | -.2 | +.9 [-.1, 2.1] | +2.0 [.4, 3.8] |
| v 5-12 km | -1.4 | +.7 | +.7 [-.6, 2.1] | +2.1 [.2, 4.0] |

F is within .5 points of E in all four. The wind fine-tune adds a little recall in v, none in u. The reference was itself trained on these rows, so this table shows only recall **added** to it.

F's bench finished at 02:40 and `chain.log` then shows `dispatcher stop`. I did not look into why.

## Question 3: the next key

1. **`ad` first.** Daily value, about 10 points of excess in the Arctic, 6 in the Antarctic.
2. **`vf50` second, and never drop it.** It carries 18 points (Arctic) and 42 (Antarctic) of real use in new years.
3. `year`: not a key. `oni`, `qbo`, `wwv`: weak, one value a month.
4. Exact place and terrain: not tested. With 13 Antarctic stations, place plus calendar day may be enough. The 9.7 points left there after the swap fit that, but do not prove it.

**Do not drop `ad`, and do not add noise.** Dropping it loses real signal. Noise on all inputs is closed (`cond-jitter`, FAIL at .02 and .05), and .3 sd of noise hid only 3 of about 20 points. The better tool is already in the plan: **dr.29 `index-year-swap`** (values of another year, same calendar day, in part of the batches), with `ad` and `vf50` included, and only in the balloon fine-tune. Rule and forecast in part 4.

## Question 4: `mr16_s100` without the indices

**Yes, worth one arm, after G.** RUN, `mr16_s100` with swapped indices, 30-60 deg:

| | training | held-out blocks | 2019-21 |
|---|---|---|---|
| u 5-12 km | +3.9 [2.6, 5.3] | +1.1 [-.1, 2.4] | +.8 [-.3, 2.0] |
| u 1-5 km | +3.0 [2.0, 4.2] | +.7 | +.6 [-.6, 1.7] |
| v 5-12 km | +1.1 [.5, 1.7] | -.2 | +.9 [.3, 1.5] |
| v 1-5 km | +1.4 [.9, 2.1] | -.4 | +.7 [.1, 1.3] |

- In u about three quarters of the use is recall. In v the use in new years is as large as in training.
- `mr16_base`, which has no indices, is level with `mr16_s100` on 2019-21: u 5-12 km -.8 [-2.3, .6], v 5-12 km +.9 [-.1, 1.8]. It also lacks the balloon fine-tune and the terrain bins, so this is a hint, not a test.

**Rule (2019-21, raw, paired, seed 100):** PASS if the u 5-12 km gap at 30-60 deg falls by 1.5 points or more with a clear range, **and** no cell is more than .3 % worse in v 1-12 km or 1 % worse elsewhere with a clear range. FAIL otherwise. Then a second seed.
**Forecast:** gap falls by 2-3 points, u within .5 %, v .3-.6 % worse. So it more likely FAILS on v than passes. If it does, dr.29 is the better route here too.

## Question 5: Crucible

**Toy behind c1 and c3 (RUN, 3,000 full-depth balloons of 2019-21).** Slope of shear variance on N2 (1 = proportional), N2 < 0 share and low-Ri share by layer:

| | slope: balloons | slope: `mr16_s100` | N2 < 0 %: balloons / base / s100 | low Ri per 1,000: balloons / s100 |
|---|---|---|---|---|
| 1-3 km | +.67 | +.29 | 1.03 / 5.84 / 5.16 | 22.9 / 81.1 |
| 3-6 km | +1.06 | +.30 | .22 / 2.70 / 2.27 | 5.8 / 38.9 |
| 6-11 km | +.67 | +.13 | .44 / 4.94 / 4.50 | 11.6 / 69.9 |
| 11-18 km | +.59 | +.14 | .08 / 2.77 / 2.82 | 4.8 / 47.7 |

Within one case the slope of the members is lower still: +.19 at 3-6 km, about 0 above 6 km.

Loss change when the gain is imposed on `mr16_s100` members, layer mean square of the steps held (z in brackets; z treats rows as independent, so it is too high):

| gain a | level CRPS u, v | step CRPS u, v | step ES (du, dv, dT) | slices du +- dT |
|---|---|---|---|---|
| -.4 | +.19 % (2.5) | +.16 % (6.6) | +.30 % (19) | +.42 % (26) |
| +.4 | +.16 % (2.4) | +.01 % (.3) | -.10 % (-7) | **-.21 % (-14)** |
| +.8 | +.66 % (5.0) | +.32 % (7.7) | +.07 % (2) | -.19 % (-6) |

Order I would run: the slices on the target before the splice, then `nshear` on top of them if the slope moves. Skip c2. b1 last.

### b1 EMA lag

#### 1. id_and_title
id: ema-lag-one-change
title: EMA with the average as it stood K steps before the end taken out, as the only change

#### 2. target_bottleneck
target: u and v spread 12.5-15 km and polar T 12-18 km after the balloon fine-tune
gap: PC2 states u, v spread-skill .82-.87 at 12.5-15 km; arm E polar T error over spread 1.35 (held-out blocks), 1.47 (2019-21)

#### 3. thinking_move
move: ASSUMPTION_DELETER

#### 4. exact_math_and_mechanism
equation: w = (E_T - d^K E_{T-K}) / (1 - d^K), d = .999, K = 500, T = 4000
shapes: one tensor per weight, same shape as the net
fixes: FIXES because the net itself changes: old weights still close to the start net leave the average; no output is scaled

#### 5. code_insertion_point_and_shipping
insertion: tempest/generator/train.py:1894-1908 (branch pc2-integration numbering)
flag: ema_lag_steps = 500, off = 0
onnx: same graph
bundle_mb: 0 added (training only)
latency_ms: 0 added (training only)
parity: same call, raw against raw, same seed

#### 6. graveyard_clearance
nearest: closed soup and swag rows (weight averages)
difference: removes the old part of one average instead of adding more weights

#### 7. falsifiable_prediction
metric: err/spread of u, v at 12.5-15 km and crps T 12-18 km against the same run without the lag
flight: no change beyond .3 % on any cell (my forecast); PC2 forecasts spread-skill at least .94
why: only .999^2000 = 13.5 % of the average is older than step 2,000 and the cosine rate has nearly stopped the weights by step 3,500

#### 8. discriminating_screen_2019_21
data: 2019-21 rows, arm E recipe with and without the lag, same seed 100
hours: 0.6
pass: err/spread of u, v at 12.5-15 km improves by .03 or more, no cell >1 % worse, train-minus-new gap not larger
fail: less than .03, or a larger gap

**Attack.** (1) Main weakness: the lag acts on almost nothing. With d = .999 and 4,000 steps, 13.5 % of the average is older than step 2,000 and 1.8 % is the start net; the cosine rate at step 3,500 is about 4 % of its peak, so the weights hardly move after it. (2) It moves the net later, and the held-out loss of E is lowest near step 2,750, so it may add recall. (3) PC2's b1 changes the splice, the T target, the fill mask and the lag together: a win could not be given to the lag.
**Verdict: REPAIR (field 8: one change only).** Strongest objection after repair: a tie is the likely result. Low priority.

### c1 joint loss

#### 1. id_and_title
id: joint-slices-on-balloon-target
title: CRPS of sums and differences of standardised wind and T steps, scored on the balloon target before the splice

#### 2. target_bottleneck
target: shear-stability pairing 1-18 km and v-T link
gap: slope of shear variance on N2: balloons +.67/+1.06/+.67/+.59 at 1-3/3-6/6-11/11-18 km, mr16_s100 members +.29/+.30/+.13/+.14 (2019-21)

#### 3. thinking_move
move: EQUATION_IMPORTER

#### 4. exact_math_and_mechanism
equation: L = L0 + w mean_k,s fairCRPS(du_k/sd_u + s dT_k/sd_T, same of balloon), s = +1, -1, and the same for v
shapes: samples [B,m,132], target [B,132] before the splice, slices [B,m,4,43]
fixes: FIXES because the slice score is a proper score of the raw member pair, so the net has to learn the pairing; nothing is widened, blended or reweighted

#### 5. code_insertion_point_and_shipping
insertion: tempest/generator/train.py:1380-1383 (branch numbering)
flag: joint_slice_weight = .5, off = 0; joint_es_weight = 0 and joint_vs_weight = 0
onnx: same graph
bundle_mb: 0 added (training only)
latency_ms: 0 added (training only)
parity: same call, raw against raw, same seed

#### 6. graveyard_clearance
nearest: layer_cross_weight (idea layer-cross-score, not run) and ss_link_weight
difference: single steps in all layers instead of wind and T layer means; ss_link_weight scores stability times shear directly

#### 7. falsifiable_prediction
metric: slope of shear variance on N2 at 3-11 km and v-T link
flight: slope from about +.2 to +.4 at 3-11 km, no CRPS cell more than .5 % better
why: the toy: slice term falls .21 % (z 14) when the pairing is imposed at half strength, about twice the energy score's signal

#### 8. discriminating_screen_2019_21
data: 2019-21 rows, seed 100, mr16 recipe with and without
hours: 0.9
pass: slope at 3-6 and 6-11 km rises by .15 or more with a clear range, and no cell >1 % worse
fail: slope rises less than .15, or any cell >1 % worse

**Attack.** (1) `loss = loss + joint.terms(f_(s), f_(y), f_(samples), f_(t), ...)`: `t` is the spliced target. Above 11 km it blends into start-net draws, so there the loss teaches the start net's own pairing (slope +.14 against +.59 in balloons). (2) Three weights at once (ES, slices, VS): no result could be explained. (3) The slices also hold band-mean sums and differences, which are `layer_cross_weight` again.
**What survives.** The single-step slices do see the stability-shear pairing (toy below), and the energy score sees it about half as well.
**Different enough?** From `layer_cross_weight`: the band-mean slices no, the single-step slices yes. From `ss_link_weight`: yes, since that one scores the product of stability and shear and is the more direct. If `ss_link_weight` passes on arm B, c1 has little left to do for shear.
**Verdict: REPAIR (fields 4 and 5: target before the splice, slices only).** Blueprint above is the repaired form.

### c2 ASH-L chart

#### 1. id_and_title
id: ash-l-chart-control
title: Static-energy chart of the T outputs, run only as the control of the shear arm

#### 2. target_bottleneck
target: none by itself; it carries the N2 terms of c3
gap: PC2 forecasts a tie on 12 CRPS cells, so there is no gap it closes alone

#### 3. thinking_move
move: EQUATION_IMPORTER

#### 4. exact_math_and_mechanism
equation: s = asinh((g dz + cp dT)/lam) between 9 anchors, closed exactly between anchors; T is decoded from (anchors, s)
shapes: T [B,m,44] to 9 anchors and 43 steps and back
fixes: FIXES because it would act on the raw net only if a loss uses the new coordinates; with chart_loss_weight = 0 nothing in the loss does

#### 5. code_insertion_point_and_shipping
insertion: tempest/generator/train.py:1021-1032 (branch numbering)
flag: ashl = true, off = false
onnx: asinh, sinh, cumsum; opset to be checked
bundle_mb: 72.4 total, not measured with the chart
latency_ms: 131 total, not measured with the chart
parity: same call on both nets

#### 6. graveyard_clearance
nearest: closed output re-parametrisations
difference: exact closure at the anchors, start at identity

#### 7. falsifiable_prediction
metric: crps T, all bands
flight: tie inside seed spread
why: a start at the identity with the same loss has the same optimum

#### 8. discriminating_screen_2019_21
data: 2019-21 rows, seeds 100 and 200, paired with mr16
hours: 0.9
pass: used only as reference for c3; every cell within .5 % of mr16
fail: any cell >1 % worse: chart harms, c3 on top of it cannot be read

**Attack.** A chart that starts at the identity, with the loss unchanged, has the same optimum. PC2 itself forecasts a tie. It adds asinh, sinh and cumsum to the shipped graph for no gain alone.
**Verdict: KILL_POSTHOC_OR_BLOAT as an own mechanism** (failing line: `chart_loss_weight = 0`, "tie mode"). Keep only as the same-seed control if c3 keeps the chart. The repaired c3 does not need it, so c2 need not run.

### c3 N-scaled shear

#### 1. id_and_title
id: nshear-with-slices
title: Wind steps scaled by the member's own stability, with a loss that sees the pairing

#### 2. target_bottleneck
target: shear-stability pairing and low-Ri layers 1-18 km
gap: low-Ri layers at 3-6 km: members 39 per thousand, balloons 5.8; at 11-18 km 48 against 4.8 (mr16_s100, 2019-21)

#### 3. thinking_move
move: EQUATION_IMPORTER

#### 4. exact_math_and_mechanism
equation: dU_k' = dU_k sqrt(1 + a_k (n_k - 1)), n_k = min(max(N2_k,0)/ref_k, 9), a_k = .8 tanh(theta_k), loss += w slice CRPS on the balloon target
shapes: dU [B,m,2,43], n [B,m,43], theta [43]
fixes: FIXES because each raw member gets strong shear only where it is itself stable; the layer mean of the factor is about 1, so the spread is moved between members and not added

#### 5. code_insertion_point_and_shipping
insertion: tempest/generator/train.py:1033-1038 (branch numbering)
flag: nshear = true, off = false; joint_slice_weight = .5, off = 0
onnx: sqrt, clip, cumsum; opset to be checked
bundle_mb: 72.4 total, not measured with the gain
latency_ms: 131 total, not measured with the gain
parity: same call on both nets, raw

#### 6. graveyard_clearance
nearest: low_ri_weight (dropped, shrinkage) and closed ri_weight
difference: redistributes shear variance by stability instead of cutting it; no term rewards smaller shear

#### 7. falsifiable_prediction
metric: slope of shear variance on N2, low-Ri share at 3-6 km, shear variance itself
flight: a_k ends at .3 or more at 3-11 km; low Ri at 3-6 km falls 10-25 %; shear variance within 2 %
why: imposed on mr16_s100 members a = .4 cuts low Ri at 3-6 km by about 13 % and a = .8 by about 27 %, with layer mean square of the steps held

#### 8. discriminating_screen_2019_21
data: 2019-21 rows, seed 100, against joint-slices alone and against mr16
hours: 0.9
pass: slope up by .15 or more at 3-11 km, low Ri down 10 % or more, shear variance within 2 %, no cell >1 % worse
fail: a_k below .1, or low Ri falls through lower shear variance, or any cell >1 % worse

**Attack.** (1) **The N2 < 0 goal at 11-18 km is out of reach as configured.** `chart_loss(f_(samples), f_(t), ...)` scores the spliced target. Share of layers with N2 < 0 at 11-18 km: balloons .08 %, `mr16_base` 2.77 %, `mr16_s100` 2.82 %. The target there comes mostly from the start net, so the forecast of < .4 % cannot come from that loss. (2) **The gain gets no push towards the balloon value.** Balloon slope is about .6-1.1. Imposed on `mr16_s100`, a = .4 leaves step CRPS unchanged (+.01 %, z .3) and costs level CRPS +.16 %; a = .8 is worse on both. With PC2's losses I expect a_k near 0 to .2. (3) `n` is clipped at 9 and N2 at 0, so all unstable layers get the same factor: low Ri with N2 < 0 stays.
**Does c3 reach the pairing?** The mechanism can; its loss does not ask for it. It needs the slices of c1 (or `ss_link_weight`) on the target before the splice.
**Verdict: KILL_MATH_OR_LEAK for the 11-18 km N2 goal as configured; REPAIR (field 4: add a pairing loss) for shear.** Blueprint above is the repaired form. Strongest objection to it: the slices alone may already teach the pairing, hence the arm against slices alone.

# 3. What could make it wrong

- One seed for every fine-tune. The ranges resample stations, not dates, so days shared by many stations make them too narrow.
- The Antarctic has 13 stations; its ranges are rough.
- Swaps between rows mix months and places within a belt. Part of each swap cost is an impossible pair, not lost skill. The training-minus-new difference cancels this only if it is equal in both sets.
- 2019-21 also differs from training by climate drift. The held-out blocks (up to 2018) lie between, so part of the 5-8 points from blocks to 2019-21 may be drift, or days next to training days.
- The toy imposes the gain on a finished net. In training the net can adapt around it, so the level CRPS cost may shrink.
- Balloon layers are 400 m means without humidity; the slope is pooled over places and seasons.
- PC2 code was only read (branch at 718497c1), never run. Chart size, call time and ONNX parity are not measured. Line numbers in the blueprints are those of the branch.
- F: I read only these cells, not the s1.145 rule. G and H were not trained at the time of writing.

# 4. Next experiment

**Fine-tune E with year-swapped daily inputs (dr.29, limited to the fine-tune).** One change from E: in half of the batches, the four indices and `ad` come from another training year on the same calendar day. Leave `vf50` as it is in this arm. Seed 100. Needs one new key in `train.py`, off by default. Run it after G is read, and skip it if G passes.

- **PASS (2019-21, raw):** T 12-18 km no more than 1 % worse than `mr16_s100` in the Arctic and the Antarctic, the 2019-21 minus training gap below 10 points in both, and the s1.145 link limits still met.
- **FAIL:** any of these missed. A gap still above 15 points would mean the main key is place, calendar day or `vf50`, and my cause is incomplete.
- **Forecast:** Arctic gap 10-15 points, T 12-18 km +0 to +3 %. More likely a partial gain than a PASS.
