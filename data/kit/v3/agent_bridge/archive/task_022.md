# task_022: Crucible: V4 parts B1-01, B4-01, B6-01, B2-01, then the stack

created 2026-12-25 10:32

## Question
# Crucible: V4 parts B1-01, B4-01, B6-01, B2-01, then the stack

Main wrote the five blueprints below (author is not the critic). Attack each one. The V4 code is merged and opt-in; its 59 staged jobs in `outbox/v4/jobs_v4.jsonl` are NOT queued and will not be used as they stand. A part that survives runs **seed 1 only** first, behind the V3 stack (`stack_base`, rows dr.14 and mr.84), so its reference is the V3 stack recipe and not plain `mr16_s100`, unless you show why that would be unfair.

**One canonical candidate per idea, so that nothing is tested twice:** `joint-profile-loss` = V4 B1-01 + PC2 c1. `spine-ashl-chart` = V4 B4-01 + PC2 c2 and c3. Name for each which form is kept (terms, weights, clamp, chart weight) and which rows die with it.

## What to answer, per part
Verdict SURVIVES / SURVIVES WITH CHANGES / KILL (code and salvage line); the final 8-field blueprint if you change it; exact config keys; the seed 1 rule in numbers; cost in GPU hours and GB. A cheap test on files that exist (2 minutes, CPU, 4 threads) that could kill the part before any training counts more than an argument.

## Checks the user asked for
**B1-01**
1. It must wait for the no-splice recipe `b1` (`configs/rebuild/pc2_b1_dr20_nosplice_emafix_s100.toml`): no joint loss may be trained across the broken splice at 11 km and above. `b1` itself is not queued and has no Crucible yet. Judge it too: our arm D (own balloon T) failed with a cold tail at 12-18 km and in polar winter; does the grid-frame T cure that, or is there a cheaper recipe without a splice (for instance balloon rows only up to the top of each sounding, on the siteT10 rows)?
2. Added on top of the shipped loss, is B1-01 diluted by it, or does it dilute it? Measure the size and the gradient share of every term, and the angle between the gradients, on finished members or a few steps from `mr16_base`. Then decide: add, or replace which terms? Remember that `layer_weight` .3 and `layer_cross_weight` .6 are in the V3 stack and already closed the v-T tie at 0-1 km.

**B4-01**
3. AT-SM-CRPS is inactive: it needs targets to 80 km, the training files end at 18 km, the flag refuses. Nothing in the verdict may rest on it.
4. The tie arm is rewritten: seed 1 first as a futility gate, not three seeds at once. Main's order: tie seed 1 -> full arm seed 1 -> only then seeds 2 and 3 of both. Is a tie on one seed readable at all? Seed noise is about .5 % CRPS per cell, member noise at 1000 members about .1 % (a4). Give the one-seed bound.

**B6-01**
5. Only FiLM and the Ri shear reach the sampler. Can this part be unblocked from B4-01 and get a clean 0-18 km screen of its own? The staged rows wait for the B4 verdict; the code only forbids `ri_shear` next to `nshear`. Main's view: yes, unblock, `ri_shear` alone first, FiLM as a separate arm, input dropout out.
6. The thermal-wind weight at 5.2 deg N is .3305, not .29114 (checked by Main: sin 5.2 / sqrt(sin^2 5.2 + sin^2 15)). Look for the wrong number in the code, the tests and the V4 papers, and say whether anything depends on it.
7. Your own task_021 says pairing makes about 70 % of the excess low Ri and advises closing the pairing line on the target side. `ri_shear` puts the pairing into the generator. Same dead end, or the missing piece? Also: FiLM takes the year as an input, so it extrapolates past 2018.

