# lit_physics_structure: which physical structure should the generator be built on

Wrapped up early on the coordinator's instruction; unfinished checks are in section 5.
Data: B5 bench 2019-21, `b5_lr4nf4k_msw3b`, 875 complete cases, 100 members (NHex 452, tropics 210, SHex 213).
Scripts and outputs: `scripts_lit_physics_structure/` (`diag1`, `recolour`, `anchor_toy`).
Labels: **measured**, **read in code**, **inferred**, **guess**.

## 1. Bottom line
- The missing structure is one coupling: a warm troposphere goes with a cold lower stratosphere (corr about -0.55 in balloons, about 0 in our members). No new coordinate is needed.
- Read in code: the training target itself has it removed. Above 11 km the T target is an independent random draw from the frozen model.
- Fix at the cause (I1): pick the anchor draw that matches the row's own troposphere. Toy: target corr -0.01 -> -0.42..-0.47 with 8 draws, spread unchanged.
- Fix without retraining (I2): seam shift on T. ln p(18 km) CRPS -3.3 %, ES T -0.23 %, no measured cell worse.
- The network has no direct latitude or hemisphere input, and its v-T coupling is lost, with the wrong sign near the surface in the SH (I3).

## 2. Findings
**F1. T seesaw lost (measured, diag1).** Correlation of member deviations against obs residuals, T 5-9 km x T 15-18 km, obs / members: NH -0.53 / -0.09, SH -0.58 / -0.09, tropics -0.53 / +0.04. Tropics 9-12 x 15-18: -0.62 / +0.09. T-T block rms correlation error 0.21-0.33 (noise 0.04-0.06); u-u and v-v 0.065-0.114. Tropospheric T correlations are too high (tropics 3-5 x 5-9: 0.55 / 0.83).

**F2. Likely cause.** Read in code: `train.py:1400-1406` draws one random member of the frozen init model per row and `anchor_splice` (line 387) puts it above 11 km, with only the level at the seam matched (shift fades over 4.5 km). `cross_corr` sees pre-splice data (`cross_on_data`) but covers u and v only, and its T source band is 1-5 km (`s25_losses.py:64`), not 5-12 km. Measured in the toy: this construction gives a target correlation of -0.01 / -0.02 / -0.02 against -0.51 / -0.56 / -0.57 in the data. That the splice causes the member loss is inferred; whether the frozen base also lacks the seesaw was not checked.

**F3. Consequence for pressure (measured).** Error/spread of ln p(18 km) given the surface is 0.77: spread too large, because layer thicknesses do not compensate. At 5 and 10 km it is 1.03 and 0.97.

**F4. v-T coupling lost (measured).** SH v 1-3 km x T 0-1 km: obs -0.48, members +0.11. SH v 1-3 x T 1-3: -0.44 / +0.03. NH v 0-1 x T 0-1: +0.33 / +0.12. The obs sign flips with hemisphere, as poleward flow = warm advection requires. Read in code: `ignore_inputs=["lat","lon"]` removes latitude, so the hemisphere is only implied through climatology columns.

**F5. Low-level turning too small (measured).** Mean turning 10 m to 1 km: NH obs +15.0, members +9.4 deg; SH obs -17.2, members -7.4. The ensemble mean turns enough (+19.9 / -17.3). Earlier turning fixes were CRPS-neutral (RA1 / RA2p / RA28).

**F6. Wind spread deficit at 12-15 km (measured).** Error/spread u 1.19-1.23, v 1.23-1.36. This layer lies inside the 11-15.5 km fade zone; the link to the fade is a guess.

**F7. Static stability (measured).** Superadiabatic steps above 2 km: obs 0.12 %, members 2.33 %. Ri < 0.25: 0.68 % / 4.37 %.

**F8. Already right (measured).** u and v structure functions, 5-18 km, lags 0.5-8 km: member/obs 0.95-1.03. Wind spread along and across the mean wind is nearly equal (NH 9 km 14.3 / 14.7 obs) and skewness is mostly below 0.36.

## 3. Ideas, ranked

