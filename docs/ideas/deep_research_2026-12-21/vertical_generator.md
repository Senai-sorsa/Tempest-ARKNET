# vertical_generator: how a member profile is assembled

Written early on request. Tags: [measured], [read in code], [inferred], [guess]. All numbers are from B5 2019-21, raw members, before the shipped post chain.

## 1. Bottom line
1. Members miss the T troposphere / lower-stratosphere see-saw: 5-12 x 12-18 km T correlation is about +0.1 in members, -0.34 in obs residuals (0-30 deg +0.19 vs -0.63, 30-50 deg -0.01 vs -0.64). [measured]
2. The cost is invisible on the bench but shows in pressure: p(18 km)/p(1 km) is over-dispersed (rmse/spread 0.73-0.75). A per-latitude-zone T map cuts its CRPS by 3.1-4.6 % (3 arms, all CI < 0). [measured; stations not held out]
3. Likely training cause: the anchor splice above 11 km. Fix: a Matheron (regression) splice, no architecture change. [cause inferred]
4. Re-basing the head (mid-anchor, bridge, Haar, level+slope, full EOF) cannot change the covariance family. White per-height noise and pooled correlation maps make the bench worse.

## 2. Findings

**Assembly** [read in code, `tempest/generator/model.py` forward]. 179 outputs = 4 x 44 profile height steps (u, v, T, RH) + 3 surface; the bench scores 132 of them (u, v, T). 32 noise numbers (8 Student-t) enter at the input and in every FiLM. One LayerNormed 512-vector `hn` feeds one Linear head plus the t tail head. Profile = cumsum(out*ts + tm). Heights share all noise; each has only its own head row.

**Covariance family** [derived]. x = C(D out + tm), so Cov(x|c) = C D Cov(out) D C'.
- The member cloud lies on a manifold of at most 32 dimensions: no independent per-level part is possible, at init or after training.
- Var(x_k) = sum over i,j<=k of ts_i ts_j Cov(out_i, out_j): upper levels inherit lower variance unless steps cancel. Levels are trained directly by CRPS, so cancellation can be learned.
- Init from i5e_base has the same family (new heads are zero-init).

**Measured on gxs_lr4nf4k** (scripts in `scripts_vertical_generator/`)
| Check | Result |
|---|---|
| Local noise directions for 90 / 99 / 99.9 % of variance (`noise_rank.py`, s200 and i5e_base) | 5 / 11 / 17 of 32: more noise dims are not the bottleneck |
| Runaway cumsum variance (`cov_ceiling.py`, s200) | none for u, v; T keeps wrongly signed inherited variance aloft |
| Per-level variance not explained by other levels, truth vs member (s200) | truth 1.5-8 x larger (includes balloon noise and mean error) |
| White nugget at the measured deficit (s200) | vario u +1.6 %, v +2.2 %, CRPS ~0: harmful |
| Pooled full correlation map (s200) | vario u +8.8 %, v +16.8 %: harmful |
| Per-level spread factor (s200) | crps T 12-18 -0.53 %, u 12-18 -0.32 %, minT -0.8 %; costs vario u +0.67 %, tw spd 12-18 +1.4 % |
| Pooled 4-number T band map (`band_maps.py`, s200, s300) | bench CRPS cells ~0, vario T +0.22 % worse; CRPS of T(5-12)+T(12-18) -2.6 / -2.3 % |
| Small-scale part swapped between members of a case (s200, s300) | vario v -0.21 / -0.13 %, others ~0 except jetmax +0.2, ushear +0.14 to +0.23: small scales barely depend on the member's large-scale state |
| u, v, T shuffled against each other | energy +0.18 / +0.10 % (ns), per-variable cells 0: the bench can hardly see u-v-T coupling |

**T coupling by arm** (`seam_gain.py`; station means removed changes obs little, so it is not station bias) [measured]
| T corr 5-12 x 12-18 | lr4nf4k_s200 | gx22k_tfade3_s100 | obs |
|---|---|---|---|
| all | +0.08 | -0.04 | -0.34 / -0.36 |
| 0-30 deg | +0.19 | -0.10 | -0.63 / -0.66 |
| 30-50 deg | -0.01 | -0.24 | -0.64 / -0.66 |
| > 50 deg | +0.10 | +0.15 | +0.02 / +0.01 |

lr4nf4k has `ft_anchor_fade = {}` and tfade3 fades the T anchor out over 11-14 km. Dropping the fade is a plausible cause of the lost coupling, but the arms also differ in lr, steps and other recipe items.

**Hydrostatic check** (`matheron_splice.py` part B; map fitted per |lat| zone on other years, same stations) [measured]
| CRPS change | s200 | s300 | tfade3_s100 |
|---|---|---|---|
| p18/p1 | -4.62 [-6.65,-2.69] | -4.55 [-6.50,-2.76] | -3.11 [-4.57,-1.72] |
| rmse/spread p18/p1 | 0.73 -> 1.04 | 0.75 -> 1.04 | 0.75 -> 0.99 |
| density 14 km / p1 | -0.64 (CI < 0) | -0.51 (CI < 0) | +0.13 (ns) |
| density 18 km / p1 | +0.14 (ns) | +0.09 (ns) | -0.01 (ns) |
| minT 5-18 | 0.00 | +0.11 (ns) | +0.12 (ns) |

Pressure here is a dry hydrostatic integral of T, not the product's own pressure code.

## 3. Ideas, ranked