**Hygiene and resources, all parts**
8. **Climatology:** a surviving S2 screen must read the table refitted through 2018 and not the 2023 one. Main found that this is not wired: `rebuild_bench.py model` takes the `clim_*` inputs from the bundle's `clim_2deg.npz` (1991-2023); `--ztrop` replaces only the tropopause table. `mr16_s100` reads 52 such columns. Its training rows probably carry the old table too: check. Proposal: an opt-in `--clim FILE` for the bench, with reference AND arm benched on the same table, and training rows rebuilt on it. How large is the effect on 2019-21, and is changing the table only at bench time fair to a net trained on the old one?
9. **Disk:** about 39 GB free with a floor of 15 to 16, and the staged plan writes about 15 GB of bench files. Say what can be scored at fewer members or kept as scores only.
10. **B2-01 time:** about 70 min of bench per seed, plus about 5 h of base and 4 h of fine-tune. 39 network calls per member against the limits of 250 ms per call and 75 MB for the bundle: can it ever ship? If not, KILL now or name the cheapest distilled form. Main could not fill `latency_ms` and `bundle_mb` honestly; both are marked as guesses.

**Stack:** provisional. Judge only its rule (parts that passed alone; each keeps half its own gain) and which pairs of parts fight each other. The real blueprint is written after the parts are measured.

## Locks
Raw model only. Score on 2019-21, fit through 2018. No DEV look, no locked data, no holdout stations. Earth-GRAM only as ratios or W/T/L. Read-only for you: no commit, no queue entry. Write to the outbox as usual.
If all five pass, the attack was too soft: do it again.

Fact: `clim_2deg_fit2018.npz` does not exist yet; the refit is `python -m tempest.geo.clim_global fit --out data/kit/v4/clim_2deg_fit2018.npz --first-year 1991 --last-year 2018 --res 2.0` (Main runs it).

---
## 1. id_and_title
id: joint-profile-loss
title: One joint loss on the whole profile (canonical candidate for V4 B1-01 and PC2 c1)

## 2. target_bottleneck
target: iss.20 (no tie between wind and temperature); second: iss.07
gap: PC2 dossier: v* with T link +.03 in the members, +.2 to +.3 wanted. Our own cure is already adopted: layer_cross_weight .6 moved the v-T tie at 0-1 km from +.041 to +.293 (balloons +.29), base seed 1, row 0x71. So the gap left for this idea has to be measured on the V3 stack, not on mr16_s100.

## 3. thinking_move
move: ASSUMPTION_DELETER (deletes: per-level scores plus hand-picked pair terms are enough for the joint law)

## 4. exact_math_and_mechanism
equation: L = L_shipped + w [ a0 fES_1(X, y) / sqrt(D) + .25 fES_1(F(X), F(y)) + .5 fGVS + .25 CSig ]
  fES_1 = mean_i |X_i - y| - 1/2 mean_{i<j} |X_i - X_j|; F = (drift, largest q alpha 8-16 km, drag integral)
  fGVS = sum_edges w_e [ (mean g(X) - g(y))^2 - var g(X) / M ], g = |x_a - x_b|^.5, edges: 16 log-spaced lags and variable pairs per level
  CSig = signature-kernel MMD^2 of windows of the path
  PC2 c1 instead: energy score per level (.25), sliced score (.5), variogram score (.5). Main proposes one candidate only: the B1-01 code, tested as REPLACING the shipped pair terms, not added to them.
shapes: samples (B, m, D), target (B, D) -> scalar; fp32
fixes: FIXES. The joint terms give the raw members a gradient on links between levels and variables; nothing is done after sampling.

## 5. code_insertion_point_and_shipping
insertion: tempest/generator/s25_losses.py:263-266, defaults tempest/generator/train.py:210-217, terms tempest/generator/b101_loss.py:1-140
flag: b101_weight = 0.0 (off: the term is not built, bit for bit)
onnx: no change to the exported graph; training only, no torch at run time
bundle_mb: 0 added (training only)
latency_ms: 0 added (training only)
parity: the sampler is untouched, so member 0 is drawn as before for M=1 and M=100

## 6. graveyard_clearance
nearest: layer-cross-score (adopted), layer-cross-turning (open), the correlation loss closed at 0x7d, sliced and variogram losses in ideas.jsonl
difference: scores the full vector and flight quantities, where the adopted losses score sums and differences of layer means. Whether that is a new mechanism or the same signal again is the first question for the critic.

