# Tempest-ARKNET: the four main weaknesses

*Compiled 2026-12-07 from `docs/results/REBUILD_LOCAL_EXPERIMENTS.md` (main log), `docs/plans/MASTER_PLAN.md` (OPEN table, rows 0bl–0bv), `docs/results/GLOBAL_PROJECT_REPORT.md` (G3/G4 global holdouts, climatology blend), `docs/plans/DATA_TO_GET.md` (D21, D24) and `To-do-Concise.md`. This is a reading guide: it adds no new results. Every number is copied from those files. When an older number disagrees with a later one, the later number is used, and the older one is kept only where it explains a decision.*

---

## 0. How to read the numbers

| Term | Meaning |
|---|---|
| **DEV bench** | Held-back balloon soundings from 2022–23, n = 1056 cases. Unless a section says otherwise, this is the scoring set. |
| **CRPS % vs X** | Change in CRPS against reference X. **Negative = better.** The main references are `t43_am_daily` / T43a (the old in-house baseline), Earth-GRAM 2016 / 2024b / 2026, and the station balloon climatology. |
| **pt** | Percentage points between two arms. Seed noise is about ±[GRAM value withheld] pt on most cells and up to ±[GRAM value withheld] pt on variograms. |
| **twCRPS** | Tail-weighted CRPS. `spd>q90` = strong-wind tail; `T<q10` = cold tail. |
| **miss 5-95 / 1-99** | How often the truth falls outside the ensemble's 5–95 % (or 1–99 %) range. A calibrated 100-member ensemble gives about **0.118 / 0.039**. Higher means too narrow. |
| **ss** | Spread/skill. 1.0 is calibrated; < 1 means overconfident. |
| **On-network / leave-out** | On-network means the DEV stations were in training. Leave-out (`ra38_lso_ft`) means the DEV stations were removed from training, so it measures transfer to unseen sites. |
| **Rough quarter** | The 25 % of DEV cases on the roughest terrain (tf_sd8 ≥ 82 m): 264 cases, 11 stations. |
| **Ladder rule** | A line is closed only after 5–10 failed variants or a proven dead end (memory: *tune promising lines*). |
| **Current recipe** | `sb11s_i5f_rhmix025` (i5f_ft family), plus the post-hoc spread fixes RA63b (layer-mean wind, k 1.1 above 2 km) and DN1b (density at 5 km, k 1.1). How it got here: T46c → T59h → T59j → T59p → SB4 → i5f_ft → SB11s. |

---

## 1. Weakness 1: the lowest kilometre (OPEN-04)

### 1.1 The problem today

- **Where a long station balloon record exists, the station's own balloon climatology beats the generator at 0–1 km.** The current T gap is about −3.9 % in the climatology's favour.
- The cause is the shape of the near-surface distribution, not its mean or spread. Members carry **too few night inversions**:
  - 10–200 m inversion share: members 0.19, soundings 0.26–0.27.
- **Boundary-layer height (BLH)**, dry bulk Richardson method from 50 m, CRPS % vs t43:

  | Arm | 2023 | 2022 | 80 % coverage (2023 / 2022) | Inversion share |
  |---|---|---|---|---|
  | i5f_ft (current) | −0.1 | −1.7 | .54 / .52 | 0.19 |
  | Best training fix so far (RA78f) | −1.8 | −1.7 | .56 / .55 | 0.24 |
  | Station balloon climatology | −16.5 | −20.4 | .78 / .76 | 0.27 |
  | Own-station chain (`mix_schaake`) | **−13.9** | | .80 | (BLH ≤ 100 m share .39 = truth .39) |
  | Earth-GRAM 2016 | tie | tie | | [GRAM value withheld] |

- RA78f put the inversions back in, but members ran **0.3–0.55 K too warm** at 10–1000 m. **RA78g** (de-biased balloon departures) is training now.

### 1.2 How the gap was found

- **Station balloon climatology baseline (2026-12-03).** At 0–1 km it beats T46c by [GRAM value withheld] to [GRAM value withheld] % and GRAM 2024b by +7 to +14 %. That finding started the T59 line.
- **T59h** (first adopted fix). Gap to station climatology at 0–1 km: u [GRAM value withheld], v [GRAM value withheld], T [GRAM value withheld], ushear [GRAM value withheld] %. That is about half of T46c's gap ([GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] %). Against GRAM 2016 it is already ahead: u 0–1 −[GRAM value withheld] %, T 0–1 −[GRAM value withheld] %.

### 1.3 Training-side experiments (balloon targets near the ground)

