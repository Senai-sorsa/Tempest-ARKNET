# Mode F (Forecast mode): full idea list, 2026-12-11

Sources: the Gemini innovations report in Downloads (13 ideas, read as data: its gains come from synthetic toys, not from our data), our own §7 results, and new ideas from the D5 / I-series work. Every idea stays opt-in, with defaults bit-for-bit, fitting on data ≤ 2021, and DEV scoring on 2022 (HRES) or the 2019 GEFS test year only.

Status key: **NEW** = never run here; **PART** = a related form ran; **DONE** = already tested (row id).
Cost is a laptop estimate (CPU unless noted). The report's hours run about 2-3x too low for this machine.

## A. Lead time and week 2 (8-10 d and beyond)

| # | Idea | Source | Status | What we already know | Cost | Priority |
|---|---|---|---|---|---|---|
| A1 | **Bounded lead basis**: replace `lead_h/240` with 3-4 features `1-exp(-τ/T)` (T = 12, 48, 120, 240 h); the input change only, no head change | report B1-01 / B1-02 / B1-03 (shared piece) | NEW | lead is a single linear input today | small (1 retrain on DP6) | **DONE 0lo: dropped** (3 variants neutral, 0-1/16 cells) |
| A2 | **AsympDK head**: the mean relaxes to clim with a learned rate; the variance follows a Dalcher-Kalnay curve to the clim variance; clim stays out of the trunk | report B1-01 | PART | T57c lead gate (clim inside the trunk) was a small HRES win; DP10c FAILED on GEFS (0hb); DP10 fails on RH 12-18 km at 0-2 d through the trunk (0hh). Keeping clim out of the trunk is the new part. | medium **Status 2026-12-11: FAIL** (a2a; a2b +T weight: 4 cells > 0.5 % worse, RH +0.56 %; a2c lr 3e-4: 58 worse; 0lr). | **2** |
| A3 | Cross-year "pseudo-rows" at 360-720 h (obs from one year, fc from another) that pin far leads to clim | report B1-02 | NEW | only matters beyond 240 h, which we don't ship | medium | low (do only after A2, and only if a > 240 h product is wanted) |
| A4 | GEFS Days 10-16 fetch (to 384 h) + a lead-continuous model | report B1-03 | NEW | ~52 GB pilot download; the GEFS archive gap risk (D26) | large + download | low (needs an OK; no current product past 240 h) |
| A5 | Clim-prior *mix* as one net: three output heads (P / S / Q) and learned per-band weights in one checkpoint | own | NEW | DP10q mix works but runs 3 nets; I16: weights need fitting but transfer across years | medium | 4 |

## B. Network shape and the clim-prior crosstalk

