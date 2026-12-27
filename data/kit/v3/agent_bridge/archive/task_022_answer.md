# Answer to task_022

answered 2026-12-25 12:16; check it before use

# 1. Answer
**Kill two (B2-01; the FiLM half of B6-01), rebuild three (B1-01 to its flight term, B4-01, the ri_shear half of B6-01). `b1` is replaced by a cheaper arm. The stack waits.**
The best find: in balloons, shear variance follows stability with slope about +1 at 3-6 km; in our members the slope is about 0. That is a missing piece, not a dead end. But no shipped per-level or per-step score rewards it, and the coded gate harms the mean wind, so `ri_shear` must change before it runs.
All new numbers are 2019-21 bench members or rows through 2018, one seed, CPU, no training.

| part | verdict | seed-1 rule in short | GPU h per seed | new files |
|---|---|---|---|---|
| `b1` | KILL as written, replace with `ftK` below | T, wind and link rule below | .35 | .13 GB |
| B1-01 | SURVIVES WITH CHANGES: flight term only | bending ratio >= .93 from .883 | .35 | .13 GB |
| B4-01 | SURVIVES WITH CHANGES: own-T rows, w_c .25, no shear scaling | N2 < 0 at 6-11 km -33 % | .35 + .35 for its reference | .26 GB |
| B6-01 `ri_shear` | SURVIVES WITH CHANGES: noise only, fixed exponent | low Ri 3-6 km -15 % | .35 (more for the zero-noise pass) | .13 GB |
| B6-01 `film_sa07` | KILL_SLOP | - | 0 | 0 |
| B2-01 | KILL_POSTHOC_OR_BLOAT | - | 0 | 0 |
| stack | HOLD, rule rewritten | see check 9b | - | - |

GPU hours come from arm I's record: train 1,138 s, bench 116 s, model 54 MB, 100-member bench 72 MB.

# 2. Evidence

## Check 1. `b1` and the splice
- **Its premise was tested.** Arm D ran on the grid-frame T file and failed (0x6c): T < q10 at 12-18 km +8.1 %, polar p18 1.29, tropical link -.249. The cause was recall of training days through the four daily indices at lr 4e-4 (0x6f, 0x70, then arm I passing on both seeds, 0x72 and 0x74). `b1` keeps both.
- Its training file `rebuild_balloon_ft_Tgrid_top_ee_..._tle2018.npz` does not exist.
- "Balloon rows only up to the top of each sounding" is nearly empty here: `fill_top_idx` in the `uvrhT1kdb` file puts the top below 18 km in only .6 % of 667,358 rows.
- **Replacement `ftK`:** arm I's file with only these changes: `ft_anchor_zmin = 0.0`, `ft_anchor_taper = 0.0`, no `ft_anchor_vars`, `fill_mask = true`. It keeps `lr = 1e-4`, `layer_weight = 0.3` and the six ignored inputs. No new data file.
- **Rule for `ftK` (against arm I, same seed).** Pass: u and v error/spread at 12.5-15 km nearer 1 with range clear of 0, tropical T link <= -.60 (arm I -.645 / -.643), p18 <= 1.10, strong wind > q90 at 12-18 km not over 1 % worse, no other cell over 1 % worse with a clear range. Fail on seed 1 by the wind tail or p18: keep arm I with its wind splice and close no-splice.

## Check 2. B1-01 against the shipped terms
Net 1 of arm I, 4 batches of 1,024 rows through 2018, m = 4, unspliced target, RH term left out. Size = gradient norm over that of the shipped sum, on outputs / on parameters. Last column: cosine with the shipped sum.

| term | size | cosine |
|---|---|---|
| crps | .315 / .242 | +.69 / +.52 |
| es .1 | .032 / .025 | +.55 / +.50 |
| step .5 | .044 / .055 | +.13 / +.22 |
| shear_tail 1 | .056 / .086 | +.06 / +.14 |
| derived .3 | .358 / .615 | +.50 / +.61 |
| spec .1 | .018 / .029 | +.18 / +.25 |
| cross_corr .3 | .017 / .094 | +.05 / +.09 |
| ssr .1 | .037 / .125 | -.07 / .00 |
| layer .3 | .468 / .423 | +.72 / +.72 |
| layer_cross .6 | .436 / .327 | +.54 / +.42 |
| **B1 fES_1, 1.0** | .321 / .253 | +.55 / +.50 |
| **B1 flight, .25** | .439 / .298 | +.14 / +.11 |
| **B1 fGVS, .5** | .015 / .011 | +.27 / +.39 |
| **B1 CSig, .25** | .080 / .061 | +.22 / +.22 |

