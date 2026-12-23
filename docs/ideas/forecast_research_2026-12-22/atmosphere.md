# What does the atmosphere know that Mode F does not use?

Closed early (usage limit). All planned tests T1-T6 finished; the checks under "Unfinished" did not run.

## 1. Bottom line
- **Nothing here reaches the 5 % target.** The weather regime in the forecast column is already used up by the net: 11 named indices gain at most 0.20 % over all places.
- **The one useful unused input is the older runs** (12 and 24 h earlier): -0.5 to -3 % CRPS on days 1-9.
- Recent errors help T below 12 km by a further 0.4-1 % beyond a fixed place offset; for wind they do not count.
- The latitude copula passes its rule against ERA5, but **do not ship it**: a sibling test shows that an ERA5-fitted zone table fails against balloons.

## 2. Findings
Set-up: 400 places, 61 valid times in 2021 (fit), 60 in 2022 (test), 6 days apart, leads 24-240 h, truth ERA5. CRPS change in %, negative is better. Everything is measured on this sample unless marked. Scripts and logs: `scripts_atmosphere/`.

| Test | Rule | Result (2022) | Log |
|---|---|---|---|
| T1 displacement | >= 10 points above placebo; >= 1 % joint score | **missed, killed.** 2-6 points above placebo; -0.04 % at best | `t1_displace.log` |
| T2 flow-dependent spread | >= 0.5 % in some group | **killed in practice.** Wind <= 0.48, T <= 0.37; only two RH groups on days 1-3 touch the limit (-0.55, -0.50) | `t23_flow.log` |
| T3 mean from older runs | same | **met**, far below 5 % | `t23_flow.log` |
| T4 recent errors, shift | same | **met near the ground**; winds aloft <= 0.4 | `t4_recent.log` |
| T4 recent errors, spread | same | **killed**, chosen weight 0 | `t4_recent.log` |
| T4b recency beyond a fixed offset | >= 0.5 %, interval below 0 | **met for T below 12 km, RH 0-1 km, and RH 12-18 km on days 1-3**; wind missed (<= 0.28) | `t4b_recent_static.log` |
| T5 copula by latitude | >= 2 % on shear in a zone x lead group | **met once** (polar south, days 7-10: -2.31 [-2.74, -1.90]); all places -0.61 | `t5_latcopula.log` |
| T6 named regimes | >= 0.5 % over all places, > 2 x placebo | **missed, killed**; largest -0.20 | `t6_regimes.log` |

**T1.** One displacement explains 11.3 / 18.6 / 24.3 / 26.0 / 25.9 % of the residual variance at 24 / 72 / 120 / 168 / 240 h, but gradients from another date explain 9.7 / 14.2 / 17.9 / 21.0 / 22.5 %. A share of "phase error" quoted without a placebo would mislead.

**T2.** Upstream and neighbourhood run changes add only 0.1-0.2 % to the change at the place itself. This is a crude stand-in for downstream development: it does not follow wave packets.

**T3, shift from the signed change to the runs 12 and 24 h older:**

| Height, km | u, d1-3 / 4-6 / 7-9 | T | RH |
|---|---|---|---|
| 0-1 | -1.57 / -2.03 / -2.42 | -0.51 / -1.54 / -2.75 | -1.17 / -1.75 / -2.20 |
| 1-5 | -1.48 / -1.79 / -2.21 | -0.86 / -1.51 / -2.52 | -1.89 / -1.53 / -1.22 |
| 5-12 | -1.16 / -1.40 / -1.88 | -1.30 / -1.69 / -2.31 | -1.87 / -1.04 / -0.83 |
| 12-18 | -1.55 / -1.75 / -2.67 | -2.78 / -2.59 / -2.88 | -1.62 / -1.10 / -1.29 |

v is similar (-1.1 to -2.1). The placebo is near 0 (<= 0.13). Day 10 shows about 0 because the archive holds no older run for it, not because the effect ends.