| ID | What was tried | Key numbers (vs T43a unless stated) | Verdict | Why it stopped / what it taught |
|---|---|---|---|---|
| **T54** | 32 station wind-climatology inputs (mean, log-SD) | v 12–18 vs GRAM 2024b [GRAM value withheld] → [GRAM value withheld] (seed noise); u 0–1 −[GRAM value withheld] → −[GRAM value withheld]; T 0–1 −[GRAM value withheld] → −[GRAM value withheld] vs 2024b; vario u [GRAM value withheld] worse | NOT ADOPTED | Input-side wind climatology carries nothing new. Code kept as opt-in `wind_inputs`. |
| **T59a** | Fine-tune on balloon u/v/T at all heights | u 0–1 **−3.1**; T 5–12 **+4.4 worse**; T miss .138 / .048 (vs .125 / .042) | NOT ADOPTED | Balloon-minus-ERA5 T departures above 1 km (sonde radiation and lag biases) spoil free-troposphere T. |
| **T59a_long** | T59a, 8000 steps | u 0–1 −3.6, v −1.9, ushear −3.9, tw spd 0–1 −15.2; T 5–12 +5.0 | NOT ADOPTED | Longer training helps low wind, but T stays broken. Pointed to T59d. |
| **T59c** | Balloon targets ≤ 1 km only, fading to 0 by 3 km | u 0–1 −3.1; T 5–12 fixed (+0.4); **vario v +13.1**, minT +8.5, jetmax +3.2 worse | NOT ADOPTED | The seam at 1–3 km breaks vertical structure. |
| **T59e** | T59c + distillation to the frozen T46c | vario v +12.7, minT +8.0; u 0–1 −2.3 | NOT ADOPTED | Distillation does not repair the seam. |
| **T59d** | Balloon u/v at full height; T stays ERA5 | vs GRAM 2016: u 0–1 −[GRAM value withheld]; T 5–12 −[GRAM value withheld] (fixed); **minT −[GRAM value withheld] (collapse)**; T miss [GRAM value withheld] / [GRAM value withheld] | NOT ADOPTED | The T collapse came from switching the departure bank off. |
| **T59h** | T59d + departure bank on T only | u 0–1 −3.2; T 0–1/1–5/5–12/12–18 −1.6/−1.2/+0.1/+0.5; T miss .119 / .038 | **ADOPTED** (later superseded by T59j → T59p → … → i5f_ft) | First working near-surface fix. Halved the gap to station climatology. |
| **H1a** | Frozen T46c trunk + a small zero-initialised terrain head ([GRAM value withheld]k params) | u 0–1 vs GRAM −[GRAM value withheld] vs −[GRAM value withheld]; T −[GRAM value withheld] vs −[GRAM value withheld]; validation loss barely moved | REJECTED | The head got no true Δz (`oro_m` was passed as both site and grid height), so it had nothing to learn. |
| **H1b** | True-Δz head on frozen T59p | NULL: the head did not learn (= T59p) | NULL | A true Δz alone carries no learnable signal. |
| **BUFR1 A/B** | Higher-resolution BUFR 0–2 km soundings in the fine-tune data | u 0–1 −2.8 (B) vs −2.9 (A) | TIE, not adopted | Twin check (7,036 pairs): IGRA does *not* under-read inversions (share 0.251 vs BUFR 0.248). So the inversion gap is a model problem, not a data-resolution problem; the D11 BUFR extension was dropped. |
| **RA78c** | Fair variogram score in the fine-tune (weight [GRAM value withheld]) | BLH −[GRAM value withheld] / −[GRAM value withheld] (= i5f_ft); inversions [GRAM value withheld]; vario v [GRAM value withheld] pt | FAIL | A variogram term does not reach 10–200 m structure. RA78d (higher dose) dropped. |
| **RA78e** | Inversion-tail loss (`inv_tail_weight` 0.5) | BLH +0.7 / −1.2; inversions still 0.19 | FAIL | **Root cause found:** the fine-tune T targets were ERA5, whose inversion share is only 0.23. A loss cannot teach inversions the targets lack. |
| **RA78f** | Balloon T departures up to 1 km in the targets (fade to 0 by 3 km) | BLH −1.8 / −1.7; cov .56 / .55; **inversions 0.24 / 0.23**; T 0–1 −0.4 (i5f −2.4); **tw T>q90 0–1 +20.4** | PARTIAL, not adopted | Inversions came back, but members run warm by the mean balloon-minus-ERA5 offset (table below). T 5–12 km unharmed. |
| **RA78g** | RA78f with the offset removed per station and calendar month (`scripts/global/debias_departure.py`) | De-biased targets: mean offset 0, inversion share 0.26 (= soundings) | **RUNNING** (started 08:38) | Gate: BLH50 2023 ≥ 2 pt better than i5f_ft, inversion share ≥ 0.22, \|T bias\| ≤ 0.15 K at 10–1000 m, no t46 cell > 0.5 pt worse. |