## 7. falsifiable_prediction
metric: VS cross 5 to 15 % lower than the same recipe without it, 2019-21, raw, no level over 1 % worse in CRPS
flight: spread of the landing distance closer to balloons; the direction is not known before the drift term is scored on the stack
why: correlated layers add up in the drift integral, and per-level scores do not see their sum

## 8. discriminating_screen_2019_21
data: 2019-21, 1,538 cases, fit through 2018, seed 1 only
hours: <1 (toy on finished members first: 2 minutes, gradient share of each term; then one fine-tune, about .4 h, and one bench)
pass: VS cross d <= -2.0 sd_cell / sqrt(n) over the final seeds; seed 1 must have d < 0; v-T tie 0-1 km not over .03 lower than the stack; no level over 1 % worse
fail: seed 1 with d >= 0 closes it; a toy where shipped and new gradients are over .9 aligned closes it on paper

---
## 1. id_and_title
id: spine-ashl-chart
title: Temperature steps in a stability chart (canonical candidate for V4 B4-01 and PC2 c2, c3)

## 2. target_bottleneck
target: iss.12 (too many superadiabatic layers above 1 km)
gap: N2 < 0 at 11-18 km in 1.76 % of member layers (PC2 dossier). At 3-6 km our arm B has N2 <= 0 in 11.3 per 1000 layers, balloons 2.7 to 4.1 (claude3 task_021).

## 3. thinking_move
move: EQUATION_IMPORTER (a chart in which the stability limit is the edge of the space)

## 4. exact_math_and_mechanism
equation: D = dT + (g / c_p) dz, s = asinh(D / (2 delta)) + ds, |s| <= S, dT = 2 delta sinh(s) - (g / c_p) dz, ds = 0 at the start
  loss = L_shipped + w_c CRPS_chart(s); c3 adds wind steps times sqrt(1 + a (N^2 / N_ref^2 - 1)) above 1 km
  B4-01: S = 7.5, w_c = .05. PC2: S = 15, w_c = .25, N-scaled shear in c3. Main proposes S = 7.5, w_c = .05, no shear scaling in this candidate: that part belongs to film-ri-shear.
shapes: T outputs (B, m, H) -> (B, m, H)
fixes: FIXES if the chart loss teaches the lapse-rate law to the raw members; a clamp or floor alone would only HIDE it. The critic should check that the bound on s does not itself remove unstable layers.

## 5. code_insertion_point_and_shipping
insertion: tempest/generator/ashl.py:90-130, tempest/generator/train.py:1066-1088, tempest/generator/train.py:1475
flag: ashl = false (off: no chart is built, bit for bit)
onnx: asinh and sinh in the last step of the graph; no torch at run time; the export has not been tested
bundle_mb: 72.5 (estimate: 72.4 measured, plus the zero-started chart weights)
latency_ms: 135 (estimate: 131 measured at P95, one more output step)
parity: acts on each member by itself and draws no number, so member 0 is the same for M=1 and M=100

## 6. graveyard_clearance
nearest: member-lapse-shift (NEAR), bsd1000 base noise (queued), same-balloon-t-rh, T re-ordering (dr.11)
difference: changes the coordinates in which the net writes T steps, where the others change the target or shift finished members

## 7. falsifiable_prediction
metric: N2 < 0 at 11-18 km from 1.76 % to below .8 % without shear scaling (PC2 claims < .4 % with it), raw, 2019-21
flight: little change in apogee; fewer false low-Ri layers, so slightly lower peak q alpha at 8 to 16 km
why: near neutral the chart spreads small stability differences apart, so the score sees them

## 8. discriminating_screen_2019_21
data: 2019-21, 1,538 cases, fit through 2018. AT-SM-CRPS is not part of it: it needs targets to 80 km and the files end at 18 km
hours: <1 (one fine-tune about .4 h and one bench per arm)
pass: step 1, tie arm (w_c = 0), seed 1 only: no CRPS cell worse by over 2.638 x pooled sd; step 2, full arm, seed 1: N2 < 0 share lower, d < 0; then seeds 2 and 3 of both: tie bound / sqrt(3), and d <= -2.0 sd / sqrt(3), no level over 1 % worse
fail: a seed 1 miss in either step stops the rest; seeds 2 and 3 of the tie arm are never trained before both seed 1 steps hold