**T4b.** Gain of recent + fixed over fixed alone, days 1-3 / 4-6 / 7-10: T 0-1 km -1.05 / -0.49 / -0.35; T 1-5 km -1.03 / -0.90 / -0.38; T 5-12 km -0.52 / -0.64 / -0.40; RH 0-1 km -0.80 / -0.53 / -0.44; RH 12-18 km -1.20 on days 1-3. Most of the total gain (T 0-1 km -5.5 % on days 1-3) is a fixed place offset, and `gap_and_faults.md` finds that place offsets carry over to balloons only for RH. The T part fits that report's tropical warm drift; it is probably the same effect (inferred).

**T5.** Real / promised spread of the 5-10 km shear on days 7-10, served -> latitude table: polar south u .71 -> .96, v .67 -> .98; tropics u 1.19 -> 1.06, v 1.23 -> 1.08. Refitting one global table gains nothing.
**This is honest against ERA5 only.** `scripts_main/verify_zone_balloons.log` (see `STATUS.md`): an ERA5-fitted zone table changes the largest 1 km shear against balloons by +2.1 % overall, tropics -19 %, north +9 %, south +26 %. ERA5 is too smooth, so my polar "repair" very likely makes members too smooth too. My own copula was not tested on balloons.

**Error memory across heights and runs.** For one valid time, residuals of runs 1 day apart correlate .60-.84, and 3 days apart .37-.75. 12-18 km is not special (.64-.74 and .42-.60; RH .84 and .67).

**Literature.** Roulston 2005 (**read**, NPG 12, 1021): for 500 hPa height over North America, recent past errors explain 7-10 % of the variance of absolute error, ensemble spread 16-18 %, all predictors 16-19 %. Jankov et al. 2021 (**abstract only**, AAS 38, 1012): over half of 12-84 h surface-pressure error variance is large-scale positional; no placebo is mentioned there. ECMWF Forecast User Guide 7.2 (**page read**): jumpiness correlates with error at .50 at most, so <= 25 % of variance. T2 agrees with this weak link.

## 3. Ranked ideas

**Post-processing we can add now**
1. **Older-run mean shift (T3).** *Changes:* mu gets a fitted linear term in (older run - this run) for the 12 and 24 h older runs. *Mechanism:* averaging over partly independent errors. *Size:* -0.5 to -3 %, days 1-9. *Cost:* small table, but the live and eval paths must fetch 2-3 runs. *May get worse:* nothing seen here; day 10 needs a fallback. *Closest earlier ideas:* the BR13 family; this needs no training. Siblings measured the same effect, so do not add the gains.
2. **Recent-error shift for T below 12 km (T4b).** *Size:* -0.4 to -1 % beyond a fixed offset. *Cost:* a rolling error table with a 5-day truth delay. *May get worse:* scores against balloons, if it learns ERA5's own offsets. Prefer the sibling's rolling tropical T shift, already checked on balloons; build only one of them.

**Not to add:** the ERA5-fitted latitude copula (T5). The zone dependence is real, but the table must come from balloons, as in `STATUS.md`.

**Needs training (sideline specs)**
- **S1, older runs as net input.** *What:* signed differences to the runs 12 and 24 h older. *Why:* T3; the ledger's BR13b already passed on val 2021 (-0.7 to -1.0 %). *Pass rule:* >= 1 % CRPS in each of u, v, T over days 1-9 against the served net **plus** idea 1; otherwise idea 1 is enough. *Cost:* one Mode F training plus the multi-run data path. *First cheap check:* done here (T3).
- **S2, missing small-scale variance** (gravity waves, turbulence, low-level jets) tied to Richardson number or stability. **Guess**, untested: ERA5 is too smooth to show it. *Pass rule:* >= 3 % on the largest 1 km shear against balloons, over the balloon-fitted zone table. *First cheap check:* does balloon residual roughness depend on forecast Richardson number inside a zone?

## 4. Killed ideas
- Displacement errors, as diagnostic and as flow-dependent covariance: mostly matched by the placebo.
- Spread from jumpiness, upstream change, gradients and texture: <= 0.55 %.
- Mean shift from gradients: about 0, up to +0.28 % worse (v 12-18 km, days 7-9).
- Recent squared errors as a spread factor: weight 0.
- Eady rate, jet speed, blocking wind, warm conveyor belt flow, lapse rate, moisture, 17 km wind (QBO), tropopause height, inversion, low-level jet, Richardson number as regimes. Largest single cell: polar RH 12-18 km, inversion, -0.69 against placebo -0.50.
- A refit of the global copula: 0.