- **fES_1 closes on your own .9 rule.** Its cosine with the shipped energy score is +1.00 on both. It is `es_weight` at about ten times the dose, and mr.84 already maps that dose.
- **fGVS closes at this weight:** 1 to 1.5 % of the shipped gradient.
- **CSig closes on the graveyard:** `bt4v1-goursat-signature` (kernel diagonal collapses) and `c1-sig-goursat-adapt` (negative eigenvalue).
- **Flight is the one new direction:** cosine .22 or less with every shipped term. So ADD it and replace nothing. B1 terms have cosine .07 or less with `cross_corr`, so B1 is no substitute for it.
- **There is a fault for it to fix.** Max bending at 8-16 km, my approximation of the code's proxy: member mean .883 of balloons, q90 .928. Shares of balloons per fifth of the members: .068, .154, .234, .259, .285. Drift is already right (spread over error .986 for u, 1.007 for v), so claim nothing there.
- It reads 8-16 km, where the wind splice sits, and `s25_terms` gets the spliced target. It is therefore fair only on `ftK`. If `ftK` fails, park it.
- Rows that die: B1-01 full form and its doses for fES_1, fGVS and CSig. PC2 c1 (`joint_es_weight`) should die too if it is the same per-level energy score; I did not measure that one.

## Check 3. AT-SM-CRPS
Agreed: inactive, because targets end at 18 km. Nothing above rests on it.

## Check 4. Tie arms
- pc2.b2 pair noise pooled over its 12 u, v, T cells: .284 %. One-seed bound 2.638 x .284 = **.75 %**. T at 1-5 km has its own .53, so its bound is 1.4 %.
- A one-seed tie can therefore only show damage above about .75 %. It cannot prove a tie.
- **Drop the tie arms.** All parts start at zero, so "changes nothing at the start" is a unit test: same outputs and same first-step loss, minutes on CPU. Then full arm seed 1, then seeds 2 and 3 only if it passes. This saves one run per part.

## Check 5. `ri_shear`: unblock it from B4-01, but not as coded
Yes, alone first, FiLM apart, input dropout out.

Slope of log(shear anomaly squared) on log(.4 N2 + 4e-5), within height. The anomaly is from the case's member mean, for balloons and members alike:

| km | balloons | arm I | dr40_ownTraw_s100 |
|---|---|---|---|
| 1-3 | +.77 | -.02 | +.02 |
| 3-6 | **+1.06** | **-.11** | -.01 |
| 6-11 | +.90 | -.06 | -.02 |
| 11-18 | +.59 | -.37 | -.36 |

The gate put on arm I's finished members (a test of the idea, not a proposal to patch):

| alpha 1 above 1 km | low Ri 3-6 km | u CRPS 11-18 km | speed-step CRPS 11-18 km |
|---|---|---|---|
| none | 31.3 | 0 | 0 |
| as coded (whole step) | 24.6 | **+2.62 %** | +1.89 % |
| anomaly only, variance held | 25.4 | -.00 % | +.26 % |

- **Fault 1, the mean:** `film_sa07.py` multiplies the whole physical step, `out + tm / ts`, so it bends the mean wind profile. Gate the noise part only.
- **Fault 2, no teacher:** with the anomaly gate at alpha .25 to .5, step CRPS moves by .05 % or less and level CRPS by .02 % or less. A learned alpha starting at 0 has almost no gradient, so your fail rule "alpha under .1" would fire for the wrong reason. Fix alpha from balloons through 2018.
- **Fault 3, driver part W:** a second FiLM that includes the year. Remove it.
- **Ceiling:** 14.9 of arm I's 31.3 are layers with N2 < 0, which no wind gate can cure. So -20 % at 3-6 km is about the limit for this part alone (I measured -19 %). I set the pass at -15 %.

**FiLM: KILL_SLOP.** Failing line: "scale and shift by the seven slow drivers". The shift repeats `linear_features`, which holds the same seven columns. The scale learns a year trend and is then used past 2018, outside its data. Salvage: none now; reopen only if a slice shows spread error that follows one driver.

## Check 6. Thermal wind
.3305 is right: `coupled_simformer_sda.py:11` uses 2 Omega sin 15 deg, and `tests/test_v4v5_invariants.py:222` checks it. I found .29114 only in this packet, and nothing depends on it. Not searched: V4 papers outside the code, docs and bridge folders.