**The warm offset behind RA78f.** Mean balloon-minus-ERA5 T departure, in K. It is steady across decades and launch hours, so it is a station-vs-grid offset, not instrument bias:

| 10 m | 50 m | 100 m | 200 m | 300 m | 750 m | 1250 m | 2000 m |
|---|---|---|---|---|---|---|---|
| +0.14 | +0.25 | +0.35 | +0.47 | +0.51 | +0.51 | +0.42 | +0.24 |

### 1.4 Post-hoc route: blend in the station's own climatology (E-series, I8)

This route works, but only where a long balloon record exists.

| ID | What | Numbers | Verdict |
|---|---|---|---|
| **E3** `mix_cap05` | Mix the station climatology into the members (cap 0.5) | u/v/T 0–1 −4.5 / −3.1 to −3.4 / −5.2 to −6.3 %; minT −10.2 % | Works |
| **E4** `mix_schaake` | E3 + Schaake reordering, scored on 2024 | u/v/T 0–1 −6.0 / −2.9 / −5.6 %; T 5–12 +1.1 % worse; BLH 2023 −13.9 %, cov .80 | Works (opt-in) |
| **E5** | Schaake templates from the nearest station's balloons for a site without its own record | Keeps ~75 % of the gain overall; ~90 % within 1,000 km | Works close to a station |
| **E6** | Climatology mixture from the nearest *other* station's balloons instead of your own | The fitted weight is ≈ 0 | The gain is site-specific |
| **I8** | Few-sounding adaptation (bias + spread shrinkage, then residual mixture) | N = 30: u −2.3, v 0, T −0.5 to −0.6 vs E3 u −4.5, T −5.2 | FAIL, closed. T needs a multi-year record. |
| **I8 v3** | Pool the 3 nearest stations | No gain (best kappa says ignore neighbours; stations sit a median 2,224 km apart) | Not testable here |
| **I8 v4** | E3 with the record cut to N soundings | N 300 → about half the gain; N 3000 → 85–90 %; full: u −4.9, v −2.7, T −4.1 | Product rule: residual mixture below ~300 soundings, climatology mixture above |

Side finding from I8 v4: keeping only complete soundings loses near-surface T skill (N 3000: T 0–1 −3.8 with all soundings vs −2.5 with complete ones only). Incomplete soundings carry the low-level information.

### 1.5 Related: launch-day observation head (RA77)

RA77 is not a fix for OPEN-04 itself, but it is the near-surface product for a launch with a ground station. It uses real ASOS observations, scored at 50–1000 m as CRPS % vs the i5f_ft prior, on 2022 (83 cases):

| Arm | u | v | T |
|---|---|---|---|
| EnKF (nominal R) | −38.7 | −31.2 | −29.6 |
| RA77b (exact-obs head, PASS on all 6 synthetic gate parts) | −39.2 | −32.8 | −31.0 |
| RA77h (per-variable obs-error multiplier) | −39.5 | −32.5 | −35.5 |
| **RA77i** (half the rows at nominal error; real-obs candidate) | −39.3 | −32.1 | −35.4 |
| RA77j (75 % at nominal) | −39.3 | −31.3 | −34.5 |

- **Line closed.** The obs-error share is a single dial between sonde precision and real-obs skill. RA77i is the candidate for real observations; RA77b is the candidate for exact observations.
- **RA77c** (EnKF increment as an input) is deferred: the sampler draws members one row at a time, so the head never sees an ensemble.

### 1.6 What is still open

1. **RA78g** result. Then either RA78h = RA78g + `--agl-frame` (if still warm), or T targets up to 1.5 km (if the bias is gone but BLH has not moved 2 pt).
2. **I8b**: low-level climatology quantiles (T 0–1 km q10/q50/q90, inversion frequency by month and hour) as generator inputs, to carry part of E3 to sites without a station. Not run.
3. An inversion-aware T head (sign mixture on low dT/dz). Lower priority now that the data fix moves the members.
4. Gust side: the gust module is fitted on only 2 US sites. No global ASOS/ISD gust judge exists.
5. σw output (T14) is blocked on data: it needs ERA5 sshf (D22) and a vertical-velocity truth.

---

## 2. Weakness 2: member realism (physics of individual members)

### 2.1 The problem

The ensemble mean and the CRPS are good, but **individual members are not physically realistic.** This matters for any user who flies a single member, as in Monte Carlo trajectory work.

**Physics check (RA1, members vs balloons):**