Variants tried: T1 2 forms x 5 leads; T2/T3 7 models + placebo; T4 3 time scales + spread factor; T4b 5 combinations; T5 3 copulas; T6 11 indices + placebo. With this many cells, a lone cell near 0.5 % is not evidence.

## 5. Open questions and unfinished
- **The ledger disagrees with itself on older runs.** `docs/plans/MASTER_PLAN.md:1059` records BR13b as PASS (seed 1 confirmed, not adopted because the live path feeds one run), while `archive/docs/plans/FINAL_VARIANT_TEST_PLAN.md:56` and the charter count the lag idea as failed. The failures are BR13a and the 24 h older variant BR13c (TIE).
- Not run: T3, T4b and T5 against balloons; T3 at day 10 (no older run in the archive).
- Not tested: MJO and equatorial-wave phase, potential vorticity, angular momentum, geostrophic balance of errors, energy spectra, jet entrance / exit, wave-packet tracking. At ~350 km spacing and 13 levels, several would be crude here.
- Does T3 survive on top of the sibling's drift shift? Both move T.

## Rules written before any test (2026-12-22)
All fits on 2021, one look at 2022. Baseline = served net with a constant shift and scale per height x lead (fitted 2021).
- **T1 displacement covariance.** Residual of u, v, T = displacement x local forecast gradient + rest. (a) Diagnostic: share of variance explained above a placebo (gradients of the same place from another valid time). Kill if < 10 points. (b) As a flow-dependent covariance next to the fixed copula: kill if the joint score on 2022 (CRPS of layer differences and layer means, and energy score) gains < 1 % over the fixed copula.
- **T2 flow-dependent spread.** log variance from run-to-run change (at the place, averaged around it, and upstream), gradient strength, small-scale texture, Eady rate. Kill as post-processing if CRPS gains < 0.5 % in every variable x lead group; call it a breakthrough only at >= 5 %.
- **T3 mean from the same fields** (signed run-to-run change, all older runs, gradients). Same limits as T2.
- **T4 recent errors as predictor** (added before its test): the residual of the served net at the same place / zone, height and lead over the earlier valid times whose verification was known at the run start, shrunk, as a mean shift; and recent mean z squared as a spread factor. Kill if CRPS gains < 0.5 % in every variable x lead group x band; stratosphere counted on its own.
- **T5 copula by latitude** (added after T1's by-product, before its own test): the served copula tables against a copula with the same marginals whose vertical correlation depends on latitude; outcome = layer means and wind / temperature differences. Kill if no zone x lead group gains >= 2 % CRPS on wind shear; breakthrough at >= 5 % in a zone. Also report the ratio (real / promised) of the spread of shear by zone.
- **T4b recent against fixed offsets** (T4 passed its rule near the ground; rule written before this run): same as T4 with the truth 5 more days late (ERA5T delay), sums shrunk by n / (n + 3), against a fixed 2021 offset per place (left-out +-15 days inside 2021). Recency counts only if recent + fixed beats fixed alone by >= 0.5 % CRPS in a variable x band x lead group, interval below 0.
- **T6 named weather regimes** (added while T2/T3 waited; rule written before its run): is the served mean and spread still wrong inside a regime read from the forecast column? Indices: Eady rate, jet speed, 5.5 km zonal wind (blocking), poleward moisture flow (warm conveyor belt), lapse rate, moisture, wind at 17 km (QBO in the tropics), tropopause height, low-level inversion, low-level jet, smallest Richardson number at 5-14 km. Per zone x lead, five classes with their own shift and scale per variable x band (fit 2021), against the same without classes. An index counts if any variable x band x lead group gains >= 0.5 % over all places in 2022, interval below 0, and more than twice its placebo (the index of another valid time at the same place). The largest single cells are reported.