## Check 7. Pairing
Check 5 answers it: missing piece. It also fits task_021, where pairing was about 70 % of the excess. The two halves do not overlap: the chart acts on N2 < 0, the gate on low Ri with N2 > 0 (4.7 per 1000 in balloons, 16.4 in arm I at 3-6 km).

## B4-01, the chart
- **The stated gap is out of date.** N2 < 0 at 11-18 km is 1.76 % in mr16, but .94 % in arm I. A pass line of .8 % is almost met with no chart. Judge against the same-seed reference and put the target at 6-11 km (34.4 per 1000 in arm I, balloons 3.2).
- **Why the chart loss may help:** setting unstable layers to neutral lowers the chart CRPS by .51 % at 6-11 km and the plain step CRPS by .09 % (arm I).
- **Why it may not:** that is still half a percent of one small term. At w_c .05 it is lost in the noise, so use .25. I expect this to be the weakest of the three.
- Rows must be own-T. The random-day T target holds unstable layers itself (15 to 35 per 1000 at 3-6 km), so the chart would learn them.
- Keep: clamp 7.5, w_c .25, `nshear` off. Rows that die: c3 (N-scaled shear, which the code forbids beside `ri_shear`) and w_c .05.

## Check 8. Climatology table
- mr.14 (0x5f) swapped the table at bench time only: all 16 cells within .3 %, largest T 0-1 km +.149 % [-.012, .316]. That refit ended in 2021; the effect of a 2018 table is not measured.
- When arm and reference share one table most of this cancels, and it is below the one-seed bound of .75 %.
- **Do not rebuild rows for these screens.** Keep one table on both sides and name the trace in each row, as the plan accepts at line 674. A bench-only change is fair between two arms, but does not make the result clean, because the training rows still carry the 1991-2023 table.
- `--clim FILE` is right as an opt-in for the final rebuild, with rows and bench changed together.

## Check 9. Disk (31 GB free now, floor 15 to 16)
Pair noise between seeds is larger than member noise, so seed 1 needs 100 members: about .13 GB per arm with its model. The five runs above are **about .65 GB, not 15**. Use 1000 members (724 MB) only for a survivor's three seeds, one at a time, keeping scores.

## Check 9b. The stack rule
"Each keeps half its own gain" cannot be read from one stack run, since one number cannot be split over three parts. Use: add one part at a time, in the order chart, gate, flight; each step must improve that part's own target by at least half its solo gain on the same seed, and must not undo an earlier part's target by more than the .75 % bound.
- **Pairs that fight:** `ri_shear` with `nshear` (forbidden in train.py:1091-1092). The chart changes the N2 the gate reads, so `ref` and `c_l` must be refitted after the chart. `data_weight .85` lowers every shipped term at once and hides which part did what: leave it at 1.
- **Pair that should add:** chart and gate, by check 7.

## Check 10. B2-01: KILL_POSTHOC_OR_BLOAT
- Failing line: "CPU time over 250 ms per call at 100 members, measured BEFORE any training".
- Measured on the real class, 4 threads, torch FP32, untrained weights: one net call 134 ms at 100 members, so 39 calls take **5.2 s, 21 times the limit**. A single member takes .79 s, 3 times the limit.
- 6.11 M parameters per net; each training seed costs 5 h + 4 h, and each bench 70 min.
- Salvage: the noise idea only (correlated column noise with Student-t fine bands) as input noise of the one-shot net. I do not propose it now, since `noise_t` already covers part of it. No distilled form: it needs the 9 h teacher first.

# Revised blueprints (each check-blueprint: COMPLETE)

## 1. id_and_title
- id: ri-shear-anomaly-gate
- title: Wind-step noise scaled by the member's own stability, exponent fixed from balloons (B6-01, repaired)

## 2. target_bottleneck
- target: low-Ri share 3-6 km (iss.53, dr.40)
- gap: d log(shear anomaly squared) / d log(.4 N2 + 4e-5) at 3-6 km is +1.06 in balloons and -.11 in the members of arm I (1,538 cases, 2019-21); low Ri is 31.3 against 8.2 per 1000.

## 3. thinking_move
- move: ASSUMPTION_DELETER
- The assumption deleted: that a per-level score teaches the net how shear and stability go together. It is flat along alpha, so the exponent is set from data and not learned.