| Property | Members | Truth | Note |
|---|---|---|---|
| Wind turning 10 m → 1 km, NH | +5.6° | +20.9° | ⅓–½ of the real value |
| Wind turning, SH | −6.7° | −13.5° | |
| Turning of the ensemble mean | +14.6° / −17.8° | | The mean turns; members do not |
| ERA5 itself | +20.1° | +22.0° | The base data is fine |
| Night strong inversions | 6.4 % | 11.9 % | |
| Daytime superadiabatic layers (near surface) | 19 % | 34.9 % | |
| T bias day / night | +0.54 / −0.26 K | | |
| Tropical tropopause height sd | 2.3 km | 3.2 km | |
| Jet p90 | 53.8 m/s | 56.1 m/s | |

- **Cause of the weak turning:** the member noise at 10 m and at 1 km is decorrelated in direction, so averaging over members recovers turning but single members lose it.

**Aloft (round 2), members vs truth:**

| Property | 1–5 km | 5–12 km | 12–18 km |
|---|---|---|---|
| Superadiabatic share (members) | 2.7 % | 3.1 % | 1.4 % |
| Superadiabatic share (truth) | 0.4 % | 0.2 % | 0.1 % |
| **Ri < 0.25 layers (members)** | **8.1 %** | 9.0 % | 5.8 % |
| Ri < 0.25 layers (truth) | 4.2 % | 4.4 % | 3.4 % |

**Other structure faults:**

- **Lapse rate, 1–5 km.** Members: p99 +4.0, p1 −11.2, sd 2.78. Truth: p99 +6.4, p1 −9.6, sd 3.19. Members are too narrow on the stable side and too wide on the unstable side.
- **T seesaw** (RA26: correlation of T departures at 8 km and 16 km). Extratropics: −0.06 vs −0.24 in the truth. Tropics: +0.02 vs −0.62. Members miss the tropopause seesaw.
- **Vertical correlation at a 4 km lag.** T: 0.37 vs 0.26 (too coherent). u: 0.59 vs 0.70 (not coherent enough).
- **Skew** (RA33). T at 10 m: −0.06 vs +0.27. T at 16 km: +0.20 vs −0.17, the wrong sign.
- **Inversion cases are under-dispersed** (RA37): RMSE 5.90 vs spread 5.34.
- **Too smooth below 300 m** (D5): curvature 3.65 vs 4.81, sign-flip share .190 vs .298. This is why the Monin-Obukhov surface-layer idea (idea 5) was rejected: there is no structure for it to shape.
- **Tropopause** (RA64): +228 m too high overall, with ss 0.84. This is a mid-latitude winter fault: mid-latitudes +392 m, DJF +397 m. By truth height, model minus truth is **+1150 m for tropopauses at 5–9 km**, +339 m at 9–13 km and −215 m at 13–17 km. The model rarely makes low (folded) tropopauses. The model is worse than the station climatology on tropopause height in the tropics (+6.2 %) and the mid-latitudes (+3.3 %).

### 2.2 Experiments

| ID | What was tried | Key numbers | Verdict | Why it stopped |
|---|---|---|---|---|
| **RA2p** | Rotate the whole member to match the turning | v 0–1 −1.8 → −1.1 % (worse) | FAIL | Rotating the mean hurts the score. |
| **RA28** | Rotate only the member's departure | NH member turning **+3.3 → +19.3°**; CRPS neutral | Realism candidate only | Fixes the physics at no cost, but does not improve the score. Kept as an option, not default. |
| **RA22** | Convective adjustment (post-hoc) | Superadiabatic 2.39 → 0.94 %; score neutral | Realism candidate | Same reasoning as RA28. |
| **RA24** | Vector shear energy score (`shear_vec_es_weight` 0.1 / 0.3) | Every cell identical; Ri 8.1 % | NULL | |
| **RA24c** | Same at weights 1.0 / 3.0 | ushear −4.1 / −4.2 vs −3.8 (noise); Ri 8.0 %; superadiabatic 2.7 % | NULL | **Diagnosis:** the Ri excess comes from T instability, not from too much shear, so shear losses cannot reach it. |
| **RA23a** | Superadiabatic hinge penalty 0.1, applied ≥ 2 km | Same as i5f_ft everywhere (u/v/T 0–1 −3.4/−1.8/−2.4); T 4 km correlation 0.34 vs 0.37 | NULL | |
| **RA23c** | Penalty 0.03, ≥ 2 km | Superadiabatic 2.7 → 2.1 / 0.8 / 0.4 %; Ri 7.4 %; lapse sd 2.68 | PARTIAL | Missed the gate (superadiabatic ≤ 1.5 %, Ri ≤ 7 %) because 1–2 km was not penalised. |
| **RA23d** | Penalty 0.03, ≥ 1 km | **Physics PASS:** superadiabatic 1.0 %, Ri 6.3 %, lapse sd 2.55, p99 +3.4. **Score FAIL:** tw T<q10 0–1 −3.1 → −1.7; rough +2.6 → +3.7 | FAIL | The hinge also removes real inversions and narrows spread. |
| **RA23e** | Penalty 0.01 | Superadiabatic 1.4 %, Ri 6.8 %; cold tail 0.7–0.9 pt worse in 3 domains | Narrow FAIL | The dose curve offers no setting that fixes physics without costing the cold tail. |
| **RA23f** | Hinge on the ensemble-mean lapse rate | = i5f_ft; superadiabatic 2.4 %, Ri 7.8 % | FAIL | |
| **RA23g** | Dry convective adjustment (post-hoc) | Every cell ties; superadiabatic **0.00 %**; Ri 8.1 → 8.5 % (worse) | Realism candidate only | Removes T instability completely, yet the Ri excess remains. **That proves the remaining Ri excess is on the shear side.** |
| **RA63b** | Layer-mean wind spread × 1.1 above 2 km (post-hoc) | ss .89 → .98; miss .155 → .123 | **ADOPTED** | Fixes a layer-mean spread fault. Not a structure fix. |
| **DN1b** | Density at 5 km spread × 1.1 | ss .84 → .96; miss .20 → .15; CRPS −1.0 % | **ADOPTED** (DN1c per-season: FAIL) | |