| # | Idea | Source | Status | What we already know | Cost | Priority |
|---|---|---|---|---|---|---|
| B1 | **Vertical 1-D conv trunk**, layer norm per height, clim injected late and locally (the 12-18 km RH outputs then can't see the low-level clim) | report B2-01 | NEW for Mode F | the 44-token attention line closed as a TIE (BR4 / BR4b / BR4c, 0ci); conv is a different, local prior | medium-large **Status 2026-12-11: PASS** (b1a --conv 64: 15/16, twin 16/16; 0lr). | 3 |
| B2 | Split the trunk by height (a trop and a strat branch) | report B2-02 (rejected there) | NEW | subsumed by B1 | — | drop |
| B3 | Mixture-density head (2 Gaussians per column) trained directly | own | PART | engression (FC5a / BR13e) passed as a candidate (0cj) but has no export path; a 2-comp head exports as plain ONNX | medium | 5 |
| B4 | **RH as a bounded target**: censored or logit-space CRPS for RH near 0 and 100 % | own | NEW | RH is the weakest var in several cells; a Gaussian puts mass outside [0, 100] | small-medium **Status 2026-12-11: coded** (opt-in `rh_bounded` in modeF_global.train, `crps_cgauss` + test; `dp6_gefs.py --rh-bounded`; run `data/kit/rebuild/run_B4.sh`, censored judge `judge_abc.py`, rule in header; queued after MS1) | 4 |
| B5 | Snapshot / SWA averaging of the last epochs (a free mini-ensemble) | own | NEW | seed ensembles helped before (the plain HRES seed-ensemble control) | small | 4 |

## C. GEFS input and the HRES-to-GEFS shift

| # | Idea | Source | Status | What we already know | Cost | Priority |
|---|---|---|---|---|---|---|
| C1 | **HRES-pretrained net + LoRA (or last-layer) fine-tune on GEFS**, folded back into one plain MLP | report B2-07 | NEW | DP8d: HRES-trained Mode F run zero-shot on GEFS loses +17-39 % on T at 0-2 d and +82 % on RH 12-18 km; GEFS has only 2016-17 for training (data-limited, I-series) | small (~65k params trained) | **PASS 0lp** (full fine-tune lr 3e-4 from dp6_A; seed-1 twin PASS; ~-0.25 % all-column every lead) |
| C2 | Fix the GEFS 50 hPa humidity: today q at 50 hPa is a copy of 100 hPa (a documented shortcut in fetch_d26_gefs.py); use a ≤ 2015 clim q ratio instead, or drop RH above 12 km from GEFS inputs | report anomaly; verified in code | NEW | likely part of the RH 12-18 km GEFS penalty | small, row rebuild **Status 2026-12-11: arm 1 coded** (opt-in `dp6_gefs.py --fc-drop RH:12000`, selfcheck; `data/kit/rebuild/run_C2.sh`, rule in header; queued after MS1) | 2 |
| C3 | Use the GEFS perturbed members (spread inputs, finite-M scaling, spread dropout) | report B2-03 | PART | DP6 B (two-member summary) ran; the DeepSets block exists but spread cols are 0 at M = 1; needs a ~39 GB members pull | large + download | 6 (needs an OK) |
| C4 | GEFS 2006-15 fetch + retrain | own (already queued) | waiting | I-series: GEFS is data-limited; adding HRES years didn't help HRES (I15) | large + download | waiting on the user's OK |

## D. Vertical / joint structure (sampling)

| # | Idea | Source | Status | What we already know | Cost | Priority |
|---|---|---|---|---|---|---|
| D1 | **Coupled mix draw**: one uniform per member picks the arm for the whole column, with copula normals (today `mix_draw` picks the arm and the normal independently per column, so the vertical coherence is lost) | own (I20) | **done 0lm: COUPLING NEEDED 6/6 (shear CRPS -1.5 to -11.8 %, marginal +0.04 %); opt-in mix_draw(coupled=True, z=copula) added** | the single-arm path already has a copula; the D5 mix path doesn't | small | **1** (rerun needs the user's OK) |
| D2 | **AD-1 vertical head**: predict a lag-1 vertical correlation per level, train with a shear-CRPS term, and sample in O(K) | report B3-03 | NEW | today the copula is static (4 lead bins); there's no flow-dependent coherence | medium | 3 |
| D3 | u-v correlation head + a wind-speed CRPS / energy-score term | report B3-02 | PART | the I19 energy score vs GRAM FAILED 2/4 bands on the bench model (0eu); never tried on Mode F | medium | 5 |
| D4 | Cross-lead coherence (a lead AR(1) copula, then attention) | report B1-07 | NEW | no product needs whole trajectories yet; a cheap AR(1) temporal copula is the baseline | large | low |

## E. Inputs that carry timing and flow

| # | Idea | Source | Status | What we already know | Cost | Priority |
|---|---|---|---|---|---|---|
| E1 | **Same-run lead tendency**: fc(L ± 12 h) differences as inputs, through a small bottleneck | report B1-06 | NEW | BR13b previous-run lag delta: -0.7 to -1.6 % at 0-8 d, but it needs cached past runs and breaks at month boundaries | medium (row rebuild) | 2 |
| E2 | Horizontal stencil: forecast gradients from neighbour grid points (position-error cue) | own | NEW | Mode F sees one column only | medium (row rebuild) | 3 |
| E3 | Regime indices (QBO, ONI lag, vortex, NAO / PNA, MJO) in a tiny gated head that is zero for τ ≤ 48 h | report B3-04 | PART | T34 vortex input was a big win in the bench model; on Mode F, only week 2 could gain; post-2024 RMM gaps | medium | 5 |