---
## 1. id_and_title
id: film-ri-shear
title: Wind steps tied to stability, and drivers acting on the output scale (V4 B6-01, 0-18 km parts only)

## 2. target_bottleneck
target: iss.12 (low Ri layers at 3-6 km)
gap: low Ri 3-6 km: arm B 23.7 per 1000, balloons 8.2. Of the excess, pairing of shear and stability explains about 70 % (11.1 [9.5, 13.1]), stability about 35 % (claude3 task_021). VS cross, the primary of the staged rows, does not measure this.

## 3. thinking_move
move: EQUATION_IMPORTER (shear variance rises with N^2)

## 4. exact_math_and_mechanism
equation: g = ((a N^2 + b) / (a N_ref^2 + b))^(alpha / 2) exp(clip(W c, -1, 1) / 2), dU' = g dU, a = .4, b = 4e-5, alpha = 0 at the start, N^2 without gradient
  FiLM: y = y0 exp(clip(W_s c, -1.5, 1.5)) + W_m c, c = 7 slow drivers and lead time, weights 0 at the start
  Not in this candidate, because the sampler does not call them: Kalman update, thermal wind. For the record, the thermal-wind weight at 5.2 deg N is sin(5.2) / sqrt(sin^2(5.2) + sin^2(15)) = .3305, not .29114.
shapes: outputs (B, m, D), conditions (B, F) -> (B, m, D)
fixes: FIXES if alpha is learned from the score and the raw pairing of shear and stability improves; no step after sampling

## 5. code_insertion_point_and_shipping
insertion: tempest/generator/film_sa07.py:23-85, tempest/generator/model.py:193-199, tempest/generator/model.py:357-360, tempest/generator/train.py:1090-1110
flag: film_sa07 = false, ri_shear = false, simformer_dropout = 0.0 (off: bit for bit)
onnx: exp, log and a matrix product in the last step; no torch at run time; the export has not been tested
bundle_mb: 72.6 (estimate: 72.4 measured, plus two small matrices per net)
latency_ms: 136 (estimate: 131 measured at P95)
parity: acts on each member by itself and draws no number, so member 0 is the same for M=1 and M=100

## 6. graveyard_clearance
nearest: low-ri-index, bsd1000 base noise, the pairing line that claude3 advises to close in task_021, wider driver draws (iss.53)
difference: the pairing is put into the generator itself and not into the target. The critic should say whether task_021 already rules this out.

## 7. falsifiable_prediction
metric: low Ri share at 3-6 km at least 20 % lower than the reference, range below 0, raw, 2019-21
flight: fewer false shear peaks, so lower peak q alpha at Max-Q
why: strong shear moves into stable layers, where real shear sits

## 8. discriminating_screen_2019_21
data: 2019-21, 1,538 cases, fit through 2018, seed 1 only
hours: <1 (one fine-tune about .4 h and one bench per arm)
pass: ri_shear alone first: low Ri 3-6 km d <= -20 %, shear v ratio >= .93, no level over 1 % worse; FiLM alone only as a second arm
fail: learned alpha under .1 in the 3-6 km layers, or low Ri under 10 % lower on seed 1. FiLM with input dropout in the same arm would be a confounded test

---
## 1. id_and_title
id: cno-haar-student-t
title: Convolutional denoiser with Haar levels and Student-t noise (V4 B2-01)

## 2. target_bottleneck
target: iss.51 (strong winds at 12-18 km); second: iss.12
gap: mean excess above the station's q90 at 12-18 km: balloons .577 m/s, mr16_base .733. The staged primary is ES 132, whose noise from member count alone is .17 % (pc2.a4), so a structure cell should decide next to it.

## 3. thinking_move
move: ASSUMPTION_DELETER (deletes: a one-step MLP on a flat profile vector is the right generator)