### 2.3 Why the line is paused, not closed

- Every fix tried so far either changes nothing (RA24, RA23a/f) or fixes the physics at a cost to the tail score (RA23d/e).
- The post-hoc fixes (RA28, RA22, RA23g) are **score-neutral realism options**. They could be offered to users who fly single members, but they are not defaults.
- The **shear side of the Ri excess is untouched.** The lapse-rate fixes proved they cannot reach it (RA23g: T instability 0 %, Ri still 8.5 %).

### 2.4 Not yet tried

| Idea | Targets |
|---|---|
| **RA25**: deep coherence of u | u correlation at 4 km lag 0.59 vs 0.70 |
| **RA26**: two-mode T noise | Tropopause seesaw (tropics +0.02 vs −0.62) |
| **RA33b**: skew | T skew wrong sign at 16 km |
| **RA35 / RA50**: persistence | Time structure |
| **RA66**: lapse-rate loss at 8–16 km (CRPS on dT/dz, weight 0.05) | Tropopause bias and low tropopauses (moved ahead of RA65) |
| **RA65**: tropopause climatology as an input | Tropopause bias (would not fix it alone: the climatology is not where the model fails) |
| Shear-side Ri fix | The remaining Ri excess, e.g. shear structure in the departure bank, or a gradient-reach check |

---

## 3. Weakness 3: places with no balloon station (OPEN-03)

### 3.1 The problem

**Every headline number is measured at balloon stations, and most of the fine-tune gain is memorisation of those stations.**

| Fact | Numbers |
|---|---|
| Share of each station's mean ERA5 offset that is station-specific | **73–100 %** |
| Share predictable from location | T: 11–27 %. u/v: 0–9 %. |
| Resulting error the model cannot see near the surface | About 0.8–1.1 K |
| Tropics: training rows vs area | 13.2 % vs 25.9 % |
| 75–90° latitude: training rows vs area | 1.2 % vs 3.4 % |

### 3.2 Leave-out tests (DEV stations removed from training)

u / v / T at 0–1 km, CRPS % vs t43:

| Arm | All DEV u / v / T | Rough quarter u / v |
|---|---|---|
| i5e_base (no fine-tune) | +0.0 / −0.3 / +0.4 | |
| i5f_ft (on-network) | −3.3 / −1.8 / −2.4 | −6.4 / −3.4 |
| **ra38_lso_ft (leave-out)** | −0.4 / +1.0 / −0.2 | **+0.1 / +0.1** |

- **Leave-out v miss is 0.130**, so the leave-out ensemble is too narrow (overconfident) at new sites.
- **RA60** (derived quantities at leave-out sites):
  - The jet-speed bias fix does transfer: −1.2 → −0.2 m/s.
  - The fine-tune narrows the layer-mean wind (miss .125 → .159).
  - The +220 m tropopause bias is inherited from the base model.
  - Density at 5 km is under-dispersed.

### 3.3 Experiments