## 4. exact_math_and_mechanism
- equation: mu = net(cond, eps = 0); d = step - mu for u and v; step' = mu + d * exp(.5 * (alpha_l * log r_l - c_l)); r_l = (.4 max(N2, 0) + 4e-5) / (.4 ref_l + 4e-5); c_l = log E[r_l ^ alpha_l], which holds the variance to first order. alpha_l = the balloon slope per layer, fitted on rows through 2018, clipped to [0, 1], 0 below 1 km. N2 from the member's own T, detached. No driver part W.
- shapes: d (B, m, 43) for u and v; alpha, c, ref (43) buffers; no trained parameter.
- fixes: FIXES the missing link inside the raw net, which is trained with the gate in place. Nothing is changed after sampling.

## 5. code_insertion_point_and_shipping
- insertion: tempest/generator/film_sa07.py:44-85, tempest/generator/model.py:357-360, tempest/generator/train.py:1090-1110
- flag: ri_shear = "anomaly" (default false = bit identical)
- onnx: one more input row with zero noise per call, then Exp, Log, Mul, Sub; opset 17 operators
- bundle_mb: 72.4
- latency_ms: 133 (estimate: 131 measured plus one row; measure before a merge)
- parity: torch against ONNX at M = 1 and M = 100, same member for the same noise, within 1e-4

## 6. graveyard_clearance
- nearest: m5-hard-ri-cone, bsd1000_base (0x82), ss_link .05
- difference: no cone and no cut: thin low-Ri layers stay possible, and the shear variance per layer is held by c_l, while 0x82 bought low Ri with less shear. ss_link was a loss; this is a stage of the net.

## 7. falsifiable_prediction
- metric: low-Ri share 3-6 km, raw, 2019-21, falls by 15 to 25 % (31.3 to about 25 per 1000)
- flight: shear load on the rocket in stable layers, max bending 8-16 km
- why: the same gate on finished members gives 31.3 to 25.4 with every level CRPS inside .05 %.

## 8. discriminating_screen_2019_21
- data: 2019-21, 1,538 cases, fit through 2018, reference arm I same seed
- hours: 0.6
- pass: seed 1: low Ri 3-6 km <= -15 % with paired station range below 0, shear ratio u and v >= .95 in every band, no u, v, T cell over 1 % worse with a clear range
- fail: low Ri fall under 10 %, or the member slope 3-6 km stays under +.5, closes it

---

## 1. id_and_title
- id: flight-functional-es
- title: Energy score of the bending and drift functionals alone (B1-01, cut to its one new direction)

## 2. target_bottleneck
- target: max wind bending 8-16 km
- gap: member mean of max bending is .883 of balloons (q90 .928) in arm I; 28.5 % of balloons fall in the top fifth of the members and 6.8 % in the lowest, 2019-21.

## 3. thinking_move
- move: CONFOUNDED_RESCUER
- The confound: B1-01 mixed one new term with a copy of a shipped term, so neither could be read.

## 4. exact_math_and_mechanism
- equation: L = L_shipped + 0.25 * fES_1(T_6dof(u, v, T)); w_alpha0 = 0, w_gvs = 0, w_csig = 0
- shapes: (B, 4, 132) profiles to (B, 4, 3) flight quantities of the existing t_6dof
- fixes: FIXES the raw net's max bending by scoring it directly in training

## 5. code_insertion_point_and_shipping
- insertion: tempest/generator/b101_loss.py:122-160, tempest/generator/train.py:210-217
- flag: b101_weight = 1.0, w_tf = 0.25 (existing keys; default b101_weight 0 = bit identical)
- onnx: none, training only
- bundle_mb: 0 added (training only)
- latency_ms: 0 added (training only)
- parity: same inputs and outputs of the net

## 6. graveyard_clearance
- nearest: es_weight dose map (mr.84), bt4v1-goursat-signature, c1-sig-goursat-adapt
- difference: the energy-score copy (cosine 1.00 with the shipped one) and the signature term are taken out; the flight term has cosine .22 or less with every shipped term.

## 7. falsifiable_prediction
- metric: member-to-balloon ratio of mean max bending 8-16 km, raw, 2019-21, from .883 to at least .93
- flight: max bending 8-16 km; drift is already sized right (spread over error .99 and 1.01), so no drift gain is claimed
- why: no shipped term looks at the maximum over a column, and the gradient of this term is .30 to .44 of the shipped sum.

## 8. discriminating_screen_2019_21
- data: 2019-21, 1,538 cases, fit through 2018, reference = the no-anchor form of arm I, same seed
- hours: 0.6
- pass: seed 1: bending ratio >= .93 and bending CRPS lower with range below 0, VS cross d < 0, low Ri 3-6 km not up by over 5 %, no cell over 1 % worse with a clear range
- fail: bending ratio under .90 or bending CRPS not lower closes B1-01 whole