## 4. exact_math_and_mechanism
equation: dx / dsigma = (x - D(x; sigma, c)) / sigma, 20 Heun steps = 39 network calls, sigma_max = 341.565, rho = -10, noise in Haar bands with Student-t nu = 3.75
shapes: x (B x m, 4, H) -> (B, m, D); 6.11 M parameters against 5.05 M for the whole portfolio
fixes: FIXES if the raw members gain a better vertical law from the convolution; nothing is done after sampling

## 5. code_insertion_point_and_shipping
insertion: tempest/generator/cno_haart.py:76-230, configs/v4/b2_01.toml:1-27
flag: arch = "mlp" (default; the new arch is built only when named)
onnx: 39 network calls per member would have to be exported as a loop; not built, not tested
bundle_mb: 73 (guess, to be attacked: one INT8 net of 6.11 M parameters is about 6 MB; it fits only if it replaces nets)
latency_ms: 250 (guess, to be attacked: the bench needs 2.74 s per case at 1000 members on the GPU; on the CPU this may miss the limit)
parity: not proven: the critic should check the noise order of the sampler for M=1 and M=100

## 6. graveyard_clearance
nearest: diffusion and flow arms of s25, the Student-t noise arms, width and depth sweeps (closed)
difference: a multi-step denoiser with bands by height scale, where the closed sweeps kept the one-step MLP

## 7. falsifiable_prediction
metric: ES 132 at least .5 % lower than mr16 at the same seed count, raw, 2019-21
flight: unknown sign for apogee and drift; no claim is made
why: local filters share strength between heights, which may help rare strong shear

## 8. discriminating_screen_2019_21
data: 2019-21, fit through 2018, a fixed random third of the 1,538 cases at 250 members for the first look
hours: .5 (first look bench only: 70 min x 1/3 or less; the base training of about 5 h and fine-tune of about 4 h come on top, so the real cost breaks the spirit of this limit)
pass: ES 132 d < 0 on seed 1 against mr16_s100 on the same cases and members, no level over 2 % worse in the first look; then the full bench under rule S2
fail: seed 1 not better, or CPU time over 250 ms per call at 100 members, measured BEFORE any training

---
## 1. id_and_title
id: v4-stack-core
title: Stack of the V4 parts that passed alone (provisional)

## 2. target_bottleneck
target: iss.20; second: iss.12
gap: cannot be given before the parts are measured. Known now: v-T tie +.293 after the adopted cross loss, balloons +.29; N2 < 0 at 11-18 km 1.76 %.

## 3. thinking_move
move: ASSUMPTION_DELETER (deletes: gains measured alone add up)

## 4. exact_math_and_mechanism
equation: L = .85 L_shipped + 1.0 L_joint + .05 L_chart, output stages chart -> FiLM -> Ri shear, on the net of cno-haar-student-t
shapes: as in the parts
fixes: FIXES only what each part fixed alone; the stack adds no mechanism

## 5. code_insertion_point_and_shipping
insertion: configs/v4/stack_core_s2.toml:1-40, tempest/generator/train.py:1498
flag: data_weight = 1.0 (off: bit for bit)
onnx: the sum of the parts; not tested
bundle_mb: 73 (guess, the same open question as cno-haar-student-t)
latency_ms: 250 (guess, the same open question as cno-haar-student-t)
parity: as the parts; must be tested again on the stack

## 6. graveyard_clearance
nearest: stack_base of V3 (rows dr.14 and mr.84), five-settings-at-once recipes (confounded)
difference: only parts that passed alone may enter, and each must keep half its own gain

## 7. falsifiable_prediction
metric: each part keeps at least 50 % of its own gain, raw, 2019-21
flight: the sum of the parts' directions; no claim before they are known
why: the parts act on different links: loss, T steps, wind steps, net

## 8. discriminating_screen_2019_21
data: 2019-21, 1,538 cases, fit through 2018, seed 1 only
hours: <1 (bench only, and only without the B2 net; with it 70 min per seed)
pass: each part keeps >= 50 % of its own gain, no level over 1 % worse, seed 1 better than the V3 stack
fail: seed 1 not better than the best single part; a part that failed alone is left out, never carried along

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