| ID | What was tried | Key numbers | Verdict | Why it stopped |
|---|---|---|---|---|
| **I5i / RA38c** | New station-level terrain feature | On-network rough u/v −7.0 / −3.9 (2 seeds, +0.3 to +0.6 pt); T 12–18 +1.0 to +1.2 worse. **Leave-out:** rough u −0.8 (+0.9 pt, does transfer), but T 12–18 +1.5 (1.4 pt worse) | Not adopted | The terrain gain transfers, but it costs upper-air T. |
| **I5m** | z3k splice (I5i below, i5f above) | Keeps the gain, but variogram [GRAM value withheld] / [GRAM value withheld] | FAIL | The splice breaks vertical structure. |
| **I5n** | Optimal pairing of two networks | Variogram [GRAM value withheld] / [GRAM value withheld]; rough −[GRAM value withheld] / −[GRAM value withheld]; leave-out u −[GRAM value withheld]; T 0–1 [GRAM value withheld] worse | PASS candidate | Needs two networks at run time. Composite score in RK1: −[GRAM value withheld] (misses −2 / −[GRAM value withheld]). |
| **I5o** | One network, terrain head only (`terrain_head_only`) | Rough v −2.7 vs −3.9 | FAIL | |
| **RA44** | Location bias head (6 arms) | T worse in every form; anomaly-only at leave-out T 0–1 +1.4 | **CLOSED** (proven dead end) | Location cannot predict a station's offset (only 0–27 % is predictable). |
| **RA40** | Area-balanced fine-tune (`lat_band_weight`) | Tropics within 0.3 pt; polar tail 1.0–1.4 pt worse | **CLOSED** (NULL) | `balance_groups` already over-weights the poles. |
| **RA41** | Area-weighted headline score | No ranking change | Diagnostic | The station-weighted headline is not hiding a ranking. |
| **RA42** | Is the 16 km offset sonde type? | u 16 km: 13 % sonde type. T 16 km: 21 % (Russian codes 32/35 run 1.2–1.5 K cold). | Diagnostic | Mostly real, not instruments. |
| **RA8a / D7 (radio occultation)** | Is the polar cold tail a sonde artefact? | The model's polar cold tail matches RO within 0.2 K. The Antarctic warm median was withdrawn as a seasonal-mixing artefact. | Diagnostic | Not a sonde artefact. |
| **RA75a** | Learned terrain head (`terrain_head_flow`) | On-network rough −7.0 / −4.6; **leave-out +2.7 / +1.5** | FAIL | Worse than no head off-network. |
| **RA75b** | Flow-physics inputs only, weight decay 1e-2 | −7.0 / −4.0; leave-out +1.3 / +0.9 | FAIL | |
| **RA75c** | No trunk state | −6.9 / −3.5; leave-out +0.4 / +0.2 | FAIL | |
| **RA75d** | Weight decay 1e-1 | −6.9 / −3.5; leave-out +0.3 / +0.2 | FAIL | 0.1–0.2 pt worse than no head off-network. |
| **RA75e** | Early stop on 162 held-out stations (118,436 rows) | −6.5 / −3.4; leave-out +0.1 / +0.1 | FAIL, **line PARKED** | Held-out loss is best at the first check (step 250) and never improves. Whatever the head learns from balloon stations is station identity, not terrain. |

### 3.4 Global model (G-series, from GLOBAL_PROJECT_REPORT.md)

| Test | Result |
|---|---|
| **G3 continent:** unseen IGRA stations | PASS (T −0.02 K, wind ≤ 0.12 m/s) |
| **G3 block cross-validation** | v1 FAIL. v2 (adds local-climatology inputs) wins all 5 folds. |
| **G4 global holdouts** (Köppen, continent, kNNDM, rotate-longitude) | **FAIL for v2 and v3.** v3 (raw lat/lon removed, climatology surface inputs added) beats v2 in every failing fold; rotate-longitude 0.259 → 0.000 K. Passes: Köppen C and D, North America, Europe, kNNDM. Fails far from the training data: **polar** (Antarctic interior extrapolation), **ocean moisture**, surface pressure at held-out stations. Africa and Asia are among the failing continent folds. |
| **Climatology blend** (blend toward a 2° table, gated by the dissimilarity index outside the area of applicability) | Bands worse than climatology 39 → 19. Antarctic T 0–1 km −1.20 → −0.004. **Still does not pass the gate.** A simple bias shift cannot help, because the sign of the error differs by region. |
| **G6** (final 2026 holdout) | Not run, by design (reserved). |

What ships today is an AOA flag (`aoa`, `aoa_r`; r > 1 means outside the training domain), plus the blend toward the 2° climatology there. Both reduce the failure; neither removes it.

### 3.5 Why the line is parked

- With balloon data alone there is no way to measure off-network skill that is independent of the balloon stations. Every learned terrain or location correction (RA44, RA75a–e) fits station identity.
- **What would reopen it:**
  - **D24**: IAGOS aircraft take-off and landing profiles, 0–12 km, 2022–23, at airports more than 150 km from any IGRA station. Used for scoring, not training. Free registration; likely < 2 GB. Priority raised 2026-12-07. It needs the user's OK before downloading.
  - Or a terrain head with explicit **terrain-only inputs**, with no features that can locate a station (RA75f idea, not run).