## F. Loss and tails

| # | Idea | Source | Status | What we already know | Cost | Priority |
|---|---|---|---|---|---|---|
| F1 | Closed-form Gaussian twCRPS term (wind > q90, cold T < q10, thresholds from clim ≤ train year) | report B3-01 | PART | T45 did a speed-tail term for the generator, not Mode F; T44 shows spd > q90 is the worst tail | small **Status 2026-12-11: FAIL** (f1a tail-weight 0.5: 2/16; f1b 1.0: 4/16; 0lr). | 3 |
| F2 | T 1-5 km narrowness: a per-band sd term, or a band weight in the loss | own (I17-I19: T 1-5 km cov90 0.867-0.892 throughout) | NEW | a widening would be a post-hoc backup only (model side first) | small | 3 |
| F3 | Student-t head | own / H6 | PART | I12b (t-tail check on the mix) was killed for memory | medium | 6 |

## G. Balloon sites (0-1.5 km)

| # | Idea | Source | Status | What we already know | Cost | Priority |
|---|---|---|---|---|---|---|
| G1 | **Stop-gradient site head** on a frozen grid trunk; inputs are stability / shear / time only (no station ids) | report B2-08 | PART | T56a/b balloon fine-tune: 0-1 km BSS from -0.05 to +0.17 / +0.20, but +4 to +13 % grid cost; a stop-grad head keeps the grid at exactly 0 cost | medium | 2 |

## H. Code findings from the report (checked here)

| Claim | Check | Action |
|---|---|---|
| GEFS q at 50 hPa = a copy of 100 hPa | **true** (fetch_d26_gefs.py, marked as a shortcut) | C2 |
| dp6 `preds()` `torch.load` has no `map_location` | **true** (line 122) | a small fix if a GPU checkpoint is ever scored on CPU |
| `export()` doesn't refuse `lead_gate` / `lag` checkpoints | **true** for those two (clim / engression are refused) | add a clean refusal (it fails loudly today, so low risk) |
| dp6 judge spread/skill = mean(sd) / RMSE | not rechecked; 0gt used it | recheck before any new spread claim |
| BR13 lag cue lost at month boundaries | known (BR13 notes) | matters only if E1 isn't taken |

## I. Realism items from Fixing-realism.md (added 2026-12-11; post-hoc steps are in FINISHING_PLAN §2d)

| # | Idea | Status |
|---|---|---|
| R6-S3 | Coupled D1 draw as the shipped default | needs the user's go (freeze list); asked in Questionstoasklater |
| R6-S4 | Skew in the sampler | open, after FR-2 |
| R7-S3 | see Fixing-realism.md §R7 | open |
| R10-S3 / A9 | see Fixing-realism.md §R10 | open |
| R15-S1 / S2 | see Fixing-realism.md §R15 | open |
| R5-S4 | same as G1 (site head) | folded into G1 |

## Proposed run order (no downloads; each step gets its own pass rule written before the run)

1. **D1 coupled mix draw** (rerun I20, alone, needs the user's OK): no retrain, scoring only.
2. **A1 bounded lead basis** on DP6 GEFS (train 2016-17, val 2018, test 2019), seed 0; then HRES p100 (fit ≤ 2021, DEV 2022).
3. **C1 HRES→GEFS fine-tune** (last layer, then LoRA r = 8), with **C2** as a second arm.
4. **A2 AsympDK head**, built on A1.
5. **E1 same-run tendency**, **G1 site head**, **F1 / F2 loss terms**, **B1 conv trunk**, **D2 AD-1**: one at a time, at most 2 heavy jobs, one Mode F eval at a time.
6. Then a stack of the winners, judged against the D5 ship form.

House pass rule (default, refined per run): ≥ 8/16 cells at 8-10 d better with CI < 0, no lead × var × band cell > 0.5 % worse with CI > 0, RH 12-18 km at 0-2 d ≤ +0.3 %, and a seed-1 twin for any PASS.