---

## 1. id_and_title
- id: spine-ashl-chart
- title: Static-energy chart for T on own-T rows with arm I's settings (B4-01, repaired)

## 2. target_bottleneck
- target: layers with N2 < 0, about 40 to 55 % of all low-Ri layers between 1 and 11 km
- gap: N2 < 0 per 1000 in dr40_ownTraw_s100 against balloons: 11.0 / 3.5 at 3-6 km, 18.6 / 3.2 at 6-11 km, 17.9 / .4 at 11-18 km (2019-21).

## 3. thinking_move
- move: EQUATION_IMPORTER
- Dry static energy as the coordinate, so that a small change near neutral is a large change of the output.

## 4. exact_math_and_mechanism
- equation: D = layer step of static energy; s = asinh(D / 2 delta) + ds, |s| <= 7.5, delta = .1 K, 9 anchors with closure; loss + .25 * CRPS(asinh(D / .2 K)); no N-scaled shear
- shapes: (B, m, 43) for T; anchors (B, m, 9)
- fixes: FIXES the raw net's T steps near neutral; no layer is cut or sorted after sampling

## 5. code_insertion_point_and_shipping
- insertion: tempest/generator/ashl.py:90-130, tempest/generator/train.py:1066-1088, tempest/generator/train.py:1475
- flag: ashl = true, ashl_clamp = 7.5, chart_loss_weight = 0.25, nshear = false (default off = bit identical)
- onnx: Asinh and Sinh or their Log and Exp form, opset 17
- bundle_mb: 72.5 (estimate)
- latency_ms: 136 (estimate: 131 measured plus the chart; measure before a merge)
- parity: torch against ONNX within 1e-3 K at M = 1 and M = 100

## 6. graveyard_clearance
- nearest: m5-hard-ri-cone, depart_stab_n2
- difference: no hard limit; unstable layers stay possible at the balloon rate

## 7. falsifiable_prediction
- metric: N2 < 0 share 6-11 km, raw, 2019-21, down by a third or more from the same-seed reference
- flight: density and Mach in the layers that carry max bending
- why: setting all unstable layers to neutral lowers the chart CRPS by .07 to .51 % and the plain step CRPS by .01 to .09 %, so the chart sees the fault about 6 times better.

## 8. discriminating_screen_2019_21
- data: 2019-21, 1,538 cases, fit through 2018, reference = own-T rows with arm I's settings and no chart, same seed
- hours: 0.9
- pass: seed 1: N2 < 0 down >= 33 % at 6-11 km and >= 25 % at 3-6 km, ranges below 0, no T cell over 1 % worse with a clear range
- fail: under 15 % at 6-11 km closes the chart and its loss together

# 3. What could make it wrong
- Everything on finished members is one seed. A net trained with the gate can move elsewhere, for example by changing T instead of wind.
- The variance in my gate test was held per case and level with the member mean. The blueprint uses the zero-noise pass and a fixed c_l. These are close but not the same, and that form is untested.
- The balloon slope has no confidence range. Balloon wind smoothing in thin layers could bend it. The slopes here are from 2019-21 and must be refitted on rows through 2018 before use.
- The slopes and N2 shares for dr40_ownTraw use the first 50 of 100 members.
- The gradient test used one net and ignored Adam and the faster rate on new inputs. A cosine says where a term pulls, not how far it gets.
- My bending proxy uses fixed speed and density scales, not the code's `t_6dof`. Recompute the .883 with the code before the flight arm runs.
- B2 timing is torch, not ONNX INT8. INT8 would have to be 21 times faster to pass.
- Latency and bundle figures in the blueprints are estimates on top of the measured 131 ms and 72.4 MB.
- Not checked: PC2 c1's gradient, V4 papers for .29114, the effect of a table refitted through 2018.

# 4. Next experiment, rule written first
**First, on CPU, minutes, before any training:** refit the balloon slope per band on rows through 2018, with a station bootstrap, using each row's target minus a zero-noise pass of arm I's net.
- Slope at 3-6 km with its 95 % range wholly above +.5: build the gate and run `ri-shear-anomaly-gate` seed 1 against arm I.
- Range reaching below +.5: do not build it.

**Then in this order, seed 1 only:** (1) gate, (2) `ftK`, (3) flight term, only if `ftK` passes, (4) own-T reference and chart. Rules are in field 8 of each blueprint and in check 1. About 1.8 GPU h in all. A part that fails seed 1 gets no second seed.