- **Not affected:** the I5n two-network candidate (adoption blocked on cost) and the E5 nearest-station Schaake templates for sites within 1,000 km of a station.

---

## 4. Weakness 4: strong-wind tail at 1–5 km

### 4.1 The problem

- Tail-weighted CRPS for wind speed above q90, against Earth-GRAM 2016:
  - **+2.6 % worse at 1–5 km** (current rocketry table).
  - When first measured (T44, older model): +9.3 % at 0–1 km and +3.4 % at 1–5 km. The 0–1 km cell has since flipped to a win (−5.3 %).
- **Cause: false alarms, not missed events** (T46 diagnostic). Too many members exceed q90 on calm days:
  - False-alarm rate [GRAM value withheld] vs GRAM [GRAM value withheld]; hit rate [GRAM value withheld].
  - Member sd [GRAM value withheld] vs GRAM [GRAM value withheld].
  - The source is the wind departure bank: false alarms went from .105 (t1_base) to .198 (uv14) when it was added.

### 4.2 Experiments

| ID | What was tried | Key numbers | Verdict | Why it stopped |
|---|---|---|---|---|
| **T45** | Speed-tail loss weight 0.5 | 0–1 +6.8, 1–5 +2.3; ushear +1.4 worse; miss1-99 .035 → .040 | Not adopted | Hurts shear and calibration. |
| **T45b** | Weight 1.5 | u miss .042 | Not adopted | The cost grows faster than the gain. |
| **T46** | Scale the departure bank down at low heights | 0–1 +3.0, 1–5 +1.7; FA .165 | Partial | |
| **T46b** | Fade the bank to 0 | 0–1 −4.2, 1–5 +1.2; FA .125; **miss1-99 .045** | Not adopted | Too narrow. |
| **T46c** | Bank × 0.5 | −1.8 / +1.5; FA .142 | **ADOPTED** (seed check T46d −1.5 / +1.7) | Best balance of false alarms and calibration. |
| **T47** | Flow-dependent departures (calm days get less spread) | 1–5 km +2.7 | Rejected | |
| **T18** | Ballistic-wind loss (`bwind_weight` 0.3) | All 4 bwind cells tie (+0.1 to +0.2); v miss .119 → .121 | Not adopted | A height-weighted mean is a sum of levels the loss already trains on. **Wind CRPS is input-limited, not loss-limited.** |
| **T59o** | Wind bank × 0.8, height-smoothed | u 0–1 −2.3 (vs −3.0); tw spd 1–5 −0.4 vs T59j −0.1 (noise) | Not adopted | The tail is not a bank-spectrum problem. |
| **T59q** | Speed-tail weight [GRAM value withheld] on balloon targets | −[GRAM value withheld] pt vs T59p; vs GRAM [GRAM value withheld] | Not adopted | |
| **WT2** | Post-hoc spread shrink (`spread_shrink.py`): cells95 | 1–5 vs GRAM [GRAM value withheld] (tie); miss [GRAM value withheld] / [GRAM value withheld] | Candidate | all95 over-sharpens ([GRAM value withheld] / [GRAM value withheld]). |
| **WT2b / WT2c** | cells90 / cells95t / 0.975 | cells90 too narrow (v miss .137); cells95t the candidate; 0.975 → +2.1 (linear dose) | Candidate | |
| **WT3** | Bank scale 0.55 / 0.6 in the model | Within 0.1 pt | FAIL | |
| **WT4** | WT2 out of sample (b5_t59p_b5f, 2019–21, 1,538 cases) | No CRPS gain; misses pushed past nominal | **Not confirmed** | The DEV gain did not transfer, so the shrink is not adopted. |
| **WT5** | Speed de-bias | | Low priority, not run | |

### 4.3 Why this is close to a ceiling

- **Speed-tail diagnostic** (T59p vs GRAM 2016, pooled q90):

  | | Tempest | GRAM 2016 |
  |---|---|---|
  | Members above q90 on calm cases | .084 | .051 |
  | Observed > q90 with PIT > .95 (event outside the ensemble) | .332 | .565 |
  | twCRPS | .3978 | .3983 (**tie**) |
  | twCRPS from calm cases | .0523 | .0339 |
  | twCRPS from events | .3455 | .3644 |

  Tempest loses on calm days (false alarms) and wins on the real events (it misses far fewer).