### I1. Coherent anchor draw (before Grace)
- **What changes** (`train.py`, about 25 lines, opt-in `ft_anchor_match_k`, default 1 = today). For each row, T only:
```
D   = K = 8 anchor draws of the row, as T levels          # anchor(c, M) already returns several
mu, sd = mean, std of D per level
a   = mean over 5-9 km of (data T - mu) / sd              # the row's own tropospheric residual
a   = a / rms(a)                                          # rms by zone, precomputed on <= 2021
s   = rho[zone] * a + sqrt(1 - rho[zone]^2) * randn       # rho about -0.5 (NH / tropics / SH), fitted <= 2021
u   = Phi(s);  k = floor(u * K)
ta_T = the draw whose mean T departure over 15-18 km has rank k
```
  then `anchor_splice` as now. u and v keep their present draw. Use a separate random generator, so that default runs keep their stream.
- **Mechanism:** u is uniform, so each draw is picked equally often on average and the anchor margin is kept while the dependence comes from the data.
- **Evidence (measured, toy with released members standing in for anchor draws):** corr K=1 / 4 / 8 / 16: NH -0.01 / -0.37 / -0.42 / -0.46; tropics -0.02 / -0.37 / -0.47 / -0.50; SH -0.02 / -0.40 / -0.47 / -0.51. Sd of the upper target 0.98-1.02 throughout. The toy ranks within the zone, not with Phi.
- **Caveat:** per-level CRPS cannot see this coupling. Only the energy score (0.1) and `cross_corr` can. Pair it with T pairs in `cross_corr`: source 5-12 km, destination 15-18 km, computed per latitude zone, weight 0.3, `ssr_weight` 0.1 kept.
- **Expected (guess):** about the I2 gains, learned natively; T 5-12 CRPS neutral.
- **Kill test:** one short fine-tune. Stop if member corr T 5-9 x 15-18 stays above -0.25, or crps T 12-18 worsens by more than its seed noise (0.52 %). Then 3 seeds.
- **Most likely to get worse:** tw T < q10 at 12-18 km (seed noise up to 2.4 %).
- **Closest earlier work:** GX22 T pairs, dropped in GX22h for a T-tail cell under a 1-seed rule (0jq later showed those cells differ between seeds); GX22k T fade, which moved the correlation only slightly and was later turned off for over-fitting. I1 keeps the anchor margin, which the fade did not.

### I2. Seam shift on T, post-hoc (no retraining)
- **What changes:** per member, for levels above about 9.5 km, in standardised departures z:
  `z'(h) = [z(h) + G(h) * mean(z over 5-9 km)] / norm(h)`.
  G(h) = (obs regression slope - member slope) x ramp(9 to 12 km), smoothed over 5 levels, one curve per zone; norm keeps the pooled variance. About 20 lines, 3 curves of 44 numbers.
- **Evidence (measured; held out by year x station fold; station-bootstrap 95 % CI; no reorder):** ln p(18 km) -3.26 % [-5.01, -1.64]; ES T -0.23 % [-0.37, -0.09]; vario T -0.01 % [-0.11, +0.10]; crps T 12-18 -0.10 % [-0.30, +0.10]; cold-point height -0.64 % [-1.35, +0.16]; minT -0.16 % [-0.68, +0.35]. Error/spread ln p(18 km) 0.77 -> 0.98. Superadiabatic share 2.33 -> 2.37 %.
- **With a rank reorder:** every per-level CRPS exactly unchanged, ln p(18 km) -2.99 % [-4.62, -1.41], ES T -0.20 % [-0.29, -0.10], superadiabatic 2.56 %.
- **No gain in:** density at 5-16 km (all CIs include 0), jet maximum, or the q-bar proxy. The benefit is pressure aloft and the joint T shape.
- **Selection caveat:** this was the last of several variants tried on the same 875 cases. Confirm once on another bench.
- **Next test:** PASS if ln p(18 km) CI < 0, no T cell worse than its seed noise, superadiabatic share up by no more than 0.1 point.
- **Closest earlier work:** SimSchaake on T (analog templates) cost vario T +0.9..1.4 %. This moves only T above the seam. If I1 works, refit G; it should shrink towards 0.