### A. Matheron splice for the T anchor (training, before Grace)
- **Cause** [read in code]: `anchor_splice` (train.py l.387) sets target levels above 11 km to `ta + w*(data - ta at 10.5 km)`. `ta` is an init-model draw independent of the data row, and w >= 0 can only add positive coupling.
- **Change**: replace w by a regression on three below-seam predictors P (T mean 1-5 km, T mean 5-11 km, T at 10.5 km), per |lat| zone (0-30, 30-50, > 50).
```
# offline, <= 2021: Ko[z] (3 x n_up) from obs residuals about the anchor mean; Km[z] from the anchor's own draws
# train.py at the anchor call; ta_all (B,4,n) = the 4 anchor draws before one is picked
lev  = lambda q: (q[..., a:a+nh]*ts[a:a+nh] + tm[a:a+nh]).cumsum(-1)      # a = T offset
Ld, L4 = lev(t), lev(ta_all); mu = L4.mean(1); La = L4[arange(B), pick]
up = La[:, seam:] - einsum('bp,bph->bh', (La-mu)@P, Km[z]) + einsum('bp,bph->bh', (Ld-mu)@P, Ko[z])
levT = cat([Ld[:, :seam], up], 1)
out[:, a:a+nh] = (diff(levT, prepend=0) - tm[a:a+nh]) / ts[a:a+nh]        # T only; u, v keep w
```
  Opt-in key, default off; about 30 lines in train.py plus a small fit script. The model and init file do not change. Rows with missing T below the seam keep the old path.
- **Evidence** [measured, toy with the arm's own members standing in for the anchor]: target corr 5-11 x 12-18, all latitudes: now +0.12 / +0.09 / +0.12, Matheron -0.41 / -0.41 / -0.43, obs -0.45 / -0.44 / -0.47 (s200 / s300 / tfade3). Side effect: sd at 18 km rises 3.13 -> 3.76 (s200; obs 3.64), and 30-50 deg overshoots (4.31 vs 3.63).
- **Literature**: Wilson et al. 2011.04026 (search excerpt only): conditional draw = prior draw + covariance-weighted correction; exact for joint Gaussians.
- **Expected** [guess]: p18/p1 CRPS -2 to -4 %; crps T 12-18 0 to -0.5 %; other CRPS cells tie; vario T may lose ~0.2 %. Most at risk: tw T tails 12-18 km (GX22c/d widened there).
- **Killing test**: one seed, same recipe. Kill if member T corr 5-12 x 12-18 at 0-50 deg does not fall by at least 0.2, or crps/tw T 12-18 worsens > 0.5 %. The current gate cannot see the gain, so p18/p1 must be reported beside it.
- **Closest tries**: GX22c/d (cross-corr loss on pre-splice data, T included; T tails lost) and GX22k (fade). This changes the target itself and keeps the stratosphere anchored.

### B. Runtime T band map per latitude zone (no training)
- **Change**: e = standardised T anomalies, G = 4 band means; e += (e@G)(A - I)L, then restore each level's sd. A = optimal-transport map from member to residual band correlation, L = regression of levels on band means. Working code: `matheron_splice.py` part B; about 25 lines at runtime.
- **Evidence**: hydrostatic table above. **Expected**: bench CRPS cells ~0, vario T about +0.2 % worse (from the pooled map; the zone map was not scored on the bench).
- **Killing test**: finish `zone_map_score.py` (also holds stations out). Kill if the p18/p1 gain loses CI < 0.
- **Difference from closed `upper-copula`**: that one concerned 36-76 km. Do not simply stack B on A; refit after A.

### C. Case-conditional AR(1)-in-height small-scale noise (low priority)
- Fresh z per height, e_h = rho_h e_(h-1) + sqrt(1-rho_h^2) z_h, amplitude and length from `hn`, zero-init amplitude, differenced and divided by ts as in `_lowrank`; needs `lr_mult`.
- It is the only listed family that adds the missing per-level part, but the white-nugget result says expect ~0 [guess]. `EOFGenerator` in s25_models.py already has this draw; the ledger says H4 was not run.
- Init: `load_state_dict` is strict unless `train_only` is set (train.py l.1183-1200), so new keys must first be filled from `model.state_dict()`.

## 4. Alternatives compared on paper
| Design | New covariance? | Verdict |
|---|---|---|
| Mid-anchor, two-ended bridge, Haar, level+slope, full EOF | no: W' = R W, exactly init-compatible | conditioning only (step-to-level condition number u 110, v 139, T 787); H3b stays parked |
| Truncated EOF + residual | yes, through the residual draw | see C |
| AR / state-space / SDE in height | yes | `har` (GT1) exists in code; I found no result for it |
| Conditional normalising of increments | scale only | per-level spread already ~right (ratios 0.96-1.13) |
| Static Gaussian / t copula | yes | pooled version killed; zone-conditional T part = B |
| Low-rank + banded, conditional | yes | `lowrank` tried: early FAIL, later PASS on an older base with vario loss (0qo) |

Papers read (HTML, some only the first part): FGN 2506.10772 (32-d global noise; authors suspect it over-constrains covariance), SDL 2512.18815, low-rank copula 1910.03002, wind-profile generators 2503.02690, NN-Turb 2211.11580, wavelet score model 2208.05003. Not read: neural SDE, stochastic interpolants on 1-D signals, deep state-space models.

## 5. Killed
White per-height nugget; pooled correlation map or static Schaake for all variables; more noise dims as a rank fix; re-basing as a covariance fix; BR16-style and conv heads (already tie).

## 6. Unfinished / open
- `zone_map_score.py` was stopped before giving results: B is not checked on held-out stations, nor on the bench cells.
- Does the product build pressure by integrating member T? If it does not, the p18 gain does not reach the user. Not checked.
- Whether the shipped post chain changes T coupling: not checked (another report says SimSchaake leaves T alone).
- A's fit should use the real i5e_base draws; no B5 file for that model was found.
- The band map uses the truth's residual correlation, which includes state-dependent mean error, not only spread.