- **H3a analog ceiling.** A k = 100 nearest-neighbour conditional climatology on the same 72 inputs matches the generator within 0.5 pt for u at 1–5 km and v above 1 km. **These cells are at the input ceiling:** more generator tuning cannot move them, only new information can.
- **WT1** (vs GRAM 2026). The losing cells are tropics 1–5 km (gap [GRAM value withheld]) and mid-latitudes 5–12 km ([GRAM value withheld]). sb4 is over-spread there: tropics SD [GRAM value withheld] vs RMSE [GRAM value withheld], exceedance [GRAM value withheld], speed [GRAM value withheld]; GRAM SD [GRAM value withheld], exceedance [GRAM value withheld].
- **Rocketry review.** The [GRAM value withheld] % comes from false alarms. For rocketry, crying wolf on a calm day is the safer failure than missing a real high-wind day, which GRAM does more often.
- **RK1 scorecard** (composite vs i5f_ft):

  | Arm | Composite | miss90 / miss97 |
  |---|---|---|
  | GRAM 2016 | [GRAM value withheld] % | [GRAM value withheld] / [GRAM value withheld] pt |
  | GRAM 2026 | [GRAM value withheld] % | [GRAM value withheld] / [GRAM value withheld] pt |
  | i5n | −0.26 | −2 / −2.9 |
  | t45b | +3.6 | |

  No fork for rocketry.

### [GRAM value withheld] Rocketry table vs GRAM 2016 (current)

| Cell | CRPS % |
|---|---|
| u / v 0–1 km | −6.5 / −6.6 |
| shear u / v | −4.1 / −4.3 |
| Wind tail 0–1 km | −5.3 |
| T 0–1 / 1–5 km | −15.2 / −5.5 |
| **Wind tail 1–5 km** | **+2.6** (the only losing cell) |

### 4.5 Why work stopped, and what would restart it

- Eight training and post-hoc variants failed or did not transfer (T45, T45b, T46b, T47, T18, T59o, T59q, WT3, plus WT4 not confirming WT2).
- The analog ceiling (H3a) shows climate mode has no information left to separate a windy day from a calm one.
- **The real lever is day-specific information:**
  - **RK2:** Mode F (forecast mode) vs GRAM with a GFS mean, on 2023. The GFS-to-GRAM converter exists. It is gated on **22 GB of free RAM**: the Mode F peak is about 20 GB, plus the 2 GB floor.
  - Earlier evidence: Mode F's 0–1 km speed>q90 hit-minus-false-alarm gap is [GRAM value withheld] at day 0, vs about [GRAM value withheld]–[GRAM value withheld] for the generator (T48). On ERA5 2021, Mode F beat GRAM-with-forecast-mean in 48/48 cells (T35).
  - **D21** (cluster-stage multi-sensor set: HRRR 0–2 km columns, ASOS, GRUAN) for training-side information.

---

## 5. One-page summary

| Weakness | Status | Best result so far | Main blocker | Next step |
|---|---|---|---|---|
| **1. 0–1 km (OPEN-04)** | **Active** | Own-station chain BLH −13.9 % (needs a record). Generator RA78f restored inversions (0.24) but runs 0.3–0.55 K warm. | Station-vs-grid T offset in balloon targets | RA78g (training) → RA78h `--agl-frame` → I8b |
| **2. Member realism** | Paused | Post-hoc realism options (RA28 turning, RA22 / RA23g convective adjustment), all score-neutral | Ri excess is on the shear side; lapse fixes cost the cold tail | RA25, RA26, RA33b, RA66, a shear-side Ri fix |
| **3. No-station places (OPEN-03)** | **Parked** | I5n two-network PASS candidate; climatology blend 39 → 19 failing bands; E5 nearest-station Schaake ~75 % | No independent off-network truth; learned heads memorise stations | D24 IAGOS (needs your OK), or a terrain-only-input head |
| **4. Wind tail 1–5 km** | Stopped (ceiling) | T46c (bank × [GRAM value withheld]); WT2 cells95t ties GRAM on DEV but did not hold out of sample | Climate-mode input ceiling (H3a) | RK2 Mode F vs GRAM-with-GFS (22 GB RAM gate); D21 |

### Lessons that apply to all four

1. **Losses cannot add information that the targets or the inputs lack.** Examples: RA78e (ERA5 targets had no inversions), T18 (ballistic loss), RA24 (shear loss), H3a (input ceiling).
2. **On-network gains must pass the leave-out test before adoption.** Examples: RA38, I5i, RA75a–e.
3. **Physics fixes that narrow spread cost the tails.** Examples: RA23d/e, T46b, WT4.
4. **Balloon-minus-ERA5 offsets are station-specific and real** (73–100 %). They must be removed before balloon T can be used as a target (T59a, RA78f → RA78g).