### I3. Poleward-wind frame (before Grace; overlaps with agent symmetry_frames)
- **What changes:** use v_p = sign(lat) * v in targets and v-climatology inputs, flip north-south terrain gradients the same way, flip back at output. Smallest version: add sign(lat) as an input and v_p-T pairs (0-3 km x 0-3 km) to `cross_corr`.
- **Mechanism:** advection and Ekman turning get one sign in both hemispheres, so SH rows can learn from NH rows. Pooling today's v-T pairs over latitude would cancel them.
- **Evidence:** F4 and F5 (measured). The gain is a guess: mainly joint scores, little per-level CRPS.
- **Risks:** a jump at the equator; the init checkpoint was trained in the east/north frame, so the full version needs a new base.
- **Kill test:** fine-tune with the smallest version. Stop if SH corr v 1-3 x T 0-1 stays above -0.2.

## 4. Killed ideas
- **Full Monge recolouring of T:** ES T -0.2 % and ln p(18 km) -2.9 %, but superadiabatic share rises from 2.33 to 4.6-5.4 %, with or without the reorder. I2 avoids this (measured).
- **Recolouring u, v, T together:** vario u and v +0.8..+1.3 %, CI > 0 (measured).
- **Tropopause-relative output coordinate:** UR6 and 0sn already failed here. Double tropopauses are reported in about 50-70 % of NH midlatitude winter profiles [6], so the coordinate is often ill-defined. I1 and I2 need no tropopause.
- **Along/across-wind or jet-relative frame:** spread is near-isotropic with small skewness (F8).
- **m^-3 spectrum loss:** wind structure functions already match (F8).
- **Ri loss:** closed line (BR5, 5b-d). F7 remains a real defect.

## 5. Unfinished
- Not run: low-level-jet frequency, double-tropopause share in members, pooled v-T coupling in the poleward frame.
- Not checked: whether the frozen base model has the seesaw (decides how much I1 can gain); whether F6 comes from the fade.
- Not studied: isentropic and log-pressure coordinates, theta / N2 / thickness as outputs, inertial oscillations, single-station thermal wind. QBO and sudden warmings: search summaries only.
- My variogram (p = 0.5, all 44 x 44 pairs, unstandardised) was not compared with `v3_e_score.py`.

## 6. Literature
No paper was read in full. "Part" = abstract or selected passages of the downloaded text; "snippet" = search summary only.
1. Lin & Emanuel 2024, PNAS, part: tropical lower stratosphere cools about 2 K per K of mid-tropospheric warming; 6 km against 17 km r = -0.88 (DJF climatology) and -0.76 (zonal anomalies), radio occultation. https://par.nsf.gov/servlets/purl/10524071
2. Seidel & Randel 2006, JGR, snippet: tropopause height anticorrelated with stratospheric T and positively correlated with tropospheric T on synoptic and monthly scales. doi:10.1029/2006JD007363
3. Birner 2006, JGR, part: 80 US stations, 1998-2002; inversion layer about 2 km thick above the tropopause, lost in ordinary averages. https://www.en.meteo.physik.uni-muenchen.de/~Thomas.Birner/papers/birner06-til.pdf
4. Fisher 2003, ECMWF, part: Derber-Bouttier change of variable, T = T_unbalanced + regression on balanced flow; I2 is a single-column analogue. https://www.ecmwf.int/sites/default/files/elibrary/2003/9404-background-error-covariance-modelling.pdf
5. Krüger et al. 2024, WCD, abstract only: ECMWF background about 1 K too warm at the tropopause; analysis still too smooth. https://wcd.copernicus.org/articles/5/491/2024/wcd-5-491-2024.pdf
6. Randel, Seidel & Pan 2007, snippet (download failed): double tropopauses NH midlatitudes about 50-70 % winter, about 10 % summer. https://impacts.ucar.edu/en/publications/observational-characteristics-of-double-tropopauses/
7. Zhang et al. 2017, Ann. Geophys., abstract only: one midlatitude station, 12 years; wind spectral slopes -2.6..-2.7 troposphere, -2.9..-3.0 lower stratosphere. https://angeo.copernicus.org/articles/35/107/2017/angeo-35-107-2017.pdf
8. Lindvall & Svensson, ECMWF slides 2016, part: models turn the boundary-layer wind less, and less variably, than radiosondes. https://www.ecmwf.int/sites/default/files/elibrary/2016/16644-wind-turning-boundary-layer.pdf
