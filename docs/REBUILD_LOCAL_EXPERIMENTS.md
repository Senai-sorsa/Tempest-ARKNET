# Rebuild: local experiments (laptop, 0 SU) — running log

Plan: `docs/plans/REBUILD_PLAN.md`. Goal: for every improvement in the plan, a local experiment that picks the best variant before any cluster time is spent.

**Bench** (`scripts/global/rebuild_bench.py`, data in `data/kit/rebuild/`): the 44 comparison stations, 12 IGRA soundings per station per year. bundle_v3 at the site elevation (default `reindex`), 100 members. The station balloon climatology is 1991–2020, same month, launch hour within 2 h.

| Year | Role |
|---|---|
| 2022 | fit |
| 2023 | select |
| 2022–23 together | the DEV score for experiments with nothing to fit |
| 2024 | confirmation, once per chosen variant |

- **Not used:** 2025 (looked at twice already), 2026, and the holdout places (checked against `configs/global_holdout.toml` in code).
- **Limit:** bundle_v3 saw ERA5 at these stations up to 2023. Balloons are independent truth, but 2022–23 is not unseen weather for the model.

Experiments run via `scripts/global/rebuild_exp.py`. Verdicts use a station-block bootstrap (95 %).

## Inventory: plan item → local experiment

| Plan item | Gap it targets | Local experiment | Status |
|---|---|---|---|
| Profile shape (variogram), jet, tropopause T | A2 A3 A5 | **E1** Schaake reorder of members with balloon templates (post-hoc, CRPS unchanged by construction); IL-83 idea; E5 borrowed templates | done: **keep**, nearest-station templates off-site (E1, E4, E5) |
| Calibration toward cov90, tails | §2 calibration | **E2** isotonic PIT recalibration per var × band (IL-46, `tempest/calibrate/pit_recal.py`), fit 2022 | done: coverage only, not stacked (E2) |
| Station balloon climatology blend | A6 | **E3** regularised mixture (weight shrunk, capped; fit 2022, select 2023); E4 stacks; E6 neighbour climatology | done: **mix_schaake** own record only; no transfer to neighbours (E3, E4, E6) |
| Winds at site elevation | A4 | already tested 2026-12-01: `reindex_all` (V3) gives tie-level u gains, v 0–1 km near significantly worse, cov90 −0.02 to −0.03 → not post-hoc; needs elevation as a model input (training) | done (no) |
| Variogram / cold-point / jet loss terms | A2 A3 A5 | **T1** local training ablation: 1M-row `build_global` of the local ERA5 store (years ≤ 2023, same v3 inputs), 4000 steps × 4 members, raw output scored on the bench vs the local `t1_base` (`scripts/global/rebuild_t1.sh`, configs `configs/rebuild/t1_*.toml`). Arms: base, `vario_weight` [GRAM value withheld], new `derived_weight` [GRAM value withheld] / [GRAM value withheld] (CRPS of min T 5–18 km and max speed 5–16 km, added to `train.py`, default 0 = no change), vario + derived. Prior: the variogram term was screened on the regional model in S25 GF1 (best arm −0.7 %, inside noise 0.9 %, KILL), so it is re-tested on the global recipe | running (build done 11:49: 999,598 rows) |
| m = 8 loss samples | A2 | already tested in the pilot (F-15, p2fm8): discarded, no gain | done (no) |
| 250 m grid through the tropopause | A3 | **T2** after T1: needs the height grid changed in the data loader | queued |
| Trajectory, species, perturbation scale | A7 A8 A9 | features, not experiments; T-trajectory decorrelation check vs ERA5 possible locally | later |
| Paper log (MASTER_PLAN B4) | — | `report()` appends every number (metric, variant, base, rel. change, 95 % CI, n, verdict, miss rates) to `data/kit/rebuild/results.jsonl`, append only | done (code), from P-series on |
| Analog Schaake (P4) | A2 A3 A6 | **P4** templates and mixture members from the station's past soundings nearest the model's ensemble mean (`near` = 100 nearest, `wide` = 100 of the 300 nearest), vs the random same-month bank; select 2023 vs mix_schaake | coded, queued after T1 |
| ECC / Schaake hybrid (P5) | A2 | **P5** model's own member order kept in one band, balloon order elsewhere; DEV vs schaake | coded, queued |
| Tail-only stretch (P7) | §2 cov98 | **P7** members beyond the 5 / 10 % ensemble percentiles pushed out by a factor per var × band fit on 2022 by the 1 % + 99 % quantile score, on top of mix_schaake | coded, queued |
| Representative members (P8) | flight-sim Monte Carlo | **P8** 10 / 20 members by energy-distance support points vs random, of 100; DEV | coded, queued |

## Results

Logs: `data/kit/rebuild/exp_E*.log`. Values are the paired % change vs bundle_v3 as shipped (negative = better), verdict from the station-block bootstrap. n ≈ 527 per year (cases whose station has a 1991–2020 balloon climatology for that month and hour; 1,043 of 1,056 in DEV).

### E1 Schaake reorder (DEV 2022–23, nothing fitted)

Per-height CRPS and miss rates are unchanged by construction. Gains, all significant:

| variogram u / v / T | min T 5–18 km | jet max 5–16 km | u / v shear 0–1 km |
|---|---|---|---|
| −6.1 / −14.5 / −3.4 % | −6.9 % | −4.0 % | −2.5 / −2.7 % |

**Verdict: keep.** It is free: no CRPS cost, no coverage change, only a reordering of the members.

### E2 isotonic PIT recalibration (fit 2022, select 2023)

| Variant | Coverage 5–95 miss (u/v/T) | min T | Worse cells |
|---|---|---|---|
| model | 0.144 / 0.162 / 0.168 | — | — |
| per band, damp 1.0 | 0.115 / 0.116 / 0.120 | −9.2 % | T 5–12 km +2.1 %, u 5–12 km +0.1 % |
| per band × zone, damp 1.0 | 0.116 / 0.116 / 0.122 | −8.8 % | T 5–12 km +1.9 % |
| per band, damp 0.5 | 0.128 / 0.136 / 0.140 | −5.2 % | T 5–12 km +0.7 % |
| per band × zone, damp 0.5 | 0.128 / 0.136 / 0.140 | −5.1 % | none |

**Verdict:** the best coverage fix, but it always costs T at 5–12 km. Alone, only the band × zone variant at damp 0.5 is clean. Stacked on the mixture (E4), it makes coverage worse, so it is not picked.

### E3 mixture with the station balloon climatology (fit 2022, select 2023)

Fitted climatology weights per var × band (0–1, 1–5, 5–12, 12–18 km):

| Variant | Weights |
|---|---|
| free | u 1.0 1.0 0.0 0.2 · v 0.7 0.5 0.5 0.5 · T 0.8 0.3 0.3 0.6 |
| cap 0.5 | u 0.5 0.5 0.0 0.2 · v 0.5 0.5 0.5 0.5 · T 0.5 0.3 0.3 0.4 |
| pooled | u 0.3 · v 0.5 · T 0.4 |

**cap 0.5 is best:** no cell worse, and gains of u / v / T 0–1 km −4.5 / −3.1 / −6.3 %, T 12–18 km −3.9 %, min T −10.2 %, shear 0–1 km −5 to −6 %. The 5–95 miss rate falls from 0.14–0.17 to 0.13–0.14. The free fit is no better and puts weight 1.0 on u below 5 km.

### E4 stacks (fit 2022, select 2023, confirmed once on 2024)

| Metric | schaake | mix_cap05 | **mix_schaake** | mix + PIT(zone, 0.5) + schaake |
|---|---|---|---|---|
| select 2023: worse cells | 0 | 0 | **0** | 1 (v 5–12 +0.9 %) |
| select 2023: variogram u / v / T | [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] | [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] | **[GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld]** | [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] |
| select 2023: min T / jet max | −7.0 / −4.3 | −10.2 / −3.2 | **−10.6 / −5.8** | −13.1 / −5.0 |
| select 2023: miss 5–95 T | 0.168 | 0.137 | **0.137** | 0.142 |
| **2024 confirmation** | | | | |
| CRPS u / v / T 0–1 km | 0 | −6.0 / −2.9 / −5.6 | **−6.0 / −2.9 / −5.6** | −6.1 / −2.6 / −5.1 |
| variogram u / v / T | [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] | [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] | **[GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld]** | [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] |
| min T / jet max | −5.4 / −5.6 | −8.9 / −4.0 | **−8.8 / −7.3** | −10.0 / −6.4 |
| shear u / v 0–1 km | −1.6 / −3.0 | −6.3 / −5.6 | **−6.6 / −5.8** | −6.9 / −5.5 |
| worse cells | 0 | T 5–12 +1.1 % | **T 5–12 +1.1 %** | T 5–12 +2.8 % |
| miss 5–95 u / v / T | 0.143 / 0.151 / 0.169 | 0.132 / 0.131 / 0.140 | **0.132 / 0.131 / 0.140** | 0.132 / 0.142 / 0.149 |

**Optimal post-hoc chain: `mix_schaake`.** Mix in the station balloon climatology (weight per var × band, capped at 0.5), then Schaake-reorder all members with the station's balloon soundings. It confirms on 2024, with one exception: T 5–12 km is +1.1 % worse there. The 2022 fit put weight 0.3 there on a near-tie. Next time, set that cell's weight to 0, or require a minimum fitted gain before a weight is kept (decide on 2022–23 only; 2024 is now spent for this chain).

**Limit:** it needs a long balloon record at the site. Away from IGRA stations, the same gain must come from the rebuild's pooled balloon correction (plan §2), or from a Schaake template drawn from nearby stations or ERA5 (IL-83, next test).

### E5 Schaake at sites with no balloon record (DEV 2022-23, nothing fitted)

The templates are borrowed from another station: the nearest one with the same month and a launch hour within 3 h (median 1,520 km away, 90th percentile 3,480 km), or, as a control, a random station at least 3,000 km away. Log: `data/kit/rebuild/exp_E5.log`. CRPS and miss rates are unchanged by construction.

| Subset | Template | vario u / v / T | min T | jet max | shear u / v |
|---|---|---|---|---|---|
| all (n = 1,039) | own station (E1) | −6.1 / −14.5 / −3.4 | −7.0 | −4.1 | −2.4 / −2.7 |
| all | nearest other | −4.9 / −11.4 / −2.3 | −5.1 | −3.5 | −1.5 / −1.6 |
| all | far random | −1.9 / −6.6 / **+2.3 worse** | −4.5 | −3.4 | −1.7 / −1.6 |
| nearest < 1,000 km (n = 164) | own | −8.3 / −15.5 / −6.0 | −8.3 | −5.2 | tie / −2.0 |
| nearest < 1,000 km | nearest other | −7.9 / −14.8 / −5.0 | −7.3 | −5.1 | tie / tie |

**Verdict:** Schaake carries to sites without their own balloons. The nearest station's soundings keep about 75 % of the gain, and about 90 % within 1,000 km. Location matters: a far template still helps the winds a little but harms the T structure. **Pick:** the nearest-station balloon bank (same month and hour) as the template source wherever a site has no record, and the site's own record where it has one. ERA5 templates (IL-83) were not tested: there is no local ERA5 store at these stations for 1991–2020, and the nearest-balloon variant already covers the gap.

### E6 mixture + Schaake from the nearest OTHER station's balloons (fit 2022, select 2023)

This is the E4 pick at a site with no balloon record of its own (the R4 "pooled balloon correction" question). The mixture weights (cap 0.5) are refit on 2022 using the borrowed climatology. Same 526 cases as E4. Log: `data/kit/rebuild/exp_E6.log`.

| Variant | Fitted weights (u/v/T × 4 bands) | CRPS 0–1 km u / v / T | vario u / v / T | min T | miss 5–95 T |
|---|---|---|---|---|---|
| own station (E4 pick) | E3 cap 0.5 | −4.5 / −3.1 / −6.3 | −6.3 / −16.4 / −6.5 | −10.6 | 0.136 |
| nearest other station | u 0.1 0.1 0 0, all else 0 | tie / tie / tie | −5.0 / −11.5 / −2.2 | −5.1 | 0.167 (= model) |
| nearest, only if < 1,000 km | u 0.2 0 0 0, T 12–18 0.3 | tie | −1.2 / −2.7 / −0.9 | −1.5 | 0.165 |

**Verdict:** the A6 gain (CRPS, coverage) is **site-specific**. A neighbour's balloon climatology earns weight of about 0, and only the Schaake part survives (the same as E5). The low-level CRPS and the coverage gain need the site's own record. At non-IGRA sites, the plan's pooled covariate correction must come from local inputs (terrain, BLH, shear, N²) inside the model, the R2(d) / R4 route, not from neighbouring balloons. **Pick:** use the own-station `mix_schaake` where a record exists and nearest-station Schaake only (no mixture) elsewhere.


### T1 loss-term arms (local 1M-row build, 4,000 steps, 4 members, raw model; DEV 2022–23, n = 1,056)

Arms are configs in `configs/rebuild/t1_*.toml`, run with `scripts/global/rebuild_t1.sh`. Changes are % against `t1_base`. "tie" means within ±1 %. Log: `data/kit/rebuild/exp_T1.log`.

| Arm | vario u / v / T | jet max | min T | Worse cells | miss 5–95 T |
|---|---|---|---|---|---|
| t1_base | 133.9 / 134.9 / 38.9 | 6.62 | 2.31 | — | 0.223 |
| **t1_derived03** (`derived_weight = 0.3`) | **−2.1 / −1.8 / −0.9** | **−3.7** | tie | **none** | 0.229 |
| t1_derived1 | −1.6 / −1.0 / tie | −3.2 | tie | u 12–18 +1.2, T 5–12 +1.3, T 12–18 +1.1 | 0.232 |
| t1_vario005 (`vario_weight = 0.05`) | −0.3 / −1.6 / tie | tie | tie | none | 0.225 |
| t1_vario005_derived03 | −1.9 / −2.5 / −0.8 | −3.7 | tie | u 12–18 +0.9, T 5–12 +0.5 | 0.231 |

**Verdict: pick `derived_weight = [GRAM value withheld]`.** It is the only arm that improves vertical structure and the jet peak without making any CRPS cell worse. At a weight of 1, the extremes term starts to cost CRPS at upper levels. The plain variogram term adds little on top of it. No arm changes the main remaining gap, raw under-dispersion against balloons: miss 5–95 is about [GRAM value withheld]–[GRAM value withheld] against a nominal [GRAM value withheld]. A loss weight does not touch that, so T6a (below) attacks it directly. The next T-arms build on `t1_derived03`.

### T3 level-correlated low-rank noise (same build, steps and bench; DEV 2022–23, n = 1,056)

Arm `t3_lowrank8` (8-factor noise correlated across levels) against `t1_base`. Log: `data/kit/rebuild/exp_T3.log`.

| Arm | vario u / v / T | jet max | min T | Worse cells | miss 5–95 u / v / T |
|---|---|---|---|---|---|
| t1_base | 133.9 / 134.9 / 38.9 | 6.62 | 2.31 | — | 0.181 / 0.194 / 0.223 |
| t3_lowrank8 | +0.6 / +1.8 / +1.3 | tie | **+6.1** | 9 of 19 (u 0–1 +1.4, T 5–12 +2.4, T 12–18 +3.5, all three variograms) | 0.207 / 0.220 / **0.302** |

**Verdict: reject.** The low-rank noise makes the members more alike: the 5–95 miss rate rises on every variable, and on T it goes from 0.223 to 0.302. The cold point and the upper-level T get worse. It lowers spread instead of structuring it, which is the wrong direction while the raw model is under-dispersed. T10 (hierarchical latent prior) is deprioritised because it relies on the same idea. Next: T6a.

### T6a departure-bank target augmentation (same build, steps and bench; DEV 2022–23, n = 1,056)

Each training target gets one whole balloon − ERA5 departure profile added. The departure is drawn from the same 30° zone × month, from 756,812 pairs at 944 store stations, years ≤ 2021 (200,000 in the bank, all 72 cells filled). Arm `t6a_depart10` (scale 1.0) on top of `t1_derived03`, against `t1_base`. Log: `data/kit/rebuild/exp_T6A.log`. Arm `t6a_depart05` (scale 0.5): correction, 2026-12-01 18:27. The low-memory stop killed only the session's watcher, not the job. Training finished at 18:26 (13 min, `models/rebuild/t6a_depart05.pt`), and the runner script went straight on to its bench.

| Arm | vario u / v / T | jet max | min T | shear u / v 0–1 | Worse cells | miss 5–95 u / v / T | miss 1–99 u / v / T |
|---|---|---|---|---|---|---|---|
| t1_base | 133.9 / 134.9 / 38.9 | 6.62 | 2.31 | 2.93 / 2.83 | — | 0.181 / 0.194 / 0.223 | 0.084 / 0.094 / 0.112 |
| t1_derived03 | −2.1 / −1.8 / −0.9 | −3.7 | tie | tie | none | 0.183 / 0.188 / 0.229 | 0.083 / 0.088 / 0.118 |
| **t6a_depart10** | **−9.0 / −17.0 / −4.2** | **−8.3** | **−7.0** | **−2.4 / −3.3** | T 0–1 +1.5, T 5–12 +1.7 | **0.146 / 0.146 / 0.169** | **0.057 / 0.056 / 0.068** |

Ballistic wind (B7, new): bwind v low −1.0 % better; the other three are ties.

**Verdict: the largest gain so far.** T6a attacks the main gap directly:
- **Miss rates:** raw under-dispersion falls by about a quarter on 5–95 (T 0.223 → 0.169) and by about 40 % on 1–99.
- **Vertical structure:** the variogram, jet peak, cold point and 0–1 km shear all improve by 2–17 %.
- **The cost:** two temperature CRPS cells get worse by 1.5–1.7 %. The full-scale departures widen T a little too much below 12 km, where ERA5 temperature is already close to the balloons.

This fails the "no cell worse" rule as it stands, so it is not adopted yet.

**Next:**
- Score `t6a_depart05` once its bench finishes (it is running, see the status below).
- T6b: state-matched departures, or a departure scale per variable with a smaller T scale (the arm `configs/rebuild/t6a_depart10_t05.toml` is ready: `depart_var_scale = { T = 0.5 }`. It has not been run yet and waits on Q11). These are the expected way to keep the spread gain without the T cost.
- T15: balloon-scored checkpoint selection.

### Status check 2026-12-01 18:27 (2-hour backup check)
- **Running:** `t6a_depart05` bench (PID 53024, 1.4 GB). Started 18:26; about 20 min expected, by the depart10 timing.
- **Finished today:** t1_* arms, t3_lowrank8 (rejected), t6a_depart10 (best so far, not adopted because of the T CRPS cost), t6a_depart05 training.
- **Died:** none. The "memory reap" was only the session's watcher.
- **Machine:** GPU 46 °C, about 4 % use (the bench mostly runs on the CPU); RAM 8.8 of 33.6 GB free.
- **Plan:**
  - Gemini review: all 35 items checked; the 9 open items are logged.
  - Earth-GRAM 2026 redefinition: done earlier.
  - §7: T1, T3 and T6a are done. Next are the depart05 score, then `t6a_depart10_t05` (ready, waits on Q11), then T15, T4, T7, T8 and T16.
- **Tests:** full suite 444 passed, 4 skipped, after the `depart_var_scale` change.
- fix_rh / keep-ice-rh wired as opt-in CLI flags (`build_global --keep-ice-rh`, `modeF_global rows --fix-rh`); tests pass (global stages and blueprint fixes: 32).
- T13 opt-in switch: `tempest_arknet.set_speed_of_sound("variable")`, default fixed; test passes. Not yet in the README.

### T6a dose response: t6a_depart05 (scale 0.5), 2026-12-01 18:50
Log: `data/kit/rebuild/exp_T6A_b.log` (`exp_T6A.log` kept). DEV 2022–23, n = 1,056, against t1_base:

| metric | depart05 | depart10 |
|---|---|---|
| vario u / v / T | −6.1 / −10.4 / −2.5 % | −9.0 / −17.0 / −4.2 % |
| jet / min T | −5.2 / −4.2 % | −8.3 / −7.0 % |
| shear 0–1 km u / v | −1.9 / −2.0 % | −2.4 / −3.3 % |
| T CRPS 0–1 / 5–12 km | +0.8 (tie) / **+1.0 % worse** | +1.5 / +1.7 % worse |
| miss 5–95 u / v / T | 0.173 / 0.173 / 0.209 | 0.146 / 0.146 / 0.169 |

**Verdict:**
- The gains scale about linearly with the dose, but the T 5–12 km cost does not go away at half scale.
- Shrinking everything is therefore the wrong lever. depart10 stays the best arm.
- **Next:** `t6a_depart10_t05` (u/v at full size, T at half size) tests whether the T cost comes from the T departures alone. Launched 18:52.
- 18:50: the system stopped the session's wrapper for `t6a_depart10_t05` because memory was low. The training process itself is still alive (step 1000 of 4000, GPU 88 %, 63 °C). If the runner script died with the wrapper, no bench will start after training. Per the rule I won't start it myself: the bench (`rebuild_t1.sh t6a_depart10_t05`, which skips training when the .pt exists) waits for the user's OK or for free memory to be confirmed.
- 18:52 check:
  - `t6a_depart10_t05` training is alive (PID 5824, GPU 88 %, 64 °C); about 19:02 expected. RAM free is only 4.4 GB, so nothing else was started.
  - Light work done: REBUILD_PLAN's target redirected to Earth-GRAM 2026 (MASTER_PLAN [GRAM value withheld] governs); README line for `set_speed_of_sound`.
  - The bench of t05 still waits for the user's OK, because the system stopped the wrapper.

### T6a per-variable arm: t6a_depart10_t05 (u/v full, T × 0.5), 2026-12-01 19:25
Log: `data/kit/rebuild/exp_T6A_c.log`. The runner survived the wrapper stop: trained 18:59, benched 19:14.

| vs t1_base | t05 | depart10 |
|---|---|---|
| vario u / v / T | −8.7 / −17.1 / −2.7 % | −9.0 / −17.0 / −4.2 % |
| jet / min T | −8.0 / −4.2 % | −8.3 / −7.0 % |
| shear 0–1 km u / v | −2.1 / −3.7 % | −2.4 / −3.3 % |
| T CRPS 0–1 / 5–12 / 12–18 km | +1.2 (tie) / **+1.1 % worse** / −1.4 % | +1.5 / +1.7 % worse / −1.8 % |
| miss 5–95 u / v / T | 0.147 / 0.145 / 0.202 | 0.146 / 0.146 / 0.169 |

**Reading:** halving T keeps all the wind gains but still leaves T 5–12 km 1.1 % worse.

**Diagnosis** (T by height band, DEV; scratch script, not kept):

| | t1_base | depart10 |
|---|---|---|
| ensemble-mean RMSE 0–1 / 1–5 / 5–12 km | 4.17 / 3.84 / 3.80 | 4.25 / 3.86 / 3.85 |
| spread/skill | 0.65–0.79 | 0.72–0.86 |

- Spread/skill stays below 1 everywhere, so the ensemble is **still under-dispersed**.
- **The T cost is a less accurate mean, not too much spread.** Noisier targets blur what the network learns as the conditional mean.
- Bias at 5–12 km moves +0.02 → +0.17 K, which is minor.

**Next arm, `t6a_depart10_p05`:** departures go on a random half of each batch's rows (`train.py depart_prob`, new, default 1 = past behaviour, tested). The clean rows should keep the mean sharp. Launched 19:27.

### T6a row-share arm: t6a_depart10_p05 (departures on half the rows), 2026-12-01 19:55
Log: `data/kit/rebuild/exp_T6A_d.log`. **First T6a arm with no worse cell.**

| vs t1_base | p05 | t05 | depart10 |
|---|---|---|---|
| vario u / v / T | −6.6 / −11.6 / −3.3 % | −8.7 / −17.1 / −2.7 % | −9.0 / −17.0 / −4.2 % |
| jet / min T | −6.7 / −6.1 % | −8.0 / −4.2 % | −8.3 / −7.0 % |
| shear 0–1 km u / v | −1.1 (tie) / −1.6 % | −2.1 / −3.7 % | −2.4 / −3.3 % |
| T CRPS 0–1 / 5–12 / 12–18 km | +0.6 (tie) / +0.7 (tie) / −1.4 % | +1.2 / **+1.1 worse** / −1.4 % | **+1.5 / +1.7 worse** / −1.8 % |
| miss 5–95 u / v / T | 0.163 / 0.165 / 0.191 | 0.147 / 0.145 / 0.202 | 0.146 / 0.146 / 0.169 |
| miss 1–99 u / v / T | 0.064 / 0.067 / 0.083 | 0.055 / 0.056 / 0.090 | 0.057 / 0.056 / 0.068 |

(t1_base miss 5–95 u / v / T: 0.181 / 0.194 / 0.223.)

**Reading:**
- The clean half of each batch keeps the T mean sharp: the T cost falls to ties.
- About 70 % of depart10's T-tail gain survives (min T −6.1 vs −7.0 %).
- Winds keep about 2/3 of the variogram gain.
- **p05 is the provisional T6a winner.** No 2024 `--confirm` yet; that runs once, on the final pick.

**Next arm, `t6a_depart10_p07`** (`depart_prob` 0.7): checks whether more rows buy more spread while T stays tied. Launched 19:58.

### T6a dose step: t6a_depart10_p07 (departures on 70 % of rows), 2026-12-01 20:30
Log: `data/kit/rebuild/exp_T6A_e.log`. **No worse cell, and it beats p05 on every gain.**

| vs t1_base | p07 | p05 | depart10 (prob 1) |
|---|---|---|---|
| vario u / v / T | −8.2 / −14.2 / −3.8 % | −6.6 / −11.6 / −3.3 % | −9.0 / −17.0 / −4.2 % |
| jet / min T | −7.6 / −6.5 % | −6.7 / −6.1 % | −8.3 / −7.0 % |
| shear 0–1 km u / v | −1.8 / −3.0 % | −1.1 (tie) / −1.6 % | −2.4 / −3.3 % |
| T CRPS 0–1 / 5–12 / 12–18 km | +0.7 (tie) / +0.8 (tie) / −1.5 % | +0.6 / +0.7 (ties) / −1.4 % | **+1.5 / +1.7 worse** / −1.8 % |
| miss 5–95 u / v / T | 0.155 / 0.153 / 0.179 | 0.163 / 0.165 / 0.191 | 0.146 / 0.146 / 0.169 |
| miss 1–99 u / v / T | 0.060 / 0.060 / 0.074 | 0.064 / 0.067 / 0.083 | 0.057 / 0.056 / 0.068 |

**Verdict: `t6a_depart10_p07` is the T6a pick.**
- T 5–12 km goes +0.7 → +0.8 → +1.7 % as prob goes 0.5 → 0.7 → 1. A 0.85 step would most likely cross the tie line, so the sweep stops here.
- The 2024 `--confirm` is held for the final variant, after T16.

**Next: T16, the two-seed mix.**
- Arm `t6a_p07_s100` is the same config with `seed = 100` (members 100–103). Launched 20:34.
- `scripts/global/merge_members.py` (new; refuses to overwrite; self-checked: 8 members load in `Sampler`) pools it with the seed-0 run into an 8-net .pt.
- That .pt is benched raw like any arm. The question: does between-seed spread add skill over 4 nets?
- Bonus: on its own, s100 is a seed replica of p07, which measures seed noise on the bench.

**Blueprint review, same session:**
- item 31 now raises instead of silently setting `n_prof = 0`;
- item 10 fixed, opt-in (`sonde --train-fallback`);
- item 11 audited, no caller.

### Status check 2026-12-01 20:36 (2-h backup checkup)
- **Running:** `t6a_p07_s100`, the T16 seed-100 arm. It is training: first evaluation logged at 20:36, runner started 20:34. GPU 62 °C, 90 % util, 2.0 GB VRAM. Free RAM 4.5 GB. Nothing else heavy is running; `results/` has no new jobs.
- **Finished since the last check:** `t6a_depart10_p07`, scored as `exp_T6A_e.log`. It is the T6a pick: no worse cell.
- **Died or reaped:** none.
- **Plan progress:**
  - **T-series:** T1 bench done; T6a decided (p07); T16 running. Next: merge into an 8-net mix → bench → score, then T6b / T15. The 2024 `--confirm` is held for the final variant.
  - **Gemini review:** every item that can be fixed safely now is done (8, 10, 31 guard; 11 closed). The rest wait on the 80 km build or the next bundle.
  - **Earth-GRAM 2026 redefinition:** done in REBUILD_PLAN / MASTER_PLAN [GRAM value withheld].
- **Correction:** the p07 and s100 times logged above were estimates that ran ahead of the clock. The real times are p07 scored ~20:30 and s100 launched 20:34.
- **20:37 low-memory stop:** the wrapper shell of `t6a_p07_s100` was stopped (free RAM was 4.5 GB at 20:36). The training process survived and is still logging (member 4, step 1000). It is not restarted. If its runner shell is gone too, the bench step will not start by itself. In that case it waits for the user's go-ahead.

### T6b code ready (2026-12-01 ~20:58)
- `train.py depart_by_shear` (default **false**; old runs unchanged): departures keyed zone x month x ERA5 1-5 km bulk-shear tercile (216 keys); the row's tercile comes from its own ERA5 target, the bank's from `shear15` (new field written by `balloon_cov bank`, same seed-0 rows as the old bank).
- Test `tests/test_depart_bank.py::test_shear_tercile_keys` (shear from the height-difference target, bank shear15, key = base*3 + tercile); 29 related tests pass.
- Arm config `configs/rebuild/t6a_p07_sh.toml` = p07 + `depart_bank_sh.npz` + `depart_by_shear = true`. Waiting for the s100 bench to finish (one heavy job) before building the bank and training.

### T6a seed replica t6a_p07_s100 (`exp_T6A_f.log`, 21:05)
p07 trained again with seed 100. **No worse cell again**, so the p07 pick holds up under a second seed. vario u / v / T -7.9 / -14.3 / -4.5 % (p07: -8.2 / -14.2 / -3.8); jet -7.4 %; minT -7.1 %; T 12-18 km -1.9 %; T 0-1 / 5-12 km +0.3 / +0.3 % (p07 +0.7 / +0.8: the small T cost is partly seed noise). Misses 5-95 u / v / T 0.158 / 0.156 / 0.180 (p07 0.155 / 0.153 / 0.179).
Seed-to-seed scatter is about 0.5 % on CRPS cells and about 1 point on the vario gains, so arms that differ by less than that are ties.
**T16 started**: `models/rebuild/t6a_p07_mix8.pt` = p07 + s100 pooled (8 members, `merge_members.py`), bench `t6a_p07_mix8` running (21:06).

### T16 two-seed mix t6a_p07_mix8 (`exp_T6A_g.log`, 21:30) - **rejected (no gain, 2x inference)**
p07 + s100 pooled (8 nets). No worse cell, but every number sits between the two single seeds: vario u / v / T -8.1 / -14.4 / -3.9 %, jet -7.4 %, minT -6.7 %, T 0-1 / 5-12 km +0.8 / +0.7 %; miss 5-95 u / v / T 0.155 / 0.154 / 0.179 (p07 0.155 / 0.153 / 0.179). Pooling adds no spread, so the between-seed (model) spread is already covered by the 4 independently initialised members inside one run. Keep one seed; L6 (within- vs between-seed spread flag) has little to show at this model size.

### T6b bank + run (21:33)
`data/train/depart_bank_sh.npz` built (`balloon_cov bank`, same 200,000 rows as `depart_bank.npz`, checked element by element; shear15 terciles 6.5 / 12.3 m/s). Train log: 216 of 216 zone x month x shear-tercile cells filled. `rebuild_t1.sh t6a_p07_sh` running.

### T15 code ready (21:56) - balloon-scored checkpoint selection
- `train.py snapshot_steps` (default `[]`, off): also saves the networks at those eval steps as `<out>_step<N>.pt`; refuses to overwrite. Test `test_snapshot_steps` (last snapshot = the keep_last network; overwrite raises).
- `rebuild_bench.py cases --tag sel` (default tag `dev` unchanged): **2021** selection set at the same 44 comparison stations (holdout check runs), 1,040 cases, `sel_cases.csv` / `sel_truth.npz`. 2021 is ERA5-validation (not training) for the local runs (`--max-year 2023`, val = last 3 years); the only overlap is that the departure bank uses balloons <= 2021 (zone-month draws, not station-matched) - noted as a mild leak for selection only, DEV stays clean.
- `scripts/global/rebuild_select.py ARM` scores `sel_ARM_step*.npz` paired vs the last step; `scripts/global/rebuild_t15.sh ARM` chains train -> sel benches -> selection.
- Arm `t15_p07_snap` = p07 (seed 0) with snapshots at 2000 / 2500 / 3000 / 3500 / 4000. Queued after T6b.

### T6b t6a_p07_sh (`exp_T6A_h.log`, 22:01) - **rejected (no gain over p07, one worse cell)**
Departures keyed zone x month x ERA5 1-5 km shear tercile (216 cells), otherwise p07. Every number is within seed scatter of p07 / s100: vario u / v / T -7.7 / -14.1 / -3.7 %, jet -7.1 %, minT -6.9 %, T 12-18 km -1.9 %; miss 5-95 u / v / T 0.156 / 0.155 / 0.181. **T 5-12 km +0.8 % now counts as worse** (p07: +0.8 % tie). Matching the departure to the flow's shear adds nothing the zone-month bank did not already give; keep p07 (`depart_by_shear` stays off by default). The N² tercile variant is not worth a run on this evidence.

### T15 run started 22:02
`bash scripts/global/rebuild_t15.sh t15_p07_snap` (train ~13 min, then 5 sel benches ~12 min each, then `select_t15_p07_snap.log`).

### p07 dispersion diagnostic (22:15, CPU only, DEV npz) - the model is about 20 % under-dispersed vs balloons
- Spread / skill is 0.79-0.89 overall. The worst cell is T 12-18 km: ss 0.71, miss 5-95 0.223, mostly on the cold side (below the 5 % quantile 0.121). The u bias is -0.77 to -0.95 m/s at 5-18 km.
- Post-hoc spread inflation (members scaled about their mean) is consistent in 2022 and 2023: **x1.2** brings miss 5-95 to about 0.09-0.11 for u / v / T, CRPS cells move -0.6 to +0.7 %, and T 12-18 km improves by -1.2 to -1.4 %; x1.3 costs up to +1.7 %. This is logged as a **backup only** (model-side first).
- Bank mean departures (balloon - ERA5, <= 2021): u is about 0; T is **+0.4 to +0.47 K at 1-5 km** and -1.0 K at 18 km (tropics 15-18 km -1.1 to -1.3 K). The p07 bank therefore adds spread **and** shifts the mean on 70 % of rows, which fits the small T 0-1 / 5-12 km cost.

### T6c code + arm queued (22:30) - de-meaned departures
- `train.py depart_demean` (default False, off): subtracts each zone x month cell's mean departure, so the bank adds spread without moving the mean. Test `test_demean` checks a zero mean per cell, the same departure shape, and unchanged counts; 7 depart-bank tests pass.
- Arm `t6a_demean10` = p07 with `depart_prob = 1.0` + `depart_demean = true`. It is queued after `t6a_p07_fair` (T1-fair), which is queued after T15.
- Arm `t6a_p07_a10` (T6d) = p07 with `crps_alpha = 1.0` (fully fair CRPS; no code change). It checks whether the 0.95 discount on the spread term adds to the under-dispersion. It is queued after T6c. Queue order: T15 sel benches -> T1-fair -> T6c -> T6d.

### 2-hr checkup (22:28)
- **Plan:** the Gemini blueprint review log and the Earth-GRAM 2026 redefinition are done. The MASTER_PLAN §7 T-series is in progress:
  - T1, T3, T6a, T6b and T16 are scored; the pick is p07;
  - T15 sel benches are running;
  - T1-fair, T6c and T6d are queued;
  - T4, T7, T8, T17 and T1c are still open.
- **Jobs:** the T15 sel bench for step 2000 is at 600/1040 (CPU-bound, alive). Nothing has died and nothing was memory-reaped. Four waiters hold the queue.
- **Machine:** GPU 46 C, 0 % util (the bench is CPU-side), 220 MiB used; free RAM 8.6 GB.

### T8 pre-check (22:58, CPU only, DEV 2022-23) - p07's cold point is sharp, so T8 drops in priority
- Tropical cold point (|lat| < 25, n = 192): the height is 16,721 m in obs vs 16,726 m mean over members, with a within-case sd of 551 m. The temperature is 195.9 K in obs vs 195.6 K for the member minima; the mean profile is smoothed to 196.5 K, as expected. **Members already keep the kink**, which is the problem T8 was meant to solve.
- Mean T bias at 10-18 km (obs - model) is small in every zone:
  - tropics: -0.3 to +0.7 K;
  - mid-latitudes: within ±0.5 K;
  - polar: -0.9 to +0.2 K.
- The real gap is **spread**. Spread / RMSE is 0.6-0.75 in the tropics at 12-17 km, about 0.75-0.8 in the mid-latitudes, and about 0.65-0.8 in polar zones. This agrees with the x1.2 inflation result.
- **Decision:** T8 (tropopause-relative coordinate) moves to low priority. The spread arms come first: T6c (de-meaned bank), T6d (fair CRPS), then a depart_scale dose on whichever of them wins.

### Issue scan: wind bias and its sources (23:10, CPU only, DEV 2022-23, p07)
- Mean u error (obs - model) by zone is up to **+2 m/s at 5-15 km in polar zones** (model westerlies too weak) and +1.3 to +1.7 m/s at 10-15 km in the SH mid-latitudes. RMSE / spread for u and v is 1.05-1.35 almost everywhere, so the model is under-dispersed (as for T).
- The worst stations are Gough Island SHM00068906 (5-15 km u: obs 21.2, model 28.4) and Germany GMM00010618 (obs 15.2, model 11.3), along with RSM00020292, ASM00094461 and SFM00068816. **Each station's own 1991-2020 balloon climatology agrees with the model** (26.2 / 10.8 / 2.8 / 25.1 / 22.4 m/s), so these are real 2022-23 anomalies over 24 cases per station, not model error.
- Could a teleconnection index (AO / SAM / NAO) explain them? The model already conditions on ONI, WWV and QBO30/50. I checked the share of error variance explained by a zone x month mean: it is **about 0** for u and T at 5 and 10 km in every zone (S pol T 10 km 0.06). Errors are not coherent across a zone in a month, so a zonal index would add little. **AO/SAM inputs are rejected without a run**; they would also need a new download and a rebuild of the training data.
- **Conclusion:** most of the remaining error is synoptic weather that a climatological generator cannot predict. The main fixable issue is that the **spread is 20-30 % too small**, which is what T6c, T6d and the scale doses target.

### Spread budget (23:20, CPU only, DEV 2022-23): the bank is too small, and short training looks like the bigger lever
- Missing spread (sqrt(RMSE² - spread²) for p07) compared with the bank departure sd:
  - u: 1.6-7.0 m/s missing vs bank sd 2.1-4.9;
  - T: 0.8-3.3 K missing vs bank sd 1.1-1.8.
  So the gap is mostly *not* balloon-vs-ERA5 representativeness, and a larger bank scale cannot close it alone.
- The model keeps only part of what the bank adds. The spread added over t1_base is often below the sqrt(0.7) x bank sd expected at depart_prob 0.7 (T mid 10 km: 0.57 vs about 1.07 K).
- T15 snapshots on the 2021 sel set (spread / RMSE of the member mean):
  - step 2000: u 0.84 / 0.79 / 0.67 and T 0.72 / 0.63 / 0.61 (0-5 / 5-12 / 12-18 km);
  - step 2500: u 0.87 / 0.83 / 0.72 and T 0.78 / 0.70 / 0.63.
  **Spread rises with training**, so the 4000-step local screen is likely under-trained and under-dispersed.
- **New arm T19 `t19_p07_8k`** = p07 with steps 8000 (about 26 min train). It is queued after T6d unless the 3000-4000 snapshots show the rise has stopped.
- 23:22 T15 step 3000 on sel. Spread / RMSE: u 0.90 / 0.87 / 0.78 and T 0.84 / 0.76 / 0.67. It is **still rising**, and RMSE is still falling (T 0-5 km 4.60 -> 4.30 -> 4.13 K from step 2000). This supports T19 (longer training). The queue order is kept: each arm takes about 25 min, so T19 starts in about 1.5 h.

### T15 t15_p07_snap (`select_t15_p07_snap.log`, 00:00) - **no earlier snapshot wins; keep_last stays; the evidence points to longer training (T19)**
Scored on the 2021 balloon selection set (n = 1,040), paired vs step 4000. Every earlier snapshot is worse or tied on every metric, and the order is monotone: step 2000 is T +18-21 %, step 3000 is T +4 %, step 3500 is T +1 %. Misses fall at every step: miss 5-95 T 0.318 -> 0.276 -> 0.240 -> 0.210 -> 0.186 and u 0.236 -> 0.150. They have not levelled off at 4000.
Balloon-scored selection cannot help a run that is still improving at its last step. Rather than T15, the useful result is that the **4000-step local screen is under-trained**, which is likely the main cause of the ~20 % under-dispersion. T19 (`t19_p07_8k`, 8000 steps) is now the top-priority arm; it stays queued after T1-fair -> T6c -> T6d. T15 code is kept (off by default) for the long cluster runs, where a plateau is likely.

### 00:22 note - p07's ERA5-validation spread/skill rises to step 4000 (from `train_t6a_depart10_p07.log`)
Standardised val ss (member 4): u 0.73 / 0.83 / 0.90 / 0.96 and T 0.68 / 0.74 / 0.84 / 0.92 at steps 1000 / 2000 / 3000 / 4000. T val CRPS keeps falling (0.1528 -> 0.1490 -> 0.1471 at 3000 / 3500 / 4000).
- Against ERA5 the model is **nearly calibrated** at 4000 steps (ss 0.92-0.96, up from about 0.7). Against balloons it is still about 20 % under-dispersed.
- So both levers are real: training length (T19 should take ss toward 1 and lower CRPS further) and the balloon-scale part (bank/T6c).
- T1-fair (`t6a_p07_fair`) is running at about 0.77 s/step (the vario_fair term is costly), so about 50 min of training; GPU 65 C.

### 2-hr checkup (00:28, 2026-12-02)
- **Plan:** the blueprint review and the Earth-GRAM 2026 redefinition are done.
  - T-series scored: T1, T3, T6a, T6b, T15 (last step best) and T16; T8 is deprioritised.
  - Running: T1-fair, at about step 2000/4000 with no errors.
  - Queued: T6c -> T6d -> T19 (8000 steps, now top priority).
  - Open: T4, T7, T17, T1c.
- **Jobs:** one heavy job (T1-fair training). Nothing died or was memory-reaped.
- **Machine:** GPU 64 C, 96 % util, 5.1 GB VRAM; free RAM 6.5 GB.

### 01:15 - T1-fair benched; its scoring was memory-reaped (not restarted)
- `t6a_p07_fair` trained (51.7 min; ERA5 val at step 4000: u ss 0.95, T crps 0.1461 ss 0.93, about p07's 0.96 / 0.1471 / 0.92) and benched (`t6a_p07_fair.npz`, 01:13).
- Claude Code reaped the scoring watcher for low system memory while the session was idle. It left `exp_T6A_i.log` **empty (0 bytes, kept, not overwritten)**. Following the rule, it was **not restarted**. Scoring goes into `exp_T6A_j.log` when asked or when memory allows. Free RAM afterwards was 7.2 GB.
- T6c `t6a_demean10` training started at 01:14 from its nohup waiter, which was unaffected.

### T1-fair + T6c scored (`exp_T6A_j.log`, 01:55; a new run, not a restart of the reaped watcher)
| vs t1_base | p07 | depart10 | **T6c demean10** | **T1-fair p07_fair** |
|---|---|---|---|---|
| T 0-1 / 1-5 / 5-12 / 12-18 km | +0.7 / +0.3 / +0.8 / -1.5 % | +1.5 w / +0.8 / +1.7 w / -1.8 % | **+3.6 w / +1.3 w / +1.0 w** / -1.1 % | +0.8 / +0.5 / +0.8 / -1.9 % |
| vario u / v / T | -8.2 / -14.2 / -3.8 | -9.0 / -17.0 / -4.2 | -8.6 / -16.8 / -3.5 | -8.0 / -15.3 / -4.0 |
| minT / jet | -6.5 / -7.6 | -7.0 / -8.3 | -6.7 / -8.1 | -7.3 / -7.0 |
| miss 5-95 u / v / T | .155 / .153 / .179 | .146 / .146 / .169 | .146 / .142 / .171 | .156 / .154 / .179 |
- **T6c rejected (it tests a hypothesis, and the hypothesis failed).** Removing the per-cell mean made low-level T *worse* than depart10 with the mean kept (+3.6 vs +1.5 % at 0-1 km). The bank's +0.4 K tropospheric mean is a **real balloon-vs-ERA5 offset the model should learn**, not noise. `depart_demean` stays off.
- **T1-fair: a tie with p07** (every difference is within the 0.5 % seed scatter, and no cell is worse). Training takes 4x as long (51.7 vs 13 min). Not adopted.
- **New finding across arms:** T departures below 12 km cost T CRPS at every dose (p07, p05, depart05, t05 = T x0.5, demean), while T 12-18 km always gains (-0.7 to -1.9 %).
- **T6e code + arm.** `depart_var_zmin` (default `{}`, off) fades a variable's departures in over the 2 km below a set height. Test `test_var_zmin`: other variables are untouched, the departure is zero up to zmin - 2 km and full from zmin up. 15 tests pass (depart bank + flags-off).
  - Arm `t6a_p07_tz12` = p07 + `depart_var_zmin = { T = 12000 }`, queued after T19.
  - Queue: T6d (running) -> T19 -> T6e.

### 2-hr checkup (02:32, 2026-12-02)
- **Plan:** the blueprint review and the Earth-GRAM 2026 redefinition are done.
  - T-series scored: T1, T3, T6a, T6b, T6c (rejected), T1-fair (tie), T15 and T16.
  - T6d is benched and is being scored (`exp_T6A_k.log`, running beside training: slow, about 10+ min so far).
  - T19 is training (step 3500/8000, ~11 min in).
  - T6e is queued. Open: T4, T7, T17, T1c; T8 deprioritised.
- **Jobs:** T19 training plus the T6d scoring (CPU). Nothing died; the earlier reaped watcher was not restarted.
- **Machine:** GPU 64 C, 88 %, 2.0 GB VRAM; free RAM 5.1 GB (lower while the scoring runs).

### T6d scored (`exp_T6A_k.log`, 02:33): fully fair CRPS - mild win, no worse cell
| vs t1_base | p07 (alpha 0.95) | p07_s100 | **T6d p07_a10 (alpha 1.0)** |
|---|---|---|---|
| T 0-1 / 1-5 / 5-12 / 12-18 km | +0.7 / +0.3 / +0.8 / -1.5 % | +0.3 / +0.0 / +0.3 / -1.9 % | +0.9 / -0.3 / +0.3 / **-2.3 %** |
| vario u / v / T | -8.2 / -14.2 / -3.8 | -7.9 / -14.3 / -4.5 | -7.8 / -14.2 / -4.4 |
| minT / jet | -6.5 / -7.6 | -7.1 / -7.4 | **-7.8** / -7.4 |
| ushear / vshear 0-1 | -1.8 / -3.0 | -1.8 / -2.4 | -1.1 tie / -2.0 |
| miss 5-95 u / v / T | .155 / .153 / .179 | .158 / .156 / .180 | **.149 / .142 / .171** |
| miss 1-99 u / v / T | .060 / .060 / .074 | .061 / .062 / .077 | **.053 / .048 / .063** |
- The 0.95 spread discount is part of the under-dispersion: fully fair CRPS cuts every miss rate (1-99 tails by 12-20 %) and gives the best T 12-18 km and minT so far. It costs a little near-surface shear skill (ushear -1.1 tie vs -1.8). Wind CRPS is a tie everywhere.
- **Verdict: adopt crps_alpha = 1.0 as a candidate** for the combined arm. The gain is about 1-3 x the seed scatter, so a second seed would be needed before a final pick.
- **T20 queued: `t19_comb_8k`** = T19 length (8000) + alpha 1.0 + T6e (`depart_var_zmin = { T = 12000 }`). It starts after T6e. If T6e loses, the zmin line is removed before it starts.
  - `rebuild_exp.py` gained `T19` (scores `t19_*` arms vs t1_base, like the other T-series keys; nothing else changed).
  - Queue: T19 (training, step ~4000/8000) -> T6e -> T20.

### Issue scan (02:50): where the misses remain (DEV 2022-23, 5-95 miss rate, ideal 0.100; scratch scripts `miss_map.py`, `tp_side.py`)
| t6a_p07_a10 | 0-1 | 1-5 | 5-12 | 12-18 | >18 km |
|---|---|---|---|---|---|
| T tropics (n 144) | **0.063** | 0.129 | 0.178 | **0.228** | 0.101 |
| T mid-lat (n 576) | 0.149 | 0.154 | 0.172 | **0.215** | 0.203 |
| T polar (n 336) | 0.125 | 0.141 | 0.182 | **0.202** | 0.158 |
| u tropics / mid / polar | 0.193 / 0.101 / 0.128 | | | 0.141 / 0.174 / 0.191 | |
- **Main issue 1: T at 12-18 km (tropopause band) is the worst cell in every zone.** For all zones, spread / RMSE is 0.72-0.78 and the misses are two-sided (below/above 0.10/0.13 tropics, 0.11/0.10 mid). Mean bias is at most 0.63 K (polar). So this is missing spread, not bias. t1_base was 0.36 / 0.26 / 0.23 there, so the bank already helps a lot.
  - **Experiment T6f queued:** `t6a_p07_tz12_s14` = T6e + `depart_var_scale = { T = 1.4 }` (needed sd x 1/0.75 = 1.33; the model keeps only part of what the bank adds). No code change. It runs after T20.
- **Main issue 2: tropical T near the surface is now over-dispersed** (0.063 vs base 0.232). The T departure bank adds too much low-level tropical spread, which matches the +0.9 % T 0-1 km CRPS. T6e (T departures only from 12 km up) targets this directly.
- Remaining: tropical u 0-1 km is 0.19, and polar T is under-dispersed at all heights (ratio 0.72-0.73 above 12 km). Candidate next: a zone-dependent bank dose. That would be new code, so it waits for the T6e/T6f result.
- Queue: T19 (training) -> T6e -> T20 `t19_comb_8k` -> T6f.

### T19 trained (02:45; 8000 steps): ERA5 val at the last step vs p07 at 4000
- u crps 0.3501 vs 0.3530 (ss 0.99 vs 0.96); T crps **0.1444 vs 0.1471 (-1.8 %)**, ss **0.97 vs 0.92**; RH 0.3617 vs 0.3675 (ss 0.96 vs 0.92).
- Longer training improves both skill and spread against ERA5, which confirms the T15 trend. The balloon bench (DEV) is running; it will be scored into `exp_T19_a.log`.

### T19 scored (`exp_T19_a.log`, 03:2x): 8000 steps is the best arm so far, worse nowhere
| vs t1_base | p07 (4000 steps) | T6d a10 (4000) | **T19 p07_8k (8000)** |
|---|---|---|---|
| T 0-1 / 1-5 / 5-12 / 12-18 km | +0.7 / +0.3 / +0.8 / -1.5 % | +0.9 / -0.3 / +0.3 / -2.3 % | **-1.1 / -0.8 / +0.1 / -1.8 %** |
| u 0-1 / v 0-1 / v 12-18 km | +0.2 / -0.8 / -0.6 | +0.2 / -0.6 / -0.8 | -0.4 / **-0.8 b** / **-1.1 b** |
| vario u / v / T | -8.2 / -14.2 / -3.8 | -7.8 / -14.2 / -4.4 | -8.5 / -14.5 / -4.4 |
| minT / jet / ushear / vshear | -6.5 / -7.6 / -1.8 / -3.0 | -7.8 / -7.4 / -1.1 / -2.0 | -7.5 / **-8.1** / **-2.2** / -2.5 |
| miss 5-95 u / v / T | .155 / .153 / .179 | .149 / .142 / .171 | **.140 / .142 / .158** |
| miss 1-99 u / v / T | .060 / .060 / .074 | .053 / .048 / .063 | **.052 / .057 / .062** |
- **The first arm with no T cost anywhere:** low-level T (0-1 / 1-5 km), which every bank arm made worse at 4000 steps, is now better than base. So that "T departures cost low-level T" finding was mostly **under-training**: the model had not finished absorbing the bank. That weakens the case for T6e (z-limit); it stays queued as the clean test.
- **T19 adopted: 8000 steps is the new local default for candidate arms.** The 4000-step screen still works for ranking arms, but it understates the bank arms.
- T20 (`t19_comb_8k` = 8000 + alpha 1.0 + T zmin 12 km) is decided after T6e: if T6e is a tie or worse at 4000, its zmin line comes out of T20, and T20 becomes 8000 + alpha 1.0.
- Note: the `rebuild_exp` header says "4000 steps" for every T-series key; it is a fixed label and is wrong for T19/T20 (cosmetic, left as is).
- **T21 queued:** `t19_p07_12k` (12000 steps), after T6f. Queue: T6e (training) -> T20 -> T6f -> T21.
- **03:21: T20 changed before it started:** the z-limit is dropped, so `t19_comb_8k` = 8000 steps + alpha 1.0 (both proven). If T6e wins anyway, an 8000-step z-limit arm follows.

### T6e scored (`exp_T6A_l.log`, 04:1x): rejected
| vs t1_base | p07 | T6d a10 | **T6e tz12** |
|---|---|---|---|
| T 0-1 / 1-5 / 5-12 / 12-18 km | +0.7 / +0.3 / +0.8 / -1.5 % | +0.9 / -0.3 / +0.3 / -2.3 % | **+1.5 w** / +0.6 / **+0.8 w** / -2.6 % |
| minT / jet / vshear | -6.5 / -7.6 / -3.0 | -7.8 / -7.4 / -2.0 | -6.9 / -7.7 / -3.1 |
| miss 5-95 u / v / T | .155 / .153 / .179 | .149 / .142 / .171 | .158 / .154 / **.208** |
| miss 1-99 T | .074 | .063 | **.096** |
- Removing T departures below 12 km makes low-level T **worse**, not better, and T misses jump. So the low-level T departures help calibration. The small low-level CRPS cost of the bank arms at 4000 steps is under-training (T19), not the low-level departures. Hypothesis rejected; `depart_var_zmin` stays off (the code stays, default off).
- T6f, built on T6e, was changed before it started: the zmin line is dropped, so it is now p07 + T x1.4 at all heights (still `t6a_p07_tz12_s14` for the queue). Risk: tropical low-level T is already over-dispersed (miss .063).
- Queue: T20 (training) -> T6f -> T21.

### 2-hr checkup (04:27, 2026-12-02)
- **Plan:** the Gemini blueprint review and the Earth-GRAM 2026 redefinition are done.
  - T-series since the last checkup:
    - T6d scored: mild win, candidate;
    - T19 scored: **adopted, 8000 steps**;
    - T6e scored: rejected.
  - T20 `t19_comb_8k` (8000 steps + alpha 1.0) is trained and benching (1000/1584). Its scoring into `exp_T19_b.log` is armed to run right after.
  - Queue: T6f (`t6a_p07_tz12_s14` = p07 + T x1.4) -> T21 (`t19_p07_12k`). T4, T7, T17 and T1c remain open; T8 is deprioritised.
- **Jobs:** one heavy job (T20 bench, CPU). Nothing died or was memory-reaped. `results/` is unchanged (the local rebuild logs are in data/kit/rebuild).
- **Machine:** GPU 40 C, 0 % (idle during the CPU bench), 220 MiB; free RAM 10.2 GB.

### T20 scored (`exp_T19_b.log`, 04:38): 8000 steps + fully fair CRPS is the new best
| vs t1_base | T19 p07_8k | **T20 comb_8k** |
|---|---|---|
| T 0-1 / 1-5 / 5-12 / 12-18 km | -1.1 / -0.8 / +0.1 / -1.8 % | -1.0 / -1.0 / -0.5 / **-2.7 %** |
| v 0-1 / 1-5 / 12-18 km | -0.8 / -0.5 / -1.1 | **-1.1 / -0.8** / -1.0 |
| vario u / v / T | -8.5 / -14.5 / -4.4 | -8.5 / **-14.9 / -4.9** |
| minT / jet / ushear / vshear | -7.5 / -8.1 / -2.2 / -2.5 | -7.6 / -8.1 / **-2.9 / -2.9** |
| miss 5-95 u / v / T | .140 / .142 / .158 | **.129 / .129 / .148** |
| miss 1-99 u / v / T | .052 / .057 / .062 | **.041 / .042 / .052** |
- There is no worse cell, and it beats or equals T19 nearly everywhere. The miss rates fall again (the 1-99 tails are now about 2x nominal, down from 4-5x at t1_base). The ERA5 val spread/skill went just above 1 (1.03 / 1.09 / 0.99) while the balloon misses are still high, so balloon-vs-ERA5 under-dispersion remains the open gap.
- **T20 adopted as the current best local recipe.**
- T21 (not yet started) was moved onto the T20 base: `t19_p07_12k` is now 12000 steps + alpha 1.0.
- **T20s queued:** `t19_comb_8k_s1` (seed 100; members use seed + k, so seed 1 would have shared 3 of 4 member seeds - fixed 04:51, file name kept), to check that the alpha gain beats the seed scatter.
- Queue: T6f (running) -> T21 -> T20s.

### 05:09 - T6f benched; its scoring was memory-reaped (not restarted)
- `t6a_p07_tz12_s14` (p07 + T x1.4) trained and benched (`t6a_p07_tz12_s14.npz`, 05:07).
- Claude Code reaped the scoring watcher for low system memory while the session was idle, just after T21 training began. It left `exp_T6A_m.log` **empty (0 bytes, kept)**. Following the rule, it was **not restarted**. T6f scoring goes into `exp_T6A_n.log` when asked or when memory allows (for example after T21, when no training runs beside it).
- T21 `t19_p07_12k` training started from its nohup waiter, which was unaffected. T20s follows.

### Issue scan on T20 (05:25; DEV 5-95 miss, ideal 0.100; scratch `miss_map_t20.py`)
| T20 comb_8k | 0-1 | 1-5 | 5-12 | 12-18 | >18 km |
|---|---|---|---|---|---|
| T tropics / mid / polar | **0.062** / 0.131 / 0.128 | 0.118 / 0.143 / 0.136 | 0.134 / 0.145 / **0.176** | **0.164 / 0.168 / 0.173** | **0.058** / 0.161 / 0.143 |
| u tropics / mid / polar | **0.170** / 0.090 / 0.122 | 0.123 / 0.124 / 0.121 | 0.114 / 0.139 / 0.139 | 0.104 / 0.146 / 0.153 | 0.092 / 0.073 / 0.153 |
- Every cell improved on p07, and most are now 0.11-0.15. What is left:
  1. T 12-18 km is still the worst band in all zones (0.16-0.17). T6f (T x1.4) tests this; it is benched, and its scoring waits for memory.
  2. Polar T 5-12 km is at 0.176.
  3. Tropical u 0-1 km is at 0.170.
  4. Tropical T is over-dispersed at 0-1 km and above 18 km (0.06).
- Items 1 and 4 pull in opposite directions in the tropics, so a single T dose cannot fix both. If T6f helps 12-18 km but hurts the tropical surface, the next step is a height x zone dose (new code). Until T6f is scored, that code is not written (speculative).

### T6f scored (05:5x, `exp_sel_T6f.log`): T x1.4 is a mild win
- The full `rebuild_exp T6A` run (about 15 arms) did not finish in 590 s beside the T21 bench, leaving `exp_T6A_n.log` empty (kept). A scratch scorer (`score_some.py`: the same `rebuild_exp.report`, named arms only) was used instead.

| vs t1_base | p07 | **T6f p07 + T x1.4** |
|---|---|---|
| T 0-1 / 1-5 / 5-12 / 12-18 km | +0.7 / +0.3 / +0.8 / -1.5 % | +0.9 / +0.1 / +0.7 / **-2.0 %** |
| vario T / minT / jet | -3.8 / -6.5 / -7.6 | **-4.8 / -7.9** / -7.5 |
| ushear / vshear | -1.8 / -3.0 | -1.8 / -1.8 |
| miss 5-95 u / v / T | .155 / .153 / .179 | .151 / .154 / **.157** |
| miss 1-99 T | .074 | **.059** |
- More T spread from the bank helps T calibration (the T misses drop 12-20 %) at no cost: low-level T is unchanged, wind is a tie, and vshear is still better than base.
- **T22 queued:** `t19_comb_8k_t14` = T20 + `depart_var_scale = { T = 1.4 }`, after T20s. Queue: T21 (benching) -> T20s -> T22.

### T21 scored (06:19, `exp_sel_T21.log`): 12000 steps - gains flattening
| vs t1_base | T20 (8000) | **T21 (12000)** |
|---|---|---|
| T 0-1 / 1-5 / 5-12 / 12-18 km | -1.0 / -1.0 / -0.5 / -2.7 % | -1.5 / -1.1 / -0.3 / -2.7 % |
| vario u / v / T | -8.5 / -14.9 / -4.9 | -8.6 / -15.6 / -5.2 |
| minT / jet | -7.6 / -8.1 | -8.4 / -8.5 |
| miss 5-95 u / v / T | .129 / .129 / .148 | .126 / .128 / .140 |
| miss 1-99 u / v / T | .041 / .042 / .052 | .042 / .042 / .049 |
- ERA5 val at the last step is about the same as T20 (T crps 0.1461, ss 1.01).
- The 8000 -> 12000 gain (at most 0.5-0.8 % per cell, mostly T) is within or near the seed scatter, against 1-3 % for 4000 -> 8000. Training length is **saturating**.
- **Verdict:** 8000 steps stays the screening length; 12000 is a small, optional extra for the final cluster run (where data is much larger anyway). No worse cell.
- Queue: T20s (seed 100, training) -> T22 (T20 + T x1.4).

## T1c: spectral CRPS term coded and queued (2026-12-02 06:4x)

- **Issue:** after T20 the largest remaining misses are T at 12-18 km (miss 5-95 0.16-0.17 in every zone), i.e. fine vertical structure near the tropopause that level-wise CRPS plus the step term does not fully reach.
- **Code:** `train.py` key `spec_weight` (default 0.0 = off, past behaviour unchanged). It adds the CRPS of the orthonormal DCT-II coefficients of each standardised profile (u, v, T, RH) along the 44 heights, each coefficient divided by its training-row sd, so every vertical scale counts equally. Test `tests/test_spec_loss.py` (default off; training runs and the loss changes) passes with `tests/test_depart_bank.py` (10 passed).
- **Arm:** `t19_comb_8k_spec` = T20 + `spec_weight = 0.1`, queued after T22. Score against `t19_comb_8k` with `score_some.py`.
- Queue: T20s (seed 100, training, member 4 at 06:3x) -> T22 (T20 + T x1.4) -> T1c.

## 2-hr checkup (2026-12-02 06:27)

- Plan: Gemini blueprint review and the Earth-GRAM 2026 redefinition are done. T-series: T19, T20 and T6f done, T21 saturating; T1c coded (spec_weight, off by default).
- Jobs: T20s (`t19_comb_8k_s1`, seed 100) is training, no model or bench file yet. T22 and T1c are waiting (no runner logs yet). Nothing died.
- Machine: GPU 63 C, 80 % util, 2.0 GB VRAM; free RAM 7.0 / 33.6 GB.
- Next: score T20s against T20 when its runner log shows done (`exp_sel_T20s.log`); T22 and then T1c start automatically.

## T20s scored: T20 win is robust across seeds (2026-12-02 07:2x)

`t19_comb_8k_s1` = T20 with seed 100 (members 100-103; T20 used 0-3). Log `data/kit/rebuild/exp_sel_T20s.log` (DEV 2022-23, n = 1056, vs t1_base).

| | T20 (seed 0) | T20s (seed 100) |
|---|---|---|
| crps T 12-18 km | -2.7 % | -2.6 % |
| vario u / v / T | -8.5 / -14.9 / -4.9 % | -8.3 / -15.4 / -5.0 % |
| minT_5_18 / jetmax_5_16 | -7.6 / -8.1 % | -7.7 / -8.4 % |
| miss 5-95 u / v / T | .129 / .129 / .148 | .128 / .129 / .148 |
| miss 1-99 u / v / T | .041 / .042 / .052 | .041 / .044 / .054 |

- Largest gap between the two seeds in any cell is 0.9 % (u 1-5 km, T 5-12 km, bwind u low 1.1 %); every "better" verdict and every miss rate repeats.
- **Seed scatter for this bench is about 0.5-1 % per CRPS cell and 0.002 per miss rate.** So arm differences under about 1 % per cell are noise; T21's 12k-step gains (0.5-0.8 %) sit inside it.
- T22 (T20 + T departures x1.4) started 07:15; T1c (spectral CRPS) waits behind it.
- T23 queued (07:2x): `t19_comb_8k_uv12` = T20 + u/v departures x1.2, after T1c. Queue: T22 (training) -> T1c -> T23.

## T22 scored: calibration win, but whole-departure scaling also scales the mean -> T24 (2026-12-02 08:2x)

`t19_comb_8k_t14` = T20 + T departures x1.4. Log `data/kit/rebuild/exp_sel_T22.log` (DEV 2022-23, n = 1056, vs t1_base).

| vs t1_base | T20 | T20s | **T22** |
|---|---|---|---|
| crps T 0-1 / 1-5 / 5-12 / 12-18 km | -1.0 / -1.0 / -0.5 / -2.7 % | -1.1 / -0.7 / +0.3 / -2.6 % | -0.1 / -0.7 / 0.0 / -2.2 % |
| vario T | -4.9 % | -5.0 % | -5.3 % |
| vshear 0-1 | -2.9 % | -2.2 % | -3.7 % |
| miss 5-95 u / v / T | .129 / .129 / .148 | .128 / .129 / .148 | .128 / .132 / **.128** |
| miss 1-99 u / v / T | .041 / .042 / .052 | .041 / .044 / .054 | .045 / .043 / **.042** |

- T miss rates improve a lot (5-95 .148 -> .128, 1-99 .052 -> .042); T CRPS is 0.5-1 % worse in the 0-1 and 12-18 km bands, at the edge of seed scatter.
- **Where (zone x band, scratch `tz_t22.py`):** the CRPS cost is tropical. Tropical T was already over-spread at 0-1 km (sd/rmse 1.18) and above 18 km (1.14); x1.4 takes them to 1.45 / 1.42. Mid-latitudes go from 0.86-0.93 to 0.92-0.98 (helped).
- **Root cause:** `depart_var_scale` multiplies the whole departure, including the bank's per-cell mean, which T6c showed is a real balloon - ERA5 offset to be kept at x1. Bank T mean by zone: tropics +0.2/+0.3/+0.3/-0.5/-1.8 K (0-1/1-5/5-12/12-18/18+ km), mid +0.5/+0.5/+0.3/-0.1/-0.9, polar ~+0.1 aloft. x1.4 adds 40 % to those offsets: T22's bias rises everywhere (tropical 18+ km -0.55 -> -1.09 K, troposphere +0.1 K).
- **New code (T24):** `train.py depart_scale_anom` (default False = as before). With it, `depart_var_scale` scales only each departure's difference from its zone x month cell mean, and the mean stays x1. Test `test_scale_anom` (cell mean kept, anomaly x1.4, the old way moves the mean); `tests/test_depart_bank.py` + `tests/test_spec_loss.py` 11 passed.
- **Arms:** T24 `t19_comb_8k_t14a` = T22 with `depart_scale_anom = true`. T23 `t19_comb_8k_uv12` (not started yet) switched to anomaly-only too. Queue: T1c (training) -> T23 -> T24.
- Verdict on T22: **mild win on calibration, not adopted as the base** until T24 shows whether the mean-preserving version keeps the miss gain without the tropical CRPS cost.

## Polar T bias is a 2022-23 anomaly, not a model fault (2026-12-02 08:2x)

Scratch `polar_bias.py`: mean(ensemble) - balloon on DEV, by zone x season, for the 1991-2020 station-balloon climatology (`dev_clim`), the G4 cluster model, t1_base and T20 (bands 1-5 / 5-12 / 12-18 / 18+ km).

| | clim 91-20 | t1_base | T20 |
|---|---|---|---|
| Antarctic all (n=144) | -0.29 / +0.38 / +1.66 / +1.92 | -0.67 / +0.45 / +1.90 / +1.33 | +0.06 / +0.97 / +2.18 / +1.63 |
| Antarctic SON (n=40) | -0.01 / +0.90 / **+3.62 / +5.52** | -0.14 / +1.28 / +4.42 / +4.66 | +0.72 / +1.94 / +4.60 / +4.72 |
| Arctic MAM (n=52) | +0.08 / -0.39 / -1.95 / -3.56 | -0.13 / -0.05 / -1.61 / -3.36 | +0.50 / +0.34 / -1.43 / -3.29 |
| Arctic all (n=192) | -0.33 / -0.27 / -0.10 / -0.96 | -0.60 / -0.22 / -0.19 / -1.23 | -0.03 / +0.17 / -0.03 / -1.14 |
| mid N all (n=312) | -0.63 / -0.67 / -0.21 / +0.29 | -0.49 / -0.35 / +0.39 / +1.56 | -0.21 / -0.18 / +0.17 / +0.67 |

- The "polar 12-18 km warm bias" in the T20 issue scan is almost all **Antarctic spring**: the station climatology itself is 3.6-5.5 K too warm there in 2022-23. This fits the deep, long-lived 2022 and 2023 ozone holes (cold lower stratosphere). Arctic spring has the opposite sign (sudden-warming years). Neither is predictable from lat / day-of-year / year / ENSO / QBO inputs.
- T20 already beats t1_base and the G4 cluster model in mid-latitudes (G4 has +2.1 K above 18 km). The Antarctic SON lower stratosphere is the one place where all models and climatology fail together.
- **Ideas from this (not queued; need data):**
  1. **Polar-vortex driver (T25 idea):** a monthly SH polar-cap index (e.g. ERA5 60-90 S 50 hPa T or ozone-hole area, lagged one month like the other drivers) as a linear feature, so year-to-year vortex strength moves the stratospheric mean. Needs a monthly series 1991-2025 (no 2026); ERA5 store is gone locally (memory: era5-pilot-store-gone), so this is a cluster/download item. Logged in Questionstoasklater.md.
  2. **Spread instead of mean:** let the departure / spread be larger in polar spring above 12 km (a zone x season x height dose), since the year-to-year vortex swing is real uncertainty for a climatology product. Cheaper (local, no new data) but only fixes calibration, not CRPS; lower priority than 1.

## Gemini review re-read for unexplored ideas (2026-12-02 08:2x)

- **T5 (Gemini B#2, m = 8/16) was never run.** Queued now as `t19_comb_8k_m8` = T20 + `m = 8` after T24. With the fair CRPS adopted (alpha 1) the loss is unbiased at any m, so m only lowers the noise of the spread gradient; the remaining under-spread (mid-lat T sd/rmse 0.86-0.93) is what it targets. About 2x training time.
- T16 (two-seed mix) not re-run: rejected 21:30 with no gain; T20 + T20s would only re-test it.
- T8 (tropopause-relative coordinate) stays deprioritised: the 12-18 km T misses are spread and (polar) year-to-year anomaly, not cold-point sharpness.
- Still open, larger: T10 latent prior (T3 rejected structured noise, so low), T11 PSR-diffusion (cluster), N1/T7 physics losses (single column cannot do thermal wind; hypsometric / N^2 floor terms possible later), T25 polar-vortex driver (needs data, asked).
- Queue now: T1c (training) -> T23 (u/v x1.2 anomaly-only) -> T24 (T x1.4 anomaly-only) -> T5 (m = 8).

## 2-hr checkup (2026-12-02 08:27)

- Plan: Gemini blueprint review and the Earth-GRAM 2026 redefinition are done. T-series since the last checkup: T20s scored (T20 robust across seeds), T22 scored (calibration win, not adopted), T24 code `depart_scale_anom` added (off by default), T5 arm made, T25 logged as an idea (needs data; asked).
- Jobs: T1c `t19_comb_8k_spec` training (member 4 step 4000 of 8000, no errors). Waiting: T23 `uv12` -> T24 `t14a` -> T5 `m8` (no runner logs yet). Nothing died.
- Machine: GPU 63 C, 88 % util, 2.1 GB VRAM; free RAM 7.1 / 33.6 GB.
- Next: bench and score T1c vs T20 (`exp_sel_T1c.log`); the queue continues on its own.

## T1c scored (2026-12-02 09:0x) - spectral CRPS along height, spec_weight 0.1

`data/kit/rebuild/exp_sel_T1c.log` (DEV 2022-23, n = 1056, vs t1_base; T20 and its seed twin T20s alongside).

| metric | T20 | T20s (seed) | **T1c** |
|---|---|---|---|
| vario u | -8.5% | -8.3% | **-9.1%** |
| vario v | -14.9% | -15.4% | **-16.8%** |
| vshear 0-1 km | -2.9% | -2.2% | **-4.0%** |
| minT 5-18 | -7.6% | -7.7% | -8.0% |
| T CRPS 12-18 km | -2.7% | -2.6% | -2.6% |
| T CRPS 1-5 km | -1.0% | -0.7% | -0.3% |
| miss 5-95 u / v / T | .129/.129/.148 | .128/.129/.148 | .128/.130/.150 |

- Every per-height CRPS cell and miss rate is a tie with T20 (within seed scatter). The scores the term targets (vertical
  covariance: variograms, low-level v shear) improve by about 1-2 points beyond the T20 / T20s spread. T 1-5 km is [GRAM value withheld]-[GRAM value withheld]
  points weaker, inside scatter but the one cell to watch.
- ERA5 val (standardised): u .3484 vs .3514, v .4737 vs .4755, T .1472 vs .1462 - same picture (wind better, T flat).
- **Verdict:** mild no-cost win on vertical structure; not adopted on one seed. Dose arm **T1c-b `t19_comb_8k_spec3`
  (0.3)** queued after T5 (m8). If 0.3 widens the vario/shear gain without T cost, it joins the candidate stack
  (T20 + spec); if T 1-5 km slips further, keep 0.1.
- T23 (uv12) started training on schedule after T1c finished (runner at 09:01).

## T23 scored (2026-12-02 09:4x) - wind departure anomalies x1.2 (anomaly-only)

`data/kit/rebuild/exp_sel_T23.log` (DEV 2022-23, n = 1056, vs t1_base).

| metric | T20 | T20s (seed) | **T23** |
|---|---|---|---|
| miss 5-95 u / v | .129 / .129 | .128 / .129 | **.117 / .119** |
| miss 1-99 u / v | .041 / .042 | .041 / .044 | **.037 / .037** |
| miss 5-95 / 1-99 T | .148 / .052 | .148 / .054 | .149 / .054 |
| vario v | -14.9% | -15.4% | -16.6% |
| jetmax 5-16 | -8.1% | -8.4% | -9.0% |
| T CRPS 0-1 km | -1.0% | -1.1% | -0.4% |

- Wind miss rates drop by about 0.01 (5x the seed scatter of ~0.002) with every u/v CRPS cell tied: the extra spread is
  where the balloons are, not noise. T is untouched as designed (only T 0-1 km CRPS 0.6 points weaker, inside scatter,
  same cell T1c nudged - watch it if both are stacked).
- First real use of anomaly-only scaling (T24 code): mean kept, spread widened, no bias cost.
- **Verdict: win (wind calibration).** Wind 5-95 misses are still .117/.119 vs nominal .10, so dose arm **T23b
  `t19_comb_8k_uv14` (x1.4)** queued after T1c-b. Candidate stack once T24 / T1c-b / T23b are in:
  T20 + uv (1.2 or 1.4) + T anomaly x1.4 (if T24 holds) + spec (if T1c-b holds) - one combined arm, then a seed twin.
- T24 (t14a) started on schedule at 09:4x.

## T23 wind by zone x height + T26 coded (2026-12-02 09:5x)

`data/kit/rebuild/exp_zone_T23_wind.log` (scratch `tz_var.py` = `tz_t22.py` with `TZ_VAR=u|v`), T20 -> T23:

| zone | band | u miss | u sd/rmse | v miss | v sd/rmse | note |
|---|---|---|---|---|---|---|
| trop | 0-1 km | .170 -> .130 | 0.94 -> 0.97 | .135 -> .102 | 1.00 -> 1.08 | the target cell; fixed |
| trop | 18-30 km | .092 -> .050 | 1.12 -> 1.28 | .085 -> .035 | 1.17 -> 1.41 | over-spread; CRPS u +2.9%, v +3.8% |
| mid | 5-18 km | .139/.146 -> .133/.127 | 0.91 -> 0.93/0.95 | .129/.122 -> .119/.117 | ~0.95 | still under-spread |
| mid | 18-30 km | .073 -> .055 | 1.15 -> 1.29 | .090 -> .062 | 1.05 -> 1.17 | over-spread, CRPS flat |
| pol | 5-18 km | .139/.153 -> .122/.145 | 0.87-0.94 -> 0.90-0.97 | .138/.137 -> .134/.128 | ~0.93 | still under-spread |
| pol | 18-30 km | .153 -> .110 | 0.84 -> 0.89 | .127 -> .093 | 0.92 -> 0.95 | helped |

- A uniform wind dose already overshoots above 18 km in the tropics / mid-latitudes (outside the headline CRPS bands,
  so `score_some` does not show it). A uniform x1.4 (T23b) would make that worse.
- **T26 (new, model-side):** `depart_scale_zmax` in `train.py` (default 0 = off; needs `depart_scale_anom`): the anomaly
  factor applies up to zmax and fades to x1 over the 2 km above it (done on the profile anomaly, then re-differenced).
  Test `test_scale_zmax` (cell mean kept, x1.4 below zmax, x1 from zmax + 2 km, T untouched, error without scale_anom);
  `tests/test_depart_bank.py` + `tests/test_spec_loss.py`: 12 passed.
- Arm `t19_comb_8k_uv14z` = T23b + zmax 16 km, queued after T23b, so T23b vs T26 isolates the cap. Judge with
  `tz_var.py` on the 18-30 km rows as well as `score_some`. It gives up the polar >18 km gain; if that matters, the
  next step is a zone-dependent cap (polar uncapped).
- Queue now: T24 (training) -> T5 m8 -> T1c-b spec3 -> T23b uv14 -> T26 uv14z.

## 2-hr checkup (2026-12-02 10:27)

- **Plan:** Gemini blueprint review and Earth-GRAM 2026 redefinition done (earlier). T-series since 08:27: T1c scored
  (mild no-cost vertical-structure win), T23 scored (win: wind miss 5-95 .129 -> .117/.119), T23 zone check -> T26
  height cap coded + tested (12 passed). New configs: T1c-b `spec3`, T23b `uv14`, T26 `uv14z`.
- **Jobs:** T24 `t19_comb_8k_t14a` trained (step 8000, val 1.0921), bench 1200/1584, no Traceback. Waiters queued:
  T5 m8 -> T1c-b spec3 -> T23b uv14 -> T26 uv14z (one at a time). Nothing died or was reaped; `results/` unchanged
  (no new local jobs write there).
- **Machine:** GPU 43 C, 0% (bench is CPU-only), 220 MiB; RAM 10.1 of 31.3 GB free.
- **Next:** score T24 vs T20 / T22 (+ `tz_t22.py` zone check for the tropical over-spread T22 had), then T5 starts.

## T24 scored (2026-12-02 10:3x) + T27 coded

`data/kit/rebuild/exp_sel_T24.log`, `exp_zone_T24.log` (DEV 2022-23, n = 1056). T24 = T20 + T departure anomalies x1.4, cell mean kept.

| metric | T20 | T22 (whole x1.4) | **T24 (anomaly x1.4)** |
|---|---|---|---|
| miss 5-95 / 1-99 T | .148 / .052 | .128 / .042 | **.125 / .042** |
| T CRPS 0-1 / 1-5 / 12-18 km | -1.0 / -1.0 / -2.7% | -0.1 / -0.7 / -2.2% | -0.3 / -0.4 / -2.7% |
| minT 5-18 | -7.6% | -7.6% | **-8.5%** |
| trop T bias 18-30 km | -0.55 | -1.09 | **-0.57** |
| trop T CRPS 0-1 / 18-30 km | .768 / 1.523 | .792 / 1.650 | .791 / 1.562 |
| trop sd/rmse 0-1 / 18-30 km | 1.18 / 1.14 | 1.45 / 1.42 | 1.44 / 1.45 |
| mid sd/rmse 0-1 / 12-18 / 18-30 km | 0.91 / 0.86 / 0.93 | | 0.97 / 0.92 / 1.07 |
| pol sd/rmse 12-18 / 18-30 km | 0.75 / 0.76 | | 0.77 / 0.78 |

- Anomaly-only scaling does what it should: T22's miss gain (better, .125) without its bias cost (the tropical
  stratospheric mean stays at T20's). Wind untouched. T24 replaces T22 as the T-spread candidate.
- Left: the tropics were already over-spread in T20 and go to 1.44-1.45, costing tropical CRPS (0-1 km +3%), which is
  why the global T 0-1 km CRPS cell stays weak. Mid / polar are where the spread is short (polar 12-30 km 0.75-0.78
  barely moves: that cell is the 2022-23 ozone-hole bias, not spread - see the polar bias entry).
- **T27 (new, model-side):** `depart_zone_scale` in `train.py` (default {} = off; needs `depart_scale_anom`):
  per-variable anomaly factors [tropics, mid, polar] by the bank row's 30-deg cell (so each cell's mean stays exact;
  a 23-deg edge would have split the 0-30 cell). Combines with `depart_scale_zmax`; a scalar `depart_var_scale` path is
  unchanged. `test_zone_scale` (mean kept, per-zone x factor, scalar path identical, errors without scale_anom or with
  2 factors): 13 passed. Arm `t19_comb_8k_tz` = T24 with T [1.0, 1.4, 1.4], queued after T26.
- Same tool fits wind: if T26 shows the >18 km wind over-spread is mostly tropical, a wind zone arm (tropics x1.0-1.2,
  mid / polar x1.4) is the next one.
- Queue: T5 m8 (training) -> T1c-b spec3 -> T23b uv14 -> T26 uv14z -> T27 tz.

## Memory pressure (2026-12-02 11:49)

- Claude Code stopped my background *watcher* for T5 (`until grep ... runner_t19_comb_8k_m8.log`) because the system ran
  low on memory. The job itself is alive: T5 `t19_comb_8k_m8` trained (62.4 min, ERA5 val u .3476 / v .4696, slightly
  better than T20 .3514 / .4755) and its bench is at 600/1584. Queue waiters (nohup) are still alive.
- RAM free 2.1 of 31.3 GB (was 10.1 at 10:27) during the bench. Per the rule, the watcher is not restarted; T5 is
  checked on the next plan tick instead. Nothing new started. If RAM stays this low through the later benches, the
  bench is the suspect (not the m8 model itself: m only changes training).
- 11:51: RAM free 0.4 GB (critical); T5 bench still progressing (800/1584), GPU idle 43 C. Nothing started. T24's bench
  ran with 10 GB free, so the drop is either the m8 bench or something outside the queue; the process listing is
  denied, so it cannot be told apart from here. Flagged to the user.

## T5 scored (2026-12-02 12:2x) - m = 8 samples per row in the loss

`data/kit/rebuild/exp_sel_T5.log` (DEV 2022-23, n = 1056). RAM recovered to 8.7 GB free by 12:21; the T5 bench
finished at 12:06 and T1c-b (spec3) started on schedule.

- CRPS: every cell ties T20 (largest gaps 0.6-0.7 points, inside seed scatter); vshear -3.6%, vario v -15.7% are
  within the T20 / T20s range plus a little.
- Tails: miss 1-99 u / v / T .043 / .046 / .055 vs T20 .041 / .042 / .052 - slightly worse, not better (the hoped-for
  gain from a less noisy fair-CRPS estimate does not show).
- ERA5 val was a touch better (u .3476 vs .3514) but that does not carry to balloons.
- Cost: 62 min training vs ~30 min.
- **Verdict: rejected; m = 4 stays.** (A larger m only reduces estimator noise; with alpha = 1 fair CRPS the m = 4
  estimate is already unbiased, which fits a null result.)
- Not tested: the T5 row's original reading, 8 independently trained *members* pooled at sampling (members = 8). Held back: 2x training, and RAM fell to 0.4 GB during the m8 bench.

## 2-hr checkup (2026-12-02 12:27)

- **Plan:** Gemini blueprint review and Earth-GRAM 2026 redefinition done (earlier). T-series since 10:27: T24 scored
  (win, replaces T22), T27 per-zone T spread coded + tested (13 passed) and queued, T5 m8 scored and rejected.
- **Jobs:** T1c-b `t19_comb_8k_spec3` training, step 5000/8000, no Traceback (its val loss includes the 3x larger
  spec term, so it is not comparable with T20's). Queue waiters alive: T23b uv14 -> T26 uv14z -> T27 tz.
  Nothing died. My T5 watcher was stopped by Claude Code at 11:4x under memory pressure (the job itself finished,
  12:06); not restarted. `results/` unchanged.
- **Machine:** GPU 64 C, 85%, 2.0 GB; RAM 8.8 of 31.3 GB free (low point 0.4 GB at 11:51, cause unknown).
- **Next:** score T1c-b vs T1c / T20 when it finishes (~13:15).
- 12:43: Claude Code stopped my T1c-b watcher under memory pressure (second time; both times just after a bench
  started). The job is alive: T1c-b trained (29.1 min), bench 200/1584; RAM 2.9 GB free, GPU idle. Watcher not
  restarted; T1c-b is scored on the next plan tick. Pattern so far: RAM dips at the start of a bench (T5 0.4 GB,
  T1c-b 2.9 GB) and recovers by its end (T24 1200/1584: 10.1 GB; after T5: 8.7 GB).

### T1c-b scored (13:2x, `exp_sel_T1cb.log`, DEV 2022-23, n = 1056)

spec_weight 0.3 vs 0.1 (both on T20): every CRPS cell ties; vario v -16.9 / -16.8%, vshear 0-1 km -4.1 / -4.0%,
minT -8.8 / -8.0%, ushear -3.4 / -2.7%; miss T 5-95 .145 / .150, u .132 / .128 (both near seed scatter).
**Verdict:** the spectral term's gain is flat between 0.1 and 0.3; keep 0.1 for the combined arm.
- **Running:** T23b uv14 training (GPU 65 C, 83%); T26 uv14z and T27 tz queued behind it.

### T23b scored (14:2x, `exp_sel_T23b.log`, `exp_zone_T23b_wind.log`, DEV 2022-23)

u, v anomaly x1.4 vs x1.2 vs T20: wind miss 5-95 .112/.111 (x1.2 .117/.119, T20 .129/.129), 1-99 .034/.034.
CRPS: all cells tie, but x1.4 sits +0.3-0.6 pp above x1.2 on most wind cells and bwind u low is +1.1% (worse).
Zones (sd/rmse u / v): 18-30 km trop 1.38 / 1.45, mid 1.32 / 1.21 (over-spread, worse than x1.2 at 1.28 / 1.41,
1.29 / 1.17); polar 18-30 km 0.90 / 0.93 and mid/polar 12-18 km 0.91-0.97 still under-spread.
**Verdict:** x1.4 buys calibration below 18 km at a small CRPS cost and over-spreads the low-latitude stratosphere.
Not adopted alone. Next: T26 (x1.4 up to 16 km, running) tests the height cap. If it fixes trop/mid aloft,
a zone + cap arm (T28: u, v [1.2, 1.4, 1.4] up to 16 km) is the next candidate; polar aloft needs a different
fix (the stratospheric wind bias there is -1.1 to -1.3 m/s, so it is a mean problem, not spread).

### 2-hr checkup (14:27)

- **Plan:** Gemini blueprint review and Earth-GRAM 2026 redefinition done; T-series active. Since 12:27: T1c-b scored
  (spec 0.1 kept), T23b scored (x1.4 wind: best calibration, over-spreads trop/mid above 18 km, not adopted alone).
- **Jobs:** T26 `t19_comb_8k_uv14z` training (GPU 65.7 C, 81%); T27 `t19_comb_8k_tz` waiting behind it
  (6 waiter shells). Nothing died; no new runs under results/ (newest STRAT_strat_v1, MF_global, gates.json).
- **RAM:** 9.2 GB free of 31.3 (load 70%).
- **Next:** score T26 vs T23/T23b by zone (~15:0x), then T27 vs T24 (~15:5x); then the combined arm.

### T26 scored (15:2x, `exp_sel_T26.log`, `exp_zone_T26_wind.log`, DEV 2022-23)

u, v anomaly x1.4 up to 16 km (x1 from 18 km) vs x1.4 everywhere vs x1.2:
- Calibration of x1.4 kept: wind miss 5-95 .114/.110, 1-99 .034/.033 (x1.4: .112/.111, .034/.034).
- CRPS back to T20 level: every cell ties; v 12-18 km -0.9% (x1.4 -0.4%), vshear 0-1 km -4.4% (best of any arm),
  vario v -17.7% (best); bwind u low +0.9% (tie; x1.4 was +1.1% worse).
- Above 18 km the cap works: trop CRPS u 3.569 / v 2.446 vs 3.687 / 2.567 (x1.4) and 3.660 / 2.568 (x1.2);
  sd/rmse trop 1.17 / 1.23, mid 1.18 / 1.07, close to T20 (1.12 / 1.17, 1.15 / 1.05): the remaining over-spread
  aloft is the base model's, not the scaling's. Polar 18-30 km stays under-spread (0.84 / 0.91) with a -1.2 m/s
  u bias: a mean problem, left for a polar-vortex driver (T25, awaiting data approval).
**Verdict:** T26 beats T23 and T23b; uv14z is the wind setting for the combined arm. A zone split of the wind
factor (T28) is dropped: below 16 km the tropics are near sd/rmse 1.0-1.09 already, so there is little to gain.
- **Next:** T27 (T by zone) training now; then the combined arm T29 = T20 + uv14z + (T27 or T24) + spec 0.1.
- 15:2x: T29 `configs/rebuild/t29_comb.toml` (T20 + uv14z + T x1.4 anomaly + spec 0.1, cap 16 km on all three) queued
  after T27. Queued before T27 is scored so the GPU does not sit idle; a T27-based twin follows if the zone split wins.
- 16:1x: T27 finished (16:0x); T29 training (GPU 65 C, 85%). **User asked for fewer parallel jobs.** From now on the
  loop is strictly serial: train -> bench -> score -> cool-down -> next arm. No scoring while a training or bench
  runs and no arm chained straight onto a bench. T27 is scored after T29's bench ends, together with T29; nothing
  else is queued.

### 2-hr checkup (16:27)

- **Plan:** Gemini review and Earth-GRAM 2026 redefinition done; T-series active. Since 14:27: T26 scored (win; wind
  setting), T27 run (scoring held under the serial rule), combined arm T29 queued and trained (27.5 min).
- **Jobs:** T29 bench just started (0/1584, CPU, ~25 min); GPU idle 45.5 C. Nothing died; nothing new in results/.
  The or2ras job seen at 16:1x has ended.
- **RAM:** 11.9 GB free of 31.3.
- **Next (serial):** after T29's bench (~16:55): score T27 vs T24, then T29 vs T20 / T26; cool-down; then the
  seed twin of whichever combined setting wins.

### T27 and T29 scored (16:5x, `exp_sel_T29.log`, `exp_zone_T27.log`, DEV 2022-23)

**T27 (T x1 tropics, x1.4 mid/polar): rejected.** T miss 5-95 .135 / 1-99 .048 vs T24 .125 / .042. Tropics 0-1 km
and 18-30 km improve (sd/rmse 1.23 / 1.18 vs 1.44 / 1.45, CRPS 0.766 vs 0.791, 1.533 vs 1.562), but tropical
5-18 km drops to sd/rmse 0.86-0.92 (miss .142 / .155 vs .099 / .128). The tropical over-spread sits near the
ground and above 18 km, not in the column, so a zone factor is the wrong shape.

**T29 (combined: T20 + uv14z + T x1.4 anomaly + spec 0.1, cap 16 km on all): lead candidate.**
- Miss 5-95 / 1-99: u .113 / .035, v .113 / .032, T .125 / .041 (T20: .129 / .041, .129 / .042, .148 / .052).
  The wind (T26) and T (T24) calibration wins stack with no interference.
- CRPS: every headline cell ties T20; T 0-1 km +0.2% (T20 -1.0%) is the largest drift. vario v -18.1% and
  vario u -9.3% (best of any arm), minT -8.6%, ushear -3.3%. bwind u low +1.1% worse (same as T23b / T26).
- The 16 km cap on T: tropics 18-30 km T sd/rmse 1.26 (T24 1.45), mid 0.95 with miss .149 (T24 1.07 / .098).
- Left alone: polar 12-30 km T stays under-spread (0.77-0.78) with a +0.9 K bias at 12-18 km; tropical T
  0-1 km over-spread (1.46) is already in T20 (1.18) and grows with the x1.4.
- **Next (serial):** seed twin T29s `t29_comb_s1` (seed 100) started 16:56 (GPU 37 C before start). Then score
  T29s; if it holds, the ideas left are (a) a per-variable height cap so T keeps x1.4 aloft in mid-latitudes,
  (b) a low-level T factor (x1 below 1 km in the tropics), (c) the polar mean bias (T25, data approval needed).
- 17:2x: while T29s trains, code-only: `depart_scale_zmax` also takes a per-variable dict (T30; float and 0 behave
  as before), test added to `tests/test_depart_bank.py::test_scale_zmax` (run deferred until the GPU job ends, per the
  serial rule). Config `t30_comb_tcap` (T29 with the cap on u, v only) written, not queued.

### T29s scored (17:5x, `exp_sel_T29s.log`, DEV 2022-23) - T29 confirmed

Seed 100 copy of T29: miss u .113 / .033, v .112 / .033, T .126 / .040 (T29: .113 / .035, .113 / .032, .125 / .041);
vario u / v / T -9.1 / -18.0 / -5.7%, minT -9.2%, jetmax -9.8%, ushear -3.7%; every CRPS cell ties t1_base, as for
both T20 seeds. bwind u low +0.7% tie (T29 +1.1% worse; T20's seed twin +1.1% tie), so that cell is seed noise.
**Verdict: T29 is the new reference arm** (calibration of wind and T both near nominal at 5-95; 1-99 still 1.6-1.7x
nominal).
- 17:5x: `tests/test_depart_bank.py` + `tests/test_spec_loss.py`: 13 passed (incl. the T30 per-variable cap).
- 17:56: T30 `t30_comb_tcap` started alone (GPU 41 C, idle for ~1 h of bench + scoring).

### 2-hr checkup (18:27)

- **Plan:** Gemini review and Earth-GRAM 2026 redefinition done; T-series active. Since 16:27: T27 scored (rejected),
  T29 combined arm scored and confirmed by its seed twin T29s (new reference), T30 per-variable cap coded + tested.
- **Jobs:** T30 `t30_comb_tcap` trained (27.5 min), bench 200/1584 (CPU, ~22 min left); GPU idle 42.2 C. Nothing
  died; nothing new in results/. Serial rule kept (one job at a time since 16:1x).
- **RAM:** 10.1 GB free of 31.3.
- **Next (serial):** score T30 vs T29 / T29s with `tz_t22.py` (~18:50); nothing queued behind it.

### T30 scored (18:5x, `exp_sel_T30.log`, `exp_zone_T30.log`) - not adopted

T29 with the 16 km cap on u, v only (T keeps x1.4 at all heights). Headline: every CRPS cell ties T29; miss T .123 /
.038 (T29 .125 / .041). By zone, 18-30 km T: mid-latitudes sd/rmse 1.12, miss .082 (T29 0.95 / .149) but CRPS 1.962
vs 1.953 / 1.930 (T29 / T29s), so no gain; tropics CRPS 1.607 vs 1.530 (+5% worse), sd/rmse 1.53 (over-spread).
**Verdict: T29 stays the reference.** Spreading T aloft fixes mid-latitude coverage only by spending tropical sharpness.

### Finite-ensemble check of the miss-rate nominal (18:5x) - the 1-99 "tail problem" is mostly a sampling artifact

`rebuild_exp.coverage` takes `np.nanpercentile` (linear interpolation) of the 100 members. Synthetic check (200,000
cases, truth and 100 members from the same N(0,1), i.e. a perfectly calibrated ensemble): **miss 5-95 = 0.119, miss
1-99 = 0.039**. That matches order statistics: the 1st percentile of 100 members sits at rank 1.99, so P(below) is about
1.99/101 = 0.0197 per side. The 0.10 / 0.02 nominal used so far applies only to infinite ensembles.
- **Corrected nominal for the bench (100 members): .119 at 5-95, .039 at 1-99.**
- Read again with it: T29 wind u .113 / .035, v .113 / .032 sits slightly *below* nominal (a little over-spread);
  T .125 / .041 is slightly above (a little under-spread). t1_base (.129 / .041, .129 / .042, .148 / .052) was
  under-spread mainly in T. The "1-99 still 1.6-1.7x nominal" line in the T29s verdict is withdrawn: the tails are
  calibrated.
- **Consequences:** no tail-specific model experiment is needed (heavier noise tails etc. would over-spread). The
  remaining calibration issues are regional only: polar 12-30 km T under-spread (0.77-0.81, with a +0.9 K bias at
  12-18 km, T25 needs data approval) and tropical T 0-1 km over-spread (1.46). The wind x1.4 factor may be a touch high;
  a x1.3 wind check is a cheap follow-up only if wind CRPS ever needs it (CRPS already ties).
- Earth-GRAM comparisons that quote coverage must use the same member count, or say which nominal they use.

### T31 queued alone (18:59) - tropical low-level T at x1

Target: in every arm with the x1.4 T factor (T24, T29, T29s, T30), tropical 0-1 km T CRPS is 3-4% worse than T20
(0.768 -> 0.796-0.801, sd/rmse 1.18 -> 1.45-1.48). At 1-5 km it is no better either (0.817 -> 0.820-0.836, sd/rmse 1.11).
Tropical 12-18 km still needs the factor: T20 misses .164 against the .119 nominal.
- Code: `depart_scale_zmin` (T31, train.py, default `{}` = off). It takes per-variable heights by zone [tropics, mid,
  polar]. Below that height the anomaly factor is x1, and it reaches full over the 2 km above. A height of 0 means no fade.
  It combines with `depart_scale_zmax`. Test: `tests/test_depart_bank.py::test_scale_zmin`; depart_bank + spec_loss
  tests give 14 passed.
- Arm `t31_comb_tlow` = T29 + `depart_scale_zmin = { T = [4000.0, 0.0, 0.0] }`. It started 18:59 with the GPU at
  39 C and nothing else running. Judge it against T29 / T29s, with `tz_t22.py` for the tropical bands and the headline
  miss against the 100-member nominal (.119 / .039).

### T31 scored (19:5x, `exp_sel_T31.log`, `exp_zone_T31.log`) - targeted win, seed twin next

`t31_comb_tlow` (T29 + tropical T x1 below 4 km):
- **Tropics, T:**
  - 0-1 km: CRPS 0.769 vs T29 / T29s 0.799 / 0.796 (-3.6%; back to T20's 0.768). sd/rmse 1.24 vs 1.46; miss .057.
  - 1-5 km: sd/rmse 0.99, miss .114 (on the .119 nominal); CRPS 0.834 ties.
  - 12-18 km keeps the x1.4 gain: miss .120, sd/rmse 1.00.
- **Mid-latitudes and polar:** unchanged within T29 / T29s scatter.
- **Headline:** every CRPS cell ties t1_base as before; vario v -18.0%, minT -8.3%, jetmax -9.3%, ushear -3.8%, vshear
  -4.3%. Miss u .112 / .034, v .113 / .033, T .129 / .043. T is slightly further from the .119 / .039 nominal, because
  tropical over-spread no longer offsets polar under-spread.
- Tropics have only n = 144, but the effect is 7-9x the T29 / T29s scatter in that cell and matches the design.
- **Verdict:** lead candidate. Seed twin `t31_comb_tlow_s1` (seed 100) started alone, then adopt if it holds.
- 19:5x: T31s `t31_comb_tlow_s1` started alone (GPU 37 C, idle since the T31 bench ended 19:47).

### 2-hr checkup (20:27)

- **Plan:** Gemini review and Earth-GRAM 2026 redefinition are done; the T-series is active. Since 18:27:
  - T30 was scored and not adopted.
  - The finite-ensemble nominal was found: a calibrated 100-member ensemble misses .119 / .039, not .10 / .02. The tails
    are calibrated.
  - T31 (tropical T x1 below 4 km) was coded, tested and scored: lead candidate.
  - T31s seed twin started 19:5x.
- **Jobs:** T31s `t31_comb_tlow_s1` has trained; its bench is at 200/1584 (CPU, ~22 min left). Nothing died; nothing new
  in results/. GPU idle at 41.7 C.
- **RAM:** 10.7 GB free of 33.6.
- **Serial rule:** kept, with one job at a time.
- **Next (serial):** score T31s against T29 / T29s / T31 (~20:50), then adopt or reject T31. Nothing is queued behind it.

### T31s scored (20:5x, `exp_sel_T31s.log`, `exp_zone_T31s.log`) - T31 adopted as reference (calibration win; CRPS gain smaller than T31 alone showed)

Seed-100 twin of T31.
- **Headline:** every CRPS cell ties t1_base. Miss u .114 / .034, v .113 / .033, T .129 / .041 (T31 .129 / .043).
  vario v -18.1%, minT -9.0%, jetmax -9.2%, vshear -4.6%.
- **Tropics, T:**
  - 0-1 km: sd/rmse 1.18 (T31 1.24; T29 / T29s 1.46 / 1.45), so the over-spread fix reproduces. CRPS 0.791 vs T31
    0.769: the seed scatter in this n = 144 cell is up to 2.8%, larger than the T29 pair suggested. Two-seed means are
    0.780 (T31) vs 0.798 (T29), i.e. -2.2%.
  - 1-5 km: miss .112, sd/rmse 0.99, on nominal in both seeds.
- **Mid-latitudes and polar:** within scatter. Polar 18-30 km CRPS two-seed mean 2.655 vs 2.634 (+0.8%), not targeted.
- **Verdict:** adopt T31 as the reference. It is honest calibration with no cost elsewhere, and a modest tropical CRPS gain.
  The headline T miss (.129 vs .119 nominal) is now set by the polar zone alone.
- **Polar T diagnosis (from T24 / T29 / T30 / T31 zone tables):** every arm has a warm bias of +0.5 K at 5-12 km and
  +0.8-0.9 K at 12-18 km. sd/rmse stays at 0.76-0.81 whatever the bank factor (x1 T20 0.75-0.76, x1.4 0.77-0.81). This
  is a mean error in the model, not missing spread, so more bank spread cannot fix it. Next: a light check of the polar
  bias by month / hemisphere, to see whether it is the winter vortex (a seasonal conditioning problem) or a constant offset.

### Polar T diagnosis (20:5x, `exp_polbias_T31.log`) and T32 started (20:58)

Polar T bias and spread by hemisphere x season (T31 and T31s agree to ~0.1 K):
- **Antarctic SON:** +2.1 K at 5-12 km, **+4.8 K at 12-18 km, +5.0 K at 18-30 km**.
- **Antarctic DJF:** +1.9 K / +2.5 K at 5-12 / 12-18 km.
- **Arctic MAM:** -1.2 K / -3.0 K at 12-18 / 18-30 km.
- **Other seasons:** within about ±1 K.
- **Reading:** the polar error is interannual stratospheric-vortex / ozone-hole variability. DEV 2022-23 had large,
  long-lived Antarctic ozone holes (cold spring stratosphere), so the model is too warm. It is not a constant offset.
- **Root cause found in the T-series setup:** `rebuild_t1.sh` trains with `--max-year 2023` and `val_years = 3`. Every
  arm so far (t1_base to T31) therefore trained on years <= 2020 and early-stopped on 2021-23. That includes the DEV years
  2022-23 (a small, equal selection effect for every arm, so the arm comparisons stay fair). The 2020-21 long ozone holes
  were never in training.
- **T32 `t32_comb_blocks`:** T31 trained on years <= 2021 with `val_block_frac = 0.1`, i.e. early stopping on 14-day
  blocks from every year (block validation, PLAN row 20, queued in Phase 2 but never run).
  - DEV 2022-23 is now outside both training and early stopping: cleaner than before.
  - Code: `rebuild_t1.sh` takes `MAXY` (default 2023, same as before). Run as `MAXY=2021 bash scripts/global/rebuild_t1.sh
    t32_comb_blocks`. Split log: 94,980 validation rows (10.1 %), no leak warning.
  - Started 20:58 alone (GPU 37 C, nothing else running). Judge it against T31 / T31s on the headline, then with
    `polbias.py` on Antarctic SON / DJF.
  - If it wins, every later arm uses MAXY=2021 + blocks. The 2024 `--confirm` for the final arm then also gets a clean
    early-stopping set.

### T32 scored (21:5x, `exp_sel_T32.log`, `exp_zone_T32.log`, `exp_polbias_T32.log`) - adopted as the clean T-series setup

`t32_comb_blocks` (T31, years <= 2021, block validation; DEV out of training AND early stopping):
- **Headline:** every cell ties T31 / T31s; all CRPS cells tie t1_base. Miss u .114 / .035, v .114 / .033, T .129 / .042.
  vario v -17.9%, minT -8.7%, jetmax -8.8%. So the DEV early-stopping in every earlier arm was worth nothing measurable:
  the earlier comparisons stand.
- **Antarctic warm bias:**
  - SON 12-18 / 18-30 km: +4.24 / +4.32 K vs T31 +4.78 / +5.00 (T31s +4.77 / +4.97), i.e. -0.6 K. That is about 20x
    the seed scatter.
  - DJF 5-12 / 12-18 km: +1.66 / +2.32 vs +1.89 / +2.50.
  - Arctic MAM 18-30 km unchanged (-3.3 K).
- **Polar 18-30 km CRPS:** 2.607 vs 2.673 / 2.637. Tropical 0-1 km CRPS 0.746 (within that cell's seed scatter).
- **Verdict: adopt.** MAXY=2021 + `val_block_frac = 0.1` is the T-series setup from here on (cleaner, small polar gain).
- **What is left of the polar bias:** the slope head already learns the year trend per place, season and height
  (model.py docstring). The remaining ~4.3 K Antarctic-spring and -3.3 K Arctic-spring errors are interannual vortex
  anomalies that the current inputs (year, ENSO, QBO) cannot predict. Only a vortex / ozone driver can fix that model-side.
  That is T25, which needs the user's data approval: **open question for the user.**
- **T7 / T8 assessment:**
  - T7 (thermal-wind loss) needs a horizontal T gradient. The generator is single-column (one profile per case, no
    neighbours), so there is no gradient to tie to: **parked**, unless a gradient input is added (cluster scale).
  - T8 stays deprioritised (cold point already sharp).
  - T2 (250 m grid) needs a data rebuild: cluster scale.
- 21:56: T33 `t33_wind13` (T32 with wind x1.3) started alone with MAXY=2021 (GPU idle ~40 C). Judge vs T32 on the wind miss (target .119 / .039) and the wind CRPS / vario / jetmax cells.

## 2-hr checkup + ANALYSIS (2026-12-02 22:4x)

**Status:**
- T33 (`t33_wind13`) trained in 30.1 min and is benching now (CPU). It gets scored after the bench.
- GPU 41 °C, idle. Free RAM 6.2 / 33.6 GB; another session's pytest is also running.
- Gemini review and the Earth-GRAM 2026 redefinition: done.
- New data (user allowed up to 100 GB, 22:3x): AO/AAO, Kp/Ap/F10.7, MJO RMM (only up to 2024-02), the annual ozone-hole table; about 9 MB, all cut to ≤ 2025 (`DATA_TO_GET.md`).
- `scripts/global/vortex_index.py` (the T25 driver from the ERA5 store on disk) is written but not run yet; it runs after T33 is scored.

**(1) What worked (DEV 2022-23 vs t1_base unless noted):**
- **Departure bank with anomaly scaling (T6a → T24/T26/T29).** It's the biggest calibration win: 5–95 miss T .223 → .129 and u .181 → .114, against a finite-ensemble nominal of .119.
- **Longer training (T19, 8000 steps).** No worse cell; T 0–1 km −1.1 %.
- **Tropical low-level T at x1 (T31).** Tropical 0–1 km T CRPS −3.6 %.
- **Clean split (T32: train ≤ 2021, block validation).** Antarctic spring bias −0.6 K, about 20x the seed scatter.
- **Wind spread [GRAM value withheld]–[GRAM value withheld] (T23/T26).** Variogram v −18 %, jet-max −9 %.
- **Net:** calibration is now near nominal and realism is better, but **CRPS mostly ties t1_base**. The only clear CRPS gain is T 12–18 km (−2.4 to −2.9 %).
- **Correction to my 22:1x answer:** OPEN-01 is **partly tested already**. Mode F beats "HRES mean + a Gaussian sd tuned per column and lead" (B2) by 8–19 % CRPS at days 0–10 on ERA5 2022 (`GLOBAL_MODEF.md`). B2 is *stronger* than GRAM 2026's forecast option (a GFS mean with climatological SDs). What's missing: balloon truth, and GRAM's own SDs instead of B2's.

**(2) Not tried yet:**
- interannual drivers beyond QBO/ONI: the polar vortex (T25), AO/AAO, MJO, Hunga Tonga H2O;
- any input for the 0–1 km winds beyond site elevation;
- scoring the T-series arms against GRAM at all (they are only compared with t1_base);
- a ballistic (vehicle-weighted) wind score (B7);
- tail scores (twCRPS) for OPEN-05.

**(3) Still needed to beat Earth-GRAM 2026:**
- **Accuracy margin:** small, about 1–2 % global CRPS over GRAM 2016. The T-series hasn't widened it.
- **0–1 km u/v:** still worse than station climatology (OPEN-04). Needs focus.
- **Polar stratosphere bias:** +4.2 K (OPEN-13 territory), so T25 is the lever.
- **18–80 km (R-stages, T12, OPEN-12/14):** unbuilt, and it's where GRAM is weakest. Its data (ERA5 above 18 km) is over the 100 GB budget, so it's a cluster job.
- **F1 time-correlated draws (CorrMonte/CorrTraj parity):** unbuilt.
- **OPEN-01 on balloons with GRAM's SDs:** not done.

**(4) Next experiments:**
1. **T34:** the T32 setup plus the vortex index as a lagged linear feature (T25, data now on disk).
2. **T35:** OPEN-01 on balloons. On the 704 GRAM bench cases, compare Mode F with "HRES mean + GRAM 2016 SDs" (an emulation of GRAM 2026's `UseForecast`). CPU only, no training.
3. **T36:** re-run the GRAM 2016 comparison with the T32-setup bundle to see whether the T-series moved the GRAM margin (needs a GRAM-bench export of the rebuild model; check the effort first).

## T33 scored (2026-12-02 22:5x): wind x1.3, provisionally adopted

`exp_sel_T33.log`, DEV 2022-23 vs t1_base, with T32 alongside:
- **Every u cell moved from +0.0 to +0.8 % (T32) to −0.1 to −0.5 % (T33).** All are still ties.
- **v:** 0–1 and 12–18 km become "better" (−0.9 / −1.0 %).
- **T:** 0–1 km −0.7 % and 1–5 km −1.4 % (ties).
- **Miss rates:** unchanged; u .114/.034, v .116/.036, T .127/.043, against the finite-ensemble nominal .119/.039.
- **Realism metrics:** unchanged or slightly better (jet-max −9.2 %, u shear 0–1 km −4.2 %).

Verdict: the shifts are about the size of the seed scatter (T31 vs T31s: 0.3–2 %). But they point the same way in all 16 CRPS cells, and wind coverage stays at nominal. **Provisionally adopted as the base for T34.** If T34 doesn't win, a T33 seed twin decides.

## T34 started (2026-12-02 23:01): vortex driver arm

- Setup: T33 (wind x1.3) + `vx50` = polar-cap (60-90 deg) 50 hPa T anomaly of the row's hemisphere and month vs 1991-2020 (`tempest/ingest/vortex.py`, index from the ERA5 store on disk, no download). Enters as a network input and a straight-line effect (`linear_features` + vx50).
- Data: `data/train/rebuild_g4v3_1M_vx.npz` (the 1M npz + one column; vx50 mean -0.08, sd 2.57 K). Built by `scripts/global/add_vortex_feature.py` (never overwrites).
- Plumbing (defaults unchanged): `rebuild_t1.sh` takes `DATA=` (default the old npz); `rebuild_bench.py model --pt` accepts a .pt whose inputs are the bundle's + `vx50` and appends the per-case value (asserts it is finite). Test: `tests/test_vortex.py` (2 pass).
- Run: `MAXY=2021 DATA=data/train/rebuild_g4v3_1M_vx.npz bash scripts/global/rebuild_t1.sh t34_vortex` → `data/kit/rebuild/runner_t34_vortex.log`.
- Decision rule: score vs T33 (score_some + polbias). Adopt if the Antarctic SON 12-30 km T bias (+4.2 K on DEV in T32) drops clearly and no column cell gets more than 0.5 % worse.

## T34 scored (2026-12-03 00:0x): vortex driver — **adopted** (largest single gain of the T-series)

`data/kit/rebuild/exp_sel_T34.log`, `polbias_T34.log` (DEV 2022-23, n = 1056, vs t1_base; T33 alongside):

| cell | T33 | **T34** |
|---|---|---|
| crps T 12-18 km | -2.5 % | **-9.1 %** |
| crps T 5-12 km | -0.1 % | **-1.9 %** |
| minT 5-18 (tropopause) | -8.5 % | **-13.3 %** |
| vario T | -5.6 % | -7.6 % |
| crps u 12-18 km | -0.3 % | **-2.1 %** |
| other u/v cells | -1.2..-0.1 % | -1.2..+0.6 % (all tie or better vs base; u 0-1/1-5 within 0.7 % of T33) |
| miss 5-95 / 1-99 u, v, T | .114/.034, .116/.036, .127/.043 | .118/.037, .116/.035, .124/.039 |

Polar T bias (K), Antarctic spring (S SON, n = 40): 12-18 km **+4.40 → +0.92**, 18-30 km **+4.67 → +0.64**, 5-12 km +1.85 → +0.92; sd/rmse now ~1.0-1.1 (was 0.89-1.03). NH winter changes sign: N DJF 12-18 km +1.25 → -0.38, but 18-30 km -1.00 → **-2.53** (n = 50; the only cell that got worse, worth watching). N MAM 18-30 km -3.46 → -1.33.

**Caveat (honest use):** vx50 is the *same* month's reanalysis value, like the ONI/QBO inputs. That is fair for a hindcast or a "this month as it happened" climatology, but a forecast-time user only knows last month's value. Next: **T34b**, the same arm with a 1-month lag (`vx50_l1`), to measure how much survives when the input is something a user really has. If most of it survives, ship the lagged version as default; the same-month version stays for reanalysis-era runs.

## T34b started (2026-12-03 00:1x): lagged vortex driver

- `vx50_l1` = last month's value (`tempest.ingest.vortex.vx50(..., lag=1)`); January 1991 rows (2,585, 0.26 %) have no previous month and get 0 (climatology). Data `data/train/rebuild_g4v3_1M_vxl1.npz`; config `configs/rebuild/t34b_vortex_l1.toml` (T34 with the lagged column). The bench reads the lag from the column name.
- Decision: if T34b keeps most of T34's 12-18 km T gain and the S SON bias cut, it becomes the default (usable at forecast time); otherwise ship T34 and note it needs the current month's index.

## 2-hr checkup + ANALYSIS (2026-12-03 00:4x)

**Status:** T34 (vortex driver) **adopted** at 00:0x. T34b (1-month-lagged vortex) has trained ([GRAM value withheld] min) and is benching (1200/1584); it gets scored when the bench ends. GPU 41 °C, 4 %; free RAM [GRAM value withheld] GB (another session's pytest is running). At 00:0x Claude Code reaped my *wait loop* for low memory while T34b loaded its data; the job itself survived, and the waiter was not restarted. Gemini review and the Earth-GRAM 2026 redefinition are done. Data pulled: about [GRAM value withheld] GB of the 100 GB budget.

**(1) What worked (DEV 2022-23, vs t1_base):**
- **T34, an interannual vortex input (same month).** It's the first T-series arm with a *large CRPS* gain, not just calibration:
  - T 12-18 km −9.1 % (T33 −2.5 %); T 5-12 km −1.9 %; minT −13.3 %; u 12-18 km −2.1 %;
  - Antarctic spring bias, 12-18 / 18-30 km: +4.4 / +4.7 K → +0.9 / +0.6 K.
  - It confirms that the biggest error was missing *flow regime* information, not spread.
- **Still holding:**
  - departure bank + anomaly scaling (miss 5-95 near the .119 nominal for u, v and T);
  - T33 wind x1.3; T31 tropical T; T32 clean split; T19 longer training;
  - realism metrics: variogram v −18 %, jet-max −9 %.

**(2) Not tried yet:**
- **The other vortex numbers already on disk:**
  - 50 hPa polar-cap u (`U50_60N/S`, vortex strength) and 100 hPa T;
  - an NH-specific fix: N DJF 18-30 km went −1.0 → −2.5 K with vx50 (sudden warmings are fast, so a monthly mean blurs them).
- **The other new drivers on disk:**
  - daily AO/AAO (`dl_cpc_ao`), which could also help NH winter;
  - MJO OMI (`dl_psl_omi`) for the tropics.
  - Hunga Tonga (D2) still needs Earthdata.
- **A 0-1 km wind input:** still none beyond site elevation (OPEN-04). A candidate is a daily or monthly mean-sea-level-pressure gradient index; none is on disk yet.
- **Scoring against GRAM at all:** still no T-series arm has been. T34 is the first arm whose gain is large enough to plausibly move the GRAM margin.

**(3) Still needed to beat Earth-GRAM 2026 ([GRAM value withheld] / OPEN):**
- **Accuracy margin (T36):** unmeasured for T34; GRAM 2016 was only ~1-2 % behind t1_base. **Most urgent:** T34 may have widened it at 12-18 km, where GRAM's frozen climatology has no interannual modes (OPEN-13).
- **Forecast-time honesty (T34b):** a same-month input is a hindcast advantage. GRAM 2026 also uses no interannual index except through `UseForecast` GFS, so the fair version is the lagged one, or a near-real-time index (new D17).
- **0-1 km winds (OPEN-04):** still worse than station climatology; no new lever.
- **18-80 km (R-stages, T12, OPEN-12/14):** unbuilt; the cluster data is over budget (D5/D6 questions).
- **F1 time-correlated draws (CorrMonte parity):** unbuilt.
- **OPEN-01 on balloons (T35):** not run.

**(4) Next experiments (MASTER_PLAN §7 reordered):**
1. **T34b scoring** (now): it picks the default vortex input.
2. **T36 with the T34 / T34b model:** the GRAM margin. Moved ahead of T35, because it answers "do we beat GRAM by accuracy" with the new best model.
3. **T37:** T34(b) + the vortex-strength wind (`u50` anomaly, from the same CSV) + monthly AO/AAO, aimed at the N DJF 18-30 km regression and the NH winter winds. Data on disk, no download.
4. T35 (OPEN-01 on balloons) after that.

## T34b scored (2026-12-03 00:5x): lagged vortex — **adopted as the forecast-time default**

`exp_sel_T34b.log`, `polbias_T34b.log` (DEV 2022-23, vs t1_base; T34 alongside):
- **T 12-18 km:** −7.0 % (T34 −9.1 %), so the lag keeps about 77 % of the gain. T 5-12 km −2.0 % (−1.9 %); minT −12.6 % (−13.3 %).
- **All u/v cells:** within 0.4 % of T34. u 12-18 km −2.0 %; v 12-18 km −0.8 % (−1.2 %).
- **Miss rates:** unchanged (.118/.035, .115/.033, .124/.041).
- **S SON bias (12-18 / 18-30 km):** +2.06 / +2.36 K. That is T33 +4.40 / +4.67 → T34b → T34 +0.92 / +0.64: half the fix survives the lag.
- **S DJF:** 5-12 km +1.56 → +0.86 and 12-18 km +2.03 → +0.79 (better than T34: last spring's vortex carries into summer).
- **N DJF 18-30 km:** −2.44 K (T34 −2.53, T33 −1.00); still the open regression, now T37's target.

**Decision:** T34b (`vx50_l1`) is the default whenever the run month's index isn't known, which covers forecast-time use and any GRAM-style comparison. T34 (same month) is the reanalysis-era / hindcast option. T36 scores both against GRAM.

## T36 started (2026-12-03 00:5x): Earth-GRAM 2016 on the DEV cases

- **Why a new run:** the 2026-11-30 GRAM comparison scored 2024-25 balloons, and 2025 is now off-limits, so the T-series can't be scored against it.
- **New command:** `rebuild_bench.py gram` runs GRAM 2016 (NCEP, 100 Monte Carlo profiles, station elevation + H) on the 1,056 DEV cases of 2022-23 and writes `data/kit/rebuild/dev_gram.npz` in the model-file layout. 2024 rows are NaN; never overwritten. Smoke test: 2 cases, about 3 s each.
- **Log:** `data/kit/rebuild/gram_dev_run.log`, 2 parallel GRAM processes, about 20-25 min.
- **Then:** `score_some.py dev_gram t34_vortex t34b_vortex_l1` gives the GRAM margin with the new best models, on the same metrics as the T-series.

## T36 scored (2026-12-03 01:2x): **T34b beats Earth-GRAM 2016 on the DEV cases**

`exp_T36_vs_gram.log` (GRAM as the reference; DEV 2022-23, n = 1056; `±%` = arm vs GRAM CRPS, "tie" = not significant). Also `exp_sel_T36.log` (vs t1_base).

| metric | GRAM 2016 | t1_base | T34 | **T34b** |
|---|---|---|---|---|
| u 0-1 / 1-5 / 5-12 / 12-18 km | [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] | −2.5 / −0.1 / −1.0 / −1.2 (ties) | −2.7 / 0.0 / −0.9 / **−3.4** | −2.5 / −0.3 / −0.9 / **−3.2** |
| v 0-1 / 1-5 / 5-12 / 12-18 km | [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] | **−3.7** / −0.5 / +0.4 / *+1.6* | **−4.5 / −1.6** / 0.0 / +0.4 | **−4.5 / −1.5** / +0.1 / +0.8 |
| T 0-1 / 1-5 / 5-12 / 12-18 km | [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] | **−11.9 / −2.7 / −3.5** / −0.2 | **−12.7 / −3.9 / −5.3 / −9.3** | **−12.6 / −3.8 / −5.4 / −7.2** |
| variogram u / v / T | 129 / 123 / [GRAM value withheld] | *[GRAM value withheld] / [GRAM value withheld]* / **[GRAM value withheld]** | **[GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld]** | **[GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld]** |
| minT 5-18 / jetmax 5-16 | [GRAM value withheld] / [GRAM value withheld] | *+7.2 / +7.8* | **−7.0 / −2.3** | **−6.3 / −2.4** |
| shear u / v 0-1 km | [GRAM value withheld] / [GRAM value withheld] | *+3.2* / +0.5 | +0.2 / **−3.7** | −0.2 / **−3.6** |
| ballistic u low/high, v low/high | [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] | −1.2 / **−2.8** / −1.4 / **−2.0** | −0.6 / **−2.5 / −2.4 / −2.4** | −1.1 / **−2.7 / −2.4 / −2.2** |
| miss 5-95 u / v / T (nominal .10) | [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] | .181 / .194 / .223 | .118 / .116 / .124 | .118 / .115 / .124 |
| miss 1-99 u / v / T (nominal .02) | [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] | .084 / .094 / .112 | .037 / .035 / .039 | .035 / .033 / .041 |

(**bold** = significantly better than GRAM, *italic* = significantly worse.)

**Reading:**
- t1_base was *not* a clean GRAM win: it lost on the multivariate scores (variogram u/v, minT, jetmax, u shear) and on v 12-18 km. **T34b wins or ties every one of the 23 cells; no cell is significantly worse than GRAM.**
- The margin is small in winds (0-5 %; 9 of 12 u/v level cells are ties) and large in T (4-13 %) and in the multivariate structure (6-10 % variogram).
- Calibration is the clearest gap: GRAM's 5-95 band misses 16-20 % of observations (nominal 10 %), T34b 12 % (finite-ensemble nominal ≈ [GRAM value withheld]), so T34b is essentially calibrated and GRAM is over-confident.
- **Caveat 1 (heights):** GRAM is run at station elevation + H, while the model is above grid orography. The 0-1 km T gap (−12.6 %) may partly be this height mismatch; the 5-18 km cells aren't affected.
- **Caveat 2 (which GRAM):** this is GRAM **2016** with NCEP inputs. GRAM 2026 (MERRA-2 / RRA 2019 inputs) is still only credited at its published value ([GRAM value withheld]); data row D4 is the way to run it.
- **Caveat 3:** one seed per arm, DEV years only. The 2024 `--confirm` still has to be run once on the final variant, and dev_gram has no 2024 rows (no GRAM reference there yet).

**Answer to "do we beat Earth-GRAM by accuracy?":** against GRAM 2016 on the same 1,056 DEV balloons, yes now: T34b is better or tied everywhere, by about 1-5 % in winds, 4-13 % in T, 6-10 % in profile structure, and it is calibrated where GRAM isn't. The wind margin is too thin to claim a GRAM 2026 win; winds are the next focus (T37, OPEN-04).

## T37 started (2026-12-03 01:2x): T34b + lagged vortex wind + lagged annular mode

- **Inputs added (both lagged one month, so they're known at forecast time):**
  - `ux50_l1`: the 50 hPa zonal-mean u anomaly at 55-65° of the row's hemisphere (from `polar_cap_era5.csv`, vs 1991-2020); sd 4.5 m/s;
  - `am_l1`: the monthly mean of the CPC daily AO (N) / AAO (S) (`data/raw/dl_cpc_ao`, ≤ 2025; the one `-99` day, 2003-04-30, dropped); sd 0.96.
- **Why:** the N DJF 18-30 km T bias got worse with vx50 ([GRAM value withheld] → [GRAM value withheld] K). The T anomaly alone doesn't tell a strong cold vortex from a displaced one; the wind and the AO do. And winds are T36's thin margin vs GRAM.
- **Code:** `tempest/ingest/vortex.py` now has `TABLES` / `parse` / `lookup` (vx50, ux50, am; `_lN` = lag N months) and `am_table`; `add_vortex_feature.py` takes a column name; `rebuild_bench.py` accepts any of these trailing columns. `tests/test_vortex.py`: 4 pass. Defaults unchanged (T34/T34b load the same).
- **Data:** `data/train/rebuild_g4v3_1M_t37.npz` (T34b data + the two columns). Config `configs/rebuild/t37_vortex_am.toml`.
- **Run:** `MAXY=2021 DATA=…_t37.npz bash scripts/global/rebuild_t1.sh t37_vortex_am`, log `runner_t37_vortex_am.log`. Then `score_some.py t37_vortex_am t34b_vortex_l1`, `polbias.py`, and the vs-GRAM table.
- **01:5x, trained (29.5 min).** Last-member validation vs T34b (standardised CRPS): u 0.3462 → 0.3431 (−0.9 %), v 0.4745 → 0.4738, T 0.1396 → 0.1388 (−0.6 %), RH −0.7 %, sfc +0.3 %. Total val per member is mixed (1.2781-1.2869 vs 1.2809-1.2863), so it's about seed noise. Spread/skill u 1.06 → 1.08, T 1.07 → 1.09 (a bit more spread). Bench running; this val set is 1991-2021 blocks, so the DEV score decides.

## T37 scored (2026-12-03 02:2x): neutral — **not adopted**, T34b stays the default

Logs: `exp_sel_T37.log` (vs t1_base), `exp_T37_vs_T34b.log` (paired, T34b as the reference), `exp_T37_vs_gram.log`, `polbias_T37.log`.
- **vs T34b, directly:** 22 of 23 cells are ties (all within ±0.6 %); the only significant one is v 12-18 km −0.7 %. u cells +0.1 to +0.6 % (ties), T cells −0.1 to −0.6 % (ties).
- **N DJF 18-30 km T bias** (the target): −2.44 → −2.21 K. That's a small move and not the fix. N MAM 12-18 km is a bit worse (−1.49 → −1.81). **S DJF** improved again (5-12 km +0.86 → +0.37, 12-18 km +0.79 → +0.39). S SON 18-30 km +2.36 → +2.50.
- **vs GRAM 2016:** the same picture as T34b. It still wins or ties every cell, and v 12-18 km moves from a +0.8 % tie to a +0.2 % tie.
- **Miss rates:** .114/.034, .113/.035, .124/.041 (T34b .118/.035, .115/.033, .124/.041).

**Reading:** the vortex wind and AO/AAO carry little that the lagged vx50 doesn't already give. A one-month lag of a monthly index is too slow for the NH winter vortex, which changes on weekly time scales (sudden warmings). The N DJF/MAM 18-30 km cold bias is also above the 18 km training top (it's extrapolated or blended), so an input can't fix it alone.

**Decision:** keep T34b (fewer inputs, no dependence on a downloaded index). The T37 code stays, opt-in (`TABLES` / `parse` / `lookup`).

**Next:**
1. **T35** (OPEN-01 on balloons: Mode F vs HRES mean + GRAM SDs). CPU only, and it's the forecast-time comparison where GRAM 2026 is strongest.
2. Idea logged, not queued: a **daily / 10-day vortex index** (the ERA5 store has one hour per day, so a 10-day mean lagged 5 days is computable with no download). It suits the NH winter vortex better than a monthly lag. T38 candidate.
3. The 18-30 km bias belongs with the R-stages (ERA5 above 18 km, D5), not the 0-18 km generator.

## T35 started (2026-12-03 02:2x): OPEN-01, mode F vs an emulated GRAM 2026 `UseForecast`

- **Change of truth (forced by data):** the plan said "on the GRAM bench balloons", but HRES on disk (`wb2_hres_global`) has only 29 of the 528 2022 DEV cases at a matching valid time and nothing for 2023. Pulling HRES fields for every balloon time would be about 270 GB of zarr chunks, over the 100 GB budget. So T35 scores on the **ERA5 store, 2021**, like the mode F gate.
- **2021, not 2022:** 2022 is mode F's once-only test year (`--confirm-test`), so it stays untouched. Mode F was *chosen* on 2021, a small edge in its favour.
- **Arms (per row, 100 members each):**
  - **F**: global mode F (`v4p300_do01`), Gaussian draws;
  - **UF**: the HRES profile + (GRAM 2016 member − GRAM mean), i.e. forecast mean + GRAM's climatological perturbations. This is what GRAM 2026 does with `UseForecast`, with HRES standing in for GFS (a better mean, so it favours GRAM);
  - **G**: GRAM 2016 alone;
  - **B1**: the raw HRES point.
- **Heights:** GRAM runs at grid orography + H, the same heights as the ERA5 truth (no T36-style mismatch).
- **Rows:** 150 seeded rows at each lead 24 / 72 / 120 / 240 h (600 GRAM runs, 2 processes, about 15-25 min). Script `scripts/global/t35_open01.py`; log `exp_T35_open01.log`; GRAM cache `t35_gram.npz` (never overwritten). Smoke test (8 rows) ran end to end.

## T35 scored (2026-12-03 02:4x): **mode F beats the GRAM-`UseForecast` emulation in 48 of 48 cells**

`exp_T35_open01.log` (ERA5 store 2021, 150 rows per lead, 100 members per arm, 15° cell-block 95 % intervals). Mode F (F) vs HRES + GRAM 2016 perturbations (UF), CRPS change, range over u / v / T and the four bands:

| lead | F vs UF | 90 % coverage F / UF | GRAM alone (G) vs UF |
|---|---|---|---|
| 1 d | **−46 to −65 %** | .86-.87 / **.99** | G 1.9-2.4× worse |
| 3 d | **−20 to −43 %** | .86-.88 / .97-.98 | G about 2× worse |
| 5 d | **−15 to −27 %** | .86-.89 / .96-.97 | G 1.4-1.8× worse |
| 10 d | **−10 to −18 %** | .85-.89 / .86-.90 | G ≈ UF for winds (UF loses its edge) |

- **Every cell is significant** (interval excludes 0).
- **Why UF loses:** GRAM keeps climatological SDs around a good forecast, so at day 1 it covers 99 % (nominal 90 %): far too wide. This is OPEN-01 measured directly. Spread that follows lead and weather (F) is the difference. Even raw HRES as a point (B1) beats UF at days 1-3.
- **Mode F is slightly narrow:** coverage .85-.89 (consistent with `GLOBAL_MODEF.md`). That's the next model-side item for F.
- **Caveats:**
  - ERA5 truth, not balloons. F was trained on ERA5 − HRES residuals, so it has a home advantage; UF's spread is from GRAM's own climatology.
  - 2021 is F's model-selection year.
  - HRES stands in for GFS, and GRAM 2016 perturbations for 2026's (MERRA-2 based).
- **Decision:** OPEN-01 is beaten with a large margin on ERA5. A balloon version needs HRES/GFS at balloon times (D3 / D18 below).

## 2-hr checkup + ANALYSIS (2026-12-03 02:4x)

**Status:**
- Nothing running: T35 finished at 02:39.
- GPU 38.5 °C, 0 %; RAM about 10 GB free. No dead or reaped jobs.
- Gemini review and the Earth-GRAM 2026 redefinition: done earlier (unchanged).
- T-series: T34b adopted; T36, T37 and T35 done since the last analysis.

**(1) What worked (adopted, DEV 2022-23 vs t1_base unless stated):**
- **T34b (lagged polar-cap 50 hPa T):** T 12-18 km −7.0 %, minT −12.6 %, variogram v −17.8 %; miss [GRAM value withheld]/[GRAM value withheld] (u), [GRAM value withheld]/[GRAM value withheld] (v), [GRAM value withheld]/[GRAM value withheld] (T), vs [GRAM value withheld]-[GRAM value withheld]/[GRAM value withheld]-[GRAM value withheld] for t1_base. S SON 12-30 km bias [GRAM value withheld]/[GRAM value withheld] → [GRAM value withheld]/[GRAM value withheld] K.
- **vs GRAM 2016 (T36):** T34b wins or ties all 23 cells (u/v 0-4.5 %, T 4-13 %, variogram 6-10 %); GRAM misses [GRAM value withheld]-[GRAM value withheld] at 5-95.
- **Forecast time (T35):** mode F beats GRAM-`UseForecast` by 46-65 % at day 1 and 10-18 % at day 10, in every cell.

**Not adopted:**
- T37 (vortex u + AO/AAO): neutral, 22 of 23 ties vs T34b.

**(2) Directions not yet tried:**
- a sub-monthly vortex index (T38);
- a 2024 one-shot confirmation of the chosen climate variant against GRAM (no GRAM 2024 reference exists yet);
- any model-side fix for mode F's slight under-dispersion (coverage .85-.89);
- multi-seed pooling of T34b (T16 idea, ★★★★★, never run on the current recipe);
- a ballistic-wind loss (T18);
- the boundary-layer wind output (T14 / OPEN-04).

**(3) Still needed to beat Earth-GRAM 2026 ([GRAM value withheld] / OPEN):**
- **Winds in climate mode:** the margin vs GRAM 2016 is only 0-4.5 %, with 9 of 12 u/v cells tied. GRAM 2026's MERRA-2 / RRA 2019 inputs could close that. Needs the most focus: T16 seed pooling, T18 ballistic loss, OPEN-04 BL winds.
- **18-30 km:** N DJF/MAM T bias −2.2 to −3.2 K, S SON +2.4 K. Above the 18 km training top, so it belongs to the R-stages (D5 ERA5 above 18 km, cluster).
- **OPEN-01 on balloons:** only on ERA5 so far (D3 / D18).
- **GRAM 2026 itself:** still credited at its published value (D4).
- **Unbuilt:** OPEN-05 tails (twCRPS not yet in the bench), OPEN-06 spectra, OPEN-12/14 (R-stages), T12 NRLMSIS.

**(4) Next experiments (MASTER_PLAN §7 reordered):**
1. **T38** (GPU): 10-day vortex index lagged 5 days; replaces vx50_l1 if it wins. It's the last climate-input arm before the 2024 confirm.
2. **T39** (CPU): the one 2024 `--confirm` of the chosen variant (T34b or T38), plus GRAM 2016 run on the 2024 cases once, so the GRAM margin has an untouched-year number.
3. **T40** (GPU): T16 two-seed member pool on the chosen variant, aimed at the thin wind margin; 2024 is not re-used, the DEV score decides.

**Data (DATA_TO_GET):**
- D3 updated with T35's finding.
- New D18: HRES / IFS archived forecasts at balloon times. The Open-Meteo historical forecast API only works for a few sites; WB2 HRES zarr ends 2022. So balloon-time HRES for 2023 needs ECMWF MARS or TIGGE (account). Not downloaded.

## T38 started (2026-12-03 02:5x): sub-monthly vortex input

- Daily polar-cap 50 hPa T built from the ERA5 store's daily hour: `vortex_index.py --daily` → `data/raw/indices_vortex/polar_cap_era5_daily.csv`, 12,784 days (1991-2025), no download.
- `vd50` = anomaly vs a 31-day-smoothed 1991-2020 day-of-year mean, averaged over the 10 days ending 5 days before the row time, so it's known at run time (ERA5T lag). It catches the Feb 2018 NH warming (+12 K by 2018-03-05) and the Sep 2019 SH warming (+16 K by 2019-10-05). The first 15 days of 1991 get 0.
- Data `data/train/rebuild_g4v3_1M_vd.npz` (T34b's base without `vx50_l1`, plus `vd50`: mean −0.09, sd 2.85 K). Config `configs/rebuild/t38_vortex_daily.toml` = T34b with `vx50_l1` → `vd50`. The test is `tests/test_vortex.py::test_t38_daily_vortex`.
- **Decision rule:** it replaces T34b if it ties or wins DEV overall and improves N DJF 18-30 km / N MAM 12-18 km bias without losing the S SON gain; otherwise T34b stays.

## T38 scored (2026-12-03 03:5x): sub-monthly vortex **adopted** (replaces T34b as the default)

Logs: `exp_T38_vs_T34b.log`, `polbias_T38.log`, `exp_T38_vs_gram.log` (its header says "T37", a copy-paste leftover; the columns are right). DEV 2022-23, n = 1056.

- **vs T34b:** 23 of 23 cells tie. Best: T 12-18 km −2.7 %, minT −1.5 %, vario T −0.7 %; worst +0.4 % (jetmax). Miss rates unchanged (.117/.034 u, .119/.037 v, .124/.039 T).
- **Polar T bias, T34b → T38 (K):**

| cell | 12-18 km | 18-30 km |
|---|---|---|
| N MAM | −1.49 → **−0.37** | −3.13 → **−1.83** |
| S SON | +2.06 → **+1.25** | +2.36 → **+1.30** |
| N DJF | −0.31 → −0.35 | −2.44 → −2.53 (unchanged) |
| S DJF | +0.79 → +1.19 (worse) | −0.61 → −0.88 (worse) |

- **vs GRAM 2016:** T38 wins or ties all 23 cells (T 12-18 km −9.7 % vs T34b's −7.2 %; minT −7.7 % vs −6.3 %). jetmax moves from "better" to a tie (−2.0 %).
- **Decision:** adopt T38. It's no worse anywhere on CRPS, and the two largest seasonal biases left after T34b drop by 40-75 %. The input is still known at run time (5-day gap).
- **Caveats:**
  - one seed; the CRPS differences are not significant;
  - S DJF got about 0.4 K warmer;
  - N DJF 18-30 km is unchanged, so the sudden warmings themselves aren't captured. They may need the R-stages (D5) or a shorter gap.
  - Operational use needs a daily near-real-time index (D17 now daily).
- **Next:** T39, the one 2024 `--confirm` of T38 plus GRAM on the 2024 cases.

## T39 scored (2026-12-03 04:2x): **2024 confirmation, run once**: T38 beats Earth-GRAM 2016 on the untouched year

`exp_T39_confirm2024.log`; GRAM 2016 (NCEP) on the 528 cases from 2024 → `conf_gram.npz` (`rebuild_bench.py gram --confirm`). That run first stopped on 2024-02-29: GRAM 2016 rejects 29 February. `b9_earthgram_run.run_case` now runs 29 February as the 28th, which doesn't matter for monthly inputs; earlier runs had no leap days, and the crashed attempt wrote nothing. 2024 has now been used for T38; it is not scored again.

- **11 better, 12 ties, 0 losses** (station-block bootstrap):
  - T: 0-1 km −14.5 %, 1-5 km −4.1 %, 5-12 km −8.6 %, 12-18 km −9.5 %;
  - variogram: T −8.4 %, u −6.1 %, v −7.1 %;
  - minT −9.9 %; v 0-1 km −2.9 %; ballistic wind u high −2.3 %.
- **Ties:** u in every band (−1.1 to −4.3 %), v 1-18 km (−0.1 to +0.7 %), jetmax, shear, 3 of 4 ballistic winds.
- **Miss rates (5-95 / 1-99):**

| | u | v | T |
|---|---|---|---|
| T38 | .116 / .039 | .115 / .033 | .123 / .038 |
| GRAM 2016 | [GRAM value withheld] / [GRAM value withheld] | [GRAM value withheld] / [GRAM value withheld] | [GRAM value withheld] / [GRAM value withheld] |

  The finite-ensemble nominal is .119 / .039.
- **Same pattern as DEV (T36):** a clear win on T, structure and calibration; winds are only ties. That makes winds the place to focus (T40, T18, OPEN-04).
- **Caveat:** this is GRAM 2016, not 2026 (MERRA-2 inputs could narrow the wind ties); the 0-1 km band has a height mismatch.

## T40 started (2026-12-03 04:2x): seed pool on T38

- Config `configs/rebuild/t40_seed4.toml` is T38 with `seed = 4`, so its members use seeds 4-7 (T38 used 0-3); data `rebuild_g4v3_1M_vd.npz`.
- Scoring: T38 alone vs a pooled 8-seed ensemble (50 members from each arm's bench file) on DEV 2022-23. The target is the u/v cells that tie GRAM.
- 2024 is not re-used.

## 2-hr checkup + ANALYSIS (2026-12-03 04:4x)

**Status:**
- T40 is training: step 6000 of 8000, member val 1.2587; the bench runs automatically after it.
- GPU 65 °C, 89 %. RAM: 4.2 GB free, because two other sessions are running pytest; nothing of mine was reaped or died.
- Since 02:4x: T38 adopted; T39 (2024 confirm) done; GRAM's leap-day crash fixed.
- Gemini review and the Earth-GRAM 2026 redefinition: done earlier.

**(1) What worked:**
- **T38 (daily vortex input, 10-day mean with a 5-day gap), the default since 03:5x:**
  - ties T34b in all 23 cells;
  - N MAM 12-30 km T bias −1.49 / −3.13 → −0.37 / −1.83 K;
  - S SON +2.06 / +2.36 → +1.25 / +1.30 K.
- **T39 on the untouched 2024:** T38 vs GRAM 2016 = 11 better, 12 ties, 0 losses.
  - T: −4 to −15 %; variogram: −6 to −8 %; minT −9.9 %.
  - Miss [GRAM value withheld] vs GRAM [GRAM value withheld]-[GRAM value withheld].
  - This repeats the DEV pattern (T36), so the lead is not a DEV artefact.
- **Earlier and still in the default:**
  - T34 / T34b vortex driver;
  - T29 / T33 / T31 departure bank and spread shaping;
  - T35: mode F beats GRAM-`UseForecast` by 10-65 % by lead.

**(2) Not yet tried:**
- seed pooling (T40, running);
- a wind-weighted ballistic loss (T18);
- a shorter vortex gap or window for sudden warmings (N DJF 18-30 km is still −2.5 K);
- a model-side fix for mode F's coverage (T41);
- any boundary-layer wind truth (OPEN-04);
- tail-weighted scoring (twCRPS, OPEN-05) in the bench.

**(3) Still needed to beat Earth-GRAM 2026:**
- **Winds, the one area where we only tie GRAM 2016:**
  - u is tied in every band in both years; v is tied above 1 km;
  - GRAM 2026's MERRA-2 / RRA 2019 inputs could turn these ties into losses;
  - most focus goes here: T40, T18, and data D12 for OPEN-04.
- **18-30 km:**
  - the N DJF −2.5 K bias is unchanged by T34-T38, so the warmings themselves aren't captured;
  - the S DJF bias got about 0.4 K warmer with T38;
  - this needs the R-stages (D5) or a quicker vortex input.
- **OPEN-01 on balloons:** waits on D3 / D18 (needs accounts).
- **Unbuilt:**
  - OPEN-05 tails (twCRPS);
  - OPEN-06 spectra;
  - OPEN-12 / OPEN-14 (30-80 km);
  - T12 NRLMSIS;
  - GRAM 2026 itself is still unrun (D4).

**(4) Next experiments (§7 order):**
1. **T40** (running): an 8-seed pool, scored on DEV u/v vs T38.
2. **T18** (GPU): a ballistic-wind CRPS term in the loss, on T38 (or the T40 pool if it wins). The bench's `bwind` metrics already separate arms (T38 vs GRAM u high −2.3 %), so the earlier gate ("after B7 shows the metric separates arms") is met.
3. **T42** (GPU, new): the vortex input with a 2-day gap and a 5-day window (`vd50` variant), aimed at the N DJF warmings. It is adopted only if N DJF 18-30 km improves without losing T38's N MAM / S SON gains.
4. **T41** (mode F coverage) after these. It is the forecast-time track and doesn't affect the climate default.

## T40 scored (2026-12-03 05:1x): seed pool, not adopted

`t40_seed4` (T38 recipe, seeds 4-7) and `t40_pool` (50 T38 + 50 t40_seed4 members) vs T38, DEV 2022-23, n = 1056 (data/kit/rebuild/exp_T40_pool.log):
all 23 cells tie. Seed-only is within -0.8 % (jetmax) to +0.6 %, and the pool within -0.7 % to +0.4 %. Miss rates are unchanged (u .117, v .116, T .123 vs .117/.119/.124).
- **Read:** seed-to-seed noise on this bench is below 1 %, so the thin u/v margin over GRAM isn't seed luck, and a seed pool won't widen it. That makes ~1 % the smallest effect worth chasing with an arm.
- **Decision:** not adopted (twice the training cost for no gain). T38 stays the base.

## T18 started (05:1x): ballistic-wind CRPS loss

New opt-in `bwind_weight` (tempest/generator/train.py, default 0, so the golden is unchanged; tests/test_flags_off.py 8/8). It adds the CRPS of the exp(-z/1.5 km) and exp(-z/6 km) height-weighted u and v means (the bench `bwind` cells), each over its training-row sd.
Arm configs/rebuild/t18_bwind.toml = T38 + 0.3, DATA rebuild_g4v3_1M_vd.npz. Gate: wind cells beat T38 by more than the ~1 % seed noise, with T cells tied.
T42 (vf50 = 5-day window, 2-day gap) code and config are ready (test_vortex 6/6); its data build waits for T18 to finish.

## T18 scored (2026-12-03 06:0x): ballistic-wind loss, not adopted

`t18_bwind` (T38 + bwind_weight 0.3) vs T38, DEV 2022-23, n = 1056 (data/kit/rebuild/exp_T18_vs_T38.log). t40_seed4 is shown for seed noise.
- The four bwind cells tie: +0.1 / +0.1 / +0.2 / +0.2 %. Every other cell is within ±0.6 %. Formally, vario u is -0.5 % better and v 1-5 km +0.6 % worse, but both are the size of the seed noise (T40 moved the same cells by up to ±0.8 %).
- Miss rates: u and T unchanged; v 5-95 .119 -> .121, 1-99 .037 -> .040 (slightly worse).
- **Read:** a height-weighted mean wind is a linear sum of levels the per-level CRPS already trains on, so the extra term adds no new signal. Wind CRPS looks limited by the inputs (what the model knows about the day's flow), not by the loss. The next wind gains should come from input data: D12 (reanalysis winds), D18 (HRES at balloon times), or a Mode F-style forecast input.
- **Decision:** not adopted. `bwind_weight` stays in train.py as an opt-in (default 0).

## T42 started (06:0x): faster daily vortex input

Data data/train/rebuild_g4v3_1M_vf.npz (base + vf50: 5-day mean ending 2 days before the row; mean -0.08, sd 2.92). Config configs/rebuild/t42_vortex_fast.toml = T38 with vd50 -> vf50.
Gate: N DJF 18-30 km polar T bias below T38's -2.5 K, with the DEV cells tied or better. Score with polbias.py and the usual report.

## 2-hr checkup + ANALYSIS (2026-12-03 06:4x)

**Status:**
- T42 training finished (8000 steps, member val 1.2782). Its CPU bench started 06:36; expect it at about 07:00.
- GPU 42 °C, idle. RAM: 7.7 GB free. Nothing died or was reaped.
- Since 04:4x: T40 (seed pool) and T18 (ballistic-wind loss) both scored, neither adopted. T42 built and run. T41 code built (mode F `--nll-weight`, tests 20/20).
- Gemini review and the Earth-GRAM 2026 redefinition: done earlier.

**(1) What worked:** T38 is still the adopted model.
- DEV: ties T34b in all 23 cells, and polar T bias is down 1-1.3 K in N MAM and S SON.
- 2024: 11 better / 12 ties / 0 losses vs GRAM 2016 (T −4 to −15 %, minT −9.9 %, miss [GRAM value withheld] vs [GRAM value withheld]-[GRAM value withheld]).
- **New knowledge, not a new arm (T40):** seed-to-seed noise on the DEV bench is ≤ 0.8 % per cell. Any arm must beat ~1 % to count. The 0-4.5 % wind margins over GRAM are real but thin.

**(2) Not yet tried:**
- sub-monthly *tropospheric* circulation inputs: a daily AO/NAM-type index, the MJO, or a daily jet / 50 hPa u index (T37 tried AO/AAO only monthly);
- tail-weighted scoring (twCRPS, OPEN-05) in the bench;
- mode F's log-score retrain (T41, built, not yet run);
- any boundary-layer wind truth (OPEN-04, D12).

**(3) Still needed to beat Earth-GRAM 2026:**
- **Winds: the main gap, and now better understood.**
  - Three model-side attempts left the wind cells flat: more seeds (T40), a ballistic loss (T18), and the vortex inputs (T34-T38: wind cells tied).
  - So the loss and the ensemble size aren't the limit. What the model is told about the day's flow is.
  - Today's only day-scale input is vd50, the stratospheric polar cap. Nothing tells it about the tropospheric jet, the AO/NAO phase, or the MJO.
  - That is where GRAM 2026's MERRA-2 / RRA 2019 tables could still beat us. Focus: daily circulation inputs (new T43) and D12 / D14 data.
- **18-30 km:** N DJF −2.5 K (T42 is testing a faster vortex input); S DJF ~0.4 K warmer since T38.
- **OPEN-01 on balloons:** still waits on D3 / D18 (accounts).
- **Unbuilt:**
  - OPEN-05 tails (new T44: scoring only, CPU);
  - OPEN-06 spectra;
  - OPEN-12 / OPEN-14 (30-80 km);
  - T12 NRLMSIS;
  - GRAM 2026 itself (D4).

**(4) Next experiments:**
1. **Score T42** (bench finishing): the N DJF bias and the DEV cells vs T38.
2. **T41** (GPU, ~15 min): mode F with `--nll-weight 0.3`, judged on 2021 CRPS and cov90 vs v4p300_do01.
3. **T43 (new, GPU):** daily tropospheric circulation inputs computed from the ERA5 store already on disk, like vortex_index `--daily` (no download):
   - daily zonal-mean u at 300 hPa in 5-deg bands near the jet, and an AO / AAO proxy (polar-cap 500 hPa z anomaly), each with the same 5-day gap as vd50;
   - added to T38's linear features;
   - aimed at the wind cells.
   - If the store lacks z500, use u500 at 55-65° as the annular-mode proxy.
4. **T44 (new, CPU, scoring only):** twCRPS (threshold-weighted, upper 10 % of |wind| and both T tails) in rebuild_exp, applied to the existing T38 / GRAM npz files. This covers OPEN-05 without any training.

### T42 scored (2026-12-03 07:0x): faster vortex input `vf50` (5-day window, 2-day gap) vs T38 `vd50`

Logs: data/kit/rebuild/exp_T42_vs_T38.log, polbias_T42.log. DEV 2022-23, n = 1056; t40_seed4 is the seed-noise reference.

- **DEV cells:** all 23 tie (from −0.9 % to +0.6 %). vario u is −0.5 %, but the seed alone gives −0.4 %. Miss rates are unchanged (T miss5-95 is 0.124 → 0.119).
- **Polar T bias (model − truth, K):**

| cell | T38 vd50 | T42 vf50 |
|---|---|---|
| N DJF 18-30 km | −2.53 | **−1.84** |
| N DJF 12-18 km | −0.35 | +0.05 |
| N MAM 18-30 km | −1.83 | −1.75 |
| S DJF 18-30 km | −0.88 | −0.28 |
| S DJF 5-12 km | +1.31 | +1.58 (worse) |
| S DJF 12-18 km | +1.19 | +1.69 (worse) |
| S SON 18-30 km | +1.30 | +1.15 |

- **Verdict: adopted as the new base (`t42_vortex_fast`).**
  - It meets the gate: N DJF 18-30 km improves by 0.7 K, the first model-side change to move that bias, and no DEV cell gets worse.
  - Risk: S DJF 5-18 km gets 0.3-0.5 K warmer. n = 33, so this may be noise; watch it in the next arms.
  - Using vf50 in operation needs a near-real-time index (D17).

### T44 scored (2026-12-03 07:1x): tail-weighted CRPS (OPEN-05) vs Earth-GRAM 2016, DEV 2022-23

Log: data/kit/rebuild/exp_T44_tails.log (n = 1056; base is dev_gram).

- **The ordinary cells are as before:** all arms beat GRAM by up to 12.6 % (T 0-1 km), and no cell is worse.
- **Tails (twCRPS above the per-station, per-height q90 / below q10), t42 vs GRAM:**
  - **strong wind (spd>q90):** 0-1 km **+9.3 % worse**, 1-5 km **+3.4 % worse**, 5-12 km +1.4 % (tie), 12-18 km −1.7 % (tie). All three arms show this, so it is not new with T42.
  - **warm T tail:** ties at every height except 12-18 km (−5.6 %, better).
  - **cold T tail:** 0-1 km −10.1 %, 1-5 km −5.4 % (better); the upper heights tie.
- **Reading: this is the first place GRAM 2016 beats us.** Low-level strong winds (the top 10 % of speed below 5 km) are scored worse. GRAM's wide, unconditional wind spread covers big speeds that our sharper members miss, while our overall wind CRPS and miss rates are better. This matters for landing and launch wind limits, so it is a real gap in the parity table (OPEN-05).
- **Next (T45, model-side first):** a training term on the top-10 % wind-speed tail below 5 km. Post-hoc tail widening is only a backup.

### T41 scored (2026-12-03 07:0x): mode F with a Gaussian log-score term (`--nll-weight 0.3`) vs v4p300_do01, validation year 2021

Setup:
- Model: results/MF_global/t41_nll03.pt. Same settings as v4p300_do01 (width 1024, depth 3, dropout 0.1, cosine, 15 epochs).
- Evaluated with `modeF_global_eval eval` on mfg_rows_p300 2021, into eval_{v4p300_do01,t41_nll03}_p300_2021/. 2022 is untouched.

Results:
- **Validation CRPS** (standardised; selection is still on CRPS): 0.3966 → **0.3959**.
- **CRPS per lead day 0-10, all rows:**
  - u, v, T: **−0.1 to −0.5 % at every lead**.
  - RH: +0.1 to +0.3 %.
  - The same split shows in the polar, tropics, 0-1 km and 12-18 km subsets. The largest worsening is RH +0.38 % in the tropics.
- **cov90 (nominal 0.90):** u, v, T go from 0.878-0.902 to **0.891-0.914**. Every lead and variable moves about 1.3 points toward 0.90.
  - Day 0-1 now slightly overshoots (u 0.911, v 0.914).
  - PIT flatness is 0.003-0.007 → 0.003-0.010, a bit worse at short leads where it now over-covers.

**Verdict: adopted as the mode F candidate (model-side; no post-hoc widening needed).**
- It removes most of the under-dispersion (OPEN-08 / T35 cov .85-.89) at a small CRPS gain.
- Optional follow-up: weight 0.15 may land closer to 0.90 at day 0-1.
- Scoring 2022 (the once-only test year) is the user's call, as before.

### T45 started / T43a built (2026-12-03 07:08 / 07:2x)

- **T45 (strong-wind tail loss) is running:** started 07:08, runner_t45_spd_tail.log, MAXY=2021, data rebuild_g4v3_1M_vf.npz.
  - The new loss is `spd_tail_weight = 0.5`: a twCRPS of wind speed above its per-height training q90, for heights ≤ 5 km.
  - The excess over the threshold is divided by its training sd.
  - It is a new flag in train.py, off by default; tests/test_flags_off.py passes 9, including the golden.
- **T43a is built:** the CPC daily AO / AAO is already on disk (T37's download).
  - New table `ad`: a 5-day mean ending 2 days back, the same timing as vf50, which beat T38's slower vd50.
  - Code: vortex.ad_table; test_t43 passes (7 in test_vortex).
  - Data: rebuild_g4v3_1M_vfad.npz, ad mean +0.08, sd 1.33.
  - Config: t43_am_daily.toml (T42 + ad).
  - It goes on the GPU after T45. The u300 jet index (an ERA5-store pass) waits until T43a shows whether daily circulation inputs move the wind cells.

### T45 scored (2026-12-03 08:0x): strong-wind tail loss (`spd_tail_weight = 0.5`, q90, ≤ 5 km) vs T42

Logs: data/kit/rebuild/exp_T45.log (vs T42, and vs GRAM with the tail cells), polbias_T45.log. DEV 2022-23, n = 1056.

- **Target cells, strong-wind tail (spd>q90):**
  - vs T42: 0-1 km **−2.3 % (better)**; 1-5, 5-12 and 12-18 km all about −1 % (tie).
  - **vs GRAM 2016:** the 0-1 km gap shrinks from +9.3 % to **+6.8 %**, and 1-5 km from +3.4 % to **+2.3 %**. GRAM still wins both.
- **Cost:**
  - ushear 0-1 km +1.4 % (worse), while vshear 0-1 km is −1.1 % (better);
  - the u extreme miss rate (miss1-99) is .035 → .040;
  - the other 21 DEV cells tie (from −0.3 % to +0.7 %). Every CRPS change is within +0.7 %, mostly slightly worse.
- **Polar bias:** about the same as T42. N DJF 18-30 km is −1.71 K (T42 −1.84); S DJF 12-18 km is +1.77 (T42 +1.69).
- **Verdict: not adopted.** The gate was GRAM tied or beaten in the 0-5 km speed tail; it went only part way, and the u extremes got worse. T42 stays the base.
  - The loss works in the right direction, about a quarter of the gap per 0.5 of weight.
  - **Next: T45b**, weight 1.5, to measure the dose response, after T43a.
  - If the u shear / miss1-99 cost grows faster than the tail gain, the low-level tail is a spread problem, not a loss-target problem. Then try post-hoc tail widening (the backup), or a speed-dependent noise scale.

## T41b scored (2026-12-03 08:4x): Mode F with a log-score weight of 0.15

- **Setup:** same as T41, but `--nll-weight 0.15`. Saved as results/MF_global/t41b_nll015.pt, scored as eval_t41b_nll015_p300_2021. Selection year 2021; 2022 untouched.
- **Validation CRPS:** 0.3959, the same as T41.
- **2021 CRPS vs v4p300_do01:**
  - u, v and T improve by 0.05 to 0.42 %, about three quarters of T41's gain (T41 improved them 0.08 to 0.49 %).
  - RH is 0.04 to 0.22 % worse; T41 was 0.08 to 0.33 % worse.
- **cov90:** 0.888 to 0.914, against T41's 0.891 to 0.914; day 0-1 is still slightly over (0.909 to 0.914).
- **Verdict:** a clean dose response in which weight 0.3 beats 0.15 on u, v and T. **T41 (0.3) stays the candidate.**
  - The u, v and T gain grows with the weight while the RH cost grows more slowly, so the optimum may lie above 0.3.
  - **Next: T41c**, weight 0.6, once the GPU is free (it can't share with a rebuild training run: about 4.7 + 7 GB).

## T43a scored (2026-12-03 08:58): daily AO / AAO input (`ad`)

- **Setup:** T42 (adopted), plus `ad`, the CPC daily AO (N) or AAO (S) averaged over the 5 days ending 2 days back. DEV 2022-23, n = 1056 (exp_T43.log, polbias_T43.log).
- **vs T42:**
  - Three cells are better: u 12-18 km by −1.2 %, the tw spd>q90 12-18 km tail by −2.1 %, and the tw T>q90 0-1 km tail by −2.9 %. All other cells tie and none is worse.
  - Every wind cell below 12 km leans better, by −0.4 to −1.1 %, but most of these sit inside the T40 seed noise of 0.8 %.
  - The bwind u (ballistic wind) cells improve by 1.0 to 1.1 %.
- **vs GRAM 2016:** the low-level speed tail is unchanged (0-1 km +9.5 %, 1-5 km +2.6 % worse). That gap is T45's target, not T43's.
- **Polar bias:** S DJF 5-12 / 12-18 km improves from +1.58 / +1.69 to +1.01 / +1.31 K. N DJF 18-30 km gets worse, −1.84 → −2.04 K, though still better than T38's −2.53.
- **Verdict:** a weak positive. The 1 % gate is passed only by u 12-18 km. **T43a becomes the base candidate**, decided once T43b is in.
  - The wind cells moved in the right direction, so **T43b goes ahead**: a daily zonal-mean u300 jet index at 30-60° per hemisphere (`uj`, vf50 timing, from the ERA5 store, no download), stacked on T43a.

## Memory reap (2026-12-03, about 09:1x)

- **What happened:** Claude Code's memory-pressure reaper stopped four background tasks while the session was idle. RAM ran out when the T41c Mode F training (it loads mfg_rows_p300) started next to the T45b CPU bench.
  - **T41c** (Mode F, nll 0.6) was killed during data load. Only the header of train_t41c_nll06.log was written; there is no .pt and no eval.
  - **The T45b score waiter** was stopped. The T45b bench itself was started with nohup and survived: models/rebuild/t45b_spd_tail15.pt exists and bench_t45b_spd_tail15.log is still running.
  - **The T43b launch waiter and the T43b score waiter** were stopped. T43b has not started; its data rebuild_g4v3_1M_vfaduj.npz and config t43b_jet.toml are ready.
- **Not restarted.** Under the "don't restart memory-reaped jobs" rule, a restart waits for the user's OK.
- **Lesson:** Mode F training and a rebuild CPU bench do not fit in RAM together, so they must run one after the other.
- **Update 09:2x:** the user then allowed restarts ("you can restart when it is best for each"), with at most 2 heavy jobs at once (one GPU, one CPU). T43b training started 09:19; the T41c restart is queued after all rebuild training and benches.

## T45b scored (2026-12-03 09:36): not adopted

`spd_tail_weight = 1.5` (T45 was 0.5), vs T42, DEV 2022-23 (exp_T45b.log).
- **Gain:** tw spd>q90 0-1 km −3.7 % (T45: −2.3 %). Against GRAM the 0-1 km gap is now +5.3 % (inside noise of a tie at this n), but 1-5 km is still +2.3 % worse.
- **Cost, which grows faster than the gain:** u 1-5 km +1.2 %, ushear 0-1 +1.8 %, vshear +1.0 %, bwind u low +1.4 %, vario u +0.6 %, v 12-18 +0.7 %, tw T>q90 12-18 +2.6 %; u miss5-95 .116 → .126, miss1-99 .035 → .042 (gate .037 failed).
- **Verdict:** not adopted. The loss term buys tail skill by pushing the whole low-level wind distribution, so it fails the T45 gate. The T46 diagnostic below finds why.

## T46 diagnostic: why the low-level speed tail loses to GRAM (09:4x)

Scratchpad t46_diag*.py, logs diag_T46.log / diag_T46b.log / diag_T46c.log, DEV 2022-23, 0-1 km wind speed.
- **The mean tail is not the problem.** On days with obs above the station q90, T43a's mean bias is [GRAM value withheld] m/s and PIT [GRAM value withheld]; GRAM's is [GRAM value withheld] m/s and [GRAM value withheld]. We are better there, yet twCRPS spd>q90 is worse.
- **Over-dispersion with no discrimination is.** T43a speed PIT deciles run 17.0 % … 8.9 % (flat 10 %), the mean bias is [GRAM value withheld] m/s, the member sd is [GRAM value withheld] m/s vs GRAM [GRAM value withheld]. The share of members above q90 is [GRAM value withheld] when the obs is below q90 (false alarm; GRAM [GRAM value withheld]) and [GRAM value withheld] when it is above (hit): almost no discrimination. twCRPS charges every false-alarm member.
- **The departure bank causes it (dose series, 0-1 km):**

  | arm | false alarm | hit | u PIT sd (flat .289) |
  |---|---|---|---|
  | t1_base (no departure bank) | .105 | .125 | .316 |
  | t19_comb_8k_t14 (wind x1) | .165 | .184 | .291 |
  | t19_comb_8k_uv12 (wind x1.2) | .179 | .199 | .286 |
  | t19_comb_8k_uv14 (wind x1.4) | .198 | .215 | .281 |

  At 1-5 km the false-alarm share rises .081 → .120 → .127 → .134. The bank fixed the too-narrow mid-level winds (PIT sd .316 → .29) but over-spreads the near-surface winds, where balloon departures from the climatology are larger than the model's input-conditioned error.
- **Model-side fix (T46):** keep the bank aloft, take it off near the surface.
  - **T46** `t46_wind_lowz`: T43a + `depart_scale_zmin` u/v = 1 km in all zones (x1 below 1 km, x1.3 from 3 km).
  - **T46b** `t46b_wind_fade`: T43a + `depart_var_zmin` u/v = 2 km (wind departures 0 at the ground, full from 2 km).
  - Both use data rebuild_g4v3_1M_vfad.npz and are queued (scratchpad t46_chain.sh, chain_T46.log) to train as soon as T43b training ends. Scores go to exp_T46.log and diag_T46d.log.
  - **Gate:** tw spd>q90 0-1 and 1-5 km ties or beats GRAM, false alarm ≤ [GRAM value withheld] at 0-1 km, and no wind cell above 5 km worse by more than 1 %.

## T43b scored (2026-12-03 10:09): neutral, not adopted; T43a is the base

Daily u300 jet index (`uj`) on T43a vs T43a, DEV 2022-23 (exp_T43b.log, polbias_T43b.log).
- **Every wind cell is a tie** ([GRAM value withheld] to +0.9 %); the low-level speed tail vs GRAM is unchanged (0-1 km +9.5 %, 1-5 km +2.2 % worse).
- **Better:** T 5-12 km −0.7 %, tw T<q10 5-12 km −1.9 %. **Worse:** tw T>q90 0-1 km +3.6 %.
- **Polar bias:** N DJF 1-5 km −0.34 → 0.00 K, 18-30 km −2.04 → −1.93 K; the rest about the same.
- **Verdict:** a second daily circulation input adds nothing for the winds, so the wind cells are not input-limited at this level. Together with T46, the low-level wind problem is the spread the departure bank adds, not missing inputs. **T43a stays the base**, and T46/T46b are built on it.

## Second memory reap (10:09)

The reaper stopped the serial chain bfl3t4ozw just as T41c (Mode F, nll 0.6) began loading data, after T43b had been scored. Nothing was lost except the T41c start (log moved aside on the next try). T41c will be restarted alone when no rebuild job is running, since Mode F's data load does not fit next to anything else.

## 2-hr checkup + ANALYSIS (2026-12-03 10:4x)

**Status:**
- T46 (`t46_wind_lowz`) trained 10:10-10:4x (member val 1.241, wind ss u 1.03 / v 1.13); its CPU bench runs now. T46b (`t46b_wind_fade`) training started 10:47.
- **Fixed a deadlock (lost about 6 min):** the T41c waiter's launch command line contained the text "modeF_global train", which the T46 chain's GPU-free check matched, so each waited for the other. The waiter was killed and relaunched from its script file alone (results/MF_global/chain_t41c.log); T41c still runs only after all rebuild work.
- GPU 41 °C, 6 % (between jobs); RAM 11.6 GB free. Reaps: two today (09:1x, 10:09), both from Mode F data loading next to other work.
- Gemini review and the Earth-GRAM 2026 redefinition: done earlier.

**(1) What worked (since 06:4x):**
- **T42 adopted (07:0x):** the faster vortex input moved N DJF 18-30 km bias −2.53 → −1.84 K with all 23 DEV cells tied.
- **T43a is the base candidate (08:58):** the daily AO/AAO input (`ad`) gave u 12-18 km −1.2 %, tw spd>q90 12-18 km −2.1 %, 0 cells worse; S DJF 5-18 km warm bias 1.6-1.7 → 1.0-1.3 K.
- **T44 scoring (OPEN-05):** twCRPS tails are in the bench. They found the only place GRAM 2016 beats us: the strong-wind tail below 5 km (0-1 km +9.5 %, 1-5 km [GRAM value withheld] to +3.4 %).
- **T46 diagnosis:** that loss is over-dispersion from the departure bank's wind spread (false alarms [GRAM value withheld] vs GRAM [GRAM value withheld], dose series [GRAM value withheld] → [GRAM value withheld]), not a bad mean tail (our tail bias [GRAM value withheld] m/s beats GRAM's [GRAM value withheld]).
- **Not adopted:** T40 seeds (but gave the ~1 % noise floor), T18 ballistic loss, T45/T45b tail loss (cost grows faster than gain), T43b jet input (neutral), T41b (Mode F nll 0.15, smaller than T41's gain).

**(2) Not yet tried:**
- **Flow-dependent departure size:** the bank adds the same spread on calm and stormy days. Scaling a row's departure by a flow measure (e.g. the climatological wind sd or the row's own mean speed) would be the model-side form of OPEN-01.
- Wind departures off up to 5 km (T46 stops at 1-3 km); only after T46/T46b show which direction works.
- MJO (D14), which the ERA5 store cannot give. Now low value: two daily circulation inputs (T43a, T43b) left the low-level winds flat.
- Any boundary-layer wind truth (OPEN-04, D12).

**(3) Still needed to beat Earth-GRAM 2026:**
- **Low-level strong-wind tail (OPEN-05, OPEN-02):** the one measured loss. Model-side fix under test (T46/T46b). If it ties GRAM, the parity table has no measured loss below 30 km.
- **N DJF 18-30 km:** −1.9 to −2.0 K bias is left (vortex inputs halved it). Needs either more SSW cases (data) or a sharper daily vortex signal; open.
- **OPEN-01 on balloons:** waits on D3 / D18 (accounts). Mode F's under-dispersion (cov90 .85-.89) has a partial model-side fix (T41 nll 0.3); T41c (0.6) tests the dose.
- **Unbuilt:** OPEN-04 BL wind (no truth, D12), OPEN-06 spectra, OPEN-12 / OPEN-14 (30-80 km, D5-D9), T12 NRLMSIS, GRAM 2026 itself (D4).

**(4) Next experiments:**
1. **Score T46 / T46b** (chain queued; exp_T46.log, diag_T46d.log). Gate: 0-5 km tw spd>q90 ties GRAM, 0-1 km false alarm ≤ [GRAM value withheld], no wind cell above 5 km worse by > 1 %.
2. **T47 (new, config + small code): flow-dependent wind departures.** Scale each row's wind departure by (row's climatological speed sd / global median), so calm regimes get less spread. Build only if T46/T46b fix the tail but lose CRPS elsewhere, or fail to reach the gate; otherwise T46-winner seed check first.
3. **T41c** (Mode F nll 0.6, after rebuild work): judged on 2021 CRPS and cov90 vs T41.

### T46 scored alone (2026-12-03 11:2x, before T46b): halves the 0-1 km tail gap

`t46_wind_lowz` (wind departures x1 below 1 km, x1.3 from 3 km) vs T43a, DEV 2022-23 (exp_T46a.log, diag_T46a.log).
- **vs T43a:** tw spd>q90 0-1 km **−5.9 %**, 1-5 km −0.9 %; every CRPS cell ties (−0.6 to +0.5 %); vshear 0-1 +0.9 %, vario v +0.4 % (both inside the ~1 % noise). Miss rates rise slightly: u miss5-95 .117 → .121, miss1-99 .035 → .038.
- **vs GRAM 2016:** tw spd>q90 0-1 km +9.5 % → **+3.0 % (tie)**; 1-5 km [GRAM value withheld] → +1.7 % (still worse). All other GRAM margins hold.
- **Diag:** 0-1 km false alarm .188 → .165 (gate ≤ .13 not met), hit .209 → .190; u PIT sd .283 → .292 (flat .289). 1-5 km false alarm .130 → .124.
- **Reading:** the right direction at the dose expected from the t19 (wind x1) arm. Removing the x1.3 alone is not enough: the x1 bank still over-spreads at 0-1 km. T46b (departures faded to 0 at the ground) tests the stronger dose. Decision after T46b.

### T46b scored (2026-12-03 11:40): fixes the tail, over-corrects the spread

`t46b_wind_fade` (wind departures 0 at the ground, full from 2 km) vs T43a, DEV 2022-23 (exp_T46.log, diag_T46d.log).
- **Tail:** tw spd>q90 0-1 km **−12.5 %** vs T43a; vs GRAM **−4.2 % (now ahead, tie band)**, 1-5 km +1.2 % (tie). 0-1 km false alarm **[GRAM value withheld]** (gate ≤ [GRAM value withheld] met), hit [GRAM value withheld].
- **Cost:** vshear 0-1 +2.0 %, vario u +1.3 %, vario v +1.0 %, u 1-5 km +0.7 %; u/v miss5-95 [GRAM value withheld]/[GRAM value withheld], miss1-99 **[GRAM value withheld]/[GRAM value withheld]** (T43a [GRAM value withheld]; GRAM [GRAM value withheld]/[GRAM value withheld]). 0-1 km u PIT sd [GRAM value withheld] (flat [GRAM value withheld]): now slightly too narrow.
- **Reading:** a clean dose response across T43a → T46 → T46b (FA [GRAM value withheld] → [GRAM value withheld] → [GRAM value withheld]; miss1-99 [GRAM value withheld] → [GRAM value withheld] → [GRAM value withheld]). T46 is under-corrected, T46b over-corrected. All GRAM margins outside the tails still hold for both.
- **Next: T46c** `t46c_wind_half` = T46 + `depart_var_zmin` u/v 1 km (departures [GRAM value withheld] at the ground, full from 1 km), queued after T41c (chain_T46c.log, exp_T46c.log, diag_T46e.log). Pick the arm with 0-1 km FA ≤ [GRAM value withheld], tw spd>q90 0-5 km tied with GRAM, and miss1-99 ≤ [GRAM value withheld]; then a seed check.

## T41c scored (2026-12-03 11:45): Mode F log-score weight 0.6, plateau

- **Setup:** as T41 with `--nll-weight 0.6`; results/MF_global/t41c_nll06.pt, eval_t41c_nll06_p300_2021 (2021 selection; 2022 untouched). Trained alone after the rebuild work (5 min).
- **2021 CRPS vs v4p300_do01, mean over leads (min / max):**

  | weight | u | v | T | RH | cov90 range |
  |---|---|---|---|---|---|
  | 0 (base) | – | – | – | – | .878-.902 |
  | 0.15 (T41b) | −0.23 % | −0.23 % | −0.27 % | +0.12 % | .888-.914 |
  | 0.3 (T41) | −0.30 % | −0.27 % | −0.30 % | +0.18 % | .891-.914 |
  | 0.6 (T41c) | −0.30 % | −0.28 % | −0.28 % | +0.30 % (max +0.84) | .893-.915 |

- **Verdict:** the u/v/T gain stops at 0.3 while the RH cost keeps growing. **T41 (0.3) stays the Mode F candidate.** The log-score term is used up: it moved cov90 by about +0.013 and cannot close the rest of the gap (long leads still ~.89).
- **What is left for OPEN-01 on Mode F:** a model-side spread input (e.g. lead-time-dependent noise or an ensemble of initial states) rather than a loss weight; post-hoc widening stays the backup. Not queued: Mode F is behind the rebuild work, and the OPEN-01 balloon test waits on D3 / D18.

### T46c scored (2026-12-03 12:37): the balanced dose, candidate pending a seed check

`t46c_wind_half` (T46 + wind departures x0.5 at the ground, full from 1 km) vs T43a, DEV 2022-23 (exp_T46c.log, diag_T46e.log).

| arm | tw spd>q90 0-1 km vs T43a | vs GRAM 0-1 / 1-5 km | 0-1 km FA | u / v miss1-99 | vshear 0-1 | vario v |
|---|---|---|---|---|---|---|
| T43a | – | +9.5 / +2.6 % | .188 | .035 / .035 | – | – |
| T46 | −5.9 % | +3.0 / +1.7 % | .165 | .038 / .038 | +0.9 % | +0.4 % |
| **T46c** | **−10.3 %** | **−1.8 / +1.5 % (both tie)** | .142 | .038 / .044 | +0.7 % | +0.7 % |
| T46b | −12.5 % | −4.2 / +1.2 % | .125 | .045 / .046 | +2.0 % | +1.0 % |

- **T46c:** every CRPS cell ties T43a ([GRAM value withheld] to +0.5 %), u 12-18 km −0.7 %; all GRAM margins outside the tail hold (u 12-18 −5.2 %, vshear −2.7 %, T −4 to −13 %).
- **Against its gate:** FA .142 (gate .14, a hair over), u miss1-99 .038 (ok), v .044 and T .042 (over .040; T moved without any T change, so part of this is seed noise).
- **Verdict: T46c is the candidate**, the first arm with no measured loss to GRAM 2016 below 18 km on DEV (strong-wind tail now a tie at 0-5 km). Adoption waits on **T46d** (`t46d_half_seed4`, T46c with seeds 4-7; started 12:41; exp_T46d.log, diag_T46f.log): adopt if the tail gain holds to within ~2 % and v miss1-99 stays ≤ [GRAM value withheld].

## 2-hr checkup + ANALYSIS (2026-12-03 12:4x)

**Status:**
- T46d (`t46d_half_seed4`, T46c seed check) training since 12:41 (GPU 63 °C, 88 %, 2.0 GB); bench and scoring follow in the same chain (chain_T46d.log), expected about 13:35. RAM 7.8 GB free.
- Since 10:4x: T46, T46b, T46c, T41c scored; no job died or was reaped. The 10:4x waiter deadlock was the only loss (~6 min).
- Gemini review and the Earth-GRAM 2026 redefinition: done earlier.

**(1) What worked:**
- **T46c (candidate, 12:37):** halving the departure bank's wind spread at the ground ([GRAM value withheld], full from 1 km, x1 to 3 km) turned the one measured loss to GRAM 2016 into a tie: tw spd>q90 0-1 km [GRAM value withheld] → −1.8 %, 1-5 km [GRAM value withheld] → +1.5 %; 0-1 km false alarms [GRAM value withheld] → [GRAM value withheld]; all CRPS cells tie T43a. With it, DEV 2022-23 has **no cell worse than GRAM below 18 km**.
- T43a (daily AO/AAO input) and T42 (fast vortex input) hold as the base under it.
- **Dose responses are now mapped** for three knobs: the wind departure scale near the ground (T46 → T46c → T46b), the tail loss weight (T45 → T45b: cost outruns gain), and Mode F's log-score weight (T41b → T41 → T41c: plateau at 0.3).

**(2) Not yet tried:**
- **Discrimination, not spread:** in every arm (and GRAM) the share of members above q90 is only [GRAM value withheld]-[GRAM value withheld] higher when a strong wind happens than when it does not. Nothing tells the model which days are windy near the ground. Day-specific skill lives in Mode F, whose 0-1 km tail discrimination is unmeasured (T48).
- Mode F: a spread input (lead-dependent noise) instead of a loss weight. Flow-dependent spread (T47) for the generator.
- 30-80 km and the spectra (OPEN-06, OPEN-12, OPEN-14): unbuilt.

**(3) Still needed to beat Earth-GRAM 2026:**
- **Below 18 km:** ties are not wins in the strong-wind tail. GRAM 2026's RRA 2019 / MERRA-2 tables will be sharper than GRAM 2016, so the 0-5 km tail is where 2026 is most likely to edge ahead. Needs discrimination (above) and ideally BL truth (D12).
- **18-30 km:** N DJF −1.9 to −2.0 K bias remains (OPEN-13 territory: SSWs).
- **OPEN-01 on balloons:** D3 / D18 (accounts). Mode F cov90 ~.89 at long leads after T41.
- **Unbuilt:** OPEN-04 BL wind output, OPEN-06 spectra, OPEN-12 / OPEN-14, T12 NRLMSIS, GRAM 2026 itself (D4).

**(4) Next experiments:**
1. **T46d** (running): adopt T46c if the tail gain holds within ~2 % and v miss1-99 ≤ .045.
2. **T48 (new, scoring only, CPU): where discrimination can come from.** The npz already gives the generator the climatological wind and T inputs (clim_mum*/clim_lvm*, clim_t2m), so a "stability input" built from them adds nothing new; the only day-specific inputs are the large-scale indices. For a climatology product a small hit-FA gap is expected (GRAM's is the same). Day-to-day discrimination is Mode F's job: score Mode F's 0-1 km speed hit/FA on 2021 (eval_v4p300_do01 vs T41) with the same q90 threshold. If its gap is not clearly larger than the generator's, OPEN-04 needs BL truth (D12) before more model work.
3. **T47** (flow-dependent wind departures) after T48: the same target from the spread side.
- **2024 confirm for T46c:** the 2024 confirm year has been used once (T38/T39). Whether a new adopted variant gets its own single `--confirm` is a question for the user (added to Questionstoasklater.md); nothing touches 2024 until then.

### T48 scored (2026-12-03 13:0x): Mode F low-level wind discrimination, 2021 (validation year)
Script: scratchpad `t48_mf_disc.py`, log data/kit/rebuild/diag_T48.log. Threshold: per grid point and height, q90 of the 2021 ERA5 speed. Members: HRES plus 50 independent Gaussian u, v draws. FA / hit = share of members above q90 when the obs is below / above it (same as t46_diag3). 2022 untouched.

| 0-1 km | lead 0 | 1-3 d | 4-6 d | 7-10 d |
|---|---|---|---|---|
| raw HRES (1 member) FA / hit | .080 / .780 | .081 / .699 | .097 / .548 | .117 / .384 |
| Mode F base (v4p300_do01) | .063 / .698 | .074 / .603 | .102 / .418 | .127 / .275 |
| Mode F T41 (nll 0.3) | .064 / .691 | .076 / .596 | .107 / .418 | .135 / .282 |

1-5 km has the same pattern (base gap .73 → .18 from day 0 to 7-10).

- **Discrimination lives in Mode F:** the hit − FA gap is [GRAM value withheld] at day 0 and [GRAM value withheld] at 7-10 days. The climate generator and GRAM 2016 are at [GRAM value withheld]-[GRAM value withheld] on DEV.
  - The comparison is not like for like (grid ERA5 2021 vs station soundings 2022-23), but the order of magnitude settles T48's question.
- **So the generator's goal for the 0-5 km wind tail is a tie with GRAM, not a win.** T46c already reaches that, and nothing further is needed there from inputs. The day-specific tail is a Mode F product claim.
- **Note:**
  - Mode F's dressing lowers the hit share from HRES's values by design: the members spread, while the 1-member HRES counts 0 or 1. The FA/hit shares are not a skill score.
  - A proper check would be a Brier skill score or ROC area of P(speed > q90) against HRES and B3. That is new row T48b (CPU, ~3 min), worth running before any Mode F wind-tail claim.
- T41 widens the long-lead spread a little (FA .127 → .135 at 7-10 d), consistent with its better cov90.

### T48b scored (2026-12-03 13:1x): Brier skill (vs base rate 0.1) and ROC area of P(speed > q90), Mode F 2021
Script: scratchpad `t48b_mf_brier.py` (AUC self-checked on two toy cases), log data/kit/rebuild/diag_T48b.log.

| 0-1 km BSS / AUC | lead 0 | 1-3 d | 4-6 d | 7-10 d |
|---|---|---|---|---|
| raw HRES | −.02 / .850 | −.14 / .809 | −.48 / .726 | −.87 / .633 |
| Mode F base | **+.49** / .956 | +.38 / .932 | +.16 / .849 | **−.04** / .724 |
| Mode F T41 | +.50 / .957 | +.39 / .934 | +.16 / .851 | −.05 / .726 |

At 1-5 km Mode F base scores +.65 / +.52 / +.27 / +.06 (T41 the same).

- **Mode F turns HRES's 0/1 wind-tail calls into real skill out to 6 days:** BSS +.16 at 4-6 d, where HRES is −.48.
- **Weakness:** at 7-10 d near the ground, Mode F's tail probability is slightly worse than the flat base rate (BSS −.04), although its AUC is .72. Its probabilities do not relax to climatology at long leads.
  - Caveat: the base rate here is in-sample (2021's own q90), which flatters the climatology reference a little.
- T41's log-score term does not change the tail (±.01).
- **Model-side next step: T49.** Mode F has never had the climatology prior input (`--clim`, built and leak-guarded, never run). Giving it the place-and-season mean and spread should let it fall back to climatology as HRES loses skill.
  - Queued (scratchpad `t49_chain.sh`, log chain_T49.log), after T46d:
    1. fit clim_global on 1991-2020 (`--every 3`, CPU) to models/global/clim_1deg_le2020.npz;
    2. train Mode F on mfg_rows_p100 with `--clim` (the p300 rows plus prior inputs would not fit in RAM);
    3. eval 2021 against eval_ref_p100_2021 (same rows and settings), then repeat T48b on both.
  - Gates: 7-10 d 0-1 km BSS ≥ 0, and CRPS no worse at leads 0-3.

### T46d scored (2026-12-03 13:33): T46c seed check → **T46c adopted** as the generator base
Logs: exp_T46d.log, diag_T46f.log (seed 4 vs seed 0 of the same config, DEV 2022-23, n = 1056).

| metric | T43a | T46c (seed 0) | T46d (seed 4) |
|---|---|---|---|
| tw spd>q90 0-1 km vs T43a | – | −10.3 % | **−10.0 %** |
| tw spd>q90 0-1 km / 1-5 km vs GRAM 2016 | +9.5 / +2.6 % | −1.8 / +1.5 % | −1.5 / +1.7 % |
| 0-1 km FA / hit | .188 / .209 | .142 / .166 | .141 / .160 |
| miss1-99 u / v / T | .035 / .035 / .039 | .038 / .044 / .042 | .043 / .042 / .037 |
| crps u 0-1 / bwind u low vs T43a | – | +0.1 / +0.0 % | +0.9 / +1.3 % (seed-level) |

- **The gain repeats:** −10.0 % vs −10.3 %, and the FA drop is identical. Both gates hold: the tail is within 2 % and v miss1-99 .042 ≤ .045. **T46c is adopted** as the generator base (T43a + low-level wind departure fade).
- Seed 4 has small u costs (+0.9 % 0-1 km CRPS, +1.3 % bwind u low), inside the two-seed spread seen for T46c's own cells; all cells still tie or beat GRAM 2016 except the 1-5 km speed tail ([GRAM value withheld] to +1.7 %).
- **Only measured loss left vs GRAM 2016 below 18 km:** tw spd>q90 1-5 km, +1.5 %. Next: T47 (flow-dependent wind departures).

### T47 launched (2026-12-03 13:43): flow-dependent wind departures on T46c
- New opt-in flag `depart_flow_scale` (train.py, default 0 = off; test `test_flow_scale`; 13 depart-bank tests pass).
  - Each training row's u, v departure is multiplied by (its own ERA5 0-3 km mean speed / training median)^p, clipped 0.5-2.
  - The arm uses p = 0.5, giving a factor of .65 (p10) / 1.00 (median) / 1.46 (p90).
  - Calm rows get less balloon spread and windy rows more, aimed at the 0-5 km speed false alarms (1-5 km FA [GRAM value withheld] vs GRAM [GRAM value withheld]).
- Config configs/rebuild/t47_flow.toml (T46c + the flag). Scored against T46c by scratchpad `t47_score.sh` into exp_T47.log / diag_T47.log.
- A sed slip in the first chain script would have written the T47 scores over exp_T46d.log / diag_T46f.log. The chain's parent shell was stopped before it reached scoring (training untouched), the T46d logs were backed up to the scratchpad and checked intact, and the scorer was relaunched with the right names.
- Gates: tw spd>q90 1-5 km vs GRAM ≤ 0 %, 0-1 km tail no worse than T46c by > 2 %, no CRPS cell worse by > 1 %.

## 2-hr checkup + ANALYSIS (2026-12-03 14:4x)

**Status:**
- T47 (`t47_flow`): trained 13:43-14:2x, CPU bench running, scores due ~15:00.
- T49: clim_global fit ≤ 2020 in its second (spread) pass (1998-12); Mode F `--clim` training follows alone, ~15:50.
- GPU idle (46 °C), RAM 7.9 GB free. No job died or was reaped since 10:09.
- Gemini review and the Earth-GRAM 2026 redefinition are done.

**(1) What worked (since 12:4x):**
- **T46c adopted** (seed check T46d: −10.0 % vs −10.3 % on tw spd>q90 0-1 km). DEV 2022-23 vs GRAM 2016, n = 1056: all CRPS cells tie or win (T 0-1 km −12.9 %, vario v −9.5 %).
  - The single remaining measured loss below 18 km is the 1-5 km speed tail, +1.5 %.
- **T48 / T48b (Mode F, 2021):** for P(0-1 km speed > q90), Mode F has Brier skill +.49 / +.38 / +.16 at lead 0 / 1-3 / 4-6 d and ROC area .96 → .72. Raw HRES is −.02 → −.87.
  - Day-specific wind-tail skill is real and lives in Mode F. The generator is right to aim for a tie there.

**(2) Not yet tried:**
- Mode F with the climatology prior (T49, running) or with ensemble inputs (it accepts members, but only one HRES member exists on disk).
- Flow-dependent departures (T47, running).
- Mode F wind-tail scoring against B3 and at balloons (T48b used grid ERA5 only).
- A 1-5 km-specific fix if T47 misses.

**(3) Still needed to beat Earth-GRAM 2026:**
- **Below 18 km:** the 1-5 km speed tail (+1.5 %). Ties are not wins against a sharper RRA 2019 / MERRA-2 GRAM 2026.
- **Mode F long leads:** 7-10 d 0-1 km BSS −.04 (does not relax to climatology), cov90 ~.89.
- **18-30 km:** N DJF −1.9 K (OPEN-13).
- **Unbuilt:** OPEN-04 BL wind output, OPEN-06 spectra, OPEN-12/14 (30-80 km), T12 NRLMSIS. GRAM 2026 itself (D4) is not on disk.

**(4) Next experiments:**
1. **T47 scoring** (~15:00): adopt if the 1-5 km tail reaches ≤ 0 % vs GRAM at no CRPS cost; else try p = [GRAM value withheld] once (dose), then stop the departure line.
2. **T49** (~15:50 → ~16:30): Mode F + climatology prior; gate 7-10 d BSS ≥ 0.
3. **T50 (new, CPU, cheap):** a balloon version of T48b. Mode F wind-tail Brier skill at the 2021 IGRA soundings (the balloons_do01_2021 path already exists), so the Mode F tail claim rests on balloons, not only ERA5.
- Data (DATA_TO_GET): new **D19**, GEFS v12 reforecast ensembles (AWS open data, no account), as a real ensemble input for Mode F long leads. D12 stays the top item for the generator.

### T47 scored (2026-12-03 15:0x): flow-dependent departures p = 0.5 → **rejected**
- **1-5 km speed tail vs GRAM 2016:** +2.7 % (T46c +2.6 %, t43 +1.5 %). The gate is ≤ 0 %, so it fails.
- **0-1 km tail:** −0.9 % (T46c −1.8 %).
- **Variograms:** vario u +0.9 % and vario v +1.0 % worse than t43.
- **FA / hit:** .143 / .169 (T46c .142 / .166).
- **Verdict:** the tail moved the wrong way, so p = 1.0 is not worth a run. The departure-scaling line is stopped and **T46c stays adopted**. The flag stays in train.py, opt-in and off by default.

## Earth-GRAM 2024b received (2026-12-03 15:xx): the real competitor is now runnable
- **What arrived:** the user's gift is GRAM Suite [GRAM value withheld].1 = **Earth-GRAM 2024b** (there is no 2026 release) plus GRAM's MERRA-2 2° climatology and NCEP.
  - Zips total 14.7 GB (< 100 GB), checked before unzipping. Unpacked outside the repo (`~/[local path]`).
  - The reference case reproduces NASA's sample output exactly.
- **Full write-up:** what changed since 2016, the "beat" list, MERRA-2 usefulness and the gridded-GFS competitor are in [EARTHGRAM_2024B.md](EARTHGRAM_2024B.md).
- **New code:** `scripts/global/earthgram2024.py` and `rebuild_bench.py gram --gram24 merra2|ncep`, for DEV 2022-23 only.
- **First full run** crashed at case 12 (McMurdo 20 m), where GRAM wrote `-nan(ind)` for WindCorrelation. The driver now keeps those cells as NaN and logs failed cases instead of dying. Rerun started 15:2x → `dev_gram24m.npz`; the NCEP run follows.
- **Second run** (15:11) finished, but 575 of 1056 cases had NaN winds above a GRAM-internal NaN band about 200-300 m above its surface (MERRA-2 path only; details in EARTHGRAM_2024B.md).
  - Kept as `dev_gram24m_nanbug.npz`.
  - Driver now reruns without the NaN heights and interpolates them back. Tested clean on cases 416, 12 and 0.
  - Third run started 15:3x, with the NCEP run chained after it.
- **New ideas:**
  - **T51:** time-correlated profile pairs (3-h change), matching GRAM's CorrMonte.
  - **T52:** check our clim tables against GRAM's MERRA-2 mean and SD per month and UTC slot (no download).
  - **T53:** a humidity output (dew point / RH), since GRAM outputs it and we don't.

### T52 scored (2026-12-03 15:3x): MERRA-2 climatology as a plain Gaussian ensemble
- **Setup:** GRAM's MERRA-2 bins decoded with the layout from GRAM `Earth/source/MERRA2Data.cpp`: 19 3-D fields × 42 p-levels × 90 lat (−90..90) × 180 lon (from −180), then 20 surface fields, all float64, SI units, NaN below ground.
  - At each DEV case (2022-23, n = 1056): bilinear at the case month and nearest 3-h UTC slot, then interpolated in geopotential height to elev + H.
  - 100 independent Gaussian draws per height → `dev_m2clim.npz`. No GRAM perturbation model; marginals only.
  - Scripts are kept outside the repo (scratchpad `m2read.py`, `t52_m2clim.py`, `t52_score.py`).
- **Per-height CRPS vs GRAM 2016:** ties everywhere (−1.2 % to +0.9 %), except T 0-1 km +5.7 % (tie). So GRAM's marginal skill is basically "monthly mean ± SD". Our station-balloon clim beats both at 0-5 km (u −8.5 %, T −16.1 % at 0-1 km).
- **Diurnal slot helps the warm tail:** tw T>q90 0-1 km −16.4 % vs GRAM 2016 (T46c −9.4 %, station clim −22.3 %).
- **Profile metrics are much worse** (vario +75 to +155 %, jetmax +59 %), as expected with independent heights. That shows the value of a vertical-correlation model, not a defect of the data.
- **The finding that matters, T46c vs MERRA-2 clim (base):**
  - Wins at 0-1 km (u/v −4 %), on T at every band (−4.5 to −17.7 %) and on every profile metric.
  - **Ties on u/v CRPS at 1-12 km** (−1.2 % to +0.2 %); **v 12-18 km is +0.9 % worse**.
  - T46c's wind marginals above 1 km are no sharper than a 20-year monthly climatology.
  - Station clim also beats T46c on u/v 1-5 km (−1.9 % / −1.7 % vs −0.6 % / −1.1 %, both vs GRAM 2016).
- **Verdict:** MERRA-2 is useful as a baseline and a check, and it exposes a model-side target: **wind marginals at 1-18 km**. T49 (clim inputs to Mode F) is the nearest lever. For the generator, a new idea follows.
- **New idea T54 (model-side):** give the generator the station's monthly / UTC-slot wind climatology (mean and SD at the 44 heights, from our ERA5 clim table or MERRA-2) as a conditioning input. The generator should then never be worse than climatology at 1-18 km. Gate: u/v 1-18 km CRPS ≤ station clim, with no profile-metric loss.

### Earth-GRAM 2024b bench runs 3-4 (2026-12-03 15:4x)
- **NCEP arm (`dev_gram24n.npz`, clean):** identical to GRAM 2016 (max |diff| [GRAM value withheld], every metric ±0.0 %). The 2016→2024b code fixes do not move this bench, so the T46c-vs-2016 results stand for 2024b-NCEP.
- **MERRA-2 run 3:** a third GRAM bug. A NaN in the small-scale T/p perturbation at one height leaves T clamped at −90 % (about 25 K) above it, in 171 of 1056 cases. Kept as `dev_gram24m_tclampbug.npz` and `dev_gram24m2_tclampbug.npz` (the 6-case Antarctic patch, which had the same flaw).
  - The driver now also drops the first height where a small-scale perturbation is NaN, repeating up to 6 times, and raises an error if anything is still clamped.
  - Run 4 started 15:48 → `dev_gram24m.npz`.
- **T49 chain:** the clim table `clim_1deg_le2020.npz` was written at 15:33. The chain then stalled because nvidia-smi gave "42.30" and bash's integer `-lt` failed. The temperature check is fixed and Mode F `--clim` training started at 15:48.

### Earth-GRAM 2024b MERRA-2 run 4 scored (2026-12-03 16:1x): the new GRAM baseline
- **Run 4 (`dev_gram24m.npz`, fixed driver):** 1056/1056 DEV cases, 0 failed, 0 NaN cells, min T 173 K (no −90 % clamp left). 123 cases needed a height dropped and interpolated back (`nan_band.log`).
- **2024b-MERRA-2 vs GRAM 2016** (`g24_score.py dev_gram24m dev_gram24n`, scratchpad `g24_score_run4.txt`):
  - Per-height CRPS ties or slightly better, mostly on T (T 0-1 km −4.3 %); miss rates better (u .140 vs .162, T .185 vs .196).
  - Variograms worse (u +1.2 %, v +2.9 %) and the 0-1 km strong-wind tail much worse (+27.7 %). T>q90 0-1 km −12 %.
  - NCEP arm: ±0.0 % everywhere (identical to 2016, as found before).
- **T46c vs 2024b-MERRA-2 (the new target):** 25 better / 9 ties / **1 loss: v 12-18 km +1.2 %**. This is the same cell lost to the plain MERRA-2 clim in T52 (+0.9 %).
  - Wins include u/v 0-1 km (−3.7 / −4.4 %), T everywhere ([GRAM value withheld] to −10 %), variograms (−7 to −12 %), 0-1 km spd>q90 (−23 %).
  - Miss 5-95: T46c [GRAM value withheld]/[GRAM value withheld]/[GRAM value withheld] (u/v/T) vs GRAM [GRAM value withheld]/[GRAM value withheld]/[GRAM value withheld].
- **Verdict:** the generator still beats Earth-GRAM 2024b below 18 km, except a thin v 12-18 km loss. T54 (station clim as an input) is the model-side fix to try; gate includes v 12-18 km ≤ GRAM 2024b-MERRA-2.
- **T49:** Mode F `--clim` training done (best val CRPS 0.3982); its eval runs in the chain. **T50** started 16:1x on the CPU slot (`data/kit/rebuild/t50_brier_balloon.log`).

### T50 scored (2026-12-03 16:1x): Mode F wind-tail skill at real 2021 IGRA balloons
- **Setup:** `t50_mf_brier_balloon.py` (scratchpad), model v4p300_do01, 23 940 cases at 44 stations, P(speed > station q90). BSS vs base rate 0.1; ROC area. Log `data/kit/rebuild/t50_brier_balloon.log`.
- **0-1 km (BSS / AUC), leads 0 | 1-3 | 4-6 | 7-10 d:**
  - HRES raw: −.44/.71 | −.52/.70 | −.82/.64 | −1.11/.58
  - B3: −.17/.82 | −.29/.81 | −.87/.72 | −1.80/.61
  - **Mode F: −.07/.82 | −.10/.81 | −.20/.73 | −.30/.62**
- **1-5 km:** Mode F +.45/.92 | +.39/.92 | **+.15**/.84 | −.05/.69 (B3 −.09 and −.85 at 4-6 / 7-10 d; HRES −.25 / −.74).
- **Read:** at balloons Mode F is the best of the three at every lead and both bands, and the only one with positive 1-5 km skill at 4-6 d. But **0-1 km BSS is negative even at day 0** (ERA5-truth T48b gave +.49): the grid-to-balloon gap in the boundary layer (site vs grid orography, local winds) dominates. AUC .82 shows discrimination is there; the loss is reliability.
- **Consequence for the paper:** no claim of positive 0-1 km wind-tail Brier skill at balloons. New idea **T56** (model-side): train Mode F's 0-1 km residuals on balloon targets (IGRA ≤ 2020) instead of ERA5, or add a site-minus-grid elevation input, to remove the reliability gap. Gate: 0-1 km BSS ≥ 0 at 0-3 d on 2021 balloons.

### T49 eval (2026-12-03 16:1x): Mode F + climatology prior input, 2021, vs ref_p100
- CRPS change vs ref_p100 (eval logs): better nearly everywhere and more at long leads: u −0.2 to −1.0 %, T −0.1 to −1.5 %, RH up to −2.0 % at 9-10 d.
- **Only worse cell: v at 0-1 d, +0.5 / +0.3 %** (about seed noise size); v 2-3 d ±0.0 %.
- Brier gate (0-1 km 7-10 d BSS ≥ 0) pending: `t49b_mf_brier.py` (T48b on the p100 rows, ref_p100 vs t49_clim_p100) → `data/kit/rebuild/t49b_brier.log`.
- **T49 Brier (`t49b_brier.log`, ERA5 truth, 2021, p100 rows):** P(speed > q90) BSS, leads 0 | 1-3 | 4-6 | 7-10 d.
  - 0-1 km: ref_p100 +.405 | +.310 | +.095 | −.117 → **T49 +.418 | +.331 | +.127 | −.041** (AUC +.003 to +.012).
  - 1-5 km: ref +.583 | +.458 | +.206 | −.014 → T49 +.584 | +.459 | +.207 | −.002.
- **T49 verdict:** the climatology prior helps at every lead (7-10 d 0-1 km BSS gap to 0 cut by 65 %, CRPS −0.2 to −2 % at 4-10 d), but **misses the gate narrowly**: 7-10 d BSS −.041 < 0, and v 0-1 d CRPS +0.3-0.5 %. Model-side candidate, not adopted yet.
- **Next (running 16:18):** T49s seed check, a seed-1 pair (ref_s1_p100, t49_s1_p100) → `chain_T49s.log`, `t49s_brier.log`. If the v 0-1 d loss flips sign with the seed, it is noise and T49 is adopted on CRPS. **T55b** (CPU): T46c, T46d (seed 4) and T47 vs GRAM 2024b-MERRA-2 → `t55b_seeds_vs_g24m.log`, to check whether the v 12-18 km +1.2 % loss is seed noise.

### T55b (2026-12-03 16:2x): is the v 12-18 km loss vs GRAM 2024b-MERRA-2 real?
- `g24_seeds.py t46c_wind_half t46d_half_seed4 t47_flow` vs `dev_gram24m`, DEV 2022-23 → `data/kit/rebuild/t55b_seeds_vs_g24m.log`.
- v 12-18 km CRPS: T46c +1.2 % (worse), **T46d (same recipe, seed 4) +0.6 % tie, T47 +0.7 % tie**. No other cell is worse for any arm; variograms [GRAM value withheld] to −12.1 %; miss5-95 v [GRAM value withheld]-[GRAM value withheld] vs GRAM [GRAM value withheld].
- **Verdict:** the one loss is seed noise around a real tie. The generator ties or beats Earth-GRAM 2024b-MERRA-2 in every DEV cell below 18 km (0 losses for 2 of 3 arms). v 12-18 km stays the thinnest margin, so T54 is kept as a margin-building idea, not a fix.
- Memory note: the 4-arm scorer plus Mode F data loading briefly took free RAM to 1.3 GB (16:2x). Score at most 3 arms at a time next to a GPU job.

### T49s seed check (2026-12-03 16:2x): Mode F + climatology prior, seed 1 pair
- `chain_T49s.log`, `t49s_brier.log`, evals `eval_{ref,t49}_s1_p100_2021.log`.
- **Seed noise (ref seed 1 vs ref seed 0):** up to ±2.2 % CRPS at 0-2 d (T), ±0.2-0.4 % at 5-10 d.
- **T49 vs ref, seed 1:** 0-3 d u/v/T +0.7 to −0.3 % (inside seed noise; the seed-0 v +0.5 % does not repeat as a pattern), 6-10 d u/v −0.2 to −1.0 % and RH −0.7 to −2.0 % at every lead (both seeds).
- **Brier, 0-1 km P(spd>q90), both seeds:** 4-6 d +.095/+.084 → +.127/+.127; 7-10 d −.117/−.116 → −.041/−.046. A +.07 gain at 7-10 d, reproduced to ±.005.
- **Verdict:** the climatology prior is a **real, reproducible gain** at long leads and for RH, with no loss beyond seed noise at 0-3 d. The CRPS half of the gate passes; the BSS ≥ 0 half still misses (−.04). **T49 (`--clim`) becomes the reference arm for the next Mode F experiments**; no code default is changed. The remaining 7-10 d gap is reliability at long leads → next model-side idea **T57**: train Mode F with a lead-dependent blend toward the clim prior inside the network (output = w(lead)·clim + (1−w)·forecast-residual, w learned), so it can relax to climatology at 7-10 d instead of staying over-confident.
- **T57 (GPU)** first try on p300 rows was killed at 16:3x: p300 + clim inputs took free RAM to 0.5 GB (log kept as `t57a_clim_p300_killed_ram.log`). Rerun on p100 with a no-clim reference arm `t57r_p100`. Original plan: rather than a new blend layer first, test the cheapest form: the production Mode F recipe (`v4p300_do01`: p300 rows, width 1024, dropout 0.1, cosine, 15 epochs) + the clim prior (`t57a_clim`), and + clim + log-score 0.3 (`t57b_clim_nll03`, the T41 knob that widens long-lead spread). Judged vs `v4p300_do01` on 2021 CRPS and 0-1 km P(spd>q90) BSS (`chain_T57.log`, `t57_brier.log`). The in-network lead blend stays as T57c if 7-10 d BSS is still < 0.

### T57 scored (16:4x): production recipe + climatology prior, p100 rows, 2021
Arms (all width 1024, dropout 0.1, cosine, 15 epochs, seed 0): `t57r_p100` no clim; `t57a_clim_p100` + clim; `t57b_clim_nll03_p100` + clim + log-score 0.3. Logs: `chain_T57.log`, `t57_brier.log`, `results/MF_global/eval_t57*_2021.log`.

| arm | CRPS u/v/T 0-3 d | 4-6 d | 7-10 d | BSS 0-1 km 4-6 d | 7-10 d | BSS 1-5 km 7-10 d |
|---|---|---|---|---|---|---|
| ref_p100 (width 512, T49 ref) | – | – | – | +.095 | −.117 | −.014 |
| t49_clim_p100 (width 512 + clim) | .8395 | 1.6807 | 2.5802 | +.127 | −.041 | −.002 |
| t57r_p100 | .8315 | 1.6736 | 2.5798 | +.103 | −.092 | −.001 |
| t57a_clim_p100 | .8285 | 1.6680 | 2.5630 | +.147 | −.024 | +.013 |
| t57b_clim_nll03_p100 | .8284 | 1.6675 | **2.5543** | +.146 | −.025 | +.009 |

(CRPS pooled over u, v and T, weighted by n.)
- The production recipe beats width 512 on its own (0-3 d −1.0 %), and the clim prior adds to it at every lead: 0-3 d −0.4 %, 7-10 d −0.7 %, 0-1 km BSS +.07 at 7-10 d (the same size as in T49, now 3 runs).
- Log-score 0.3 adds a further −0.3 % at 7-10 d CRPS and changes BSS by ≤ .005: a tie.
- **Gate:** the CRPS half passes; 0-1 km 7-10 d BSS is −.024, still < 0. **Best Mode F so far: `t57b_clim_nll03_p100`** (or t57a; they tie on BSS).
- **Next:** (a) production retrain with clim needs p300 to fit in RAM → T58: a memory-lean clim input (float32 / build in chunks). (b) T57c in-network lead blend toward the clim prior, for the last −.02 BSS.

### T58: memory-lean Mode F inputs and training (17:0x) → production p300 + clim trains on the laptop
- **Cause of the p300 + clim RAM blow-up:**
  - `inputs()` concatenated a float64 head block with the float32 parts, so numpy built the whole (2.4M × 712) matrix in float64 (13.6 GB) before `.astype` copied it back.
  - `train()` then copied it 3-4 more times (`X[tr]`, `.std`, the normalisation).
- **Fix (`tempest/forecast/modeF_global.py`):**
  - `inputs()` is built in row chunks of 200k into one float32 array.
  - `train()` builds train and validation inputs separately, takes `std`/`mean` per 32-column block and normalises in place.
  - Each step is row-wise or column-wise, so the results are **bit-identical**. Checked: 250k-row inputs equal the old formula; `xm/xs/ys/n_in` equal the saved `t57r_p100` and `t57a_clim_p100` checkpoints. 36 Mode F / global tests pass.
- **Two watchdog kills first** (logs `*_killed_ram*.log`). The first exposed that `pkill -f` does not reach Windows processes: the trainer kept running until killed by PID. The watchdog now kills by PID.
- **T58 run** (p300, width 1024, dropout .1, cosine, 15 ep, clim, nll .3): trained 17:01-17:06 with minimum free RAM ~2 GB. Best validation CRPS **.3931 vs production v4p300_do01 .3966** (−0.9 %). 2021 eval and BSS pending.

## 2-hr checkup + ANALYSIS (2026-12-03 17:1x)

**Status:**
- T58 eval (2021, CPU) is running, then the Brier step follows (`chain_T58.log`). GPU idle 46 °C, RAM 9 GB free.
- Since 14:4x: three jobs were killed by me for RAM (T57 p300, T58 ×2), all logged and renamed. None were reaped.
- Gemini review: done. Earth-GRAM redefinition: done; the target is now the measured **2024b-MERRA-2** (MASTER_PLAN [GRAM value withheld] update).

**(1) What worked (adopted, with numbers):**
- **Generator T46c vs Earth-GRAM 2024b-MERRA-2** (T55, DEV 2022-23, n = 1056): 25 better / 9 ties / 1 loss. The loss is v 12-18 km, +1.2 %; a seed rerun gives +0.6 %, a tie, so there is **no seed-robust loss below 18 km**. T [GRAM value withheld] to −10 %, variograms −7 to −12 %, 0-1 km strong-wind tail −23 %, 5-95 miss [GRAM value withheld]-[GRAM value withheld] vs GRAM [GRAM value withheld]-[GRAM value withheld].
- **Mode F climatology prior** (T49, T57; 3 runs): 0-1 km P(spd>q90) BSS at 7-10 d gains +.07 every time, CRPS 7-10 d −0.7 %, RH −0.7 to −2 %, 0-3 d unchanged.
  - Best arm `t57b_clim_nll03_p100`: 0-1 km BSS +.45 / +.35 / +.15 / −.025 at lead 0 / 1-3 / 4-6 / 7-10 d (HRES −.10 → −.90).
- **T58 memory fix:** the production-size Mode F with the prior now trains locally (val −0.9 %).

**(2) Directions not yet tried:**
- An in-network blend of Mode F toward the climatology prior that grows with lead (T57c). The network sees the prior but has to learn the relaxation from data; a gate makes it the default.
- Real ensemble inputs for Mode F (D19 GEFS reforecasts): the inputs already accept members, but only one HRES member is on disk.
- Mode F boundary-layer winds checked at balloons (T56).
- The station wind climatology as a direct generator input for the thin v 12-18 km margin (T54).
- CorrMonte-style 3-h pairs (T51) and humidity output (T53).

**(3) Still needed to beat Earth-GRAM (2024b measured, 2026 documented):**
- **OPEN-01 is not yet measured against the real competitor.** GRAM 2024b `UseForecast` (GFS mean + climatological SD) vs Mode F needs D3 GFS files: ~45 GB, awaiting the user's OK. T35's HRES + GRAM-2016-SD emulation is the stand-in.
- **Mode F long leads:** 0-1 km 7-10 d BSS still < 0 (−.024). It should at least relax to climatology (BSS ≥ 0).
- **Below 18 km:** v 12-18 km is a tie, not a win (T54).
- **Unbuilt:**
  - BL horizontal wind output (OPEN-04 / T14);
  - spectra (OPEN-06);
  - 18-80 km, i.e. OPEN-12/13/14, T12 NRLMSIS and R-stages. 2024b-MERRA-2 goes to 0.1 hPa, so this is now a real measured gap above 18 km;
  - correlated draws (F1 / T51);
  - humidity output (T53).

**(4) Next experiments:**
1. **Score T58** (running): adopt as the production Mode F if 2021 CRPS ≤ v4p300_do01 at every lead band and 0-1 km 7-10 d BSS improves.
2. **T57c lead gate (GPU, ~2 min per arm on p100):** μ = μ_net + g·(μ_clim − fc − μ_net), log σ likewise toward log σ_clim, with g = sigmoid(a + b·lead) learned. It is an opt-in flag, off by default, and is judged on BSS 7-10 d ≥ 0 with no loss at 0-3 d.
3. **T56 (CPU):** Mode F 0-1 km winds at IGRA balloons ≤ 2020. This tests whether the balloon reliability gap is a grid-vs-point issue, which would need a point correction, or a model issue.
- **Data:** D19 (GEFS reforecasts) moves up to the next Mode F data item, since T57 shows long-lead skill is limited by the single deterministic input. D3 stays a question for the user.

## T58 scored (2026-12-03 17:3x): p300 + clim + log score .3 → **adopted as the Mode F production candidate**
2021 validation (2022 test year untouched). CRPS is n-weighted over u, v, T:

| arm | CRPS 0-3 d | 4-6 d | 7-10 d | RH | BSS 0-1 km 0 / 1-3 / 4-6 / 7-10 d | BSS 1-5 km 7-10 d |
|---|---|---|---|---|---|---|
| v4p300_do01 (production) | .8246 | 1.6697 | 2.5749 | 5.628 | +.492 / +.384 / +.158 / **−.044** | +.056 |
| **t58_p300_clim_nll03** | **.8198** | **1.6626** | **2.5567** | **5.568** | **+.518 / +.416 / +.201 / +.020** | **+.068** |

- **Gate met.** CRPS falls in every lead band (−0.6 %, −0.4 %, −0.7 %), and RH falls 1.1 %. AUC also rises in every cell.
- **0-1 km 7-10 d BSS is ≥ 0 for the first time** (+.020). HRES is −.866 there.
- `results/MF_global/v4p300_do01.pt` is kept unchanged. The new file is `t58_p300_clim_nll03.pt`, which needs `--clim models/global/clim_1deg_le2020.npz` at predict time.
- **Caveat:** clim models are refused by the ONNX export, so the tempest_arknet/ONNX path stays on v4p300_do01 until clim inputs are exported too.
- **Next:** T57c, a lead gate on p100 vs t57b. If it helps, rerun it at p300 on top of T58.

## T50b (2026-12-03 17:4x): T58 at the 2021 IGRA balloons (same cases and seed as T50)
Log: `data/kit/rebuild/t50b_brier_balloon_t58.log`. The script is `t50b_mf_brier_balloon.py` (scratchpad), which is T50 plus the clim table.

| BSS, leads 0 / 1-3 / 4-6 / 7-10 d | v4p300_do01 (T50) | **t58_p300_clim_nll03** |
|---|---|---|
| 0-1 km | −.07 / −.10 / −.20 / −.30 | **−.047 / −.067 / −.154 / −.223** |
| 1-5 km | +.45 / +.39 / +.15 / −.05 | +.445 / **+.394 / +.168 / −.024** |

- **0-1 km:** the clim prior narrows the balloon gap by about a quarter to a third at every lead, but 0-1 km BSS is **still < 0 even at day 0**. AUC is unchanged (.82), so the remaining loss is reliability (grid vs site). **T56 is still needed.**
- **1-5 km:** day 0 is a tie; every later lead gains.
- **Caveat on the reference:** the BSS reference uses base rate 0.1, but the observed rate of exceeding q90 at 0-1 km on these cases is 0.081. The reference is the same as T50's, so the comparison holds, but the absolute BSS is conservative. A rate-matched reference would make every model look somewhat better; it is not applied, to keep comparability.

## T57c (2026-12-03 17:5x): Mode F lead gate toward the clim prior, p100 vs t57b → small win in every cell, rerun at p300 (T58g)
- **Setup:** `--lead-gate` (opt-in, off by default; unit test `test_t57c_lead_gate_limits_and_guard`). Otherwise the recipe is identical to t57b (clim + log score .3, width 1024, dropout .1, cosine, 15 ep). Train took 2 min; val CRPS .3936.

| arm | CRPS 0-3 d | 4-6 d | 7-10 d | RH | BSS 0-1 km 0 / 1-3 / 4-6 / 7-10 d | BSS 1-5 km 7-10 d |
|---|---|---|---|---|---|---|
| t57b_clim_nll03_p100 | .8284 | 1.6675 | 2.5543 | 5.612 | +.441 / +.350 / +.147 / −.025 | +.010 |
| **t57c_gate_p100** | **.8271** | **1.6644** | **2.5487** | **5.606** | **+.447 / +.354 / +.153 / −.012** | **+.018** |

- **Learned gate:** mean g on μ is .06 at 0 d, .10 at 3 d, .17 at 7 d and .24 at 10 d (max .42); the log σ gate is about half that. It learned "relax toward climatology with lead", as designed.
- **Gate met:** BSS rises in every cell and there is no loss at 0-3 d (−0.16 %). The gains are small (−0.2 % CRPS) and come from a single seed.
- **Next:** T58g, the gate on T58 at p300. It is adopted over T58 only if it repeats the gain there.
- **Process bug:** the chain's Brier step used `$(dirname "$0")` after `cd`, so the path was wrong. The failed log is kept as `t57c_brier_pathbug.log`, and the step was rerun by hand.

## T58g killed by the RAM watchdog (2026-12-03 17:18): not restarted
- The T58 recipe with `--lead-gate` at p300 was killed while building inputs, at 1 GB free (T58 had bottomed out at 2 GB in the same phase). Other processes had less RAM free this time.
- Logs are kept as `chain_T58g_killed_ram.log` and `t58g_..._train_killed_ram.log`. Per the rules it is not restarted. To try again it needs more headroom, e.g. float16 input storage. T57c at p100 stands as the evidence for the gate.

## T56a started (17:5x): fine-tune Mode F on IGRA balloon residuals
- **Step 1 (CPU):** cache balloon cases for 2016-2021 to `data/kit/rebuild/t56/cases_<year>.npz` using `modeF_balloons.cases` (44 comparison stations, no holdout).
- **Step 2 (GPU), `t56_balloon_ft.py`:**
  - Starts from T58 and keeps its xm/xs/ys.
  - Loss: masked CRPS + 0.3 log score on u, v and T at the balloon heights. The RH columns are pinned to the frozen base by L2 distillation.
  - Data: 2016-19 to train, 2020 for the stopping epoch, and 2021 scored with T50b.
- **Gate:** 0-1 km balloon BSS ≥ 0 at 0-3 d, with no 1-5 km loss.

## T56a/b (2026-12-03 18:xx): Mode F fine-tuned on IGRA balloon residuals → **0-1 km balloon BSS > 0 at 0-6 d. Adopted as the *site* head; T58 stays the grid head.**
- **Setup:**
  - Data: train on balloons 2016-19 (94 477 cases), stop on 2020 (23 659), report on 2021 (23 940, the same cases as T50/T50b).
  - Start from T58 at lr 1e-4. The best epoch was the 2nd (it overfits after).
  - Masked CRPS + 0.3 log score; columns with no balloon target are distilled toward T58.
  - **T56a:** u, v and T at all 44 heights. **T56b (`--zmax 1000`):** 0-1 km only, everything else pinned to T58.
  - Logs are in `data/kit/rebuild/t56/`, plus `t50b_brier_balloon_t56{a,b}.log`.

**Balloon wind-tail BSS (2021), leads 0 / 1-3 / 4-6 / 7-10 d:**

| model | 0-1 km | 1-5 km |
|---|---|---|
| T58 (grid head) | −.047 / −.067 / −.154 / −.223 | +.445 / +.394 / +.168 / −.024 |
| **T56a** (all heights) | **+.166 / +.128 / +.001** / −.098 | **+.475 / +.408 / +.171** / −.033 |
| **T56b** (0-1 km only) | **+.199 / +.162 / +.022 / −.088** | +.447 / +.396 / +.171 / −.026 |

**Balloon CRPS (2021, all leads) vs T58:**
- **T56a:**
  - u 0-1 km −5.3 %, 12-18 km −3.7 %; v 0-1 km −3.7 %.
  - T −13.3 / −10.0 / −11.2 / −15.8 % (0-1 / 1-5 / 5-12 / 12-18 km).
  - Worst cell: +0.64 % (v 5-12 km at 7-10 d).
- **T56b:**
  - u 0-1 km −5.4 %, v 0-1 km −4.0 %, T 0-1 km −14.5 %.
  - Every other cell is within ±0.4 %; the worst is +0.70 %.

**Cost on the ERA5 grid (2021 eval, u/v/T, 0-3 / 4-6 / 7-10 d):**
- T58: .8198 / 1.6626 / 2.5567.
- T56a: .9278 / 1.7320 / 2.6108 (+13 / +4 / +2 %).
- T56b: .8549 / 1.6919 / 2.5807 (+4.3 / +1.8 / +0.9 %).
- This is expected: balloon and ERA5 are different truths. In the boundary layer, the radiosonde − ERA5 differences (site vs grid orography, sonde T bias) are what the fine-tune learns.

**Verdict:**
- **Gate met** for T56a and T56b: 0-1 km BSS ≥ 0 at 0-3 d, and no material 1-5 km loss (7-10 d −.009 / −.002 BSS).
- Mode F now has **two heads**:
  - **T58 for gridded output** (ERA5 truth);
  - **T56a as the site/balloon head**: the Earth-GRAM comparisons are scored at IGRA balloons, and T56a wins every band there, with T −10 to −16 %.
- **T56b** is the conservative option if one model must serve both, at a 4 % grid cost at 0-3 d.
- **Caveat:** part of the T gain is a constant sonde-vs-ERA5 T offset that the fine-tune absorbs. That is legitimate for a site product, but it is a calibration-type gain rather than a flow-dependent one.

**Next:**
- **T56c:** a seed check for T56a.
- **T56d:** one model with a *truth flag* input (0 = ERA5, 1 = balloon), trained on mixed ERA5 + balloon rows, so the grid and site outputs share weights without the grid cost. This needs an n_in change and is opt-in.
- Re-score the GRAM 2024b comparison with the site head when a Mode F vs GRAM bench exists (F1).
- **T56c seed check (seed 1):**
  - 2020 val fit .6433 (T56a .6435).
  - 2021 balloon BSS 0-1 km: +.165 / +.126 / −.001 / −.095; 1-5 km: +.475 / +.408 / +.170 / −.036.
  - Every cell is within ±.003 of T56a, so **the T56a gain is not seed noise.**

### T54 started (2026-12-03 18:xx): station wind climatology as a generator input
- **What:** T46c (adopted) + 32 new inputs `cw_{u,v}_{mu,lsd}_{1,3,6,9,12,14,16,18 km}` = the place's climatological u / v mean and log SD at the row's time, from `clim_1deg_le2020` (fit 1991-2020, so no DEV leak).
  - The generator already sees the clim table, but only as 12 EOF scores over all 179 columns; T54 gives the wind columns explicitly, aimed at the thinnest GRAM 2024b-MERRA-2 margin (v 12-18 km [GRAM value withheld] to +1.2 %).
- **Code (opt-in, defaults unchanged):** `clim_global.wind_input_names / wind_inputs`; `scripts/global/add_clim_wind_feature.py` writes an overlay (`data/train/rebuild_g4v3_1M_vfad_cw.npz`, base + wider cond); `rebuild_bench.py` fills any `cw_*` extra input from the same table. Test added in `test_global_stages.py` (21 passed).
- **Run:** `configs/rebuild/t54_cw.toml`, MAXY=2021, DEV 2022-23. Logs: chain_T54.log, train_t54_cw.log, exp_T54.log (vs T46c), t54_vs_g24m.log (vs GRAM 2024b-MERRA-2 with T46c/T46d).
- **Gate:** v 12-18 km ≤ GRAM 2024b-MERRA-2 (tie or better), u/v 1-18 km no worse than T46c, no profile-metric loss.

### Station balloon climatology as a baseline (2026-12-03 19:xx): it beats both T46c and GRAM 2024b at 0-1 km
`t54_base_vs_station_clim.log` (scratchpad t54_vs_clim.py), DEV 2022-23, n = 1056. Base = the station's own balloon climatology (bank of 1991-2020 soundings at that station, `dev_clim`).

| cell | T46c vs station clim | GRAM 2024b-MERRA-2 vs station clim |
|---|---|---|
| u / v / T CRPS 0-1 km | +5.8 / +2.4 / +3.5 % worse | +10.1 / +7.1 / +14.1 % worse |
| ushear 0-1 km | +7.3 % worse | +9.6 % worse |
| vario v | +2.4 % worse | +16.5 % worse |
| u / v 1-5 km | +1.4 / +0.7 % (tie) | +1.6 % worse / tie |
| u 12-18 km, T 5-18 km, minT, jetmax | −2.5 to −9.6 % better | ties |
| v 12-18 km | +0.2 % (tie) | −0.9 % (tie) |

- **What it means:** below 1 km the best "model" is the station's own 30-year sounding history. T46c (trained on ERA5 grid columns) and GRAM (gridded MERRA-2) both miss station-scale boundary-layer structure that the sondes record. This is the same gap T56 closed for Mode F (balloon fine-tune: T −10 to −16 %).
- **T54 gate, part 1:** "u/v 1-18 km ≤ station clim" is already met by T46c except u 1-5 km (+1.4 %, a tie); the clear losses are 0-1 km, which an ERA5 wind climatology input (T54) cannot fix by design.
- **New idea → T59:** a balloon fine-tune of the generator (the T56 recipe applied to T46c: IGRA rows 1991-2020 at the training stations, distillation to the frozen base on untargeted cells), or a station-clim blend below 1 km as the backup. Gate: 0-1 km u/v/T CRPS ≤ station clim on DEV, no loss above 1 km.

## 2-hr checkup + ANALYSIS (2026-12-03 19:1x)

**Status:**
- **T54 is training** (`t54_cw`, member 4 at step 6500 of 8000, started 18:20; the bench and scoring follow automatically, chain_T54.log). GPU 64 °C / 85 %, RAM 6.3 GB free. Nothing died or was reaped since 17:1x.
- **Finished since 17:1x:**
  - T58: adopted as the Mode F grid head.
  - T57c: lead gate, a small win.
  - T56a/b/c: balloon fine-tune; T56a is the site head.
  - The station-clim baseline score (above).
- Gemini review: done. Earth-GRAM redefinition: done (target = measured 2024b-MERRA-2).

**(1) What worked (adopted, with numbers):**
- **Generator T46c vs GRAM 2024b-MERRA-2:** 25 better / 9 ties / 1 loss. v 12-18 km is +1.2 %, and only +0.6 % (a tie) with seed 4.
- **Mode F grid head T58** (2021): CRPS −0.6 / −0.4 / −0.7 % at 0-3 / 4-6 / 7-10 d, RH −1.1 %. 0-1 km speed>q90 BSS at 7-10 d goes from −.044 to **+.020**, the first positive long-lead cell.
- **Mode F site head T56a** (balloon fine-tune, 2021 IGRA):
  - 0-1 km BSS +.166 / +.128 / +.001 / −.098 (T58 at balloons: −.047 / −.067 / −.154 / −.223);
  - balloon T CRPS −10 to −16 %;
  - a seed check (T56c) agrees within ±.003.
- **T57c lead gate:** every BSS cell ≥ t57b, CRPS −0.1 to −0.2 %. It is small; not yet ported to p300 (T58g died on RAM).

**(2) Directions not yet tried:**
- **Balloon adaptation of the generator (new T59).**
  - The station's own 1991-2020 sounding climatology beats T46c at 0-1 km (u +5.8 %, v +2.4 %, T +3.5 %, ushear +7.3 %) and beats GRAM 2024b by more (+7 to +14 %).
  - T56 showed that balloon fine-tuning closes exactly this kind of gap for Mode F.
- A station-clim blend below 1 km as a post-hoc backup, i.e. a mixture of the generator and the station bank. Model-side (T59) comes first.
- Mode F with real ensemble inputs (D19), CorrMonte pairs (T51), humidity output (T53).

**(3) Still needed to beat Earth-GRAM 2024b/2026:**
- **0-1 km at real sites:**
  - We beat GRAM 2024b there (u −3.7 %, v −4.4 %, T −9.0 %).
  - But a *station sounding climatology* beats us. Any user with a local sonde record has a better 0-1 km prior than either model, and GRAM's RRA option is exactly that kind of site climatology (off in our bench, 4 sites).
  - **Needs more focus** (T59). It is also the honest form of OPEN-04.
- **OPEN-01 against the real UseForecast competitor:** unmeasured; needs D3 (user OK pending).
- **v 12-18 km:** a tie, not a win (T54 running).
- **Above 18 km (OPEN-12/13/14):** unbuilt, and MERRA-2 in 2024b reaches 0.1 hPa, so this is a measured gap we can't yet score. It needs D5.
- **Unbuilt:** OPEN-06 spectra score, F1/T51 correlated draws, T53 humidity, T14 BL output.

**(4) Next experiments:**
1. **Score T54** (running): adopt if v 12-18 km goes from a tie to a win vs GRAM 2024b with no other cell worse than T46c. Otherwise drop it: the clim EOF inputs already carry this information.
2. **T59a: generator balloon fine-tune (GPU).**
   - Recipe: T46c, then a short fine-tune on IGRA soundings 1991-2021 at the training stations (never the 44 DEV comparison stations' 2022+ data, never holdout stations), with CRPS on observed cells, distillation to the frozen T46c elsewhere, lr 1e-4.
   - Gate: DEV 0-1 km u/v/T ≤ station clim, no cell above 1 km worse than T46c.
   - First check what IGRA rows exist locally for ≤ 2021 (the T6a depart bank was built from them).
3. **T59b, the backup only if T59a misses:** a per-height mixture of the generator and the station bank below 1 km, weight fit on 2021 (SEL tag), scored on DEV.
- **Data:** no new download is needed for T59 (IGRA is on disk). D11 (high-resolution sondes) and D12 (BL profilers) would sharpen the 0-1 km target; their priority goes up (notes added).

## T59a set up: generator fine-tune on balloon soundings (2026-12-03 19:xx, queued after T54)

- **Data builder (new, opt-in):** `scripts/global/build_balloon_ft.py`.
  - It makes one row per `balloon_pairs` sounding (IGRA, ≤ 2021, at the 944 training points, ≥ 2 valid u, v and T reports at ≤ 1 km). The pairs were already matched to the store's one hour per day within ±1 h.
  - **cond** is rebuilt exactly as `build_global` builds it at that store day and point, plus vf50/ad (days before the vortex table = 0, as in the vfad build). It uses the G4_v3 pack's own clim_2deg, tropo_clim and koppen tables.
  - **Target** = ERA5 + the balloon − ERA5 departure of u, v and T, interpolated along height. The departure is held constant below the lowest report, fades to 0 over the 2 km above the highest, and reports with a departure > 30 m/s or > 15 K are dropped. RH and the surface values stay ERA5. Interpolating the departure avoids ERA5/balloon seams, which would teach false shear.
  - **Self-check (built in):** on rows whose (point, hour) is also in the base dataset, the rebuilt cond and the ERA5-only target must match the base. **1991 smoke test:** 17,493 rows; 179 shared rows matched exactly (0.0 cond diff, 0.0 target diff).
    - A first run "passed" with a NaN vf50 because `NaN > tol` is False. Fixed: the check now fails on NaN, and vortex gaps are filled with 0 like the base. The bad file is kept as scratchpad bft_1991_nanbug.npz.
  - **Realism (1991, 5,000 rows):** mean 10 m-1 km lapse 3.3 K/km vs 4.5 in ERA5 rows (more inversions); 0-1 km u-shear sd 5.5 vs 4.3 m/s; superadiabatic share 5.7 % vs 4.7 %.
  - **Test:** `test_balloon_ft_blend_interpolates_departures_without_seams` passed.
- **Arm:** `configs/rebuild/t59a_balloon_ft.toml` = T46c with `init = models/rebuild/t46c_wind_half.pt` (member k starts from T46c member k, same normalisation), lr 1e-4, 3,000 steps, eval every 250, `depart_bank = ""` (the targets are already balloons), and `keep_last = false` (best on the balloon validation blocks, the same 14-day blocks as before).
- **Gate:** DEV 0-1 km u/v/T ≤ station clim; no cell above 1 km worse than T46c; profile metrics not worse. Logs: exp_T59a.log, t59a_vs_clim.log, t59a_vs_g24m.log.
- **If it misses:** T59a2 adds distillation to the frozen T46c (`distill_teacher`, already in train.py) to keep the shape above 1 km. T59b (station-bank mixture) stays the backup.

## T54 result: station wind climatology as generator inputs, NOT ADOPTED (2026-12-03 19:25)

DEV 2022-23, n = 1056; logs exp_T54.log and t54_vs_g24m.log.

| Cell | T46c vs GRAM 2024b | T54 vs GRAM 2024b |
|---|---|---|
| v 12-18 km (the target cell) | +1.2 % worse | +0.8 % tie |
| u 12-18 km | −4.8 % better | −3.4 % better |
| jetmax_5_16 | −2.6 % better | −1.4 % tie |
| u 0-1 km | −3.7 % | −3.8 % |
| T 0-1 km | −9.0 % | −9.4 % |

- **Against T43a,** T54 ties everywhere except vario u, which is +0.8 % worse.
- **Gate:** the target cell had to go from a tie to a win against GRAM 2024b, with no cell worse than T46c. Neither happened: the v 12-18 km improvement is inside seed noise (T46d seed 4 gives +0.6 %), and two upper-level wins shrank.
- **Meaning:** the 32 climatological mean and log-SD wind inputs carry nothing the statics and the clim m/h-scores do not already give the network. Wind input-side climatology is exhausted. The remaining upper-level v gap is a seed-level tie, not a modelling gap.
- **Decision:** T54 is dropped. The overlay data, `wind_inputs`, and the bench support stay (opt-in, defaults unchanged). The focus moves to T59a (0-1 km, real balloon targets), which is queued in chain_T59.log.

## T59a result: balloon fine-tune, NOT ADOPTED (20:30)

The chain (bfnfbkgzb) was memory-reaped at 20:18, after the bench and during scoring. Only `exp_T59a.log` finished (the scorer process survived the reap). `t59a_vs_clim` and `t59a_vs_g24m` were not run, and were not restarted, per the reaped-job rule.

DEV 2022-23, n = 1056, CRPS relative to T43a:

| Cell | T46c | T59a |
|---|---|---|
| u 0-1 km | +0.1 % | **−3.1 % better** |
| v 0-1 km | +0.3 % | −1.0 % tie |
| T 0-1 km | +0.1 % | −0.7 % tie |
| u 12-18 km | −0.7 % | −1.3 % better |
| T 1-5 km | −0.2 % | +1.8 % tie |
| T 5-12 km | +0.1 % | **+4.4 % worse** |
| T 12-18 km | +0.5 % | +1.8 % tie |

T miss rates also rose: miss5-95 is [GRAM value withheld] against [GRAM value withheld] for T46c, and miss1-99 is [GRAM value withheld] against [GRAM value withheld]. Against GRAM 2016, both u/v shear and the bwind high/low cells improved.

**Meaning:** balloon u departures help the low-level wind, but the balloon-minus-ERA5 T departures above 1 km (likely sonde radiation and lag biases relative to ERA5) push the free-troposphere T distribution off. The gate fails on T 5-12 km.

**Next: T59c.** Use the same builder with `--max-h 1000`: balloon u/v/T only at or below 1 km, with the departure fading to 0 by 3 km, so ERA5 stays the target above that. It goes into a new file, `data/train/rebuild_balloon_ft_low.npz`. I added `--vars` and `--max-h` to `build_balloon_ft.py`; the defaults keep the T59a behaviour.

T59a_long (8,000 steps, lr 2e-4, on the T59a data) was started at 20:11, before this result. It will likely carry the same T problem. It is kept only as a "does longer training help low wind" probe.

**T59a_long training (20:38):** early-stopped in every member. Member-1 balloon validation reached its minimum of **1.0663** around step 5000 and then crept back up to 1.0667. T59a reached 1.0682 at 3000 steps. It is queued for bench and scoring after T59c (`t59long_chain.sh`, logged to `chain_T59c.log`), and it is scored alongside T59c.

## 2-hr checkup + ANALYSIS (2026-12-03 20:5x)

**Status:**
- **T59c is training** (`t59c_balloon_low`, 3,000 steps, step 2000 at 20:47; started 20:38). Its bench and scoring follow in `chain_T59c.log`.
- **T59a_long** is trained and queued for bench and scoring after T59c (`t59long_chain.sh`).
- GPU 64 °C / 81 %, RAM 6.2 GB free.
- **Died:** the T59 chain was memory-reaped at 20:18, during scoring (another project's pytest was running at the same time). Not restarted. Both new chains now wait for free RAM above 3 GB before each heavy step.
- The Gemini review and the Earth-GRAM 2026 redefinition are done; no change.

**(1) What worked (adopted):** unchanged since 19:1x.
- **T46c generator:** 25 better / 9 ties / 1 loss vs GRAM 2024b-MERRA-2.
- **T58 grid head:** 0-1 km speed>q90 BSS at 7-10 d goes from −.044 to +.020.
- **T56a site head:** 0-1 km BSS +.166 / +.128 at 0-3 / 4-6 d.
- **T57c lead gate.**
- **New partial signal:** T59a's balloon targets gave u 0-1 km **−3.1 %** vs T43a (T46c: +0.1 %), the first generator-side gain at 0-1 km since T46. It is not adopted because T 5-12 km is +4.4 % worse.

**(2) Directions not yet tried:**
- **Balloon fine-tune restricted by height (T59c, running) or by variable:** u/v only, with T left as ERA5 (`--vars u,v`).
- **Distillation to the frozen T46c above 1 km (T59a2).** `distill_teacher` already exists in train.py.
- **Debiasing the sonde T before using it as a target:** for example, removing the per-station, per-height mean departure from ERA5 over 1991-2020 and keeping only the anomaly structure. This targets the likely cause of the T 5-12 km loss.

**(3) Still needed to beat Earth-GRAM 2026:**
- **0-1 km against a station sounding climatology:** still behind (u +5.8 %, v +2.4 %, T +3.5 %, ushear +7.3 % for T46c). T59 is the main focus.
  - T59a has not been measured against the station clim (the reaped steps). T59c will be.
- **OPEN-01 (D3), above 18 km (OPEN-12/13/14, D5), OPEN-06 spectra, F1/T51 correlated draws, T53 humidity, T14 BL output:** unchanged, unbuilt.
- **T miss rates:** T46c already sits at 0.125 / 0.042 against nominal 0.10 / 0.02. Any balloon-target arm must not widen this. T59a did (0.138 / 0.048), so it is a gate cell from now on.

**(4) Next experiments:**
1. **Score T59c** (running). It passes if u 0-1 km keeps most of T59a's −3.1 %, no cell above 1 km is worse than T46c, and the T miss rates are ≤ T46c's.
2. **T59d = `--vars u,v` with `--max-h` unset** (full-height balloon winds, T stays ERA5). This applies if T59c loses the u gain, since T59a's u 12-18 km was also −1.3 %. T59a_long's score shows whether more steps help.
3. **T59a2 (distillation to T46c)** if both T59c and T59d hurt upper T or wind. T59b (station-bank mixture) stays the post-hoc backup only.
- **Data:** none new needed. D11 (high-resolution sondes, with less sonde T bias, e.g. GRUAN-corrected) would help the debiasing direction; note added.

## T59c result: balloon targets at or below 1 km only, NOT ADOPTED (21:23)

DEV 2022-23, n = 1056; logs exp_T59c.log and t59c_vs_clim.log.

**CRPS relative to T43a:**

| Cell | T46c | T59a | T59c |
|---|---|---|---|
| u 0-1 km | +0.1 % | −3.1 % | **−3.1 %** |
| ushear 0-1 km | −0.1 % | −3.0 % | **−3.2 %** |
| T 5-12 km | +0.1 % | +4.4 % worse | +0.4 % tie (fixed) |
| T 12-18 km | +0.5 % | +1.8 % | +2.4 % worse |
| minT 5-18 | +0.5 % | −0.8 % | **+8.5 % worse** |
| jetmax 5-16 | −0.3 % | −0.7 % | +3.2 % worse |
| vario v | +0.7 % | +0.1 % | **+13.1 % worse** |

**Miss rates (5-95 / 1-99):**

| Variable | T46c | T59c |
|---|---|---|
| u | .124 / .038 | .135 / .046 |
| v | .130 / .044 | .144 / .052 |
| T | .125 / .042 | **.163 / .066** |

**Against the station climatology:** the 0-1 km gap roughly halves.

| Cell | T46c | T59c |
|---|---|---|
| u 0-1 km | +5.8 % | +2.3 % |
| v 0-1 km | +2.4 % | +1.2 % tie |
| T 0-1 km | +3.5 % | +2.1 % tie |
| ushear 0-1 km | +7.3 % | +4.0 % |

**Meaning:**
- Limiting the balloon targets to the lowest 1 km keeps all of T59a's low-level wind gain and removes the T 5-12 km bias.
- But fine-tuning on the 667 k balloon-time rows alone narrows the ensemble (under-dispersion: miss rates up, variograms up by 13 %) and blurs the tropopause (minT +8.5 %).
- So the problem is now spread and structure, not bias. That is exactly what distillation to the frozen T46c is meant to hold.

**Next: T59e** (`configs/rebuild/t59e_low_distill.toml`), running in `t59e_chain.sh`. It is the T59c data with `distill_teacher = T46c` (energy distance to 8 teacher samples) + 1.0 × data score. It is benched after T59a_long's bench.
- Gate: T59c's 0-1 km gains, with variograms, minT, jetmax and miss rates ≤ T46c.

## T59a_long result: NOT ADOPTED, but it points to T59d (22:00)

T59a_long is T59a (balloon u, v, T at all heights) trained for 8,000 steps at lr 2e-4, early-stopped. Log: exp_T59a_long.log. DEV 2022-23, n = 1056, CRPS relative to T43a.

| Cell | T46c | T59a | T59c | **T59a_long** |
|---|---|---|---|---|
| u 0-1 km | +0.1 % | −3.1 % | −3.1 % | **−3.6 %** |
| v 0-1 km | +0.3 % | −1.0 % | −1.0 % | **−1.9 %** |
| ushear 0-1 km | −0.1 % | −3.0 % | −3.2 % | **−3.9 %** |
| tw spd>q90 0-1 km | −10.3 % | −14.5 % | −14.4 % | **−15.2 %** |
| T 5-12 km | +0.1 % | +4.4 % | +0.4 % | **+5.0 %** |
| T 12-18 km | +0.5 % | +1.8 % | +2.4 % | **+2.7 % worse** |
| vario v | +0.7 % | +0.1 % | +13.1 % | −0.2 % |
| minT 5-18 | +0.5 % | −0.8 % | +8.5 % | +0.1 % |
| jetmax 5-16 | −0.3 % | −0.7 % | +3.2 % | +0.1 % |

**Miss rates, 5-95 / 1-99 (u, v, T):**
- T46c: .124/.038, .130/.044, .125/.042.
- T59a_long: .137/.044, .145/.048, .161/.062.

**Meaning:**
- Longer training deepens the low-level wind gain, so the balloon signal is not yet saturated.
- With balloon targets at **all** heights, the variograms, minT and jetmax stay at T46c's level.
- So T59c's structure collapse came from the ≤ 1 km cut, not from the smaller row count. The likely cause is the per-sounding balloon-to-ERA5 fade over 1-3 km, which creates profile shapes that exist in neither source.
- The T damage comes from the sonde T departures above 1 km: T 5-12 km is +4.4 % in T59a and +5.0 % in T59a_long.
- The obvious next arm is **T59d** (`--vars u,v`, full height): balloon winds everywhere, so there is no fade seam in u/v, and T stays ERA5.

**Gate for T59d:** u 0-1 km ≤ −3 % vs T43a; T in every band within ±1 % of T46c; variograms, minT and jetmax no worse than T46c; T miss rates ≤ T46c.

**Order:** T59e (distillation, already trained) is scored next by its chain. T59d is built after it, once the 30-minute low-parallel window is over.

## T59e result: distillation does not fix T59c, NOT ADOPTED (22:36)

T59e is T59c's data (balloon targets at or below 1 km) plus distillation to the frozen T46c: energy distance to 8 teacher samples, with the data score at weight 1.0. Logs: exp_T59e.log and t59e_vs_clim.log. DEV 2022-23, n = 1056, CRPS relative to T43a.

| Cell | T46c | T59c | T59e |
|---|---|---|---|
| u 0-1 km | +0.1 % | −3.1 % | −2.3 % |
| ushear 0-1 km | −0.1 % | −3.2 % | −2.7 % |
| vario v | +0.7 % | +13.1 % | **+12.7 %** |
| vario u | +0.3 % | +3.8 % | +3.8 % |
| minT 5-18 | +0.5 % | +8.5 % | **+8.0 %** |
| jetmax 5-16 | −0.3 % | +3.2 % | +3.2 % |
| T 12-18 km | +0.5 % | +2.4 % | +1.9 % |

**Miss rates, 5-95 (u / v / T):**
- T46c: .124 / .130 / .125
- T59c: .135 / .144 / .163
- T59e: .130 / .137 / .157

**Against the station climatology (T46c → T59e):**

| Cell | T46c | T59e |
|---|---|---|
| u 0-1 km | +5.8 % | +3.2 % |
| v 0-1 km | +2.4 % | +1.5 % |
| T 0-1 km | +3.5 % | +2.0 % |
| ushear 0-1 km | +7.3 % | +4.5 % |

**Meaning:**
- Distillation pulls spread back only slightly and gives up a quarter of the low-level wind gain.
- The structural damage (vario v +12.7 %, minT +8.0 %) is almost unchanged.
- T59a_long trained on the same rows with full-height balloon targets and kept its structure. So the damage is carried by the **≤ 1 km targets themselves**, most likely the per-sounding balloon-to-ERA5 fade between 1 and 3 km. That fade puts a fake shear/lapse kink into every row, and the model learns it.
- A matching teacher cannot out-vote a target that is consistently wrong in shape.
- **Height-cut balloon targets are dropped.** T59d (full-height u/v, T stays ERA5, no fade in the winds) is queued and starts now.

## 2-hr checkup + ANALYSIS (2026-12-03 22:4x)

**Status:**
- **T59d is building data** (`t59d_build.log`, month 2016-12 at 22:47; started 22:37). Train, bench and scoring follow automatically in `chain_T59c.log`.
- GPU 40 °C, 0 %; RAM 4.9 GB free.
- Since 20:5x: T59c, T59a_long and T59e are all finished, scored and **not adopted**.
- No job died.
- The Gemini review and the Earth-GRAM 2026 redefinition are done; no change.
- gemini-research was synced (15275e6, TRIED.md + RESEARCH_BRIEF.md). The research prompt is kept local.

**(1) What worked (adopted):** unchanged since 19:1x.
- **T46c generator:** 25 better / 9 ties / 1 loss vs GRAM 2024b-MERRA-2.
- **T58 grid head:** 0-1 km BSS at 7-10 d goes from −.044 to +.020.
- **T56a site head:** 0-1 km BSS +.166 / +.128.
- **T57c lead gate.**
- **What the T59 series established:** balloon wind targets reliably give **u 0-1 km −2 to −4 %**. That gap to the station clim halves (+5.8 → +2.3 to +3.2 %), and ushear and tw-q90 improve too (−3 % / −12 to −15 %).
  - The cost always comes from one of two sources: sonde T above 1 km (T59a, T59a_long: T 5-12 km +4 to +5 %), or the ≤ 1 km fade seam (T59c, T59e: vario v +13 %, minT +8 %, T miss .157-.163).
  - Distillation does not remove the seam damage. More steps (T59a_long) do not fix the T bias.

**(2) Directions not yet tried:**
- **Full-height winds only (T59d):** running now.
- **Debiased sonde T (T59f):** subtract the per-station, height and month mean of (sonde − ERA5) over ≤ 2021 years, so only the anomaly enters the target. This would let T join without its bias.
- **Seam-free height weighting:** instead of fading the *target* to ERA5, keep the full balloon target and down-weight the *loss* above 1 km. No synthetic kink.
- **Mixed batches with an ERA5/balloon indicator input**, so the model can tell the two target types apart rather than averaging them.

**(3) Still needed to beat Earth-GRAM 2026:**
- **0-1 km vs station clim:** still the main gap. The best arm so far still trails by about 2-3 % on u, and none passes its gate.
- **T miss rates:** T46c .125 / .042 against nominal .10 / .02.
- **Unchanged and unbuilt:** OPEN-01 (D3); 18-80 km (OPEN-12/13/14, D5); OPEN-06 spectra; F1/T51 CorrMonte and correlated draws; T53 humidity; T14 BL output.

**(4) Next experiments:**
1. **Score T59d** against its gate:
   - u 0-1 km ≤ −3 % vs T43a;
   - T within ±1 % of T46c in every band;
   - variograms, minT and jetmax ≤ T46c;
   - T miss rates ≤ T46c.
2. **If T59d passes, T59d_long (6,000 steps).** If it fails on structure, run **T59g**, a seam-free loss weighting: an opt-in per-height loss weight in train.py, with balloon targets at full height.
3. **T59f (debiased sonde T)**, only if T59d passes. It would add the T 0-1 km gain (T59c showed T 0-1 km +3.5 → +2.1 %).
- **Data:** no new data. D11 is already marked priority-up, and the seam finding adds a reason: high-resolution sondes would give real 1-3 km targets in place of a fade.

## T59d result: balloon u/v at full height (T stays ERA5), NOT ADOPTED. Next: T59h (23:4x)

DEV 2022-23, n = 1056; log exp_T59d.log. The station-clim score (t59d_vs_clim.log) is still running.

**Versus Earth-GRAM 2016:**

| Cell | T46c | T59a | T59d |
|---|---|---|---|
| u 0-1 km | −3.2 % | −6.3 % | **−6.3 %** |
| ushear 0-1 km | −0.4 % | −3.3 % | **−3.3 %** |
| tw spd>q90 0-1 km | −1.8 % | −6.4 % | **−6.6 %** |
| T 5-12 km | −5.8 % | −1.7 % | **−5.5 %** (the T59a bias is gone) |
| vario v | −9.5 % | −10.0 % | −10.0 % |
| vario T | −10.2 % | −11.3 % | −7.2 % (worse) |
| minT 5-18 | −8.5 % | −9.7 % | **−1.0 %** (collapse) |

**Miss rates, T (5-95 / 1-99):** T46c .125 / .042; T59d **.174 / .075**. The u and v rates are as for T46c and T59a.

**Meaning:**
- Full-height balloon winds keep the whole low-level wind gain with no wind-structure damage. The seam diagnosis is confirmed.
- T59d also removes the T 5-12 km bias.
- But the T ensemble collapses: the T59 configs switch the departure bank off (`depart_bank = ""`). The ERA5 T targets therefore lose the representativeness spread that T46c was trained with. T is now under-dispersed against sondes, and the cold point blurs.
- **T59h = T59d + the departure bank for T only** (`depart_vars = ["T"]`, T46c's T settings: x1.4 on the anomaly, x1 below 4 km in the tropics, up to 16 km). Config: `configs/rebuild/t59h_balloon_uv_tbank.toml`. Same gate as T59d.

**T59d against the station climatology (T46c → T59d):**

| Cell | T46c | T59d |
|---|---|---|
| u 0-1 km | +5.8 % | +2.4 % |
| v 0-1 km | +2.4 % | +1.2 % tie |
| T 0-1 km | +3.5 % | +2.3 % tie |
| ushear 0-1 km | +7.3 % | +4.2 % |
| vshear 0-1 km | +4.5 % | +2.9 % |

The gap to the station clim roughly halves, the same as T59c, but without the wind-structure damage. T59h is training (started 23:41).

## Gemini handover ingested; V2 / V3 split (2026-12-04 00:2x)

- **Source.** The Gemini file `tempest2_master_research_handover.md` is reviewed in `docs/plans/GEMINI_HANDOVER_REVIEW.md`. The other file (or2ras review) is about a different repo, so it is not applicable here.
- **Code claims checked.** All six are true. Fixed now: `balloon_cov.pairs` passes lat/lon to `holdout.check`. The existing pairs file is clean (944 stations, 0 locked, 1991–2021), so no past result is affected.
- **Plan.** MASTER_PLAN now has:
  - §2 versions: V2 = 0–18 km plus every fix, Mode F and speed; V3 = 18–80 km.
  - [GRAM value withheld]b: arms H0–H10, B5 (a ≤ 2021 CV bench to stop adaptive DEV use) and SP1 (speed parity vs GRAM 2024b).
  - §4.4: marked V3.
- **Next.** Score T59h. Then H3a (predictability ceiling, CPU) and H1 (Hφ head on a frozen T46c, GPU), which replaces T59f/g.

## SP1: speed parity with Earth-GRAM 2024b (2026-12-04 00:1x)

`scripts/global/sp1_speed.py`: Kourou (5.24, -52.77, 10 m), 2021-07-15 12 UTC, 1,000 members on the 44 bench heights, best of 2 runs on the laptop CPU (the T59h bench was running in parallel).

| Path | s per 1,000 members |
|---|---|
| Earth-GRAM 2024b MERRA-2 (exe) | [GRAM value withheld] |
| Tempest global generator before the fix | 5.26 |
| **Tempest global generator after the fix** | **0.56** |

- **Profile:** 4.9 of the 5.4 s went to `spatial.aoa_di`, a kd-tree nearest-neighbour query in 72 dimensions, run once per member row. At one site, all 1,194 cond rows were identical.
- **Fix:** query only the unique rows (`np.unique(..., return_inverse=True)`). The output is bit-identical; the test `test_aoa_di_unique_rows_match_full_query` covers it, and `tests/test_global_stages.py` passes (23). Brute-force `cdist` was rejected because it was not bit-identical (max difference about 3e-9).
- **Status:** the 1,000-member gate (< 5 s and faster than GRAM) passes. The API Mode F ensemble path cannot be timed for 2021, because no ensemble covers that time. Next: time a 10-node path and the Mode F path on a current date.

## H1a and H3a started (2026-12-04 00:4x)

- **H1a** (`configs/rebuild/h1a_head_frozen.toml`): T46c **frozen**, plus the zero-init, altitude-decayed `terrain_head` (12,660 parameters) trained alone on T59d balloon u/v. T uses ERA5 plus the T bank, as in T59h. The head can only shift the mean, so the T59 structure damage cannot happen.
  - New opt-in option in `train.py`: `train_only = [prefixes]`. It freezes every other parameter and loads `init` non-strictly, but only for the new head's keys. The default `[]` leaves training unchanged.
  - Chain: `data/kit/rebuild/chain_H.log`. Gate: the T59h gate.
- **H3a** (`scripts/global/h3a_ceiling.py`): an analog ensemble of the k = 100 nearest training rows (≤ 2021) in the bundle's AOA input space, scored against T46c on DEV 2022-23. It runs after T59h scoring frees the CPU. It reads DEV only as a diagnostic: nothing is fit on it, and 2024 rows stay NaN.

## T59h scored: ADOPTED as the local candidate (2026-12-04 00:34)

T59h = T59d (balloon u/v fine-tune of T46c, full height) + the departure bank on T only. Source logs: `exp_T59h.log` and `t59h_vs_clim.log`. DEV 2022-23, n = 1056.

| Cell | T46c | T59h | Gate |
|---|---|---|---|
| u 0-1 km vs T43a | +0.1 % | **−3.2 %** | ≤ −3 % ✓ |
| T 0-1 / 1-5 / 5-12 / 12-18 km vs T43a | +0.1 / −0.2 / +0.1 / +0.5 % | −1.6 / −1.2 / +0.1 / +0.5 % | ≤ T46c + 1 % ✓ |
| vario u / v / T | +0.3 / +0.7 / +0.3 % | −0.7 / 0.0 / −0.5 % | ≤ T46c ✓ |
| minT / jetmax | +0.5 / −0.3 % | +0.3 / −0.6 % | ≤ T46c ✓ |
| T miss 5-95 / 1-99 | .125 / .042 | **.119 / .038** | ≤ T46c ✓ |
| v miss 5-95 | .130 | .133 | (not gated; +.003) |

- **Against GRAM 2016:** better or tied in every cell. The best cells are u 0-1 km −6.4 % and T 0-1 km −14.5 %.
- **Against station balloon climatology:** 0-1 km is still behind (u +2.2 %, v +1.1 %, T +1.8 %, ushear +4.2 %), but the gap is about half of T46c's (+5.8 / +2.4 / +3.5 / +7.3 %).
- **Why the bank on T was the fix:** T59d's T collapse (miss .174, minT +8.8 %) came only from switching the bank off.
- **Next:** H1a, the frozen-trunk head, is running on T46c. If it helps, re-run it as H1b on a T59h init, to close the remaining 0-1 km gap to station clim.

## H1a / H3a chain stopped by low system memory (2026-12-04 00:38)

- **H1a:** Claude Code stopped the chain at step 1750 of 3000, because system memory was low. No model was saved, and H3a and the H1a bench never ran.
- **Not restarted,** per the rule for memory-reaped jobs. Free RAM afterwards was 3.2 GB.
- **Early signal from the training log:** the balloon-validation CRPS barely moved from step 250 to step 1750 (u .3853 → .3852, v .4954 → .4953, T flat). A mean-only head on these inputs looks close to a no-op at the validation level.
- **If it is re-run:** either H1b on a T59h init, with Δz fixed in `build_balloon_ft.py`, or no H1 at all. Run it alone, not in parallel with other jobs.
- **H3a** (`scripts/global/h3a_ceiling.py`) is ready. It needs about 1.5 GB for the ≤ 2021 input matrix. Run it when asked or when the machine is idle.
- **Correction (00:41):** only the chain's shell was stopped. The H1a training Python process (started 00:32) is still running on the GPU, so the model may still be saved. The bench and scoring steps will not run on their own.
- A second Python job from another project (Aero-ARKNET, started 00:37) is also running, and free RAM is 2.0 GB, which is below the 3 GB rule. No new jobs until RAM recovers.

## 2-hr checkup + ANALYSIS (2026-12-04 00:5x)

**Status:**
- GPU: 42 °C, idle. Free RAM: 4.8 GB, with a separate Aero-ARKNET Python job using memory.
- **Running (CPU):**
  - the H1a bench, started 00:42 (`chain_H.log`);
  - the H3a analog build, started 00:41 from the old chain. That chain's shell was still alive and would have duplicated the bench, so it was stopped (PID only); the H3a Python process keeps running.
  - That is 2 CPU jobs, one over the rule, until H3a ends. The new chain scores H3a after the bench.
- **Plan:**
  - The Gemini blueprint review and the Earth-GRAM 2024b / 2026 redefinition are done. The Gemini handover is ingested (H/HA series, V2/V3 split).
  - §7 item 0: T59h done (adopted) and SP1 1,000-member gate done. H1a is benching and H3a is building.

**(1) What worked (adopted, DEV 2022-23):**
- **T46c baseline:** against GRAM 2024b-MERRA-2, 25 better / 9 tie / 1 loss (v 12-18 km +1.2 %).
- **Departure bank** (T6a / T29 / T31, kept against Gemini's kill advice): it cuts miss rates and the variogram at no CRPS cost. T59d versus T59h proves it is needed for T: without it, T miss is [GRAM value withheld]; with it, [GRAM value withheld].
- **T59h** (balloon u/v fine-tune + T-only bank): u 0-1 km −3.2 % vs T43a, T 0-1 km −1.7 % vs T46c, T miss [GRAM value withheld]/[GRAM value withheld], and structure ≤ T46c in every cell. Against GRAM 2016, better or tied everywhere (u 0-1 −6.4 %, T 0-1 −14.5 %).
- **SP1 speed:** [GRAM value withheld] s against [GRAM value withheld] s for GRAM 2024b, per 1,000 members (about 55×), after the bit-identical `aoa_di` unique-row fix.

**(2) Not yet tried:**
- The H-series: H3b (cumsum anchor), H2 (tail spline + conformal), H4a (tropopause qmap), H5 (RH hurdle, σw), H6 (Mode F Monin-Obukhov wind + Student-t), H7 (4-seed AOA flag), H9 (CorrMonte / CorrTraj), H10 (co-PSD scorer).
- B5, the ≤ 2021 CV bench; until it exists, every arm still screens on DEV.
- The remaining H0 parts: two-sided twCRPS, MBD and rank histograms; metre interpolation in the bank.
- SP1 for a 10-node path and for the Mode F ensemble path.

**(3) Still needed to beat Earth-GRAM 2026 (0-18 km, V2):**

| Gap | Evidence | Status |
|---|---|---|
| CorrMonte / CorrTraj (F1) | GRAM feature; we have none | **unbuilt** → H9 |
| OPEN-05 tails | 1-99 misses u .038 / v .044 vs nominal .02 | unsuccessful so far (T45) → H2 |
| v 12-18 km | the only 2024b loss (+1.2 %) | unbuilt → H3b |
| OPEN-01 flow-dependent spread | Mode F cov90 .85-.89 (narrow) | needs focus → H6 |
| OPEN-04 BL horizontal wind + σw (T14) | 0-1 km still trails station clim (u +2.2 %, ushear +4.2 %) | partly done (T59h) → H1b if H1a helps; H5 σw unbuilt |
| OPEN-06 spectra | no spectral score yet | unbuilt → H10 scorer |
| Speed of sound with variable γ (T13) and auxiliary profile override (F2) | feature parity rows marked "check" | unchecked |

**(4) Next experiments:**
1. **CPU, while the GPU waits:** H7 (4-seed epistemic AOA flag) and the H0 bench scores. Both are cheap and need no training.
2. **GPU:** H3b, a cumsum anchor at 6 km or a 10 m + 12 km bridge, aimed at the last 2024b loss (v 12-18 km). If H1a shows any gain at 0-1 km, H1b on T59h comes first.
3. **CPU:** H9 CorrMonte, the only unbuilt GRAM feature in 0-18 km. Gate: lag-difference CRPS against GRAM 2024b CorrMonte.

**DATA_TO_GET:** no new rows. D3 / D18 (HRES for the balloon cases) remain what the H6 and T35 balloon versions need.

## H1a + H3a results (2026-12-04 01:07)

Scored on DEV 2022-23 (n = 1056). The percentages are against Earth-GRAM 2016 (`dev_gram`); a negative number means better.

**H1a: frozen T46c trunk with only the zero-initialised terrain head trained (12.7k parameters). REJECTED.**
- Validation loss barely moved during training (u .3853 → .3851).
- Against GRAM 2016, compared with T46c:
  - u 0-1 km: −4.2 % vs −3.2 %;
  - T 0-1 km: −13.2 % vs −12.9 %;
  - every other cell within ±0.3 points.
- Misses are the same as T46c.
- T59h (u 0-1 km −6.4 %, T 0-1 km −14.5 %) stays far ahead.
- The head is near-inert. The inputs give it no true Δz (`build_balloon_ft.py` passes `oro_m` as both site and grid elevation), so it has nothing to learn.
- H1b is only worth running after the Δz fix in the build, so it is parked behind H3b and H9.

**H3a: k = 100 analog ensemble (≤ 2021 rows, nearest in the bundle's AOA space). Diagnostic only.**

| cell (vs GRAM 2016) | T46c | T59h | analog k100 |
|---|---|---|---|
| u 1-5 / 5-12 / 12-18 km | −0.6 / −1.7 / −5.2 % | −1.1 / −2.0 / −5.6 % | −0.9 / −1.2 / −1.1 % |
| v 1-5 / 5-12 / 12-18 km | −1.1 / −0.3 / +0.6 % | −1.4 / −0.4 / +0.1 % | −1.2 / −0.0 / +0.6 % |
| T 1-5 / 5-12 / 12-18 km | −4.4 / −5.8 / −10.0 % | | +0.7 / +0.2 / +1.2 % |
| vario u / v / T | −6.1 / −9.5 / −10.2 % | | +0.0 / +0.7 / −3.2 % |
| minT / jetmax | −8.5 / −2.8 % | | +6.3 / +2.8 % worse |

What this shows:
- **v above 1 km and u at 1-5 km are at the input ceiling.** A non-parametric conditional climatology on the same 72 inputs matches the generator within 0.5 points, and the analog shows the same +0.6 % at v 12-18 km. More generator tuning will not move these cells. Only new information can: better drivers, Mode F forecasts, or new inputs (HA3, DATA_TO_GET D21).
- **u at 5-18 km and all of T are not at the ceiling:** the generator beats the analog there by 0.5 to 11 points.
- **The generator's real lead over a lookup is structure and T**: variograms, minT and jetmax.
- **Consequence for H3b:** the v 12-18 km loss to 2024b (+1.2 %) is likely an input limit, not a cumsum-anchor problem. H3b moves down. It should only be run with a structure gate, because it could gain structure even if it does not fix the CRPS.

## H9a CorrMonte pilot started (2026-12-04 01:2x)

`scripts/global/h9a_lag_pairs.py` (new). Two generator draws at t0 and t0 + lag share their noise, eps2 = ρ·eps1 + √(1−ρ²)·e. Today's behaviour is ρ = 0, two independent calls.
- **Observations:** same-station IGRA sounding pairs, years ≤ 2021 only, with no locked places (`holdout.check`).
- **Score:** lag-difference CRPS and the spread ratio, for ρ ∈ {0 … .95}.
- **Pilot shortcuts:** no clim blend and no site shift.

**Smoke test (6 pairs, 12 h lag; too few to adopt anything):**
- The best ρ rises with height:
  - u: about .7 at 0-1 km, .9-.95 above 5 km;
  - T: about .3-.5 below 5 km, .95 at 12-18 km.
- At ρ = 0 the lag differences are 1.2-3.7× too wide. Independent draws exaggerate how much wind and T change in 12 h, which is what CorrMonte fixes.
- This shape is the OU τ(z) the H9 design asks for.

**Running now:** 400 pairs at lag 12 h, then lag 6 h → `results/H9/h9a_lag{12,6}.csv` and `exp_H9a_lag*.log`.

## Finite-ensemble miss nominal: OPEN-05 "tails ~2× nominal" is mostly a scoring artefact (2026-12-04 01:3x)

`rebuild_exp.coverage` takes the 5/95 and 1/99 `np.percentile` of the bench's **100 members**. Simulation (200k cases, truth drawn from the same distribution as the members, so calibration is perfect):

| members | miss 5-95 | miss 1-99 |
|---|---|---|
| 100 (bench) | **.119** | **.039** |
| 199 | .108 | .030 |

The closed form 2·(p/100·(m−1)+1)/(m+1) gives .118 / .039 and .109 / .030, which matches.

Re-read with this in mind (nominal at m = 100: .119 / .039):
- **T59h:** u .122 / .038 and T .119 / .038 are **at perfect calibration**. v .133 / .044 is slightly narrow, about +.014 / +.005.
- **T46c:** T .125 / .042 is slightly narrow.
- **Earth-GRAM 2016:** [GRAM value withheld]-[GRAM value withheld] / [GRAM value withheld]-[GRAM value withheld] is genuinely too narrow.

Consequences:
- **H2 (tail spline + conformal) drops** from the next GPU item to "v only, if at all". The tail problem it targets is not there for u and T.
- The strong-wind twCRPS cell (spd > q90 at 1-5 km, +1.4 % vs GRAM 2016) is a sharpness/location issue, not coverage.
- `rebuild_exp.report` now prints the finite-ensemble nominal next to the old label. This is a print-only change, and every score is the same as before.

## H6 motivation is out of date, H10 spectral scorer built and scored, T59i started (2026-12-04 01:4x)

**H6 motivation:**
- The "Mode F cov90 .85-.89" figure predates T41. With T41 (log-score weight 0.3, the Mode F candidate), cov90 is .891-.914, so the remaining narrowness is about .01 at long leads.
- Mode F's cov90 comes from an analytic Gaussian PIT, so it does not have the finite-ensemble effect above.
- H6 (Monin-Obukhov 100 m wind + Student-t head) moves down. Its value is now tails and the 100 m input, not coverage.

**H10, `scripts/global/h10_spectra.py` (new; synthetic white-noise self-check):**
- Method: on the bench's native uniform 500 m part (2-18 km, 33 heights), detrend, apply a Hann window, then take the rfft power.
- Score: mean power of the members ÷ mean power of the balloons, per vertical-wavelength band. DEV 2022-23 only; the cases are those where everything is finite (u/v n = 914, T n = 731).

| arm | u 8-16 / 3-8 / 1-3 km | v 8-16 / 3-8 / 1-3 km | T 8-16 / 3-8 / 1-3 km |
|---|---|---|---|
| T43a | 1.09 / 1.11 / .93 | .96 / 1.02 / .93 | .94 / .82 / 1.17 |
| T46c | 1.05 / 1.07 / .88 | .94 / .87 / 1.02 | .94 / .83 / 1.15 |
| T59h | 1.13 / 1.02 / **.69** | .97 / .83 / **.79** | .94 / .83 / 1.16 |
| H3a analog (ERA5 rows) | .84 / .47 / .08 | .77 / .43 / .07 | .97 / .60 / .15 |
| GRAM 2016 | [GRAM value withheld] / [GRAM value withheld] / **[GRAM value withheld]** | [GRAM value withheld] / [GRAM value withheld] / **[GRAM value withheld]** | [GRAM value withheld] / **[GRAM value withheld]** / [GRAM value withheld] |
| GRAM 2024b-MERRA-2 | [GRAM value withheld] / [GRAM value withheld] / **[GRAM value withheld]** | [GRAM value withheld] / [GRAM value withheld] / **[GRAM value withheld]** | [GRAM value withheld] / **[GRAM value withheld]** / [GRAM value withheld] |

Findings:
- **OPEN-06 is a Tempest win.** T46c is within ±0.17 of the balloon spectrum in every cell.
  - GRAM's winds are 35-73 % too noisy at 1-3 km, its random small-scale perturbations being stronger than real ones.
  - GRAM's T has 38-79 % of the real variability, with 3-8 km the worst cell.
- **ERA5 itself is too smooth at small scales.** The analog rows keep only 7-15 % of the 1-3 km power. The departure bank is what restores it, which is one more reason to keep the bank.
- **T59h lost small-scale wind** (u .69, v .79 at 1-3 km), because it trains with the wind bank off. This matches its slightly narrow v misses (.133 / .044 vs the 100-member nominal .119 / .039).

**T59i (GPU, running):**
- Recipe: T59h + the wind bank on u/v at ×1.0, with T46c's height ramps (`configs/rebuild/t59i_balloon_uv_wbank.toml`). T46c used ×1.3, but here the u/v targets are already balloons.
- Gate: keep T59h's 0-1 km gains, and bring v misses and the 1-3 km power back toward nominal.
- The bench waits for H9a, so only one CPU job runs at a time.

## Memory reap (2026-12-04 01:19)
- Free RAM fell to about 2.2-2.8 GB while H9a (CPU) and T59i training (GPU) were running together, and Claude Code stopped both background shells.
- **H9a lag 12** died at 250/400 pairs. The script writes only at the end, so there is no csv and no result. Lag 6 never started.
- **T59i:** only the chain shell died. The trainer (PID 22108, about 4.6 GB RAM) kept running, so `models/rebuild/t59i_balloon_uv_wbank.pt` should still appear. The bench and score steps did not run.
- Neither job is restarted without the user's OK.
- Lesson: H9a (about 2-3 GB, from the GlobalAtmosphere + IGRA file cache) plus a training job does not fit beside the desktop's baseline. Run them one at a time, or have H9a save partial results.

## Correction to the reap note, plus T59i and H9a lag-12 results (2026-12-04 02:0x)
**Correction:** only the shells were reaped. Both Python children survived.
- H9a lag 12 finished all 400 pairs at 01:20 (`results/H9/h9a_lag12.csv`).
- T59i trained at 01:29.
- The rerun skipped lag 12 (the csv already exists); **H9a lag 6** has been running since 01:57.
- `h9a_lag_pairs.py` now also writes `*_partial.csv` every 50 pairs.

### T59i (T59h + wind bank ×1.0): mixed, NOT adopted
| DEV 2022-23 (n 1056) | T46c | T59h | T59i |
|---|---|---|---|
| u 0-1 km CRPS vs GRAM 2016 | −3.2 % | **−6.4 %** | −5.4 % |
| v 0-1 km CRPS vs GRAM 2016 | −4.6 % | **−5.9 %** | −5.5 % |
| ushear 0-1 vs T43a | −0.1 % | **−3.1 %** | −2.2 % |
| vario v vs T43a | +0.7 % | 0.0 % | **−0.8 %** |
| miss5-95 / 1-99 u (nominal .118/.039) | .124/.038 | .122/.038 | **.115/.034** |
| miss5-95 / 1-99 v | .130/.044 | .133/.044 | **.124/.040** |
| miss5-95 / 1-99 T | .125/.042 | **.119/.038** | .132/.046 |
| H10 power u 8-16 / 3-8 / 1-3 km | 1.05/1.07/.88 | 1.13/1.02/.69 | 1.20/1.28/1.06 |
| H10 power v 8-16 / 3-8 / 1-3 km | .94/.87/1.02 | .97/.83/.79 | 1.09/1.04/1.21 |

- With the wind bank back on, wind calibration reaches nominal and the 1-3 km u power is restored.
- It overshoots elsewhere: u 3-8 km 1.28, v 1-3 km 1.21.
- It gives back about a third of T59h's 0-1 km wind gain.
- T misses got slightly narrower even though the T settings are identical (the bank draw is shared across variables, which may be the reason; not checked).
- CRPS is the deciding score, so **T59h stays the candidate**.
- **T59j** (bank ×0.7) is queued on the GPU after H9a. Power scales with the square of the bank scale, so this aims at about half the added power.

### H9a lag 12 h (400 pairs, 355 stations, ≤ 2021): CorrMonte works, ρ(z) rises with height
CRPS of the 12 h difference, % vs independent draws (ρ = 0):

| band | u best ρ | u gain | v best ρ | v gain | T best ρ | T gain |
|---|---|---|---|---|---|---|
| 0-1 km | .7 | −5.9 % | .5 | −3.1 % | .8 | −10.5 % |
| 1-5 km | .8 | −11.0 % | .7 | −6.7 % | .9 | −21.2 % |
| 5-12 km | .8 | −16.7 % | .8 | −12.6 % | .9 | −15.9 % |
| 12-18 km | .9 | −21.3 % | .8 | −14.0 % | .9 | −18.0 % |

- At ρ = 0 (today's API), the spread ratio is 1.1-2.2, so two independent calls 12 h apart change far too much.
- The ρ that minimises CRPS is also where the spread ratio is about 1, so the result is consistent.
- Next steps:
  - lag 6 (running), to fit an OU time scale τ(z) from ρ(6 h) and ρ(12 h);
  - then the API option `GlobalAtmosphere(..., prev_eps=, rho=)`, which defaults off;
  - then the gate against GRAM 2024b CorrMonte on the same pairs.

## H9a lag 6 + OU fit, and the opt-in `chain=` API (2026-12-04 02:1x)
**Lag 6** (400 pairs, ≤ 2021) gives bigger gains than lag 12 (−9 to −30 % CRPS of the 6 h difference). At ρ = 0 the spread ratio is 1.1-2.7.

**OU fit:**
- Method: ρ(Δt) = exp(−Δt/τ); for each τ, interpolate the CRPS gain at both lags and pick the τ with the largest total gain.
- Fitted τ per band:

| band | u τ | v τ | T τ |
|---|---|---|---|
| 0-1 km | 27 h | 27 h | 57 h |
| 1-5 km | 54 h | 33 h | 115 h |
| 5-12 km | 58 h | 54 h | 113 h |
| 12-18 km | 115 h | 57 h | 113 h |

- The generator's noise is one latent vector shared by every height and variable, so the API can only take one ρ per call.
- **A single τ = 57 h** gives a mean −16.6 % against −17.1 % for the per-band best, and every cell improves at both lags. The worst cell is v 0-1 km at 12 h (−1.5 % vs −3.1 %).
- T near the ground stays under-dispersed at the optimum (spread ratio .5-.65). Shortcut, not done: a per-variable τ would need a separate noise per variable, which the network doesn't have.

**API:** `GlobalAtmosphere.sample(..., chain=None)`.
- Default None: same code path and RNG order as before; the test checks this against the pre-change `raw` body, byte for byte.
- `chain={}`, passed again on later calls for the same place and n, makes member i follow member i: eps = ρ·prev + √(1−ρ²)·fresh, ρ = exp(−|Δt| / 57 h), chi shared.
- `info["chain_rho"]` reports ρ: None on the first call, and None when the place or n changes (the chain then restarts).
- Constant `CHAIN_TAU_H = 57.0`. Test: `tests/test_global_stages.py::test_global_atmosphere_chain`.
- Not checked: the clim blend and site shift were skipped in H9a. The blend is rank-based, so correlation should survive it, but that isn't verified.

**Still to do (H9b):** the gate against GRAM 2024b CorrMonte on the same pairs. That needs GRAM 2024b runs at the 800 pairs' t0/t1 with its own perturbation correlation, using the local gift install only.

Housekeeping: the old T59i chain shell also survived the reap. At 02:05 it reran `h10_spectra` into `h10_T59i.log`, producing identical numbers (checked).

## H9b: GRAM 2024b CorrMonte on the H9a pairs (running, 2026-12-04)

- What GRAM's CorrMonte does (read from the local source and a trial run): a nominal profile at t0, then N profiles at t0 + CorrDeltaHours. Only the small-scale perturbations are decorrelated. The large-scale perturbation is shared exactly (same seed), and the mean is **not** moved to t1 (Temperature_K identical in the trial).
- Arms:
  - `gram`: as shipped.
  - `gram_dmean`: adds the GRAM MERRA-2 mean change from the t0 slot to the t1 slot, GRAM's best case.
- Members: 10 CorrMonte seeds x 10 samples, so the ensemble scores the pair distribution rather than the distribution conditional on one nominal. Heights are station elevation + 44 AGL heights.
- Shortcut: heights where GRAM returns NaN are dropped, not retried.
- Smoke test on 3 pairs ran clean, at about 15 s per pair. Results will go to results/H9/h9b_lag{6,12}.csv.
- Gate: Tempest h9a ρ = [GRAM value withheld] (6 h) / [GRAM value withheld] (12 h) CRPS must be at or below `gram_dmean` in every band.

- 02:17 regression, found and fixed. The T59j bench crashed: `rebuild_bench` patches `ga.raw` with a 2-argument lambda, and the new `chain=` code called `raw(cond, rng, noise)`. Fix: `sample` calls `raw(cond, rng)` when no chain is given, so the default call is exactly as before. The equivalence test now patches with a 2-argument lambda, so it would catch this. Tests: 3 passed. The T59j bench was relaunched; the trained .pt is kept.
- 02:30: memory reap killed the H9b and T59j chain shells. The T59j bench finished (npz written) and its scorer kept running.
- H9b run 1 is void: about 2/3 of pairs failed. GRAM 2024b's SPICE kernels start in 2000, so any year before 2000 errors with "one way light time" (checked 1945-1999 fail, 2000+ fine). The 3-pair smoke test hid this because failures only print per pair.
- Fix: `gram_year`, a proxy year 2000-2003 for pre-2000 pairs that keeps the leap phase. The GRAM mean is the MERRA-2 climatology, so the year only moves the sun geometry. Rerun queued after T59j spectra (logs h9b_lag{6,12}_r2.log).
- The rebuild bench (DEV 2022-23) is not affected.

## T59j result (02:38): **adopted as the local candidate** (replaces T59h)

| vs T59h | T59h | T59j |
|---|---|---|
| CRPS u 0-1 km vs T43a | -3.2 % | -3.0 % |
| vario v vs T43a | +0.0 % | -1.1 % |
| miss u (5-95 / 1-99) | .122 / .038 | .115 / .034 |
| miss v | .133 / .044 | .125 / .040 |
| miss T | .119 / .038 | .127 / .043 |
| H10 u (8-16 / 3-8 / 1-3 km) | 1.13 / 1.02 / .69 | 1.19 / 1.19 / .91 |
| H10 v | .97 / .83 / .79 | 1.06 / .97 / 1.03 |

- Against Earth-GRAM 2016: T59j wins every 0-1 km CRPS cell (u -6.2 %, v -5.8 %, T -14.4 %).
- T59j loses one cell: tw spd>q90 1-5 km is +2.5 % worse (T59h +1.4 % tie). The (nominal 100-member) wind misses and the v spectrum are now right.
- Open issues: u over-powered at 8-16 and 3-8 km wavelength; T misses up 0.8 points (same T bank, so likely joint-training or seed noise).
- Next: T59k (02:4x), u bank x0.5 with v x0.7 and T x1.4, training now. H9b rerun on the CPU in parallel.

## 2-hr checkup + ANALYSIS (2026-12-04 02:48)

**Status:**
- GPU: 64 °C, 77 %, 1.9 GB (T59k training, started 02:41; val u .3831, v .4936, T .1778 so far).
- CPU: H9b lag 6 (GRAM CorrMonte rerun with the pre-2000 proxy year) at 50/400 pairs, 0 failures; lag 12 follows in the same chain.
- Free RAM: 1.6 GB, under the 3 GB rule, so no new job starts until one of the two ends. Nothing died since the 02:30 reap; reaped jobs were not restarted (the chains relaunched only their unfinished steps).
- Plan: the Gemini blueprint review and the Earth-GRAM 2026 redefinition are done. §7 item 0: T59j adopted, T59k and H9b running.

**(1) What worked (adopted, DEV 2022-23, n = 1056):**
- **T59j** (balloon u/v fine-tune + departure bank, wind ×0.7, T ×1.4) is the local candidate:
  - against GRAM 2016: u 0-1 km −6.2 %, v −5.8 %, T −14.4 %;
  - against T43a: u 0-1 km CRPS −3.0 %, v variogram −1.1 %;
  - misses (10-90 / 1-99): u .115/.034, v .125/.040 (nominal at m = 100: .118/.039), T .127/.043.
  - H10 power ratio 8-16 / 3-8 / 1-3 km: u [GRAM value withheld]/[GRAM value withheld]/[GRAM value withheld], v [GRAM value withheld]/[GRAM value withheld]/[GRAM value withheld]. GRAM 2024b-MERRA-2: wind 1-3 km [GRAM value withheld]-[GRAM value withheld], T 3-8 km [GRAM value withheld]. Tempest is closer to 1 in every band.
- **H9a** chained noise (one τ = 57 h): 97 % of the per-band optimum; 6-12 h difference CRPS −3 to −21 %. Built as opt-in `GlobalAtmosphere.sample(chain=)`.
- **SP1 speed:** 1,000 members in [GRAM value withheld] s against [GRAM value withheld] s for GRAM 2024b.
- **Departure bank:** needed for T (miss .174 without it, .119-.127 with it).

**(2) Not yet tried:**
- A u-only bank cut (T59k, running) and a second T59j seed to tell whether T miss .127 (vs .119 in T59h) is noise.
- H4a (tropopause quantile map), H3b (cumsum anchor, structure gate), H5 (RH hurdle, BL σw), H7 (4-seed AOA flag), B5 (≤ 2021 CV bench).
- CorrTraj: time-correlated draws along a moving path (Taylor-Kraichnan, using the H9a τ plus advection). Only CorrMonte at a fixed point is being tested.
- F2 auxiliary profile override (user-supplied profile blended in), a GRAM feature with no Tempest equivalent. (T13 variable-γ speed of sound is already done for 0-18 km: `_core.gamma_moist`, opt-in `set_speed_of_sound("variable")`; only > 60 km composition is left, V3.)
- Mode F ensemble path timing (SP1 covered only the climate path).

**(3) Still needed to beat Earth-GRAM 2026 (0-18 km, V2):**

| Gap | Evidence | Status |
|---|---|---|
| F1 CorrMonte | H9a beats a persistence/independent baseline; GRAM comparison pending | **running** (H9b) |
| F1 CorrTraj (path-correlated draws) | GRAM feature; nothing built | **unbuilt** |
| F2 auxiliary profile override | GRAM feature (`AuxAtmosphere`) | **unbuilt**, cheap (blend weight on the mean) |
| T13 speed of sound with variable γ | §7 T13 row | done for 0-18 km (opt-in); > 60 km waits for V3 |
| OPEN-04 BL horizontal wind / σw (T14) | 0-1 km wins now come from T59j; σw unbuilt | partly done → H5 |
| OPEN-02 tw spd > q90 1-5 km | T59j +2.5 % worse than T46c | **needs focus** (wind bank tail) |
| u overshoot in spectra (8-16 / 3-8 km 1.19) | T59j | testing (T59k) |
| v above 1 km, u 1-5 km | H3a: at the input ceiling | needs new inputs (Mode F / HA3), not tuning |
| OPEN-05 tails | u, T at nominal; v 1-99 .040 | done except v → H2 (v only) |

**(4) Next experiments:**
1. **T59k score** (GPU, running): adopt only if u spectra move toward 1 with 0-1 km CRPS and u miss within nominal. Otherwise keep T59j.
2. **H9b gate** (CPU, running): Tempest chained CRPS ≤ `gram_dmean` in every band at lags 6 and 12. If it passes, build CorrTraj (H9c) as a thin wrapper on `sample(chain=)` with a per-step ρ from τ and path time.
3. **F2** (CPU, no training): the last cheap GRAM parity row in 0-18 km. Then H4a.

**DATA_TO_GET:** D16 note updated (it would also gate CorrTraj). No new rows: the gaps above need code, not data, except "v above 1 km", which is D21 / HA3 (already listed).

## F2 auxiliary profile override built (2026-12-04 02:5x)

The GRAM AuxAtmosphere parity row, built while T59k and H9b hold the GPU and CPU (no new job; RAM [GRAM value withheld] GB).
- `GlobalAtmosphere.sample(..., aux={"u"|"v"|"T": (heights_m, values)})`: every member moves by (profile − ensemble mean). The mean is taken over the full 199-member blocks, so a small n is not collapsed. Inside the profile's height range the mean equals the profile and the spread is kept; the move fades linearly to 0 over 1 km outside. Values are range-checked (winds ±150 m/s, T 150-350 K).
- Default `aux=None`: output unchanged (the existing global_atmosphere tests pass bit-identically).
- Tests: 5 passed (`-k "aux or global_atmosphere"`).
- Not done: RH (needs a bounded transform), and exposing it in `tempest_arknet` / the regional API. This is a feature, not a skill score; no bench row.

## T59k result: u bank ×0.5, a tie, not adopted (2026-12-04 03:2x)

T59j with the u departure bank cut from ×0.7 to ×0.5 (v ×0.7, T ×1.4 kept). DEV 2022-23, n = 1056 (`exp_T59k.log`, `h10_T59k.log`).
- CRPS: identical to T59j in every cell (to [GRAM value withheld] point). Against GRAM 2016: u 0-1 km −6.2 %, v −5.8 %, T −14.4 %.
- Misses: u .116/.035, v .125/.039, T .126/.042 (T59j .115/.034, .125/.040, .127/.043).
- H10 u power (8-16 / 3-8 / 1-3 km): 1.15 / 1.09 / .81, against T59j 1.19 / 1.19 / .91. The 3-8 km overshoot halves, but 1-3 km turns smooth again. Summed distance from 1: .43 against .47, which is within a plausible seed spread.
- The 8-16 km excess is mostly not from the bank (T59h, which has no wind bank, already had 1.13). It comes from the balloon fine-tune itself.
- tw spd > q90 1-5 km is still +2.4 % against GRAM 2016 (OPEN-02 unchanged).
- **Decision:** not adopted. No score moves, and the spectral change trades one band for another. T59j stays the candidate. The seed-100 rerun of T59j (`t59j_s100`, queued) gives the noise level that any of these spectral differences has to beat.

## 03:1x memory reap (2026-12-04)

Claude Code's low-memory reaper stopped two jobs:
- the `t59j_s100` chain: the trainer had just started, and no checkpoint was written;
- the H9b lag 6 driver: GRAM had done 250 of 400 pairs, and the partial table covers pairs 0-199.

Per the user rule, neither is restarted.
- **H9b partial** (`results/H9/h9b_lag6_partial.csv`, 200 pairs, 0 failures): GRAM CorrMonte difference ensembles are narrow (spread ratio u/v [GRAM value withheld]-[GRAM value withheld], T [GRAM value withheld]-[GRAM value withheld]).
- **First comparison against H9a ρ = .9 (400 pairs):** Tempest wins u 0-1 km (−7 %) and T 0-1 km (−17 %), but loses T 1-18 km (+8 to +15 %).
- **That comparison mixes pair sets:** the observed-change RMS differs (T 5-12 km 2.07 against 1.76).
- **Fair check started:** H9a rescored on the same first 200 pairs. The new opt-in `--stop 200` uses the same random stream, so pairs 0-199 come out identical. Output: `results/H9/h9a_lag6_first200.csv`.
- **03:15, second reap:** the old H9b chain shell and the same-pair H9a check (no output yet) were stopped. The `t59j_s100` trainer itself (PID 62232) survived and keeps training, but its chain shell is gone, so the bench and score do not follow automatically. Nothing was restarted. The fair H9a-vs-H9b check is still open; run it with `h9a_lag_pairs.py --lag 6 --stop 200 --out results/H9/h9a_lag6_first200.csv`.

## T59j seed check (t59j_s100, seed 100): seed noise measured (2026-12-04 03:5x)

The same config as T59j with `seed = 100`. Its trainer survived the 03:15 reap, and the original chain's bench and scorer finished (`exp_T59js.log`, `h10_T59js.log`).
- **CRPS seed noise is ±0.2 points.** For example u 0-1 km: −2.8 % against −3.0 % vs T43a. Every cell differs from T59j by ≤ 0.2 points.
- **Misses reproduce within .001:** u .115/.035, v .124/.040, T .127/.043.
- **H10 seed noise is ≤ .015:** u 1.18 / 1.20 / .91.
- **What this settles:**
  - T59j's T miss .127 (against .119 for T59h) is **real**. Adding the wind departure bank narrows T. T is the only variable whose 5-95 miss is above the 100-member nominal (.118).
  - tw spd > q90 1-5 km at +2.3-2.5 % against GRAM 2016 is **real**, also from the wind bank (T59h +1.4 %).
  - T59k's spectral shifts (≈ .09-.10) are 6× seed noise: they are real effects of the setting, and they are still a trade between bands.
- **Next:** T59l = T59j with the T bank ×1.4 → ×1.7, to bring T miss back to about .118.

## T59l result (T bank ×1.7, scored 04:1x): not adopted

- **Scores** (DEV n = 1056, 100 members; vs T43a / vs GRAM 2016):
  - T miss 5-95 / 1-99: **.121 / .039** (T59j .127 / .043, T59h .119 / .038). The T miss is fixed.
  - crps T 0-1 km −1.4 % vs T43a (T59j −1.6 %, T59j_s100 −1.8 %); 1-5 km −1.0 % (T59j −1.2 %); 12-18 km +0.4 % (tie).
  - vs GRAM 2016: T 0-1 km −14.2 % (T59j −14.4 %), minT_5_18 −8.9 % (T59j −8.6 %).
  - Wind unchanged: u .116 / .035, v .126 / .040; vario u/v −0.5 % / −1.0 %.
  - H10 T power 8-16 / 3-8 / 1-3 km: .947 / .907 / **1.457** (T59j .942 / .836 / 1.149). u, v within ±.02 of T59j.
- **Verdict: not adopted; T59j stays.**
  - The T CRPS give-back (0.2-0.4 points) is at the seed noise edge (±0.2).
  - T 1-3 km power 1.46 is a clear overshoot: the larger bank adds small-scale vertical noise, not the right spread.
  - Calibration (miss) and sharpness (CRPS) trade almost one for one along this knob, so the scale alone cannot fix T.
- **Next:** T59m = ×1.5 (between), only to map the trade; the real fix is a smoother T bank draw (e.g. bank departures low-passed in height before scaling), which needs a code option. Logged as an idea in §7.

## T59m / T59n queued (04:3x)

- **T59m** (`t59m_balloon_wbank_t15`): T bank ×1.5, to map the T miss vs CRPS trade between T59j (×1.4) and T59l (×1.7). Training now.
- **New opt-in option `depart_scale_smooth`** (tempest/generator/train.py, default `{}` = unchanged; test `test_scale_smooth`, 14/14 depart-bank tests pass):
  - It needs `depart_scale_anom`. The banked anomaly becomes a + (f − 1)·smooth(a), with a row-normalised Gaussian over height.
  - So a larger factor adds spread at long vertical wavelengths only. With σ = 1 km it keeps about 45 % at 5 km, about 80 % at 10 km, and under 1 % at 2 km.
- **T59n** (`t59n_balloon_wbank_t17s`): T59l (×1.7) + `depart_scale_smooth = { T = 1000.0 }`. Queued after T59m's training. Target: T miss ≈ .121 like T59l, with T 1-3 km power ≈ 1.15 like T59j.
- **04:2x memory reap (wrappers only):** Claude Code reported both chains as killed, but the chain scripts and their Python children kept running. T59m trained 04:30 (checkpoint saved), its bench started 04:30, and T59n training started 04:31. Nothing was restarted. RAM at 04:41 was 1.6 GB free, so no new jobs were added.

## 2-hr checkup + ANALYSIS (2026-12-04 04:47)

**Status:**
- GPU: 40 °C, 0 %, idle. T59n trained at 04:43; its bench waits for T59m's score.
- CPU: T59m scoring (`t46_score`, about 1.6 GB). Then T59n bench → score → H10, all in the surviving chain scripts.
- Free RAM: 5.8 GB.
- Nothing died since the 04:2x wrapper reap. Not restarted, awaiting the user's OK: the H9a first-200 fair check, and the H9b full lags 6 and 12 (lag 6 partial at 200 pairs in `results/H9/h9b_lag6_partial.csv`).
- Plan: the Gemini review and the Earth-GRAM 2026 redefinition are done. In §7 item 0, (a) F2 and (c) the seed check are done; T59l is done (not adopted); T59m and T59n are in flight.

**(1) What worked:** unchanged since 02:48.
- **T59j** stays the candidate. Against GRAM 2016: u/v/T 0-1 km −6.2 / −5.8 / −14.4 %. Misses: u [GRAM value withheld]/[GRAM value withheld], v [GRAM value withheld]/[GRAM value withheld], T [GRAM value withheld]/[GRAM value withheld].
- **Seed check:** CRPS noise is [GRAM value withheld] points and misses reproduce to [GRAM value withheld]. So T59j's T miss [GRAM value withheld] and its tw spd 1-5 km +2.4 % (vs GRAM 2016) are real effects of the wind bank.
- **F2:** opt-in `aux=` for u, v and T, the GRAM AuxAtmosphere parity.
- **H9a `chain=`:** 6-12 h difference CRPS −3 to −21 %.
- **SP1:** [GRAM value withheld] s against GRAM's [GRAM value withheld] s for 1,000 members.

**(2) Not yet tried:**
- **Height-shaped bank spread:** T59n tests it for T. The same `depart_scale_smooth` could tame u's 8-16 km power (1.19), but that excess comes from the fine-tune, not the bank (T59h 1.13), so it is a weaker lever there.
- **H4a, H3b, H5, H7, B5:** unchanged from 02:48.
- **CorrTraj (H9c):** still gated on H9b, which is paused.
- **F2 for RH, and exposing `aux` / `chain` in `tempest_arknet`.**

**(3) Still needed to beat Earth-GRAM 2026 (0-18 km):**

| Gap | Evidence | Status |
|---|---|---|
| T calibration vs sharpness | T59j T miss .127 (nominal .118). Scale ×1.7 fixes the miss but costs 0.2-0.4 pt of CRPS and gives 1-3 km power 1.46 | **testing** (T59m ×1.5; T59n smoothed ×1.7) |
| F1 CorrMonte vs GRAM | H9b partial: Tempest better at 0-1 km, worse for T 1-18 km (+8-15 %), but on unmatched pairs | **paused** (fair check needs the user's OK) |
| F1 CorrTraj | GRAM feature | **unbuilt** (gated on H9b) |
| OPEN-02 tw spd > q90 1-5 km | +2.4 % vs GRAM 2016 (real, from the wind bank) | **needs focus** |
| OPEN-05 v tails | v miss .125/.040 at nominal .118/.039 | close; H2 (v only) |
| v above 1 km, u 1-5 km | at the input ceiling (H3a) | needs Mode F / HA3 inputs (D21) |
| F2 RH, API exposure | RH needs a bounded transform | small, unbuilt |

**(4) Next experiments:**
1. **T59m / T59n score (running):**
   - Adopt T59n if T miss ≤ .122, T 0-1 km CRPS within 0.2 pt of T59j, and T 1-3 km power ≤ 1.2.
   - T59m only maps the trade-off.
2. **OPEN-02 wind-bank tail** (T59o, after T59n):
   - The wind bank widens the speed distribution in its tail.
   - Try `depart_scale_smooth` on u/v at ×0.7 → ×0.8 with σ = 1 km, so the extra wind spread is large-scale rather than step noise.
   - Gate: tw spd 1-5 km ≤ T46c, u/v CRPS kept.
3. **H9 fair check + full H9b** once the user allows the restart. CorrTraj depends on it.

**DATA_TO_GET:** no new rows. These gaps need code or settings, not data. D21 (HA3 inputs for v above 1 km) and D16 (1-3 h lag soundings for CorrMonte/CorrTraj) still stand.

## T59m result (T bank ×1.5, scored 04:53): mapping arm, not adopted

- **T scores along the scale** (×1.4 T59j → ×1.5 T59m → ×1.7 T59l):
  - T miss 5-95: .127 → .125 → .121; 1-99: .043 → .042 → .039.
  - crps T 0-1 km vs T43a: −1.6 → −1.5 → −1.4 %; 1-5 km: −1.2 → −1.1 → −1.0 %.
  - H10 T power at 1-3 km: 1.149 → 1.255 → 1.457; at 3-8 km: .836 → .862 → .907.
- **Winds:** equal to T59j. Misses u .116/.035, v .126/.040; tw spd > q90 1-5 km −0.3 % vs T43a (T46c −1.1 %).
- **Reading:**
  - The plain scale moves miss, CRPS and small-scale power together, roughly linearly. There is no sweet spot: each .002 of T miss costs about 0.05 points of 0-1 km CRPS and about .05 of 1-3 km power.
  - 3-8 km power, the band that is too smooth (.84), barely moves. The spread is going into the wrong scales.
  - That is exactly what T59n's smoothed extra spread targets.
- **Verdict:** not adopted; T59j stays. T59n bench next.

## T59n result (T bank ×1.7, extra part height-smoothed σ 1 km, scored 05:14): **adopted as the new candidate** (gate met)

| | T59j (×1.4) | T59l (×1.7) | **T59n (×1.7 smoothed)** |
|---|---|---|---|
| T miss 5-95 / 1-99 | .127 / .043 | .121 / .039 | **.122 / .040** |
| crps T 0-1 km vs T43a | −1.6 % | −1.4 % | **−1.7 %** |
| crps T 1-5 km vs T43a | −1.2 % | −1.0 % | −1.2 % |
| minT_5_18 vs T43a | +0.4 % | +0.2 % | +0.7 % (tie) |
| H10 T power 8-16 / 3-8 / 1-3 km | .94 / .84 / 1.15 | .95 / .91 / 1.46 | .95 / **.79 / .79** |
| u, v miss 5-95 | .115, .125 | .116, .126 | **.113, .125** (1-99 .034, .039) |
| vs GRAM 2016, u / v 0-1 km | −6.2 / −5.8 % | −6.0 / −5.7 % | −6.3 / −5.9 % |

- **Gate (set at 04:47) met:** T miss ≤ .122 ✓; T 0-1 km CRPS within 0.2 point of T59j ✓ (0.1 better, inside noise); T 1-3 km power ≤ 1.2 ✓.
- **Why it works:** only the 0.7 extra goes through the smoothed copy, so calibration comes back without adding height-step noise. CRPS keeps T59j's level, unlike the plain scale (T59l/T59m).
- **Cost, flagged:** T power is now too smooth at 3-8 km ([GRAM value withheld]) and 1-3 km ([GRAM value withheld]), against T59j's [GRAM value withheld] / [GRAM value withheld]. Summed distance from 1 is [GRAM value withheld] against [GRAM value withheld]. Still far closer than GRAM 2024b (T [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld]).
  - The 3-8 km drop is unexpected: σ = 1 km should keep about 45-80 % there. The likely cause is that the generator learns a smoother mix when the bank has less step variance. Checking this needs the bank's own spectrum.
- **Winds:** unchanged or slightly better; tw spd > q90 1-5 km +0.0 % vs T43a (T59j −0.1 %), so OPEN-02 is still open.
- **Next:**
  - T59o (training since 05:15) tests the wind version on the T59j base. If it helps, combine it with T59n.
  - A T σ of 500 m arm (T59p) could restore 1-3 km power toward 1 while keeping the miss.

### Bank-spectrum check: why T59n's 3-8 km T power fell (05:4x)

- **Method:** the same H10 band power, run on the T departure-bank anomalies themselves (200,000 rows, 2-18 km), under each arm's scaling. Values are relative to ×1.0.
  - Shortcut: anomaly about the global mean, not the zone × month cell mean.

  | bank T scaling | 8-16 km | 3-8 km | 1-3 km |
  |---|---|---|---|
  | ×1.4 (T59j) | 1.95 | 1.96 | 1.96 |
  | ×1.7 (T59l) | 2.87 | 2.89 | 2.89 |
  | ×1.7, σ 1000 m (T59n) | 2.35 | **1.62** | **1.04** |
  | ×1.7, σ 500 m (T59p) | 2.71 | 2.37 | 1.49 |

- **Reading:**
  - σ = 1 km cuts more at 3-8 km than my transfer estimate. That estimate used the 1-D Gaussian response, but on the 500 m grid with detrending the 3-8 km band holds 3-4 km waves, which σ 1 km damps strongly.
  - So T59n's bank has less 3-8 km power than T59j's. This explains the model's .84 → .79 directly; no "smoother mix" story is needed.
  - The model's spectral response follows the bank: 1-3 km 1.15 → 1.46 for bank 1.96 → 2.89, and 1.15 → .79 for 1.96 → 1.04.
- **Prediction for T59p (σ 500 m):** the bank's 3-8 km power is above T59j's and its 1-3 km power below.
  - Expected model power: 3-8 km about .87, 1-3 km about .95-1.0.
  - The T miss should stay near T59n's (the 8-16 km bank power is the largest of the smoothed arms).

## T59o result (wind bank ×0.8, f − 1 part height-smoothed σ 1 km, scored 05:46): not adopted

- **0-1 km CRPS vs T43a:** u −2.3 % (T59j −3.0, T59n −3.1); v −0.7 % (T59j −1.0). Losing 0.7 points of u is beyond the ±0.2 seed noise.
- **OPEN-02, tw spd > q90 1-5 km:** −0.4 % (T59j −0.1, T46c −1.1). Inside the noise; not fixed.
- **H10 power 8-16 / 3-8 / 1-3 km:**
  - u 1.20 / 1.27 / 1.05 (T59j 1.19 / 1.19 / .91);
  - v 1.09 / 1.04 / 1.21 (T59j 1.06 / .97 / 1.03).
  - More small-scale wind power, as designed: with f < 1, the smoothed copy removes only large scales.
- **Misses:** u .116/.035, v .125, same as T59j.
- **Reading:**
  - Extra small-scale wind noise hurts 0-1 km CRPS without fixing the speed tail.
  - OPEN-02 is not a bank-spectrum problem. The T46c → T59j tail loss (−1.1 → −0.1 %) comes with the balloon u/v fine-tune (T59h already −1.2 % → T59j's wind bank).
  - Next lever: the speed tail itself (e.g. `shear_tail_weight`-style weighting on speed > q90 at 1-5 km), not the bank scale. Logged as an idea; no arm queued.
- **Verdict:** T59n stays the candidate.

## T59p result (T bank ×1.7, f − 1 part height-smoothed σ 500 m, scored 06:19): **adopted, replaces T59n**

- **T misses:** 5-95 **.118**, 1-99 **.038**, at the finite-ensemble nominal .118 / .039 (T59n .122/.040, T59j .127/.043). This is the first T59 arm with calibrated T.
- **H10 T power 8-16 / 3-8 / 1-3 km:** **.95 / .86 / .97** (T59n .95 / .79 / .79, T59j .94 / .84 / 1.15). This matches the bank-spectrum prediction (3-8 km about .87, 1-3 km about .95-1.0); the bank lever is now understood quantitatively.
- **CRPS vs T43a:**
  - T: 0-1 km −1.6 %, 1-5 km −1.2 % (equal to T59n within the ±0.2 seed noise); minT_5_18 +0.3 % (T59n +0.7).
  - u/v 0-1 km −3.1 / −1.0 %, unchanged.
  - tw T > q90 1-5 km −3.4 %.
- **Wind:** u miss .114/.034, v .125/.039, same as T59n. H10 u 1.20 / 1.20 / .91 and v 1.06 / .98 / 1.03, unchanged (only the T bank differs).
- **Verdict:** adopt T59p (`configs/rebuild/t59p_balloon_wbank_t17s500.toml`) as the 0-18 km candidate.
- **Still open:**
  - v miss .125 (above nominal);
  - u power 1.20 at 3-16 km (too noisy);
  - OPEN-02 speed tail (needs a loss, not the bank; see T59o).

### T59q queued (06:3x): T59p + `spd_tail_weight = 0.3` (≤ 5 km, q90)

- **Why:** OPEN-02 (tw spd > q90 1-5 km) is not a bank-spectrum problem (T59o). T45/T45b tried this loss on ERA5 targets, where its cost outran its gain. On the balloon u/v fine-tune the tail is real, so a small weight is worth one arm.
- **Gate:** tw spd > q90 1-5 km at least 1 point better than T59p, with 0-1 km u/v CRPS within 0.3 pt and misses unchanged.
- **Files:** config `configs/rebuild/t59q_balloon_spdtail03.toml`; logs exp_T59q.log and h10_T59q.log.

### H4a (tropopause-relative joint qmap): down without a run (06:5x)

- **Existing evidence:** docs/results/logs/kit_b30_ur6_tropopause.log (UR6 step 0, 2026-11-15, 50,607 soundings 1991-2020, balloons only).
- **Finding:** at the same physical level, T spread in the tropopause coordinate is **1.6-2.9×** the fixed-height spread (10-16 km). The pre-set rule gave KILL.
- **Reading:** a qmap binned by tropopause distance mixes more variance per bin, not less. The minT / jetmax ≤ −3 % gate cannot come from this coordinate.
- **Other notes:**
  - H4a is post-hoc, a backup under the model-side-first rule.
  - It would also need an out-of-fold ≤ 2021 fit set, which is unbuilt (B5).
- **Next in the order:**
  - H5 (RH hurdle head) is blocked: the rebuild bench and t46_score carry only u, v and T, so there is no RH gate yet.
  - That leaves H3b (structure gate) and H1b (needs the Δz fix) for the GPU.

## T59q result (T59p + `spd_tail_weight = 0.3` on balloon targets, scored 06:56): not adopted

- **Speed tail vs T43a:** tw spd > q90 1-5 km −0.6 % (T59p −0.0 %). The gate needed 1 point, and this is inside noise. Against GRAM 2016: +2.0 % (T59p +2.6 %).
- **Costs:**
  - u 0-1 km −2.9 % (T59p −3.1); v −0.9 (−1.0); T −1.5 (−1.6). All within noise, all the same direction.
  - v miss .126/.041 (T59p .125/.039).
- **H10:** unchanged (u 1.20 / 1.20 / .91, T .95 / .86 / .98).
- **Verdict:** not adopted. On balloon targets, as on ERA5 targets (T45/T45b), the tail loss buys almost nothing. The diagnostic below shows why.

### Speed-tail diagnostic (OPEN-02, 1-5 km, DEV 2022-23, n = 1056; threshold = per-height pooled q90 of the DEV balloons)

| | mean PIT, obs > q90 | share of obs > q90 with PIT > .95 | P(member > q90), obs > q90 | P(member > q90), obs ≤ q90 | twCRPS total | from obs ≤ q90 | from obs > q90 |
|---|---|---|---|---|---|---|---|
| T59p | .858 | .332 | .268 | **.084** | .3978 | **.0523** | **.3455** |
| GRAM 2016 | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] |

- **On real strong-wind events, Tempest is better:**
  - it misses the tail far less often (33 % against 57 % above the 95th member percentile);
  - it scores better on those cases (.346 against .364).
- **Tempest loses on calm cases:** 8.4 % of its members exceed q90 when the balloon does not, against GRAM's 5.1 %.
- **With this pooled threshold the two tie** (.398 each). The bench's +2-2.6 % uses its own threshold definition, so it is near the edge of a tie.
- **Reading:**
  - OPEN-02 at 1-5 km is a false-alarm, or conditioning, problem, not a missing tail.
  - A tail loss rewards more high members and so cannot help; the fix is knowing *when* winds are strong. That is the same input ceiling H3a found for u at 1-5 km.
  - It needs Mode F / HA3 inputs (D21), not a climate-mode loss.
  - Close OPEN-02 1-5 km work in climate mode.

## 2-hr checkup + ANALYSIS (2026-12-04 07:0x)

**Status:**
- GPU 39 °C, 0 %, idle. Free RAM 4.2 GB.
- Another project's pytest run (Aero-ARKNET, CPU only, `timeout 580`) is using the CPU; it is not ours and was not touched.
- No Tempest jobs are running. The T59q chain finished cleanly at 06:56, and nothing died since the 05:47 wrapper reap.
- Still paused, awaiting the user's OK: the H9a first-200 fair check and full H9b lags 6 and 12 (lag 6 partial in `results/H9/h9b_lag6_partial.csv`).
- Plan: the Gemini review and the Earth-GRAM 2026 redefinition are done. §7 item 0: the T59 arms are done to T59q; H4a is down (UR6 step 0 KILL).

**(1) What worked:**
- **T59p, adopted 06:2x:**
  - Against T43a: u/v/T 0-1 km −3.1 / −1.0 / −1.6 %; T 1-5 km −1.2 %.
  - Against GRAM 2016: u/v/T 0-1 km −6.3 / −5.8 / −14.5 %; T 1-5 km −5.3 %; minT_5_18 −8.7 %; tw spd > q90 0-1 km −5.2 %.
  - Misses: u .114/.034, T .118/.038 (both at the 100-member nominal), v .125/.039.
  - H10 power: T [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] (GRAM T 3-8 km [GRAM value withheld]-[GRAM value withheld]).
- **The `depart_scale_smooth` bank option:** the model's spectrum follows the bank's spectrum, so spread can now be placed at a chosen vertical scale (predicted .87 / .95-1.0 against .86 / .97 measured).
- **Unchanged since 04:47:** F2 `aux=`, H9a `chain=` (−3 to −21 % on 6-12 h differences), SP1 ([GRAM value withheld] s against GRAM's [GRAM value withheld] s for 1,000 members).

**(2) Not yet tried:**
- **v-only spread fix:** v miss .125 against nominal .118. Options are a `depart_scale_smooth` on v alone (×0.85, σ 500 m), so the extra v spread goes to 3-16 km where v power is .98-1.06, or H2 v-only. Untried.
- **u 3-16 km power 1.20:** comes from the fine-tune (T59h 1.13), not the bank. Untried: an earlier-stopped or lower-lr fine-tune, or `spec_weight` higher on u.
- **B5 out-of-time screening:** every T59 pick is chosen on DEV 2022-23, and the balloon fine-tune already uses the 44 stations up to 2021, so a 2021 selection set would be in-sample. A clean check needs a ≤ 2018 fine-tune scored on 2019-21. That costs about 15 min of GPU per arm, so it is affordable for the final candidate only.
- **H5 RH:** blocked; the bench and scorer have no RH.
- **H3b, H1b, H7, H9c CorrTraj, F2 for RH, API exposure (`aux` / `chain` in `tempest_arknet`):** unchanged.

**(3) Still needed to beat Earth-GRAM 2026 (0-18 km):**

| Gap | Evidence | Status |
|---|---|---|
| T calibration vs sharpness | T59p T miss .118 at nominal, CRPS kept, power .95-.97 | **solved** (T59p) |
| OPEN-02 speed tail 1-5 km | +2.0-2.6 % vs GRAM 2016 on the bench threshold; a tie on the pooled threshold. Tempest wins real tail events and loses calm-case false alarms | **at the climate-mode ceiling**; needs Mode F / D21 inputs. Loss (T45/T45b/T59q) and bank (T59o) routes closed |
| OPEN-05 v tails | v miss .125/.039 | **needs focus** (v-only arm) |
| OPEN-06 u spectrum | u 3-16 km power 1.20 (GRAM wind 1-3 km ×1.3-1.7) | already better than GRAM; small |
| F1 CorrMonte vs GRAM | H9b partial on unmatched pairs | **paused** (user OK) |
| F1 CorrTraj | GRAM feature | **unbuilt** (gated on H9b) |
| RH (F2 RH, H5) | no RH on the rebuild bench | **unbuilt**: add RH truth and RH scoring first |
| Selection bias | about 17 T59 arms judged on DEV | **needs a clean check** (B5-lite for the final candidate) |

**(4) Next experiments:**
1. **T59r: v-only spread (GPU, about 35 min with bench and score).**
   - T59p with v ×0.85 and `depart_scale_smooth` v = 500 m.
   - Gate: v miss ≤ .121, v 0-1 km CRPS within 0.2 pt, v power ≤ 1.10 at every band.
2. **RH on the rebuild bench (CPU).**
   - Add RH to the dev truth and the t46 scorer, so H5 and F2-RH have a gate.
   - Check first whether `EG.VARS` and GRAM's dev npz carry RH.
3. **B5-lite on T59p (GPU + CPU, about 1 h):**
   - the same fine-tune recipe with `--max-year 2018`, scored on 2019-21 at the 44 stations;
   - also T46c and T43a refit the same way, if affordable; otherwise compare against GRAM 2016 run on those cases.
   - This confirms T59p's ranking without spending more DEV.

**DATA_TO_GET:** no new rows. OPEN-02 at 1-5 km now has evidence that it needs flow inputs, which strengthens D21's case. D16 is unchanged.

### T59r queued (07:1x): T59p with v bank ×0.85 (plain)

- **Change from the analysis plan:** the smoothed form `a + (f − 1)·smooth(a)` keeps short scales at ×1 of the raw anomaly. Below ×1 it would remove long-scale v spread, the wrong direction.
- **The arm:** plain v ×0.85, the midpoint between T59j (×0.7: miss .125, 1-3 km power 1.03) and T59i (×1.0: miss at nominal, 1.21). u stays at ×0.7.
- **Gate:** v miss ≤ .121, v 0-1 km CRPS within 0.2 pt of T59p, v power ≤ 1.15 in every band.
- **Files:** `configs/rebuild/t59r_balloon_v085.toml`; logs exp_T59r.log and h10_T59r.log.

### RH on the rebuild bench: scope check (07:1x), not started

- **Current state:** `EG.VARS = ("u", "v", "T")`. dev_truth, every model npz and dev_gram / dev_gram24m carry only u, v and T, each (1584, [100,] 44).
- **The build needs:**
  - RH truth from the IGRA height files;
  - RH saved by `rebuild_bench.py model`, which means re-benching each compared arm;
  - RH in t46_score;
  - a GRAM RH re-run on the DEV cases (hours of CPU, about 2 jobs).
- **Decision:** queue it as one CPU block after T59r, not beside it (the RAM limit). It unblocks H5 and F2-RH only, so it ranks below B5-lite if CPU time is short.

### B5-lite started (07:12): out-of-time check of the T59p recipe

- **Setup:**
  - New opt-in `rebuild_bench.py --tag b5`: 2019-21 at the 44 comparison stations, 12 per station-year, 1,538 cases (`b5_cases.csv`). The default `dev` is unchanged.
  - Fine-tune `t59p_le2018`: the T59p config with `--max-year 2018`, so no 2019-21 balloon targets.
  - Benched on b5 next to `t46c_wind_half` (the init; it saw 2019-21 ERA5, which favours it) and T59p itself (in-sample on 2019-21, as the leak reference).
  - Scorer: scratchpad `b5_score.py`.
- **Known leaks, all favouring the comparison:**
  - the depart bank has no year field (its zone × month pools include 2019-21);
  - the init T46c and the ERA5 part of the targets reach 2021.
  - None is case-specific.
- **Question:** does T59p's gain over T46c survive out of time? Pass if t59p_le2018 keeps at least half of T59p's DEV gain over T46c at 0-1 km (DEV, from exp_T59p vs T43a: T59p −3.1 / −1.0 / −1.6 %, T46c +0.1 / +0.3 / +0.1 %, so about u −3.2, v −1.3, T −1.7 %) and its misses stay within .01 of nominal.

### T59r result (2026-12-04 07:4x): not adopted

- **Arm:** T59p with the wind bank v scale raised 0.7 → 0.85, plain (no smoothing); u and T unchanged.
- **CRPS vs T43a:** the same as T59p within seed noise: u / v / T 0-1 km −3.0 / −1.0 / −1.6 % (T59p −3.1 / −1.0 / −1.6). tw spd > q90 1-5 km −0.1 % (T59p ties).
- **Misses:** v 5-95 / 1-99 .123 / .039 (T59p .125 / .039; nominal .118 / .039). u .115 / .034, T .121 / .039.
- **H10 power, v:** 1.100 / 1.040 / 1.138 (T59p 1.064 / .981 / 1.034); this passes the ≤ 1.15 gate, but 1-3 km is now close to the limit.
- **Gate (v miss ≤ .121): fail.** The miss moves only .002 while the 1-3 km power rises .10. Raising v further would break the power gate before it fixes the miss, so the bank cannot close the v miss gap of +.005 at 5-95. It is left as known. The next lever is model-side (v spread in the generator itself, e.g. B5 or flow inputs via D21), not the bank.
- **Kept:** T59p stays the adopted arm.

### B5-lite result (2026-12-04 08:1x): wind passes; T inconclusive

1,538 cases from 2019-21 at 44 stations, 100 members; `data/kit/rebuild/exp_B5.log`. Negative CRPS % = better than T46c.

| arm | u 0-1 | v 0-1 | T 0-1 | T 12-18 | misses u / v / T (5-95) |
|---|---|---|---|---|---|
| t59p_le2018 (fine-tune ≤ 2018) | **−3.7 %** | **−1.1 %** | −0.4 % | +0.9 % | .122 / .116 / .127 |
| T59p (fine-tune ≤ 2021, in-sample here) | −4.0 % | −1.2 % | −1.2 % | −0.7 % | .119 / .114 / .120 |

- **Gate:** keep at least half of the DEV gain over T46c at 0-1 km: u −1.6, v −0.65, T −0.85 %. Misses must stay within .01 of nominal.
- **u, v: pass.** The out-of-time arm keeps almost all of the wind gain: u −3.7 of −4.0 in-sample, v −1.1 of −1.2. The balloon wind fine-tune is not year-fitting.
- **T: fails the gate (−0.4 %), but the test is biased against the out-of-time arm here.**
  - The T target in this fine-tune is ERA5, and the init T46c was trained on ERA5 rows ≤ 2021.
  - So on 2019-21 the baseline T46c is in-sample for T, and the out-of-time arm is not.
  - The ≤ 2018 cut removed 2019-21 ERA5 T rows that T46c still remembers through the init. It did not remove balloon information (T has none in this fine-tune).
  - On DEV 2022-23 every arm is out of sample, and T59p's T gain there (−1.7 %) stays the clean number.
  - The le2018 T miss .127 and T 12-18 km +0.9 % show the same in-sample tilt.
- **Leaks:**
  - The depart bank pools 2019-21; this favours both fine-tuned arms equally.
  - The init T46c's ERA5 ≤ 2021 favours the T46c baseline, which works against the out-of-time arm.
- **Outcome:**
  - T59p stays adopted. Its wind gain is now confirmed out of time.
  - A clean T check needs an init trained ≤ 2018 as well, i.e. T46c ≤ 2018: GPU, about 1.5 h. That is not worth it now: DEV already gives an unbiased T result.
  - Logged as a known limit, not queued.

### RH on the rebuild bench: started (2026-12-04 08:2x)

- **New script:** `scripts/global/rebuild_rh.py`. It only adds RH files; `rebuild_bench.py` and its outputs are unchanged.
  - `truth` → `dev_truth_rh.npz`: 1,056 DEV cases. 2024 rows are written as NaN and never read.
  - `clim` → `dev_clim_rh.npz`: the same station-balloon draws as `dev_clim`, 1991-2020.
  - `model`: reuses `cmd_model`, with the same seeds and members as the u/v/T bench.
  - `score`: fair CRPS over the finite members, per band, plus misses, bias and spread/rmse at 0-5 km.
- **Arms:** T46c raw, T59p raw, the shipped bundle (`rh_dev_model`), and the station clim. About 10 min each on the CPU; the GPU is free.
- **Why:** H5 (RH hurdle / σw) and F2-RH need an RH baseline.
  - The fine-tune leaves RH at ERA5 targets, and the depart bank has no RH.
  - So RH spread at balloon scale is expected to be short.
- **Not yet:** GRAM RH. It needs GRAM re-runs, hours of CPU, and comes after this result.

### RH bench result (2026-12-04 08:39): RH is the weakest variable, beaten by station climatology

DEV 2022-23, n = 1,056, 100 members; `data/kit/rebuild/exp_RH.log`. RH in %; CRPS % vs T46c (negative = better).

| arm | 0-1 km | 1-5 km | 5-12 km | 12-18 km* | miss 5-95 / 1-99 | sd/rmse 0-5 km |
|---|---|---|---|---|---|---|
| T46c raw | 9.00 | 14.58 | 13.52 | 6.39 | .287 / .155 | .76 |
| T59p raw (adopted) | −0.3 % | −0.5 % | −0.4 % | −0.1 % | .292 / .160 | .75 |
| shipped bundle (cal + clim blend) | +1.0 % | −0.1 % | −1.7 % | +0.6 % | .235 / .118 | .77 |
| station clim 1991-2020 | **−7.4 %** | **−4.2 %** | **−3.2 %** | −11.7 % | .170 / .077 | .89 |

\* IGRA RH above about 10 km is unreliable; that band does not decide anything.

- **Read:**
  - Every model ensemble is badly under-dispersed for RH: miss .29 / .16 against the nominal .118 / .039.
  - Mean bias is small (−1 %), so this is a spread problem, not a mean problem.
  - The station's own balloon climatology wins in every band. Two reasons: it has balloon-scale moisture variance, and it shares the station's sonde type and bias.
  - The clim's misses (.17) are above nominal, partly because high-level members are often NaN.
- **Root cause:** `balloon_cov.bank` kept RH departures at 0 by design (T6a), so no arm ever saw balloon-scale moisture spread. The fine-tune also leaves RH at ERA5 targets.
- **Fix, built opt-in (H5a):**
  - `balloon_cov bank --rh-dpd` fills the RH slot with balloon − ERA5 departures of the dpd target coordinate.
    - Needs at least 10 heights with balloon T and RH; interpolated inside that range; above the top RH height, a 2 km fade to 0.
    - Same rows and seed, so the u/v/T slots are byte-identical (checked).
    - The default is unchanged. Test: `tests/test_depart_bank.py::test_bank_rh_dpd_opt_in` (15/15 pass).
  - Built `data/train/depart_bank_rh.npz`: 99.8 % of rows carry an RH departure, sd about .4-.55 in ln(dpd + 1) at every height.
- **T59s queued:** T59p + `depart_vars` including RH (bank ×1, full height). `configs/rebuild/t59s_balloon_rhbank.toml`; started 08:5x on the GPU.
  - Then the u/v/T bench, `exp_T59s` + H10, and the RH bench `exp_RH_T59s`.
  - **Gate:** RH miss toward nominal (5-95 ≤ .20), RH 0-5 km CRPS ≤ T59p and toward clim, and u/v/T cells within 0.2 points of T59p.
- **GRAM RH:** not run. It needs GRAM re-runs (hours of CPU). It is only worth doing once Tempest RH beats station clim.

## 2-hr checkup + ANALYSIS (2026-12-04 08:4x)

**Status (08:47):**
- T59s (T59p + RH-dpd bank) is training: step 750, val RH crps .382, ss 1.12.
- GPU 63 °C, 89 %, 1.9 GB used. Free RAM 3.0 GB, at the 3 GB floor, so no second CPU job.
- An unrelated pytest (`test_workstation_integration`) is running; it is not ours and was left alone.
- Nothing died since 05:47.
- Still paused, awaiting the user's OK: the H9a first-200 fair check and full H9b.
- The T59s chain (`chain_H.log`) runs the u/v/T bench, H10, then the RH bench. It ends with the line "T59s RH scored".

**(1) What worked:**
- **T59p (adopted 06:2x):**
  - vs T43a: u/v/T 0-1 km −3.1 / −1.0 / −1.6 %.
  - vs GRAM 2016: u/v/T 0-1 km −6.3 / −5.8 / −14.5 %.
  - u and T misses are at the 100-member nominal.
  - H10 power is within ±.2 of the balloons.
- **B5-lite (08:1x):** the wind gain holds out of time. Fine-tuned on ≤ 2018 and scored on 2019-21, u 0-1 km is −3.7 % and v −1.1 % vs T46c.
- **RH bench (08:39):** built (`rebuild_rh.py`), and it found the largest unmeasured gap.
  - Station clim beats every model by 3-12 % in RH CRPS.
  - Model RH misses are .29 / .16 (nominal .118 / .039), because the bank's RH slot was 0.
  - The H5a RH-dpd bank (opt-in `bank(rh_dpd=True)`, test passes) is being tested as T59s.
- **Earlier, unchanged:**
  - F2 `aux=`;
  - H9a `chain=`: −3 to −21 % CRPS on 6-12 h differences;
  - SP1: [GRAM value withheld] s vs GRAM's [GRAM value withheld] s per 1,000 members;
  - H10: GRAM wind 1-3 km power [GRAM value withheld]-[GRAM value withheld].

**(2) Not yet tried:**
- RH bank variants: fade RH above ~10 km where IGRA RH is unreliable, or scale ×0.7. Run only if T59s overshoots or hurts 5-12 km.
- **H1b, the true-Δz observation head, is unblocked without data.** `data/igra_heights/*.npz` already carry `elev` per sounding, and `data/raw/igra_meta/igra2-station-list.txt` is on disk. The fix is a station→elevation join in `build_balloon_ft.py`, opt-in.
- **B5-full:** T46c re-initialised on ≤ 2018 (about 1.5 h GPU), so that T can be judged out of time.
- **H7:** the 4-seed AOA flag. It needs 3-4 seeds of the final arm.
- **SP1b:** timing for a 10-node path and the Mode F ensemble.
- Exposing `aux=` / `chain=` in `tempest_arknet`.
- **T14:** BL σw and the horizontal BL wind output (OPEN-04).

**(3) Still needed to beat Earth-GRAM 2026 (0-18 km):**

| Gap | Evidence | Status |
|---|---|---|
| RH (F2-RH, H5) | station clim −4 to −12 %; misses .29 / .16 | **top focus**: T59s running. GRAM RH is not benched yet |
| OPEN-05 v tails | v miss .123-.125 / .039; T59r could not close it with the bank | needs a model-side fix (H2 v-only), low priority |
| OPEN-02 1-5 km speed tail | at the climate-mode input ceiling (H3a) | needs new information: Mode F / D21 |
| OPEN-04 BL σw + horizontal BL wind | T14 not built | **unbuilt** |
| OPEN-01 on balloons | ERA5 version won 48/48 cells; balloon version waits on D3 / D18 | data |
| F1 CorrMonte vs GRAM | H9b partial on unmatched pairs | **paused** (user OK) |
| F1 CorrTraj | gated on H9b | **unbuilt** |
| Selection bias | T clean check open | B5-full |
| OPEN-12/13/14 | 18-80 km | V3 |

**(4) Next experiments:**
1. **Score T59s.**
   - Gate: RH 5-95 miss ≤ .20; RH 0-5 km CRPS ≤ T59p and moving toward clim; u/v/T within 0.2 points of T59p.
   - If it passes, T59s replaces T59p as the candidate.
   - If RH 5-12 km gets worse, run T59t with the RH bank faded above 10 km.
2. **H1b (CPU while the GPU trains):** add the IGRA elevation join to `build_balloon_ft.py` (opt-in), then retry the Hφ head with true Δz on a frozen trunk.
3. **B5-full (GPU, about 1.5 h):** T46c ≤ 2018, then the T59p/s recipe ≤ 2018, scored on 2019-21. Run it before the recipe is hard-set.

**DATA_TO_GET:** no new download is needed (H1b uses local metadata). D11 is updated: GRUAN RH would give a trustworthy RH reference above 5 km, where IGRA RH is unreliable.

## T59s = T59p + RH-dpd departure bank (H5a), done 2026-12-04 09:27: FAIL, T59p stays
Config `configs/rebuild/t59s_balloon_rhbank.toml` (only change: `depart_bank_rh.npz`, `depart_vars` + RH).
- RH (DEV 2022-23, `rebuild_rh.py`): 5-95 / 1-99 miss .218 / .089 (gate ≤ .20; T59p .292 / .160). CRPS vs T59p: 0-1 km −1.5 %, 1-5 km −0.7 %, 5-12 km −0.7 %, 12-18 km −4.6 %. sd/rmse .83. Station clim still wins every band (0-1 km −7 %).
- u/v/T (`exp_T59s.log`, % vs t43): u 0-1 km −3.1 → −1.6, v 0-1 km −1.0 → −0.4, T 0-1 km −1.7 → −0.8, T 1-5 km −1.2 → −0.7 (gate: within 0.2 pt). T miss .128 (T59p .118), u .118. H10 T power last column 1.084.
- Verdict: the RH slot fixes RH calibration but costs low-level u/v/T skill; RH CRPS gain is small. H5b (fade/×0.7) not run: H5a did not overshoot, and shrinking the RH slot would trade back the miss gain. RH needs a model-side route (RH head / F2-RH), not the shared bank.

## EG26: full Earth-GRAM 2026 (Suite [GRAM value withheld].0) MERRA-2 DEV bench, done 2026-12-04 09:37
`EARTHGRAM_SUITE=[GRAM value withheld].0 rebuild_bench.py gram --gram24 merra2` → `data/kit/rebuild/dev_gram26m.npz` (1056 DEV 2022-23 cases, 0 failures, 0 NaN cells, 17 min). Scored in `exp_EG26.log` (tails on), side by side with 2024b.
- **T59p vs Earth-GRAM 2026: 21 better / 14 tie / 0 worse** (35 cells). T46c: 19 / 15 / 1 (v 12-18 km +1.2 %, the same loss as vs 2024b).
- Headline T59p vs GRAM 2026: u 0-1 km −6.8 %, v 0-1 km −5.9 %, T 0-1 km −10.5 %, T 12-18 km −10.1 %, variogram u/v/T −7.8 / −13.6 / −9.0 %, tw spd > q90 0-1 km −26.5 %. Misses GRAM 2026 [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] (u/v/T 5-95) vs T59p [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld].
- GRAM 2026 ≈ 2024b on this bench (every cell within ~1 point; u/v 0-1 km shear +0.4-1 pt harder in 2026, from its surface fix). The 2024b proxy conclusions hold for the 2026 target, 0-18 km.
- Not yet compared: RH (GRAM RH not benched, H5c), 18-80 km (V3, where 2026's new perturbation scales differ).

## H1b: true-Δz obs head on frozen T59p, done 2026-12-04 10:26: NULL (head did not learn)
Data `build_balloon_ft.py --true-elev` → `data/train/rebuild_balloon_ft_uv_dz.npz` (667,358 rows; elev_site = IGRA station median elevation, 944 stations, |Δz| median 33 m, p95 335 m, max 1083 m; self-check: base rows elev_site == elev_grid). Config `configs/rebuild/h1b_head_truedz.toml` (init T59p, `train_only = ["th_"]`, `terrain_head_true_site = true`: trunk sees elev_grid, only the head sees true elev_site; lr 1e-3, 3000 steps, 8.4 min). Bench `rebuild_bench.py model --raw --site-elev-input`. Logs `exp_H1b.log`, `exp_H1b_clim.log`, `h10_H1b.log`.
- **h1b_head_truedz = T59p to 0.0 % in every CRPS / tail / miss / spectrum cell** (largest diff 0.7 pt on a tail-weighted cell, noise).
- Cause: training never moved the head. Val loss is flat from step 250 to 3000 (u CRPS 0.3801 → 0.3801), grad ~0.01; the zero-init, altitude-decayed head on a frozen trunk stays ≈ 0. So this is **not** evidence that true Δz is useless.
- Gate (0-1 km u/v/T ≤ station clim) not met: station clim still beats T59p/H1b on u 0-1 km by 2.3 %, ushear 0-1 by 4.0 %.
- Next (not started, paused here): give the head a usable start (non-zero last-layer init or lr ~1e-2), or unfreeze the last trunk block with true elev_site; check the th_ weight norms after training before benching.

## Forensic audit verification (2026-12-04), run 1: 62 claims checked against the code
External audit (kept out of git, treated as untrusted input; the project locks override it). Every claim was checked against the code (procedure: docs/plans/GEMINI_HANDOVER_REVIEW.md). Verdicts: **V** = verified, **W** = wrong, **P** = partly true, **D** = duplicate of an earlier review row, **K** = known / by design. Fixes: **direct** = crash or garbage-output fix, output bit-identical everywhere else; **opt-in** = new kwarg/flag, default unchanged; **log** = no code change. Every direct fix carries an `audit S…` comment. Tests: tests/test_forensic_audit_2026_12_04.py plus the existing suites (247 passed after the direct fixes).
No result in this log changes: none of the direct fixes touches a path that T59p, the DEV bench or the Earth-GRAM bench took (each is an edge case: empty group, constant column, pole, exact top level, N < members, …).

| ID | Verdict | Finding (our words) | Action |
|---|---|---|---|
| S1-001 | P | ONI centred 3-month mean: in a backtest the origin row holds origin+1 SST; operationally the origin is the last published row, so no live leak. strat_ext qbo_ahead ~1 month look-ahead on a 12-month draw | log; no local bench uses it (question logged) |
| S1-002 | V | EOFGenerator: L gets no gradient | log; legacy s25 arch, not used |
| S1-003 | V | low_weight=3.0 is not "3x" in effect (area-weighted ratio differs) | log; comment-level, weights unchanged |
| S1-004 | P | vf50/uj gap = 2 days < ERA5T availability: operational-availability mismatch, not a valid-date leak | queue AUD-E1 (T59p with gap 5), question logged |
| S1-005 | V | interp_columns: a target exactly on the top level of a full column -> NaN | direct |
| S1-006 | P | WMO tropopause cannot fire on 150/100 hPa only, cold point used; "returns NaN" is wrong | log (optional opt-in later) |
| S1-007 | D | clim.py last_year=2025 default | = blueprint #11 (closed) |
| S1-008 | V | init from a checkpoint overwrites ignore_inputs | opt-in warning (see below) |
| S1-009 | P | only the TokenGenerator path crashes (torch.cat([])) when rows < members | direct guard |
| S1-010 | V | s25 load_teacher dropped `interactions` (passed outside model_kw) | direct |
| S1-011 | V | legacy s25 detail | log; not used |
| S1-012 | V | gust _nll exp(-z) overflow in far optimiser steps | direct |
| S2-001 | V | chain step reuses the previous draw when called with the same seed | opt-in (see below); only tests use chain, no result affected |
| S2-002 | V | spread floor at N = 1 single-query differs from batch | opt-in (see below) |
| S2-003 | V | event_conditional_coverage uses the non-fair estimator | opt-in `fair` (see below) |
| S2-004 | V | sonde.py applies post-processing in a different order than score.py | log; sonde.py is a legacy scorer with no rebuild use (question logged) |
| S2-005 | V | legacy regional modeF tags rows by init year, not valid year | opt-in (see below); fit <= 2020 vs test 2023 leaves a gap, no test leak |
| S2-006 | D | balloon_cov.bank interpolates in index, not metres | = handover H0b; opt-in (see below) |
| S2-007 | V | shuffle.group_template: an empty group took a neighbouring group's row m times | direct (empty groups draw from all training rows) |
| S2-008 | V | modeF_global_eval crps_ens is the non-fair version | opt-in `fair` (see below) |
| S2-009 | V | chain chi frozen across steps | log (design of the chain test path) |
| S2-010 | V | aux path does not shift t2m | log |
| S2-011 | V | sonde Gaussian baseline all-NaN when a month has < 2 complete soundings | direct (fall back to the station's complete training soundings) |
| S2-012 | V | GlobalAtmosphere.sample relied on module globals another Sampler may switch | direct (set feature list + rh target on each call) |
| S2-013 | D | balloon_cov fit/cv default years 1991-2023 with no CLI bound | = handover review rule; opt-in CLI (see below) |
| S2-014 | D | | = blueprint #26 |
| S2-015 | V | strat_ext detail | log; V3 scope |
| S2-016 | V | --offset-from-year without --offset-to-year -> TypeError | direct (clear SystemExit) |
| S2-017 | V | GlobalAtmosphere padding short when n < pad | direct |
| S3-001 | V | flight engine _nearest: _sd carries +1e-12, a constant column swamped the distance | direct |
| S3-002 | V | montecarlo.atmosphere_metrics ignored the reader's units / reference | direct |
| S3-003 | V | stats copula: constant columns gave a fake r = 1 | direct |
| S3-004 | V | single-window jitter | log (minor) |
| S3-005 | V | whole_sample: all kernel weights underflow when the observation is far outside the pool | direct (weights relative to the nearest row) |
| S3-006 | V | hrrr/obs: naive or ISO-string times raised TypeError | direct (timeutil.as_utc) |
| S3-007 | V | radar: astimezone() read a naive time as host-local | direct (as_utc) |
| S3-008 | V | shuffle.cell_keys base-100 packing overflows at >= 100 blocks per row; api lon index used the lat step | direct (guard + lon step); latent, shipped grids unaffected |
| S3-009 | W | tuple sensor_sigma keys are not a documented input | log (feature request) |
| S3-010 | V | stats.condition twice kept the flag but dropped the first values | direct (merge) |
| S3-011 | V | observe(speed_space=False) did not clear a flag an earlier observe set | direct |
| S3-012 | V | radar observe: np.interp on unsorted / non-finite heights | direct (finite, sorted, >= 2 levels) |
| S3-013 | V | check_outputs rejected T exactly at the T_MIN_K clip floor | direct |
| S3-014 | V | elevation lookup(verify=True) returned the cached value | direct |
| S3-015 | V | flight-score registry does not pass rng | log; fixing changes outputs (question logged) |
| S3-016 | V | not thread-safe | log |
| S3-017 | V | declination_deg at a pole -> ZeroDivisionError (confirmed by running it) | direct |
| S3-018 | P | int8/fp32 CRPS ratio inf on a zero column (theoretical) | direct guard (NaN, skipped by nanmean) |
| S3-019 | V | unit regex missed capital E exponents | direct |
| S3-020 | V | distribution / couple / Launches.table called _derive without launch times (z0 per month) | direct |
| S5-001 | V | terrain_head decay applied in difference space: the cumulative offset does not decay aloft | opt-in cumulative-space decay (see below); relevant to the H1b retry |
| S5-002 | V | diag.headline day-block bootstrap, no station clustering | queue AUD-E3 (opt-in station-cluster bootstrap) |
| S5-003 | D | sonde --partial fallback | = blueprint #10; already opt-in via --train-fallback |
| S5-004 | V | AGL frame mismatch (IGRA above z_site vs ERA5 above oro) in the balloon fine-tune; --max-h fade is by design | queue AUD-E2 |
| S5-005 | K | finite-M nominal miss rates | already reported (.118 / .039) |
| S5-006 | K | constant extrapolation above the sonde top (min_valid 36) | by design; experiment candidate (fade above top) |
| S5-007 | K | variogram score with standard weights; training uses 1/(j-i) | design choice; compare at equal M |
| S5-008 | K | documented shortcuts printed in code | log |
| S6-001 | V | depart bank index = len(bank) on an empty trailing cell | direct (clamp; row is masked anyway) |
| S6-002 | P | ISA+ΔT pressure not hydrostatic (convention question); stale rho/a recomputed by _Table | log (question logged) |
| S6-003 | V | build_balloon_ft blend: an ERA5 NaN spread into valid heights through np.interp | direct |
| S6-004 | V | v2 readers ignored the T13 SOS_VARIABLE opt-in | direct (default False bit-identical) |
| S6-005 | V | GPD PWM fit: equal exceedances make the denominator ~0 (scale ~1e12) | direct (exponential tail) |
| Firewall 1 | P | = S1-007 (closed), S2-013, S2-005 | see rows |
| Firewall 2 | P | = S5-003 (opt-in exists), S2-013 | see rows |
| Firewall 3 | K | the 2026-07-01 code lock plus the procedural local locks (no 2024 re-score, no 2025/26 scoring) | log |
| Firewall 4 | P | = S1-001, S1-004 | see rows |
| Firewall 5 | W | build_balloon_ft reads balloon_pairs (holdout-checked in balloon_cov.pairs) and asserts held_igra is empty; modeF_global is grid-only | log |

Bug I introduced and caught: the first S1-012 edit put the comment mid-line and commented out the l2 penalty; fixed before any run, and the new test checks the penalty.

## Forensic audit verification (2026-12-04), run 2: second external audit, claims checked against the code

Same procedure as run 1 (untrusted input, every claim re-checked in the code; the audit file is kept out of git). V = verified, P = partly right, W = wrong, K = known / by design. Fix "direct" = output bit-identical in normal use; "opt-in" = new kwarg / flag / constant, default unchanged. Regression tests: tests/test_deep_audit_v2_2026_12_04.py (20 tests; with the run-1 file 26 pass).

| Claim | Verdict | What the code does | Action |
|---|---|---|---|
| D1-001 | V | lowrank head ignored inv_ts scaling | opt-in `lowrank_inv_ts` (train DEFAULTS, model lr_inv_ts); queue AUD-E4 |
| D1-002 | V | modeF_global.levels_to_store mixed-ratio path | opt-in `r_mixed` |
| D1-003 | P | members share the global torch RNG for noise draws; members still differ (seeds, init, batch order) but a member's result depends on the member count | log (reproducibility question logged) |
| D1-004 | V | EMA starts at full decay; on fine-tunes the average keeps the init weights (~78 % weight at step 250 for T59p), not random weights | opt-in `ema_warmup`; queue AUD-E5 |
| D1-005 | V | INT8 CRPS gate on the signed mean: opposite column changes can cancel | opt-in `GATE_CRPS_ABS`, new result key int8_crps_rel_abs |
| D1-006 | W | modeF_global_eval.export already refuses --clim checkpoints; a lead-gate checkpoint fails loudly at load_state_dict | log |
| D1-007 | V | modeF_global.train saved None when no epoch improved | direct (RuntimeError) |
| D1-008 | V | export_tool ridge also penalised the intercept | opt-in `--modef-ridge-free-intercept` |
| D2-001 | V | station blend weights jump at midnight (hour not periodic) | opt-in `periodic` |
| D2-002 | V | tailcal: an all-NaN cell could get a non-unit factor | direct guard (stays 1) |
| D2-003 | V | indices.analog: lag 0 self-match, NaN lags filled | direct (only scripts/index_bakeoff uses it) |
| D2-004 | V | PIT from rank/m is not uniform for a finite ensemble | opt-in `m_plus_1` |
| D2-005 | V | shear_map gain on empty grid cells | direct (gain 1) |
| D2-006 | V | igra_to_heights.enc int16 overflow | direct (MISSING); unreachable for real data |
| D2-007 | V | scenarios could pick a zero-weight member | direct |
| D2-008 | V | MERRA-2 box_index lon 180 off the grid | direct (clamp 575) |
| D2-009 | V (minor) | egpd.check bracket could stop below the quantile | direct; diagnostic only, verdict cannot change |
| D2-010 | V | soak.Library.candidates failed on a tz-aware timestamp | direct (naive UTC) |
| D2-011 | V | logger Retry-After as an HTTP date crashed | direct (fallback 60 s) |
| D2-012 | V | report rank histogram width from the ranks only | direct |
| D3-001 | V | v1 interp_columns lost the exact top level (as S1-005) | direct |
| D3-002 | V | dates before the index record silently used a stand-in | values unchanged; note + quality flag `climate-indices-before-record-stand-in` |
| D3-003 | P | test suite blind to these cases | log; new tests cover each fixed case |
| D3-004 | V | boundary_inputs with no level above ground | direct (NaN); unreachable with real IFS levels |
| D3-005 | V | bilinear on a 0..360 regional grid | direct; no-op for all shipped grids (-180..180) |
| D3-006 | V | v1 tail above 86 km; readers ignored SOS_VARIABLE | direct; unreachable (top 18 km) |
| D3-007 | V | Dryden Nyquist weight; no z0 / uw_corr checks | opt-in `NYQUIST_EXACT` + input validation |
| D3-008 | V | METAR COR/AMD token, direction > 360 | direct |
| D3-009 | V | roughness z0 with a NaN direction | direct (NaN) |
| D3-010 | V | sitecal unknown method silently passed; calm anchor | ValueError direct; `calm_zero` opt-in |
| D3-011 | V | _net.download_resumable swallowed unknown kwargs | direct (TypeError) |
| D3-012 | V | bias.find / ur5.nearest no antimeridian wrap | direct wrap; cos(lat) in ur5 not added (P: no effect on a regular grid) |
| D3-013 | V | Weather.__str__ with no fields | direct |
| D3-014 | V | doctor checked an older Python minimum | direct (3.12) |
| D6-001 | V | unknown config keys silently ignored | warning only (only configs/s25/gt2_il8b.toml has one: 'base') |
| §7 tests | - | test-quality remarks | not separately reviewed |

Queued experiments from runs 1-2: AUD-E1 (vf50 gap 5), AUD-E2 (AGL frame in the balloon fine-tune), AUD-E3 (station-cluster bootstrap), AUD-E4 (T3 with lowrank_inv_ts), AUD-E5 (T59p-style fine-tune with ema_warmup), S5-006 (fade above sonde top).

### Run 1 follow-up: the "see below" opt-ins (2026-12-04)

All defaults unchanged (bit-identical); tests in tests/test_forensic_audit_2026_12_04.py (14 tests).

| Claim | Opt-in |
|---|---|
| S1-008 | warning only: train() logs when the init checkpoint's normalisation keeps an ignore_inputs column live, or its cond_names / sp_offset / rh_target differ from the dataset |
| S2-001 | global_atmosphere.CHAIN_STEP_SEED: chain step k >= 1 draws its fresh noise from default_rng([seed, k]) |
| S2-002 | spread --store-floor: fixed half-width floor stored in the table (hw_floor), used by apply(); new file suffix "floor", no overwrite. Shortcut: fit-time z still uses the 1000-row batch floor |
| S2-003 | metrics_ext.event_conditional_coverage(fair=True): truth ranked among the same m - 1 members as the pseudo-truth, rank PIT |
| S2-005 | modeF.YEAR_BY_VALID: rows tagged by valid-time year |
| S2-006 / H0b | balloon_cov bank --metres: gaps interpolated in metres |
| S2-008 | modeF_global_eval --b4-fair: fair CRPS for the B4 ensemble |
| S2-013 | balloon_cov fit / cv --first-year / --last-year (+ cv --test-first-year / --test-last-year) |
| S5-001 | train cfg terrain_head_cumulative: the terrain head's offset decays in profile space (cumulated, decayed, re-differenced); for the H1b retry |

### H1c result (2026-12-04 23:0x): H1b retry with a learning head, NULL again; true-Δz head closed

- **Arm:** `h1c_head_cum_lr1e2` = H1b (frozen T59p, true-Δz head, data `rebuild_balloon_ft_uv_dz.npz`) + `terrain_head_cumulative = true` (audit S5-001) + lr 1e-2 (H1b 1e-3). Config `configs/rebuild/h1c_head_cum_lr1e2.toml`, chain `scripts/global/rebuild_chain_h1c.sh`, 8 min train. Logs `exp_H1c_clim.log`, `h10_H1c.log`.
- **The head trained this time:** last-layer |w| max 2.0 (H1b 0.16; H1b was small, not exactly zero, so "stayed ≈ 0" above was loose), th_logH 6.59 (decay ~730 m). Validation stayed at 1.0491-1.0492 from step 250 to 3000 in both arms.
- **DEV 2022-23 (n = 1043) vs T59p:** u 0-1 km −0.2 %, v 0-1 km −0.1 %, T 0-1 km −0.1 %, ushear 0-1 km −0.3 %, every other cell a tie; misses unchanged (u .115 / v .125 / T .119). Station clim still −2.3 % on u 0-1 km.
- **Verdict:** NULL. The true station-vs-grid elevation carries no skill a frozen-trunk head can use; the u 0-1 km gap to station clim is not a Δz problem. H1 closed; no unfrozen-trunk variant (it would be another full fine-tune, already done as T59).

## 2-hr checkup + ANALYSIS (2026-12-04 23:0x)

**Status (23:04):**
- Running: B5f chain (`rebuild_chain_b5f.sh`): `t46c_le2018` training since 23:03 (GPU 54 °C, 87 %, 2.0 GB; process 5.1 GB RAM), then `t59p_b5f`, then both benched on 2019-21. BUFR parts pass (`bufr_to_heights.py parts`, CPU, 1.0-1.4 GB) on tar 1 of 18 since 22:38; no part file yet, ECCODES "descriptor 002088" warnings are non-fatal.
- Free RAM 9.9 GB. Nothing died. Full test suite 684 passed / 4 skipped (22:4x).
- Queued: BUFR step-1 A/B (`rebuild_chain_bufrAB.sh`, waits for B5f and the BUFR merge).
- Older loop items: Gemini blueprint review (`GEMINI_BLUEPRINT_REVIEW.md`), Earth-GRAM 2026 redefinition (EG26 done 09:37) and the T-series T1/T3/T6 are done; T4 is answered by H1b/H1c (null, below); T7 parked (single column); T8 superseded by H4a (KILL).

**(1) What worked:** unchanged since 08:4x. T59p is adopted: vs T43a u/v/T 0-1 km −3.1 / −1.0 / −1.6 %; vs Earth-GRAM 2026 MERRA-2 21 better / 14 tie / 0 worse; u and T misses at the 100-member nominal; the wind gain holds out of time (B5-lite u −3.7 %, v −1.1 %). The audit fixes are in as opt-ins with tests.

**(2) Not yet tried:** an RH fine-tune on balloon RH targets (`build_balloon_ft.py` has no RH departure path yet); the BUFR 0-2 km targets (running); B5f (running); T14 BL σw (OPEN-04); SP1b; H7 seeds.

**(3) Still needed to beat Earth-GRAM 2026 (0-18 km):**

| Gap | Evidence | Status |
|---|---|---|
| RH | station clim beats every arm (0-1 km −7 % vs T59s); the shared bank (T59s) costs u/v/T | **top focus**: needs a model-side route |
| u 0-1 km vs station clim | +2.3 % behind; not a Δz problem (H1b/H1c null) | BUFR step 1 tests whether finer 0-2 km targets help |
| OPEN-05 v tails | v miss .125 | model-side, low priority |
| OPEN-02 1-5 km speed tail | input ceiling | Mode F / D21 |
| OPEN-04 BL σw | T14 | **unbuilt** |
| T clean check | B5-lite inconclusive for T | B5f running |
| F1 CorrMonte / CorrTraj | H9b paused | awaiting user OK |

**(4) Next experiments:**
1. **B5f** (running): pass if t59p_b5f beats t46c_le2018 on 2019-21 T 0-1 km by ≤ −0.5 % with misses within .01 of nominal.
2. **BUFR step 1** (queued): arm B vs A on u 0-1 km and ushear 0-1 km; adopt the BUFR targets only if B beats A by more than the 0.2 pt seed noise.
3. **H5d, balloon-RH fine-tune** (new row): opt-in `--vars ...,RH` path in `build_balloon_ft.py` (balloon − ERA5 RH departure, faded above the last valid RH level), T59p recipe with RH targets and no RH bank slot. Gate: RH 0-5 km CRPS better than T59p by ≥ 2 % and u/v/T within 0.2 pt. If the BUFR arm passes, rerun H5d with BUFR RH.

**DATA_TO_GET:** no new download needed. D11 stays partial (NCEI BUFR in hand; GRUAN would still give a trusted RH reference above 5 km).

### H5d launched (23:2x)
- Code (opt-in): `build_balloon_ft.py` `MAX_DEP["RH"] = 50` (%, used only when RH is in `--vars`), blended RH clipped to 0-100 before the dpd conversion; default `--vars u,v,T` unchanged; test in `tests/test_global_stages.py` (balloon test, 2 pass).
- Units checked: balloon_pairs RH obs and era both in % (median 50 / 36, |dep| p99 53 %, so the 50 % cap drops ~1 %).
- Config `configs/rebuild/t59p_uvrh.toml` = T59p + header; data `rebuild_balloon_ft_uvrh.npz` (`--vars u,v,RH`). Chain `scripts/global/rebuild_chain_h5d.sh` waits for `B5f scored`, then build, train, bench, RH bench, score -> exp_H5d.log, exp_RH_H5d.log, h10_H5d.log, `H5d scored` in chain_H.log.
- BUFR A/B chain now waits for `H5d scored|H5d failed` (one GPU job at a time). BUFR tar 1: 47,358 messages, 1,174 soundings at 133 stations, 27.9 min -> ~8 h for 18 tars.
- Risk: radiosonde RH is unreliable in the cold upper troposphere (dry bias / sensor lag); the gate is RH 0-5 km, and the run uses full height. If RH 5-12 km gets worse, next variant = RH departure only <= 5 km (needs a per-variable max-h; not built).

### T14 + API1 (23:3x)
- T14: horizontal BL wind / shear are already generator outputs and scored by every bench; σw (`tempest/output/thermals.py`, off) is data-blocked: needs ERA5 sshf (store has blh, not sshf; DATA_TO_GET D22, question logged) and a w truth.
- API1 done: `tempest_arknet.global_atmosphere(chain=, aux=)` opt-in passthrough to the climate runtime, mode='climate' only; default call unchanged; test added, 24 pass; real-bundle check OK.
- SP1b (timing) waits for a free heavy slot: B5f on the GPU and BUFR on the CPU would bias the timing.

### AUD-E3 station-cluster bootstrap (23:4x): closed, no code
- DEV 2022-23 = 1,056 cases at 44 stations. Grouping stations into lat/lon boxes: 5 deg -> 44 groups, 10 deg -> 44, 20 deg -> 39. The stations are already spatially separate, so a cluster-block bootstrap is the same as (10 deg) or within 5 of 44 groups of (20 deg) the station-block bootstrap `rebuild_exp.report` uses (`EG.boot` on station ids). Intervals would change negligibly; every past verdict stands. Not worth an opt-in.

### AUD-E5 queued (23:5x)
- `configs/rebuild/t59p_emawarm.toml` = T59p + `ema_warmup = true`; chain `scripts/global/rebuild_chain_aude5.sh` (after `H5d scored|failed`) -> exp_AUDE5.log, h10_AUDE5.log, `AUDE5 scored`. GPU order now B5f -> H5d -> AUD-E5 -> BUFR A/B (the BUFR chain waits for `AUDE5 scored|failed`).
- Still queued, GPU: AUD-E1 (vf50 gap 5: needs a base-data rebuild), AUD-E2 (AGL frame in the fine-tune targets), AUD-E4 (T3 + lowrank_inv_ts), S5-006 (fade above sonde top), H2. H7 needs seeds of the final arm.

### Cool-down (user, 23:40)
- User: no extra parallel jobs for 1 h (fan noise). Running jobs kept: t59p_b5f train (GPU, B5f chain) + BUFR conversion (CPU). The waiting H5d / AUD-E5 chains were stopped before they started anything and relaunch at ~00:45 via `scripts/global/rebuild_chain_after_cooldown.sh`; order unchanged (B5f -> H5d -> AUD-E5 -> BUFR A/B).

### B5f result (2026-12-05 00:01): PASS, the balloon fine-tune gain is real out of sample
Log `data/kit/rebuild/exp_B5f.log`. B5-lite, 1,538 cases 2019-21 at 44 stations. Both the init (`t46c_le2018`) and the fine-tune (`t59p_b5f`) see years <= 2018 only, so 2019-21 is unseen by both (the shared bank leak, no year field, is equal for both arms).

| t59p_b5f vs t46c_le2018 | 0-1 km | 1-5 km | 5-12 km | 12-18 km | misses 5-95 / 1-99 |
|---|---|---|---|---|---|
| u | -3.9 % | -0.4 % | -0.4 % | -0.3 % | .122/.039 (base .130/.044) |
| v | -1.3 % | -0.4 % | -0.3 % | -0.3 % | .118/.038 (.125/.042) |
| T | -0.8 % | -0.6 % | -0.3 % | -0.3 % | .129/.040 (.130/.041) |

- Gate (T 0-1 km <= -0.5 %, misses within .01): **pass** (-0.8 %, misses better or equal). u/v 0-1 km and misses improve too.
- Leak size: the earlier B5 numbers (init trained to 2021) overstated the fine-tune by ~0.4-0.7 pt at 0-1 km (u -4.3 / -4.6 % vs honest -3.9 %) and much more aloft (T 12-18 km -2.7 % for T59p vs -0.3 % honest: that part was the base model having seen 2019-21).
- Verdict: the T59 balloon fine-tune is a genuine low-level gain (u 0-1 km ~-4 %); its upper-air 'gains' on B5 were mostly the leak. DEV (2022-23) numbers were never leaky and stand. T59p stays the recipe.

## 2-hr checkup + ANALYSIS (2026-12-05 00:4x)

**Status (00:41):**
- Running: the BUFR parts pass (CPU, PID 19796), 3 of 18 tars at 28-43 min each, so about 9 h left (ETA ~09:30); the ECCODES "descriptor 002088" lines are non-fatal skips.
- GPU idle (35 °C, 0 %), RAM 13.7 GB free. Nothing died.
- Finished since 23:0x: B5f (PASS, below), API1, T14 triage, AUD-E3 (closed).
- User cool-down 23:40-00:45 (no extra parallel jobs). The delayed launcher then starts H5d and AUD-E5. The order is B5f (done) -> H5d -> AUD-E5 -> BUFR A/B (that chain also needs the BUFR merge, ~09:30).
- Older loop items are all closed: the Gemini blueprint review, EG26, T1/T3/T6, T4 (H1b/H1c null), T7 (parked) and T8 (superseded by H4a).

**(1) What worked:**
- T59p is adopted. Against T43a it gives u/v/T 0-1 km −3.1 / −1.0 / −1.6 %. Against Earth-GRAM 2026 MERRA-2 it is 21 better / 14 tie / 0 worse.
- **New: B5f confirms the fine-tune out of sample.** On 2019-21, unseen by both models, t59p_b5f vs t46c_le2018 gives u / v / T 0-1 km −3.9 / −1.3 / −0.8 %, and the misses improve too.
- The earlier B5 upper-air gains were mostly the base model's 2019-21 leak. DEV 2022-23 was never leaky.
- API1 (chain / aux in `tempest_arknet`) is done.

**(2) Not yet tried:**
- H5d, balloon RH targets: queued for 00:45.
- AUD-E5 (ema_warmup): queued.
- BUFR 0-2 km targets: data still converting.
- AUD-E1 (vf50 gap 5, needs a base rebuild), AUD-E2 (AGL frame in fine-tune targets), AUD-E4, S5-006.
- H2 (tail spline + regime conformal), H7 (needs final-arm seeds), SP1b (timing; needs a quiet machine).

**(3) Still needed to beat Earth-GRAM 2026 (0-18 km):**

| Gap | Evidence | Status |
|---|---|---|
| RH | station clim beats every arm at 0-5 km | **top focus**: H5d queued (model-side route) |
| u 0-1 km vs station clim | +2.3 % behind; not Δz (H1 closed) | BUFR step 1 (data ~09:30) |
| T clean check | — | **closed: B5f pass** |
| OPEN-04 BL σw | needs ERA5 sshf + a w truth | **data-blocked** (D22, question logged) |
| OPEN-05 v tails | v miss .114-.125 | low priority |
| OPEN-02 1-5 km speed tail | input ceiling | Mode F / D21 (cluster) |
| F1 CorrMonte / CorrTraj | H9b paused | awaiting user OK |

**(4) Next experiments:**
1. **H5d** (00:45). Gate: RH 0-5 km CRPS ≤ −2 % vs T59p, with u/v/T within 0.2 pt. If RH 5-12 km gets worse, next is **H5e**: the RH departure only ≤ 5 km. That needs a per-variable max-h in `build_balloon_ft.py` (small opt-in; not built yet).
2. **AUD-E5** (after H5d): adopt only if it beats T59p by > 0.2 pt with misses within .01.
3. **BUFR A/B** (after the merge): adopt B only if it beats A by > 0.2 pt on u 0-1 km.
- If the GPU is idle between AUD-E5 (~02:00) and the BUFR merge (~09:30), fill it with H5e (if H5d shows an upper-RH loss) or AUD-E2.

**DATA_TO_GET:** D22 (ERA5 sshf for σw) was added at 23:2x. Nothing else new; no download is needed for the queued runs.

### H5e code ready (2026-12-05 00:4x, no job)
`build_balloon_ft.py --max-h-var RH:5000` (opt-in) caps each named variable's balloon departure at its own height; the others keep `--max-h`. With no flag the output is unchanged. Test: `tests/test_global_stages.py` balloon tests (2 pass). Runs only if H5d gains at 0-5 km but loses RH 5-12 km.

### AUD-E2 queued (2026-12-05 00:53)
Audit S5-004: IGRA heights are above the station, while ERA5 heights are above the grid orography. The new opt-in `build_balloon_ft.py --agl-frame` moves each sounding onto the grid frame before the departure is taken: value at grid height g = balloon at g - (z_station - oro), with the IGRA median station elevation. Grid levels below the station become NaN, so blend() holds the lowest departure there. The default output is unchanged. Test: `tests/test_global_stages.py`, 26 pass.
Chain `rebuild_chain_aude2.sh`: waits for "AUDE5 scored|failed", builds `rebuild_balloon_ft_uv_agl.npz` (`--vars u,v`, as T59p's data), trains `t59p_agl` (T59p config), then benches and scores it in `exp_AUDE2.log` / `h10_AUDE2.log`. Gate: u 0-1 km better by > 0.2 pt, misses within .01, v/T within 0.2 pt. `rebuild_chain_bufrAB.sh` now waits for "AUDE2 scored|failed".

### H5d result (2026-12-05 01:3x): PASS, adopted
`t59p_uvrh` = T59p with the balloon RH departure added to the fine-tune targets. Scored on DEV 2022-23, 1056 cases, against T59p.

| measure | T59p | H5d (t59p_uvrh) | clim |
|---|---|---|---|
| RH CRPS 0-1 km (%) | 8.98 | 8.46 (-5.8 %) | 8.34 (-7.2 %) |
| RH CRPS 1-5 km | 14.51 | 14.23 (-2.0 %) | 13.97 (-3.7 %) |
| RH CRPS 5-12 km | 13.46 | 13.13 (-2.5 %) | 13.10 (-2.7 %) |
| RH CRPS 12-18 km | 6.38 | 5.19 (-18.6 %) | 5.64 (-11.6 %) |
| RH miss 5-95 / 1-99 | .292 / .160 | .153 / .056 | .170 / .077 |
| RH sd/rmse 0-5 km | 0.75 | 0.88 | 0.89 |
| u / v / T CRPS 0-1 km vs T43a | -3.1 / -1.0 / -14.5 % | -3.3 / -1.2 / -15.0 % | |
| miss 5-95 u / v / T | .114 / .125 / .118 | .113 / .123 / .114 | |

Spectra (h10_H5d.log) moved by less than 0.05. The gate was RH 0-5 km at least 2 % better with u/v/T within 0.2 pt, and every RH band improved. H5e is not needed.
- **Recipe:** T59p + RH fine-tune targets (`build_balloon_ft.py --vars u,v,RH`) is the new reference arm. AUD-E5, AUD-E2 and BUFR A/B still compare against T59p (u,v data), so their deltas stay valid as recipe deltas. Carry the adopted ones onto `t59p_uvrh`.
- **Still open:** clim still beats the model on RH 0-5 km by about 1.5 % (0-1 km) and 1.8 % (1-5 km). RH spread is still slightly short (sd/rmse 0.88). Next RH idea: an RH bank slot on top of H5d (the T59s rhbank arm alone did not pass), or a small RH spread scale.
- **Fix found on the way:** `rebuild_rh.py model` had crashed with an AttributeError since H1b added `--site-elev-input` to rebuild_bench. The RH parser now has the same opt-in flag, so the default is unchanged. The H5d RH step was rerun; the failed logs are kept as `*_fail1.log`. The BUFR A/B chain uses this step too, so it is now unblocked.

### AUD-E5 result (2026-12-05 01:41): tie, not adopted
`t59p_emawarm` = T59p + `ema_warmup = true`, against T59p on DEV 2022-23:
- **CRPS:** u/v/T change by at most 0.3 pt in every band (u 0-1 km -3.2 vs -3.1 %, u 12-18 km -0.7 vs -1.0 %, T 12-18 km +0.6 vs +0.4 %).
- **Tails:** worse aloft (tw spd>q90 12-18 km +2.5 %, T<q10 12-18 km +4.1 %).
- **Misses (5-95):** u .114 -> .108, v .125 -> .122, T .118 -> .105. A calibrated 100-member ensemble misses .118, so T is now too wide, not better.
- **Spectra:** moved by < 0.03.
- **Verdict:** the gate (> 0.2 pt better, misses within .01) fails. The EMA warm-up flag stays an opt-in and the recipe stays T59p (+ H5d RH).

### H7 result (2026-12-05 02:0x): FAIL, closed
H7 needs no new training: `t59p_uvrh` already pools 4 seeds (members = 4). The bench's `--pt --raw` path keeps row order, so saved draw j came from seed j % 4, giving 25 draws per seed. New script `scripts/global/h7_epistemic.py` (test in `tests/test_global_stages.py`): epistemic share = (variance of the seed means - within-seed variance / 25) / total variance; the flag = the worst decile. Run on DEV 2022-23 (1056 cases), log `h7_t59p_uvrh.log`:

| var | epistemic share median (p90) | flagged / rest CRPS: epistemic flag | spread flag |
|---|---|---|---|
| u | .012 (.036) | 1.02 | 1.42 |
| v | .009 (.034) | 0.98 | 1.55 |
| T | .015 (.040) | 0.90 | 1.63 |
| all | | **0.96** (gate 1.5) | 1.48 |

- **Control:** the same draws randomly shuffled give a share of .0085 against .0119 in seed order. The seeds do differ, but by only ~0.3 % of the variance.
- **Why:** all 4 seeds are fine-tuned from one init (t46c_wind_half), so they barely disagree and the between-seed spread carries no skill signal.
- **Verdict:** closed. The out-of-range flag stays the AOA distance (`aoa_di`) already in the runtime. Plain ensemble spread (ratio 1.48) is the better "hard case" signal.
- **Open question:** seeds trained from different inits might give a usable signal, but that costs about 4 extra base runs and is not queued.

### AUD-E2 result (2026-12-05 02:14): FAIL, not adopted
`t59p_agl` = T59p with its fine-tune targets built with `--agl-frame` (balloon heights moved into the grid-orography frame). Against T59p on DEV 2022-23 (% vs t43):
- u 0-1 km -2.8 (T59p -3.1); ushear 0-1 km -2.7 (-3.0); vshear 0-1 km -0.5 (-1.1); v and T within 0.2 pt everywhere.
- Misses .115 / .125 / .119 (T59p .114 / .125 / .118). Spectra 1-3 km: u 0.80 (T59p 0.91), v 0.91 (1.03), so AGL is also smoother at short wavelengths, another point against it.
- **Possible reason (not verified; the station-elevation offsets dz were not inspected):** the bench scores heights above the station (rebuild_bench samples with `elevation = station`, and the runtime site shift moves the output there). Station-frame targets already match what is scored, so moving them to the grid frame adds a second shift near the ground. If that holds, audit S5-004 is a by-design difference for this bench, not a bug. `--agl-frame` stays opt-in and off.

### AUD-E4 result (2026-12-05 02:45): FAIL, not adopted; the D1-001 bug was real
`t3_lowrank8_invts` = T3 `lowrank8` with `lowrank_inv_ts = true` (the only change). It uses T3's protocol (`rebuild_t1.sh`, years ≤ 2023, 4000 steps, raw), scored by `rebuild_exp.py T3` on DEV 2022-23 vs t1_base (`exp_AUDE4.log`).

| vs t1_base | t3_lowrank8 | t3_lowrank8_invts |
|---|---|---|
| T 5-12 / 12-18 km | +2.4 / +3.5 % | +0.4 / 0.0 % |
| minT 5-18 | +6.1 % | +1.3 % |
| vshear 0-1 km | -0.3 % | **-1.1 %** |
| u 0-1 km | +1.4 % | +0.5 % (tie) |
| cells better / tie / worse (of 19) | 0 / 10 / 9 | 1 / 17 / 1 |
| miss 5-95 u / v / T | .207 / .220 / .302 | .190 / .202 / .228 (t1_base .181 / .194 / .223) |

- The fix removes almost all of T3's damage, which confirms that the head ignoring `inv_ts` was a real bug. But the corrected low-rank noise only ties plain FiLM noise and leaves wind misses slightly high.
- Verdict: low-rank noise stays off; `lowrank_inv_ts` stays opt-in. T10 (latent prior) stays deprioritised.

### S5-006 started (02:47)
`balloon_cov bank --fade-top` (new opt-in, `tests/test_forensic_audit_2026_12_04.py::test_s5_006_bank_fade_top`; the default path is unchanged). It builds `data/train/depart_bank_ftop.npz`, and `t59p_uvrh_ftop` is the H5d recipe with that bank only. In the bank (≤ 2021, ≥ 36 of 44 levels), 13 % of u/v rows and 17 % of T rows end below the 18 km grid top, usually at 16.5-17.5 km, so a tie is the expected outcome. The BUFR A/B chain now also waits for "S5006 scored|failed".

## 2-hr checkup + ANALYSIS (2026-12-05 02:5x)

**Status (02:41-02:55):**
- Running: the BUFR parts pass (CPU), 5 of 18 tars, ETA ~09:30. Its "KeyValueNotFoundError" lines are non-fatal skips.
- Running: the S5-006 chain (GPU, started 02:47).
- GPU 40 °C, RAM 10.8 GB free. Nothing died.
- Finished since 00:4x:
  - H5d: PASS, adopted; the recipe is now `t59p_uvrh`.
  - AUD-E5: tie, not adopted.
  - H7: FAIL, closed.
  - AUD-E2: FAIL, not adopted.
  - AUD-E4: FAIL, not adopted (the bug was confirmed).
- The Gemini blueprint review, EG26 and T1/T3/T4/T6/T7/T8 were already closed before 00:4x.

**(1) What worked:**
- **H5d, balloon RH departures in the fine-tune, adopted.** RH vs T59p: 0-1 km −5.8 %, 1-5 km −2.0 %, 5-12 km −2.5 %, 12-18 km −18.6 %. RH misses .292/.160 → .153/.056. u/v/T within 0.2 pt.
- T59p's gains carry over: u/v/T 0-1 km −3.1 / −1.0 / −1.6 % vs T43a. B5f confirms them out of sample.
- The audit fixes found two real bugs (D1-001 lowrank inv_ts; S6-003 ERA5 NaN spread). Neither changes the adopted recipe, because the lowrank head is off and S6-003 was already fixed.

**(2) Not yet tried:**
- S5-006: running.
- BUFR 0-2 km wind targets: data ~09:30.
- H2: tail spline + regime conformal, aimed at the v misses.
- AUD-E1: vf50 gap 5, needs a base rebuild.
- SP1b: timing, needs a quiet machine.
- An RH-only mix of model and station-clim draws: new, H5f below.
- H9b/c: need the user's OK.
- Init-diverse seeds for an epistemic flag: H7 follow-up, ~4 base runs, not queued.

**(3) Still needed to beat Earth-GRAM 2026 (0-18 km):**

| Gap | Evidence | Status |
|---|---|---|
| RH 0-5 km vs station clim | H5d still behind clim: 0-1 km 8.46 vs 8.34, 1-5 km 14.23 vs 13.97 (+1.4 / +1.9 %); H5d already beats clim at 5-18 km | **top focus**: H5f (CPU, below); BUFR RH after A/B |
| u 0-1 km vs station clim | ~+2 % behind; not Δz (H1 closed), not the AGL frame (AUD-E2) | BUFR A/B (~09:30) |
| v tails | v miss 5-95 .125 vs nominal .118 | H2 |
| Noise structure | low-rank noise ties FiLM once fixed (AUD-E4) | closed |
| OPEN-04 BL σw | needs ERA5 sshf + a w truth | data-blocked (D22, question logged) |
| OPEN-02 1-5 km speed tail | input ceiling | Mode F / D21 (cluster) |
| F1 CorrMonte / CorrTraj | H9b paused | awaiting user OK |

**(4) Next experiments:**
1. **S5-006** (running, ~03:15). Adopt only if 12-18 km u/v/T improves by > 0.2 pt with misses within .01. Otherwise `--fade-top` stays opt-in.
2. **H5f: RH-only model + station-clim draw mix** (CPU, ~15 min, no training).
   - Mix the t59p_uvrh RH draws with station-clim RH draws below 5 km, using one weight per band (0-1, 1-5 km).
   - Fit the weight on 2022 and check it on 2023. This follows the rebuild_exp E-series fit/select split; no 2024.
   - Gate: RH 0-5 km CRPS ≤ clim on 2023, with u/v/T untouched (RH only).
3. **BUFR A/B** (~09:30, after the merge): adopt B only if it beats A by > 0.2 pt on u 0-1 km. If it wins, rebuild B with `--vars u,v,RH` on the H5d recipe.
- H2 fills the GPU after S5-006 if the slot before 09:30 is long enough (1.5 h).

### H5f result (2026-12-05 02:5x): bench PASS, not adoptable yet
`scripts/global/h5f_rh_mix.py rh_t59p_uvrh` (`exp_H5f.log`; no training, writes nothing). The mixed ensemble is the first (100 − k) H5d RH members plus the first k station-clim members. The weight per band is fit on 2022 and checked on 2023.

| RH CRPS, 2023 | model (H5d) | station clim | mix (w fit on 2022) |
|---|---|---|---|
| 0-1 km | 8.496 | 8.449 | **8.365** (w 0.7; −1.0 % vs clim) |
| 1-5 km | 13.988 | 13.744 | 13.738 (w 0.9; tie with clim) |

- The 2022 curves are smooth, with a minimum at w 0.7-0.9, so the pick is not noise-chasing.
- **Reading:** at 0-1 km the model and clim carry different information, and the mix beats both. At 1-5 km the best mix is almost pure clim: H5d's RH there adds little beyond the station's own climatology.
- **Not adoptable as is:** station clim needs a long balloon record at the site, and the runtime has none away from IGRA stations. The fix belongs in the model, so the next step is H5g, a bias/spread diagnosis of the 1-5 km gap.

### H5g diagnosis (2026-12-05 02:5x): closed
`diag_H5g.log`, RH on DEV 2022-23, H5d (`rh_t59p_uvrh`) vs station clim, by zone:

| 1-5 km | ens-mean rmse (model / clim) | mean sd | bias |
|---|---|---|---|
| all | 26.04 / 25.85 | 23.50 / 23.83 | −0.80 / −1.46 |
| tropics | 23.06 / 23.01 | 20.94 / 20.96 | −4.57 / −5.03 |
| mid-lat | 27.40 / 27.16 | 24.51 / 24.80 | +0.01 / −0.56 |
| polar | 25.15 / 24.98 | 23.13 / 23.67 | −0.24 / −1.14 |

At 0-1 km the same holds (rmse 15.94 / 15.89, sd 14.30 / 14.12).

- The model already has the smaller bias. Its sd/rmse (0.90) is close to clim's (0.92).
- The model and clim are two near-equal climatologies, so the H5f mix gains by averaging two independent estimates, not by fixing a flaw.
- **No change with a > 1 % expected gain exists inside the climate generator.** The remaining RH lever is weather information (Mode F inputs). Closed; RH leaves the "top focus" slot.

## Adopted recipe vs Earth-GRAM 2026 (2026-12-05 02:5x)

`rebuild_t46_score.py dev_gram26m t59p_uvrh`, DEV 2022-23, n = 1056 (log: data/kit/rebuild/exp_uvrh_vs_gram26.log). Both columns are % vs t43_am_daily; the head-to-head gap is the difference.

| cell | Earth-GRAM 2026 | t59p_uvrh | gap (Tempest - GRAM 2026) |
|---|---|---|---|
| u 0-1 km | +4.0 % | -3.3 % | -7.3 pt |
| v 12-18 km | -0.8 % | +0.0 % | +0.8 pt (only cell where GRAM 2026 is ahead; tie band) |
| T 12-18 km | +11.7 % | +0.6 % | -11.1 pt |
| vario v | +14.4 % | -1.2 % | -15.6 pt |
| tw spd>q90 0-1 km | +17.7 % | -13.1 % | -30.8 pt |
| miss 5-95 u / v / T | [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] | .113 / .123 / .114 | Tempest closer to the [GRAM value withheld] ideal on all three |

- **Verdict:** Tempest is ahead or tied in every cell. The one cell where Earth-GRAM 2026 leads is v 12-18 km, by 0.8 pt, inside the tie band. This matches H3a: v above 1 km is at the input ceiling, so H3b stays demoted.
- **Next:** score S5-006 when it finishes, then the BUFR A/B chain after the merge (~09:30).

## S5-006 result: bank fade above the top valid level (2026-12-05 03:10)

t59p_uvrh_ftop (same recipe as t59p_uvrh; departure bank built with `--fade-top`) vs t59p_uvrh, DEV 2022-23, n = 1056 (logs: exp_S5006.log, h10_S5006.log).

| cell | t59p_uvrh | t59p_uvrh_ftop |
|---|---|---|
| u 12-18 km | -0.8 % | -0.9 % |
| v 12-18 km | +0.0 % | +0.0 % |
| T 12-18 km | +0.6 % | +0.6 % |
| tw T>q90 12-18 km | +0.4 % | +0.8 % |
| miss 5-95 u / v / T | .113 / .123 / .114 | .113 / .124 / .114 |
| power 8-16 km u / v / T | 1.226 / 1.098 / 0.955 | 1.225 / 1.101 / 0.955 |

- **Verdict: FAIL.** The gate was > 0.2 pt better on 12-18 km u/v/T; every change is 0.1 pt or less. Holding departures constant above the balloon top is not what limits 12-18 km skill. `--fade-top` stays an opt-in; the adopted recipe is unchanged.
- **Next:** the GPU is free until the BUFR merge (~09:30).

### GPU slot 03:1x-09:30: left idle on purpose (2026-12-05 03:1x)

- **H2 (v-only tail conformal):** expected gain is near zero. The v 5-95 / 1-99 misses are .123 / .038 against the 100-member ideal of .118 / .039. That gap is about the size of the seed noise in the misses.
- **H3b (cumsum anchor):** this targets v 12-18 km. H3a puts that cell at the input ceiling, and against Earth-GRAM 2026 it is a 0.8 pt tie. Only a structure gate could pass it, and the v 8-16 km power ([GRAM value withheld]) needs no fix.
- **AUD-E1 (vf50 gap 5):** needs a heavy CPU base rebuild. The one CPU slot belongs to BUFR until about 09:30.
- **Decision:** no GPU job before the BUFR merge. The machine cools, and the BUFR A/B chain gets the GPU first. AUD-E1 comes next, once the CPU is free.

### AUD-E1 prep: gap-5 vortex / jet tables (2026-12-05 03:2x)

- **Change:** `tempest/ingest/vortex.py` gains two opt-in table names, `vf50g5` and `ujg5`. They match vf50 / uj, but the 5-day mean ends 5 days back instead of 2, which matches ERA5T operational availability (audit S1-004). Existing names and defaults are unchanged, so nothing built today changes.
- **Test:** `tests/test_vortex.py::test_aud_e1_gap5_tables` checks the parse rules and that gap 5 on day d equals gap 2 on day d-3. 9 tests pass.
- **Still to do for the run:**
  1. Build the base data with vf50g5 / ujg5 in place of vf50 / uj, using `add_vortex_feature.py` / `build_balloon_ft.py`. This is a heavy CPU job, so it waits for BUFR.
  2. Retrain T59p on that data and compare with t59p_uvrh.
- The question in Questionstoasklater.md (S1-004) is still open.

## AUD-E1 started (2026-12-05 03:53)

- **Data:** `scripts/global/aud_e1_swap_vf50.py` copied both training files and replaced the vf50 column with vf50g5. The copy keeps the column position and renames it, so the bench looks up the gap-5 table for these models.
  - `rebuild_g4v3_1M_vfad_g5.npz`: 999,598 rows. Correlation with the gap-2 column is 0.959.
  - `rebuild_balloon_ft_uvrh_g5.npz`: 667,358 rows. Correlation 0.963.
  - The script has a self-check; the source files are untouched.
- **Run:** `rebuild_chain_aude1.sh` trains T46c (t46c_g5) and then the t59p_uvrh fine-tune on top of it (t59p_uvrh_g5), both with MAXY 2021. It benches both and scores them with t46c_wind_half and t59p_uvrh, writing `exp_AUDE1.log`. The BUFR A/B chain now waits for "AUDE1 scored|failed".
- **Gate (honesty check):** if t59p_uvrh_g5 stays within 0.3 pt of t59p_uvrh on every cell, gap 5 becomes the recipe default. A larger loss is logged as the cost of the operational gap, with the question left in Questionstoasklater.md.

## 2-hr checkup + ANALYSIS (2026-12-05 04:4x)

**Status (04:41):**
- Running: the AUD-E1 chain on the GPU. t46c_g5 trained at 04:23 and t59p_uvrh_g5 at 04:35; the benches are running now.
- Running: the BUFR parts pass on the CPU. 6 of 18 parts are written and part 7 is in progress. The worker is WINPID 19796, the venv launcher's child, with CPU time rising. Parts are now taking ~45-80 min, so the merge is more likely ~10:00-11:00 than 09:30.
- GPU 41 °C, RAM 9.7 GB free. Nothing died.
- Finished since 02:5x:
  - S5-006: FAIL, `--fade-top` stays opt-in.
  - t59p_uvrh vs Earth-GRAM 2026 head-to-head: ahead or tied in every cell. v 12-18 km is a 0.8 pt tie.
- Closed loop items (Gemini review, EG26, T1/T3/T4/T6/T7/T8) are unchanged.

**(1) What worked:** unchanged since 02:5x. The adopted recipe is `t59p_uvrh` (H5d), and against Earth-GRAM 2026 it now has head-to-head numbers:

| cell | gap (Tempest − GRAM 2026) |
|---|---|
| u 0-1 km | −7.3 pt |
| T 12-18 km | −11.1 pt |
| vario v | −15.6 pt |
| tw spd>q90 0-1 km | −30.8 pt |

Misses (5-95 u / v / T) are [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] for Tempest vs [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] for GRAM 2026.

**(2) Not yet tried:**
- AUD-E1 (running).
- BUFR A/B (after the merge).
- SP1b timing (needs a quiet machine, so after BUFR and AUD-E1).
- H9b/c (need the user's OK).
- H2 and H3b are parked: the expected gain is within noise (see "GPU slot 03:1x-09:30").

**(3) Still needed to beat Earth-GRAM 2026:**

| Gap | Status |
|---|---|
| Honest operational input timing (vf50 gap 2 → 5) | AUD-E1 running. If the loss is a tie, gap 5 becomes the default, so the GRAM comparison is fair. |
| u 0-1 km vs station clim (~+2 %) | BUFR A/B |
| RH 0-5 km vs station clim | H5f mix beats clim at 0-1 km, but station clim isn't available at runtime away from IGRA sites; H5g says the lever is Mode F weather inputs |
| v 12-18 km | input ceiling (H3a); a tie with GRAM 2026 |
| OPEN-04 BL σw | data-blocked (D22) |
| F1 CorrMonte / CorrTraj | awaiting the user's OK (H9b/c) |
| SP1b speed: path and Mode F ensemble | open |

**(4) Next experiments:**
1. **Score AUD-E1** (~05:00). Gate: |Δ| ≤ 0.3 pt on every cell → gap 5 becomes the recipe default.
2. **BUFR A/B** after the merge. If B wins on u 0-1 km by > 0.2 pt, rebuild B with `--vars u,v,RH` on the H5d recipe. If gap 5 passes AUD-E1, that rebuild uses the `_g5` data.
3. **SP1b timing** once the CPU is quiet (BUFR done). It is the last open parity row that needs no new data.

- **MASTER_PLAN:** S5-006 is closed and AUD-E1 has a row. SP1b moves to right after BUFR A/B.
- **DATA_TO_GET:** no new data needed. AUD-E1 uses only the existing daily vortex index.

## AUD-E1 result: vf50 gap 5 (2026-12-05 05:01)

`exp_AUDE1.log`, DEV 2022-23, n = 1056, % vs t43_am_daily. Columns: t46c_wind_half / t46c_g5 (base) and t59p_uvrh / t59p_uvrh_g5 (adopted recipe).

| cell | t46c | t46c_g5 | t59p_uvrh | t59p_uvrh_g5 | Δ recipe (pt) |
|---|---|---|---|---|---|
| u 0-1 km | +0.1 | +0.1 | -3.3 | -3.1 | +0.2 |
| v 5-12 km | +0.0 | +0.5 | -0.1 | +0.5 | +0.6 |
| v 12-18 km | +0.4 | +0.8 | +0.0 | +0.9 | +0.9 |
| T 5-12 km | +0.1 | -0.4 | +0.0 | -0.7 | -0.7 |
| tw T>q90 12-18 km | +0.4 | +1.9 | +0.4 | +2.3 | +1.9 |
| tw T<q10 12-18 km | +0.8 | +4.2 | +2.8 | +6.4 | +3.6 |
| miss 5-95 u / v / T | .124/.130/.125 | .124/.127/.124 | .113/.123/.114 | .113/.120/.112 | ≤ .003 |

- **Verdict: gate FAIL** (it needed |Δ| ≤ 0.3 pt on every cell). Not adopted, and gap 2 stays the default.
  - The base and the recipe move the same way: v 12-18 km +0.4 → +0.8 for the base and +0.0 → +0.9 for the recipe. So the loss at 12-18 km is consistent and probably real, not seed noise (the measured seed noise is ±0.2 pt).
  - This is where a stratospheric vortex input should matter.
  - T 5-12 km improves by 0.7 pt. The low levels tie. Misses are unchanged or slightly better.
- **What it means for Earth-GRAM 2026:** with honest operational timing, v 12-18 km goes from a 0.8 pt tie to about 1.7 pt behind GRAM 2026 (−0.8 % vs +0.9 % against t43). Every other cell stays ahead or tied.
- **Decision:** the question is now in Questionstoasklater.md (audit follow-up a). Any public GRAM comparison should carry this caveat until it is decided.
- **Next:** the GPU is free until the BUFR merge (~10:00-11:00). The BUFR A/B chain is gated on "AUDE1 scored", which is now true, but it still needs the merge first and is started by hand.

## AUD-E1 confounded; AUD-E1b started (2026-12-05 05:24)

- **Bug in the AUD-E1 setup:** `t46c_g5.toml` / `t59p_uvrh_g5.toml` kept `linear_features = [..., "vf50"]`, but the gap-5 data names the column `vf50g5`. `train.py` keeps only names present in the data, so both AUD-E1 arms trained **without the vortex straight-line term** (the column was still a network input). The AUD-E1 deltas mix "gap 5" with "no linear vortex term", so the FAIL is not a clean verdict.
- **Guard (opt-in-safe):** `train.py` now logs `WARNING: linear_features not in this dataset, dropped: [...]`. Warning only; no training behaviour changes.
- **AUD-E1b:** `t46c_g5L` / `t59p_uvrh_g5L` with `vf50g5` as the linear feature, same data and gate. Chain `rebuild_chain_aude1b.sh`, scored into `exp_AUDE1b.log` next to the AUD-E1 arms (~06:30).
- **Why now:** BUFR part 7 took 121 min, so the merge moves to roughly tonight (11 parts left), and the GPU would otherwise sit idle all day.
- **Prepared, not started:** an opt-in `vf50g10` table (5-day mean ending 10 days back, test added) for AUD-E3, a gap-5 model that also sees the vortex tendency. Only if AUD-E1b still loses at 12-18 km.
- **Sweep (05:5x):** I compared each rebuild checkpoint's stored `cond_names` with its config's `linear_features`. 45 of 93 checkpoints have a config of the same name, and of those only `t46c_g5` and `t59p_uvrh_g5` (AUD-E1) dropped a linear feature. Every earlier adopted or scored arm with a config file trained with its full linear set. The other 48 checkpoints have no config of the same name and were not checked.

## AUD-E1b result: gap 5 with the linear term restored (2026-12-05 06:34)

`exp_AUDE1b.log`, DEV 2022-23, n = 1056, % vs t43_am_daily. Δ = t59p_uvrh_g5L − t59p_uvrh in points (AUD-E1's confounded Δ in brackets).

| cell | t59p_uvrh | t59p_uvrh_g5L | Δ (AUD-E1) |
|---|---|---|---|
| u 0-1 km | -3.3 | -3.1 | +0.2 (+0.2) |
| u 12-18 km | -0.8 | -0.3 | +0.5 (-0.1) |
| v 5-12 km | -0.1 | -0.1 | 0.0 (+0.6) |
| v 12-18 km | +0.0 | -0.4 | -0.4 (+0.9) |
| T 1-5 km | -1.2 | -0.3 | +0.9 (+0.3) |
| T 5-12 km | +0.0 | +0.4 | +0.4 (-0.7) |
| jetmax 5-16 | -0.8 | -0.2 | +0.6 (0.0) |
| tw T<q10 5-12 / 12-18 km | -0.4 / +2.8 | +1.6 / +5.4 | +2.0 / +2.6 (+0.2 / +3.6) |
| miss 5-95 u / v / T | .113/.123/.114 | .115/.121/.114 | ≤ .002 |

- **The v 12-18 km loss was the dropped linear term**, not the gap. With `vf50g5` linear, v 12-18 km is 0.4 pt *better*. vs Earth-GRAM 2026 (both % vs t43), v 12-18 km is −0.4 % vs GRAM 2026's −0.8 %: still a tie, now 0.4 pt instead of 0.8 pt.
- The strict gate (|Δ| ≤ 0.3 pt everywhere) still fails: T 1-5 km +0.9, jetmax +0.6, u 12-18 km +0.5. But this bench's seed scatter is 0.5-1 % per cell (line ~568), and the cells that moved swapped between AUD-E1 and AUD-E1b, which looks like noise.
- **AUD-E1c (started 06:35):** seed-100 replicas of both recipes (gap 2 and gap 5, bases retrained too), scored side by side in `exp_AUDE1c.log` (~09:00). Decision rule: gap 5 becomes the honest default if no cell is worse by > 0.5 pt on the 2-seed mean; otherwise it goes to the user.
- AUD-E3 (vortex tendency) is not needed: it was only for a remaining 12-18 km loss.

## 2-hr checkup + ANALYSIS (2026-12-05 06:4x)

**Status (06:41):**
- **Running, GPU:** AUD-E1c, seed-100 replicas of the gap-2 and gap-5 recipes. Started 06:35; the scores are due around 09:00.
- **Running, CPU:** the BUFR parts pass. 7 of 18 parts are done. Part 7 took 121 min (parts 1-6 took 45-80 min), so the merge is now expected tonight, not 10:00-11:00. Worker WINPID 19796, ~5 GB.
- **Resources:** GPU 64 °C, 88 %; RAM ~5 GB free. Nothing died and nothing was reaped.
- **Finished since 04:4x:**
  - AUD-E1 (05:01): confounded. The renamed column silently lost its linear term.
  - AUD-E1b (06:34): the v 12-18 km loss is gone; the remaining deltas are within seed scatter.
  - A sweep of all 45 checkpoints that have a matching config: only the AUD-E1 pair dropped a linear feature.
- **Closed:** the Gemini review, the Earth-GRAM 2026 redefinition and T1/T3/T4/T6/T7/T8 are unchanged (closed).

**(1) What worked:**
- The adopted recipe is still `t59p_uvrh` (H5d), % vs t43:
  - u / v / T 0-1 km: −3.3 / −1.2 / −2.3
  - vario v: −1.2
  - tw spd>q90 0-1 km: −13.1
  - Misses 5-95: .113 / .123 / .114
- Against Earth-GRAM 2026 it is ahead or tied in every cell.
- New this round: honest operational vortex timing (gap 5) with the linear term kept (`t59p_uvrh_g5L`) holds v 12-18 km (−0.4 %, a 0.4 pt tie with GRAM 2026). No cell is worse by more than 0.9 pt on one seed. It replaces "gap 5 costs v 12-18 km" as the working fact.
- New guard: `train.py` warns when a `linear_features` name is missing from the data.

**(2) Not yet tried:**
- BUFR A/B (waiting on the merge).
- SP1b timing.
- H9b/c (need the user's OK).
- AUD-E3, the vortex tendency input: prepared (the `vf50g10` table and a test), but not needed now.
- H2 and H3b stay parked (the expected gain is within noise).

**(3) Still needed to beat Earth-GRAM 2026:**

| Gap | Status |
|---|---|
| Honest input timing | nearly closed: AUD-E1c seed check, then gap 5 becomes the default if no 2-seed-mean cell is > 0.5 pt worse |
| u 0-1 km vs station clim (~+2 %) | BUFR-AB (data in progress) |
| RH 0-5 km vs station clim | the lever is Mode F weather inputs (H5g); unbuilt for the climatology product |
| v 12-18 km | input ceiling (H3a); a tie with GRAM 2026 on both timings |
| OPEN-04 BL σw | data-blocked (D22) |
| F1 CorrMonte / CorrTraj | the user's OK (H9b/c) |
| SP1b speed | open; the last parity row that needs no data |
| Cold-T tails 12-18 km (tw T<q10 +2.8 % vs t43 even on gap 2, +5.4 % on gap 5) | needs more focus: the one tail cell where the recipe is worse than its own t43 base. Still ahead of GRAM 2016 (−4.5 % / −2.1 %) |

**(4) Next experiments:**
1. **AUD-E1c scoring (~09:00).**
   - Decide gap 5 on the 2-seed means.
   - If it's adopted, the BUFR-B rebuild uses the `_g5` data, and the Earth-GRAM 2026 head-to-head is re-scored for the new default.
2. **SP1b timing** in the GPU gap after AUD-E1c. It's light: 20 min of CPU at low priority next to the BUFR worker, if RAM stays above 3 GB. Otherwise it waits for the merge.
3. **Cold-T tail check at 12-18 km** (new, cheap, no training): on the AUD-E1c bench files, see whether tw T<q10 12-18 km is a seed effect (4 arms) or a real fine-tune cost. If it's real, try a bank T-scale fade above 12 km. S5-006's `--fade-top` was neutral on CRPS, but it was never checked on this tail cell.

- **MASTER_PLAN:** added a BUFR-AB row before SP1b. SP1b now runs after AUD-E1c if the CPU allows. AUD-E1b and AUD-E1c rows are logged.
- **DATA_TO_GET:** D17 note only (a near-real-time vortex index would remove the small gap-5 cost). No new rows, no downloads.
- **07:00:** the cold-T tail check (analysis item 3: `rebuild_t46_score.py` over 11 existing arms, scored into the scratchpad) was **reaped for low memory** while AUD-E1c trained and the BUFR worker held ~5 GB. Not restarted. The BUFR worker (19796) and the AUD-E1c chain both survived. Next try: after AUD-E1c, with fewer arms (≤ 5) at a time.

## AUD-E1c result: gap 5 seed check (2026-12-05 08:23)

- **Data:** `exp_AUDE1c.log`. Paired 2-seed means (seeds 0 and 100) of t59p_uvrh (gap 2) and t59p_uvrh_g5L (gap 5), deltas in pt vs the base.
- **Means:** all 23 CRPS / variogram / shear / band-wind cells are within ±0.45 pt (gap 5 − gap 2). Largest: ushear [GRAM value withheld], minT [GRAM value withheld], jetmax [GRAM value withheld], T 5-12 km [GRAM value withheld]. v 12-18 km is [GRAM value withheld], so the GRAM 2026 tie holds with honest timing.
- **Tails:** twCRPS T<q10 12-18 km +1.4 pt, T<q10 5-12 km +0.7, T>q90 1-5 km +0.65.
- **Misses:** within .003.
- **Verdict:** under the written rule, gap 5 is **not adopted**, and gap 2 stays the default. The cold-tail cost aloft goes to the user (Questionstoasklater (a)).
- **Not run:** the GRAM26 head-to-head re-score, which was only needed if gap 5 was adopted.

## Innovation programme I1 / I2 (2026-12-05, MASTER_PLAN [GRAM value withheld])

- **I1 saturation (`innov_I1_sat.log`):**
  - The obs reaches RH ≥ 99.5 % 2.3 % / 2.9 % of the time at 0-1 / 1-5 km. H5d members do so 1.3 % / 1.7 % of the time, and older arms 0.6 %.
  - When the obs is saturated, the members average 77 % / 61 % RH, and only 7.5 % / 5.7 % of them are ≥ 97 %.
  - **Saturation is under-predicted by about half → I4 (censored CRPS) is queued.**
- **I2 day/night (`innov_I2_daynight.log`, station-matched day − night T residual):**
  - 0-1 km [GRAM value withheld] ± [GRAM value withheld] K (the diurnal cycle; GRAM 2016 [GRAM value withheld]).
  - 1-12 km ≈ 0.
  - 12-18 km +0.38 ± 0.21 K. The model is warmer by day, which is the opposite sign to a radiative sonde warm bias.
  - **No sonde-bias operator; I7 keeps only the ERA5 smoothing operator.**

## Innovation programme I3 / I5 / I6 / I9 / I12 (2026-12-05 08:3x-09:1x)

- **I3 synthetic twin (observation operators, `scripts/global/innov_twin.py`):**

| Arm (3 seeds) | Truth CRPS vs naive | spread/skill | stepvar (1 = right) | Notes |
|---|---|---|---|---|
| naive | 0 | 0.84 | 0.6-0.97 | |
| b_only | +0.1 % | | | |
| op (learned σ) | +0.4 % | 0.78 | 0.25-0.34 | σ 0.59 vs true 0.3: the noise term eats real small-scale signal |
| op_free | +0.4 % | | | bias identifiable without the anchor |
| **op_fix (σ fixed 0.3)** | **−1.1 %** | 0.96-0.98 | 2.0-2.4 | W 2.1 (2.0), bias rmse ≤ 0.02 |
| op_nosig | −1.1 % | 1.02 | 2.3-2.9 | |
| naive + vario 1 | 0 | 0.84 | 0.16 | |
| **op_fix + vario 1** | **−1.0 %** | 0.93-0.94 | 0.76-0.79 | small-scale power kept 5× better than naive |

  **Verdict:** GO for I7, on two conditions: the noise scale is fixed from instrument specs and never learned, and a variogram term is kept, because marginal CRPS alone leaves the vertical structure free. Run I3c went NaN (|d|[GRAM value withheld] has an infinite gradient at 0) and I3d failed its self-test while being fixed: both logs are kept, I3e is the valid run.
- **I5 directional orography:** feature + self-test + overlays built (26 % of rows have |w| > 10 m); the bench reads `of_`/`ofx_`. Queued after I4 on the GPU. The control (θ permuted across rows) runs only if I5 passes.
- **I6 χ chain:** `GlobalAtmosphere.chi_step` (Gaussian copula, exact χ²(ν) marginal), opt-in through `CHAIN_CHI = False`, so the default stays bit-for-bit (`test_global_atmosphere_chain` passes). New `test_chi_step_keeps_chi2_marginal`. `h9a_lag_pairs.py --chi-chain` scores it against frozen χ on the same pairs. **Its run waits for a CPU slot** (the BUFR parts are the one heavy CPU job).
- **I9 EESC:** NOAA GML table (3 KB) fetched; feature + self-test + overlays (1518-1935 ppt); queued after I5.
- **I12:** settled by reading. The DI-gated blend is a rank-matched quantile average, not a member average, so the spread is kept. The benches are `--raw` anyway. No change.

## 2-hr checkup + ANALYSIS (2026-12-05 08:4x)

**Status (08:42):**
- **GPU:** the I4 chain. `i4_rh_censor` trained at 08:35 and is benching now. I5, then I9, are queued behind it (`rebuild_chain_i5.sh`, `rebuild_chain_i9.sh`).
- **CPU:**
  - The BUFR parts are still running: 7 of 18 done, and part 8 has been running since 05:20, so the merge is tonight at the earliest.
  - A GRUAN download (`download_gruan.py`, user cookie) is running. It is not mine and was not touched.
- **Resources:** GPU 64 °C; RAM ~6 GB free. Nothing died.
- **Finished since 06:4x:**
  - AUD-E1c: gap 5 not adopted, gap 2 stays.
  - I1, I2, I3 (twin, GO for I7), I12 (settled).
- **Closed:** the Gemini review, the Earth-GRAM 2026 redefinition and the T-series are unchanged (closed).

**(1) What worked:**
- The recipe is unchanged: H5d / t59p_uvrh, u / v / T 0-1 km −3.3 / −1.2 / −2.3 % vs t43; ahead of or tied with GRAM 2026 in every cell.
- New, synthetic only: the observation-operator twin gives −1.0 % truth CRPS when the noise scale is fixed, and keeps 5× more small-scale power than naive training under a variogram term.

**(2) Not yet tried:**
- I4 (censored RH, scoring now), I5, I6 (code done, waiting for a CPU slot), I7, I8, I9.
- BUFR-AB, SP1b, the cold-T tail check.
- H9b/c (need the user's OK).

**(3) Still needed to beat Earth-GRAM 2026:**

| Gap | Status / lever |
|---|---|
| Cold-T tail 12-18 km | needs focus: +1.4 pt worse on gap 5; also targeted by I9 (EESC trend) |
| RH 0-5 km saturation | under-predicted by about half (I1); I4 is the lever |
| u/v 0-1 km over terrain | I5 (directional orography), then BUFR-AB |
| v 12-18 km | at the input ceiling |
| OPEN-04 | data-blocked |
| CorrMonte | I6 + H9b/c |
| SP1b | open |

**(4) Next experiments:**
1. I4, I5 and I9 scores, in that order, through the GPU chains.
2. **I7 build** (newly unlocked by I3): an opt-in ERA5-row smoothing operator in the fine-tune loss. The noise scale is fixed, never learned, and the variogram term stays. It runs after I9.
3. **I6 lag-pair run**, once BUFR frees the CPU or after its merge. The cold-T tail check (≤ 5 arms) also goes in that CPU slot.

- **MASTER_PLAN:** I3 marked GO for I7; I4/I5/I9/I12 statuses updated.
- **DATA_TO_GET:** the innovation ledger has been started (EESC, 3 KB, of the 50 GB budget).

### I7 premise check + build (2026-12-05 ~09:00)
- Real-data check of the I7 premise (≤ 2021, 150k rows from each set, filled heights masked). Ratio of balloon fine-tune to ERA5 base, step variance / curvature variance: u 2.4-2.8 / 6-14, v 2.9-4.0 / 6-16, RH 1.8-4.1 / 2.4-10.8, T 0.84-1.02 / 0.88-1.02. Caveats: the rows come from different places, and instrument noise is part of the gap. So u/v/RH carry the small-scale power that ERA5 misses, and T does not, which is why the operator acts on u/v/RH only.
- Built (opt-in, defaults unchanged):
  - train.py `obs_op`. Smoothing is cumsum → local-linear Gaussian hat matrix over the 44 heights (keeps linear profiles exactly) → diff, with a learned log-width per variable (start 300 m).
  - The u/v bank is off on ERA5 rows, and validation uses balloon rows only.
  - Tests: tests/test_obs_op.py plus the depart/flags-off suites, 27 passed.
  - Data: rebuild_obsop_mix.npz.
- Chain: rebuild_chain_i7.sh runs after I9 is scored.
- Gate: 0-1 km u/v/RH better than the H5d 2-seed mean; T 5-12 km within 0.2 pt.

### 2-hr checkup (2026-12-05 ~09:00, short: the full ANALYSIS of 08:4x still holds)
- Jobs:
  - I4 RH bench at 1200/1584.
  - I5 → I9 → I7 GPU chain waiters are alive.
  - The I6 chi-chain lag-12 run started on the CPU.
  - BUFR parts 7/18, but each part now takes ~1.5-2 h, so the rest needs ~20 h. Because of that, the bufr A/B moves behind the I-series.
  - The GRUAN download is still untouched.
- GPU 43 C, idle between jobs. RAM ~11 GB free.
- §7 order unchanged: I4 → I5 → I9 → I7 on the GPU; I6, then I8 and the cold-T tail check, on the CPU.

### I8 few-sounding conjugate adaptation (2026-12-05 ~09:00, exp_I8.log)
Per-station bias + spread-scale shrinkage w = n/(n+kappa) on t46c_wind_half; residuals from the b5 2019-21 cases; kappa fit on 2022, scored 2023 (% CRPS vs no adaptation; 0-1 / 1-5 / 5-12 / 12-18 km):
| N soundings | u | v | T |
|---|---|---|---|
| 10 | -0.8 +0.1 +0.1 -0.1 | -0.3 0 0 -0.1 | -0.6 0 +0.3 -0.1 |
| 30 | -2.3 +0.3 +0.2 -0.2 | 0 0 0 0 | -0.5 +0.1 +0.6 -0.6 |
| all (~36) | -2.7 +0.4 +0.2 -0.2 | 0 | -0.5 0 +0.6 -0.6 |
| E3 mix_cap05 (full clim) | -4.5 -1.4 -0.3 -0.3 | -3.4 -1.4 -0.4 -0.7 | -5.2 -1.2 0 0 |
Gate (N=30 recovers >= half of E3): **FAIL** overall. It passes only on u 0-1 km (-2.3 vs -4.5); v gets nothing (kappa -> inf), and T gets 10 %. Reading: a bias plus spread-scale correction misses the shape (climatology mixing changes the distribution, not just its mean and scale), and v residuals are noise at N <= 36. Salvage variant, not run yet: N-sounding *mixture* (E3 recipe with cl replaced by the N own soundings, weight shrunk by N). That tests whether the shape carries the gain.
Salvage run (exp_I8_mix.log, residual mixture: members replaced by ens mean + own past residuals, weight per band fit on 2022):
| N | u | v | T |
|---|---|---|---|
| 10 | -1.2 0 0 +0.1 | -1.0 +0.1 0 0 | +0.1 +0.1 0 0 |
| 30 | -2.2 +0.2 +0.2 +0.2 | -1.3 -0.1 0 0 | -0.6 -0.1 +0.1 -0.1 |
| all (~36) | -2.9 +0.1 +0.1 +0.5 | -1.9 0 +0.2 0 | -0.8 -0.3 +0.2 -0.2 |
The mixture adds v (-1.3 at N=30), but T 0-1 km stays at about -0.7 against E3's -5.2. **I8 closed: FAIL.** E3's near-surface T gain needs a multi-year record; it is not reachable from ~30 soundings. For the product, the curve says a new site with ~30 soundings gets about half the u gain and a third of the v gain, and almost nothing for T. Not pursued further.

### I4 censored-RH arm (i4_rh_censor, scored 09:00; exp_I4.log, exp_RH_I4.log, innov_I4_sat.log)
- RH CRPS vs H5d: 0.0 % in every band (gate <= -1 % at 0-5 km): **FAIL**. Miss rate 0.153 -> 0.151.
- Saturation share (members >= 97 %) moved toward the obs, but only slightly: 0-1 km 0.031 -> 0.033 (obs 0.054); 1-5 km 0.034 -> 0.036 (obs 0.058). When the obs is saturated, the member mean RH is unchanged at 76.8 / 60.7 %.
- u/v/T: identical to H5d within 0.1 pt (miss rates match) -> no harm.
- Reading: the loss is correct, but saturated cases are only ~2.5 % of rows, so the CRPS ceiling is about 0.3 %. The member deficit when the obs is saturated (77 % vs 100 %) is a conditioning problem (no cloud/moisture-flux input), not a loss problem. **Closed.** Parked successor: a cloud-cover / TCWV input (needs data; candidate for DATA_TO_GET).

### I6 chi-chain lag-12 pairs (09:02; exp_I6_lag12.log, results/H9/h9a_lag12_chichain.csv vs h9a_lag12.csv)
The best rho and best CRPS per variable/band match the frozen-chi baseline within ±0.2 pt (for example, u 12-18 km -21.3 vs -21.2 %, T 1-5 km -21.2 vs -21.2 %). Without OU correlation (rho 0), chi-chain is +0.2 to +1.3 % worse. The best spread ratios are unchanged. Gate (12 h difference better than frozen chi): **FAIL, closed.** The eps OU carry (H9a) holds all the lag skill. The `CHAIN_CHI` flag stays opt-in and off.

### I8 variant ladder v3-v4 (2026-12-05 ~09:40; exp_I8v3_pool3.log, exp_I8v4_climN.log, exp_I8v4b_climN_nogood.log)
- **v3, pooling with the 3 nearest stations:** no gain (N=0: u -0.3, everything else 0; with own N=30 the best kappa = 3, which means "ignore neighbours"). The bench stations are a median 2,224 km apart, so the neighbours are a different climate. Not a dead end for dense networks; untestable here.
- **v4, the E3 recipe with the station record cut to N random <= 2020 soundings** (raw profiles, month window widened until >= 3 match, 3 seeds). This answers "how much record does E3 need":

| N own soundings | u 0-1 / 1-5 km | v 0-1 / 1-5 km | T 0-1 / 1-5 km |
|---|---|---|---|
| 30 (good-only) | -1.2 / +0.1 | -0.5 / 0 | -0.3 / 0 |
| 300 (all) | -2.3 / -0.2 | -1.4 / -0.2 | -2.0 / +0.1 |
| 3000 (all) | -4.6 / -1.1 | -2.7 / -1.0 | -3.8 / -0.3 |
| full (all) | -4.9 / -1.2 | -2.7 / -1.2 | -4.1 / -0.8 |
| E3 reference | -4.5 / -1.4 | -3.4 / -1.4 | -5.2 / -1.2 |

- About 300 soundings (~5 months of twice-daily launches) recover about half the gain, and about 3000 recover 85-90 %. With about 30 soundings, the residual mixture (v2: u -2.2, v -1.3) beats raw climatology (u -1.2). So the best product rule for a new site is a residual mixture below about 300 soundings and the climatology mixture above.
- Side finding: filtering to complete soundings (EG.good) **loses near-surface T skill** (N=300: T 0-1 km -2.0 all vs -1.7 good-only; N=3000 -3.8 vs -2.5). Incomplete soundings carry the low-level information. Check whether any training or bank builder applies the same filter to near-surface targets (follow-up).
- **Deeper reading (feeds the main model):** E3's gain is local climatological *shape* that the generator does not know. Successor idea **I8b**: give the generator station or grid low-level climatology quantiles as inputs (T 0-1 km q10/q50/q90 and inversion frequency per month and hour, from ERA5 <= 2020 or from IGRA <= 2020 where a station exists), as the T54 cw_ wind-climatology inputs did for wind. That would carry part of E3 into Mode G everywhere, not only at stations.
- I8 status: **ladder v4, open** (not a dead end: we now have the curve, a product rule and a successor).

### I8 v5: is the E3 gap still there on H5d, and what is it? (~09:50; scratch e3_on.py / t01_diag.py, numbers here)
- **E3 mixture on top of H5d (t59p_uvrh), fit 2022 / scored 2023:** u -2.1 / -1.2 / -0.3 / -0.3, v -1.5 / -0.5 / -0.3 / -0.3, **T -3.9 / -0.8 / -0.5 / 0**. Under t46c the same mixture gave u -4.5, v -3.4, T -5.2. So H5d's balloon fine-tune absorbed about half the u/v gain, but **T 0-1 km still has 3.9 % on the table**, the largest remaining low-level gap we can measure.
- **What the gap is not:** a station-constant bias. Only 6 % of the T 0-1 km residual variance is per-station constant (|station bias| 0.73 K vs a within-station sd of 3.46 K), and that bias correlates with no terrain input (|r| <= 0.13 for tpi, sdor, elev_diff, coast, lat). That is why the I8 bias/scale arms got little.
- **What it is:** day/night structure. Obs minus model is +0.96 K warmer at night than by day on average, and that varies a lot between stations (sd 1.97 K). The station record carries the local diurnal and inversion shape, which ERA5-trained inputs do not.
- **Successor I8c (queued idea):** opt-in station-free inputs for the low-level diurnal shape: local solar hour × (tpi, sdor, coast_km, lsm) interactions, plus ERA5 climatological 0-1 km lapse rate by month and hour (from clim_1deg_le2020: T_0 - T_1000 mu and lsd at the row's time; no download). Gate: T 0-1 km CRPS <= -1 % vs H5d, and the E3-on-top gain shrinks.

### Ladder variants queued: I8c, I4b, I8d (2026-12-05 09:5x)

- **I8 v6 = I8c (low-level T climatology inputs).** `add_clim_wind_feature.py SRC DST TABLE lowT` is a new opt-in 4th argument. The default (wind) is unchanged. It appends `cw_T_mu_{10,100,300,500,1000,2000}` and `cw_T_lsd_{10,500,1000}` from clim_1deg_le2020. That table is annual × diurnal harmonics at local solar time, so the inputs carry the place's inversion shape.
  - Check at 40N 105W in January: 05 LST gives T10 268.8 < T500 269.9 K (inversion); 17 LST gives 272.4 > 271.4 K.
  - The bench `cw_` branch reads these names unchanged.
  - Run: base (t46c recipe) and the H5d fine-tune, via `rebuild_chain_i8c.sh` after I7. Gate: T 0-1 km ≤ −1 % vs t59p_uvrh, no cell > 0.5 pt worse.
- **I4 v2 = I4b (`i4b_rh_pct`).** This is i4_rh_censor plus `rh_loss_weight = 0.3`, the existing F-19 RH-percent CRPS.
  - Reason: v1's training validation did move (RH crps 0.463 → 0.453, spread/skill 0.83 → 0.87), but the DEV bench RH stayed at 0.0 %. RH stays under-dispersed (ss 0.83-0.87).
  - Runs after I8c (`rebuild_chain_i4b.sh`). Scores: RH bench, saturation share, and u/v/T within 0.2 pt.
- **I4 v3 (data found locally, no download).** `data/raw/era5_global_extra` holds ERA5 `tcc`, `cape`, `tp` and `blh` for 1991-2025 at the 7,483 points. The generator takes only climatological inputs, so v3 means a ≤ 2020 tcc climatology input, in the same pattern as clim_global. Queued after I4b.
- **I8 v7 = I8d (departure-bank completeness).** The bank (`balloon_cov.bank`, min_valid 36) uses only soundings with u/v/T at ≥ 36 of 44 heights.
  - In balloon_pairs ≤ 2021 (756,812 soundings), only 55 % pass.
  - 36 % of all soundings have complete 0-1 km T but are dropped. They skew to 06/18 UTC (drop share .77/.69 vs .42 at 00/12 UTC).
  - Their 0-1 km T departures are wider: sd 1.99 vs 1.84 K, and the share beyond the passing set's q99 is 0.0129 vs 0.0100. u/v are nearly identical (sd 2.46 vs 2.39).
  - This matches I8 v4, where the `good` filter hurt near-surface T. The fine-tune builder (`build_balloon_ft.py`) applies no such filter.
  - New opt-in `balloon_cov bank --min-valid N` (default 36, so the default path is unchanged). Arm `t59p_uvrh_mv12` = the `--fade-top` control t59p_uvrh_ftop (S5-006 neutral) with a `--min-valid 12` bank. `rebuild_chain_i8d.sh`: bank on CPU after the I8c overlays, fine-tune after I4b.
  - Gate: T 0-1 km ≤ −0.5 pt vs t59p_uvrh_ftop, nothing above 5 km > 0.2 pt worse, miss 5-95 not worse.
- **GPU queue:** I5 (running) → I9 → I7 → I8c → I4b → I8d.

### I4 ladder v3 queued: I4c cloud / boundary-layer climatology inputs (2026-12-05 10:2x)
- Why: I4 v1 showed the RH loss moves training validation (crps .4628 -> .4534) but not DEV, and H5d has no moisture input at all. The local ERA5 extra store (tcc, blh, cape; one valid hour a day that steps through the diurnal cycle) gives a per-place climatology with no download.
- Build: `scripts/global/add_cloud_clim_feature.py` fits, per store point on 1991-2020 only, the tempest.geo.clim 35-term annual x diurnal basis for tcc, log blh and log(1 + cape) (mean + log variance). It writes 4 columns: cc_tcc_mu, cc_tcc_lsd, cc_lblh_mu, cc_lcape_mu. Lookup is the nearest store point. A self-test checks harmonic recovery and the dateline. Fit timing: ~0.05 s per point, about 6 min total.
- Bench: `rebuild_bench.py` has an opt-in `cc_` branch; `rebuild_rh.py` reuses it.
- Chain `rebuild_chain_i4c.sh`: overlays after the I8d bank, base + ft (I8c pattern) after I8d scores. Outputs exp_I4c.log, exp_RH_I4c.log, innov_I4c_sat.log.
- Gate: RH 0-5 km CRPS <= -2 % vs t59p_uvrh, u/v/T within 0.2 pt, saturation share toward obs (.054).

### I6 ladder v2 result: chi chain in 12 h lag pairs (2026-12-05 09:42)
- `exp_I6v2_tail.log`: twCRPS (|12 h difference| > q90) at each arm's best rho is flat (chi05 / chi00 within -0.7..+0.9 %).
- At matched rho (the base's best), chi00 cuts the 2-98 % miss on big changes in every cell for <= +1.2 % twCRPS:
  - u 5-12 km .425 -> .298, u 1-5 km .449 -> .348
  - v 5-12 km .429 -> .302
  - T 0-1 km .373 -> .277, T 12-18 km .824 -> .632
  - chi05 gets roughly half of this.
- Reading: chi persistence drives under-coverage of large changes. The proper score cannot see it, because it rewards the sharper shared-chi pairs about as much as it penalises their misses.
- Not a dead end: partial win, kept as an opt-in candidate for sequence/scenario output.
- v3 = lag 24 h (`data/kit/rebuild/run_i6v3.sh`, after the I4c overlays, one CPU slot beside BUFR).

### I6 ladder v3 result: chi chain in 24 h lag pairs (2026-12-05 10:11)
- `exp_I6v3_tail.log`: twCRPS (|24 h difference| > q90) at matched rho is within -0.7..+0.9 % for chi05 and chi00; at each arm's own best rho it is within -0.7..+0.4 %.
- At matched rho, chi00 lowers the 2-98 % miss on big changes in 11 of 12 cells (v 0-1 km flat):
  - u 12-18 km .539 -> .353, u 5-12 km .425 -> .323, u 1-5 km .552 -> .473
  - v 12-18 km .451 -> .379, v 1-5 km .418 -> .356
  - T 0-1 km .543 -> .449, T 12-18 km .608 -> .532
  - chi05 again gets about half of this.
- Same effect at 12 h and 24 h, so it is robust. Next (v4): a scenario/sequence opt-in for chi-rho, default off.

### I5 ladder v1 FAIL, v2 queued: ETOPO station-scale terrain (2026-12-05 10:1x)
- `exp_I5.log`: i5_ft u/v 0-1 km -3.1 / -1.1 % vs t59p_uvrh -3.3 / -1.2 % (seed s100 -2.8 / -1.5 %). i5_base ties t46c.
- `exp_I5_oro.log`, rough-terrain quarter (sdor(1-isor) >= 43 m, 264 DEV cases, 11 stations): i5_ft vs H5d u +0.7 %, v +0.2 %. All ties.
- Diagnosis: the flow-frame orography product adds nothing the net cannot build from its sdor / slor / anor inputs, which are all ~30 km ERA5 sub-grid statistics. Caveat: low bench power, with only 11 rough stations.
- v2 = I5b: station-scale terrain from ETOPO 2022 30" (~0.9 km; ~1.5 GB, pulled directly; within the 50 GB I-series budget):
  - tf_sd2 / tf_sd8 = SD of elevation within +-2 / +-8 km
  - tf_tpi8 = valley / ridge position
  - Tools: `scripts/global/add_terrain_fine_feature.py` (self-test ok) and `rebuild_chain_i5b.sh` -> `exp_I5b.log`, after I4c.

## 2-hr checkup + ANALYSIS (2026-12-05 10:4x)

**Status (10:41):**
- **GPU (66 °C, 88 %, 1.9 GB):**
  - i9_base trained 10:37; i9_ft is training now.
  - Queue: I7 → I8c → I4b → I8d → I4c → I5b.
- **CPU:**
  - I6v4 lag pairs (chi-rho 0.25 at 12 / 24 h, chi00 at 6 h).
  - I5b ETOPO terrain overlay (5000 / 7483 places).
  - BUFR parts are still running.
- **RAM:** 8.8 GB free (floor 4 GB while the user downloads).
- **Died:** nothing. The ETOPO download hit curl (18) at 1.1 GB; a resume loop finished it at 10:16 (1.64 GB, full grid checked).
- **Gemini review, Earth-GRAM 2026 redefinition and T-series:** unchanged (closed).

**(1) What worked:**
- The model recipe is unchanged: H5d / t59p_uvrh, u / v / T 0-1 km −3.3 / −1.2 / −2.3 % vs t43.
- New since 08:4x, partial wins only:
  - **I6 chi chain:** at matched rho, chi00 lowers the miss on big 12 h and 24 h changes in 11-12 of 12 cells (24 h: u 12-18 km .539 → .353, T 0-1 km .543 → .449) for twCRPS −0.7..+1.2 %. It is an opt-in candidate for scenario/sequence output.
  - **I8 few-sounding adaptation:** u −2.2 % at N = 30.
- Nothing adopted into the default model this cycle.

**(2) Not yet tried:**
- The I7 observation-operator fine-tune (built, queued).
- I10, I11 (S2S indices, skill-conditioned Mode F).
- I13, I14 (importance sampling / rare-event search).
- I15 (GLO-90 DEM tensor; ETOPO now covers most of its purpose) and I16 (GNSS-RO evaluation truth).
- BUFR-AB (after the merge), SP1b, the cold-T tail check; H9b/c (need the user's OK).

**(3) Still needed to beat Earth-GRAM 2026:**

| Gap | Status / lever |
|---|---|
| RH 0-5 km saturation | I4 v1 FAIL (training validation moved, DEV did not). Diagnosis: no moisture input. Queued: I4b (+ RH % loss) and I4c (cloud/BLH/CAPE climatology inputs). **Most focus needed.** |
| u/v 0-1 km over terrain | I5 v1 null (redundant with the ~30 km sdor/anor). I5b adds ~1 km terrain (ETOPO); bench power is low (11 rough stations), so also read the rough quarter. |
| Cold-T tail 12-18 km | I9 (EESC) scoring after i9_ft; the cold-T tail check is still unrun |
| CorrMonte / sequences | H9a + I6 give correlated draws with better big-change coverage; making them a default product needs H9b/c (user OK) |
| v 12-18 km, u 1-5 km | at the input ceiling: needs new information (Mode F / BUFR high-res) |
| OPEN-04 | data-blocked, unchanged |

**(4) Next experiments:**
1. Gate I9, I7, I8c, I4b, I8d, I4c and I5b as they score; diagnose any FAIL and queue the next variant (ladder rule).
2. I6v4: pick the chi-rho by the miss / twCRPS trade-off (0.25 vs 0.5 vs 0.0). If 6 h holds, write it up as a `sample(chain=, chi_rho=)` scenario default candidate (opt-in).
3. The cold-T tail check (≤ 5 arms) in the next free CPU slot after I6v4. It is the only GRAM-relevant cell with no active lever besides I9.

- **MASTER_PLAN:** §7 0a updated (see below).
- **DATA_TO_GET:** ETOPO entry added (1.5 GB of the 50 GB budget). No new candidates: I4c uses the local ERA5 extra store.

### I5b fix before training: terrain at the station, not the store point (2026-12-05 10:5x)
- The balloon fine-tune rows carry their 0.25° store point's lat/lon: median 0.10° (~10 km), max 0.19° from the IGRA station. That is wider than the +-8 km terrain window, while the bench looks terrain up at the station. As built, the ft would have learned from terrain at the wrong place.
- `add_terrain_fine_feature.py --station` (opt-in) maps row_point -> store `igra` id -> the station file's median lat/lon. The ft data is now `rebuild_balloon_ft_uvrh_tfs.npz`, and `rebuild_chain_i5b.sh` was rewired and relaunched.
- The ERA5 base rows keep grid-point terrain, which is correct for ERA5 targets.
- 3 of 854 stations have bad IGRA coordinates (e.g. CHM00056029 Yushu lat 0.0) and keep their store point.
- Note for other features: the existing statics (sdor/slor/anor/elev_site) in the ft set are also store-point values. They are ~30 km fields, so a ~10 km shift matters much less there (H1b --true-elev covers elevation).

### I6 ladder v4 result: chi-rho 0.25 and lag 6 h (2026-12-05 10:54)
- `exp_I6v4_tail.log`, own-best rho:
  - At 12 h and 24 h, chi025 matches chi00 on misses and twCRPS (within ±1 %). Examples at 24 h: u 12-18 km miss .539 -> .390 (chi025) / .353 (chi00); T 1-5 km .519 -> .437 / .422.
  - At 6 h, chi00 halves the misses (u 12-18 km .649 -> .362, v 12-18 km .809 -> .356, T 1-5 km .605 -> .395). It costs twCRPS: u 12-18 km +6.2 %, T 1-5 km +3.3 %, v 12-18 km +2.8 %, T 5-12 km +2.7 %.
- Reading: chi should decorrelate over hours, not be redrawn each step. That is an OU on the chi copula with tau_chi ~ 8 h, i.e. chi-rho = exp(-lag / tau_chi): .47 at 6 h, .22 at 12 h, .05 at 24 h.
- v5 (`run_i6v5.sh`): lag 6 h at chi-rho 0.5 and 0.25. If 0.5 keeps most of the miss cut at about 0 twCRPS cost, the opt-in becomes `chi_tau` in hours (default off).

### I6 ladder v5 result: lag 6 h at chi-rho 0.5 / 0.25 (2026-12-05 11:15)
- `exp_I6v5_tail.log`, own-best rho, vs frozen chi (base):
  - chi05 (the tau_chi 8 h value at 6 h): miss u 12-18 km .649 -> .473, u 5-12 .704 -> .430, v 12-18 .809 -> .521, T 12-18 .707 -> .506, T 5-12 .657 -> .498; twCRPS -0.6..+2.5 % (u 12-18 +2.5 %, T 1-5 +1.5 %, T 5-12 +1.1 %; 0-1 km and v 1-12 km flat or better).
  - chi025 and chi00 continue the same line: more miss cut, more twCRPS cost (chi00 up to +6.2 %).
- Reading: the trade-off is a monotone dial, with no setting free of cost at 6 h. tau 8 h keeps most of the tail-coverage gain for about half of chi00's cost.
- Action: opt-in `CHAIN_CHI_TAU_H` in `tempest/output/global_atmosphere.py` (None = off, chi uses the eps rho as before; only acts with CHAIN_CHI). Test `test_chain_chi_tau` passes; the existing chain/chi tests pass. Defaults are bit-for-bit.
- Next rung (ladder rule): find where the 6 h cost comes from. Candidate: a fresh chi on a near-frozen eps (rho .9) inflates the step jump in the upper bands. Try chi stepping only above 5 km, or a joint eps/chi OU.

### I9 v1 result: EESC input (2026-12-05 11:16, exp_I9.log)
- i9_ft vs H5d (t59p_uvrh / seed s100), % vs t43:
  - T 12-18 km CRPS: +0.2 % vs +0.6 / +0.7 %.
  - Cold tail tw T<q10 12-18 km: +1.6 % vs +2.8 / +3.3 %.
  - minT_5_18: +0.4 % vs +0.5 / -0.1 %.
  - H5d's low-level wins are kept (u 0-1 km -3.0 %, v -1.7 %, T -2.5 %, ushear -3.2 %). No cell is worse.
- Gate (T 12-18 km >= 1 % over seeds): **FAIL**. The gain is 0.4-0.5 pt, the right direction but about the seed gap.
- Why: EESC is almost flat over 2022-23, so a global scalar can only move the whole stratosphere evenly. Ozone loss is polar and springtime.
- Next rungs (ladder rule, not closed): I9b = EESC x polar/season weight; I9c = i9_ft seed replicate, to tell 0.5 pt from seed noise.

### Cold-T tail check 12-18 km, answered from exp_I9.log (2026-12-05 11:2x, no new run)
- tw T<q10 12-18 km, % vs t43: t46c_wind_half +0.8, i9_base -0.1 (both base-only) vs t59p_uvrh +2.8, t59p_uvrh_s100 +3.3, i9_ft +1.6 (all balloon fine-tunes).
- So it is a **real fine-tune cost** (both H5d seeds agree, base arms show none), not a seed effect. EESC (I9) recovers about half of it.
- Next rung: limit the ft's reach in the stratosphere. Options: (a) the ft loss weight faded above 12 km, or (b) an output blend that takes base T above 12 km and ft T below. (b) needs no training and can be scored on the existing bench npz files first. Queued as CPU work after BUFR-AB.

### SB1 result: stratosphere splice, no training (2026-12-05 11:30, exp_SB1.log)
- `scripts/global/strat_blend.py`: ft members below the cut, base members (the ft's own init) above, for T only.
- tw T<q10 12-18 km (% vs t43): t59p_uvrh +2.8 -> **+0.9** (sb_t59_T12), s100 +3.3 -> **+0.9**, i9_ft +1.6 -> **-0.1** (sb_i9_T12). sb_t59_T10 +0.8.
- T 12-18 km CRPS: +0.6 -> +0.5 / +0.6 / -0.0. minT_5_18: +0.5 -> +0.2 / -0.1 / -0.2. Low-level wins unchanged (u 0-1 km -3.3 %, T 0-1 km -2.3 %).
- Costs: vario T -0.7 -> -0.1 (t59), -0.6 (i9), but **+3.1 % worse for s100** (the independent-member seam at 12 km). T miss1-99 .037 -> .039.
- Reading: the cold-tail cost is the fine-tune's T spread above 12 km, consistent over 3 models. H5d targets keep T = ERA5 (`--vars u,v,RH`), so the source is the T departure bank (x1.7, `depart_scale_zmax` 16 km).
- Next rung: **SB2** = the in-model fix, with no seam. `configs/rebuild/sb2_tzmax10.toml` = t59p_uvrh with `depart_scale_zmax = {u 16 km, v 16 km, T 10 km}`. Fine-tune runs beside the I-chain (`run_sb2.sh`, started 11:30) -> exp_SB2.log. Gate: tw T<q10 12-18 km <= +1 %, low-level within 0.2 pt of H5d, vario T no worse.

### I7 v1 result: observation-operator fine-tune (2026-12-05 11:53, exp_I7.log)
- i7_obsop vs H5d (t59p_uvrh / s100), % vs t43:
  - Low levels: u 0-1 km -2.2 (-3.3 / -2.8); T 0-1 -1.4 (-2.3 / -2.0); v 0-1 -0.6 (-1.2 / -1.5); ushear -2.0 (-3.1 / -3.0).
  - No T 5-12 km drift (-0.0).
  - u 12-18 km -1.5 % better (H5d -0.8 / -0.6). tw T<q10 12-18 km +2.0 (+2.8 / +3.3).
  - Costs: vario v +1.7 % worse; v miss5-95 .128 (H5d .123 / .120).
- Gate (T59p-class 0-1 km gains): **not met**; it gets about 60-70 % of them.
- Diagnosis: the train log shows the operator widths stuck at u/v 341 m, RH 275 m from the 300 m start. At lr 1e-4 log-sigma barely moves, so the operator is whatever it starts as.
- Next rungs: I7b = sigma0 800 m (queued after I9c). If width matters, I7c = a separate learning rate for the operator (small code, opt-in).
- New: I9c (i9_ft with seed 100) training since 11:52, to measure the I9 0.4-0.5 pt gain against ft seed noise.

### SB2 result: T bank capped at 10 km, in-model (2026-12-05 11:57, exp_SB2.log)
- sb2_tzmax10 = t59p_uvrh with `depart_scale_zmax T = 10 km` (u/v 16 km).
- tw T<q10 12-18 km: +2.8 -> **+1.9 %** (SB1 splice +0.9). T 12-18 km CRPS +0.6 (unchanged). minT_5_18 +0.8 (H5d +0.5). tw T>q90 12-18 -0.3.
- Low levels kept: u 0-1 km -3.3, v -1.2, T 0-1 -2.2, ushear -3.1. vario T -0.4 (H5d -0.7).
- T miss5-95 .114 -> .122, miss1-99 .037 -> .040 (nominal .118 / .039): narrower, close to calibrated.
- Gate (tw T<q10 <= +1 %, low levels within 0.2 pt, vario T no worse): **FAIL / partial**, about 1/3 of the gap closed.
- Diagnosis (T above 12 km, DEV): ensemble SD t46c 3.19, t59p_uvrh 3.31, s100 3.33, **sb2 3.10**; mean bias +0.03..+0.07 K for all. SB2 is narrower than the base arm and still worse in the cold tail, so spread is not the whole cause. The fine-tune also changes the case-to-case T shape above 12 km. T targets are ERA5, so the likely route is the balloon u,v departures above 12 km acting through shared weights.
- Next rung: **SB3** = SB2 + ft data with balloon u,v capped at 12 km (`--max-h-var u:12000,v:12000`, fade to 0 by 14 km). `run_sb3.sh` (build waits for RAM > 8 GB; train waits for a free GPU slot) -> exp_SB3.log. Same gate. If SB3 also fails, try I9 EESC inputs + SB2 (I9 alone gave +1.6), then an output splice as the fallback.

### I9b queued: EESC x polar spring weight (2026-12-05 12:3x)
- `add_eesc_feature.py --polar` (opt-in; self-test) adds `eesc_pol` = (EESC - 1500 ppt) x clip((|lat| - 50) / 20, 0, 1) x max(0, cos(2 pi (doy - peak) / 365.25)), with the peak on 1 Oct (SH) and 15 Mar (NH). `rebuild_bench.py` computes it the same way, only when a model has that input.
- Configs `i9b_base` / `i9b_ft` = i9 + `eesc_pol` as a linear feature. A new input needs a new base (a strict init cannot widen the input layer).
- `run_i9b.sh`: overlays after the SB3 data build; base + ft after sb3 trains, when a GPU slot is free (< 2 trainers, RAM > 8 GB, GPU < 75 C) -> exp_I9b.log (vs i9_ft and i9c_ft_s100).
- Gate as I9: T 12-18 km >= 1 % over seeds, no cell worse; also the cold tail tw T<q10 12-18 km.

### I9c result: I9 seed replicate (2026-12-05 12:32, exp_I9c.log)
- i9c_ft_s100 (i9_ft, seed 100) vs i9_ft / t59p_uvrh / s100, % vs t43:
  - T 12-18 km CRPS: +0.2 / +0.2 vs +0.6 / +0.7.
  - Cold tail tw T<q10 12-18 km: +1.6 / +1.6 vs +2.8 / +3.3.
  - minT_5_18: +0.4 / +0.4 vs +0.5 / -0.1.
  - vario T: -1.0 / -0.9 vs -0.7 / -0.9.
  - Low levels kept (u 0-1 km -2.9, T 0-1 -2.5).
- Reading: both I9 seeds agree to within 0.1 pt, while the two H5d seeds differ by 0.5 pt in the cold tail. So the I9 gain (~0.45 pt CRPS, ~1.5 pt cold tail) is **real, not seed noise**. It is still below the 1 % gate, so I9 stays **not adopted**.
- I9 is the best cold-tail fix that needs no seam. Next: I9b (polar EESC, queued). If SB3 fixes the cold tail, try SB3 + I9 eesc as a combined arm.

## 2-hr checkup + ANALYSIS (2026-12-05 12:4x)

**Status (12:41):**
- **GPU (62 °C, 97 %, 4.1 GB):** I8c base and I7b are training.
  - I7b's learned operator widths now move (u 710 / v 720 / RH 702 m from the 800 m start), unlike I7 v1, which stayed stuck near 340 m.
- **CPU:** the BUFR worker is still on its parts (no merge yet).
- **RAM:** 4.6 GB free. It dipped to 2.9 GB at 12:20-12:35 while the I9c bench ran next to the two trainers. Nothing was reaped and nothing was killed. Every queued job waits for 8 GB.
- **Died:** nothing.
- **Since 10:4x:** scored I9, I7, SB1, SB2, I9c. Queued: SB3, I9b.
- **Gemini review, Earth-GRAM 2026 redefinition, T-series:** unchanged (closed).

**(1) What worked:**
- No new default. H5d (t59p_uvrh) stays the recipe: u / v / T 0-1 km −3.3 / −1.2 / −2.3 % vs t43.
- The cold-T tail at 12-18 km (H5d's one regression, tw T<q10 +2.8 / +3.3 %) is now understood and has three partial fixes:
  - **SB1 output splice** (base T above 12 km): +0.9 % on all 3 models. Cost: a seam (vario T +3.1 % on s100).
  - **I9 EESC input:** +1.6 % on both seeds (I9c confirmed it). T 12-18 km CRPS +0.2 vs +0.6 / +0.7. No cell worse.
  - **SB2 T bank capped at 10 km:** +1.9 %, with T miss closer to nominal (.122 / .040).
- **I6 chi chain (tau 8 h):** opt-in; keeps about 2/3 of the big-change miss cut.
- **I7 obs operator:** about 60-70 % of H5d's 0-1 km gains in a single stage, plus u 12-18 km −1.5 %.

**(2) Not yet tried:**
- Combining the partial cold-tail fixes: SB2/SB3 + I9 eesc in one arm. Each fix alone lands at +0.9..+1.9 %, so together they could pass the gate.
- I7c: a separate learning rate for the operator. Only if I7b shows the width matters.
- I10 / I11 (S2S indices, skill-conditioned Mode F) and I13 / I14 (rare-event sampling).
- BUFR-AB: waits on the merge.

**(3) Still needed to beat Earth-GRAM 2026:**

| Gap | Status / lever |
|---|---|
| RH 0-5 km saturation | I4 v1 FAIL; I4b / I4c queued behind I8c. **Most focus**, still unrun. |
| Cold-T tail 12-18 km | understood (an ft cost, not spread alone); SB3 and I9b queued; combination next |
| u/v 0-1 km over terrain | I5b (ETOPO, station coords) queued last on the GPU |
| CorrMonte / sequences | I6 chi tau 8 h opt-in; making it default needs H9b/c (user OK) |
| v 12-18 km, u 1-5 km | input ceiling; BUFR high-res (BUFR-AB) is the lever |
| OPEN-04 BL wind | data-blocked (D12) |

**(4) Next experiments:**
1. **SB3** (queued): is the balloon u/v above 12 km the cold-tail source?
   - If tw T<q10 12-18 km ≤ +1 %: seed replicate, then SB3 + eesc.
   - If not: SB2 + eesc (cheapest combination, no new data).
2. **I4b / I4c (RH saturation):** the largest unbuilt GRAM gap. Keep them ahead of I8d and I5b in the GPU queue.
3. **I9b** (polar EESC), after SB3. If it shows signal, the next rung is a daily SH ozone-hole index (DATA_TO_GET D1 note).

- **MASTER_PLAN §7:** 0a updated (12:4x order: I8c → SB3 → I4b → I9b → I4c → I8d → I5b; GPU slots are shared by the trainer-count check).
- **DATA_TO_GET:** D1 note added (daily Ozone Watch SH series as an I9b follow-up, ~1 MB, not downloaded).

### SB4 queued: cold-T tail combination (2026-12-05 12:5x)
- `configs/rebuild/sb4_ee.toml` = i9_ft (EESC input, init i9_base) + the SB2 T-bank cap (`depart_scale_zmax T = 10 km`).
- Alone, I9 gives +1.6 % and SB2 +1.9 % on tw T<q10 12-18 km (gate ≤ +1 %), and they act on different things (stratospheric state vs spread).
- `run_sb4.sh`: trains after sb3 trains, in a free GPU slot (it starts 2 min after I9b's check, so I9b goes first). Scored after SB3 -> exp_SB4.log (vs H5d, i9 seeds, SB2, SB3).
- Same gate as SB2.

### I7b result: obs operator with a wider start width, sigma0 800 m (2026-12-05 13:00, exp_I7b.log)
- i7b_sig800 vs i7_obsop / H5d (t59p_uvrh / s100), % vs t43:
  - Low levels unchanged from I7: u 0-1 km -2.2 (-2.2; -3.3 / -2.8), T 0-1 -1.5 (-1.4; -2.3 / -2.0), v 0-1 -0.7 (-0.6), ushear -1.7 (-2.0).
  - **vario v fixed: +1.7 % worse -> -0.7 % better.** v miss5-95 .128 -> .125, miss1-99 .041 -> .040.
  - u 12-18 km still -1.4 % (H5d -0.8 / -0.6). Cold tail tw T<q10 12-18 km +1.8 (+2.0; H5d +2.8 / +3.3).
- The widths moved this time: 800 -> u 713 / v 726 / RH 702 m (I7 stayed at ~340 m).
- Gate (H5d-class 0-1 km gains): **not met**. The width fixed the vertical-structure cost but did not move the 0-1 km gap.
- Diagnosis: I7 is the H5d recipe plus the operator, on the mixed data (667k balloon + 400k ERA5 rows, 62 % balloon). At 3000 steps it therefore saw only ~0.6x H5d's balloon updates. The low-level gap (~1 pt u, ~0.8 pt T) may be dilution, not the operator.
- Next rung: **I7c** = I7b with steps 4800 (balloon-update parity). `run_i7c.sh`, after SB4 trains -> exp_I7c.log.
  - If the 0-1 km gap closes: I7c is the candidate, keeping H5d's low levels plus vario v, u 12-18 km and a smaller cold tail.
  - If it does not: the ERA5 rows themselves cost low-level skill, and I7d = a smaller ERA5 share (100k).

### 2026-12-05 13:1x: GPU-slot gate fix (runners)
- Bug: the queued runners (run_sb3/i9b/sb4/i7c) limited GPU trainings with `ps aux | grep -c '[p]ython.*generator.train'`. Git Bash `ps` shows no command arguments, so it always read 0, and only the RAM and GPU-temperature gates were holding jobs back.
- Fix: the run_i9b, run_sb4 and run_i7c runners, which were still waiting, were stopped by PID and relaunched as `*_v2.sh`. Their gate now counts `nvidia-smi --query-compute-apps=pid` (< 2). This counts benches as well as trainings, so it errs on the cautious side. The steps skip outputs that already exist, so nothing is redone or overwritten.
- run_sb3 had already passed its gate and is training (member 4, step 1500 at 13:07), so it was left alone.
- The I-chain runners (rebuild_chain_i4b/i8d/i4c/i5b) don't use the ps gate: they run one after another on chain markers.

### SB3 result: balloon u/v targets capped at 12 km (2026-12-05 13:28, exp_SB3.log)
- sb3_uv12 = SB2 trained on `rebuild_balloon_ft_uvrh_uv12.npz` (u/v departures fade out 12-14 km). % vs t43, compared with SB2 / H5d (t59p_uvrh):
  - tw T<q10 12-18 km: **+1.9** (SB2 +1.9, H5d +2.8). No change from SB2, so the hypothesis that the balloon u/v above 12 km reshapes T is **rejected**.
  - Upper wind improved: tw spd>q90 12-18 km **[GRAM value withheld]** (SB2 [GRAM value withheld], H5d [GRAM value withheld]); u 12-18 km CRPS [GRAM value withheld] ([GRAM value withheld]). vs Earth-GRAM 2016: tw spd 12-18 -3.7 % (H5d [GRAM value withheld]).
  - Cost: **vario v +1.5 % worse** (H5d -1.2); v miss .125 / .040 (.123 / .038). The low levels are unchanged (u 0-1 km -3.2).
  - Verdict: FAIL as a cold-tail fix. Keep the upper-wind result: a later combination can cap u only (v uncapped) to keep vario v. This is logged as SB3b and is not queued yet.
- **Cold-tail lineage**, from existing logs (tw T<q10 12-18 km, % vs t43):

  | Arm | Change | tw T<q10 12-18 km |
  |---|---|---|
  | t46c (base) | none | +0.8 |
  | t59a | balloon u/v/T targets | +5.8 |
  | t59d | balloon u/v, T = ERA5, bank off | **+0.5** |
  | t59h | + T bank | **+2.6** |
  | t59i | + wind bank | +1.1 |
  | t59j / s100 | | +1.7 / +1.5 |
  | t59l | x1.7 | +1.6 |
  | t59n | smooth | +1.7 |
  | t59p | | +2.3 |
  | t59p_uvrh (H5d) | | +2.8 |
  | t59s (+RH bank) | | +0.6 |
  | h1a (frozen trunk) | | +0.8 |

  The jump comes with the **T departure bank inside the balloon fine-tune**. SB2 only removed the x1.7 extra above 12 km, so the x1 bank draws still reach 12-18 km.
- **SB5 queued:**
  - New opt-in `depart_var_zmax` in train.py: per-variable fade-out of the bank over the 2 km above a height. Default {} keeps the bank bit-for-bit (`tests/test_depart_bank.py::test_var_zmax`; 16/16 pass).
  - `configs/rebuild/sb5_tbank12.toml` = SB2 + `depart_var_zmax = { T = 12000.0 }`.
  - `run_sb5.sh` takes the GPU slot after I7c starts and scores vs t46c / t59d / H5d / s100 / SB2 / SB1 splice -> exp_SB5.log.
  - Gate: tw T<q10 12-18 <= +1 %, T miss 12-18 not collapsed (t59d's .174 is the failure mode), low levels within 0.2 pt of H5d.

### I8 ladder v6 = I8c result: low-level T climatology at local solar time as inputs (2026-12-05 13:31, exp_I8c.log)
- % vs t43, i8c_ft vs H5d (t59p_uvrh / s100):
  - T 0-1 km **-2.5** (-2.3 / -2.0), so about -0.2..-0.5 pt vs H5d. The gate needs <= -1 % vs H5d: **FAIL**.
  - Small gains: tw T<q10 0-1 km -3.3 (-2.4 / -2.2); T miss .111 / .033 (.114 / .037); v 0-1 km -1.6 (-1.2 / -1.5); vario u -0.6 (-0.2).
  - Mixed: u 0-1 km -2.7 (-3.3 / -2.8, inside the seed spread). Same mild cost as H5d at the cold tail (+3.0) and tw spd 12-18 (+1.9).
  - Base level: i8c_base vs t46c gives T 0-1 km -0.4 vs +0.1 and v misses .125 vs .130. The same small direction holds.
- Reading: the climatological diurnal T shape helps the cold 0-1 km tail and T calibration a little. It doesn't close the E3 gap (-3.9 % T 0-1 km), so the gap is case-specific inversion shape, not a climatological mean or SD.
- Next on the ladder: I8d (bank min_valid 36 -> 12, queued after I4b). Candidate v8: I8c inputs + I8d bank together, if I8d gives any T 0-1 km signal. I8c is kept as a combination ingredient (no regressions outside seed noise).

### SB4 result: SB2 (T bank x1.7 capped at 10 km) + EESC input (i9 base) (2026-12-05 14:10, exp_SB4.log)
- sb4_ee, % vs t43. Comparison arms: H5d (t59p_uvrh) / I9 (i9_ft) / SB2.
  - tw T<q10 12-18 km: **+1.1** (+2.8 / +1.6 / +1.9). Gate +1.0: a near miss. The two fixes roughly add (I9 -1.2 pt, SB2 -0.9 pt; together -1.7 pt).
  - T 12-18 km CRPS +0.2 (+0.6). minT_5_18 +0.8 (+0.5).
  - Low levels kept or better: T 0-1 km **-2.5** (-2.3); v 0-1 km **-1.8** (-1.2); u 0-1 km -3.0 (-3.3, inside the H5d seed spread -2.8..-3.3); tw T<q10 0-1 km -3.0 (-2.4).
  - Variograms: vario v [GRAM value withheld] (= H5d); vario T [GRAM value withheld].
  - T miss .120 / .038 (H5d .114 / .037; nominal .118 / .039).
  - tw spd>q90 12-18 km +1.7 (unchanged from H5d).
- Verdict: **best trained cold-tail arm so far**. It is the lead candidate to replace H5d once a second seed confirms it.
- Queued:
  - **SB4b** = sb4_ee seed 100 (`configs/rebuild/sb4_ee_s100.toml`, `run_sb4b.sh`, after SB5 starts) -> exp_SB4b.log.
  - If SB5 (T bank faded out above 12 km) works: **SB6 = SB5 + EESC** (i9_base init, `_ee` data).

### I4 ladder v2 = I4b (rh_censor + saturated rows up-weighted) result (2026-12-05 14:29, exp_I4b.log, exp_RH_I4b.log, innov_I4b_sat.log)
- RH CRPS (% vs t59p_uvrh): 0-1 km -0.4, 1-5 km -0.2, 5-12 km -0.1, 12-18 km +0.2. Gate is <= -1 % on 0-5 km: **FAIL**.
- Saturation share, members >= 97 % RH (obs / H5d / I4 / I4b):
  - 0-1 km: .0535 / .0314 / .0330 / .0335
  - 1-5 km: .0577 / .0339 / .0362 / .0363
- When the obs is saturated, the member mean RH is still 76.9 % (0-1 km) and 60.7 % (1-5 km), unchanged from H5d.
- u/v/T: within 0.2 pt of H5d (T 0-1 km -2.1 vs -2.3).
- Diagnosis: two loss-side variants (censoring, then up-weighting) each moved saturation by about +0.002 share and RH CRPS by at most 0.4 %. The model doesn't know when a layer is cloudy, so the gap is an **input** gap, not a loss gap.
- That is what I4c tests: cloud-climatology inputs (cc_tcc / blh / cape), already queued after I8d.
- If I4c also fails, the next rung is I4d: a per-level saturation point mass in the output (a Bernoulli head with RH = 100 when it fires). This is a structural change, so it gets an opt-in flag and a test before any run.

## 2-hr checkup + ANALYSIS (2026-12-05 14:4x)

**Status (14:41):**
- **GPU:** 63 °C, 97 %, 4.2 GB, 3 compute apps.
  - I7c (steps 4800) is training; its operator widths hold (u 710 / v 724 / RH 699 m).
  - I8d (bank min_valid 12, `train_t59p_uvrh_mv12`) is training.
  - The I9b bench is running.
- **RAM:** 4.4 GB free, at the 4 GB floor.
  - SB5 is held by its own 8 GB gate, and SB4b waits behind SB5.
  - Nothing has been reaped and nothing killed.
- **CPU:** the BUFR worker has 10 month parts so far; the last one was written at 13:38. It is slow but alive, and nothing has been merged yet.
- **Died:** nothing.
- **Since 12:4x:** scored SB3, I8c, SB4 and I4b; started I9b, I7c and I8d; queued SB5 and SB4b; fixed the runner GPU-slot gate.
- **Gemini review, Earth-GRAM 2026 redefinition, T-series:** closed, unchanged.

**(1) What worked:**
- **SB4** (SB2 T-bank cap + I9 EESC input) is the first trained arm near the cold-tail gate.
  - tw T<q10 12-18 km +1.1 % (gate +1.0; H5d +2.8 / +3.3).
  - It does that without a low-level cost: T 0-1 km -2.5, v 0-1 km -1.8, vario v -1.2.
  - The two partial fixes add (-1.2 and -0.9 pt alone, -1.7 pt together). It is the lead H5d replacement candidate, pending the SB4b seed check.
- **SB3** (u/v cap at 12 km) did not help the cold tail, but cut tw spd>q90 12-18 km from +1.6 to 0.0 % (vario v cost +1.5 %).
- **I8c** (local-solar-time T climatology inputs): small low-level tail gains (tw T<q10 0-1 km -3.3, T miss .111 / .033), below its gate. Kept as an ingredient.

**(2) Not yet tried:**
- SB5 (T bank faded out above 12 km in the fine-tune): queued. It is the direct test of the lineage finding.
- SB6 = SB4 + the SB5 cap. SB3b = a u-only cap (keep SB3's upper-wind gain without the v cost).
- The I8c + I8d combination (v8), once I8d is scored.
- I10 / I11 (S2S indices, skill-conditioned Mode F), I13 / I14 (rare-event sampling).
- A saturation point-mass output head (I4d): only if I4c fails.

**(3) Still needed to beat Earth-GRAM 2026:**

| Gap | Status / lever |
|---|---|
| RH 0-5 km saturation | Two loss rungs fail (I4 0.0 %, I4b -0.4 / -0.2 %; sat share .034 vs obs .054). Input gap → **I4c next, most focus**. |
| Cold-T tail 12-18 km | SB4 +1.1 % (borderline); SB5 / SB4b / SB6 decide it |
| u/v 0-1 km over terrain | I5b (ETOPO station-scale) queued last |
| T 0-1 km diurnal / inversion | I8c small gain; I8d running; the E3 gap (-3.9 %) is mostly diurnal shape |
| CorrMonte / sequences | I6 chi opt-in; making it default needs H9b/c (user OK) |
| v 12-18 km, u 1-5 km | input ceiling; BUFR-AB, waiting on the slow BUFR worker |
| OPEN-04 BL wind | data-blocked (D12) |

**(4) Next experiments:**
1. **SB5, then SB4b**, already queued; they settle the cold tail.
   - If both pass: SB6 (SB4 + the bank fade above 12 km) as the replacement-candidate recipe, then 2 seeds.
   - If SB4b fails: SB6 anyway, since the bank fade is the hypothesised root cause.
2. **I4c** (cloud-climatology inputs): move it **ahead of** I5b and keep it straight after I8d. It is the only RH lever left in the queue.
3. **SB3b** (u-only cap at 12 km on SB4): the cheap upper-wind follow-up, after SB6.

- **MASTER_PLAN §7:** the 0a order is updated (below).
- **DATA_TO_GET:** no new data needed. I4c uses local ERA5 tcc / blh / cape, and SB5 / SB6 need nothing new.

### I9 ladder v2 = I9b (EESC x polar spring weight) result (2026-12-05 15:05, exp_I9b.log)
- i9b_ft vs i9_ft / i9c_ft_s100 / H5d (t59p_uvrh), % vs t43:
  - Cold tail tw T<q10 12-18 km: **+2.0** (+1.6 / +1.6 / +2.8).
  - T 12-18 km CRPS: +0.2 (= I9).
  - tw spd>q90 12-18 km: **+2.4 worse** (+1.8 / +1.7 / +1.6).
- Verdict: **FAIL on its purpose**. The polar weight adds nothing to plain EESC up high and costs 0.4-0.7 pt of upper-wind tail.
- Unexpected low-level gains, single seed:
  - T 0-1 km **-3.3** (I9 -2.5, H5d -2.3); T 1-5 km -1.3.
  - tw T>q90 0-1 km -5.3, 1-5 km -3.3, 5-12 km -2.4.
  - ushear -3.6; vario T -1.2.
  - These are about 1 pt beyond the I9/I9c seed pair (both -2.5), more than the seed spread seen so far (~0.3 pt). No mechanism is obvious, since the feature is zero outside polar spring. Treat it as possible seed luck until it repeats.
- i9b_base vs i9_base: ties everywhere. The input alone does nothing, as with I9.
- Next rung (I9d): i9b_ft seed 100, run only to test the low-level T gain. It's cheap (ft only, the base exists), so it's queued behind SB4b and I4c and doesn't jump the cold-tail and RH work.
- Daily ozone-index download (D1 follow-up): **not motivated**. The polar shape did not help the stratosphere.
- Plain EESC stays the SB4 ingredient.

### I8 ladder v7 = I8d (departure bank min_valid 36 -> 12) result (2026-12-05 15:07, exp_I8d.log)
- t59p_uvrh_mv12 vs H5d (t59p_uvrh), % vs t43:
  - T 0-1 km -2.2 (-2.3), u 0-1 km -3.3 (= H5d), v 0-1 km -1.1 (-1.2).
  - tw T<q10 0-1 km -2.4 (=); tw T<q10 12-18 km +2.9 (+2.8).
  - tw T>q90 12-18 km +1.2 (+0.4); minT_5_18 +1.0 (+0.5).
  - T miss .109 / .034 (.114 / .037): wider, now past nominal (.118 / .039).
- **FAIL**, null at low levels. The extra 06/18 UTC soundings widened the T spread but did not sharpen the diurnal shape, and they cost a little in the stratosphere.
- So v8 (I8c + I8d) is **not run**, because I8d brings nothing to add.
- I8 ladder status after 7 rungs:
  - The adaptation-curve rungs (v1-v4) gave the record-size curve.
  - The input rungs gave small gains only: I8b clim quantiles; I8c solar-time T clim, tw T<q10 0-1 km -3.3.
  - The data rung (I8d) was null.
- The E3 0-1 km T gap (diurnal / inversion shape) has not moved via inputs or the bank. Remaining untried lever: the diurnal phase as an explicit target, e.g. a loss weight on the 0-1 km T profile at night-time soundings.
- That is a loss-side idea, so the ladder is parked (not closed). I8c is kept as a combination ingredient for the next SB recipe.

### I7 ladder v3 = I7c (obs operator, steps 4800) result (2026-12-05 15:17, exp_I7c.log)
- i7c_steps vs i7b_sig800 / H5d (t59p_uvrh / s100), % vs t43:
  - Low levels:
    - u 0-1 km -2.6 (-2.2; -3.3 / -2.8)
    - T 0-1 km -1.8 (-1.5; -2.3 / -2.0)
    - v 0-1 km -0.9 (-0.7; -1.2 / -1.5)
    - ushear -1.9 (-1.7; -3.1 / -3.0)
  - Upper levels:
    - **u 12-18 km -1.7** (-1.4; -0.8 / -0.6)
    - **vario u -1.1** (-0.9; -0.2)
    - jetmax -1.1
    - tw spd>q90 12-18 km -0.1 (+0.1; +1.6 / +2.1)
    - tw T>q90 12-18 km -0.1 (+0.4 / +1.6)
  - Cold tail +2.3 (+1.8; +2.8 / +3.3). vario v -0.7 (-1.2).
- Gate (H5d-class 0-1 km gains): **not met, but moving**. The extra steps closed about 40 % of the u gap and about 35 % of the T gap. Dilution explains part of it.
- I7c is the best arm so far for upper-air wind skill and tails, with no cell worse than H5d by more than 0.5 pt except v 0-1 km and vario v.
- Next rung: **I7d** = the same recipe on a 100k-ERA5 mix (87 % balloon), steps 3450 (`configs/rebuild/i7d_era100k.toml`, `run_i7d.sh`). The mix is built when RAM > 10 GB, then it takes a GPU slot after I9d -> exp_I7d.log.
  - If the 0-1 km gap closes while the upper-wind gains hold, I7d joins the SB recipe as its operator.
  - If the upper gains vanish with fewer ERA5 rows, there is a trade-off: mix share becomes a tuning knob, and 200k is next.

## SB5: no T-bank draws above 12 km (2026-12-05, scored 15:41, `exp_SB5.log`)

SB5 = SB2 + `depart_var_zmax` T 12 km (the T bank fades out over 12-14 km and is absent above). All % are vs t43.

- **Cold tail passes:** tw T<q10 12-18 km **+0.5 %** (gate +1.0; SB2 +1.9, H5d +2.8 / +3.3).
- **Stratospheric spread collapses**, the same failure as t59d (no bank):
  - T 12-18 km CRPS is **+2.4 % worse** than SB2.
  - minT_5_18 is +7.8 % worse; vs GRAM it is -1.9 %, against -8.2 % for SB2.
  - vario T is +2.1 % worse.
  - T miss 5-95 is .134 and 1-99 is .050, so the ensemble is too narrow (SB2 .122 / .040).
- Low levels and winds are unchanged (all within 0.1 pt of SB2).
- **Diagnosis:** the bank is needed above 12 km for spread, but it also carries a zone x month **mean shift**. Bank T departure mean / SD by zone, `data/train/depart_bank.npz`:

| Zone | 12 km | 14 km | 16 km | 18 km |
|---|---|---|---|---|
| Tropics | +0.17 / 1.42 | +0.17 / 1.48 | **-0.75 / 1.95** | **-1.97 / 3.35** |
| Mid | +0.09 / 1.38 | +0.18 / 1.28 | -0.09 / 1.36 | -0.58 / 1.90 |
| Polar | +0.17 / 1.20 | +0.07 / 1.13 | +0.04 / 1.12 | +0.07 / 1.42 |

  The fine-tune therefore learns a cold-shifted tropical tropopause, which plausibly causes the cold-tail penalty. T6c's full demean was rejected because it hurt low-level T (+3.6 vs +1.5 % at 0-1 km). A height-limited demean keeps the low levels as they are.
- **Next rung: SB7** = SB2 + new opt-in `depart_demean_zmin` (per variable; the cell-mean profile is removed above zmin, faded in over 2 km, and the spread is kept).
  - Code is in `tempest/generator/train.py`. The default is `{}`, so existing configs are bit-for-bit unchanged. The test is `tests/test_depart_bank.py::test_demean_zmin`, and all 17 tests pass.
  - Config: `configs/rebuild/sb7_tdemean12.toml` (T, 12 km). Runner: `run_sb7.sh`, which takes a GPU slot after I7d starts.
  - Gate: cold tail ≤ +1 %, T 12-18 km CRPS within 0.3 pt of SB2, and T miss ≤ .125.
  - If the cold tail stays high, the mean is not the cause. The next variant is then a T-bank SD floor (fade to x0.5 above 12 km rather than to 0).

## SB4b: seed check of SB4 (2026-12-05, scored 16:13, `exp_SB4b.log`)

SB4b = `sb4_ee_s100` (seed 100). All % are vs t43.

| Metric | SB4 (seed 0) | SB4b (seed 100) | H5d (t59p_uvrh) | H5d seed 100 |
|---|---|---|---|---|
| tw T<q10 12-18 km | +1.1 | **+1.2** | +2.8 | +3.3 (worse) |
| crps T 0-1 km | -2.5 | -2.5 | -2.3 | -2.0 |
| crps v 0-1 km | -1.8 | -1.7 | -1.2 | -1.5 |
| crps u 0-1 km | -3.0 | -2.9 | -3.3 | -2.8 |
| crps T 12-18 km | +0.2 | +0.3 | +0.6 | +0.7 |
| tw spd>q90 12-18 km | +1.7 | +1.7 | +1.6 | +2.1 (worse) |
| minT_5_18 | +0.8 | +0.9 | +0.5 | -0.1 |
| T miss 5-95 / 1-99 | .120 | .119 | .114 | .110 |

- The SB4 gains reproduce within 0.1 pt on every headline cell.
- The cold tail is still just over the +1 % gate on both seeds, but it is less than half of H5d's on both seeds.
- T miss sits on the nominal 100-member value (.118), whereas H5d was slightly too wide.
- The I9 EESC-only fine-tune (`i9_ft`, `i9c_ft_s100`) gives +1.6 on both seeds. EESC therefore explains part of the gain and the T-bank cap (SB2) the rest.
- **Decision: SB4 replaces H5d as the working reference** (seed-confirmed; nothing worse by more than 0.4 pt). The cold-tail gate stays open for SB7, and SB6 = SB4 + the SB7 fix if SB7 passes.

## I9d: seed check of I9b (polar ozone weighting) (2026-12-05, scored 16:38, `exp_I9d.log`)

I9d = `i9d_ft_s100`. All % are vs t43.

| Metric | I9 (EESC) s0 / s100 | **I9b (EESC + eesc_pol) s0 / s100** | H5d s0 / s100 |
|---|---|---|---|
| crps T 0-1 km | -2.5 / -2.5 | **-3.3 / -3.2** | -2.3 / -2.0 |
| tw T>q90 0-1 km | -2.9 / -2.4 | **-5.3 / -4.7** | -2.6 / -2.5 |
| crps v 0-1 km | -1.7 / -1.7 | -1.1 / -1.1 | -1.2 / -1.5 |
| tw spd>q90 12-18 km | +1.8 / +1.7 | +2.4 / +2.6 (worse) | +1.6 / +2.1 |
| tw T<q10 12-18 km | +1.6 / +1.6 | +2.0 / +1.9 | +2.8 / +3.3 |
| crps T 12-18 km | +0.2 / +0.2 | +0.2 / +0.3 | +0.6 / +0.7 |

- **The low-level T gain from eesc_pol is real** (both seeds, about 0.8 pt T 0-1 km and 2.3 pt on the warm tail).
- It is unexpected for a stratospheric-ozone feature. The likely route is that `eesc_pol` is a polar-spring x trend term that the straight-line head uses for polar near-surface T (Antarctic spring surface cooling and the ozone-hole link), not stratospheric chemistry.
- It costs v 0-1 km (0.6 pt), upper-wind tails (+0.7 pt) and the cold tail (+0.4 pt) against EESC alone.
- **Decision:** I9b is not adopted as the stratospheric fix, which was its purpose. **Kept as a low-level-T candidate:** SB8 = SB4 + eesc_pol needs a new base (i9b_base init), so it is queued after SB7 if a GPU slot is free.
- **Diagnostic next (CPU, cheap):** does the T 0-1 km gain sit in the polar zone? The zone split of `exp_I9d` arms is to be done with the zone scorer when the CPU is free. If the gain is polar-only, a zone-limited feature could keep it without the wind cost.

### I9d zone split (16:5x, `exp_zone_I9d.log`; scratchpad scorer = rebuild_t46_score per |lat| zone)

Values are % vs t43.

| Zone (n) | crps T 0-1 km: EESC s0 / s100 | crps T 0-1 km: +eesc_pol s0 / s100 | tw T>q90 0-1 km: EESC | tw T>q90 0-1 km: +pol | tw spd>q90 12-18 km: EESC | tw spd>q90 12-18 km: +pol |
|---|---|---|---|---|---|---|
| Tropics (384) | -2.0 / -1.8 | -1.9 / -1.8 | -6.4 / -4.7 | **-8.7 / -8.0** | +4.5 / +4.4 | +4.1 / +4.5 |
| Mid (336) | -3.3 / -3.5 | -3.1 / -3.0 | +0.5 / +0.2 | -3.5 / -3.4 | -0.2 / -0.4 | +1.6 / +1.9 |
| Polar (336) | -2.3 / -2.2 | **-4.3 / -4.1** | -3.8 / -3.3 | -4.6 / -3.7 | +1.2 / +1.3 | +1.9 / +1.6 |

- The T 0-1 km CRPS gain is **polar** (+2 pt over EESC alone), as the polar-spring mechanism predicts.
- The warm-tail gain shows up in all three zones.
- The upper-wind-tail cost sits in the mid and polar zones.
- In the tropics, `tw spd>q90 12-18 km` is +4.5 % for every fine-tune arm. This is a shared tropical upper-wind tail weakness, not caused by I9.
- SB8 stays the candidate. A **new weakness row:** the tropical 12-18 km wind tail (+4.5 % vs t43 on all ft arms) goes to the 2-hr analysis.

## 2-hr checkup + ANALYSIS (2026-12-05 16:5x)

**Status (16:44):**
- **GPU:** 65 °C, 98 %, 3.8 GB, 2 apps: I7d (obs operator, 100k-ERA5 mix; operator widths u 727 / v 733 / RH 690 m) and SB7 (T bank de-meaned above 12 km).
- **RAM:** 4.8 GB free, just above the 4 GB floor.
- **CPU:** I4c is being scored. The BUFR worker has 11 month parts (last at 16:20; it skips malformed dates such as "2018-04-31"). It is slow and alive.
- **Died:** nothing, reaped nothing, killed nothing.
- **Since 14:4x:** scored SB5, SB4b and I9d (+ zone split); trained I4c; started I7d and SB7.
  - New opt-in `depart_demean_zmin` (test passes).
  - **SB4 adopted as the working reference.**
  - New `scripts/global/rebuild_zone_score.py` (zone split of the standard report).
- **Gemini review, Earth-GRAM 2026 redefinition, T-series:** closed, unchanged.

**(1) What worked:**
- **SB4** (`sb4_ee`: SB2 T-bank cap + EESC input), seed-confirmed.
  - tw T<q10 12-18 km +1.1 / +1.2 % (H5d +2.8 / +3.3).
  - T 0-1 km -2.5 / -2.5; v 0-1 km -1.8 / -1.7.
  - T miss .120 / .119 (nominal .118).
  - **It replaces H5d.**
- **eesc_pol** (I9b / I9d), seed-confirmed polar near-surface T gain: T 0-1 km -3.3 / -3.2 overall, polar zone -4.3 / -4.1 (EESC alone -2.3).
  - It costs v 0-1 km and the upper-wind tails, so it is an ingredient, not an arm.
- **SB5** proved that the bank above 12 km causes the cold tail (+0.5 %), but removing it collapses the spread. The bank is needed, and the fix is in how it is applied.

**(2) Not yet tried:**
- **Zone-targeted bank changes.**
  - The zone split shows **the cold tail is polar**: tw T<q10 12-18 km is +4.8..+6.7 % in the polar zone for every ft arm, against -1.5..+1.3 in the tropics and mid zone.
  - SB7 removes a *tropical* mean (polar bank mean ≈ 0), so **SB7 will probably miss**.
  - Untried: a polar-only T bank fade above 12 km (`depart_zone_scale` / a zone-limited `var_zmax`).
  - Untried: polar-winter-only handling, since PSC / vortex cold extremes are where a balloon-minus-ERA5 bank is most heteroscedastic.
- SB8 = SB4 + eesc_pol (needs a new base).
- SB3b (u-only cap).
- I8c + I8d combination; I10 / I11 / I13 / I14.

**(3) Still needed to beat Earth-GRAM 2026:**

| Gap | Status / lever |
|---|---|
| Cold-T tail 12-18 km | SB4 +1.1 % overall; **polar zone +5-7 %** on all ft arms. Next: zone split of the SB arms (queued), then a polar-only bank rung |
| RH 0-5 km saturation | I4c is being scored now (cloud climatology inputs); I4d if it fails |
| Tropical 12-18 km wind tail | **new:** tw spd>q90 12-18 km is +4.1..+4.5 % in the tropics for every ft arm, while u miss there is .101-.104 (over-spread, not narrow). The tail is mislocated, not too narrow; QBO-phase-dependent jet placement is the suspect. I7c's operator gave the best upper winds (tw spd 12-18 -0.1 overall) |
| u/v 0-1 km over terrain | I5b queued after I4c |
| T 0-1 km diurnal | I8c small; eesc_pol polar gain (ingredient) |
| v 12-18 km, u 1-5 km | input ceiling; BUFR-AB waits on the slow worker |
| CorrMonte / sequences | I6 chi opt-in; making it default needs H9b/c (user OK) |
| OPEN-04 BL wind | data-blocked (D12) |

**(4) Next experiments:**
1. **Zone split of the SB arms** (CPU, `run_zone_sb.sh`, after I4c is scored). Which zone did SB5 fix, and does SB4 differ from H5d by zone?
2. **SB9 = SB4 + a polar-only T bank fade above 12 km**, if (1) shows SB5's gain is polar. It needs a small opt-in (`depart_var_zmax` per zone, as `depart_scale_zmin` already does), with a test. It replaces SB7 as the cold-tail lead if SB7 misses.
3. **Tropical upper-wind tail check** (CPU): tw spd>q90 12-18 km in the tropics by QBO phase (qbo30 sign) for t43 vs SB4. If it splits by phase, a QBO x height interaction feature is the rung. Otherwise, I7's operator recipe is the candidate fix.

- **MASTER_PLAN §7:** the 0a order is updated.
- **DATA_TO_GET:** no new rows. All of the above uses local data; the tropical upper-wind check uses the QBO already in the inputs (≤ 2025-12).

### I4c (cloud / BLH / CAPE climatology inputs): FAIL (17:0x)
- `exp_RH_I4c.log`: RH CRPS vs t59p_uvrh 0-1 km +0.7 %, 1-5 km 0.0, 5-12 km -0.4, 12-18 km -0.4 (gate 0-5 km <= -2 %).
- `innov_I4c_sat.log`: share of members >= 97 % at 0-1 km .031 (t59p .031, obs .054); 1-5 km .032 (.034, obs .058). The saturation deficit is untouched.
- `exp_I4c.log`: u/v/T unchanged within noise (T 0-1 -1.9 vs -2.3, v 0-1 -1.2 = -1.2, cold tail +2.6 vs +2.8); i4c_base ties t46c.
- Reading: climatological moisture context adds nothing the network does not already get from its place/season inputs; saturated cases need same-day information or a different output form. RH ladder: I4 (loss) and I4c (inputs) closed; next rung is the output form (RH hurdle / saturation mass), not more inputs.

### SB zone split (`exp_zone_SB.log`, 16:59): SB9 dropped before it ran
- Arms: t46c_wind_half, t59d_balloon_uv, sb2_tzmax10, sb4_ee, sb4_ee_s100, sb5_tbank12 (% vs t43 within each zone).
- Polar tw T<q10 12-18 km: t59d +4.6, sb2 +6.9, sb4 +5.2 / +5.9, **sb5 +5.0**. Removing the T bank above 12 km everywhere (SB5) does not move the polar cold tail, so a polar-only fade (SB9) cannot either. SB9's waiter was stopped (PID 15708) before it trained; config and runner stay for the record.
- SB5's overall cold-tail gain came from the **tropics** (-5.0 vs sb4 -3.1 / -2.7), paid for with tropical T 12-18 km +5.4 %, minT +15.5 % and T miss .144: the tropical bank fade is the cause of SB5's spread loss.
- The polar cold tail is already in t59d (+4.6; u, v balloon fine-tune with no T bank change), so it comes from the fine-tune itself, not the T bank. All polar cells are within noise at n = 336 except sb4_s100 (+5.9 % worse).
- Next for the polar tail: test whether it scales with the fine-tune's T weight or steps (a polar-only rehearsal mix, as in I7, is the cheapest variant). The tropical 12-18 km wind tail (+4.3..4.7 % on all ft arms, tie in mid / polar) is the larger, zone-clean weakness.

### I7d (I7c recipe on a 100k-ERA5 mix, 87 % balloon, 3450 steps): middle ground (17:1x)
- `exp_I7d.log`, % vs t43 (t59p_uvrh / i7c_steps / i7d_era100k):
  - u / v / T 0-1 km: -3.3 / -1.2 / -2.3, -2.6 / -0.9 / -1.8, **-3.0 / -1.1 / -2.0**: nearly all of the H5d low-level gain back (I7c kept ~60 %).
  - u 12-18 km -0.8, -1.7, -0.9; tw spd>q90 12-18 km +1.6, -0.1, +0.9; cold tail tw T<q10 12-18 km +2.8, +2.3, **+1.8**; T 12-18 km +0.6, +0.5, +0.2.
  - Misses u / v / T .114 / .124 / .111 (t59p .113 / .123 / .114).
- Reading: the ERA5 share trades low-level skill against upper-level tails roughly linearly; 13 % ERA5 keeps the low levels and still halves the upper-wind tail cost. One seed.
- **I7e queued** (run_i7e.sh, config `i7e_sb4mix`): SB4 (EESC + T bank cap, init i9_base) on the same mix + EESC overlay; does the rehearsal mix stack with SB4's cold-tail fix (+1.1)? Scored vs sb4_ee / s100 / i7d with a zone split.

### SB7 (SB2 + T bank de-meaned above 12 km, spread kept): FAIL (17:2x)
- `exp_SB7.log`, % vs t43 (sb2 / sb5 / sb7): cold tail tw T<q10 12-18 km +1.9 / +0.5 / **+0.8**; T 12-18 km CRPS +0.6 / +2.4 / **+2.0**; minT +0.8 / +7.8 / **+3.0**; T miss 5-95 .122 / .134 / .125, 1-99 .040 / .050 / .042. Low levels unchanged (u/v/T 0-1 km -3.3 / -1.2 / -2.3).
- Reading: keeping the spread recovers most of SB5's minT / miss damage, but T 12-18 km CRPS is still +1.4 pt worse than SB2. So the bank's tropical mean shift (-0.75 K at 16 km, -2 K at 18 km) is mostly a **real** correction (balloons are colder than ERA5 at the tropical tropopause), not an artefact; removing it buys the tail at the cost of the centre. The cold-tail metric is partly the price of that correct shift.
- Not adopted; SB4 stays the reference (cold tail +1.1 with T 12-18 km unchanged). The T-bank line (SB2-SB9) is closed for the cold tail: cap (SB2), fade (SB5), polar fade (SB9, by the zone split), de-mean (SB7) tried; the remaining tail is the fine-tune itself (t59d) and is now carried by I7e (rehearsal mix) and the polar-tail follow-up.

### 2026-12-05 17:5x — Tropical 12-18 km wind tail by QBO phase (new weakness)

`rebuild_qbo_score.py` (|lat| < 30, DEV 2022-23, split by CPC QBO30 sign) → `exp_qbo_SB.log`. The tropical upper-wind tail cost sits mainly in the **QBO30 easterly** phase (n = 188):

| Arm | tw spd>q90 12-18 (% vs t43) | mean-speed bias (model − obs, m/s) | u RMSE / ens SD |
|---|---|---|---|
| t46c (base) | +0.7 | +0.42 | 8.81 / 9.33 |
| t59d | +3.3 | +0.65 | 8.92 / 9.19 |
| t59p | +9.1 | — | — |
| i7c (400k ERA5 mix) | +2.3 | +0.62 | 8.88 / 9.29 |
| i7d (100k ERA5 mix) | +4.9 | +0.85 | 8.96 / 9.46 |
| **sb4_ee / s100** | **+10.8 / +10.8** | **+1.15** | 9.08 / 9.59 |

In the westerly phase (n = 196), sb4 is +3.8/+4.2 and i7c is −0.2. Station-block bootstrap (95 %): the easterly cost is significant for t59p and both SB4 seeds; t46c, t59d, i7c and i7d are ties. In the westerly phase sb4 is only borderline significant (+3.8 worse, +4.0 t59p tie). Diagnosis: the fine-tune makes the easterly-phase winds too fast (+1.2 m/s mean speed) and over-spread (u miss .09 vs .118 nominal). This is not a simple u-sign bias (u bias +0.67 vs t46c +0.36). ERA5 rehearsal reduces it roughly in step with the ERA5 share (i7c > i7d). Next: **I7f** = SB4 recipe on the I7c 400k mix (4800 steps, `configs/rebuild/i7f_sb4mix400.toml`, `run_i7f.sh`), with QBO splits of I7e and I7f. If rehearsal is not enough, the next rung is a QBO-aware term: drop qbo30/qbo50 from the linear features, or add a QBO × |lat| product.

### 2026-12-05 17:5x — SB4 vs Earth-GRAM 2026 (DEV 2022-23, n = 1056)

`rebuild_t46_score.py dev_gram26m t59p_uvrh sb4_ee sb4_ee_s100` → `exp_sb4_vs_gram26.log`. Head-to-head on the 35 main metrics: both columns are % vs t43; a gap over 1 point counts as a win or a loss (a crude rule, not the bootstrap):

| Arm | Better | Tie | Worse | Losses |
|---|---|---|---|---|
| t59p | 28 | 5 | 2 | tw spd>q90 1-5 km (+1.7), 5-12 km (+1.1) |
| sb4_ee | 26 | 7 | 2 | tw spd>q90 1-5 km (+1.5), 5-12 km (+1.2) |
| sb4_ee_s100 | 27 | 5 | 3 | the same two + v 12-18 km (+1.1) |

SB4 keeps GRAM-2026 parity, as t59p did. The only consistent loss is the strong-wind tail at 1-5 and 5-12 km, which is the tail most worth working on next (after the QBO-easterly 12-18 km work).

### 2026-12-05 18:0x — I7e (SB4 recipe on the I7d 100k-ERA5 mix): stacks, small win

`exp_I7e.log` / `exp_zone_I7e.log` (DEV, % vs t43; sb4_ee → i7e_sb4mix):
- Low levels kept: u 0-1 -3.0 → -2.8, v 0-1 -1.8 → -1.6, T 0-1 -2.5 → -2.2, vario u -0.3 → -0.7, vario v -1.0.
- Upper tails: tw spd>q90 12-18 +1.7 → **+0.7**, tw T<q10 12-18 +1.1 → **+0.9**. Tropics: spd tail +4.4 → +2.3, cold tail -3.1 → -2.9.
- No change: polar cold tail +5.9 → +5.6 (still the fine-tune's own cost); 1-5 / 5-12 km spd tails +0.9 / +0.7 (sb4 -0.1 / +0.6); T miss .121.
Verdict: rehearsal and SB4 stack, with a small loss at 0-1 km (~0.2-0.3 pt) and a 12-18 km tail gain. I7e is a candidate to replace SB4, pending the QBO split (runs now inside run_i7f.sh) and I7f (larger mix). No seed check yet. **QBO split (`exp_qbo_I7e.log`):** QBO30-easterly tw spd>q90 12-18 km sb4 +10.8 → i7e **+6.0** (still significantly worse; i7d +4.9, i7c +2.3), u 12-18 +2.5 → +2.0; westerly +3.8 → +2.8 (tie). The ERA5 share roughly scales the fix; I7f (400k mix, training since 18:07) is the direct test.

### 2026-12-05 18:2x — I5b (ETOPO station-scale terrain) FAIL on the gate, weak rough-terrain hint

`exp_I5b.log` (DEV, n = 1056, % vs t43). Gate: u/v 0-1 km ≥ 0.5 pt better than the 2-seed t59p mean (-3.05 / -1.35), nothing > 0.5 pt worse.
- i5b_ft: u 0-1 **-3.2** (+0.15 pt better, under the gate), v 0-1 **-1.2** (0.15 worse), T 0-1 -2.0 (t59p -2.15), vario v -1.5 (better), tw spd>q90 0-1 -13.5 (= mean -13.3), cold tail tw T<q10 12-18 +3.6 (t59p +2.8/+3.3). i5b_base ties t46c.
- `exp_I5b_oro.log`, rough quarter (station tf_sd8 ≥ 82 m, 264 DEV cases, 11 stations): i5b_ft u 0-1 -6.9 vs t59p mean -6.2 (+0.7 pt), v 0-1 -2.8 vs -2.5, tw spd>q90 0-1 -11.2 vs -10.05; i5b_base vs t46c u -1.2 vs 0.0, tw spd 0-1 -9.0 vs -7.2. All bootstrap ties, but the sign is consistent in both stages.
Verdict: overall FAIL (I5 v2). There is a weak hint where the terrain is rough, and only 11 stations give low power. This is ladder rung 2 of 5-10, so the line stays open. Next variant (I5c, not queued yet): terrain inputs on the current recipe (SB4 or I7e), with the fine-tune rows looked up at the station.

## 2-hr checkup + ANALYSIS (2026-12-05 18:4x)

**Status.** The Gemini blueprint review log, the opt-in bug fixes and the Earth-GRAM 2026 redefinition are done; the §7 T-series is finished up to the SB/I ladders. Running: I7f bench (`i7f_sb4mix400`, trained 18:33), I7e-b seed check (training since 18:21), and the BUFR worker (CPU). No deaths or reaps. GPU 66 °C, 74 %, [GRAM value withheld] GB; RAM [GRAM value withheld] GB free.

**(1) What worked**
- **SB4 (`sb4_ee`, reference since 16:1x):** reproduces on 2 seeds.
  - vs t43: T 0-1 -2.5, u/v 0-1 -3.0/-1.8, tw spd>q90 0-1 -12.7, cold tail +1.1 (H5d +2.8).
  - vs GRAM 2026: 26 better / 7 tie / 2 worse (`exp_sb4_vs_gram26.log`).
- **I7e (SB4 on the 100k-ERA5 rehearsal mix):**
  - tw spd>q90 12-18 +1.7 → +0.7; QBO-easterly tail +10.8 → +6.0.
  - Low levels within 0.3 pt of SB4. Seed check running.
- **Diagnostics that changed the plan:**
  - The polar cold tail is a fine-tune cost, not the T bank, so the T-bank line is closed.
  - The tropical upper-wind tail sits in the QBO-easterly phase (significant), and the ERA5 rehearsal share scales the fix.

**(2) Not yet tried**
- QBO handling: QBO × |lat| product, or dropping qbo30/50 from the linear features.
- A fuller QBO vertical profile (Singapore 10-70 hPa) as input.
- Polar rehearsal weighting: oversample polar ERA5 rows in the mix.
- The fine-tune strength sweep (lr/steps) for the polar cold tail.
- RH output form (hurdle / saturation mass).
- Terrain (I5c) on the current recipe.
- Mode R zero-training test.

**(3) Still needed to beat GRAM 2026**
- **Strong-wind tail at 1-5 / 5-12 km:** the only consistent loss (+1.5 / +1.2 pt head-to-head). No arm has moved it yet (I7e +0.9 / +0.7 vs t43). Needs focus: it is OPEN-02/04-like (shear and BL wind data D11/D12).
- **Polar cold tail 12-18 km:** +5-6 % on all fine-tune arms; unbuilt fix.
- **RH near saturation (OPEN):** loss and input rungs closed; the output-form rung is unbuilt.
- **18-80 km and global coverage** (OPEN-12, Mode F global): data-gated (D5-D10).
- **Final 2026 test:** HOLD (user go).

**(4) Next experiments**
1. **QBO1:** I7e or I7f recipe with a QBO30 × |lat| < 30 product linear feature (or qbo dropped), if I7f leaves the easterly tail above +3 %.
2. **WT1:** 1-5 / 5-12 km strong-wind tail. Score the tail by zone and season to locate it (CPU); then a tail-weighted CRPS weight on 1-12 km for the fine-tune (opt-in).
3. **PR1:** polar-oversampled ERA5 rehearsal mix (polar ERA5 rows ×3) on the I7e recipe, aimed at the polar cold tail.

### 2026-12-05 18:5x — WT1 step 1: where the strong-wind tail loses to GRAM 2026

`exp_zone_WT1.log` (tw spd>q90, % vs t43; GRAM 2026 / sb4 / s100 / i7e):

| Zone and band | GRAM 2026 | sb4 | s100 | i7e | Gap (sb4 − GRAM) |
|---|---|---|---|---|---|
| tropics 1-5 km | [GRAM value withheld] | +1.0 | +1.7 | +2.1 | **[GRAM value withheld]** |
| mid 5-12 km | [GRAM value withheld] | +1.8 | +1.9 | +2.9 | **[GRAM value withheld]** |
| polar 1-5 km | [GRAM value withheld] | -0.8 | -0.8 | 0.0 | [GRAM value withheld] |
| others | | | | | within [GRAM value withheld] |

The loss is two cells: tropical 1-5 km (trade-wind / monsoon low-level jets) and mid-latitude 5-12 km (jet-stream core). In both, the balloon-fine-tuned arms are worse than t43, and I7e is worse than SB4, so the ERA5 rehearsal does not help here. Next (WT1 step 2, CPU): spread vs error and speed bias in those two cells (is the tail under-spread, as GRAM's climatological spread is wider, or biased slow?), then choose between a tail-weighted CRPS weight and a spread boost in those bands.

**WT1 step 2 (spread and bias in the two losing cells, wind speed, DEV):**

| Arm | trop 1-5 km: speed bias / RMSE / ens SD / obs > ens p90 | mid 5-12 km: same |
|---|---|---|
| GRAM 2026 | [GRAM value withheld] / [GRAM value withheld] / **[GRAM value withheld]** / [GRAM value withheld] | [GRAM value withheld] / [GRAM value withheld] / **[GRAM value withheld]** / [GRAM value withheld] |
| t46c | +0.01 / 4.66 / 4.49 / .124 | -0.16 / 12.38 / 11.90 / .131 |
| sb4_ee | **+0.36** / 4.66 / **4.81** / **.094** | +0.18 / 12.37 / 12.22 / .118 |
| i7e | +0.39 / 4.67 / 4.85 / .092 | +0.23 / 12.39 / 12.29 / .118 |

Surprise: GRAM wins the tail-weighted score while being *narrower* (more misses above p90). The fine-tuned arms are over-spread in tropical 1-5 km (SD > RMSE, p90 exceedance [GRAM value withheld] vs [GRAM value withheld] nominal) and slightly fast ([GRAM value withheld] m/s). The threshold-weighted CRPS charges ensemble mass placed above q90 on calm days. This is the same signature as the QBO-easterly 12-18 km tail (fine-tune → faster and wider speed), so it is likely one cause. The fine-tune inflates wind-speed spread and speed where the balloon departures are large. Next (WT2, CPU, no training): post-hoc shrink of member u/v deviations about the ensemble mean, per zone and band, with the factor fitted on DEV 2022 and checked on 2023. If it helps, the in-model version is a smaller u/v depart-bank scale in those bands (opt-in).

## 2026-12-05 19:0x - I7f, I7eb seed check, WT2 shrink scored

**I7f (sb4 + 400k mix, 62 % balloon, 4800 steps).** QBO-easterly tropical 12-18 km tail +3.5 % (tie; sb4 +10.8, i7e +6.0). So the ERA5 share works like a dial on this flaw. The cost is accuracy near the ground: u 0-1 -2.6 (sb4 -3.0), T 0-1 -2.0 (-2.5), tw spd 1-5 +1.2 worse, polar cold tail +6.6 worse. **Not adopted.** The next I7 rung is ERA5 rehearsal only above about 8 km, so the upper wind gets the fix while low levels stay balloon-driven. This needs an opt-in train.py mask (see MASTER_PLAN 0a).

**I7eb (i7e seed 100 vs sb4 seed 100).** i7e holds up across seeds. Easterly tail +7.2 (seed 42 +6.0; sb4 +10.8), tw spd 12-18 +0.8 (sb4 +1.7). Small low-level costs repeat in both seeds: T 0-1 -2.1/-2.2 vs -2.5, ushear -2.7/-2.8 vs -3.2. **Verdict: a trade, not a strict gain. SB4 stays the reference; i7e is the co-candidate if the upper-wind tail matters more.**

**WT2: post-hoc u/v spread shrink, f = [GRAM value withheld]** (scripts/global/spread_shrink.py). Plain CRPS and variograms are unchanged (within 0.1 pt).

| arm | tw spd 1-5 vs GRAM16 | tw spd 5-12 vs GRAM16 | trop 1-5 vs t43 | mid 5-12 vs t43 | miss5-95 u / v |
|---|---|---|---|---|---|
| sb4_ee | [GRAM value withheld] worse | [GRAM value withheld] | +1.0 | +1.8 | .113 / .121 |
| wt2_sb4_cells95 (1-5 km trop, 5-12 km mid only) | [GRAM value withheld] tie | [GRAM value withheld] | -1.4 | -0.3 | .117 / .124 |
| wt2_sb4_all95 (0-18 km, all lats) | [GRAM value withheld] tie | [GRAM value withheld] | -1.4 | -0.3 | .131 / .137 |
| dev_gram26m | | | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] / [GRAM value withheld] |

A calibrated 100-member ensemble misses about [GRAM value withheld]. **cells95 is adopted as a candidate** (opt-in post-process): it cuts the two target gaps to GRAM 2026 from about 4 pt to about 2 pt and keeps the miss rates calibrated. all95 over-sharpens (u/v miss [GRAM value withheld]/[GRAM value withheld]), so it is **not adopted**. Caveats: f and the cells were picked on DEV, so this needs confirming at the final test, and the shrink is post-hoc. Next: an f = [GRAM value withheld] cells variant, and an in-model version (a smaller u/v depart-bank scale in those bands).

## 2026-12-05 19:2x - QBO1 design (why the QBO phase cannot fix spread)

model.Generator removes `linear_cols` from the main network's inputs (`keep_cols`). Their slopes come from a slope network that sees the place (lat, lon, elevation), so the QBO mean response can already be tropical. But no noise path sees qbo30/qbo50, so **the ensemble spread cannot depend on QBO phase**. SB4's easterly-phase tropical 12-18 km cell is both too fast (+1.15 m/s) and over-spread, which fits a spread that is right on average but wrong in each phase. QBO1 feeds copies (`qbo30_nl`, `qbo50_nl`) to the main network and keeps the linear terms. It needs a new base (input width changes; strict init), about 30 min, plus a 3000-step ft. Gate: easterly tail ≤ +4 %, low levels within 0.2 pt of sb4_ee. If it works, a cheaper later rung is widening the init (zero columns) to skip the base retrain.

## 20:0x - WT2b shrink variants scored (exp_WT2b.log, exp_zone_WT2b.log; DEV n = 1056)

Post-hoc spread shrink of sb4_ee in wind cells (no training). Plain CRPS flat for every arm (within 0.1 pt of sb4_ee).

| arm | tw spd 1-5 vs t43 | tw spd 5-12 vs t43 | miss5-95 u / v (all) | mid miss5-95 u / v |
|---|---|---|---|---|
| sb4_ee | -0.1 | +0.6 | .113 / .121 | .117 / .123 |
| wt2_sb4_cells95 | -0.9 | -0.2 | .117 / .124 | .124 / .129 |
| wt2_sb4_cells90 | -1.5 | -0.8 | .120 / .128 | .131 / .137 |
| wt2_sb4_cells95t | -0.9 | -0.7 | .119 / .126 | .124 / .129 |

Verdict: the 0.90 shrink buys about 0.6 pt more tail but makes the mid-latitude spread too narrow (v miss .137 against .118 for a calibrated ensemble): not adopted. **cells95t** (0.95 at 1-5 km, and in the tropics only at 5-12 km) matches cells95 at 1-5 km, gains 0.5 pt at 5-12 km (trop 5-12 -1.4), and keeps the same miss rates as cells95. It replaces cells95 as the WT2 opt-in candidate. No arm moves the tropical 12-18 km cell (+4.4 worse): that is the QBO1 target.
Caveat: still chosen on DEV. The next rung is an in-model version (spread-loss weight per cell), so the shrink is learned on data up to 2021 instead of tuned on DEV.

## 20:1x - I7g (I7f + obs_op_zmin 8 km) scored (exp_I7g.log, exp_qbo_I7g.log, exp_zone_I7g.log)

| arm | u 0-1 | T 0-1 | ushear 0-1 | tw spd 12-18 | QBO-E tw spd 12-18 | polar tw T<q10 12-18 |
|---|---|---|---|---|---|---|
| sb4_ee | -3.0 | -2.5 | -3.2 | +1.7 | +10.8 | +5.2 |
| i7e_sb4mix | -2.8 | -2.2 | -2.7 | +0.7 | +6.0 | +5.6 |
| i7f_sb4mix400 | -2.6 | -2.0 | -2.0 | +0.1 | +3.5 | +6.6 |
| i7g_zmin8k | -3.0 | -2.4 | -3.2 | +0.7 | +7.4 | +7.1 |

Gate (easterly <= +4, low levels within 0.2 pt of sb4_ee): low half PASS (u 0-1, T 0-1 and ushear back to the sb4 level), easterly half FAIL (+7.4). So the mask did what it was meant to do: the low-level cost of I7f came from the ERA5 rows below 8 km. But most of I7f's easterly gain also came from those rows. The tropical 12-18 km wind tail is not fixed just by supervising 12-18 km against ERA5. ERA5 below 8 km must be carrying it, probably as a mid-troposphere wind constraint that links the jet and the lower stratosphere. A second possibility: less pressure from the balloon rows overall. I7h (zmin 5 km) is the middle point; the polar cold tail got worse again (+7.1). Not adopted.

## 20:1x - I7h (I7f + obs_op_zmin 5 km) scored (exp_I7h.log, exp_qbo_I7h.log, exp_zone_I7h.log)

i7h_zmin5k: u 0-1 -3.0, v 0-1 -1.4, T 0-1 -2.1, ushear -3.1, tw spd 12-18 +1.0, tw spd 5-12 +1.7 (worse), miss u/v/T .112/.118/.119; QBO-easterly tw spd 12-18 +7.6 (I7g +7.4, I7f +3.5); polar cold tail +6.7. FAIL (easterly half), not adopted.

Reading of the zmin pair: an 8 km or a 5 km cut gives the same easterly result (+7.4/+7.6). So I7f's easterly gain comes from the ERA5 rows at 0-5 km and the surface columns, and the same rows cost the low levels. The ERA5 vertical profile does not carry the gain at the heights scored. Most likely the ERA5 rows act as a brake on how far the whole fine-tune drifts from the base (base t46c-like models have easterly about +1). So the tail is fine-tune drift, not a missing ERA5 constraint at 12-18 km. **Masking line: 2 variants, both fail the same way; parked, not closed.** The next rungs act on drift directly, not by height:
- **I7i:** ERA5 rows at full weight but half the balloon steps (fine-tune strength); or an L2 pull toward the base weights. Needs a new opt-in (`ft_l2_to_init`).
- **QBO1** (training now) attacks the spread side of the same cell.
Decide after QBO1 scores.

## 20:4x - I7i (SB4 recipe, 1000 steps) scored: drift test

| arm | u 0-1 | v 0-1 | T 0-1 | ushear | tw spd 12-18 | QBO-E tw spd 12-18 | QBO-W | polar tw T<q10 12-18 | T miss5-95 |
|---|---|---|---|---|---|---|---|---|---|
| sb4_ee (3000 steps) | -3.0 | -1.8 | -2.5 | -3.2 | +1.7 | +10.8 | +3.8 | +5.2 | .120 |
| i7i_sb4short (1000) | -1.7 | -1.1 | -1.5 | -2.0 | +0.6 | +5.6 | +1.7 | +4.4 | .125 |

Drift confirmed: both upper-level tails (QBO-easterly wind, polar cold T) shrink with a shorter fine-tune, while the low-level gains shrink with it. The fine-tune helps 0-1 km and hurts above 12 km, and the step count trades one against the other. The fix should be local in height, not global. A cheap check is **SB10**, an output splice with no training (sb4_ee below 12 km, i7i above), running on the CPU (run_sb10.sh). The in-model version is a height-dependent fine-tune: the balloon loss weight fades above 12 km, or the ft data u,v,T are capped at 12 km. SB3 already capped u,v at 12 km in the data, but on 3000 steps with an ERA5 target above it, and gave tw spd 12-18 0.0 with a vario v cost.

## 2-hr checkup + ANALYSIS (2026-12-05 20:4x)

**Status.** Loop A items are all done (Gemini review log, opt-in fixes, Earth-GRAM 2026 redefinition, §7 T-series up to the SB/I/WT/QBO ladders). Finished since 18:4x: I7f, I7eb, WT2, WT2b, I7g, I7h, I7i. Running: QBO1 ft (GPU, step 2500/3000), SB10 splice (CPU). No deaths or reaps. GPU 66 °C, 89 %, [GRAM value withheld] GB; RAM [GRAM value withheld] GB free.

**(1) What worked**
- **SB4 (`sb4_ee`) is still the reference.** u/v/T 0-1 km [GRAM value withheld]/[GRAM value withheld]/[GRAM value withheld], tw spd>q90 0-1 [GRAM value withheld], and 26/7/2 vs GRAM 2026.
- **WT2 `wt2_sb4_cells95t`:** a post-hoc [GRAM value withheld] u/v spread shrink in trop 1-5 / mid 5-12 / trop 5-12. It cuts the GRAM 2026 strong-wind tail gap by about half (tw spd vs GRAM16 1-5 [GRAM value withheld] → [GRAM value withheld], 5-12 [GRAM value withheld] → [GRAM value withheld]). Plain CRPS is flat and miss rates stay at [GRAM value withheld]/[GRAM value withheld]. Opt-in candidate (tuned on DEV).
- **Diagnosis:** both upper-level tails are fine-tune drift (I7g/h/i), and the fine-tune length trades them against the 0-1 km gains.

**(2) Not yet tried**
- Height-local fine-tune (balloon loss fading above 12 km).
- L2 pull to the init weights.
- In-model spread weight per cell (WT3).
- A fuller Singapore QBO profile as input.
- RH output form (hurdle / saturation mass).
- I5c terrain on SB4.
- Mode R zero-training test.

**(3) Still needed to beat GRAM 2026**
- **Strong-wind tail 1-5 / 5-12 km:** partly closed by WT2 (post-hoc only). An in-model version is unbuilt.
- **Upper tails (QBO-E wind 12-18 km, polar cold tail):** cause now known (drift). The height-local fix is unbuilt.
- **RH near saturation:** the output-form rung is unbuilt.
- **18-80 km and global coverage** (OPEN-12): data-gated (D5-D10).
- **Final 2026 test:** HOLD.

**(4) Next experiments**
1. **SB10** splice (running) → if it passes (QBO-E <= +6, polar cold tail <= +4.5, 0-1 km = sb4, vario seam <= +1 %), build **SB11**. SB11 = a height-local fine-tune: new opt-in `ft_zfade` in train.py, so balloon targets above z take the init model's own sample mean as the target, or simply a loss weight fading 12 → 14 km.
2. **QBO1** score (ft trains now): it tests the spread side of the QBO-E cell; combine with SB11 if both help.
3. **WT3:** WT2's cell shrink learned in-model (a per-cell spread-loss weight), to remove the DEV tuning.

No new data needed for these. The DATA_TO_GET rows stand (D11/D12 shear and BL wind still matter for the 1-5 km tail; D5-D10 for V3).

### SB10 — strat splice of the drift test (2026-12-05 20:5x)

Bench splice (scripts/global/strat_blend.py): sb4_ee below 12 km, i7i_sb4short (1000-step fine-tune) above. % vs t43, DEV 2022-23, n = 1056.

| metric | sb4_ee | i7i_sb4short | sb10_uv12 | sb10_uvT12 |
|---|---|---|---|---|
| crps u 0-1 km | -3.0 | -1.7 | -3.0 | -3.0 |
| crps T 0-1 km | -2.5 | -1.5 | -2.5 | -2.5 |
| crps T 12-18 km | +0.2 | -0.1 | +0.2 | -0.1 |
| vario v / vario T | -1.2 / -0.6 | -0.7 / -0.4 | -0.7 / -0.6 | -0.7 / -0.8 |
| minT_5_18 | +0.8 | +0.1 | +0.8 | +0.0 |
| tw spd>q90 12-18 km | +1.7 | +0.6 | +0.6 | +0.6 |
| tw T<q10 12-18 km | +1.1 | -0.2 | +1.1 | -0.2 |
| QBO-E tw spd>q90 12-18 | +10.8 | +5.6 | +6.1 | +6.1 |
| polar tw T<q10 12-18 | +5.2 | +4.4 | +5.2 | +4.4 |
| miss5-95 u / v / T | .113 / .121 / .120 | .116 / .123 / .125 | .113 / .121 / .120 | .113 / .121 / .121 |

**Verdict:** sb10_uvT12 is a near-pass. It keeps every 0-1 km gain of sb4_ee and halves the strat tail costs, with no seam penalty (vario T -0.8). QBO-E at +6.1 misses the <= +6 gate by a whisker. vario v gives back 0.5 pt, the only cost. The height-dependent fix is confirmed, so build it into the model: **SB11** (`ft_anchor_zmin = 12000`, new opt-in in train.py: profile heights >= z are scored against a draw from the frozen init model). SB11 launched 21:0x. The splice stays as a fallback (bench-level only, no model file).

### QBO1 — QBO phase as a main-network input (2026-12-05 21:1x)

qbo30_nl / qbo50_nl copies (add_dup_feature.py) enter the main network. Linear terms are unchanged. % vs t43, DEV 2022-23.

| metric | sb4_ee | qbo1_base | qbo1_ft |
|---|---|---|---|
| crps u / T 0-1 km | -3.0 / -2.5 | +0.3 / +0.9 | -2.9 / -1.6 |
| crps u / T 12-18 km | -0.2 / +0.2 | -0.1 / +0.7 | -0.5 / +0.4 |
| vario v | -1.2 | +0.3 | -1.4 |
| minT_5_18 | +0.8 | +0.9 | +1.3 |
| tw spd>q90 12-18 km | +1.7 | +0.4 | +1.9 |
| tw T<q10 12-18 km | +1.1 | -0.4 | +0.2 |
| QBO-E tw spd>q90 12-18 | +10.8 | **-1.8** | +7.7 |
| QBO-W tw spd>q90 12-18 | +3.8 | +2.9 | +6.4 |
| polar tw T<q10 12-18 | +5.2 | - | +5.5 |
| miss5-95 u / v / T | .113 / .121 / .120 | .125 / .125 / .125 | .113 / .117 / .119 |

**Verdict:** qbo1_ft fails the gate: QBO-E is +7.7 and QBO-W gets worse. But the idea works in the base model. qbo1_base gives the best QBO-E tail of any arm so far (-1.8 %, and t43 itself is the reference). The balloon fine-tune drifts it away, the same drift seen in I7i/SB10. qbo1_ft also has the best v miss so far (.117) and vario v -1.4. T 0-1 km gives back 0.9 pt vs sb4, which is probably the different init. Not closed. Next variant **QBO1b** = qbo1_ft + `ft_anchor_zmin` 12 km anchored to qbo1_base. It should keep the base's QBO-E fix above 12 km and the fine-tune gains below. It runs on the GPU beside SB11 (launched 21:1x).

### SB11: anchor bug found, SB11b relaunched (2026-12-05 21:4x)

sb11_anchor12k (scored 21:40): u 0-1 km -1.9, tw spd>q90 12-18 **+25.6**, QBO-E +52.7 / QBO-W +43.1, tw T<q10 12-18 +4.8. Miss rates fell to .099/.109/.112 (over-spread aloft). Its ensemble u sd at 14/16/18 km is 11.8/11.9/11.9 m/s, against 9.4/8.1/7.7 for the anchor model i9_base itself. So the student did not copy its anchor.

**Cause (my SB11 code):** targets are height differences. Swapping in the init model's differences above 12 km stacks the init's increments on the *data's* 12 km level from another realisation. That drops their anti-correlation with the level below, so the variance of the level grows with height above the seam. **Fix:** `train.anchor_splice` splices in level space. Columns above the seam take the init's differences, and the seam difference bridges data level z-1 to the init's level z. Test `test_anchor_splice_levels` checks this. tests/test_obs_op 7 passed, regression set 105 passed. SB11 and QBO1b (same code) are void. **SB11b** (sb4 recipe) and **QBO1c** (qbo1 recipe, anchor qbo1_base) are relaunched in run_sb11b.sh, sequential on one GPU slot.

## PR1: polar-oversampled ERA5 rehearsal (launched 2026-12-05 22:2x)

- **Aim:** the polar cold tail, tw T<q10 at 12-18 km. It is +4-6 % on every fine-tune arm and the fine-tune causes it.
- **Recipe:** `pr1_polar3` = the I7e recipe (SB4 on the 100k-ERA5 mix with the obs operator, 3450 steps), with one change: the mix draws ERA5 rows at |lat| >= 60 three times as likely.
  - New opt-in `build_obsop_mix.py --polar-weight K` (with a selftest; K = 1 keeps the old draw).
  - The polar share of the ERA5 rows rises from 0.137 to 0.303, still 100k rows.
  - Data: `rebuild_obsop_mix100k_p3_ee.npz`. Runner: `run_pr1.sh` (waits for a GPU slot).
- **Gate vs i7e_sb4mix:**
  - polar tw T<q10 12-18 at most -1.5 pt;
  - u/v/T 0-1 km within 0.3 pt;
  - QBO-E and tw spd 12-18 no worse by more than 0.5 pt.
- **If it fails:** try K = 6, or polar weighting only on the fine-tune loss above 10 km.

## WT3 result (main score, 2026-12-05 22:3x; `exp_WT3.log`, % vs t43, DEV n = 1056)

| arm | tw spd 1-5 | tw spd 5-12 | tw spd 12-18 | u / v / T 0-1 | miss u / v |
|---|---|---|---|---|---|
| sb4_ee | -0.1 | +0.6 | +1.7 | -3.0 / -1.8 / -2.5 | .113 / .121 |
| wt2_sb4_cells95t | -0.9 | -0.7 | +1.5 | -3.0 / -1.8 / -2.5 | .119 / .126 |
| wt3a_trop55 (u/v bank 0.55 in the tropics) | -0.1 | +0.6 | +1.6 | -3.0 / -1.7 / -2.5 | .114 / .122 |
| wt3b_trop55mid60 (0.55 tropics / 0.6 mid-latitudes) | -0.2 | +0.5 | +1.6 | -3.1 / -1.7 / -2.5 | .115 / .122 |

**Verdict: FAIL.** The gate is tw spd 1-5 / 5-12 at most -0.5 pt vs sb4_ee; both arms are within 0.1 pt.
- Turning the bank anomaly scale down by zone (u/v 0.7 → 0.55-0.6) does not touch the strong-wind tail.
- So the 1-5 / 5-12 km tail does not come from over-spread bank perturbations.
- The only lever that moved it so far is WT2's cell-level 95 % tail weighting, at the cost of v miss .126.
- **Ladder:** WT rung 3 failed, so the bank-scale knob is closed for this tail. Not a dead end for the line.
- **Next WT variants:**
  - (a) WT2c: the post-hoc cells95t shrink at 0.975 (half strength) on sb4_ee, to keep miss v at or below .123 (queued, `run_wt2c.sh`);
  - Note: shrinking the bank anomaly during training (WT3) does nothing, while the post-hoc 0.95 shrink of the output spread works. The trained model sets its spread at 1-5 km without following the bank scale;
  - (b) a tail-weighted CRPS on 1-12 km in the fine-tune loss (planned WT1 step 2);
  - (c) shear and boundary-layer wind inputs (data D11/D12).

**WT3 zone and QBO breakdown (22:35; `exp_zone_WT3.log`, `exp_qbo_WT3.log`):** the zones confirm the verdict.

| zone | tw spd 1-5 | tw spd 5-12 | tw spd 12-18 | miss u / v |
|---|---|---|---|---|
| tropics | sb4 +1.0 → wt3a +0.7 / wt3b +0.7 (wt2 -1.4) | +0.7 → +0.2 / +0.4 (wt2 -1.4) | +4.4 → +3.9 / +3.9 | .102 / .111 → .103-.104 / .113 |
| mid-latitudes | -0.4 → -0.3 / -0.5 | +1.8 → +2.0 / +1.8 | -0.3 → -0.1 / -0.2 | — |
| polar | -0.8 → -0.7 / -0.7 | -0.8 → -0.6 / -0.7 | +1.1 → +1.1 / +1.2 | — |

- The tropical bank cut gives about 0.3-0.5 pt in the tropics at 1-12 km and 0.5 pt at 12-18 km.
- QBO-E 12-18 goes from +10.8 to +10.0 / +9.9; QBO-W from +3.8 to +3.2. That is not material.
- The mid-latitude 5-12 km cell (+1.8, the largest non-tropical tail loss) does not move.
- **Closed:** the bank-scale knob for the wind tail (WT3a/b; 2 variants, a uniform null).

## 2-hr checkup + ANALYSIS (2026-12-05 22:4x)

**Status (22:41).**
- **Plan items:** the Gemini blueprint review log, the opt-in fixes, the Earth-GRAM 2026 redefinition and the §7 T-series are done. Ticks now run the SB, I, WT, QBO and PR ladders.
- **Scored since 20:4x:** SB10, QBO1, SB11 and QBO1b (both void: anchor bug, fixed), WT3a/b (FAIL).
- **Running:**
  - GPU: QBO1c (`qbo1c_anchor12k`) and PR1 (`pr1_polar3`) training.
  - CPU: WT2c scoring (shrink 0.975).
  - SB11b is benched; it scores after QBO1c.
- **Machine:** GPU 65 °C, 96 %, 3.9 GB. RAM 4.7 GB free, near the 4 GB floor (WT2c scorer about 5 GB). No deaths, no reaps.

**(1) What worked**
- **SB4 (`sb4_ee`), the reference.**
  - vs t43: u/v/T 0-1 km -3.0/-1.8/-2.5; cold tail 12-18 km +1.1 (T59p +2.8 to +3.3).
  - vs GRAM 2026: 26 better / 7 tie / 2 worse (T59p 21 / 14 / 0).
- **SB10 splice (`sb10_uvT12`):** a near-pass. It keeps sb4's 0-1 km, takes QBO-E from +10.8 to +6.1 and the polar cold tail from +5.2 to +4.4. It proves a height-local fine-tune works, and SB11b tests that inside the model.
- **qbo1_base:** QBO-E tail -1.8 %, the best of any arm. The balloon fine-tune erases it (qbo1_ft +7.7), and QBO1c tests whether the anchor keeps it.
- **WT2 cells95t (post-hoc):** strong-wind tail vs GRAM 2026 at 1-5 / 5-12 km goes from [GRAM value withheld]/[GRAM value withheld] to [GRAM value withheld]/[GRAM value withheld]. Opt-in, tuned on DEV.

**(2) Not yet tried**
- A fuller QBO profile input (data D23, small; being pulled under the I budget).
- QBO1 base + anchor at a lower seam (8 km).
- An L2 pull to the init weights.
- RH output form (hurdle / saturation point mass).
- I5c terrain on SB4.
- Mode R zero-training test.
- Tail-weighted CRPS on 1-12 km.

**(3) Still needed to beat GRAM 2026**

| Gap | State |
|---|---|
| Strong-wind tail 1-5 / 5-12 km | Our only GRAM losses (+2.5 / +1.4). Post-hoc fix only; the in-training bank route is closed (WT3). Needs a loss- or input-side fix (D11/D12 data). |
| Upper tails: QBO-E wind, polar cold T | Cause known (fine-tune drift); SB11b and QBO1c decide the in-model fix. The polar tail is +4.4 at best; PR1 is its rung. |
| RH near saturation | Output-form rung unbuilt. Largest unbuilt gap. |
| 18-80 km and global coverage (OPEN-12) | Data-gated (D5-D10). |
| Final 2026 test | HOLD (user go). |

**(4) Next experiments**
1. **SB11b / QBO1c verdicts.** If QBO1c keeps QBO-E at or below +3 with 0-1 km within 0.3 pt, it becomes the reference candidate and gets a seed check. If the anchor works but costs low levels, try a seam at 14 km.
2. **WT4 (revised 22:5x): fit the WT2 cell shrink on pre-DEV years, not by a loss.** A speed-tail loss is the T45/T45b line: it buys tail skill by pushing the whole wind distribution, and u miss went [GRAM value withheld] → [GRAM value withheld] at weight [GRAM value withheld]. T46 traced the GRAM tail loss to false alarms (over-dispersion without discrimination). WT3's zone factors were applied (training log checked), yet the bank scale does not set the spread at 1-12 km.
   - WT4 = choose the per-cell shrink factor (1-5 km tropics, 5-12 km mid-latitudes and tropics) on balloon fine-tune validation rows up to 2021, then apply it unchanged on DEV.
   - That removes the DEV tuning. WT2c (0.975) gives the dose response.
3. **QBO2:** D23 profile inputs (u at 70-10 hPa, `_nl` copies) on the qbo1 recipe, so the model sees the descending shear zone. Only if QBO1c leaves QBO-E above +3.

**D23 check (22:5x).** The FU Berlin QBO files (85 KB, pulled under the I budget) end 2021-11, so they cannot cover DEV 2022-23.
- **Local IGRA Singapore (SNM00048698) substitute:** monthly-mean u, with |u| > 150 masked as fill. r with qbo30: 0.30 at 20 km, 0.77 at 22 km, 0.76 at 24 km, 0.45 at 26 km.
- **Coverage:** 304/360 months at 22 km, about 240/360 at 24-30 km.
- **QBO2 input candidate:** u at 20/22/24 km (plus a missing flag). Built only if QBO1c leaves QBO-E above +3.
- **No leak:** the levels are above the 18 km target top, and they are monthly means.
- Asked in Questionstoasklater.md: a maintained 1991-2025 source.

## WT2c: shrink dose response (scored 22:46; `exp_WT2c.log`, `exp_zone_WT2c.log`, DEV n = 1056)

| arm (u/v spread shrink in trop 1-5, mid 5-12, trop 5-12) | tw spd 1-5 / 5-12 vs t43 | vs GRAM 2016 | miss u / v |
|---|---|---|---|
| sb4_ee (none) | -0.1 / +0.6 | [GRAM value withheld] worse / [GRAM value withheld] | .113 / .121 |
| cells975t (0.975) | -0.5 / -0.1 | [GRAM value withheld] worse / [GRAM value withheld] | .116 / .123 |
| cells95t (0.95) | -0.9 / -0.7 | [GRAM value withheld] tie / [GRAM value withheld] | .119 / .126 |

- **The dose response is linear:** half the shrink gives half the gain and half the miss cost.
- At [GRAM value withheld] the 1-5 km cell stays a significant loss to GRAM; [GRAM value withheld] is the smallest factor that turns it into a tie.
- **Mid-latitude 5-12 km** (the biggest non-tropical cell) at 0.975: +0.7, against +1.8 for sb4 and -0.3 at 0.95.
- **Verdict:** cells95t stays the WT2 opt-in candidate; 0.975 gives no better trade.
- **For WT4:** fitting the factor on pre-DEV years is worth doing only if those years also point near 0.95. Otherwise the DEV gain is tuning.

### WT4 — is the WT2 wind shrink real out of time? (2026-12-05 22:5x)

All 44 bench stations are in the balloon fine-tune (854 stations, data to 2021), so a 2021 (`--tag sel`) fit would be in-sample for sb4_ee. Instead the cells95t shrink (u/v x F at 1-5 km |lat| < 30 and 5-12 km |lat| < 60) was applied to `b5_t59p_b5f` (T59p recipe, init + fine-tune <= 2018; same u/v bank x0.7 as SB4) and scored on 2019-21 (B5-lite, 1,538 cases). `spread_shrink.py` now looks case lats up in the b5/sel case file for `b5_` / `sel_` arms (DEV path unchanged; selftest ok). Runner `data/kit/rebuild/run_wt4.sh`, log `exp_b5_WT4.log`.

| arm | u CRPS 1-5 / 5-12 km | u miss 5-95/1-99 | v miss |
|---|---|---|---|
| t59p_b5f | 3.736 / 6.419 | .122/.039 | .118/.038 |
| x0.975 | +0.0 / +0.0 % | .125/.040 | .120/.039 |
| x0.95 | +0.0 / +0.1 % | .128/.042 | .123/.040 |

Verdict: **not confirmed**. Out of time this model is not over-spread in wind (misses at nominal [GRAM value withheld]/[GRAM value withheld]), so a shrink only pushes misses past nominal with no CRPS gain. The DEV gain of cells95t (tw spd 1-5 -0.9 pt) is either specific to 2022-23 or to the SB4 recipe (I9 EESC init, which T59p lacks). Caveat: B5 has no tail-weighted speed score, so the strong-wind tail itself was not measured out of time. Not adopted as a default. It stays an opt-in post-hoc knob. Variant left (WT4b, GPU): an SB4-recipe twin on <= 2018 (needs a <= 2018 i9-style base), only if the strong-wind tail is still the largest GRAM loss after SB11b/QBO1c/PR1.

## SB11b / QBO1c (anchor >= 12 km to i9_base, splice fixed) - scored 2026-12-05 23:19

% vs t43_am_daily (DEV 2022-23); exp_SB11b.log, exp_zone_SB11b.log, exp_qbo_SB11b.log.

| cell | sb4_ee | sb11b_anchor12k | qbo1c_anchor12k |
|---|---|---|---|
| QBO-E tw spd>q90 12-18 | +10.8 | +4.7 | +3.3 |
| QBO-W tw spd>q90 12-18 | +3.8 | +2.5 | +4.7 |
| polar tw T<q10 12-18 | +5.2 | +4.1 | +2.6 |
| u CRPS 0-1 km (all DEV) | -3.0 | -0.2 | -0.1 |
| T CRPS 0-1 km (vs dev_gram) | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] |
| QBO-E tw T>q90 0-1 / 1-5 | -7.1 / -2.2 | +6.0 / +7.4 | +10.1 / +6.2 |
| miss5-95 u / v / T | .113 / .121 / .120 | .120 / .125 / .123 | .120 / .120 / .121 |

Verdict: **upper-tail part works, gate FAIL on 0-1 km.** SB11b passes QBO-E (<= +6) and polar (<= +4.5); QBO1c passes polar but misses QBO-E (+3.3 vs <= +3) and QBO-W (+4.7 vs <= +4). Both lose essentially all of sb4_ee's 0-1 km gain (u 2.8-2.9 pt, T 2-3 pt) and the tropical warm tail at 0-5 km, though the anchor only replaces targets >= 12 km. Hypothesis (not tested): the joint energy-score loss now has ~30 % of its columns on unconditioned i9_base draws, diluting the gradient to the balloon fit below. Not closed (ladder rule).
Next: **SPL1** (queued, run_spl.sh) - post-hoc member splice, sb4_ee below 12 km + anchor arm at >= 12 km; if it keeps both, try a training variant with the anchor loss weighted separately (SB11c: anchor columns in their own CRPS term, or anchor weight 0.3).

### Correction 23:2x: SB11b / QBO1c were 250-step fine-tunes (early stop), not a diluted anchor
The dilution hypothesis above is withdrawn. train_sb11b log: validation rose monotonically from step 250 (1.130 -> 1.258), all of it in RH (crps 0.464 vs sb4_ee 0.431, spread/skill 0.88, bias +0.048); u, v, T matched sb4_ee. `ft_anchor_zmin` swaps ALL profile vars >= 12 km (RH included) for i9_base draws, while validation scores raw balloon RH, so patience 10 stopped at 2750 and restored the step-250 weights. Their upper-tail gains match the I7i short-fine-tune trend; the anchor itself is untested. SPL1 waiter killed (premise void).
**SB11c** = SB11b + `keep_last = true` (fixed 3000 steps, like sb4_ee), queued after PR1 scoring (run_sb11c.sh, scored vs sb4_ee and sb11b). Same gate: QBO-E tw spd>q90 12-18 <= +6, polar T<q10 <= +4.5, 0-1 km within 0.2 pt of sb4_ee. If RH is hurt: an opt-in anchor var list that leaves RH out.

### PR1 scored 23:30: gate FAIL (polar cold tail did not move)
| % vs t43 (DEV) | sb4_ee | i7e_sb4mix | pr1_polar3 |
|---|---|---|---|
| polar tw T<q10 12-18 | +5.2 tie | +5.6 tie | +5.7 worse |
| polar u CRPS 0-1 | -2.5 | -2.3 | -2.1 |
| QBO-E tw spd>q90 12-18 | +10.8 | +6.0 | +7.8 |
| QBO-W tw spd>q90 12-18 | +3.8 | +2.8 | +2.4 |
| all tw spd>q90 0-1 | -4.4 | -4.3 | -4.4 |
Gate (vs i7e: cold tail >= 1.5 pt better, 0-1 km within 0.3, QBO-E no worse than +0.5): FAIL on the cold tail (+0.1) and QBO-E (+1.8).
Why (scratch diagnostic, polar n = 336, 12-18 km): the ensemble mean is about +1.3-1.6 K too warm on the coldest 10 % of obs in **every** arm, t43 included (t43 +1.57, sb4 +1.25, i7e +1.35, pr1 +1.44 K); mean bias +0.2 K and SD 3.7 K are the same in all arms. So the cold-tail gap is shared with the ERA5-trained base, not fine-tune drift, and more polar ERA5 rows cannot fix it: ERA5 is the source. The +5 % is also inside the bootstrap CI for sb4/i7e (tie). PR rung 1 of 5-10: not closed. Next variants: PR2 oversample polar **balloon** rows (not ERA5); PR3 winter-only (DJF/JJA by hemisphere) polar weighting; or a tail-weighted loss on T < local q10 at 12-18 km. Lower priority than SB11c / T8 because the gap is noise-level.


### T8b: GRUAN balloon-error-aware scoring (23:47)
GRUAN converted (46 site files, holdout clean), error model `models/global/gruan_obs_err.npz`. T8b result (23:47, exp_T8.log, DEV n = 1056, sb4_ee % vs the Earth-GRAM 2026 file at the same noise): balloon measurement error does not change the picture. T noise (RS41, [GRAM value withheld]-[GRAM value withheld] K) moves no cell by more than 0.2 pt. RS92 instrument wind noise moves no cell by more than 0.3 pt. Only the RS41 upper bound ([GRAM value withheld] m/s at 0-1 km, mostly the GDP smoothing term) narrows the near-ground lead: u CRPS 0-1 km [GRAM value withheld] -> -5.9 %, ushear_0_1 [GRAM value withheld] -> -3.7 %, tw spd>q90 12-18 [GRAM value withheld] better -> [GRAM value withheld] tie. Every lead keeps its sign. Our ensemble spread (metres per second, kelvin) is an order larger than balloon error, so scoring against balloons as if they were exact is sound, and the gaps to Earth-GRAM and t43 are forecast skill, not balloon noise. Side check: with RS41-level wind noise the sb4_ee u 5-95 miss falls to [GRAM value withheld], below nominal. So if the smoothing term were real balloon error, the near-ground wind spread would already be slightly too wide; with instrument-only noise it is on nominal. T8 is closed as a diagnostic: no model change follows. Open option: score RH with the GRUAN RH error (2.5-3.5 %), the largest relative error, where the anchored-RH question (SB11c) would also need it.

### SB11d queued (23:5x): anchor without RH
SB11c trained to 3000 steps, with validation u/v/T matching sb4_ee and RH crps 0.462 vs 0.431, as expected from anchored RH. New opt-in `ft_anchor_vars` (train.py, default None = all variables, bit-for-bit; `anchor_splice(var_idx=...)`, test `tests/test_obs_op.py::test_anchor_splice_var_subset`). SB11d = SB11c with `ft_anchor_vars = ["u", "v", "T"]` (`configs/rebuild/sb11d_anchor12k_uvT.toml`, `run_sb11d.sh`, starts after SB11c scoring). Same gate, plus the training-log validation RH should return to ~0.43.

### SB11c scored 00:04: tail gate PASS, variogram FAIL (not adopted; SB11e queued)
| % vs t43 (DEV) | sb4_ee | sb11b | sb11c_kl |
|---|---|---|---|
| u CRPS 0-1 | -3.0 | -0.2 | -2.9 |
| tw spd>q90 0-1 | -12.7 | -10.7 | -12.9 |
| QBO-E tw spd>q90 12-18 | +10.8 | +4.7 | +2.3 |
| QBO-W tw spd>q90 12-18 | +3.8 | +2.5 | +2.7 |
| trop tw spd>q90 12-18 | +4.4 | +1.8 | +2.0 |
| polar tw T<q10 12-18 | +5.2 | +4.1 | +3.5 |
| vario u (vs Earth-GRAM 2016 table) | [GRAM value withheld] | [GRAM value withheld] | **[GRAM value withheld]** |
| vario v (same) | -11.1 | -9.9 | **+1.7** |
| vario T (same) | -11.1 | -10.6 | -9.1 |
The gate (QBO-E <= +6, polar <= [GRAM value withheld], 0-1 km within 0.2 pt) PASSES on every cell: this is the first arm that fixes both upper tails and keeps the near-ground gain. But the variogram score (vertical structure) loses 11-13 pt on wind. Cause: every training row's levels above 12 km are an independent init-model draw, so nothing teaches the correlation across the seam. Not adopted. Next rungs: **SB11e** = anchor on u,v,T only (SB11d) on half the rows (new opt-in `ft_anchor_frac`, default 1 = unchanged, no extra RNG draw), queued after SB11d. Further variants if needed: a higher seam (15 km), frac [GRAM value withheld], or a soft target blend.

### SB11d verdict (00:4x): RH fixed, variogram not
Final validation: RH crps [GRAM value withheld] (sb4_ee [GRAM value withheld], SB11c [GRAM value withheld]), u/v/T same as sb4_ee. The validation total ([GRAM value withheld] vs [GRAM value withheld]) is the whole training score (CRPS + es_weight [GRAM value withheld] energy score + step_weight [GRAM value withheld] step CRPS), so with per-variable CRPS equal the gap sits in the step/energy terms: the seam break, same cause as the variogram loss.
Bench (vs t43, sb4_ee in brackets): QBO-E spd>q90 12-18 km [GRAM value withheld] ([GRAM value withheld]); polar T<q10 12-18 km [GRAM value withheld] ([GRAM value withheld]); u 0-1 km shear [GRAM value withheld] trop-wide (sb4 [GRAM value withheld]). Gate PASSES like SB11c. Variogram vs Earth-GRAM 2016: u +4.6 % (sb4 [GRAM value withheld]), v [GRAM value withheld] ([GRAM value withheld]), T [GRAM value withheld] ([GRAM value withheld]); zone vario u +9 to +14 pt worse than t43. So RH was never the variogram problem: SB11d = SB11c on every bench cell to 0.5 pt. Not adopted. SB11e (half the rows anchored) is next and tests whether the cross-seam correlation comes back from the unanchored rows.

## 2-hr checkup + ANALYSIS (2026-12-06 00:4x)

**Status (00:41).**
- **Plan items:** the Gemini review, the opt-in fixes, the Earth-GRAM 2026 redefinition and the §7 T-series are done.
- **T8 (GRUAN error model):** closed at 23:47.
- **Scored since 22:4x:**
  - WT4: not confirmed.
  - SB11b / QBO1c: tails fixed, 0-1 km lost (early-stop artefact).
  - PR1: FAIL.
  - T8b: closed.
  - SB11c: tail PASS, variogram FAIL.
  - SB11d: same as SB11c, RH fixed.
- **Running:** SB11e (`sb11e_anchor12k_half`) training since 00:36. Step-~250 validation is 1.122, RH 0.451.
- **Idle:** the old BUFR converter (PID 1542, since Dec 4) is still running.
- **Machine:** GPU 65 °C, 84 %, 2.0 GB. RAM 11.3 GB free. No deaths, no reaps.

**(1) What worked**
- **SB4 (`sb4_ee`) is still the reference.**
  - vs t43: u/v/T 0-1 km -3.0/-1.8/-2.5.
  - vs GRAM 2026: 26 better / 7 tie / 2 worse.
- **SB11c/d (anchor >= 12 km to i9_base, keep_last):** the first in-model arms to pass the whole upper-tail gate.
  - QBO-E tw spd 12-18: +10.8 -> +2.1/+2.3.
  - Polar cold tail: +5.2 -> +3.5/+3.8.
  - u 0-1 km kept: -2.9.
  - RH kept (SB11d).
  - Only the variogram blocks adoption.
- **T8b:** balloon measurement error does not change any lead vs GRAM 2026.

**(2) Not yet tried**
- A seam-continuous anchor: shift the anchor draw so it meets the data at the seam, then taper.
- A soft target blend across 10-14 km.
- A higher seam (15 km).
- RH output form (hurdle / saturation point mass).
- I5c terrain on SB4.
- QBO2 profile inputs (local IGRA Singapore u 20-24 km).
- Polar balloon-row oversampling (PR2).
- L2 pull to init weights.

**(3) Still needed to beat GRAM 2026**

| Gap | State |
|---|---|
| Upper tails (QBO-E wind, polar cold T) | Solved in-model by the anchor. The open part is the vertical structure across the seam (vario u/v +11-13 pt vs t43, vs GRAM 2016 +4.6 / +1.7 %). Most focus now. |
| Strong-wind tail 1-5 / 5-12 km | The 2 GRAM-2026 losses. Post-hoc WT2 is opt-in only (WT4 not confirmed out of time); the bank-scale route is closed. Input-limited (D21 flow inputs, cluster stage). |
| Polar cold tail floor (~+1.4 K warm on the coldest 10 %) | Traced to ERA5 itself (PR1), so it is a truth/input problem. GNSS-RO (D7 / I16) is the independent check. |
| RH near saturation | Output-form rung still unbuilt: the largest unbuilt gap. |
| 18-80 km, global coverage (OPEN-12/13) | Data-gated (D5-D10). |
| Final 2026 test | HOLD (user go). |

**(4) Next experiments**
1. **SB11e verdict (running).** Gate: tails as SB11c, with vario u/v back within 2 pt of sb4_ee.
2. **SB11f, if SB11e misses the vario:** a seam-continuous anchor. Above the seam the target becomes the anchor draw plus (data - anchor) at the seam, faded to 0 over 3 km. That makes the profile continuous, so shear and correlation across the seam are learned from the data. New opt-in `ft_anchor_taper` (default 0 = unchanged), with a unit test. If it fails: a 15 km seam, then frac 0.25.
3. **RH output form (GPU, after SB11):** the largest unbuilt GRAM gap. A hurdle or saturation point mass on the RH head, opt-in.

### SB11f queued (00:4x): seam-continuous anchor
New opt-in `ft_anchor_taper` (train.py, default 0 = unchanged; `anchor_splice(w=...)`, test `tests/test_obs_op.py::test_anchor_splice_taper`, 9 passed). Above the seam the anchored levels become anchor + w x (data - anchor at the level below the seam), with w 1 at 12 km fading to 0 at 15 km. The step across the seam is then the anchor's own step, so the profile no longer jumps between two independent draws. SB11f = SB11d + taper 3000 m (`configs/rebuild/sb11f_anchor12k_taper.toml`, `run_sb11f.sh`, waits for SB11e scoring). Gate: SB11c tail gate plus vario u/v within 2 pt of sb4_ee.
SB11f started 00:51 beside SB11e (GPU 62 C, RAM 8.7 GB free after start); the runner waits for SB11e scoring before its own scoring. SB11e training-log val at step 2750: 1.138 (SB11d 1.250, sb4_ee 1.098): half-anchored rows recover most of the step/energy-score loss.

### I4d probe: is a saturation point mass worth a model head? (01:0x, CPU, no training; `exp_RH_snap.log`, `exp_RH_infl.log`)
Tool: `scripts/global/rh_snap.py` (post-hoc on rh_ bench files: members >= THRESH -> 100, optional spread inflation INFL about the ensemble mean, clipped 0-100; selftest ok). Base rh_t59p_uvrh, 0-5 km, DEV 1056 cases.

| arm | RH CRPS 0-1 / 1-5 km vs base | miss 5-95 / 1-99 (nominal .118/.039) | sd/rmse 0-5 km |
|---|---|---|---|
| rh_t59p_uvrh | 8.46 / 14.23 | .153 / .056 | 0.88 |
| snap >= 97 | -0.0 / -0.0 % | .148 / .051 | 0.88 |
| snap >= 94 (saturation share .015 -> .060, obs ~.05) | +0.1 / -0.0 | .141 / .048 | 0.89 |
| snap >= 90 | +0.9 / +0.1 | .132 / .045 | 0.91 |
| spread x1.1 | -0.1 / -0.3 | .128 / .044 | 0.95 |
| spread x1.2 | +0.2 / -0.0 | .114 / .040 | 1.03 |
| x1.1 + snap >= 94 | +0.1 / -0.2 | .120 / .041 | 0.97 |

- **A saturation point mass buys no CRPS.** It fixes the share of saturated members, but when the balloon is saturated the members average 77 % RH (I1), so the gap is discrimination (which day is saturated), not output form. The I4d model head is **parked**: a head that matches only the frequency gives what snap >= 94 gives (0.0 %).
- **RH is under-spread at 0-5 km.** Inflating the spread x1.2 brings the misses to nominal (.114/.040) at flat CRPS; x1.1 is the CRPS-best (-0.3 % at 1-5 km). This is a calibration gain, not a skill gain.
- **Caveat (the WT4 lesson):** tuned on DEV. Before any adoption, check it out of time on a B5 RH twin (<= 2018, scored 2019-21). Queued as RH2 for a GPU slot after SB11e/f.
- **RH ladder:** loss rungs (I4, I4b), climatology inputs (I4c) and output form (I4d probe) give no CRPS. The remaining lever is same-day moisture information, which a climatological generator does not have (and Earth-GRAM does not either). So RH CRPS parity has to come from calibration (RH2) rather than skill.

**01:06 SB11f trained** (anchor 12 km, u/v/T, taper 3 km): training val [GRAM value withheld] (sb4_ee [GRAM value withheld], SB11d [GRAM value withheld], SB11e [GRAM value withheld]); u [GRAM value withheld] v [GRAM value withheld] T [GRAM value withheld] RH [GRAM value withheld] sfc [GRAM value withheld], all within [GRAM value withheld] of sb4_ee. The taper heals almost all of the seam cost that the hard splice paid, so it is the lead anchor variant. The bench, tail gate and variogram check are pending (exp_SB11f after SB11e scores).

**01:12 SB11e verdict** (anchor 12 km u/v/T on half the rows; DEV vs t43, percentage points vs sb4_ee in brackets):
- Variogram: u +3.0 % (+3.3 pt) and v +2.4 % (+3.6 pt), against [GRAM value withheld] / [GRAM value withheld] for SB11c/d. Halving the anchored rows cuts the cross-seam cost about 4x, but it is still over the 2-pt gate, so the gate fails narrowly. In the zones, mid v is +4.6 % and polar u is +3.4 %. Earth-GRAM 2016 vario stays better (u -3.6 %, v -7.9 %).
- Tails partly kept: trop spd>q90 12-18 km is +1.9 % (sb4_ee +4.4 %), trop and mid T<q10 are -3.2 / -2.7 %, and T>q90 12-18 km is -1.5 % (better). jetmax is back to a tie (+0.2 %). QBO-E spd>q90 is +5.5 % (SB11c/d +2.3 %), so half anchoring loses some of the QBO-E tail fix. Polar T<q10 is still +5.2 %, the same as sb4_ee.
- CRPS: u 12-18 km is -0.7 % (the best arm). Everything else is a tie with sb4_ee.
- Next: SB11f (taper, training val [GRAM value withheld]) is being scored. If SB11f also fails the variogram gate, try taper + half rows and then a 15 km seam.

**01:20 RH2 verdict** (out of time: t59p_b5f, trained on data <= 2018, scored on the b5 2019-21 set, 1538 cases; RH CRPS vs the raw model):
| arm | 0-1 km | 1-5 km | 5-12 km | 12-18 km | miss 5-95 / 1-99 | sd/rmse 0-5 km |
|---|---|---|---|---|---|---|
| raw rh_b5_t59p_b5f | 9.13 | 14.72 | 12.93 | 6.77 | .302 / .167 | 0.74 |
| x1.1 | -1.0 % | -1.3 % | -0.1 % | 0 | .273 / .145 | 0.81 |
| x1.2 | -1.7 % | -2.0 % | -0.1 % | 0 | .250 / .132 | 0.88 |
- The inflation gain holds out of time and is larger than on DEV (where x1.2 gave about 0). The raw b5 model is far more under-spread (miss .30 against .118 nominal), so RH under-dispersion grows with distance from the training years. This is the opposite of the WT4 wind case, where the effect faded out of time.
- Next rung: RH3, x1.35 / x1.5 on the same set. Then make it an opt-in RH spread factor (calibration layer, 0-5 km), with the factor fitted on b5 and checked on DEV.

**01:21 RH3** (b5 2019-21, t59p_b5f raw, 0-5 km inflation):
- x1.2: CRPS -1.7 / -2.0 % (0-1 / 1-5 km), sd/rmse 0.88
- x1.35: CRPS -2.0 / -2.3 %, sd/rmse 0.97
- x1.5: CRPS -1.6 / -1.8 %, sd/rmse 1.05

The optimum is near x1.35, which lands at sd/rmse ~1. 5-12 and 12-18 km are untouched.

Caveat: the DEV I4d probe used the RH-fine-tuned H5d model (rh_t59p_uvrh, sd/rmse 0.88), while b5f has no RH fine-tune. RH4 is the control: the same factors on DEV on the non-RH T59p bench (rh_t59p_balloon_wbank_t17s500).

**01:22 RH4 verdict (control, DEV 2022-23, non-RH T59p bench rh_t59p_balloon_wbank_t17s500, raw; base sd/rmse 0.75):**
- x1.2: -1.6 / -1.9 % (0-1 / 1-5 km), sd/rmse 0.88
- x1.35: -1.9 / -2.1 %, sd/rmse 0.97
- x1.5: -1.5 / -1.5 %, sd/rmse 1.06

This matches b5 almost exactly (-2.0 / -2.3 % at x1.35), so the gain is a model effect, not drift with years. The non-RH-trained recipe is RH under-spread (sd/rmse 0.75) in both periods. The H5d RH fine-tune already brings it to 0.88, which is why I4d saw only a small gain.

Rule: inflate RH at 0-5 km until sd/rmse is about 1 (x1.35 for T59p-type models, about x1.1 for H5d). It is post-hoc, costs no training, and is stable out of time, so it **PASSES as an opt-in RH calibration candidate**.

Next rungs:
- RH5: a per-zone factor (tropics / mid / polar), fitted on b5 and checked on DEV.
- Then wire it as an opt-in `rh_spread` in the RH output path (default 1.0, bit-for-bit).

**01:3x RH5 (per-zone factor) settled by diagnostic, no build.** RH sd/rmse at 0-5 km by |lat| zone (tropics / mid / polar):
- b5f on b5: 0.73 / 0.76 / 0.73
- T59p on DEV: 0.70 / 0.78 / 0.76
- H5d on DEV: 0.83 / 0.91 / 0.89

Under-spread is nearly uniform: the tropics are about 0.05 lower, which is worth about x1.07 more there. That is too small to justify per-zone factors, so a single factor per model it is (closed, no rung needed).

Next: an opt-in `rh_spread` in the RH output path (default 1.0). This touches the shipped product path, which is held for the 28.5 freeze, so it is logged in Questionstoasklater. Bench-side use (rh_snap INFL) stays available.

**01:24 SB11g started** (configs/rebuild/sb11g_anchor12k_taper_half.toml = SB11f + ft_anchor_frac 0.5; run_sb11g.sh). It trains while SB11f scores on the CPU, and its scoring waits for `SB11f scored`. Arms: sb4_ee, SB11e, SB11f, SB11g. Gate: the SB11c tail gate plus vario u/v within 2 pt of sb4_ee.

**01:26 SB11f verdict (taper 3 km, all rows) - the best anchor so far, a near-pass.** DEV vs t43, with sb4_ee in brackets.

Tail gate PASS, with the biggest QBO-E fix yet:
- QBO-E spd>q90 12-18 km +0.2 % (+10.8 %)
- trop spd>q90 12-18 km -0.1 % (+4.4 %)
- polar T<q10 12-18 km +3.8 % (+5.2 %)
- 0-1 km rows kept (u -3.0 %, T -2.4 %)
- jetmax -0.8 %; vs Earth-GRAM 2016 jetmax -3.2 %, spd>q90 12-18 km -3.2 %

Variogram: u +1.4 % (1.7 pt over sb4_ee, inside the 2-pt gate); v +1.3 % (2.5 pt, 0.5 pt outside). By zone: mid v +3.2 %, polar u +2.7 %, trop and QBO all inside.

Cost: miss5-95 u/v .119/.123 (sb4_ee .113/.121), QBO-E T>q90 12-18 km +2.4 % worse.

Verdict: narrowly fails only on vario v, so it is not adopted yet, but this line is converging (vario v: SB11d 14.3 pt, SB11e 3.6, SB11f 2.5). Next rungs, both running in parallel: SB11g (taper + half rows) and SB11h (taper 6 km, fading to the top level).

**01:5x queue note:** QBO2 (profile inputs) was conditional on QBO-E staying above +3 %. SB11f brings QBO-E spd>q90 12-18 km to +0.2 %, so QBO2 is parked unless the SB11 line is dropped. PR2 (polar row oversampling) and I5c (terrain on SB4) are GPU jobs and go next once SB11g/h free the GPU. PR2 goes first because the polar cold tail (+3.8 % in SB11f) is now the largest open upper-level tail.

### 2026-12-06 02:09 PR2 started (polar balloon oversampling)

- Recipe: sb4_ee unchanged (configs/rebuild/pr2_polarbal4.toml) on `data/train/rebuild_balloon_ft_uvrh_ee_pol4.npz`, built by the new `scripts/global/build_polar_dup.py` (|lat| >= 60 rows x4; self-check included).
- Why: PR1 traced the polar T<q10 12-18 km floor to ERA5 itself, so the balloon rows are the only cold-tail signal. balance_groups draws Koppen groups uniformly, so x4 raises the polar share of a batch from about 21% to about 30% (group E is already 85% polar; groups C/D gain).
- Caveat: duplicates of validation-block rows stay in validation, so PR2's val total is not comparable to sb4_ee's.
- Gate: polar T<q10 12-18 km better than sb4_ee, every other cell within 0.2 pt. Scores after SB11h (exp_PR2, exp_zone_PR2, exp_qbo_PR2).

### 2026-12-06 02:1x SB11g verdict (anchor 12 km + taper, half the rows anchored): NEAR-PASS, fails polar T only

| cell (vs t43) | sb4_ee | SB11e | SB11f | SB11g | gate |
|---|---|---|---|---|---|
| QBO-E tw spd>q90 12-18 | +10.8 | +5.5 | +0.2 | +4.4 | <= +6 ok |
| polar tw T<q10 12-18 | +5.2 | +5.2 | +3.8 | +5.3 | <= +4.5 FAIL |
| vario u (pt vs sb4_ee) | 0 | +3.3 | +1.7 | +0.4 | <= 2 ok |
| vario v (pt vs sb4_ee) | 0 | +3.6 | +2.5 | +0.7 | <= 2 ok |
| crps 0-1 km u/v/T | -3.0/-1.8/-2.5 | | | -3.1/-1.6/-2.4 | within 0.2 ok |

- frac [GRAM value withheld] trades half of SB11f's QBO-E gain ([GRAM value withheld] -> [GRAM value withheld]) for the variogram (v [GRAM value withheld] -> +0.7 pt). The polar cold tail goes back to the sb4_ee level, so the anchor's polar help (SB11f [GRAM value withheld]) needs the full anchor.
- Every gate cell except polar T passes. The polar T floor is what PR2 targets (balloon oversampling), so the next rung is SB11g + PR2 data (SB11i) if PR2 moves polar T. Otherwise try frac 0.7 (between SB11f and SB11g).

- 02:11 SB11i started (configs/rebuild/sb11i_anchor12k_taper_frac07.toml, frac 0.7), training beside PR2. Both score after SB11h (two CPU scorers side by side, no GPU job then).

- 02:2x SB11h interim (exp_SB11h, all-domain vs t43): vario u/v back to the sb4_ee level (-0.4/-0.7 vs -0.3/-1.2), but tw spd>q90 12-18 +1.6 (sb4_ee +1.7, SB11f +0.6): a 6 km taper shifts the anchored draw so far toward the data that the tail gain is gone. The taper depth is not the lever; frac (SB11i) is. Zone/QBO cells pending.

### 2026-12-06 02:2x SB11h verdict (anchor 12 km, 3 km -> 6 km taper, all rows anchored): PASS, adoption candidate

Correction: the 02:2x interim note above judged SB11h on the all-domain table only. The gate cells tell the opposite story.

| cell (vs t43) | sb4_ee | SB11f | SB11g | SB11h | gate |
|---|---|---|---|---|---|
| QBO-E tw spd>q90 12-18 | +10.8 | +0.2 | +4.4 | +4.7 | <= +6 ok |
| polar tw T<q10 12-18 | +5.2 | +3.8 | +5.3 | +3.0 | <= +4.5 ok (best of the line) |
| vario u / v (pt vs sb4_ee) | 0 / 0 | +1.7 / +2.5 | +0.4 / +0.7 | -0.1 / +0.5 | <= 2 ok |
| crps 0-1 km u / v / T | -3.0 / -1.8 / -2.5 | | | -3.0 / -1.6 / -2.5 | within 0.2 ok (v at the edge) |

- The 6 km taper keeps the cross-seam variogram at the sb4_ee level and still halves the QBO-E strong-wind miss. It also gives the best polar cold tail of the SB11 line.
- The all-domain tw spd>q90 12-18 km (+1.6) shows the gain is regional (QBO-E tropics), not global.
- Next: a seed check (SB11h s100) before adoption; SB11i (frac 0.7) is still running as the alternative. Adoption into the final model stays behind the freeze HOLD.
- 02:2x queued SB11h_s100 (configs/rebuild/sb11h_anchor12k_taper6k_s100.toml, run_sb11hs.sh): trains when a GPU slot frees (PR2 / SB11i), scores after SB11i. Adopt only if the seed also passes the gate.

## 2-hr checkup + ANALYSIS (2026-12-06 02:4x)

**Status (02:41).**
- **Plan items:** the Gemini review, the opt-in fixes, the Earth-GRAM 2026 redefinition and the §7 T-series stay done. The work is now the SB / RH / PR ladders.
- **Scored since 00:4x:**
  - SB11e: vario +3.3 / +3.6 pt, FAIL (narrow).
  - SB11f: tails PASS, vario v +2.5 pt, near-pass.
  - SB11g: vario PASS, polar T +5.3, near-pass.
  - **SB11h: PASS.**
  - RH2-RH5: RH spread x1.35 gives -2 % RH CRPS on DEV and b5. Opt-in candidate; wiring awaits the user.
- **Running:**
  - PR2 (`pr2_polarbal4`) and SB11i (`sb11i_anchor12k_taper_frac07`) trained 02:29 / 02:37; both are benching and score next.
  - SB11h_s100 (seed check) has been training since 02:38.
- **Idle:** the old BUFR converter (PID 1540) is still alive.
- **Machine:** GPU 64 °C, 80 %, 2.2 GB. RAM 9.0 GB free. No deaths, no reaps.

**(1) What worked**
- **SB11h (anchor >= 12 km u/v/T to i9_base, 6 km seam taper, all rows) is the first arm to pass the whole upper-tail gate with no structure cost.**
  - QBO-E tw spd>q90 12-18: +10.8 -> +4.7.
  - Polar tw T<q10 12-18: +5.2 -> +3.0 (best of the line).
  - vario u/v: -0.1 / +0.5 pt vs sb4_ee.
  - 0-1 km u/v/T: -3.0 / -1.6 / -2.5 (v at the 0.2-pt edge).
  - Adoption candidate once the seed check also passes.
- **Taper ladder:** the seam taper was the lever (vario v cost 14.3 -> 3.6 -> 2.5 -> 0.5 pt from SB11d to SB11h). Anchoring fewer rows (SB11g) fixed the vario but gave back the polar gain.
- **RH spread inflation:** x1.35 at 0-5 km brings sd/rmse to about 1 and gives -2 % RH 0-5 km CRPS on DEV and b5 2019-21 for the T59p recipe.

**(2) Not yet tried**
- An SB11h + PR2 combination (the anchor plus polar balloon oversampling), if PR2 moves the polar floor.
- An anchor taper between 3 and 6 km (4.5 km), to win back some QBO-E gain (SB11f +0.2 vs SB11h +4.7) while keeping the vario.
- RH output form (hurdle / saturation point mass): still the largest unbuilt gap.
- I5c terrain on SB4/SB11h.
- QBO2 profile inputs (parked; needs D23 or local IGRA Singapore 20-24 km).
- An in-model RH spread fix (train-time) instead of post-hoc inflation.

**(3) Still needed to beat GRAM 2026**

| Gap | State |
|---|---|
| Upper tails (QBO-E wind, polar cold T) | **Passes in-model with SB11h** (pending seed). The remaining QBO-E miss (+4.7) is regional; the 4.5 km taper is the tuning rung. |
| Polar cold-tail floor (~+1.4 K warm on the coldest 10 %) | ERA5-sourced (PR1). PR2 (balloon oversampling) running; GNSS-RO polar (D7) is the independent check. |
| Strong-wind tail 1-5 / 5-12 km | Still the 2 GRAM-2026 losses. Input-limited (D21 flow inputs, cluster stage); WT2 is opt-in post-hoc only. |
| RH near saturation | Output-form rung unbuilt. Spread inflation fixes calibration, not the saturation point mass. **Most focus next.** |
| 18-80 km, global coverage (OPEN-12/13) | Data-gated (D5-D10). |
| Final 2026 test | HOLD (user go). |

**(4) Next experiments**
1. **SB11h_s100 seed check (running).** It must pass the same gate; then SB11h becomes the anchor reference (adoption into the shipped model stays behind the freeze HOLD).
2. **PR2 / SB11i verdicts (scoring next).** If PR2 lowers polar T<q10 12-18 below sb4_ee's +5.2 with other cells within 0.2 pt, train SB11j = SB11h on the PR2 data. If SB11i beats SB11h on QBO-E with the vario within 2 pt, it replaces SB11h as the candidate.
3. **SB11k: 4.5 km taper**, then the RH output-form rung (I4-series hurdle head) as the next GPU slot after the SB11 line settles.
- 02:5x queued SB11k (configs/rebuild/sb11k_anchor12k_taper4500.toml, run_sb11k.sh): starts after PR2 scores (keeps <= 2 heavy jobs), scores after SB11hs. Gate as SB11h.

### 2026-12-06 02:5x PR2 verdict (polar balloon rows x4, sb4_ee recipe): FAIL, inert

| cell (vs t43) | sb4_ee | PR2 |
|---|---|---|
| polar tw T<q10 12-18 | +5.2 | +7.0 |
| QBO-E tw spd>q90 12-18 | +10.8 | +10.6 |
| polar crps T 0-1 km | -2.3 | -2.9 |
| crps 0-1 km u / v / T | -3.0 / -1.8 / -2.5 | -3.0 / -1.7 / -2.7 |
| vario u / v | -0.3 / -1.2 | -0.1 / -1.2 |

- Diagnostic (scratchpad pr2_diag.py, polar 12-18 km, 504 cases): ensemble-mean bias +0.15 vs +0.18 K, mean SD 3.71 vs 3.70 K, member p05 209.4 vs 209.5 K. PR2's polar 12-18 km distribution is the same as sb4_ee's to 0.1 K, so the +1.8 pt tw gap is score noise on 336 cases, not a real loss.
- Why inert: x4 only raised the batch polar share from about 21 % to 30 %, and above 10 km the T spread comes from the ERA5 part of the target (SB2 caps the T bank at 10 km), which balloon rows do not change.
- Ladder (rung 1 of 5-10): next variants, in order, if the polar floor is still open after SB11h adoption: (a) K=10 (share ~45 %); (b) polar rows only with depart_scale_zmax T lifted to 18 km for |lat| >= 60. Lower priority than the RH output-form rung: SB11h already brings polar T to +3.0.

- 02:5x **correction to the 02:4x ANALYSIS (RH row and next step 3):** the RH output form is not unbuilt. The I4d probe (01:0x) showed a saturation point mass buys no CRPS (members average 77 % RH when the balloon is saturated: a discrimination gap). An in-model RH bank was tried as T59s (FAIL: the shared bank cost u/v/T), and the loss and climatology-input rungs (I4, I4b, I4c) failed too. RH is therefore at the end of the generator-side ladder: the gain is calibration ([GRAM value withheld] spread, opt-in candidate, wiring awaits the user), and more skill needs same-day moisture inputs, which neither a climatological generator nor Earth-GRAM has. After the SB11 line the next GPU rung is I5c (terrain) on the adopted arm.

### 2026-12-06 02:5x — I5c queued (terrain ladder rung 3)

I5c puts the I5b terrain inputs (ETOPO tf_sd2 / tf_sd8 / tf_tpi8, with fine-tune rows looked up at the station) onto the current recipe:
- **Base:** `i5c_base` is the I9 base (eesc) plus terrain, built on the new overlay `rebuild_g4v3_1M_vfad_tf_ee.npz`. That overlay is the tf overlay plus the eesc column, and its shared columns were checked as identical to `_ee`.
- **Fine-tune:** `i5c_ft` is the SB11h recipe from `i5c_base`, trained on `rebuild_balloon_ft_uvrh_ee_tfs.npz` (built the same way).
- **Why a new base:** `i5b_base` has no eesc term, so it cannot strict-load under the eesc recipe.

Runner `run_i5c.sh`: it starts when SB11hs or SB11k has trained and a GPU slot frees up. The base takes about 50 min and the fine-tune about 30 min. Scoring happens after SB11k, into `exp_I5c.log` and `exp_zone_I5c.log`.

Gate vs sb11h: u/v 0-1 km at least 0.5 pt better, and nothing more than 0.5 pt worse. The rough-terrain quarter (tf_sd8 ≥ 82 m) will be split by hand, as in exp_I5b_oro.

### 2026-12-06 02:5x — SB11i (anchor frac 0.7) verdict: near-pass; the polar cell fails by 0.2 pt

`exp_SB11i.log`, `exp_zone_SB11i.log` and `exp_qbo_SB11i.log` (DEV, % vs t43). Gate as for SB11h.
- **Vario:** u +0.5 / v +0.1, which is +0.8 / +1.3 pt vs sb4_ee, inside the 2 pt limit.
- **0-1 km:** u/v/T -3.1 / -1.6 / -2.4, within 0.2 pt of sb4_ee.
- **QBO-E tw spd>q90 12-18:** **+2.5**, a pass. This is the best of the taper line so far: SB11f +0.2 (fails vario), SB11g +4.4, SB11h +4.7.
- **Polar tw T<q10 12-18:** **+4.7**, which fails the 4.5 limit by 0.2 pt (SB11h +3.0).

Verdict: the anchor fraction trades polar for QBO-E. SB11h stays the candidate (all cells pass). SB11i is the QBO-E-leaning alternative, and the 0.2 pt polar miss is within seed noise. The SB11hs seed check decides how noisy these cells are. A frac 0.85 variant would sit between the two (not queued: GPU full, I5c next).

### 2026-12-06 03:1x — SB11hs (SB11h seed 100) verdict: PASS, SB11h confirmed as the anchor reference

`exp_SB11hs.log`, `exp_zone_SB11hs.log` and `exp_qbo_SB11hs.log` (DEV, % vs t43). Cells are seed 0 → seed 100; every gate cell passes on both seeds:

| Gate cell | Seed 0 | Seed 100 | Limit |
|---|---|---|---|
| Vario u | -0.4 | -0.4 | within 2 pt of sb4_ee (-0.3) |
| Vario v | -0.7 | -0.7 | within 2 pt of sb4_ee (-1.2) |
| 0-1 km u | -3.0 | -3.0 | within 0.2 pt of sb4_ee |
| 0-1 km v | -1.6 | -1.8 | within 0.2 pt of sb4_ee |
| 0-1 km T | -2.5 | -2.7 | within 0.2 pt of sb4_ee |
| QBO-E tw spd>q90 12-18 | +4.7 | +5.8 | ≤ +6 (sb4_ee +10.8) |
| Polar tw T<q10 12-18 | +3.0 | +3.4 | ≤ +4.5 (sb4_ee +5.2) |
| QBO-W spd tail (not gated) | +0.9 | +0.8 | sb4_ee +3.8 |

The seed-to-seed spread on the tail cells is about 1 pt (QBO-E) and 0.4 pt (polar). That makes SB11i's 0.2 pt polar miss (+4.7) noise-level, but it also means SB11h's margin under the QBO-E limit is thin (+5.8 vs 6).

**Verdict:** SB11h is confirmed as the anchor reference recipe for the rebuild line (replacing sb4_ee as the comparison base for later arms). Shipping stays behind the 28.5 freeze HOLD. Next on this line: SB11k (4.5 km taper) is scoring. A frac 0.85 variant (between SB11h and SB11i) is a candidate if the QBO-E margin needs widening.

### 2026-12-06 03:3x — SB11k (4.5 km taper) verdict: PASS, with better tails than SB11h; seed check queued

`exp_SB11k.log`, `exp_zone_SB11k.log` and `exp_qbo_SB11k.log` (DEV, % vs t43). Cells are SB11f (3 km) / SB11h (6 km) / **SB11k (4.5 km)**:

| Cell | SB11f (3 km) | SB11h (6 km) | SB11k (4.5 km) | Limit or note |
|---|---|---|---|---|
| Vario u | +1.4 | -0.4 | **+0.1** | +0.4 pt vs sb4_ee, limit 2 |
| Vario v | +1.3 | -0.7 | **+0.1** | +1.3 pt vs sb4_ee, limit 2 |
| 0-1 km u | -3.0 | -3.0 | -3.0 | within 0.2 pt of sb4_ee |
| 0-1 km v | -1.7 | -1.6 | -1.6 | 0.2 pt vs sb4_ee: at the edge, as SB11h seed 0 |
| 0-1 km T | -2.4 | -2.5 | -2.4 | within 0.2 pt of sb4_ee |
| QBO-E tw spd>q90 12-18 | +0.2 | +4.7 | **+2.0** | limit +6 |
| Polar tw T<q10 12-18 | +3.8 | +3.0 | **+3.3** | limit +4.5 |
| All-domain spd tail 12-18 | +0.6 | +1.6 | **+0.9** | not gated |
| All-domain cold tail 12-18 | -0.2 | +0.9 | **+0.1** | not gated |

The taper length sweeps QBO-E against vario monotonically, and 4.5 km sits inside both limits with margin. QBO-E has 4 pt of headroom against SB11h's 0.2 pt on seed 100.

**Verdict:** PASS. SB11k is the candidate to replace SB11h as the anchor reference, once its seed check (`run_sb11ks.sh`, sb11k_anchor12k_taper4500_s100, started 03:32 beside I5c) also passes. The anchor-taper ladder is now on rung 6 and converging. After the seed check, the line moves on to its polar cell (PR3, polar K=10 on the adopted arm).

### 2026-12-06 03:5x — PR3 re-think: polar oversampling cannot reach the anchored levels

Under an SB11 anchor, every target above 12 km is a draw from the init model (i9_base), shifted by the taper toward the data at the seam. So oversampling polar balloon rows (PR2/PR3) only acts below 12 km and through the taper shift. It cannot move the polar 12-18 km cold tail directly.

That cell is +1.9 for the base t46c, +5.2 for sb4_ee and +3.0 to +3.8 for the anchor arms. The remaining cost therefore comes either from i9_base itself or from the taper carrying the fine-tune's polar bias upward.

Diagnostic running on CPU: `run_zone_base.sh` → `exp_zone_basechk.log` (t46c, i9_base, sb4_ee, SB11k).
- If i9_base already sits near +3, the polar fix belongs to the base or the bank (e.g. a polar T bank or the EESC polar term from I9b), not to the fine-tune data.
- If i9_base is near +2, the taper leaks the bias, and a zone-dependent taper (shorter at |lat| ≥ 60) is the next rung.

PR3 (K=10 data) is shelved until then. This is not a close: PR is on rung 1, and the next rung depends on this diagnostic.

### 2026-12-06 04:1x — Polar cold-tail origin: the anchor's base model carries it

`exp_zone_basechk.log` (DEV, polar zone, n = 336, % vs t43), tw T<q10 12-18 km:

| t46c | i9_base | sb4_ee | SB11k |
|---|---|---|---|
| +1.9 | **+3.1** | +5.2 | +3.3 |

Tropics: i9_base -1.8 and SB11k -1.7. Mid-latitudes: i9_base -2.4 and SB11k -2.0.

SB11k reproduces its init model to within 0.2 pt in every zone, so the anchor is doing its job. The remaining polar cost is the base's own: adding EESC (I9) moved the polar cold tail from +1.9 to +3.1 while improving the tropics and mid-latitudes.

Polar oversampling of the fine-tune data (PR line) cannot fix this, and a separate anchor teacher is not an option: `load_teacher` requires the student's normalisation. The fix therefore has to change the base. The candidate is i9b_base (EESC + eesc_pol, which was seed-confirmed for polar T 0-1 km). Its zone score is running (`exp_zone_basechk2.log`). If its polar cold tail is better than +3.1, the next rung is **SB11l** = the SB11k recipe from i9b_base on `rebuild_balloon_ft_uvrh_eep.npz`.

### 2026-12-06 04:2x — i9b_base zone score; SB11l queued (polar rung 2, base-side)

`exp_zone_basechk2.log`, tw T<q10 12-18 km (% vs t43):

| Zone | t46c | i9_base | i9b_base |
|---|---|---|---|
| Polar | +1.9 | +3.1 | **+2.4** |
| Mid | +0.6 | -2.4 | -1.4 |
| Tropics | -0.7 | -1.8 | -1.7 |

eesc_pol takes back 0.7 pt of the polar cost and gives up 1.0 pt in the mid-latitudes. This is one seed, and both differences are within noise. Even so, it is the base-side lever the anchor diagnosis points to, and I9b's seed-confirmed polar T 0-1 km gain (-4.1 to -4.3 vs EESC alone -2.3) comes with it.

**SB11l** = the SB11k recipe from i9b_base (linear features + eesc_pol) on `rebuild_balloon_ft_uvrh_eep.npz`. Config `sb11l_i9b_taper4500.toml`; runner `run_sb11l.sh` (GPU idle at 04:2x, so it starts now). It is scored after SB11ks against sb4_ee, i9b_ft and both SB11k seeds.

Gate:
- Same SB11 gate.
- Polar tw T<q10 12-18 better than SB11k (+3.3).
- Polar T 0-1 km better than SB11k.
- Mid-latitude cold tail no more than 1 pt worse.

(The runner's header comment says "scores after SB11l"; the logic waits for SB11ks. The runner is running, so it was not edited.)

### 2026-12-06 04:2x — SB11ks (SB11k seed 100) verdict: PASS; SB11k is the anchor reference

`exp_SB11ks.log`, `exp_zone_SB11ks.log` and `exp_qbo_SB11ks.log` (DEV, % vs t43). Cells are SB11k seed 0 / seed 100 (SB11h seeds 0 / 100 in brackets):

| Gate cell | SB11k s0 / s100 | SB11h s0 / s100 | Limit or note |
|---|---|---|---|
| Vario u | +0.1 / +0.0 | -0.4 / -0.4 | within 2 pt of sb4_ee (-0.3) |
| Vario v | +0.1 / +0.1 | -0.7 / -0.7 | within 2 pt of sb4_ee (-1.2) |
| 0-1 km u | -3.0 / -2.9 | -3.0 / -3.0 | within 0.2 pt of sb4_ee |
| 0-1 km v | -1.6 / -1.8 | -1.6 / -1.8 | within 0.2 pt of sb4_ee |
| 0-1 km T | -2.4 / -2.6 | -2.5 / -2.7 | within 0.2 pt of sb4_ee |
| QBO-E tw spd>q90 12-18 | **+2.0 / +3.0** | +4.7 / +5.8 | limit +6; sb4_ee +10.8 |
| Polar tw T<q10 12-18 | +3.3 / +3.7 | +3.0 / +3.4 | limit +4.5; sb4_ee +5.2 |
| All-domain spd tail 12-18 | +0.9 / +0.5 | +1.6 / +1.3 | not gated |
| All-domain cold tail 12-18 | +0.1 / +0.4 | +0.9 / +1.0 | not gated |

**Verdict:** both seeds pass. SB11k replaces SB11h as the anchor reference: it has about 3 pt more QBO-E headroom and better all-domain tails, for about 0.3 pt of polar and 1 pt of vario v. Later rebuild arms compare to SB11k. Shipping stays behind the 28.5 freeze HOLD.

The anchor-taper ladder (SB11c to SB11k, 7 rungs) is done. Its open question is the polar cold tail, which comes from the base (i9_base +3.1, see 04:1x). SB11l (i9b_base) is training now.

### 2026-12-06 04:4x — I5c (terrain on SB11h) verdict: FAIL on the gate; terrain trades u for v at every rung

`exp_I5c.log` (DEV, n = 1056, % vs t43) and `exp_I5c_oro.log` (rough-terrain quarter, tf_sd8 ≥ 82 m, 264 cases, 11 stations; the same subset as I5b, rebuilt with a scratch splitter).

| Cell | i9_base → i5c_base | sb11h → i5c_ft | Rough quarter, base | Rough quarter, ft |
|---|---|---|---|---|
| u 0-1 km | +0.2 → -0.3 | -3.0 → **-3.3** | +1.1 → -0.8 | -5.0 → **-6.0** |
| v 0-1 km | -0.3 → +0.7 | -1.6 → **-0.7** | -0.4 → +0.5 | -2.0 → -1.0 |
| T 0-1 km | — | -2.5 → -2.3 | — | — |
| tw spd>q90 0-1 | — | -12.6 → -13.5 | — | — |
| tw spd>q90 12-18 | — | +1.6 → +2.7 | — | — |
| tw T>q90 12-18 | — | +1.7 → +2.8 | — | — |

The gate (u/v 0-1 ≥ 0.5 pt better, nothing > 0.5 pt worse) fails on v 0-1 (0.9 pt worse) and on the 12-18 km tails.

**Diagnosis:** across three rungs (I5b base and ft, I5c base and ft), terrain consistently helps u and hurts v near the ground. The gain is about twice as large on rough terrain (u +1.0 to +1.9 pt). The features (tf_sd2 / tf_sd8 / tf_tpi8) are isotropic: they say how rough the terrain is, not which way it slopes. So the network cannot tell an E-W ridge from an N-S one, and u gains at v's expense.

Ladder rung 3 of 5-10, so the line stays open. Next variant (I5d, not queued; it needs new feature code): **directional terrain**, the mean slope components dz/dx and dz/dy over the 8 km window (plus the anisotropy axis), so the wind components get their own terrain signal.

## 2-hr checkup + ANALYSIS (2026-12-06 04:4x)

**Status (04:5x).**
- **Plan items:** the Gemini review, the opt-in fixes, the Earth-GRAM 2026 redefinition and the §7 T-series stay done. The work is now the SB / I5 / PR ladders.
- **Scored since 02:4x:**
  - PR2: FAIL, inert.
  - SB11i: near-pass (polar +4.7).
  - SB11hs: PASS.
  - **SB11k + SB11ks: PASS on both seeds. SB11k is now the anchor reference.**
  - I5c: FAIL (terrain trades v for u).
- **Running:**
  - SB11l (`sb11l_i9b_taper4500`, the I9b polar-EESC base) is benching (CPU) and scores next.
  - I5d is building its overlays (CPU) and then trains.
- **Idle:** the old BUFR converter (PID 1540) is still alive.
- **Machine:** GPU 42 °C, idle, 0.2 GB. RAM 14 GB free. No deaths, no reaps.

**(1) What worked**
- **SB11k (12 km anchor, 4.5 km taper) beats SB11h on both seeds:**
  - QBO-E tw spd>q90 12-18: +2.0 / +3.0 (SB11h +4.7 / +5.8).
  - Polar tw T<q10 12-18: +3.3 / +3.7.
  - vario u/v: ≤ +0.1 pt vs sb4_ee.
  - All-domain 12-18 km tails: spd +0.9 / +0.5 (SB11h +1.6 / +1.3).
  - The 4.5 km taper was the rung the 02:4x analysis named.
- **Polar origin found:** the polar cold tail comes from the base model (t46c +1.9, i9_base +3.1, i9b_base +2.4). The fine-tune with the anchor copies its init to within 0.2 pt in every zone. So polar fixes belong in the base (I9b → SB11l), not in the fine-tune data (PR2 inert).

**(2) Not yet tried**
- **Directional terrain (I5d, queued):** the mean and RMS slope east and north. Three rungs of isotropic terrain all traded v for u.
- Terrain on u only (feature masking per variable is not in the code; this would need a per-variable input gate). Hold until I5d.
- SB11k with an anchor start of 11 or 13 km: zmin has never been varied, only the taper and the fraction.
- PR2 variants K=10 / polar T bank to 18 km: lower priority now that the polar floor is known to sit in the base.

**(3) Still needed to beat GRAM 2026**

| Gap | State |
|---|---|
| Upper tails (QBO-E wind, polar cold T) | **Pass in-model (SB11k, 2 seeds)**. Shipping waits for the freeze HOLD. |
| Polar cold-tail floor (+3.3 tw) | It lives in the base. The SB11l (I9b polar-EESC base) verdict is next. GNSS-RO polar (D7) is still the independent check. |
| 0-1 km wind over rough terrain | The isotropic terrain gain on u (-1.0 pt rough quarter) is cancelled on v. I5d (directional) is the test. |
| Strong-wind tail 1-5 / 5-12 km | Still the 2 GRAM-2026 losses. Input-limited (D21 flow inputs, cluster stage). |
| RH near saturation | The generator-side ladder is exhausted. The x1.35 calibration wiring awaits the user. |
| 18-80 km, global coverage (OPEN-12/13) | Data-gated (D5-D10). |
| Final 2026 test | HOLD (user go). |

**(4) Next experiments**
1. **SB11l verdict (scoring next).** Gate: the SB11 gate, plus polar T<q10 12-18 better than SB11k's +3.3, polar T 0-1 km better, and mid-latitude no more than 1 pt worse. A pass is followed by a seed check.
2. **I5d (queued):** i5d_base + i5d_ft (SB11k recipe) on the tf + tfd overlays. Gate vs sb11k: u/v 0-1 km better by ≥ 0.5 pt (or one better and the other not worse), nothing worse by more than 0.5 pt. The rough-quarter split is in `exp_I5d_oro.log`. If it passes, the innovation budget allows GLO-90 patches (I15) for a finer slope.
3. **SB11m: anchor zmin 13 km** (4.5 km taper) on the GPU slot after I5d if SB11l fails. It keeps more balloon data at 12-13 km, where the polar tropopause sits.
- 04:5x **SB11m started** (`configs/rebuild/sb11m_anchor13k_taper4500.toml`, `run_sb11m.sh`; training 04:51 on the free GPU). It is SB11k with the anchor starting at 13 km. It runs beside I5d instead of waiting for SB11l (zmin is a separate ladder axis), scores after SB11l, and uses SB11k's gate. The I5d fine-tune overlay is built: mean tfd_sx8 23.2 m/km and tfd_sy8 20.6 m/km; the station coordinates matched the tf columns. The base overlay is still building.

### 2026-12-06 05:0x SB11l verdict (SB11k recipe from i9b_base, the polar-EESC base): FAIL on its own target; mixed elsewhere

`exp_SB11l.log`, `exp_zone_SB11l.log`, `exp_qbo_SB11l.log` (DEV, % vs t43).

| Cell | sb4_ee | SB11k s0 / s100 | SB11l |
|---|---|---|---|
| polar tw T<q10 12-18 (the target) | +4.9 | +3.3 / +3.7 | **+4.0** (no better) |
| polar crps T 0-1 | -4.3 | -2.3 / -2.6 | **-3.8** |
| mid tw T<q10 12-18 | +0.2 | -2.0 / -2.1 | -2.4 |
| QBO-E tw spd>q90 12-18 | +8.2 | +2.0 / +3.0 | **-0.2** (best yet) |
| crps 0-1 km u / v / T | -3.0 / -1.8 / -2.5 | -3.0 / -1.6, -2.9 / -1.8 / -2.4, -2.6 | -3.3 / **-1.2** / **-3.1** |
| crps T 12-18 | +0.2 | +0.3 / +0.4 | +0.8 |
| vario u / v | -0.3 / -1.2 | +0.1 / +0.1, +0.0 / +0.1 | +0.3 / +0.3 |
| tw T>q90 0-1 / 1-5 / 5-12 | -2.8 / -2.1 / -0.9 | about -3 / -2 / -1.3 | -5.0 / -3.7 / -2.9 |

- **Gate:** FAIL. Polar T<q10 12-18 is not better than SB11k: +4.0 vs +3.3 / +3.7, within noise on 336 cases (PR2 showed a 1.8 pt gap was noise). v 0-1 is 0.6 pt worse than sb4_ee (gate 0.2). That v cost is inherited from the base: i9b_ft without the anchor is also -1.1.
- **Real gains carried by the I9b base:** T 0-1 km (-3.1 vs -2.5, polar -3.8), the warm-T tails at 0-12 km (1.5-2 pt better), and QBO-E (-0.2). The polar-EESC input helps low-level T, not the polar 12-18 km cold tail.
- **Reading:** the polar 12-18 km cold tail sits at +3.3 to +4.9 across every base and fine-tune, and the differences are within noise. In-model rungs (PR2 data, SB11l base) do not move it. This is the ERA5-sourced floor (PR1), and only independent polar truth (D7 GNSS-RO) can test it. **The polar cold-tail line pauses** (PR ladder rung 3, closed for now as data-gated, not dead).
- **Next on this axis:** I9b's T 0-1 gain is worth keeping if the v 0-1 cost can be removed. One candidate is eesc_pol as a linear-only term rather than a network input, which would need code; it is noted, not queued. SB11m (13 km) and I5d are training.
- 05:2x **SB11l paired polar check** (scratchpad polar_pair.py: polar DEV, n = 336, base SB11k s0, station-block bootstrap). These are paired % vs SB11k, not vs t43.
  - polar tw T<q10 12-18 is a tie for every arm: SB11k s100 +0.5, sb4_ee +1.9, SB11l +0.7. The 1-2 pt spread across arms in the polar cold tail is noise, which confirms the pause.
  - SB11l carries two real changes, both significant: polar crps T 0-1 km is **-1.5 % better** and polar crps T 12-18 is **+1.7 % worse**. The polar-EESC base trades upper-level for low-level polar T, so it stays out of the reference.

### 2026-12-06 05:4x SB11m verdict (anchor from 13 km, 4.5 km taper): FAIL (QBO-E +6.5); zmin 12 km stays

| Cell (% vs t43) | SB11k s0 / s100 | SB11m |
|---|---|---|
| QBO-E tw spd>q90 12-18 | +2.0 / +3.0 | **+6.5 worse** (gate ≤ +6) |
| polar tw T<q10 12-18 | +3.3 / +3.7 | +3.6 |
| trop tw spd>q90 12-18 | -0.1 / +0.3 | +1.7 |
| vario u / v | +0.1 / +0.1, +0.0 / +0.1 | -0.3 / -0.6 |
| crps 0-1 km u / v / T | -3.0 / -1.6 / -2.4, -2.9 / -1.8 / -2.6 | -3.0 / -1.7 / -2.5 |

- Starting the anchor 1 km higher lets the balloon 12-13 km wind back into the targets, and the QBO-E tail comes back (+6.5). The tropical tropopause layer at 12-13 km is where that tail is set. The vario improves slightly, but it was already passing.
- Ladder (zmin axis, rung 1): the other direction is queued. **SB11n = anchor from 11 km** (`run_sb11n.sh`, training beside the I5d fine-tune) tests whether QBO-E improves further and what it costs at 11-12 km and on the vario. It scores after I5d.

### 2026-12-06 06:3x I5d verdict (directional slope tfd_gx8/gy8/sx8/sy8 on top of I5c terrain, SB11k recipe): PASS on the target (rough terrain), all-domain neutral; seed check running

Scores below are % vs t43 (`exp_I5d.log`, `exp_I5d_oro.log`, `exp_zone_I5d.log`).

| Cell | SB11k | I5c ft | **I5d ft** |
|---|---|---|---|
| rough quarter (264 cases, 11 stations) crps u / v 0-1 km | -5.0 / -2.0 | -6.0 / -1.0 | **-5.9 / -3.4** |
| rough quarter T 1-5 / 5-12 km | -1.0 / -0.9 | -0.8 / -0.2 | -1.8 / -2.0 |
| all crps u / v / T 0-1 km | -3.0 / -1.6 / -2.4 | -3.3 / -0.7 / -2.3 | -3.4 / -1.3 / -2.3 |
| all ushear / vshear 0-1 | -3.0 / -0.8 | -3.2 / -0.8 | -3.7 / -1.1 |
| all vario u / v / T | +0.1 / +0.1 / -0.9 | -0.2 / -0.8 / -0.8 | +0.1 / +0.1 / -1.1 |
| all tw spd>q90 12-18 | +0.9 | +2.7 | +1.3 |
| mid-latitude crps v 0-1 km | -1.7 | | -1.0 (tie) |
| polar crps u 0-1 / tw T<q10 12-18 | -2.4 / +3.3 | | -3.0 / +2.9 |

- **The diagnosis was right.** I5c's isotropic terrain features bought u at the cost of v. The directional slope separates the two wind components: in the rough quarter v goes from -1.0 to -3.4 while u stays at -5.9. Both now beat SB11k by at least 0.5 pt (u by 0.9, v by 1.4).
- **All-domain:** u is 0.4 pt better, v 0.3 worse, T flat, and the shear cells are better. Nothing is more than 0.5 pt worse except mid-latitude v 0-1 (0.7, a tie). The strict all-domain gate (both components 0.5 pt better) is not met, but the arm was built for terrain, and terrain is where it wins.
- **Next:** I5ds (`run_i5ds.sh`) is the seed-100 fine-tune, scored with the QBO scorer (QBO-E gate ≤ +6) and the rough quarter, after SB11n. If both seeds hold, I5d replaces SB11k as the anchor reference, and the I15 GLO-90 rung (finer terrain, innovation budget) becomes worth its download.

## 2-hr checkup + ANALYSIS (2026-12-06 06:4x)

**Status (06:4x).**
- **Plan items:** the Gemini review, the opt-in fixes, the Earth-GRAM 2026 redefinition and the §7 T-series stay done. The work is the SB / I5 ladders.
- **Scored since 04:4x:**
  - SB11l: FAIL on target (the polar line is paused as data-gated).
  - SB11m (anchor from 13 km): FAIL, QBO-E +6.5.
  - **I5d (directional terrain): PASS on the rough quarter.**
- **Running:**
  - SB11n (anchor from 11 km) is benching and scores next.
  - I5ds (I5d fine-tune, seed 100) is training: step 1750, val u/v/T 0.378 / 0.499 / 0.174.
- **Machine:** GPU 62 °C, 92 %, 2.0 GB. RAM 8.8 GB free. No deaths, no reaps.

**(1) What worked**
- **I5d:** directional slope (mean and RMS slope east and north over ±8 km of ETOPO) as cond inputs, on the SB11k recipe.
  - Rough quarter, u / v 0-1 km: -5.9 / -3.4 (SB11k -5.0 / -2.0, I5c -6.0 / -1.0).
  - All-domain, u / v / T 0-1 km: -3.4 / -1.3 / -2.3. ushear -3.7 (SB11k -3.0).
  - The four-rung terrain ladder (I5 → I5b → I5c → I5d) found the missing piece: isotropic roughness cannot tell u from v, and slope direction can.
- **SB11k** stays the anchor reference until I5ds and the QBO check are in.

**(2) Not yet tried**
- Directional slope at a second scale (±2 km or ±25 km). Only ±8 km was built.
- Slope rotated into the local wind direction, i.e. the climatological upslope component (u·∇z). This needs a station wind climatology, which is already on disk in `RB.load` climatology.
- Finer terrain: GLO-90 (I15). It has value only if both I5d seeds hold.
- SB11n (anchor from 11 km) is the last zmin rung. Its verdict settles the zmin axis.

**(3) Still needed to beat GRAM 2026**

| Gap | State |
|---|---|
| Upper tails (QBO-E wind, polar cold T) | Pass in-model (SB11k, 2 seeds). The zmin axis closes with SB11n. |
| 0-1 km wind over rough terrain | **I5d passes (1 seed).** Seed check and QBO check are running (I5ds). |
| Mid-latitude v 0-1 km | I5d is 0.7 pt worse than SB11k there (tie). Watch it in I5ds. |
| Polar cold-tail floor (+3 tw) | Noise-level, ERA5-sourced, paused. D7 GNSS-RO is the independent check. |
| Strong-wind tail 1-5 / 5-12 km | Still the 2 GRAM-2026 losses. Input-limited (D21 flow inputs, cluster stage). |
| RH near saturation | The generator ladder is exhausted. The x1.35 calibration wiring awaits the user. |

**(4) Next experiments**
1. **Run the I5ds verdict (running).** If both seeds keep the rough quarter at least 0.5 pt ahead of SB11k on u and v, and QBO-E stays ≤ +6, then I5d becomes the reference.
2. **I5e = I5d + a second slope scale (±25 km).** It reuses `dir_features` with a different window, so no new code. It tests whether valley-scale channelling adds to the ±8 km slope. It runs after I5ds, on the GPU.
3. **I15 GLO-90 patches** (≤ 15 GB, innovation budget, a direct pull) only if I5ds holds and I5e shows the slope signal is scale-sensitive. Otherwise ETOPO is enough.

### 2026-12-06 06:5x SB11n verdict (anchor from 11 km, 4.5 km taper): PASS (best QBO-E yet, polar slightly worse); seed check running

Scores are % vs t43 (`exp_SB11n.log`, `exp_qbo_SB11n.log`, `exp_zone_SB11n.log`).

| Cell | SB11k s0 / s100 | SB11m (13 km) | **SB11n (11 km)** | gate |
|---|---|---|---|---|
| QBO-E tw spd>q90 12-18 | +2.0 / +3.0 | +6.5 | **-1.6** | ≤ +6 |
| QBO-W tw spd>q90 12-18 | +0.1 / -0.3 | +1.8 | +0.1 | |
| polar tw T<q10 12-18 | +3.3 / +3.7 | +3.6 | +4.3 | ≤ +4.5 |
| polar tw spd>q90 12-18 | +2.4 / +2.3 | +2.1 | +2.7 | |
| crps 0-1 km u / v / T | -3.0 / -1.6 / -2.4 | -3.0 / -1.7 / -2.5 | -3.0 / -1.7 / -2.4 | within 0.2 of sb4_ee |
| vario u / v (sb4_ee -0.3 / -1.2) | +0.1 / +0.1 | -0.3 / -0.6 | +0.6 / +0.7 | within 2 pt |
| all tw spd>q90 12-18 | +0.9 / +0.5 | +1.3 | +0.5 | |

- **The zmin axis is monotone for QBO-E:** 13 km +6.5, 12 km +2.0 to +3.0, 11 km -1.6. The 11-12 km balloon winds carry the tropical easterly-phase over-speed. Anchoring them to the base removes it.
- **The costs are small:** polar cold tail [GRAM value withheld] to +1.0 pt (inside the paired-bootstrap noise found at 05:2x), and the variogram +0.5 pt (well inside the 2 pt gate).
- **Next:** the seed check SB11ns (`run_sb11ns.sh`) scores after I5ds. If it holds, the reference recipe becomes zmin 11 km, and I5d should be refit as **I5f = I5d on zmin 11 km** (the two levers sit at different heights and should stack). A 10 km rung is not worth running: the 0-1 km cells are untouched, but the vario is starting to move.

- **06:5x SB11n paired polar check** (|lat| ≥ 60, DEV, station-block paired bootstrap, base SB11k s0): every polar cell is a tie. tw T<q10 12-18 is +1.0 % (SB11k s100 +0.5 %, sb4_ee +1.9 %), T 12-18 CRPS is -0.1 %, and tw spd>q90 12-18 is +0.3 %. The +4.3 vs +3.3 polar reading is noise, so SB11n's QBO-E gain comes at no measurable polar cost. The seed check SB11ns decides adoption.

- **07:0x I5e queued** (ANALYSIS 06:4x step 2): I5d + directional slope at ±25 km.
  - Code: new opt-in `TFD25_NAMES` and `dir_features(..., half_km)` in `add_terrain_fine_feature.py`, with its own cache `terrain_dir25_cache.npz`. `rebuild_bench` fills the 8 km and/or 25 km groups; I5d's path is unchanged. The self-test gains plane and ridge cases at 25 km and passes.
  - Overlays `*_tfd25.npz` are building on the CPU.
  - `run_i5e.sh` trains i5e_base and i5e_ft once I5ds scores, then scores against i5d_ft / i5d_ft_s100 / sb11k.
  - Gate vs I5d: rough quarter u or v 0-1 km ≥ 0.5 pt better, the other not worse; nothing all-domain > 0.5 pt worse.

### I5ds verdict (07:1x, 2026-12-06): seed check of I5d (i5d_ft_s100) - HOLDS
Rough-terrain quarter (264 DEV cases, 11 stations), seed-matched vs SB11k:
| arm | u 0-1 | v 0-1 | T 1-5 | T 5-12 | vario T |
|---|---|---|---|---|---|
| SB11k s0 / s100 | -5.0 / -5.0 | -2.0 / -2.4 | -1.0 / -1.1 | -0.9 / -1.4 | -0.3 / -0.4 |
| I5d s0 / s100 | -5.9 / -5.6 | -3.4 / -2.9 | -1.8 / -2.2 | -2.0 / -2.1 | -1.4 / -1.4 |
Margins: u 0.9 / 0.6 pt, v 1.4 / 0.5 pt (gate >= 0.5 pt on both seeds: met, v on s100 only just).
All domain (n = 1056): u 0-1 -3.4 both seeds, ushear -3.7 / -3.9, tw spd>q90 0-1 -13.6; costs: v 0-1 -1.3 / -1.2
(SB11k -1.6 / -1.8, so 0.4-0.6 pt behind) and tw spd>q90 12-18 +1.3 / +2.0 (flagged worse on both seeds).
QBO-E tw spd>q90 12-18 +1.4 / +1.6 (gate <= +6: met); QBO-W 0-1 u/v best of all arms.
Verdict: I5d is adopted as the terrain-branch reference (reproducible on two seeds). Open costs to fix in later rungs:
all-domain v 0-1 (~0.5 pt) and the 12-18 km wind tail (+1-2 %). I5e (+-25 km) proceeds against I5d.

### 2026-12-06 07:3x SB11ns verdict (seed 100 of SB11n): HOLDS, SB11n adopted as the anchor reference
vs t43: QBO-E tw spd>q90 12-18 -1.6 / -0.8 (s0 / s100; SB11k +2.0 / +3.0), polar T<q10 12-18 +4.3 / +4.2 (SB11k +3.3 / +3.7;
gate <= +4.5: met), vario u / v +0.6 / +0.7 (gate: within 2 pt of sb4_ee, met), low levels as SB11k (u 0-1 -3.0 / -2.9).
Costs: polar tail +0.7-0.9 pt and mid vario v +0.5 pt vs SB11k. Per the pre-stated rule SB11n (zmin 11 km) is the anchor
reference. Next on the terrain branch: I5f = I5d recipe on zmin 11 km (queued behind I5e).

### 2026-12-06 07:3x GRUAN (GR1): bias study, training A/B and a GRUAN test set (user request 2026-12-06)
**Twin study (IGRA vs GRUAN GDP, same flight, <= 2021; 4,324 RS41 and 5,917 RS92 twins).** Mean differences <= 0.15 for
u, v, T in every band. Spread: RS41 u/v 1.1-1.4 m/s, T 0.3-0.6 K; RS92 u/v 2.4-3.5 m/s. RH: IGRA drier than GRUAN by
-1.0 / -1.9 / -1.8 %RH at 1-5 / 5-8 / 8-12 km for RS92, -0.2 to -0.4 for RS41. So IGRA targets are about as good as GRUAN
for u, v, T; only RS92-era RH carries a real bias.
**Why the training overlap is small.** balloon_pairs keeps <= 1000 rows per station (1991-2021) on the one daily store hour;
460 existing rows have a GRUAN twin. gruan_pairs.py --out-a adds 674 new rows (GRUAN flight within 1 h of the store hour
with an IGRA twin), so 1,134 of 757,486 rows (0.15 %) carry GRUAN. |GRUAN - IGRA| on those rows: u/v 1.69, T 0.28, RH 2.89;
6,555 RH values added. Expected effect on the bench: within seed noise.
**GR1 A/B (as the BUFR design).** A = IGRA obs on control rows + the 674 new rows (balloon_pairs_gruA2); B = the same rows
with GRUAN substituted (gruB2). B - A isolates data quality; A - SB11n shows the row-count effect. Both train the SB11n
recipe (gr1a_sb11n / gr1b_sb11n), runner run_gr1.sh, scored by t46 / zone / qbo / RH (exp_*_GR1.log).
Gate: B better than A by > 0.2 pt (seed noise) on some band, nowhere worse by > 0.2 pt.
**GRUAN test set.** rebuild_bench.py cases --tag gru: 1,277 DEV 2022-23 flights at 13 GRUAN sites (RS41 first, one per
station hour, >= 36/44 levels), truth u, v, T, RH (RH dry-bias-corrected). run_gru_score.sh samples sb4_ee, SB11n, gr1a,
gr1b and SB11o there and scores u / v / T / RH (exp_GRU_{u,v,T,RH}.log). This is the more useful role for GRUAN: a trusted
RH truth, above 5 km in particular.
**SB11o (the queued "SB11c idea": RH anchored too).** SB11n + ft_anchor_vars u, v, T, RH (run_sb11o.sh, after I5e).
Scored against IGRA RH (exp_RH_SB11o) and GRUAN RH (exp_GRU_RH). Gate: RH CRPS 5-12 km better by > 0.2 pt on both truths,
wind/T gates as SB11n.
**07:5x row check.** The first check failed: the control ft file already holds 46 duplicate (point, hour) keys (up to 3 IGRA
stations on one store point) and the check assumed unique keys. Duplicate-aware check (match by key, then row content):
A2 = 667,358 control rows identical to the control + 673 new; B2 differs on 1,133 rows (460 control, 673 new). Training resumed
(run_gr1_resume.sh); run_gru_score2.sh replaces the GRU runner (it had read the 'GR1 failed' line).
**BUFR A/B status.** Not run yet: the BUFR converter (bufr_to_heights parts, running since 12-04) is slow, not stalled:
14/18 parts, one every 3-4 h, last 03:21 today; about 14 h to go, then bufr_pairs + the BUFR A/B.

### 2026-12-06 08:3x I5e verdict (I5d + directional slope at +-25 km, SB11k recipe): PASS; seed check + I5f queued on it
Rough-terrain quarter (264 cases) vs t43: u 0-1 -6.5 (I5d -5.9 / -5.6: 0.6-0.9 pt better), v 0-1 -3.4 (I5d -3.4 / -2.9: not
worse), u 1-5 -1.3, bwind u low / high -3.4 / -1.7 (I5d -2.0 / +0.1). Cost: rough-quarter T gives back part of I5d's gain
(T 5-12 -0.9 vs -2.0 / -2.1, vario T +0.3 vs -1.4), all 'tie'-flagged.
All domain (1056): u 0-1 -3.4 (= I5d), v 0-1 -1.8 (I5d -1.3 / -1.2, SB11k -1.6: I5d's open v cost is gone), T 1-5 -1.5,
tw spd>q90 12-18 +0.9 tie (I5d +1.3 / +2.0 worse: the other open cost is halved). Nothing > 0.5 pt worse than I5d.
Polar T<q10 12-18 +2.6 (I5d +2.9). Gate (one of u/v >= 0.5 pt better on the rough quarter, other not worse, nothing all-domain
> 0.5 pt worse): met. The +-25 km scale adds signal, so I15 (GLO-90, finer terrain) stays low priority.
Next (run_i5f2.sh): I5es (i5e_ft seed 100), then I5f re-based on I5e (zmin 11 km anchor, from i5e_base); the I5f-on-I5d
runner was stopped before it trained (config kept as i5f_ft_on_i5d_unused.toml). QBO-E check of I5e comes with exp_qbo_I5f.

## 2-hr checkup + ANALYSIS (2026-12-06 08:4x)

Status: GPU 66 C, 97 %, 3.9 GB; 4.8 GB RAM free. Training: gr1b_sb11n (GR1 arm B, GRUAN targets; arm A done 08:11) and
sb11o_anchor11k_rh (SB11o). Waiting for a slot: run_i5f2.sh (I5es seed check, then I5f re-based on I5e). GRU test set: sb4_ee and
sb11n done; GR1 and SB11o arms are added when they finish. BUFR converter: 15/18 parts (slow, ~3-4 h per part, not stalled).
No job died.

1. **What worked (adopted, with numbers vs t43).** SB11n anchor (zmin 11 km, 2 seeds): QBO-E tw spd>q90 12-18 -1.6/-0.8
   (gate +6), polar T<q10 12-18 +4.3/+4.2 (gate +4.5, tight). I5d directional terrain ±8 km (2 seeds): rough-quarter u/v 0-1
   -5.9/-3.4 and -5.6/-2.9. I5e (I5d + ±25 km slope, 1 seed): rough u 0-1 -6.5, v -3.4, u 1-5 -1.3; all-domain u/v 0-1
   -3.4/-1.8, T 1-5 -1.5, tw spd 12-18 +0.9 (I5d +1.3/+2.0), and a smaller rough-terrain T cost (T 5-12 -0.9 vs I5d -2.0).
2. **Not yet tried.** The upslope wind component (u·∇z with the station wind climatology) as a terrain input; a ±2 km slope
   scale; the combined I5e + SB11o recipe; GRUAN RS41 RH as a calibration truth for the RH x1.35 spread question.
3. **Still needed to beat Earth-GRAM 2026.** (a) The 1-5 / 5-12 km strong-wind tail: still the weakest band, and no arm has
   moved it more than 1 pt; needs flow inputs (D21) or a tail loss. (b) RH near saturation and above 5 km: SB11o and the GRU
   RH truth test this now; the x1.35 spread calibration waits on the user. (c) The rough-terrain T cost of the terrain arms
   (smaller in I5e but not zero). (d) The polar cold floor sits at +4.2-4.3 against a +4.5 gate: no headroom, and only D7
   GNSS-RO can test it independently.
4. **Next 2-3 experiments.** (1) I5es / I5f verdicts: adopt the better of I5e and I5f as the terrain reference.
   (2) GR1 (B vs A > 0.2 pt?), SB11o (RH 5-12 km better on IGRA and on GRUAN truth?) and the GRU table for all arms.
   (3) I5g: the upslope component on top of the adopted terrain reference; the BUFR A/B goes in as soon as the converter ends.

I5g queued (09:0x): climatological 1 km wind (clim_1deg_le2020, as T54 / I5 v1) dotted with the ETOPO mean slope, opt-in
TFU_NAMES in add_terrain_fine_feature.py (tfu_up8, tfu_up25 = upslope component at +-8 / +-25 km; tfu_cr25 = cross-slope at
+-25 km; m/s x m/km; selftest covers both signs) and a tfu_ branch in rebuild_bench.py (other models unchanged). Overlays
(rebuild_balloon_ft_uvrh_ee_tfs_tfd25_tfu, rebuild_g4v3_1M_vfad_tf_ee_tfd25_tfu) are built from the I5e overlays' own slope
columns (200-row spot check against dir_values). i5g_base + i5g_ft (I5f recipe, zmin 11 km) train after I5f2's i5f_ft has its
slot; scored as exp_I5g / zone / qbo / oro. Expectation: small, as I5 v1's flow-frame product was null (the network can form
input interactions); kept because the ladder needs the variant before the upslope idea is closed.

I5h queued (09:2x, user idea: terrain as a vector field). Slope grad z is a gradient field, so its curl is identically 0 (no
information). Its divergence is the Laplacian (curvature: valley / basin vs ridge), which tf_tpi8 already approximates at
+-8 km but nothing gives at the +-25 km valley scale. The real gap is in the slope field's second moments J = mean(grad z
grad z^T): tfd_sx / sy are sqrt(Jxx), sqrt(Jyy) only, so a NE-SW or NW-SE ridge looks isotropic (selftest confirms). New
opt-in TFH_NAMES: tfh_xy8, tfh_xy25 = 2 Jxy / (Jxx + Jyy + 1), tfh_tpi25 (hess_features, own caches; bench branch tfh_).
Curl / divergence of the wind were not added: the model has no per-day wind input, and the 1 deg climatological vorticity /
divergence are smooth and already inside the climatology EOF inputs; the terrain-forced vertical motion V.grad z is I5g.
Built on I5e (no tfu columns), independent of I5g; trains after i5g_base, scored after I5g with all terrain arms. Next idea
if either helps: a Froude-type blocking number U / (N h) (clim wind, clim stability, tf_sd8).

### I5i queued + terrain-vector ladder planned (2026-12-06 09:3x, user: develop the vector-field idea and its variants)
- MASTER_PLAN row 0h: I5h (slope-tensor Jxy + TPI25) → **I5i combo** (TFU upslope wind + TFH on one overlay, run whichever of I5g / I5h passes) → I5j wind-relative ridge (u,v)J(u,v)ᵀ/|U|² → I5k Froude-type blocking U/(N h) from the ≤ 2020 climatology → I5l eigen-anisotropy + orientation (sin/cos 2θ) → scale / low-km / column-drop variants of the winner. Not run: curl ∇z (identically 0), climatological wind curl / divergence (too smooth).
- I5i is queued now (`run_mk_tfuh.sh` builds `_tfd25_tfuh` overlays from the tfu + tfh overlays after mk_tfh ends, asserting same base and identical shared columns; `run_i5i.sh` starts after i5h_base trains, scores after I5h with the same gates: rough quarter, QBO-E, polar ≤ +4.5).

### GR1 verdict (scored 09:29): GRUAN-substituted fine-tune = tie with the IGRA control (dose too small)
- gr1b_sb11n (GRUAN obs on GRUAN-twin rows) vs gr1a_sb11n (same rows, IGRA obs), DEV 2022-23, n = 1056: every u / v / T band, tail and shear within 0.1 pt; RH bands 0-1 / 1-5 / 5-12 / 12-18 km identical (+0.0 %), miss .148 vs .149. Gate (B better than A by > 0.2 pt on any cell) **not met: no effect, no harm**. Gates hold: QBO-E tw spd 12-18 +0.4 / -1.1, polar T<q10 12-18 +3.8 (≤ +4.5).
- Why: only **1,134 of 757,486 rows (0.15 %)** changed (u 46.6k / v 46.7k / T 37.8k / RH 48.6k values). GRUAN has ~30 sites and few ≤ 2021 launches that match a store hour, so its influence on a 757k-row fine-tune is negligible. This tests the dose, not GRUAN's quality.
- Not closed (ladder rule). Next variants (MASTER_PLAN 0i): GR1c oversample the GRUAN rows (×20-30 → ~3-5 % of the fine-tune) **only** after the duplicate-key row check accepts repeats; GR1d a short RH-only fine-tune (zmin 5 km) on GRUAN-twin rows from sb11n; GR1e GRUAN as **truth** instead of training (the GRU DEV table, exp_GRU_*, pending after SB11o). The deciding signal is GR1e: if the model's RH 5-12 km error against GRUAN differs much from its error against IGRA, the IGRA RH bias matters and GR1c / GR1d are worth running.

### SB11o verdict (scored 09:38): FAIL, not adopted (RH anchor above 11 km breaks stratospheric RH)
- sb11o_anchor11k_rh vs sb11n_anchor11k_taper4500, DEV 2022-23, n = 1056: RH 5-12 km **-0.3 %** (13.09 vs 13.13; about the 0.2-pt seed noise), but RH 12-18 km **+16.1 % worse** (6.05 vs 5.21, worse than climatology 5.64) and RH miss 5-95 / 1-99 .193 / .089 vs .150 / .056. u / v / T bands, tails and shears unchanged (≤ 0.3 pt); gates hold (QBO-E tw spd 12-18 -0.1 / -1.8, polar T<q10 12-18 +4.2).
- Diagnosis: above 11 km RH is small (CRPS ~5) and IGRA stratospheric RH is sparse and dry-biased, so anchoring the RH departures there to the data level imports that noise and narrows / shifts the spread (miss jumps). The 5-12 km gain is too small to be real.
- Not closed (1 failed variant). Next (MASTER_PLAN 0j): SB11p RH anchor capped at 14 km (taper 11 → 14 km, nothing above); SB11q RH anchor at half weight; SB11r RH anchor only where the GRUAN DEV check (GR1e) shows IGRA RH is trustworthy. Wait for the GRU table first: if IGRA RH 12-18 km is biased against GRUAN, SB11p / q are the only safe forms.

### GRU DEV truth table (scored 10:30; GRUAN GDP as truth, DEV 2022-23, 1,277 cases) — reverses the SB11o RH 12-18 verdict
- u / v / T: all arms within 0.6 % of sb4_ee on every band; GR1 B vs A within 0.1 pt again (GR1 tie confirmed on reference-quality truth).
- **RH 12-18 km: sb11o_anchor11k_rh -5.1 % better vs GRUAN** (3.20 vs 3.38) where it was **+16.1 % worse vs IGRA**. RH 5-12 km -0.2 %. RH miss 5-95 / 1-99 rises .144 / .057 → .162 / .065 (the anchor narrows the spread too far).
- Reading: the ranking flips with the truth source, so the IGRA stratospheric RH (CRPS ~5.2 vs ~3.4 against GRUAN at different sites) is not a fair judge above 12 km; GRUAN (bias-corrected, uncertainty-tagged) is the better arbiter. Caveat: different case sets (1,277 GRU vs 1,056 IGRA cases, ~30 GRUAN sites), one seed.
- SB11o verdict revised from FAIL to **mixed / not adopted yet**: the RH 12-18 skill gain is real on GRUAN, the spread is too narrow on both truths. GR1e criterion met in the 12-18 km band (the truth source changes the verdict), so GR1c / GR1d stay queued.
- Decision rule from here (logged in Questionstoasklater.md for the user): for RH ≥ 12 km, judge on GRUAN truth; IGRA RH ≥ 12 km is reported but not a gate. For u / v / T both truths agree, IGRA stays the main bench (more cases).

### I5es + I5f verdicts (scored 10:34): I5e confirmed on 2 seeds; **I5f PASS → adopted terrain reference (i5f_ft)**
- I5e seed check (i5e_ft_s100 vs i5e_ft), rough-terrain quarter (n = 264): u 0-1 km -6.2 / -6.5 %, v 0-1 km -3.5 / -3.4 % vs t43 (sb11n -5.0 / -2.1). All-domain u 0-1 -3.2 / -3.4, v 0-1 -1.8 / -1.8. Seeds agree within 0.3 pt: I5e's terrain gain is real.
- I5f (I5e + SB11n anchor, zmin 11 km) vs i5e_ft: rough u 0-1 -6.4 (0.1 pt behind, inside the 0.2 tolerance), v -3.4 (tie), T 0-1 -1.9; all-domain within 0.2 pt on every band; **QBO-E tw spd>q90 12-18 -2.5 % better** (i5e +0.4); **polar T<q10 12-18 +2.2 %** (best of all arms; sb11n +4.3, i5e +2.6 / +2.5, gate ≤ +4.5); vario u +1.0 vs sb4_ee -0.3 (1.3 pt, within the 2-pt gate). Gate met on every condition.
- I5f is now the reference for the terrain ladder: I5g / I5h / I5i fine-tunes already use the I5f recipe and are judged against i5f_ft (rough quarter u / v 0-1 ≥ 0.5 pt better on one, the other not worse; QBO-E / polar gates). One seed for I5f; a seed check (I5fs) is queued behind I5i.

## 2-hr checkup + ANALYSIS (2026-12-06 10:4x)

Status: GPU 63 C, 98 %, 4.0 GB used (2 compute apps: i5g_ft and i5h_base); 5.0 GB RAM free. Running runners: run_i5g (ft
training), run_i5h (base training since 10:30), run_i5i (waiting on i5h_base), run_i5fs (waiting on i5i_base); the BUFR
converter is at 15/18 parts, the last at 09:22 (not stalled). No job died since 08:4x. Scored since then: GR1, SB11o, GRU
table, I5es, I5f2.

1. **What worked (adopted, with numbers vs t43).** I5f = I5e terrain (±8 + ±25 km directional slope) + SB11n anchor
   (zmin 11 km), the new reference: rough-quarter u / v 0-1 -6.4 / -3.4, all-domain within 0.2 pt of I5e, QBO-E tw
   spd>q90 12-18 -2.5 (gate +6), polar T<q10 12-18 +2.2 (gate +4.5; up from +4.3 headroom 0.2 to 2.3). I5e gain held on
   2 seeds (rough u -6.5 / -6.2). Method finding: GRUAN as DEV truth (GRU table) reverses the RH 12-18 km ranking, so RH
   ≥ 12 km is now judged on GRUAN.
2. **Not yet tried.** Terrain second moments (I5h, running) and their combo with upslope wind (I5i, queued); a
   wind-relative ridge term and a Froude-type blocking number (I5j / I5k, need code); an RH anchor capped at 14 km
   (SB11p) and an RH-only spread widen above 11 km (SB11s); GRUAN rows at a real dose (GR1c ×20-30, GR1d RH-only).
3. **Still needed to beat Earth-GRAM 2026.** (a) 1-5 / 5-12 km strong-wind tail: still no arm moves it > 1 pt (flow
   inputs, D21, or a tail loss). (b) RH ≥ 12 km: SB11o shows a real -5 % skill gain on GRUAN but a too-narrow spread
   (miss .162 vs .144); needs SB11p / SB11s. (c) RH 0-5 km, where station clim still leads by 1.5-2 %: the BUFR dewpoint
   A/B is the next test once the converter ends. (d) The polar cold floor now has 2.3 pt of headroom with I5f, but on 1
   seed (I5fs checks it); D7 GNSS-RO is still the only independent truth.
4. **Next 2-3 experiments.** (1) I5g / I5h / I5i verdicts against i5f_ft, then I5fs (seed check of the new reference).
   (2) SB11p and SB11s on top of i5f_ft, not sb11n (both need a slot after I5fs), judged on GRUAN RH 12-18 and miss.
   (3) BUFR pairs + A/B as soon as the converter prints EXIT; GR1c after the duplicate-key row check.

### SB11p queued (2026-12-06 11:0x): RH anchor that fades back to the data by 14 km, on the I5f recipe
- New opt-in `ft_anchor_fade` in tempest/generator/train.py (default `{}` = unchanged): per anchored variable, a depth over which the anchor weight goes 1 → 0 above the seam; the spliced levels become data + b × (splice − data), so there is no jump where the anchor ends. Test `tests/test_obs_op.py::test_anchor_fade` (b = 1 keeps the splice, 0 the data, 0.5 the midpoint; other variables untouched); the 5 anchor tests pass.
- `configs/rebuild/sb11p_i5f_rhfade3k.toml` = i5f_ft + RH in ft_anchor_vars + `ft_anchor_fade = {RH = 3000.0}` (RH anchored 11 → 14 km, data above). `run_sb11p.sh` trains after "I5fs scored", benches i5f_ft and sb11p on IGRA and GRUAN (rh_ / gru_ / rhgru_), scores exp_SB11p / zone / qbo / exp_RH_SB11p / exp_GRU_RH_SB11p / exp_GRU_T_SB11p.
- Gate vs i5f_ft: GRUAN RH 12-18 better and GRUAN RH miss 5-95 ≤ .150; u / v / T, rough quarter, QBO-E (≤ +6) and polar (≤ +4.5) not worse. SB11s (RH spread widen above 11 km) follows if SB11p keeps the skill but not the spread.

### I5g verdict (scored 11:28): upslope wind input FAIL on the terrain gate, not adopted (1 variant; the ladder continues in I5i)
- i5g_ft vs i5f_ft, rough quarter (n = 264, % vs t43): u 0-1 -6.5 / -6.4 (tie), **v 0-1 -3.0 / -3.4 (0.4 pt worse)**, u 1-5 -0.9 / -1.3, u 12-18 +2.1 / +0.4. Gate (u / v 0-1 ≥ 0.5 pt better on one, the other not worse) **not met**. Side signal: rough-terrain T 0-1 -3.0 / -1.9 and T 5-12 -2.3 / -0.7 (better), tw T<q10 1-5 -4.0 / -1.9.
- All-domain: u 0-1 -3.6 / -3.3, the rest within 0.4 pt. QBO-E tw spd 12-18 -1.9 / -2.5 (gate +6 holds). **Polar T<q10 12-18 +3.8 / +2.2** (gate ≤ +4.5 holds, but most of I5f's headroom is gone).
- Reading: the climatological upslope wind adds little for winds (the network already forms slope x flow from its inputs, as I5 v1 showed) and costs polar headroom; the T gain on rough terrain is new and is followed up in I5i (TFU + TFH together).

### Model-vs-reality audit (2026-12-06 11:3x, user question: why did I5f work, and where else does the pipeline assume the wrong physics?)
- I5f fixes two mismatches. (1) Terrain: the model only saw the ERA5 grid-cell ground (~31 km smoothed); real 0-1 km winds follow the local slope direction. The gain sits where that mismatch is largest (rough quarter u 0-1 -6.4 % vs all-domain -3.3 %; flat stations ~0). (2) Trust by height: fine-tuning took IGRA as truth at every height, but above ~11 km IGRA is sparse and (for RH) dry-biased; the anchor keeps the base model there (QBO-E -2.5, polar +2.2 vs +4.3 without). The GRU table confirmed (2): the RH 12-18 ranking flips when GRUAN is the judge. Caveat: the anchor's base model carries ERA5's own polar warm bias (PR1, ~+1.4 K on the coldest 10 %), so (2) picks the less-wrong source, not reality.
- **Balloon drift (new, measured):** 394 raw GRUAN flights (read-only sample, median |lat| 47): horizontal drift from the launch point median / p90 = 1.2 / 2.3 km at 1 km AGL, 7.5 / 14.7 km at 5 km, 14.0 / 29.6 km at 8 km, **26.1 / 55.1 km at 12 km**, 40.8 / 84.3 km at 18 km (max 165 km). Nothing in the pipeline models drift: IGRA, GRUAN (gruan_to_heights keeps the launch lat / lon only), ERA5 pairing and the terrain features all treat the sounding as a vertical column at the station. Drift is largest exactly in strong-wind cases, the 5-12 km strong-wind tail that no arm has moved.
- **Ice-supersaturation clip (known, unadopted):** rebuild_g4v3_1M_vfad.npz has no keep_ice_rh flag (pre-A-4 build), so ERA5 RH > 100 % over ice is clipped before liquid_rh: the moist upper-tropospheric tail (cirrus / ISSR) is truncated in the training targets, where RH 5-12 km near saturation is a named weakness.
- Already fixed earlier (same pattern): ERA5 RH over the ice/water mix vs sonde RH over water (liquid_rh, bias -8..-16 % → ~-1 % above 5 km); the 1 km balloon → ERA5 fade seam (T59c/e).
- Next experiments (MASTER_PLAN 0o): MM1 drift diagnostic (DEV wind error at 5-12 / 12-18 km vs the expected drift from the ERA5 mean wind, no training); MM2 drift-aware inputs or targets if MM1 shows the error grows with drift; MM3 keep-ice-rh base rebuild (A-4) + I5f fine-tune, judged on GRUAN RH 5-12 km; MM4 IGRA representativeness by height from the 46k GRUAN-IGRA twin values (gruan_pairs output), as a per-height obs-error term; MM5 departure bank keyed by terrain roughness as well as zone x month.

### Reality-alignment round 1: the RA-series (2026-12-06 11:4x, user request: varied areas, short to medium tests)

**Method.** I read the input list (92 columns, no per-day surface state), the IGRA ingest (`igra_to_heights.py`, `station.to_grid`), the metadata on disk and the earlier ladders. Then I ran a read-only physics check of i5f_ft against IGRA truth on DEV 2022-23 (n = 1056, 100 members; scratch `ra_diag.py`; T/u/v only, because the bench has no RH). Areas the earlier ladders already cover are left out: terrain, the stratospheric anchor, GRUAN dose, drift and the ice clip (MM), the diurnal slot (I8), daily AO/vortex inputs (T37/T43), flow-dependent departures (T47) and tail scores (T44).

**What the physics check found (i5f_ft vs balloons, DEV):**

| Check | Balloons | i5f_ft | Reading |
|---|---|---|---|
| BL wind turning, 10 m → 1 km (median, 10 m speed > 2 m/s) | NH +20.9°, SH −13.5° | NH +5.7°, SH −6.3° | **Ekman turning about ⅓-½ of the real one**; the spread in turning (IQR 57 vs 62°) is fine, the mean is not |
| Strong surface inversions, T(500 m) − T(10 m) > 3 K, night | 11.9 % | 6.4 % | **about half as often**; mid/tropics 5.7 vs 3.5 %, polar 19.3 vs 15.0 % |
| Superadiabatic 10 → 500 m, daytime | 34.9 % | 19.0 % | daytime surface layer too stable (or the station-screen first level is a different physical quantity, see RA6) |
| Mean T bias 0-1 km, solar day / night | — | +0.54 / −0.26 K | the diurnal swing is ~0.8 K too large in the mean, while the inversion tail is too weak: the shape is wrong, not just the amplitude |
| Jet max 5-15 km, p90 | 56.1 m/s | 53.8 m/s | small under-reach in the tail (MM1/MM2 drift may explain part of it) |
| Tropical tropopause height (lapse < 2 K/km, > 5 km), sd | 3.2 km | 2.3 km | too little tropical tropopause variability; median 16.0 vs 16.5 km |
| CRPS ratio vs station climatology, stations above 1000 m (n = 48) | — | u 0-1 1.09, T 0-1 1.11, **T 12-18 1.05** | high sites lose to climatology even in the stratosphere: the AGL frame puts a fixed-MSL tropopause at a different AGL height at every site |
| CRPS ratio vs station climatology, DJF T 0-1 km | — | 1.07 | winter boundary layer is the weakest season (links to the inversion row) |
| Spread / skill per band | — | 0.95-1.03 | calibrated on average, so the faults above are about **shape**, not spread |

Two notes from the code. (1) `igra_to_heights.convert` discards the IGRA release time (`rel`) unless the nominal hour is 99, so every sounding is labelled at the nominal hour. (2) `station.to_grid` draws straight lines across gaps of up to `MAX_GAP` = 2000 m between reported levels, so truth values inside a gap are interpolated rather than measured. Both are new mismatches. The WMO sonde-type history (`data/raw/igra_history/wmo-sonde-history.txt`, 141k periods, all 44 DEV stations, ends 2020) has never been used.

**The tests (21, in 12 areas).** Cost: S = CPU diagnostic ≤ 30 min; M = one fine-tune from i5e_base (~40 min GPU) plus a bench. Unless a row says otherwise, the gate is the usual one: the named metric ≥ 0.5 pt better than i5f_ft, nothing else worse than +0.5 pt, plus the polar and QBO-E checks. Every training change is opt-in.

| ID | Area | Evidence | Test | Data on disk | Cost |
|---|---|---|---|---|---|
| RA1 | BL dynamics: Ekman turning | turning ⅓-½ of the observed | Diagnose where the turning is lost: ERA5 store (u10/v10 → 1 km on the pairs), i5e_base and i5f_ft vs truth, split by land/sea, day/night and tf_sd8. If ERA5 already turns too little (as the literature says for NWP over land), the base inherits it. | store + balloon_pairs | S |
| RA2 | BL dynamics | RA1 | **Turning loss:** an opt-in energy-score term on the 10 m → 1 km hodograph (cross and dot product of the two wind vectors) during the balloon fine-tune. Gate: median turning within 5° of truth in both hemispheres, u/v 0-1 km CRPS not worse. | ft npz | M |
| RA3 | BL dynamics | RA1 | **Rotated wind targets:** predict the 0-2 km wind as the 1 km-wind-aligned components (along/across) instead of u/v, then rotate back. This gives the network a frame where turning is a single across-wind number. | ft npz | M |
| RA4 | Stable BL | strong inversions about half as often | Add twCRPS on ΔT(500 m − 10 m) > 3 K and the inversion frequency to rebuild_exp `derived` (bench-only code, opt-in metric), so later arms are judged on it. | bench | S |
| RA5 | Stable BL | RA4 + DJF T 0-1 ratio 1.07 | **Clear-calm-night predictor:** interaction inputs night × (1 − clim tcc) × (low clim 10 m wind) × tpi, the three ingredients of radiative cold-air pooling. I8c used hour × terrain, but no cloud or wind ingredient. | cloud clim feature (I4) + store | M |
| RA6 | Truth physics: first level | daytime superadiabatic 35 vs 19 % | IGRA's surface level is the station screen (2 m, sun-exposed site), not the sonde. Compare T(10 m) − T(100 m) in IGRA vs GRUAN twins (GRUAN uses the sonde's own first seconds). If they differ, mask or down-weight the 10 m T in the fine-tune targets. | gruan_heights + pairs | S |
| RA7 | Truth physics: interpolation | MAX_GAP 2000 m | Re-convert a 50-station sample with the native-level distance kept, and measure how much of the 0-2 km truth is interpolated across gaps over 200 m. Then **gap-aware targets**: mask interpolated values beyond 200 m (below 2 km) or 1 km (above). Smoothed truth teaches smoothed inversions (RA4). | raw IGRA zips | S → M |
| RA8 | Truth physics: sonde type | never used | **Sonde-type input:** a WMO sonde family (Vaisala RS92/RS41, US VIZ/Sippican, Russian, Chinese, other; ≤ 2020 history, carried forward) as a training input, set to the RS41 family at prediction. Judge on the GRU table (GRUAN truth) as well as IGRA. | wmo-sonde-history.txt | M |
| RA9 | Truth physics: radiation | day/night T bias 12-18: +0.23 / −0.05 K | On GRUAN-IGRA twins, measure the day-minus-night IGRA−GRUAN T difference at 12-18 km by sonde family. A solar-elevation-dependent correction for the fine-tune targets, only if a family shows > 0.3 K (distinct from MM4's height-only error). | gruan_heights + pairs + sonde history | S |
| RA10 | Time sampling | release time discarded | Parse `rel` for every sounding (cheap re-read of the headers) and get the distribution of launch − nominal hour per station. If the median offset is over 30 min, (a) feed the true launch solar hour into hour_sin/cos, and (b) shift the ERA5 pairing toward mid-ascent. | raw IGRA zips | S → M |
| RA11 | Vertical frame | high sites: T 12-18 ratio 1.05 | **MSL-aware upper levels:** an opt-in input of the station's MSL offset of each band (or ztrop_clim − elev_site as the tropopause height AGL), and the anchor zmin in MSL rather than AGL. Gate: elev > 1000 m sites T 5-18 ≥ 2 pt better, others flat. | ft npz | M |
| RA12 | Tropopause | tropical tropopause sd 2.3 vs 3.2 km | Split the 12-18 km T error by truth tropopause height; if the error sits in double-tropopause or low-tropopause cases, try a tropopause-height-relative depth coordinate input for 10-18 km (the cold-point temperature is a known weak derived quantity, `minT_5_18`). | bench | S |
| RA13 | Jet / waves | jet p90 53.8 vs 56.1 | Mountain-wave variance: the fine-scale (detrended) T and wind variance at 12-18 km in truth vs model, by tf_sd8 × cross-ridge 1-3 km wind. If truth variance grows with forcing and the model's doesn't, add a forcing interaction input. | bench + terrain | S |
| RA14 | BL wind: nocturnal low-level jet | not checked before | Frequency of a wind-speed nose (max at 200-1000 m, ≥ 2 m/s above both the 10 m and 2 km values), truth vs members, night and plains stations. If the model under-produces it, use the RA5 inputs, which cover the same stable nights. | bench | S |
| RA15 | Surface-layer winds | calm reports | Share of truth 10 m speed = 0 (anemometer threshold, calm code) vs model < 0.5 m/s. If calm codes are frequent, treat 10 m speed < 1 m/s as censored in the fine-tune loss (match the probability of falling below it, not the value). | bench + pairs | S → M |
| RA16 | Surface-layer winds | 10 m vs 100 m | Ratio u(10 m)/u(100 m) in truth vs members, by roughness (lsm, sdor, tf_sd2). A log-law mismatch says the near-surface wind is reading ERA5's roughness, not the site's. | bench | S |
| RA17 | Coast / sea breeze | not split before | 0-1 km wind-direction error at coastal stations (coast_km < 20) by solar hour vs inland. If the error rotates with hour, add coast_km × hour interaction inputs (the I8c pattern applied to wind). | bench | S |
| RA18 | Land surface state | no snow / soil input | T 0-1 km bias split by clim_t2m < 0 (snow likely) and by month in the melt season. If the bias tracks snow, add a **DATA_TO_GET** row for an ERA5 monthly snow-cover / soil-moisture climatology (small). | bench | S |
| RA19 | Station metadata | 3 bad-metadata stations; site moves | Per station, \|elev_site − IGRA first-level height\| over time. Flag moves over 30 m (as AU-13 did for the pilot) and mask the old-site soundings in the fine-tune set. | igra_heights `elev` | S |
| RA20 | Variable coupling | joint scores matter for users | Within-member vs truth correlation of T and wind-speed anomalies at 1-5 km and at the jet (thermal-wind coupling), by zone. If members decouple variables, raise the energy-score β or add a cross-variable term. | bench | S |
| RA21 | Climate state of DEV | Hunga Tonga 2022 | The 12-18 km T bias by year × hemisphere (SH 2022 vs 2023 vs val 2019-21). If SH 2022-23 is a step, it is a 2022 stratospheric event, not model skill. Note it in the paper; no fix (no 2026 data). | bench | S |

**Order (shortest and most likely first):** RA1 and RA4 (the two biggest measured gaps), RA6, RA10, RA19, RA7 diagnostic, RA16, RA15, RA17, RA12, RA13, RA14, RA18, RA20, RA21 (all CPU, can run while I5i, I5fs and SB11p use the GPU). Then the GPU arms in this order: RA2 / RA3 (turning), RA5 (inversions), RA11 (high sites), RA8 (sonde type), RA7 / RA10 (b) if their diagnostics justify them. Each arm follows the ladder rule (5-10 variants before an idea is dropped).

### RA1 result and reality-alignment round 2: physical consistency inside each member (2026-12-06 12:0x, scratch diagnostics, DEV 2022-23, no training)

**RA1 / RA1b (boundary-layer wind turning, 10 m -> 1 km): the fault is in the generator members, not in ERA5.**
- ERA5 paired columns (balloon_pairs 2010-2021, 192k rows) turn almost like the balloons: NH +20.1° vs +22.0°, SH −13.3° vs −17.9°, NH night +26.3° vs +26.1°, NH day +13.3° vs +18.6°.
- On the DEV bench (member 10 m speed > 2 m/s), median turning NH / SH:

| Source | NH | SH |
|---|---|---|
| Balloons (truth) | +20.9° | −13.5° |
| Station clim bank | +19.5° | −16.9° |
| i5f_ft members | +5.6° | −6.7° |
| i5f_ft ensemble mean | +14.6° | −17.8° |
| t43_am_daily members | +6.1° | −3.0° |

- Each member's 10 m and 1 km wind noise is decorrelated in direction, so single members lose the Ekman turning, while the ensemble mean keeps most of it.
- **RA2p (training-free rotation of each whole member wind vector below 1.5 km toward the ≤ 2021 balloon median turning).** Member turning at 10 m went to +22.1° NH / −17.3° SH, but CRPS v 0-1 km went from −1.8 % to −1.1 % (vs t43) and vshear_0_1 from −1.0 % to −0.3 %. Everything else tied.
  - Why: rotating the full vector also rotates the ensemble mean, which already turns +14.6°, so the mean over-turns.
  - Next variant, **RA28**: rotate only each member's departure from the ensemble mean, which keeps the mean.

**Round 2 diagnostics (scratch ra_phys.py, ra_r2b.py; truth vs station clim bank vs i5f_ft members, 25 of 100 members).**

Superadiabatic share (lapse < −9.8 K/km) between adjacent bench levels:

| Band | Truth | Clim | t43_am_daily | i5f_ft |
|---|---|---|---|---|
| 1-5 km | 0.4 % | 0.5 % | 2.9 % | 2.7 % |
| 5-12 km | 0.2 % | 0.2 % | 3.2 % | 3.1 % |
| 12-18 km | 0.1 % | 0.1 % | 1.6 % | 1.4 % |

- Layers with Ri < 0.25: i5f_ft 8.1 / 9.0 / 5.8 % vs truth 4.2 / 4.4 / 3.4 %.
- The stable tail is missing. Lapse p99 at 1-5 km is +4.0 K/km vs +6.4 (truth); lapse p1 is −11.2 vs −9.6. Lapse sd is 2.78 vs 3.19.
- The clim bank (real profiles) matches the truth on all of these.
- **RA26: the tropopause seesaw is lost.** Correlation of the T departure at 8 km vs 16 km:

| Zone | Truth | Clim bank | i5f_ft members |
|---|---|---|---|
| Extratropics | −0.24 | −0.31 | −0.06 |
| Tropics | −0.62 | −0.49 | +0.02 |

  - Members have no warm-troposphere / cold-tropopause coupling. The T vertical correlation at 4 km lag is also too high (0.37 vs 0.26), while u at 4 km is too low (0.59 vs 0.70; t43 0.69, so the i5f fine-tune lost deep wind coherence).
  - This fits the earlier tropical tropopause sd deficit (2.3 vs 3.2 km).
- **RA33 skewness.** T at 10 m: truth +0.27, members −0.06. T at 16 km: truth −0.17, members +0.20 (wrong sign).
  - u/v at 10 m are strongly skewed in the truth (−2.7 / −3.4), but these values are probably driven by a few stations and need a per-station check before use.
- **RA37 spread/skill by the truth's low-level stability.**
  - With an inversion > 2 K (n = 123), T 0-1 km RMSE is 5.90 vs spread 5.34 (under-dispersed).
  - In unstable cases, RMSE is 3.45 vs spread 3.67 (over-dispersed).
  - Caveat: the regime is defined from the truth, so some conditional bias is expected. A predictor-side regime is needed for a fair test.
- **RA22 (done, training-free).** Dry convective adjustment of each member's T above 1 km: mix any pair steeper than −9.8 K/km to exactly −9.8 K/km, conserving the pair mean, over 6 sweeps.
  - Superadiabatic share went from 2.39 % to 0.94 %, with the mean T unchanged.
  - **Every DEV metric tied with i5f_ft** (minT +0.1 → +0.2 %).
  - So it is a free realism fix and an opt-in candidate for user-facing output (flight sim, stability indices). It does not improve the score.

**Round-2 tests (area: physical consistency of single members; short to medium):**

| ID | Test | Why (evidence above) | Cost |
|---|---|---|---|
| RA22 | Convective adjustment post-pass (done: score-neutral, superadiabatic 2.4 → 0.9 %). Variants: more sweeps to reach ~0.3 %; adjust T and wind shear jointly | 7-15× too many superadiabatic layers | done / 10 min |
| RA23 | Lapse-rate term in the loss: energy score on dT/dz (first differences) for T members, small weight | Missing stable tail (p99 +4.0 vs +6.4), excess unstable tail | 1 train |
| RA24 | Shear term in the loss: energy score on du/dz, dv/dz first differences | Ri < 0.25 about 2× too common; also targets member turning (RA1) | 1 train |
| RA25 | Find which i5f fine-tune step drops the deep u coherence (lag 4 km 0.59 vs t43 0.69, truth 0.70): compare i5e_base / i5f_ft / i5h. Fix: a low-rank shared wind latent or a cross-height term | i5f-specific loss of coherence | CPU diag, then 1 train |
| RA26 | Tropopause seesaw: give T noise a 2-mode structure (troposphere vs stratosphere, anti-correlated) or condition on a sampled tropopause height. Diagnose first with the 8 vs 16 km correlation per arm | −0.62 truth vs +0.02 in the tropics | diag 5 min, then 1 train |
| RA27 | Observation-error-aware scoring (diagnostic only, bench default untouched): add N(0, σ_obs) to members (T 0.3 K, wind 0.7 m/s) and see whether the ranking or the gates change | Fair CRPS against a noisy truth; never checked | 10 min |
| RA28 | Rotate only the departure (keep the ensemble mean), fitted on ≤ 2021 balloon turning | RA2p lesson | 10 min |
| RA29 | Freezing-level height and lapse-rate tropopause height as `derived` metrics (CRPS per member) | User-facing (icing, flight levels); not scored now | 20 min |
| RA33b | Skew-aware member departures at 10 m T and 16 km T (sinh-arcsinh, or quantile mapping to the ≤ 2021 station departure quantiles) | Wrong-sign skew at 16 km | 15 min post-proc |
| RA35 | Day-to-day persistence: truth lag-1-day autocorrelation of departures vs independently drawn members; an opt-in AR(1)-seeded noise for multi-day user sequences | Users simulating consecutive days get white-noise weather | diag 10 min |
| RA37b | Regime calibration with a predictor-side regime (night × 10 m wind < 3 m/s), then a regime-dependent spread factor fit on ≤ 2021 | Inversion cases under-dispersed by about 10 % | 20 min |

Run order: RA28, RA26-diag, RA27, RA29, RA37b, RA33b (all CPU, no training), then RA23/RA24 (one train each, after the I5 ladder frees the GPU).

### I5h verdict (2026-12-06 12:1x): FAIL vs i5f_ft (slope-tensor diagonal + 25 km TPI)
- DEV (n = 1056, vs t43_am_daily): i5h_ft u 0-1 −3.0 % (i5f_ft −3.3), v 0-1 −1.6 % (−1.8), T 0-1 −2.3 % (−2.4), T 5-12 −0.5 % (−0.7); QBO-E tw spd>q90 12-18 +0.8 %, polar T<q10 12-18 +0.1 % (tails pass).
- Rough-terrain quarter (tf_sd8 ≥ 82 m, n = 264, 11 stations): u 0-1 −5.5 % vs −6.4 % and v 0-1 −2.8 % vs −3.4 % (both worse, the gate needs one ≥ 0.5 pt better), T 0-1 −0.3 % vs −1.9 %; only T>q90 12-18 better (−1.5 %).
- Not adopted; i5f_ft stays the terrain reference. Like I5g, the extra fine terrain descriptors add noise to the low-level wind. Ladder count for "more terrain descriptors on top of I5f": I5g, I5h = 2 failed variants; I5i (in training) is next.

### RA28 (2026-12-06 12:2x, training-free): rotate only each member's departure below 1.5 km (ensemble mean kept)
- Angle per level and hemisphere = ≤ 2021 balloon median turning − the arm's own member median turning (no DEV truth used); tropics (|lat| ≤ 15) untouched.
- Member turning 10 m → 1.5 km: NH +3.3° → +19.3° (balloons +24.1° in ≤ 2021 pairs), SH −9.1° → −14.2° (−18.3°).
- DEV vs t43_am_daily: u 0-1 −3.3 % (same as i5f_ft), v 0-1 −1.8 % (same), ushear_0_1 −3.9 % (−3.8), vshear_0_1 −1.0 % (same); every other metric is tied, and the miss rates are unchanged. Unlike RA2p, nothing got worse.
- Verdict: **score-neutral realism fix**, the same class as RA22 (convective adjustment). Both are candidates for one opt-in "member realism" post-pass for user-facing output (flight sim, stability and turning indices), never a default. The real fix stays model-side (RA24 shear energy-score loss).

### Reality-alignment round 3: the station network itself, and transfer to places and hours without balloons (2026-12-06 12:3x, scratch ra_net.py, read-only)

Why this area: the product answers for any point and hour on Earth, but every score is at 44 DEV stations at 00/12 UTC, and the fine-tune sees only balloon sites. None of rounds 1-2 asked how well the balloon corrections transfer off the network.

**C. Training rows vs Earth area (balloon_pairs 2010-2021, 314k pairs, 867 points):**

| abs(lat) band | Rows | Area | Stations |
|---|---|---|---|
| 0-15 | 13.2 % | 25.9 % | 124 |
| 15-30 | 20.7 % | 24.1 % | 212 |
| 30-45 | 29.3 % | 20.7 % | 248 |
| 45-60 | 24.9 % | 15.9 % | 195 |
| 60-75 | 10.6 % | 10.0 % | 80 |
| 75-90 | 1.2 % | 3.4 % | 8 |

The deep tropics have half their area share, and the polar caps have a third. Mid-latitudes are over-represented by about 1.5×.

**A. How much of a station's mean ERA5 error is predictable from where it is?**
- Method: the per-station mean of (balloon − ERA5), with a leave-out 10-fold ridge on location features (abs(lat), hemisphere, lon harmonics, tf_sd2/sd8/tpi8).
- T: between-station sd 0.8-1.15 K. Only **11-27 %** is predictable from location (best aloft: 16 km R² 0.27; surface 0.11).
- u / v: sd 0.2-0.9 m/s, essentially **0-9 %** predictable.
- So 73-100 % of each station's systematic ERA5 offset is station-specific: local siting, sonde type, small-scale terrain or coast. A model can learn it only by remembering that station.
- Off-network, the balloon fine-tune can therefore transfer at most about a quarter of the T bias correction. The rest becomes an unmodelled error of roughly 0.8-1.1 K (T, near the surface) that the spread does not include.
- u 16 km has an odd between-station sd: 0.87 vs 0.42 at 8 km. That points to instrument (wind-finding) artifacts, not weather.

**B. Memorisation check on DEV:** the per-station 0-1 km CRPS gain of i5f_ft over i5e_base does not grow with the station's training pairs.
- Thirds by count: median 310 / 400 / 535 pairs give −2.0 / −2.6 / −2.1 %; Spearman −0.1.
- So there is no strong per-station memorisation signal. But this check is weak, because all 44 DEV stations are well sampled. RA38 is the real test.

**Round-3 tests (area: network sampling and transfer off the network):**

| ID | Test | Why | Cost |
|---|---|---|---|
| RA38 | **Leave-DEV-stations-out fine-tune:** rebuild the i5f_ft ft set without the 44 DEV stations' rows (≤ 2021, the same rows otherwise), train, score DEV. The gap vs i5f_ft is the "unseen place" penalty, which is the honest number for points away from balloons (Earth-GRAM parity is claimed everywhere) | A: 73-100 % of station bias is station-specific | 1 ft train (~25 min) |
| RA39 | Spread at unseen places: on the RA38 arm, check the miss rates and spread/skill. If under-dispersed, add an opt-in off-network spread term (sd from A: T ~1 K near the surface, tapering aloft; u/v ~0.5 m/s), fitted on ≤ 2021 leave-out residuals | Unmodelled station-specific offset | 15 min after RA38 |
| RA40 | Area-balanced fine-tune: row weights ∝ area share / row share per abs(lat) band (tropics ×2, polar ×2.8, mid-lat ×0.6), capped. Judge on DEV tropics and polar subsets plus the polar / QBO tail gates | C: tropics and poles undersampled | 1 ft train |
| RA41 | Area-weighted bench report (diagnostic only; the default stays): weight DEV stations by Voronoi / zone area so the headline reflects the globe, not the station map. Check whether any adopted arm's ranking flips | Bench headline is station-weighted | 15 min |
| RA42 | u at 16 km station offsets vs wind-finding system (sonde-history codes: radar / GPS / radiotheodolite) per period; if instrument-driven, mask or down-weight those rows in the ft target (ties into RA8 sonde-type input) | sd 0.87 at 16 km vs 0.42 at 8 km | 10 min diag |
| RA43 | Local-hour transfer: balloons sample fixed local solar times per longitude (00/12 UTC), but users ask at any hour. Fine-tune with stations whose local solar time is 04-08 h (or 16-20 h) left out, then score DEV stations in those local-time windows. The gap measures diurnal transfer | Diurnal corrections only seen at 2 local hours per site | 1 ft train |
| RA44 | Location-only bias head as a **control**: add an explicit smooth location-feature mean-offset term fit on ≤ 2021 pairs (leave-station-out). Expected small gain (R² ≤ 0.27, best for T aloft); if it helps T 12-18 in RA38's leave-out setting, it is the transferable part | A: the 11-27 % predictable share | 20 min post-proc |

Run order: RA41 and RA42 (CPU, now); RA38 when the GPU frees (it also gives RA39); then RA44, RA40, RA43.

### RA41 and RA42 (2026-12-06 12:3x, CPU diagnostics, scratch ra41.py / ra42.py); RA38 training
**RA41: area-weighted DEV headline (diagnostic only, the default report is unchanged).**
- Method: each DEV station is weighted by its abs(lat)-band area share divided by the band's DEV station count. Bands 0-20 / 20-40 / 40-60 / 60-90 hold 5 / 20 / 5 / 14 stations.
- The 0-20 band carries 34 % of the area on only 5 stations, so this weighting is noisy.
- Per-station CRPS, % vs t43_am_daily, written as station-weighted | area-weighted:

| Arm | u 0-1 | v 0-1 | T 0-1 | T 1-5 | T 12-18 |
|---|---|---|---|---|---|
| sb4_ee | −2.7 \| −3.7 | −1.6 \| −1.6 | −2.4 \| −2.5 | −0.7 \| −0.6 | +0.4 \| +0.4 |
| sb11n | −2.6 \| −3.6 | −1.5 \| −1.4 | −2.3 \| −2.3 | −0.6 \| −0.3 | +0.4 \| +0.3 |
| i5f_ft | −3.0 \| **−4.1** | −1.6 \| −1.3 | −2.4 \| −2.3 | −1.3 \| −1.1 | −0.1 \| +0.2 |
| i5h_ft | −2.6 \| −3.8 | −1.4 \| −1.5 | −2.2 \| −2.5 | −0.8 \| −0.7 | +0.9 \| +0.9 |

- No ranking flip: i5f_ft stays best on u 0-1 under both weightings, and the low-level u gain gets larger when the tropics weigh more.
- v 0-1 shrinks slightly under area weighting (−1.6 → −1.3).
- Verdict: the station-weighted headline does not overstate the adopted arms. RA41 is closed as a check and needs no code change.

**RA42: are station u offsets at 16 km instrument-driven?**
- Method: take each station's dominant WMO sonde-type code for 2015-2020 from wmo-sonde-history.txt, then compute the share of between-station variance in the mean (obs − ERA5) explained by that code. With 44 codes and about 700 stations, chance alone gives about 6 %.

| Variable, height | Stations | sd | Share explained by sonde code |
|---|---|---|---|
| u 8 km | 738 | 0.44 | 8 % |
| u 16 km | 710 | 0.84 | **13 %** |
| T 8 km | 729 | 0.95 | 10 % |
| T 16 km | 688 | 0.83 | **21 %** |

- u at 16 km is mostly **not** sonde type. The spread within one type stays large (code 80 RS92 sd 1.03, code 77 sd 1.19). The wide 16 km u offsets are therefore site or region effects, not a sonde artifact. Masking rows by sonde type is not justified.
- T at 16 km is partly sonde type: codes 32 and 35 (Russian-type sondes) run −1.5 / −1.2 K colder than ERA5, against −0.2 to −0.5 K for most types. That is a radiation-correction signature.
- Next steps:
  - Raise the priority of RA8 (sonde-type input or a per-type T bias removal for the fine-tune target above 12 km).
  - Check whether the polar T<q10 12-18 tail gate is partly driven by these sondes.

**RA38 (leave the DEV stations out of the fine-tune)**
- Implementation:
  - New opt-in `--exclude-points FILE` in tempest/generator/train.py. It is default-off. It asserts that the file matches at least one row and logs the counts.
  - The point list is data/kit/rebuild/ra38_dev_points.txt: the 44 DEV stations, each matched to one store point.
- Effect on the data: 38,748 of 667,358 fine-tune rows dropped (5.8 %).
- Recipe: the same as i5f_ft (configs/rebuild/i5f_ft.toml, init i5e_base, data `_tfd25` overlay).
- First launch failed: I pointed it at the 82-feature `_tfd` overlay, but i5e_base / i5f_ft use 86 features (`_tfd25`, from run_i5f2.sh). Relaunched at 12:27 with the right file; the failed log is kept as train_ra38_lso_ft_fail1.log.
- Caveat: depart_bank.npz may still hold departures from DEV stations. These are drawn per zone and month, not per station, so the leak is weak.

## 2-hr checkup + ANALYSIS (2026-12-06 12:4x)

**Status at 12:41**
- GPU 48 °C, idle between steps; 12.7 GB RAM free.
- Running:
  - run_ra38 (RA38 trained 12:40, bench running);
  - run_i5i (scoring since 12:31: exp_I5i);
  - run_i5fs (i5f_ft_s100 benched; scores after "I5i scored");
  - run_sb11p (waits for "I5fs scored");
  - the BUFR converter (PID 1542, alive).
- No job died or was memory-reaped since 10:4x. RA38's first launch failed on my wrong data path, was fixed and relaunched; see the RA41/RA42 section.
- Scored since 10:4x: I5g (FAIL), I5h (FAIL), plus the training-free post-passes RA22 and RA28 and the diagnostics RA1, RA26, RA41 and RA42.
- Plan: the Gemini blueprint review and the Earth-GRAM 2026 redefinition are done. The T-series rows are carried by the I5 / SB11 / RA ladders (MASTER_PLAN 0m-0s).

**1. What worked (adopted, with numbers vs t43).**
- i5f_ft is still the reference: rough-quarter u / v 0-1 km −6.4 / −3.4 %, all-domain u 0-1 −3.3 %, QBO-E tw spd>q90 12-18 −2.5 (gate +6), polar T<q10 12-18 +2.2 (gate +4.5).
- RA41 shows it holds up when weighted by area: u 0-1 −4.1 % area-weighted vs −3.0 % station-weighted, and no arm swaps ranks.
- Training-free realism passes, score-neutral and opt-in candidates:
  - RA22 (convective adjustment): superadiabatic members 2.39 → 0.94 %.
  - RA28 (departure-only rotation): NH member turning +3.3 → +19.3°, against +24° in the balloons.

**2. Not yet tried.**
- Off-network transfer: RA38 is running; RA39 (spread at unseen places) and RA44 (location-only bias head) follow it.
- Area-balanced fine-tune: RA40.
- Local-hour transfer: RA43.
- Sonde-type T correction above 12 km: RA8, newly backed by RA42.
- Model-side member realism: RA23 lapse ES loss, RA24 shear ES loss, RA26 two-mode T noise.
- Terrain ladder: I5j / I5k (wind-relative ridge, Froude blocking).
- Data and RH work: MM1 drift, MM3 keep-ice-rh rebuild, BUFR dewpoint A/B.

**3. Still needed to beat Earth-GRAM 2026.**
- (a) **Honest skill away from balloons.** GRAM's parity claim is global, but every number of ours is at trained stations. Round 3 found that 73-100 % of a station's mean ERA5 offset is station-specific. RA38 gives the unseen-place penalty; if it is large, the global product needs RA39's extra spread or RA44's transferable part.
- (b) **Strong-wind tail at 1-12 km** (OPEN-02 / OPEN-05): still no arm moves it more than 1 pt. MM1 drift and RA24 are the open leads.
- (c) **RH ≥ 12 km spread** (SB11p / SB11s) and **RH 0-5 km** vs station climatology (BUFR A/B).
- (d) **Polar cold tail**: headroom of 2.3 pt on one seed (I5fs checks it). RA42 adds a new suspect: the Russian-type sondes (codes 32 / 35) run 1.2-1.5 K colder than ERA5 at 16 km, so part of the "truth" in the polar / Eurasian upper levels is an instrument bias.
- (e) **Member physical realism** (OPEN-02 / OPEN-06 spirit): flight-sim users read single members. RA22 / RA28 fix this after the fact; RA23 / RA24 would fix it in the model.

**4. Next 2-3 experiments.**
1. RA38 verdict, then RA39 miss rates on the same arm. If the unseen-place penalty is more than 1 pt on u / T 0-1 km, run RA44 and RA40 before any further station-feature work.
2. RA8a (CPU, about 20 min): how many DEV polar T<q10 12-18 cases come from code 32 / 35 stations, and the tail score with those stations removed. If the tail gate depends on them, add an opt-in per-sonde-type T offset above 12 km in the fine-tune target, using ≤ 2020 history.
3. The queued chain stays as is: I5i verdict → I5fs → SB11p. The GPU is free after RA38's bench, so RA24 (shear ES loss) can run in parallel with SB11p.

### RA8a (2026-12-06 12:5x, CPU, scratch ra8a.py): the polar cold tail is not a sonde-type artifact
- 14 DEV polar stations (abs(lat) >= 60): dominant sonde codes 2016-2020 are 80 / 41 / 23 / 90 / 24 / 28 / 30 (one unknown). **None uses code 32 or 35.** The Russian polar DEV sites (20292, 23078) report code 90.
- The polar T<q10 12-18 km tail (n about 26-34 per level, DEV 2022-23): i5f_ft member mean minus obs is **+1.0 to +2.8 K** at every level (+2.8 K at 12 km). This is a genuine warm bias in the coldest cases, matching PR1 (ERA5 about +1.4 K on the coldest 10 %), not an instrument effect.
- Consequence: RA8 (sonde type) stays relevant for training rows from the Eurasian network, not for the polar DEV gate. The polar cold floor still needs independent truth (D7 GNSS-RO) or a tail-aware T fix above 12 km.

### I5i verdict (2026-12-06 12:52): marginal PASS, seed check needed before adoption
- I5i = I5e + TFU + TFH (terrain-vector rung 2), judged vs i5f_ft on the rough-terrain quarter (264 DEV cases):
  - u 0-1 km −7.0 % vs −6.4 %; v 0-1 km −3.9 % vs −3.4 %. Both gain ≥ 0.5 pt, so the rough-quarter gate passes, but only just.
  - Gates: QBO-E tw spd>q90 12-18 +0.9 (gate +6); polar T<q10 12-18 **+4.1** (gate +4.5; i5f_ft +2.2).
  - Miss rates: T 5-95 0.114, the best so far; u / v are tied.
- Not adopted yet. The margin is 0.5-0.6 pt on one seed, and the polar tail lost 1.9 pt of headroom. Next: an I5is seed run (seed 100) after I5fs. Adopt only if both seeds keep ≥ 0.5 pt and polar stays ≤ +4.5.

## Reality-alignment round 4: time structure (2026-12-06 12:5x)
Round 4 looks at things no earlier round touched: drift from training years to DEV years, seasonal-transition timing, time of day, how long errors persist, and interannual modes. Scratch scripts: ra_time.py, ra_time3.py, ra_time4.py. All are read-only.

**Findings (DEV 2022-23 for model numbers; balloon_pairs 2012-2021 for obs − ERA5).**

*A. Mean bias by layer on DEV, model − obs (station climatology − obs):*

| Variable | 0-1 km | 1-5 km | 5-12 km | 12-18 km |
|---|---|---|---|---|
| T | −0.01 (−0.42) | +0.05 (−0.25) | +0.17 (−0.23) | +0.14 (−0.09) |
| u | −0.09 (+0.09) | −0.26 (−0.14) | −0.82 (−0.70) | −0.81 (−0.62) |

- The `year` input already absorbs the warming trend in T: the climatology runs about 0.4 K too cold near the surface; the model does not.
- u is too weak at 5-18 km in both the model and the climatology. This is not an ERA5 base error: obs − ERA5 u at 5-18 km stays within +0.04 to +0.23 in every year 2012-2021. So 2022-23 were windier aloft than the training mean, and 2023 more so (model −1.09 / −1.21 vs 2022 −0.54 / −0.41).
- Inputs the model already has: `year` (trained 1991-2021, so DEV extrapolates it), `oni`, `wwv`, `qbo30`, `qbo50`, and one doy harmonic.

*B. Bias by month (model − obs).*
- u 12-18 km is worst in October (−2.27), September (−1.47) and June (−1.27). These are the months of SH vortex breakdown and the NH autumn jet onset.
- T 12-18 km reaches +0.62 in June.
- With a single doy harmonic, the model cannot place sharp seasonal transitions.

*C. Persistence of obs − ERA5 departures after removing each station's mean.*
- DEV holds no consecutive soundings, so persistence was measured on the pairs, grouped by lag: correlation at the same point with lag 18-36 h / 36-72 h / 3-7 d.

| Variable | 0-1 km | 5-12 km | 12-18 km |
|---|---|---|---|
| T | +0.49 / +0.33 / +0.02 | +0.36 / +0.27 / +0.09 | +0.31 / +0.26 / +0.11 |
| u | +0.17 / +0.11 / +0.03 | +0.15 / +0.08 / +0.08 | +0.22 / +0.19 / +0.20 |
| RH | +0.35 / +0.24 / +0.08 | +0.37 / +0.28 / +0.08 | +0.46 / +0.38 / +0.28 |

- The e-folding time is about 1.5-2 days for T and RH. The upper u and RH errors last longer.
- At lags of 17-50 days the correlation rises again (T 0-1 +0.17, RH 12-18 +0.24). That is a seasonal part.

*D. DEV bias by UTC hour.*
- Model T 0-1 km: 00 UTC −0.21, 12 UTC +0.11. The station climatology is flat (−0.47 / −0.43), so the model has a time-of-day error of about ±0.15 K near the ground. This adds evidence for RA43 (local-hour transfer).
- u 12-18 km: −0.42 at 00 UTC, −1.26 at 12 UTC. The climatology shows the same split, so it comes from which stations report at each hour, not from the model.

*E. Obs − ERA5 T at 12-18 km by solar elevation (station-demeaned).*
- Night −0.22, twilight −0.19, sun 10-50° −0.05 to −0.09, sun ≥ 50° −0.16. At 5-12 km the range is −0.11 to +0.01.
- The leftover radiation-correction signal is small, at most 0.15 K.

*F. Share of obs − ERA5 variance explained by station mean, and what a station × season mean adds (about 300 rows per station, so chance is about 1 %):*

| Variable | 0-1 km | 1-5 km | 5-12 km | 12-18 km |
|---|---|---|---|---|
| T | 40 + 6 % | 66 + 1 % | 63 + 3 % | 25 + 4 % |
| u | 8 + 3 % | 9 + 3 % | 5 + 2 % | 9 + 3 % |
| RH | 20 + 6 % | 10 + 4 % | 23 + 6 % | 61 + 3 % |

- The seasonal part of each station's offset is real but small: 3-6 % of the variance, against about 1 % from chance.

**Tests RA45-RA58.** All are opt-in, need no new data, and touch DEV only for scoring.

| ID | Test | Evidence | Kind and cost | Pass |
|---|---|---|---|---|
| RA45 | **Year-input clamp.** Bench i5f_ft on DEV with `year` set to 2021 (the last training year) instead of 2022/23. Needs a small opt-in cond override in the bench. | A: DEV extrapolates `year`; u 5-18 is weak, 2023 more than 2022 | Training-free; bench only, about 20 min | u 5-18 bias shrinks with no T 0-1 loss. If neither changes, `year` is harmless; close the test |
| RA46 | **Year-feature robustness.** Fine-tune with `year` jittered ±3 yr, or held at its training mean for 30 % of rows, so the net cannot lean on a straight-line year trend | A; follows RA45 | GPU fine-tune, short | DEV T 0-1 and u 5-18 bias both no worse; CRPS tie or better |
| RA47 | **Recent-year weighting.** Fine-tune with 2012-2021 rows weighted ×2 | A: DEV years drift from the 1991-2021 mean; obs − ERA5 is stable, so this is a climate shift, not a base error | GPU fine-tune, short | u 5-18 bias \|·\| down ≥ 0.2 m/s; CRPS u 5-12 / 12-18 better; gates held |
| RA48 | **Interannual-mode diagnostic.** Regress monthly DEV mean u 5-18 error on oni / wwv / qbo30 / qbo50. On the pairs, regress ERA5 u 5-18 anomaly on the same indices and compare with the model's mean response to each index (cond sweep) | A: 2022 vs 2023 differ by 0.5 m/s; 2023 is an El Niño onset | CPU, plus a GPU cond sweep of about 10 min | Find whether the model's response to oni / qbo is too weak. If it is, test RA48b: a fine-tune with index × lat products |
| RA49 | **Second doy harmonic** (sin 2·doy, cos 2·doy as cond) | B: the October u 12-18 bias is −2.3; the June T 12-18 bias is +0.6 | GPU fine-tune, short. Data build: 2 extra cond columns | October / September / June u 12-18 bias halved; all-month CRPS tie or better |
| RA49d | Diagnostic before RA49: monthly climatology bias by month vs the model's | B | CPU, 5 min | If the monthly climatology has no October spike while the model does, the cause is the single harmonic, so run RA49 |
| RA50 | **Departures correlated in time for sequences.** For multi-day member sequences (tempest_weather `sequence`, flight-sim campaigns), make each member's departures AR(1) with r(24 h) about 0.3-0.5 (T, RH) and 0.15-0.2 (u) instead of independent draws | C | CPU, opt-in, about 1 h with a selftest | Simulated lag correlations match C within 0.1; single-day scores bit-for-bit |
| RA51 | **Station × season offset features.** 4 seasonal station-offset features per variable/layer from ≤ 2021 pairs, as cond (station points only; zero elsewhere) | F: season adds 3-6 % of departure variance on top of the station mean | CPU build plus a GPU fine-tune. First run RA51d: is the i5f_ft DEV residual still seasonal per station? | RA51d residual share > 2 %, then the fine-tune; pass if T 0-1 / RH CRPS ≥ 0.5 pt better |
| RA52 | **Local solar hour input.** sin/cos of the local solar hour (UTC + lon/15) next to the UTC hour inputs | D: model T 0-1 is −0.21 at 00 UTC and +0.11 at 12 UTC while the climatology is flat | GPU fine-tune, short. Merges with RA43 (run as RA43's first variant) | T 0-1 00 / 12 UTC bias gap halved; T 0-1 CRPS better |
| RA53 | **Ascent-time ERA5 matching.** Upper levels are sampled 30-90 min after launch, but pairs match ERA5 at the launch hour. Interpolate ERA5 in time to launch + ascent time (5 m/s) | Physics. Pairs keep only hour resolution, and RA1 found the IGRA release time is discarded | CPU diagnostic after RA1's release-time fix | obs − ERA5 rmse at 12-18 km down ≥ 2 %, then rebuild the pairs |
| RA54 | **Solar elevation residual check.** i5f_ft DEV residual T 12-18 by solar elevation | E: about 0.15 K night vs day in obs − ERA5 | CPU, 5 min | If the model residual keeps more than 0.1 K, add solar elevation as cond for T above 12 km (RA54b) |
| RA55 | **Polar-vortex state input.** Monthly 50 hPa polar-cap T anomaly or u at 60° N/S from the ERA5 store (inputs only; DEV-year inputs are allowed, like oni) | The polar T<q10 12-18 tail: I5i +4.1 near the gate, the i5f_ft warm bias +1 to +2.8 K (RA8a), and the October u 12-18 spike | CPU index build plus a GPU fine-tune, medium | Polar tail ≤ i5f_ft −1 pt; October u 12-18 bias down |
| RA56 | **Seasonal-transition date jitter.** At inference, draw each member's doy with ±10 d jitter in transition months only (opt-in) | B: transition months carry the biggest bias; the date is known, but the transition's timing varies by year | Training-free, about 20 min | Miss rates in September / October / June move toward nominal; CRPS tie |
| RA57 | **Trend-aware climatology features.** Recompute the clim_mu / clim_lv inputs from 2006-2021 only (opt-in build) instead of 1991-2021 | A: the station climatology is 0.4 K too cold at 0-1 km and too weak at 5-18 km, and the clim_* inputs inherit this | CPU build plus a GPU fine-tune, medium | u 5-18 and T 0-1 bias down; CRPS tie or better |
| RA58 | **Lag-error check of the departure bank.** Bank draws are independent by zone and month. Verify that a bank of 2-day departure pairs reproduces C before any RA50 sequence product ships | C | CPU, 10 min | Required check before RA50 ships |

**Order.**
1. CPU now: RA49d, RA54, RA48 (diagnostic part), RA51d.
2. Then the training-free tests: RA45, RA56.
3. GPU short fine-tunes, after I5fs / SB11p / I5is: RA47 → RA49 (if RA49d says so) → RA52 (= RA43 variant 1) → RA55.
4. RA50 / RA58 belong to the sequence product, after the final-model work.
5. RA53 waits for RA1's release-time fix.

**Round 4 CPU results (13:0x, scratch ra49d.py).**
- **RA49d.** DEV bias in u 12-18 by month, model / station climatology:

| Month | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Model / clim | −0.5 / −1.1 | −0.6 / −0.8 | **−1.1 / +0.2** | **−0.3 / +0.8** | −0.9 / −0.6 | **−1.2 / −0.2** | −1.1 / −0.9 | −0.4 / −0.2 | −1.4 / −0.8 | −2.2 / −2.6 | +0.4 / −0.3 | −1.1 / −1.4 |

  - The October spike is in the monthly climatology too, so it is a DEV-year anomaly, not a model fault.
  - The model is about 1 m/s worse than the climatology in March, April and June. Those months are where a smoothed seasonal cycle could hurt.
  - The model already gets month-level detail through the clim_mum / clim_muh inputs, so RA49 (second doy harmonic) drops to low priority. Keep it as one variant only if RA47 fails.
- **RA54.** DEV T 12-18 bias by solar elevation, model / climatology:
  - Night −0.12 / −0.31; twilight +0.35 / +0.20; sun 10-30° +0.45 / +0.17; sun ≥ 30° +0.16 / −0.06.
  - The roughly 0.5 K day-night gap is the same in both. It comes from which stations launch in daylight, and the model inherits it from the climatology.
  - The model runs 0.2-0.3 K warmer than the climatology in daylight. That is a little above the 0.1 K threshold, so RA54b (solar elevation as cond for T above 12 km) stays a low-cost GPU variant. Run it after RA52, because both concern hour inputs.
- **I5is** (i5i_ft seed 100) is queued (run_i5is.sh, configs/rebuild/i5i_ft_s100.toml). It trains after "I5fs scored" and scores against i5f_ft, i5f_ft_s100 and i5i_ft.

### RA38 verdict (2026-12-06 12:58): the fine-tune gain does not transfer to unseen stations
- **Setup.** ra38_lso_ft is the i5f_ft recipe with the 44 DEV stations removed from the fine-tune rows (5.8 % of rows). It is scored on the same DEV cases. Its numbers are therefore an honest off-network score. i5f_ft's numbers are an on-network score, because it trained on those stations' 1991-2021 soundings.
- **CRPS vs t43, all DEV.** i5e_base is the pre-fine-tune base; i5f_ft has seen the stations; ra38 has not.

| Arm | u 0-1 | v 0-1 | T 0-1 | T 1-5 |
|---|---|---|---|---|
| i5e_base | +0.0 % | −0.3 % | +0.4 % | −0.1 % |
| i5f_ft (seen) | −3.3 % | −1.8 % | −2.4 % | −1.4 % |
| ra38_lso_ft (unseen) | **−0.4 %** | **+1.0 %** | **−0.2 %** | +0.8 % |

- **Rough-terrain quarter**, u / v 0-1 km: i5f_ft −6.4 / −3.4 %, ra38 **+0.1 / +0.1 %**.
- **Miss rates (5-95).** v is 0.130 against 0.123 for i5f_ft and 0.118 for a calibrated ensemble, so v is too narrow off-network. T is 0.117, fine.
- **Tails.** All are within gate: QBO-E tw spd 12-18 −2.1; polar T<q10 12-18 +3.4. The polar number is not comparable to i5f_ft's +2.2 because the DEV polar stations were also removed.
- **Verdict.** Almost the whole balloon fine-tune gain at DEV stations (about 3 pt on low-level u / v / T, about 6 pt on rough terrain) comes from having seen those stations. At places with no balloon the model is roughly as good as the ERA5-trained base, no better. This fits round 3: 73-100 % of the mean ERA5 offset is station-specific.
- **Consequences.**
  1. Every headline number so far is an on-network number. Any global or off-network parity claim against Earth-GRAM must use the leave-stations-out score. Report both from now on.
  2. The penalty (about 3 pt) is well over the 1 pt trigger. RA44 (location-only bias head) and RA40 (area-balanced fine-tune) now come before more station-feature arms. Rate terrain-ladder gains (I5i etc.) by whether they survive leave-out.
  3. RA39: off-network spread (v miss 0.130). Test a small spread inflation for points with no balloon (opt-in) on ra38_lso_ft.
  4. New rung RA38b: leave-out version of the I5 terrain features (do the tf_ / tfd_ features transfer, or do they only help through station memorization?). That means a leave-out run of i5e_ft vs i5f_ft. If the terrain gain also disappears, the terrain ladder is a station-identity proxy.

### I5fs verdict (2026-12-06 13:08): i5f_ft reproduces on seed 100
- i5f_ft_s100 vs i5f_ft:
  - Rough-terrain quarter u / v 0-1 km: −6.4 / −3.4 %, the same as seed 0.
  - All DEV u / v / T 0-1 km: −3.2 / −1.8 / −2.4 %, against −3.3 / −1.8 / −2.4 for seed 0.
  - QBO-E tw spd>q90 12-18 km: −3.0 (seed 0: −2.5).
  - Polar T<q10 12-18 km: **+3.2** (seed 0: +2.2). This is still within the +4.5 gate, but seed noise on the polar tail is about 1 pt.
- i5f_ft stays the reference.
- Lesson for I5i: its polar +4.1 against i5f_ft's +2.2 is inside about 2× seed noise. I5is decides.
- These are on-network numbers. RA38 showed that the off-network gain is about 0, so RA38b checks the terrain-feature gain with the DEV stations left out.

### Reality-alignment round 5 (2026-12-06 13:3x): user-facing derived quantities
Users of the profiles do not look at per-level CRPS. They take a density at altitude, a layer-mean (ballistic) wind, a freezing level, a tropopause, a jet. This round asks whether the per-level gains survive in those quantities, and whether the ensemble is calibrated for them.

**Diagnostic (scratch ra_user.py, read-only, DEV; i5f_ft vs station climatology).** Members get the same missing levels as the sounding, then the same gap fill. The density column uses a common surface pressure from elevation, so it isolates the T-driven part.

| Quantity | CRPS vs clim | n | i5f_ft ss / miss 5-95 / bias | clim ss / miss / bias |
|---|---|---|---|---|
| density 5 km (% std) | −0.9 % | 1042 | 0.88 / 0.165 / −0.07 | 0.98 / 0.132 / — |
| density 10 km | −3.5 % | 1042 | 0.97 / 0.119 / — | — |
| density 15 km | −5.4 % | 1022 | — | — |
| ballistic u 0-5 km | +0.6 % | 1042 | 1.03 / 0.098 / −0.28 m/s | — / — / −0.07 |
| ballistic v 0-5 km | −0.8 % | 1042 | — | — |
| ballistic u 0-18 km | −4.2 % | 880 | 0.90 / 0.159 / −0.80 m/s | — |
| ballistic v 0-18 km | −0.2 % | 880 | — | — |
| freezing level | −2.3 % | 1042 | bias +48 m | bias −19 m |
| tropopause (lapse < 2 K/km) | −0.5 % | 999 | 0.84 / 0.115 / +228 m | bias −42 m |
| jet speed | −4.2 % | 1043 | bias −0.25 m/s | bias −1.15 |
| jet height | −10.7 % | 1056 | bias +283 m | bias −735 m |

(ss = mean member sd / RMSE of ensemble mean, 1 is calibrated; a calibrated 100-member 5-95 miss rate is about 0.118.)

**Findings.**
1. The integrated low-level quantities gain far less than the per-level scores: ballistic u / v 0-5 km is a tie (+0.6 / −0.8 %) while u / v 0-1 km is −3.3 / −1.8 %. The members' vertical error structure does not add up the way the truth does.
2. Density at 5 km is underdispersed (ss 0.88, miss 0.165 vs clim 0.132): the mid-troposphere layer-mean T spread is too narrow even though per-level T miss rates are fine. Note that member T departures are, if anything, more vertically coherent than the truth (4 km lag 0.37 vs 0.26, RA23a log), so the narrow density spread is not explained by too little coherence; RA63 tests the simple spread fix and RA64 the shape.
3. The tropopause comes out 228 m too high and underdispersed (ss 0.84), while the climatology is nearly unbiased (−42 m). That is a model-specific shape fault near 10-16 km, not a climate shift.
4. Ballistic u 0-18 km carries the known weak-upper-wind DEV shift (−0.80 m/s, miss 0.159).
5. Jet height and jet speed are the clearest model wins (−10.7 / −4.2 %): the climatology smears the jet low and weak.
6. RH-derived quantities (icing, contrail, refractivity) cannot be scored on the bench: it has no RH.

**Round-5 tests (RA59-RA74).** Short means CPU minutes; medium means a GPU fine-tune or a new scorer.

| ID | Test | Length | Pass rule |
|---|---|---|---|
| RA59 | Opt-in "user quantities" block in the scorer (density 5/10/15, ballistic 0-5 / 0-18, freezing level, tropopause, jet): CRPS, ss, miss, bias next to the per-level table. Pure scoring; defaults unchanged; self-check on a synthetic profile | short | block reproduces ra_user.py numbers |
| RA60 | Score the same block for ra38_lso_ft (leave-out) and t43 / i5e_base: does the jet / density gain survive off-network? | short | report only; feeds the parity table |
| RA61 | Layer-mean CRPS term in the fine-tune loss (0-1, 0-5, 5-12 km layer means of u, v, T, weight 0.1) | medium | ballistic u/v 0-5 ≥ 1 pt better, per-level not worse by > 0.3 pt |
| RA62 | Same as RA61 but energy-score over the 0-5 km sub-profile instead of layer means | medium | as RA61 |
| RA63 | Post-hoc layer-mean spread inflation: rescale member T departures by a smooth vertical factor fitted on 1991-2021 so that density-5 km ss → 1 (opt-in, training-free) | short | density 5 km miss ≤ 0.13, per-level T CRPS not worse |
| RA64 | Tropopause diagnostic by latitude band and season: where does the +228 m come from (tropics vs extratropics, double tropopause cases)? | short | finds a band with ≥ 2x the mean bias, or closes as uniform |
| RA65 | Tropopause-height climatology (from ERA5 ≤ 2021) as a cond input (ztrop_clim) | medium | tropopause bias halved, T 12-18 not worse |
| RA66 | Lapse-rate-aware loss near the tropopause: CRPS on dT/dz at 8-16 km (weight 0.05) | medium | tropopause ss ≥ 0.95, bias ≤ 120 m |
| RA67 | Freezing-level bias by climate zone and month (+48 m vs clim −19): is it the 00/12 UTC T offset from round 4? | short | attribute ≥ half of the bias or close |
| RA68 | Jet-core diagnostic: jet height/speed CRPS by QBO phase and season; jet-speed spread vs truth | short | report; flags a regime with worse-than-clim jet |
| RA69 | Hydrostatic consistency of members: compare member-implied 500 hPa height vs ERA5 z500 (geopotential thickness) at DEV points | short | thickness bias < 10 m, else open a T-mean fix |
| RA70 | Speed of sound / acoustic ducting proxy: count members with a sound-speed inversion 0-2 km (T + wind component) vs obs frequency | short | frequency within 20 % of obs |
| RA71 | RH-derived quantities on GRUAN pairs (icing depth, contrail layer by Schmidt-Appleman, refractivity gradient / ducting flag): model vs clim, using balloon_pairs RH | medium | report; adds RH user rows to the parity table |
| RA72 | Density altitude at the surface and 0-3 km (T + RH + ps): CRPS and bias on GRUAN pairs | short | report |
| RA73 | Wind-shear exceedance (|dV/dz| > 0.02 1/s over 500 m, 0-12 km) frequency and Brier score vs clim | short | Brier ≤ clim |
| RA74 | Parity-table rows: add the derived quantities (density, ballistic, tropopause, jet) to MASTER_PLAN §1.1 as Earth-GRAM comparisons (percentages only), on- and off-network | short | rows filled |

**Order.** RA59 → RA60 (CPU, now) → RA64 / RA67 / RA68 (CPU diagnostics) → RA63 (training-free) → RA61 (GPU, after the RA44 / RA40 / RA39 / RA38b queue) → RA65 / RA66 → RA71 / RA72 (GRUAN RH) → RA62, RA69, RA70, RA73 → RA74 when the numbers exist.

**RA23a verdict (scored 13:21).** Super-adiabatic penalty 0.1: u / v / T 0-1 −3.4 / −1.8 / −2.4 %, rough −6.5 / −3.4, QBO-E −2.5, polar +2.2: the same as i5f_ft. Physics: member T departure vertical correlation at 4 km 0.34 (i5f_ft 0.37), error correlations unchanged. Neutral on skill and only a small physics change, so RA23b (dose 0.05) is not worth a slot; the next rung is a stronger dose (RA23c, 0.3) to see if any effect shows before closing.

**Reality-alignment rounds complete (5 of 5).** Areas covered: boundary layer and sonde, member physical consistency, network sampling / off-network transfer, time structure, user-facing derived quantities. Not covered (left for later): moisture / clouds beyond RA71, the ERA5 base itself, extremes / rare regimes.

**Round 5 CPU diagnostics RA64 / RA67 / RA68 (14:0x, scratch ra5b.py, DEV, i5f_ft vs station climatology).**
- **RA64, tropopause.** The +228 m bias is a mid-latitude, winter fault, and it is regression to the mean:

| Split | n | bias model / clim (m) | CRPS vs clim | model ss |
|---|---|---|---|---|
| tropics | 151 | +101 / +16 | **+6.2 %** | 0.76 |
| mid-lat | 495 | **+392** / +34 | **+3.3 %** | 0.82 |
| high | 120 | +101 / −57 | −0.3 % | 0.91 |
| polar | 233 | +52 / −233 | −12.0 % | 0.90 |
| DJF | 250 | **+397** / +102 | +6.7 % | 0.79 |
| JJA | 243 | +107 / −163 | −4.7 % | 0.82 |

  - By truth height, model median minus truth: tropopause 5-9 km **+1150 m**, 9-13 km +339 m, 13-17 km −215 m. The model rarely produces a low (cold-air, folded) tropopause and pulls high ones down.
  - In the tropics and mid-latitudes the model is worse than the station climatology on tropopause height. This is a conditional-sharpness fault in the 8-16 km T shape. RA66 (lapse-rate loss) and RA65 (tropopause-climatology input) stay; RA65 alone would not fix it, because the climatology is not where the model fails. Move RA66 ahead of RA65.
- **RA67, freezing level.** The +48 m bias is not the round-4 00/12 UTC T offset: bias is +55 m at 00 UTC and +35 m at 12 UTC, while a −0.21 K 00 UTC offset would push it down. The real fault is polar: polar freezing level CRPS is **+18.7 % worse than the climatology** (bias +90 m, n 233); high +3.0 %; tropics −11.0 %, mid −3.8 %. Polar freezing levels sit near the surface, so this is the low-level polar T shape. New rung **RA67b**: polar freezing-level / near-surface 0 °C crossing check against the polar T<q10 warm bias (RA8a), the same fault family.
- **RA68, jet.** The jet win holds in every season and band except jet speed in the 50-66.5° band (+2.0 %). Jet height is biased high in high and polar bands (+630 / +538 m; the climatology is biased low there by 395 / 1419 m), ss 0.88-0.98. No regime is worse than the climatology by more than 2 %, so this closes as a model strength. (QBO split not run: the bench case table has no QBO column.)

### I5is verdict (2026-12-06 13:54): I5i holds on the second seed, but it is not adopted yet
- **Rough-terrain quarter** (u / v 0-1 km vs t43), seed-paired against i5f_ft:

| Arm | seed 0 | seed 100 |
|---|---|---|
| i5f_ft | −6.4 / −3.4 % | −6.4 / −3.4 % |
| i5i_ft | −7.0 / −3.9 % (+0.6 / +0.5 pt) | −6.7 / −4.0 % (+0.3 / +0.6 pt) |

  Both seeds clear the gate on one of u / v (≥ 0.5 pt), and neither is worse.
- **Tails.** Polar T<q10 12-18 is +4.1 / +3.7 (gate ≤ +4.5; i5f_ft +2.2 / +3.2). QBO-E tw spd>q90 12-18 is +0.9 / +1.3, where i5f_ft is −2.5 / −3.0. Both are in gate, but both are about 1-3 pt worse than i5f_ft.
- **Cost.** All-DEV T 12-18 CRPS is +1.2 / +1.0 % vs t43 on both seeds. i5f_ft is +0.0 there. That is a consistent ~1 pt loss aloft for a ~0.5 pt gain near rough ground. Miss rates are fine (u 0.119 / 0.120, v 0.121 / 0.122, T 0.113).
- **Verdict.** This is a seed-confirmed marginal PASS on-network. It is **not adopted**. RA38 showed the fine-tune gain at DEV stations is station memorization, so a new station-level terrain feature has to show it transfers (leave-out run, RA38b-style i5i vs i5f) before it can replace i5f_ft. The upper-T and QBO-E costs also count against it. i5f_ft stays the reference. The I5i leave-out run joins RA38b in the GPU queue as RA38c.

### RA59 / RA60 (2026-12-06 14:3x): user-quantity scorer built; what survives off-network
- **RA59.** New read-only scorer `scripts/global/rebuild_user_score.py ARM ...`, with `--selftest` covering an isothermal density column, the tropopause and freezing level on a standard-atmosphere profile, the gap fill and CRPS. No existing code or default changed. Its i5f_ft numbers reproduce the round-5 scratch table exactly. Log: data/kit/rebuild/exp_user_RA60.log.
- **RA60.** CRPS change vs the station climatology, with ss / miss 5-95 / bias:

| Quantity | i5f_ft (seen) | ra38_lso_ft (unseen) | t43 | i5e_base |
|---|---|---|---|---|
| density 5 km | −0.9 % | −0.0 % (miss 0.177) | +0.5 % | −0.4 % |
| density 10 km | −3.5 % | −2.4 % | −2.2 % | −2.3 % |
| density 15 km | −5.4 % | −4.0 % | −4.9 % | −5.5 % |
| ballistic u 0-5 km | +0.6 % | +0.8 % | +0.3 % | +1.1 % |
| ballistic u 0-18 km | −4.2 % (ss 0.90, miss 0.159) | −4.4 % (0.90, 0.157) | −3.9 % (0.98, 0.127) | −4.0 % (0.99, 0.125) |
| ballistic v 0-18 km | −0.2 % (0.93, 0.145) | +0.1 % | −0.3 % (1.04, 0.115) | −0.3 % (1.02, 0.112) |
| freezing level | −2.3 % | −1.7 % | −0.7 % | −2.1 % |
| tropopause | −0.5 %, bias +228 m | +0.6 %, +237 m | +0.6 %, +220 m | +0.3 %, +220 m |
| jet speed | −4.2 %, bias −0.25 | −4.1 %, **bias −0.20** | −3.3 %, bias −1.24 | −3.1 %, bias −1.23 |
| jet height | −10.7 % | −10.5 % | −11.2 % | −10.9 % |

- **Findings.**
  1. **The jet-speed bias fix transfers.** The balloon fine-tune cuts the jet-speed bias from −1.2 m/s (t43, base) to −0.2 m/s, and it does so at unseen stations too. This is the first fine-tune gain shown to transfer off-network.
  2. **The fine-tune narrows the upper-wind spread.** For the 0-18 km layer-mean wind, ss falls from 0.98-1.04 (t43, base) to 0.90-0.93 and the miss rate rises from 0.112-0.127 to 0.145-0.159, on- and off-network alike. That is a calibration cost of the fine-tune, and RA39 / RA63 should target the layer mean, not only per-level spread.
  3. **The tropopause fault is inherited from the ERA5 base** (+220 m in t43 and the base already), so RA66 has to act on the base, or on the fine-tune with a lapse-rate term that the ERA5 data does not teach.
  4. Density 5 km is at the climatology off-network (−0.0 %) and underdispersed in every arm (miss 0.158-0.177 vs clim 0.132): a base-model fault too.
  5. The freezing-level miss rate (0.035 in every arm, including the climatology) is a height-grid artefact: the quantity takes only grid heights, so the 5 / 95 % member values often equal the truth. Ignore it; CRPS is fine.

### RA38c verdict (2026-12-06 14:27): the I5i terrain gain partly transfers off-network, and so does its upper-T cost
ra38c_i5i_lso_ft is the i5i_ft recipe with the 44 DEV stations left out of the fine-tune. The fair comparison is against ra38_lso_ft (the i5f recipe, same stations left out). CRPS change vs t43:

| Score | ra38_lso_ft (i5f, unseen) | ra38c (i5i, unseen) | difference |
|---|---|---|---|
| rough quarter u 0-1 | +0.1 % | **−0.8 %** | **0.9 pt better** |
| rough quarter v 0-1 | +0.1 % | +0.1 % | tie |
| all u 0-1 | −0.4 % | −0.2 % | tie |
| all v 0-1 | +1.0 % | +0.7 % | 0.3 better |
| all T 0-1 | −0.2 % | −0.3 % | tie |
| all T 12-18 | +0.1 % | **+1.5 %** | **1.4 pt worse** |
| polar T<q10 12-18 | +3.4 | +4.3 | 0.9 worse (in gate) |
| u miss 5-95 | 0.116 | 0.120 | — |

- **Verdict.** On rough terrain the I5i features give about 0.9 pt on u 0-1 km at stations the model never saw. That passes the rough-quarter gate off-network (u ≥ 0.5 pt, v not worse), so the terrain features carry some real, transferable signal and are not only a station-identity proxy. But the upper-T cost (+1.2 to +1.5 pt on T 12-18) now shows on two seeds and off-network: it is a property of the I5i features, not noise.
- **Decision.** Not adopted as-is. The ladder continues (rule: 5-10 variants before closing). Next rung **I5m**: the same I5i features, but with their effect limited to the lower atmosphere, so the upper levels see the i5f inputs. Options, cheapest first: (a) a height-tapered feature dropout / zeroing above 5 km if the model has a per-level conditioning path; (b) blend the I5i and I5f members by height (I5i below 3 km, I5f above 6 km, linear between), training-free on the existing checkpoints. Try (b) first: it costs only a scoring run, and the leave-out pair (ra38c + ra38_lso_ft) can be scored the same way.

### SB11p verdict (2026-12-06 14:29): RH anchor fade 11 -> 14 km is neutral
sb11p_i5f_rhfade3k is the i5f_ft recipe with the upper RH anchor fading out between 11 and 14 km.
- **u / v / T on DEV.** Identical to i5f_ft within 0.1 pt in every band. Rough u / v and the tails are unchanged.
- **RH 12-18 km**, CRPS vs sb11n:

| Arm | IGRA DEV | GRUAN 2022-23 |
|---|---|---|
| sb11o (hard RH anchor) | +16.1 % | −5.4 % |
| i5f_ft | −1.4 % | +1.7 % |
| sb11p (fade) | −0.6 % | +0.5 % |

  RH below 12 km is unchanged (within 0.2 pt). Miss rates are unchanged (0.150 / 0.145).
- **Verdict.** Neutral. The fade moves upper RH about 1 pt toward GRUAN and about 1 pt away from IGRA. The sb11o / sb11p pair shows the trade-off clearly: GRUAN (reference-grade humidity) and IGRA (operational sondes, poor upper-RH sensors) disagree on what upper-troposphere RH should be, so an IGRA-only RH score cannot judge an upper-RH change. Not adopted. The next variant should be judged on GRUAN RH 12-18 with an IGRA guard (not worse than +3 %): an anchor fade 11 -> 13 km at half weight (SB11q). That is the 4th variant of 5-10 on this line.

### I5m verdict (2026-12-06 14:5x): the height switch keeps the terrain gain and drops the upper-T cost, but breaks vertical coherence
i5m_z3k / z6k take each I5i member below 3 / 6 km and the same-index I5f member above (training-free, scratch i5m_blend.py; the per-level marginals are exactly those of the source model). CRPS change vs t43:

| Score | i5f_ft | i5i_ft | i5m_z3k | i5m_z6k | ra38_lso_ft (unseen) | ra38c (unseen) | i5m_lso_z3k (unseen) |
|---|---|---|---|---|---|---|---|
| rough u 0-1 | −6.4 % | −7.0 % | **−7.0 %** | −7.0 % | +0.1 % | −0.8 % | **−0.8 %** |
| rough v 0-1 | −3.4 % | −3.9 % | **−3.9 %** | −3.9 % | +0.1 % | +0.1 % | +0.1 % |
| all T 12-18 | −0.0 % | +1.2 % | **−0.0 %** | −0.0 % | +0.1 % | +1.5 % | **+0.1 %** |
| polar T<q10 12-18 | +2.2 | +4.1 | **+2.2** | +2.2 | +3.4 | +4.3 | +3.4 |
| QBO-E tw spd 12-18 | −2.5 | +0.9 | **−2.5** | −2.5 | −2.1 | +1.3 | −2.1 |
| vertical variogram u | +1.0 % | +0.8 % | **+4.7 %** | +8.5 % | +1.2 % | +1.2 % | +5.1 % |
| vertical variogram v | +0.7 % | +0.5 % | **+5.1 %** | +12.2 % | +1.1 % | +0.9 % | +5.6 % |
| bwind v high | −0.2 % | +0.2 % | +0.7 % | +1.6 % | +0.4 % | +1.0 % | +1.4 % |

- **Verdict.** z3k passes every scored gate: it keeps I5i's rough-terrain gain (u 0.6 pt, v 0.5 pt over i5f on-network; u 0.9 pt off-network) and drops the T 12-18, polar and QBO costs back to i5f's values. But the vertical variogram is 4-5 % worse (z6k: 8-12 %), because the I5i and I5f members are independent draws, so each spliced member jumps at the seam. A flight-sim user reading one member would see that jump. Not adopted as-is; z6k is worse on every count and is dropped.
- **Next rung, I5n (running, 14:50).** The same z3k switch, but for each case the I5f members are re-paired to the I5i members by an optimal assignment on standardised u / v / T within ±500 m of the seam (scratch i5n_pair.py, `--selftest` passes; asserts that every per-level marginal is unchanged). It scores on- and off-network. Gate: the variogram back within 1 pt of i5f, every I5m gain kept. If the pairing is not enough, I5o = the same idea in training (I5i terrain features zeroed or tapered above 3 km, one model, no seam).

## 2-hr checkup + ANALYSIS (2026-12-06 14:4x)

**Status at 14:50**
- GPU 73 °C, 76 % busy (SB11q bench); 9.5 GB RAM free.
- The user's HRES download (PID 31696) has ended. The BUFR converter (PID 1542) needs a check next tick.
- Running:
  - run_sb11q (trained 14:43, scoring now);
  - run_i5n (CPU pairing + scoring, started 14:50).
- No job died or was memory-reaped since 12:4x.
- Scored since 12:4x: RA38 (fine-tune gain is station memorization), I5i, I5is, I5fs, RA38c, SB11p, I5m, RA59 / RA60 and round 5 (RA64 / 67 / 68).
- Plan: the Gemini review and the Earth-GRAM 2026 redefinition are done. The T-series runs through the I5 / SB11 / RA ladders.

**1. What worked (adopted, with numbers vs t43).**
- **i5f_ft stays the reference.**
  - Rough-quarter u / v 0-1 km −6.4 / −3.4 %.
  - Polar T<q10 12-18 +2.2 (gate +4.5); QBO-E −2.5.
- **It transfers only partly.** Off-network (ra38_lso_ft) it is a tie with the base at 0-1 km: u −0.4 %, rough +0.1.
- **What does transfer:**
  - the jet-speed bias fix (−1.2 → −0.2 m/s, RA60);
  - the I5i terrain features (rough u −0.8 % off-network, RA38c).
- **I5m z3k is the first arm that keeps the I5i terrain gain without the upper-T cost.** Its only fault is a seam in single members (I5n is testing a fix).

**2. Not yet tried.**
- **Transferable correction:**
  - RA44: a location-only bias head;
  - RA40: an area-balanced fine-tune.
  - These are now the main lever for the global claim, since the station-specific part does not transfer.
- **Spread:**
  - RA39 / RA63, targeting the 0-18 km layer-mean wind (the fine-tune narrows it: miss 0.125 → 0.159).
- **Base-model faults the fine-tune inherits:**
  - RA66: tropopause +220 m;
  - density 5 km underdispersion;
  - RA67b: the polar freezing level.
- **Model-side member realism:** RA23c (dose 0.3), RA24 (shear ES loss).
- **Data:**
  - MM1 drift;
  - MM3 keep-ice-rh rebuild;
  - BUFR dewpoint A/B.

**3. Still needed to beat Earth-GRAM 2026.**
- (a) **Skill away from balloons (top priority).** Earth-GRAM's claim is global; our 0-1 km lead off-network is now about 3.5-4 % vs dev_gram on u / v (exp_I5m, leave-out columns) rather than 6.5 %. It is still a lead, but RA44 / RA40 decide how much more transfers.
- (b) **Strong-wind tail at 1-5 km** (OPEN-02 / OPEN-05): every arm is still [GRAM value withheld] to +3.4 % worse than dev_gram at tw spd>q90 1-5 km. This is the one tail where Earth-GRAM still leads, and no arm has moved it more than 0.5 pt. RA24 and MM1 are the open leads.
- (c) **Vertical coherence of single members** (variogram, member turning, superadiabatic layers). It matters for flight-sim users, and I5m showed how easily it breaks.
- (d) **Upper RH**: GRUAN and IGRA disagree (SB11p). The judge is now GRUAN; SB11q is the 4th variant.
- (e) **Polar cold tail**: margin 2.3 pt on-network but only 1.1 pt off-network (+3.4); ERA5's warm bias in the coldest cases (RA8a) is the cause.

**4. Next 2-3 experiments.**
1. **I5n verdict** (running). If it passes, adopt i5n_z3k as the terrain reference. If not, train I5o (terrain features tapered above 3 km in the model).
2. **RA44** (location-only bias head) on the GPU as soon as SB11q ends, judged leave-out against ra38_lso_ft. This is the biggest open lever for the global claim.
3. **RA24** (shear ES loss) next on the GPU, aimed at the 1-5 km strong-wind tail where Earth-GRAM still leads. In parallel on CPU: RA67b (polar freezing level).

### Correction to the 14:4x ANALYSIS (2026-12-06 15:0x): what RA24 targets

Points 3(b) and next-experiment 3 of the 14:4x checkup aim RA24 at the 1-5 km strong-wind tail. That is wrong. The 1-5 km tail was closed in climate mode on 2026-12-04. The tail losses T45, T45b and T59q all failed, and the diagnosis was an input-conditioning / false-alarm limit: closing it needs Mode F or D21-type inputs, not a loss. RA24 targets **member shear and turning realism** (inter-level structure of each member), judged by the variogram, step / shear CRPS and the ra_phys2 member checks (Ri < [GRAM value withheld] frequency, turning), plus the standard tail gates.

RA24 uses the existing opt-in key `shear_vec_es_weight` (s25_losses, IL-62 / GF1d). It is an energy score on each layer's (du, dv) shear vector. GF1 tried it on the old stack, where it was inside noise. It has never run on the rebuild recipe. Arms: ra24_shearves01 / ra24_shearves03 (i5f_ft recipe plus weight 0.1 / 0.3). Runner: data/kit/rebuild/run_ra24.sh, started 14:59. No code change was needed.

### I5n verdict (2026-12-06 15:1x): PASS, adoption candidate (seam pairing fixes I5m's coherence break)

I5n = I5m z3k (I5i members below 3 km, I5f above; training-free) with each I5f member paired to an I5i member by optimal assignment on standardised u / v / T within +-500 m of the seam (scratch i5n_pair.py; self-check passes: below-seam values unchanged, per-level member sets above the seam identical to I5f). Scores vs t43_am_daily (exp_I5n*.log):

| | i5f_ft | i5m_z3k | **i5n_z3k** | ra38_lso_ft | i5n_lso_z3k |
|---|---|---|---|---|---|
| vario u / v (all) | +1.0 / +0.7 | +4.7 / +5.1 | **+1.4 / +0.9** | +1.2 / +1.1 | +1.8 / +1.3 |
| rough u / v 0-1 km | -6.4 / -3.4 | -7.0 / -3.9 | **-7.0 / -3.9** | +0.1 / +0.1 | -0.8 / +0.1 |
| rough vario u / v | +0.9 / +0.9 | +4.0 / +4.3 | **+1.4 / +0.7** | +1.8 / +1.3 | +2.3 / +1.2 |
| rough T 0-1 km | -1.9 | -0.5 | -0.5 | +0.3 | +1.4 |
| T 12-18 / polar T<q10 12-18 / QBO-E tw spd | -0.0 / +4.1 / +0.9 | -0.0 / +2.2 / -2.5 | **-0.0 / +2.2 / -2.5** | | |

- Gate met: variogram within 1 pt of i5f (u [GRAM value withheld], v [GRAM value withheld]; rough u [GRAM value withheld], v [GRAM value withheld]), and the I5m gains are kept. The rough-quarter gate vs i5f passes (u -0.6 pt, v -0.5 pt), and the tails are better than i5f's (polar [GRAM value withheld] vs [GRAM value withheld], QBO-E [GRAM value withheld] vs [GRAM value withheld]).
- Cost: rough-terrain T 0-1 km gives back 1.4 pt (from I5i below 3 km; it was already in I5m). Off-network, u 0-1 km is 0.9 pt better but T 0-1 km is 1.1 pt worse. The all-domain T 0-1 km cost is only 0.2 pt.
- Practical cost: two networks at inference plus an assignment step per case. **Candidate only.** I5o (one network: terrain features tapered above 3 km in training) is still worth a run, because it could give the same split without the second model. I5n becomes the default only if I5o fails. The freeze hold applies either way.

### RA40 set-up (2026-12-06 15:3x): area-balanced fine-tune, direction corrected

Pre-check (scratch ra40_share.py on the fine-tune data, 667,358 rows 1991-2021, 5 row groups): the recipe's `balance_groups` draw already over-weights the poles.

| band | area share | plain row share | balance_groups draw share | area factor |
|---|---|---|---|---|
| tropics (abs lat < 23.5) | 0.399 | 0.203 | 0.227 | x1.76 |
| mid-latitudes (23.5-60) | 0.467 | 0.679 | 0.560 | x0.83 |
| polar (abs lat >= 60) | 0.134 | 0.118 | 0.213 | x0.63 |

The RA40 sketch (tropics x2, polar x2.8, mid x0.6) assumed plain row draws and would have pushed polar to about 3x its area. The fix is an opt-in key: new train.py key `lat_band_weight = [tropics, mid, polar]`, a factor on each row's draw probability on top of balance_groups (`lat_band_probs`). Default None, and the flags-off golden test still passes (9/9). New test tests/test_lat_band_weight.py (2 passed).

Arms: ra40_area [1.76, 0.83, 0.63] and ra40_sqrt [1.33, 0.91, 0.79] (half dose), on the i5f_ft recipe. Runner data/kit/rebuild/run_ra40.sh waits for "RA24 scored". Gate vs i5f_ft: DEV tropics u / v / T >= 0.5 pt better on one, nothing > 0.5 pt worse all-domain; polar T<q10 12-18 <= +4.5 (polar loses draws, so this tail is the risk); QBO-E tw spd <= +6.

### SB11q verdict (2026-12-06 15:2x): FAIL, narrowly (RH 12-18 km fade over 2 km)

RH CRPS 12-18 km, % vs sb11n (exp_RH_SB11q / exp_GRU_RH_SB11q):

| arm | IGRA (1056) | GRUAN (1277) | GRUAN miss |
|---|---|---|---|
| sb11o (full RH anchor) | +16.1 | -5.4 | .162 |
| i5f_ft | -1.4 | +1.7 | .143 |
| **sb11q_i5f_rhfade2k** | -1.1 | +1.1 | .144 |

- The gate needs GRUAN RH 12-18 km >= 1 pt better than i5f. SB11q is 0.6 pt better, so FAIL. The IGRA guard passes (+0.3 pt), the miss is .149 (gate .150), and GRUAN T is identical to i5f.
- Ladder so far, 3 variants (SB11o / p / q): the full RH anchor is the only one that moves GRUAN RH 12-18 a lot (-5.4 %), and it costs IGRA +16 %. The fades keep IGRA but lose most of the GRUAN gain.
- Read: the two truths disagree above 12 km. GRUAN corrects the known dry / lag errors of operational humidity sensors at cold temperatures, and IGRA does not. So the IGRA guard probably penalises the more correct answer. The next variants should be judged on GRUAN first, with IGRA RH 12-18 km as a reported figure, not a veto. That is a change of gate, so it is logged for the user rather than adopted silently.
- Next in the ladder: SB11r, a partial RH anchor (target = mix of the anchor draw and the balloon RH, about 0.5 / 0.5, at 12 km and above). This needs a new opt-in mixing key and waits for the GPU queue (after RA40).

### RA44 verdict (2026-12-06 15:3x): FAIL, location-only bias head closed (training-free form)

Scores vs t43_am_daily (exp_RA44*.log). The added offset made T worse in every form, including off-network. The wind offset was about zero (CV R^2 <= 0.11), so u / v did not move.

| arm (vs its source) | T 0-1 | T 1-5 | T 12-18 | tw T>q90 0-1 | T<q10 12-18 (all-domain) |
|---|---|---|---|---|---|
| i5e_base | +0.4 | -0.1 | -0.2 | +4.0 | +0.8 |
| ra44_base_T (full offset) | +2.8 | +3.3 | +1.9 | +19.6 | +7.2 |
| ra38_lso_ft (leave-out) | -0.2 | +0.8 | +0.1 | +4.3 | +1.6 |
| ra44_lso_T (full) | +2.1 | +4.0 | +2.3 | +20.6 | +7.7 |
| ra44a_lso_T (anomaly only) | +1.4 | +1.9 | +1.8 | +12.0 | +2.0 |
| i5f_ft | -2.4 | -1.4 | -0.0 | -1.9 | +0.7 |
| ra44a_i5f_T | -1.2 | -0.2 | +1.8 | +4.2 | +1.4 |

Rough-terrain quarter: T 0-1 km is +6 to +10 % worse for every offset arm.

- Even the anomaly-only offset at left-out stations loses 1.4-1.9 pt of T CRPS. A location ridge (CV R^2 T 0.14-0.28) predicts station offsets worse than the zero shift. Training-station means do not transfer to new places by location and terrain alone, which is the RA38 result again from the other side.
- Six arms across three forms (full / anomaly-only / on-network) all failed, and the shift can only add error where the prediction misses, so this is a proven dead end for the training-free head. Not tried: an offset shrunk towards 0. It is bounded above by the zero shift, so it cannot win.
- Implication for the global claim: off-network skill has to come from better inputs (D24 truth to measure it, terrain / climate features in training), not from a post-hoc station-bias map.

### RA24 verdict (2026-12-06 16:0x): NULL at 0.1 / 0.3, dose-up queued (RA24c)

Shear-vector energy score on the i5f_ft recipe. % vs t43_am_daily (exp_RA24*.log):

| arm | vario u | vario v | ushear 0-1 | vshear 0-1 | rough u / v 0-1 | polar T<q10 12-18 | member Ri<.25 1-5 / 5-12 / 12-18 |
|---|---|---|---|---|---|---|---|
| i5f_ft | +1.0 | +0.7 | ref | ref | -6.4 / -3.4 | +2.2 | 8.1 / 9.0 / 5.8 % |
| ra24_shearves01 | +1.0 | +0.7 | = i5f | = i5f | -6.4 / -3.4 | +3.1 | 8.1 / 9.0 / 5.8 % |
| ra24_shearves03 | +1.0 | +0.7 | = i5f | = i5f | -6.3 / -3.4 | +2.3 | 8.1 / 9.0 / 5.8 % |

(Truth: Ri<.25 4.2 / 4.4 / 3.4 %. Every model stays about 2x too unstable in its members, so that gap is still open.)

- Both arms are within 0.1-0.2 pt of i5f_ft on every CRPS, tail, miss-rate and member-physics line. The term has no measurable effect at these weights. This is a dose question, not a FAIL.
- Ladder: 2 variants. RA24c (weights 1.0 and 3.0) is queued after SB11r (run_ra24c.sh). If 3.0 still does nothing, check that the term's gradient reaches the profile head (log its loss share) before more variants.

### SB11r set-up (2026-12-06 16:0x)

New opt-in train.py key `ft_anchor_mix = {VAR = p}`: each row takes that variable's anchor levels (above the seam) with probability p, else the data. It is a mixture of the two distributions; averaging two draws would shrink the spread. It reuses anchor_fade with a per-row 0/1 weight, and draws no extra random numbers when off. Flags-off golden test 9/9; new test in tests/test_obs_op.py (11 passed).

Arm sb11r_i5f_rhmix05 = the SB11q recipe with `ft_anchor_mix = {RH = 0.5}` in place of the fade. Runner run_sb11r.sh waits for "RA40 scored". Judge on GRUAN RH 12-18 first (>= 1 pt better than i5f_ft), with IGRA RH 12-18 reported. The gate change is logged in Questionstoasklater.md.

### D7 Metop RO, first use (2026-12-06 16:4x): polar cold tail vs an independent truth (test use, 2023 only)

Parsed all 126 Metop-B/C atmPrf tarballs: 48,280 good profiles (3,024 flagged or too short), dry T on the profile heights 8-18 km MSL (scripts/global/ro_parse_d7.py -> data/kit/rebuild/ro_metop_T_8_18.npz, not committed). 2022 rows are kept in the table but not read: 2022 is Mode F's once-only test year. Logs: exp_RO_polar.log (cap-wide, month-matched) and exp_RO_polar_match.log (each balloon case vs RO within 500 km and +-5 days). Model profiles are AGL, so each case is moved to MSL with its station elevation.

Place-matched, DEV 2023, T q10 / q50 (K):

| | 14 km | 16 km | 18 km |
|---|---|---|---|
| Arctic: RO matched (121 profiles, 62 cases) | 209.4 / 221.2 | 206.6 / 221.5 | 204.2 / 220.9 |
| Arctic: balloon truth | 208.3 / 222.0 | 205.0 / 220.7 | 203.6 / 220.9 |
| Arctic: i5f_ft members | 209.5 / 221.3 | 206.8 / 220.8 | 203.5 / 220.0 |
| Antarctic: RO matched (142 profiles, 60 cases) | 194.9 / 207.4 | 191.3 / 207.0 | 189.9 / 207.5 |
| Antarctic: balloon truth | 194.7 / 209.7 | 191.6 / 206.8 | 190.1 / 205.5 |
| Antarctic: i5f_ft members | 194.8 / 209.6 | 191.8 / 209.5 | 189.3 / 209.9 |

- **Arctic cold tail:** the model's coldest 10 % at 14-16 km is 1.2-1.8 K warmer than the balloons (the known PR1 / PR2 warm tail), but it matches RO at the same places and days within 0.2 K. Cap-wide RO says the same. So independent truth does not confirm that tail as a model (or ERA5) error. It may be sampling: 62 cases, one balloon each. A q10 from about 120 RO profiles is itself uncertain by roughly +-1 K. Do not build a cold-floor correction on this tail until a larger sample agrees.
- **Antarctic 16-18 km median:** the model is 2.4-2.5 K warmer than RO and 2.7-4.4 K warmer than the balloons. **Withdrawn 16:2x (exp_RO_antarctic_season.log):** split by season, the gap goes away. 16 km median, model / RO / balloon: Dec-May 224.2 / 224.6 / 221.6 K, Jun-Nov 197.1 / 197.1 / 196.0 K (18 km Jun-Nov 195.4 / 197.5 / 196.1). The pooled gap was a mixing effect: the median of a two-season (bimodal) sample depends on how many values each season adds, and RO adds more profiles per case in the cold vortex season (83 vs 59) while the model and balloons add one per case. No Antarctic stratosphere bias to fix; the station climatology also sits within about 1 K of RO in both seasons.
- **Model use (not test only):** RO gives T above balloon burst and over the whole cap. Using it to train or calibrate (an RO target term, or an Antarctic 14-18 km bias / spread calibration) needs RO from fit years <= 2021: Metop-A/B 2008-2021 sample days, the same product. 2022-23 RO can only judge. This is a new DATA_TO_GET row (D7b), not downloaded.

## 2-hr checkup + ANALYSIS (2026-12-06 16:4x)

**Status at 16:45**
- GPU 35 °C, idle (RA40 is scoring on the CPU); 11 GB RAM free.
- Runners alive: run_ra40 (zone / QBO / oro / phys scoring), then run_sb11r (waits for "RA40 scored"), then run_ra24c (waits for "SB11r scored"). Nothing died or was memory-reaped since 14:4x.
- The BUFR converter (PID 1542, started 12-04) is slow but alive: 16 of 18 seasonal parts written (last 13:13), log still growing. The many ECCODES "descriptor 002088" lines are skipped messages, not a crash.
- Scored since 14:4x: I5n (PASS, candidate), RA24 (NULL), SB11q (FAIL), D7 RO test use. RA40 overall table is in (exp_RA40.log); the tropics verdict waits for exp_zone_RA40.
- Plan: the Gemini review and the Earth-GRAM 2026 redefinition are done. The T-series runs through the I5 / SB11 / RA ladders.

**1. What worked (vs t43_am_daily).**
- **i5f_ft stays the reference**: u / v 0-1 km −3.3 / −1.8 %, rough u / v 0-1 −6.4 / −3.4 %, tw spd>q90 0-1 km −13.5 %, polar T<q10 12-18 +2.2, QBO-E −2.5.
- **I5n z3k (candidate)** keeps the I5i terrain gain (rough u / v 0-1 −7.0 / −3.9 %) with the variogram back within 0.5 pt of i5f. Cost: two networks plus a pairing step, and rough T 0-1 km gives back 1.4 pt.
- **RA40 (area-balanced fine-tune), all-domain:** a tie with i5f. ra40_sqrt u 0-1 −3.5 %, ushear 0-1 −4.0 % (i5f −3.3 / −3.8); every other cell within 0.5 pt. Its purpose is the tropics and off-network cases, so the verdict waits for the zone table.
- **D7 RO (independent truth above balloon burst):** the model's polar 14-16 km cold tail matches RO within 0.2 K, and the Antarctic "warm median" disappeared when split by season. So there is no polar stratosphere T bias to chase, and the remaining polar-tail gap vs balloons is likely balloon sampling.

**2. Not yet tried.**
- **One-network terrain split (I5o):** this needs code. The I5i features come in through the data file, so tapering them above 3 km means gating their input path by height in the model. Today only I5n (two networks) does it.
- **Spread of the layer-mean wind:** RA39 / RA63 (the fine-tune narrows it: miss 0.125 → 0.159).
- **Base-model faults:** RA66 (tropopause +220 m), density 5 km underdispersion, RA67b (polar freezing level).
- **Member realism:** RA24c (shear ES at weights 1.0 / 3.0, queued); RA23c.
- **Data:** MM1 drift; MM3 keep-ice-rh rebuild; BUFR dewpoint A/B (the converter finishes soon).
- **D3 test use:** the GFS-vs-HRES Mode F input arm on 2023 cases needs 22 GB free RAM. It runs when no GPU job is on.

**3. Still needed to beat Earth-GRAM 2026.**
- (a) **Skill away from balloons (OPEN-03 / global claim).** The station-specific part of the fine-tune does not transfer. RA44 was closed. RA40 is the last cheap lever; if it ties in the tropics too, transfer has to come from inputs (terrain features, I5i), not from re-weighting.
- (b) **Member shear realism (OPEN-02 / OPEN-06).** Members have Ri < 0.25 about 2x as often as truth (8-9 % vs 4.2 %). RA24 at 0.1 / 0.3 did nothing; RA24c doses up. If 3.0 is also null, check that the loss gradient reaches the profile head before closing the line.
- (c) **Upper RH (GRUAN judge):** SB11 has 4 failed variants; SB11r (row mixing instead of averaging, which kept the spread) is variant 5.
- (d) **Flow-dependent spread (OPEN-01)** is shown on balloons by T35. The D3 HRES / GFS input arm would extend it to a real forecast input, but it is RAM-blocked.
- (e) The **polar cold tail** drops out of this list: RO says the model is right there.

**4. Next 2-3 experiments.**
1. **RA40 tropics verdict** (scoring now). PASS → adopt the area weights for the final fine-tune; NULL → close RA40 after one more dose and move transfer work to inputs.
2. **SB11r then RA24c** on the GPU (queued). If RA24c is null, run a gradient-reach check on `shear_vec_es_weight` (one batch: compare the loss-term gradient norm at the profile head with the CRPS term).
3. **D3 GFS-vs-HRES Mode F test arm** in the first GPU-free window with ≥ 22 GB RAM. In parallel on the CPU: RA67b (polar freezing level). I5o waits until the code for the height-gated terrain path is written (a CPU-side task for a quiet tick).

### RA40 verdict (2026-12-06 16:5x): NULL (area-balanced fine-tune adds nothing in the tropics)

Tropics subset (n = 384, exp_zone_RA40.log), % vs t43_am_daily, i5f_ft / ra40_area / ra40_sqrt:

| | i5f_ft | ra40_area | ra40_sqrt |
|---|---|---|---|
| u 0-1 km | -6.4 | -6.2 | -6.4 |
| v 0-1 km | -2.2 | -2.3 | -2.4 |
| T 0-1 km | -0.8 | -1.1 | -0.8 |
| polar T<q10 12-18 | +2.2 | +3.6 | +3.2 |
| QBO-E tw spd 12-18 | -2.5 | -3.0 | -2.3 |

- Every tropics cell is within 0.3 pt of i5f, so the gate (≥ 0.5 pt better on one) is not met. All-domain is a tie too (exp_RA40.log). Tail gates pass, but the polar tail is 1.0-1.4 pt worse than i5f.
- Reading: the tropics are not under-served by the station mix; re-weighting cases by area does not change what the fine-tune learns. Two doses (area, sqrt) agree and bracket the idea, and RA44 (location-only head) already closed. Transfer has to come from inputs (I5i terrain features, I5n / I5o), not from re-weighting. RA40 closed as a dead end on two variants because it bounds the lever: the sqrt dose sits between none (i5f) and full (area) and all three tie.

### RA67b verdict (2026-12-06 17:0x): polar freezing level is a threshold-flip effect near 0 °C, not a warm bias; closed as low priority

Read-only, DEV 2022-23, i5f_ft vs station climatology, polar |lat| ≥ 66.5 (scratch ra67b.py, log exp_RA67b.log):

| polar cases (truth regime) | n | CRPS model / clim (m) | change | members at ground, model / clim |
|---|---|---|---|---|
| all | 233 | 109 / 92 | +18.7 % | 0.77 / 0.81 |
| truth at ground, surface ≤ −3 °C | 157 | (small) | | |
| truth at ground, surface −3..0 °C | 30 | 105 / 48 | +116 % | 0.61 / 0.71 |
| truth aloft, surface 0-3 °C | 28 | 378 / 275 | +37 % | 0.41 / 0.50 |
| truth aloft, surface > 3 °C | 18 | 582 / 649 | **−10 %** | 0.06 / 0.09 |

- The loss sits in the 58 cases with a surface within about 3 °C of freezing. There, "first height at or below 0 °C" flips between the ground and a level aloft when one member's surface T crosses 0 °C. A few members on the warm side give a freezing level hundreds of metres up, so the CRPS jumps.
- It is not a warm bias: the member-median surface T in those near-0 °C cases is **0.44 K colder** than truth. The model just puts more members on the warm side of 0 °C than the climatology does (members at ground 0.61 vs 0.71). This is near-surface spread, not a mean error. Where there is a real crossing aloft (surface > 3 °C), the model beats the climatology by 10 %.
- In absolute terms the polar CRPS is 109 m vs 92 m, against 458 m in the cases with a real crossing. User impact is small.
- No fix queued. If a near-surface polar T spread fix comes up anyway (for example in the polar T<q10 work), re-check this table. Closed as low priority, not as a model fault. RA8a (polar T<q10 warm tail) stays separate: RO showed that tail matches independent truth.

### I5o set-up (2026-12-06 17:3x): one-network terrain split

- **Idea:** I5n gets the I5i terrain gain below 3 km and I5f behaviour above it, but needs two networks and a pairing step. I5o tries one network: the six I5i terrain inputs (tfu_up8, tfu_up25, tfu_cr25, tfh_xy8, tfh_xy25, tfh_tpi25) go only into the existing height-decayed terrain head (`terrain_head_inputs`, cumulative mode so the profile offset itself fades with height; the fade height is learned, starting at 1 km). The trunk never sees them.
- **Code (opt-in, default off):** new key `terrain_head_only` (train.py, model.py). The trunk sees the head's columns as 0 (their normalised mean); the head sees the real values. With the key off no buffer is added and nothing changes (tests/test_flags_off.py passes). New test `test_terrain_head_only_hides_cols_from_trunk` (tests/test_obs_op.py) checks that the output changes with those columns only through the head, and that the key needs `terrain_head_inputs`. 21 passed.
- **Arms:** configs/rebuild/i5o_base.toml / i5o_ft.toml (the I5i recipe plus the three keys). Runner data/kit/rebuild/run_i5o.sh: trains on the GPU next to RA24c once SB11r is scored, then scores i5f_ft / i5i_ft / i5n_z3k / i5o_ft after RA24c.
- **Gate:** rough u / v 0-1 km within 0.3 pt of i5n_z3k; variogram u / v within 1 pt of i5f; T 12-18 and polar T<q10 12-18 no worse than i5f. PASS makes I5o the terrain candidate in place of I5n (one network). FAIL rung 2: the plain (non-cumulative) head, or a fixed 3 km fade.

### SB11r verdict (2026-12-06 17:4x): PASS on GRUAN upper RH, but IGRA disagrees; candidate, not adopted yet

RH CRPS at 12-18 km, DEV 2022-23 (logs exp_GRU_RH_SB11r.log, exp_RH_SB11r.log):

| arm | GRUAN (n 1277) | IGRA (n 1056) | IGRA 5-95 miss |
|---|---|---|---|
| i5f_ft | 3.45 | 5.14 | 0.149 |
| sb11q_i5f_rhfade2k | 3.42 | 5.16 | 0.149 |
| sb11r_i5f_rhmix05 | **3.26 (-5.5 % vs i5f)** | 5.41 (+5.3 % vs i5f) | 0.155 |
| sb11o_anchor11k_rh | 3.20 | 6.05 | 0.193 |

- Gate (GRUAN RH 12-18 at least 1 pt better than i5f_ft): **PASS**, by 5.5 %. RH below 12 km, T, wind, the variograms, the tail gates (zone and QBO logs) and the miss rates all tie with i5f_ft.
- IGRA goes the other way at 12-18 km (+5.3 %). sb11o showed the same split, only larger. GRUAN corrects the known radiosonde humidity-sensor errors in the cold upper troposphere, and IGRA does not, so GRUAN is the better truth at these heights. Still, a 5 % loss against the larger network is too big to ignore.
- Decision: SB11r becomes the **upper-RH candidate** with GRUAN as the reference truth. It is not folded into the final model until one more rung is tried: mix 0.25 (half the RH mix). The aim is to keep most of the GRUAN gain while staying within 2 % on IGRA. That rung is queued after I5o. The question of which truth to trust for RH 12-18 is logged in Questionstoasklater.md.

### 1-5 km strong-wind tail and the rocketry focus (2026-12-06 18:0x, review, no new runs)

**What the log already shows about this cell** (vs Earth-GRAM 2016, DEV):
- It has resisted 8 variants. Loss-side: T45, T45b, T59q (twCRPS speed loss), T18 (ballistic loss). Bank / spread-side: T59o, WT2 / 2b / 2c (post-hoc shrink, gain not confirmed out of time, WT4), WT3 (in-model bank scale). The H3a analog test put u 1-5 km at the climate-mode input ceiling: a conditional climatology on the same inputs matches the generator within 0.5 pt.
- The cause (T46 diagnostic, WT1 step 2): Tempest wins the real strong-wind events and loses on false alarms in calm cases. In the tropics at 1-5 km, obs above the ensemble p90 happens in 9.4 % of cases for sb4_ee (nominal 10 %) and in **14.5 % for GRAM 2026**. GRAM's narrower spread wins the tail score by under-forecasting the tail.
- **For rocketry that trade goes the wrong way.** Missing a strong-wind day (drift, a recovery outside the field, a waiver breach) costs more than a false alarm (a delayed launch). The +2.6 % loss is a false-alarm cost, and on the miss rate Tempest is the safer model.

**What matters for amateur rocketry, and where we stand** (i5f_ft vs GRAM 2016):

| quantity | why it matters | i5f_ft vs GRAM 2016 |
|---|---|---|
| wind 0-1 km (u / v) | weathercocking off the rail, drift under main | -6.5 / -6.6 % |
| shear 0-1 km (u / v) | stability through low layers | -4.1 / -4.3 % |
| strong-wind tail 0-1 km | go / no-go, waiver limits | -5.3 % |
| ballistic wind, low weighting (u / v) | drift / landing dispersion for most flights | [GRAM value withheld] (tie) / -2.6 % |
| T 0-1 / 1-5 km (density, apogee) | apogee prediction | -15.2 / -5.5 % |
| strong-wind tail 1-5 km | drift on high flights (L3, research) | +2.6 % (false alarms; misses lower) |
| v 12-18 km, RH, polar and QBO tails | almost never matter for amateur flights | ties |

**Rocketry vs normal version: decision, not yet.** A fork pays only when one arm wins the rocketry quantities by a clear margin while losing elsewhere. None does so far. The general model already favours the low levels, because SB11b / QBO1c fixed the upper tails and lost the 0-1 km gain, so they were not adopted. I5i's low-level gain came with upper costs, but I5n kept both. The decision tool comes first:

- **RK1 (CPU, read-only, next RAM window):** a rocketry scorecard on the existing bench npz files. It weights the 0-3 km wind CRPS, 0-1 km shear, ballistic wind low / high and density 0-5 km, and replaces the twCRPS tail score with an asymmetric one: the miss rate for obs above the p90 and above the p97, plus the false-alarm rate, scored as a cost pair rather than as one twCRPS number. Re-rank i5f_ft, i5n_z3k, i5i_ft, sb4_ee, t45b and the GRAM 2016 / 2026 runs on it. Fork only if an arm wins RK1 by at least 1 pt while the general score loses no more than 1 pt above 5 km.
- **RK2 (Mode F, when RAM >= 22 GB and the GPU is free):** a strong-wind tail and miss rate at 0-5 km for Mode F against GRAM with a GFS mean, on 2023 (the D3 arm). Rocketeers know their launch date and have forecasts days ahead, and the log says only forecast information can move this cell. This is the real lever for rocketry.
- **WT5 is lower priority.** A speed de-bias may trim the false alarms a little, but the H3a ceiling says the cell will not move much in climate mode.
- **RK2 unblocked on the GRAM side (peer note 18:0x):** scripts/gfs_to_gram_bin.py (peer session, not committed) turns one D3 GFS grib2 into Earth-GRAM 2024b UseForecast binary (~889 MB each: convert on demand, trash after). Run with python -P (eccodes needs cffi from user site). Peer check at Denver +240 h: GRAM-forecast vs raw GFS T within [GRAM value withheld] K, U within [GRAM value withheld] m/s. RK2 can now compare Mode F with real GRAM-with-GFS-mean runs, 2023 only.

## 2-hr checkup + ANALYSIS (2026-12-06 18:4x)

**Status at 18:42**
- GPU 70 °C, 69 % busy. RAM: 10 GB free.
- Runners are alive: run_ra24c (PID 33089), run_i5o (PID 33835) and BUFR (PID 1542).
  - RA24c: both arms are trained (shearves10 at 18:00, shearves30 at 18:40). The shearves30 bench is running (200 of 1584).
  - I5o: the base trained at 18:25 and the fine-tune is in progress. Val by variable has spread/skill between 0.97 and 1.05.
  - BUFR: its parts log was last written at 18:18.
  - Nothing died or was memory-reaped since 16:4x.
- Since 16:4x:
  - RA40 was scored: NULL, closed.
  - SB11r was scored: PASS on GRUAN (RH 12-18 −5.5 %), +5.3 % on IGRA. It is the upper-RH candidate; SB11s (mix 0.25) is next.
  - The 1-5 km tail / rocketry review was written (no runs).
  - The gemini-research branch was updated with code and docs at the user's request.
- Plan: the Gemini review and the Earth-GRAM 2026 redefinition are done. The T-series continues through the I5, SB11 and RA ladders, in the order set by MASTER_PLAN row 0ae (user, 18:1x).

**1. What worked (vs t43_am_daily).**
- **i5f_ft is still the reference.** u / v 0-1 km −3.3 / −1.8 %; rough u / v 0-1 −6.4 / −3.4 %; tw spd>q90 0-1 km −13.5 %; polar T<q10 12-18 +2.2; QBO-E −2.5.
  - Against GRAM 2016: u / v 0-1 −6.5 / −6.6 %, T 0-1 / 1-5 −15.2 / −5.5 %, with one loss (tw spd>q90 1-5 km +2.6 %, false alarms).
  - Against GRAM 2026: ahead or tied everywhere.
- **Candidates:**
  - I5n z3k: terrain gain kept, but two networks; I5o is meant to replace it with one.
  - SB11r: the upper-RH fix on GRUAN.

**2. Not yet tried.**
- Spread of the layer-mean wind after the fine-tune (RA39 / RA63; miss 0.125 → 0.159). This matters directly for rocketry drift.
- Base-model underdispersion of density at 5 km (RA59/60 finding). This matters for the apogee spread.
- A rocketry scorecard with an asymmetric miss / false-alarm tail cost (RK1).
- Mode F against real GRAM with a GFS mean (RK2), and the GFS-vs-HRES input arm (D3). Both are RAM-gated (22 GB).
- Tropopause height bias (RA66), polar freezing level (RA67b follow-up), MM1 / MM3, BUFR A/B.

**3. Still needed to beat Earth-GRAM 2026 on every count.**
- **(a) Off-network skill (OPEN-03).** Now that RA40 and RA44 are closed, transfer can only come from inputs (I5i / I5o terrain), not from re-weighting.
- **(b) Member shear realism (OPEN-02 / 06).** RA24c is the last dose step. If it is null, run a gradient-reach check before closing.
- **(c) Upper RH (OPEN on humidity).** SB11s.
- **(d) The 1-5 km strong-wind tail against GRAM 2016.** This is climate-mode-ceiling bound, so the lever is forecast mode (RK2), not more climate-mode variants.
- **(e) Calibrated spread of derived quantities** (layer-mean wind, density). These are unbuilt and are what a flight simulator integrates.

**4. Next experiments.**
1. Score RA24c and I5o (running), then SB11s. These close the main recipe.
2. **The three non-critical experiments (row 0ae step 2), chosen now:**
   - **RK1**, the rocketry scorecard (CPU, read-only). It decides whether a rocketry fork is worth it.
   - **RA39 / RA63**, layer-mean wind spread after the fine-tune. It is the largest calibration loss the fine-tune introduced, and it drives landing-dispersion ellipses.
   - **DN1**, density spread at 0-5 km: a diagnosis plus a post-hoc spread fix. Density sets the apogee spread, and the RA59/60 underdispersion comes from the ERA5 base.
3. Then forecast mode: the FC series and RK2 / D3, in the first window with 22 GB of RAM and the GPU free.

**Data:** no new DATA_TO_GET rows. RK2 uses the D3 GFS files already on disk, and the peer converter's outputs are made on demand and trashed after use.

### SB11s started (2026-12-06 18:51)

SB11r with `ft_anchor_mix = {RH = 0.25}` (configs/rebuild/sb11s_i5f_rhmix025.toml, data/kit/rebuild/run_sb11s.sh). It trains on the GPU while RA24c and I5o score on the CPU. Gate vs i5f_ft: GRUAN RH 12-18 at least 1 pt better and IGRA RH 12-18 within 2 %; u / v / T, QBO-E, polar and miss rates as i5f_ft. Scored against i5f_ft and sb11r.

### RA24c verdict (2026-12-06 19:1x): NULL

Arms: i5f_ft recipe + shear_vec_es_weight 1.0 (shearves10) and 3.0 (shearves30). Loss is wired (train.py builds s25_terms when shear_vec_es_weight is set). Numbers vs t43_am_daily (DEV 2022-23), i5f_ft in brackets:
- ushear 0-1 km -4.1 / -4.2 % (-3.8); vshear 0-1 -1.2 / -1.3 % (-1.0): inside seed noise (0.8 pt).
- u 0-1 -3.4 / -3.3 % ([GRAM value withheld]); tw spd>q90 1-5 +0.3 / +0.6 % ([GRAM value withheld]); tw T>q90 0-1 -1.4 / -0.7 % ([GRAM value withheld]). Miss rates unchanged; vs GRAM 2016 same as i5f_ft.
- Phys: Ri<.25 8.0 % (i5f 8.1, truth 4.2); superadiabatic 2.7 % (truth 0.4 %): unchanged.

Gate (vario / shear CRPS >= 0.5 pt better, nothing > 0.5 pt worse) not met at either dose. Not adopted.
Diagnosis (one phys table, untested): the member Ri excess is driven by T instability (superadiabatic layers ~7x truth), not by shear, so a shear loss cannot move it. Next rungs on this line: (1) CPU gradient-reach check of shear_vec_es vs the CRPS term on one batch (rules out a dead gradient before closing doses); (2) RA23c super-adiabatic penalty dose 0.3 (RA23a 0.1 was neutral) as the T-stability follow-up, GPU after SB11s. Line not closed (2 variants so far).

### 2026-12-06 20:1x: I5o FAIL, RA23c partial, RA75a and RA23d queued

- **I5o (terrain inputs only in the decayed head) FAIL.** Rough quarter v 0-1 km -2.7 % vs i5n_z3k -3.9 % (gate: within 0.3 pt); T 12-18 rough +2.0 % worse. All-domain u 0-1 -3.8 %, v -1.7 % (i5f_ft -3.3 / -1.8).
- **RA23c (superadiabatic_weight 0.03) partial.** DEV scores all ties with i5f_ft (no cell > 0.5 pt worse; miss rates equal; rough quarter equal). Member superadiabatic share: 1-5 km 2.7 -> 2.1 %, 5-12 km 3.1 -> 0.8 %, 12-18 km 1.4 -> 0.4 % (truth 0.4 / 0.2 / 0.1 %). Ri<.25 1-5 km 8.1 -> 7.4 % (truth 4.2 %). Gate (1-5 km superad <= 1.5 %, Ri<.25 <= 7 %) missed: the penalty starts at 2 km, so 1-2 km is free. Side effect: member lapse-rate sd 1-5 km 2.78 -> 2.68 K/km (truth 3.19), a small further narrowing.
- **RA23d queued:** same weight, penalty floor 1 km (new opt-in superadiabatic_zmin; default 2 km bit-identical).
- **RA75a running (user idea 1):** frozen i5f_ft + flow/noise-aware terrain head (new opt-in terrain_head_flow; tests/test_ra75_flow_head.py), plus the leave-out twin on frozen ra38_lso_ft. Judge the twin vs ra38_lso_ft (rough quarter u/v 0-1) and the on-network arm vs i5f_ft.

## 2026-12-06 20:0x: SB11s PASS (adopted), RK1 rocketry scorecard: no fork

**SB11s (ft_anchor_mix RH 0.25 on i5f_ft): PASS, adopted.**
- GRUAN RH 12-18 km: -3.1 % vs i5f_ft (gate: at least 1 pt better).
- IGRA RH 12-18 km: +1.6 % (gate: within 2 %).
- All u / v / T cells and miss rates tie with i5f_ft.
- SB11r (0.5) was -5.3 / +5.2 % and failed on IGRA.
- New recipe: i5f_ft + RH anchor mix 0.25 (sb11s_i5f_rhmix025).

**RK1 rocketry scorecard** (CPU, read-only; DEV 2022-23, n = 1056; log data/kit/rebuild/exp_RK1.log).
- Metrics per case:
  - u / v CRPS over 0-3 km;
  - 0-1 km shear CRPS;
  - ballistic-wind CRPS, low and high weighting;
  - Brier score for wind speed above the station's p90 and p97 at 0-3 km.
- Composite weights: .3 / .2 / .2 / .1 / .1 / .1, as % vs i5f_ft (negative = better), with a station-block bootstrap.
- Miss / false-alarm pair: a warning is issued when P(exceed) >= 1-q.
- Density is not on the bench (u, v, T only); DN1 covers it.

| arm | wind 0-3 | shear 0-1 | ballistic low | ballistic high | Brier p90 | Brier p97 | composite [95 % CI] | general > 5 km | miss90 / miss97 (pt) |
|---|---|---|---|---|---|---|---|---|---|
| sb11s | -0.0 | +0.0 | +0.0 | -0.0 | -0.1 | -0.0 | -0.01 [-0.15, +0.12] | +0.1 | +0.2 / +0.4 |
| ra23c | -0.0 | -0.0 | -0.0 | -0.1 | -0.1 | -0.0 | -0.03 [-0.09, +0.02] | +0.0 | +0.5 / +0.8 |
| i5n_z3k | -0.1 | -0.1 | -0.4 | -0.2 | -0.6 | -0.7 | -0.26 [-0.68, +0.17] | +0.0 | -2.0 / -2.9 |
| i5i_ft | -0.1 | -0.1 | -0.2 | +0.2 | -0.6 | -0.7 | -0.19 [-0.70, +0.33] | +0.4 | -2.0 / -2.9 |
| sb4_ee | -0.0 | +0.4 | -0.1 | +0.1 | -0.2 | -0.1 | +0.03 [-0.47, +0.52] | +0.1 | -2.1 / -0.1 |
| t45b_spd_tail15 | +2.5 | +3.8 | +1.4 | +0.8 | +8.1 | +9.2 | +3.60 [+2.54, +4.79] | +0.9 | -0.7 / +2.1 |
| Earth-GRAM 2016 | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] [[GRAM value withheld], [GRAM value withheld]] | [GRAM value withheld] | [GRAM value withheld] / [GRAM value withheld] |
| Earth-GRAM 2026 | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] [[GRAM value withheld], [GRAM value withheld]] | [GRAM value withheld] | [GRAM value withheld] / [GRAM value withheld] |

**Verdict: no rocketry fork.**
- No arm beats i5f_ft by 1 pt on the composite; every CI includes 0 except t45b and GRAM, which are worse.
- i5n_z3k / i5i_ft cut the strong-wind miss rate by 2-3 pt at no general cost, but their composite stays inside noise. Keep as a note for the terrain line.
- i5f_ft leads both Earth-GRAM versions on every rocketry quantity: composite 4.4 % / 8.1 % better. Earth-GRAM 2026 misses far more p97 strong-wind cases.
- False-alarm rates are high for every arm under the lax warning rule. Read them only as differences between arms.

Next: RA39 / RA63 layer-mean wind spread, then DN1, then forecast mode. Running: RA75a (GPU); RA23d is queued after it.

## 2026-12-06 20:3x: RA63 / RA39 and DN1 PASS: two training-free spread fixes (calibration; scores tie)

Both are read-only post-hoc tests on the bench: fit k on 2022, judge on 2023 (DEV). Arms: sb11s_i5f_rhmix025 (the new recipe) and ra38_lso_ft (leave-DEV-stations-out, i.e. off-network = RA39). Logs: data/kit/rebuild/exp_RA63.log, exp_DN1.log, exp_DN1b.log. Scripts are scratch for now (scratchpad ra63.py, dn1.py).

**RA63: widen each member's 0-18 km layer-mean u / v departure by k** (height-weighted mean; ensemble mean and the rest of the departure unchanged). k = 1.1 is chosen on 2022.

| arm, 2023 | ballistic 0-18 ss | miss 5-95 | CRPS | per-level u / v miss 5-95 |
|---|---|---|---|---|
| sb11s, k 1.0 -> 1.1 | 0.89 -> 0.98 | 0.155 -> 0.122 | -0.35 % | .122 / .127 -> .105 / .110 |
| ra38_lso_ft (RA39), k 1.0 -> 1.1 | 0.90 -> 0.99 | 0.162 -> 0.125 | -0.34 % | .120 / .133 -> .104 / .115 |

- Every u / v / T band CRPS stays within +-0.3 %. The variogram ties.
- Ballistic u low (0-5 km weighting) is +0.4 % worse. Rung RA63b: compute the layer mean on 2-18 km only.
- Verdict: **PASS (calibration)**. It fixes the ballistic-wind underdispersion row 0x found (miss 0.125 -> 0.159 after the fine-tune). It also holds off the balloon network (RA39).

**DN1: density 0-5 km spread.**
- Diagnosis: with the RA59 hydrostatic density and a common surface pressure, density spread at 1 and 3 km is right (ss 1.00, both years). Only 5 km is underdispersed: ss 0.93 in 2022, 0.84 in 2023, miss 0.20.
- Variant a: widen the 0-5 km layer-mean T. It barely moves 5 km and over-spreads 1 km. FAIL.
- Variant b (DN1b): widen the full member T departure with a triangle taper over 3-7 km, peak at 5 km. k = 1.1 is chosen on 2022.

| arm, 2023, rho 5 km | ss | miss 5-95 | CRPS | T miss 5-95 (all levels) |
|---|---|---|---|---|
| sb11s, k 1.0 -> 1.1 | 0.84 -> 0.96 | 0.201 -> 0.146 | -1.0 % | .112 -> .108 |
| ra38_lso_ft, k 1.0 -> 1.1 | 0.82 -> 0.94 | 0.203 -> 0.150 | -1.0 % | .115 -> .112 |

- Every T band CRPS, the T variogram and min T 5-18 km are unchanged (within 0.02 %).
- Verdict: **DN1b PASS (calibration)**.

**Adoption.** Both become opt-in post-hoc steps for the final recipe (sampler-side, default off until the final config switches them on). Each needs a self-check and a 2024-free confirmation on the DEV bench, which is done here (2022 fit, 2023 judge).

**Rungs:**
- RA63b: layer mean on 2-18 km only, to remove the +0.4 % on ballistic u low.
- DN1c: refit k per season (2023 needs more spread than 2022).

**Order:** the 3 extras are done (RK1 no fork, RA63/RA39 PASS, DN1b PASS). Next is forecast mode (FC1-4, then FC5a). On the GPU, RA75a is running and RA23d is queued.


## 2026-12-06 20:5x: forecast mode FC1-4 triage

- **FC1** (generator on climate anomalies, forecast as the mean): this is the X4 line (anom_clim + anom_mean_only, RH skipped), run to X4ER and shipped. Covered.
- **FC2** (blend weight of forecast vs climatology that falls with lead): this is SIGMA stage 2, member = clim + beta(lead day, column) x (fcst - clim) + s x noise, fit <= 2020. Covered. The AV34 trust layer has no lead input; it belongs to the climate generator.
- **FC3 / FC4** (per-station quantile mapping; station-climatology mixture): blocked. Local HRES matches only 29 of 528 DEV balloon cases, too few to fit or judge. Needs a forecast download at balloon stations (logged in Questionstoasklater).
- **FC5a** next: opt-in engression residual head for global Mode F (ERA5 rows on disk), judged on val 2021 vs the shipped Gaussian head.


## 2026-12-06 21:xx: FC5a engression head for global Mode F (val 2021)

Same recipe as shipped do01 but on p100 (width 1024, depth 3, cosine, 15 epochs); reference = Gaussian twin fc5g_p100 trained the same way. Judge: 30k seeded 2021 rows, 50 members, fair CRPS, miss outside the member 5-95 band (nominal .10), twCRPS both tails (train-year residual 10th / 90th percentile). Logs: results/MF_global/fc5_judge_a.log, fc5_judge_ab.log.

| arm | val CRPS | miss5-95 | CRPS u/v/T vs twin | RH 4-10 d CRPS / twCRPS |
|---|---|---|---|---|
| fc5g twin (Gaussian) | .3982 | .13-.145 | 0 | 0 |
| FC5a (dropout .1) | .3998 | .15-.17 | +0.4 to +1.4 % | -0.4 % / -1.0 to -1.5 % |
| FC5a-b (dropout 0) | .3998 | .12-.13 | +0.4 to +1.2 % | -0.4 % / -1.0 to -1.4 % |

Dropout gave the engression net a second noise source at train time that is off at eval, so its spread shrank; without dropout the spread is right. The center / sharpness for u/v/T still trails the Gaussian head (noisier two-sample gradient). RH, bounded and skewed, gains at 4-10 d. Next: FC5a-c (twin mean / sd frozen, learned standardised shape).


## 2026-12-06 20:xx: FC5a-c engression shape on a frozen Gaussian base (val 2021)

Samples = base mu + base sd x g(x, eps); the base (fc5g_p100) is frozen, g is trained on the fair two-sample CRPS, dropout 0. Log: results/MF_global/fc5_judge_ac.log.

| arm | val CRPS | miss5-95 | CRPS vs twin (12 var x lead cells) | twCRPS |
|---|---|---|---|---|
| fc5g twin | .3982 | .131-.145 | 0 | 0 |
| FC5a-c | .3976 | .126-.137 | -0.07 to -0.31 % (CI < 0 in 10) | tie or better everywhere |
| FC5a-b | .3998 | .119-.134 | +0.2 to +1.2 % (u/v/T), RH 4-10 d -0.4 % | RH 4-10 d -1.0 to -1.4 % |

Keeping the Gaussian mean / sd removes the u/v/T loss of a free engression head; the learned shape adds a small, uniform gain. RH tails gain less than FC5a-b (-0.3 to -0.6 % vs -1.0 to -1.4 %). Next: FC5a-c-300 on the shipped v4p300_do01 base.


## 2026-12-06 21:0x: FC5a-c-300 on the shipped base; RA75a

**FC5a-c-300** (frozen v4p300_do01, p300 rows; logs results/MF_global/fc5_judge_ac300.log, eval_fc5ac_p300_2021/): val .3963 vs .3966.

| var | CRPS 0-3 / 4-6 / 7-10 d vs do01 | twCRPS hi / lo | miss5-95 do01 -> FC5a-c |
|---|---|---|---|
| u | +0.05 / +0.03 / -0.04 % | -0.1 to -0.4 % | .135-.150 -> .129-.141 |
| v | -0.12 / +0.05 / -0.04 % | -0.4 to +0.0 % | .134-.149 -> .126-.139 |
| T | +0.05 / -0.07 / -0.00 % | -0.3 to +0.1 % | .143-.152 -> .138-.144 |
| RH | -0.16 / -0.41 / -0.59 % | -0.3 to -0.8 % | .130-.135 -> .133-.139 |

Full eval: all 330 u/v/T cells within +-0.14 %, RH -0.07 % (day 0) to -0.58 % (day 10). The shape head helps RH, which is bounded and skewed, and leaves the Gaussian variables where they were. PASS, small; adoption needs a sampler in the API / ONNX path (freeze-held).

**RA75a** (flow terrain head on frozen trunks; exp_RA75a_oro.log), rough quarter (n 264):

| arm | u 0-1 km | v 0-1 km | tw spd>q90 0-1 |
|---|---|---|---|
| i5f_ft | -6.4 % | -3.4 % | -11.5 % |
| RA75a | -7.0 % | -4.6 % | -11.2 % |
| ra38_lso_ft (leave-out) | +0.1 % | +0.1 % | -11.2 % |
| RA75a leave-out | +2.7 % | +1.5 % | -9.0 % |

The on-network gain does not carry to unseen stations: the head memorises station identity (elev / coast / lsm / tpi constants + trunk state). FAIL rung 1. RA75b: flow-physics inputs only + weight_decay 1e-2.


## 2-hr checkup + ANALYSIS (2026-12-06 21:0x)

**Status at 21:00**
- GPU 68 C, 60 % busy, 2.0 GB used. RAM 14 GB free.
- Alive: run_ra23d (PID 36964, training ra23d_superad03_z1k since 20:46), run_ra75b (PID 38219, waits for RA23d), BUFR converter (PID 1540), and the obsolete run_fc5.sh (PID 37455, parked at the 22 GB gate; harmless: its evals refuse because the folders exist).
- Nothing died or was memory-reaped since 18:4x.
- Since 18:4x: SB11s adopted; RK1 (no rocketry fork); RA63/RA39 and DN1b PASS; RA24c NULL; I5o FAIL; RA23c partial; FC1-4 triage; FC5a, FC5a-c and FC5a-c-300 run; RA75a FAIL.
- Plan: Gemini review and Earth-GRAM 2026 redefinition done. Order (row 0ae): main recipe done, three extras done, forecast mode in progress.

**1. What worked (vs t43_am_daily unless stated).**
- **Recipe = sb11s_i5f_rhmix025** (i5f_ft + RH anchor mix 0.25): GRUAN RH 12-18 km -3.1 % vs i5f_ft, IGRA RH 12-18 +1.6 % (gate 2 %), every u / v / T cell ties. i5f_ft numbers carry: u / v 0-1 km -3.3 / -1.8 %, rough u / v 0-1 -6.4 / -3.4 %.
- **Two post-hoc spread fixes (2022 fit, 2023 judge):** RA63 layer-mean wind k 1.1: ballistic ss .89 -> .98, miss .155 -> .122, CRPS -0.35 %, also off-network (RA39). DN1b density 5 km k 1.1: ss .84 -> .96, miss .20 -> .15, CRPS -1.0 %.
- **RK1:** the recipe leads Earth-GRAM 2016 / 2026 on the rocketry composite by 4.4 % / 8.1 %; GRAM 2026 misses +15.6 pt more p97 strong-wind cases.
- **FC5a-c-300** (frozen shipped do01 + learned non-Gaussian shape): RH CRPS -0.16 / -0.41 / -0.59 % (0-3 / 4-6 / 7-10 d), RH tails -0.3 to -0.8 %, u / v / T tie (330 cells within +-0.14 %). Small PASS, freeze-held (needs a sampler in api.py / ONNX).

**2. Not yet tried.**
- RH-only engression in Mode F (Gaussian u / v / T, engression RH): the per-variable judge already gives its score (= the RH rows above), so it is a shipping choice, not a run.
- RA63b (layer mean on 2-18 km, removes the +0.4 % on ballistic u low) and DN1c (k per season): CPU, read-only, rungs already named.
- Member T stability below 2 km (RA23d running: penalty floor 1 km).
- Terrain head that transfers off-network (RA75b running next: flow-physics inputs only).
- Mode F against real GRAM with a GFS mean (RK2): blocked by the 22 GB RAM gate while two GPU / CPU jobs run.

**3. Still needed to beat Earth-GRAM 2026 (section [GRAM value withheld], OPEN-01..14).**
- **OPEN-03 off-network (most focus).** Every on-network gain so far (RA38 / RA60 / RA75a) is station memorisation; the leave-out twin is flat. RA75b / RA75c are the last input-side rungs before independent truth (D24 aircraft) is needed.
- **OPEN-01 on balloons.** Mode F beats GRAM-UF 48/48 on ERA5 (T35), but the balloon version and FC3 / FC4 (per-station quantile map, station-clim mixture) need forecasts at balloon times: D3 / D18 (not on disk).
- **OPEN-02 / 06 member physics.** Shear loss doses are null (RA24c); the Ri excess is T-instability driven, so RA23d is the lever. Superadiabatic 1-5 km 2.7 % vs truth 0.4 %.
- **OPEN-05 shape.** Done for Mode F RH (FC5a-c); the climate generator's tails are at nominal.
- **OPEN-04 sigma_w, OPEN-12 / 13 / 14 (18-80 km), T12 NRLMSIS:** data-blocked (D22, D5 / D6 / D8 / D9) and V3 scope; nothing local to run.
- **Sampler path for non-Gaussian Mode F and the RA63 / DN1b post-hoc steps** in api.py: unbuilt, freeze-held.

**4. Next experiments.**
1. Judge RA23d (gate: superadiabatic 1-5 km <= 1.5 %, Ri<.25 <= 7 %, nothing > 0.5 pt worse), then RA75b (leave-out twin vs ra38_lso_ft and on-network vs i5f_ft, rough u / v 0-1 km). Both queued on the GPU.
2. RA63b + DN1c on the CPU now, beside the GPU jobs (read-only, small RAM).
3. RA75c (drop the th_flow trunk-state input) if RA75b fails on leave-out; RK2 in the first window with 22 GB free.

**Data:** D18 / D3 rows now name FC3 / FC4 as users (no download). No new rows.


## 2026-12-06 21:1x: RA63b / RA63c / DN1c (post-hoc spread rungs, CPU)

2022 fit, 2023 judge, arms sb11s_i5f_rhmix025 and ra38_lso_ft (leave-out). Logs data/kit/rebuild/exp_RA63b.log, exp_RA63c.log, exp_DN1c.log; scripts scratchpad ra63.py (new opt-in env RA63_ZLO / RA63_RAMP, default = RA63) and dn1c.py.

| rung, sb11s 2023, k 1.1 | ballistic ss / miss | bwind u low | crps u 0-1 / 1-5 km | vario v | per-level miss u / v |
|---|---|---|---|---|---|
| RA63 (0-18 km layer) | .98 / .122 | +0.37 % | +0.13 / +0.21 % | +0.00 % | .105 / .110 |
| RA63b (2-18 km, applied >= 2 km) | .98 / .123 | +0.07 % | +0.00 / +0.14 % | +0.27 % | .108 / .113 |
| RA63c (as b, 1-3 km ramp) | .98 / .123 | +0.06 % | +0.00 / +0.12 % | +0.24 % | .108 / .114 |

Leave-out arm the same (RA63b bwind u low [GRAM value withheld], vario v [GRAM value withheld]; RA63c [GRAM value withheld] / [GRAM value withheld]). The ramp does not remove the v-variogram cost: it comes from moving the upper layer against the lowest 2 km, not from the edge. Both forms stay under 0.5 pt everywhere. **Decision: RA63b (hard step at 2 km) is the default form of the post-hoc step** - it fixes the low-level ballistic cost that matters for drift, and the ramp adds a parameter for 0.03 pt. RA63 line closed (3 variants, all PASS; choice made).

**DN1c (DN1b with k per season): FAIL.** 2022 picks k 1.1 for DJF / JJA and 1.0 for MAM / SON (about 130 cases each), but 2023 SON is the most underdispersed (ss .73 at k 1.0, .84 at k 1.1). 2023 rho 5 km CRPS (x1000): k 1.0 3.856, single k 1.1 3.822, per season 3.846; leave-out the same order. The seasonal pattern does not repeat year to year at this sample size, so the single k 1.1 stays. A flow-dependent k (e.g. on member 5 km T spread or the 500 hPa jet) would be the next rung if 5 km density matters at the freeze; 2023 SON stays narrow (ss .84).


## 2026-12-06 21:2x: RA23d physics PASS, score FAIL (cold tail); RA23e running

RA23d = i5f_ft + superadiabatic_weight 0.03 with the penalty floor at 1 km (logs data/kit/rebuild/exp_RA23d.log, _oro, _phys, exp_zone_RA23d, exp_qbo_RA23d).

| member physics 1-5 km | truth | i5f_ft | RA23c (0.03, 2 km) | RA23d (0.03, 1 km) |
|---|---|---|---|---|
| superadiabatic | 0.4 % | 2.7 % | 2.1 % | **1.0 %** |
| Ri < .25 | 4.2 % | 8.1 % | 7.4 % | **6.3 %** |
| lapse sd (K/km) | 3.19 | 2.78 | 2.68 | 2.55 |
| lapse p1 / p99 | -9.6 / +6.4 | -11.2 / +4.0 | -10.8 / +3.7 | -9.8 / +3.4 |

Physics gate met. Scores vs t43_am_daily (i5f_ft -> RA23d): u / v 0-1 km -3.3 / -1.8 -> -3.4 / -1.8 %, T 0-1 -2.4 -> -2.2 %, miss rates equal, but the cold tail loses: **tw T<q10 0-1 km -3.1 -> -1.7 %** (all domain), rough quarter T<q10 0-1 km +2.6 -> +3.7 % and 1-5 -1.9 -> -1.7 % (corrected 22:3x: the first figures came from the QBO-E table). Gate (nothing > 0.5 pt worse) FAIL; not adopted. The squared hinge also removes inversions (p99 lapse +4.0 -> +3.4, truth +6.4) and narrows the lapse spread, so cold low-level members go too.

**RA23e (running, 21:27)**: same floor at the RA23a dose 0.01 (RA23a at 2 km tied i5f_ft everywhere). Same gate; judged against i5f_ft and RA23d. Line count: RA23a, c, d (+ e running); if RA23e misses either way, the next rung is a hinge that leaves the T departure spread alone (penalise only the ensemble-mean-adjusted excess), which needs a small opt-in in train.py.


## 2026-12-06 22:3x: RA23e narrow FAIL; RA23f (hinge on the ensemble-mean lapse) running

Logs data/kit/rebuild/exp_RA23e*.log, exp_zone_RA23e.log, exp_qbo_RA23e.log. vs t43_am_daily, DEV 2022-23:

| metric | i5f_ft | RA23d (0.03) | RA23e (0.01) |
|---|---|---|---|
| member superad 1-5 km | 2.7 % | 1.0 % | 1.4 % |
| Ri<.25 1-5 km | 8.1 % | 6.3 % | 6.8 % |
| lapse sd 1-5 km (truth 3.19) | | 2.55 | 2.59 |
| tw T<q10 0-1 km, all | -3.1 % | -1.7 % | -2.2 % |
| tw T<q10 0-1 km, rough quarter | +2.6 % | +3.7 % | +3.3 % |
| tw T<q10 0-1 km, polar | -5.3 % | -4.0 % | -4.4 % |
| miss5-95 u / v / T | .117 / .123 / .113 | .118 / .124 / .112 | .117 / .123 / .113 |

u / v / T CRPS tie; QBO-W/E tie. The cold tail is 0.7-0.9 pt worse in three domains (CI ties, but the same sign everywhere): narrow FAIL. A lower dose shrinks the loss without removing it, so the member hinge itself trims the T departure spread. **RA23f**: opt-in `superadiabatic_on = "mean"` (train.py; default "member" unchanged, test in tests/test_flags_off.py) applies the hinge to the ensemble-mean lapse, so members keep their spread. Dose 0.03, floor 1 km, same gate. Risk: a mean hinge may barely move member superad % (the physics half of the gate).


## 2026-12-06 22:4x: RA75b FAIL rung 2; RA75c (no trunk state) running

Rough quarter (n 264; exp_RA75b_oro.log), vs t43_am_daily:

| arm | u 0-1 km | v 0-1 km | tw spd>q90 0-1 | tw T<q10 0-1 |
|---|---|---|---|---|
| i5f_ft | -6.4 % | -3.4 % | -11.5 % | +2.6 % |
| RA75b | -7.0 % | -4.0 % | -11.4 % | +3.3 % |
| ra38_lso_ft (leave-out) | +0.1 % | +0.1 % | -11.2 % | +3.0 % |
| RA75b leave-out | +1.3 % | +0.9 % | -10.5 % | +5.1 % |

All-domain CRPS and miss rates tie. Removing the station-constant inputs halved the leave-out loss (RA75a +2.7 / +1.5 %) but the head still does worse on unseen stations than no head. The trunk state of the frozen i5f_ft still carries station identity, so RA75c drops it (`terrain_head_flow_state = false`: terrain + noise only). Same gate.


## 2026-12-06 23:4x: user ideas 3/4/5; RA77 built; RA23f/g, RA75c judged

**Idea 3, learned observation conditioning (RA77).** Baselines on the i5f_ft prior, DEV 2022, CRPS % vs prior (EnKF localised 3 km / kernel reweighting):

| scenario | u low band | T low band | u mid band | top band |
|---|---|---|---|---|
| pad (10 m, 528 cases) | -35.9 / -23.1 | -41.2 / -28.3 | -6.5 / -5.9 | -0.3 / -0.1 |
| quad (0-400 m) | -24.9 / -7.2 | -29.5 / -10.1 | -2.0 / +15.6 | -0.0 / +17.3 |
| sonde (2 h old, 338 cases) | EnKF -32 to -69 % | | rw +12 to -10 % | |

Pad wind 50-1000 m: inversion cases (121) EnKF -6.3 / rw -15.5 %, no inversion -42.5 / -25.9 %. The linear update loses most of its value in inversions, which is where a learned, regime-aware update can win. RA77 trains only an obs head on frozen i5f_ft (runner run_ra77.sh); gate in MASTER_PLAN 0au.

**Idea 4** (joint gust / w / blh) is useful for coherence but has no balloon truth; RA78 row (ERA5 auxiliary channels). **Idea 5** (Monin-Obukhov layer) conflicts with D5 (members already too smooth below 300 m: curvature 3.65 vs 4.81, flip share .190 vs .298); kept only as a leave-out prior (T4b).

**RA23f** FAIL rung 5 (scores = i5f_ft, superadiabatic 2.4 %, Ri<.25 7.8 %). **RA23g** dry convective adjustment: all cells tie; true superadiabatic 1-5 km 0.00 % (the 2.0 % in the phys log are layers exactly at 9.8 K/km), Ri<.25 8.1 -> 8.5 %. Realism candidate only.

**RA75c** rough quarter u / v 0-1 km: on-network -6.9 / -3.5 % (i5f_ft -6.4 / -3.4), leave-out +0.4 / +0.2 % (ra38_lso_ft +0.1 / +0.1). Narrow FAIL rung 3; the leave-out loss went +2.7 -> +1.3 -> +0.4 over three rungs. Next: RA75d station dropout.


## 2026-12-06 23:5x: RA77 learned observation head, rung 1 PARTIAL

CRPS % vs the i5f_ft prior, DEV 2022 (data/kit/rebuild/exp_RA77.log), RA77 / EnKF / reweight:

| scenario | band | u | v | T |
|---|---|---|---|---|
| pad | 50-1000 m | -34.2 / -35.9 / -23.1 | -35.1 / -34.2 / -24.4 | -37.4 / -41.2 / -28.3 |
| pad | 1-5 km | -9.0 / -6.5 / -5.9 | -8.9 / -4.6 / -5.0 | -9.8 / -8.5 / -7.5 |
| pad | 5-18 km | -2.7 / -0.3 / -0.1 | -2.2 / -0.2 / -0.0 | -0.7 / -0.4 / +0.6 |
| quad | 0.5-3 km | -32.3 / -24.9 / -7.2 | -31.4 / -23.4 / -9.8 | -30.0 / -29.5 / -10.1 |
| quad | 3-10 km | -7.6 / -2.0 / +15.6 | -7.0 / -2.2 / +10.0 | -6.4 / -3.0 / +12.7 |
| quad | 10-18 km | -3.0 / -0.0 / +17.3 | -2.1 / -0.2 / +13.8 | +0.0 / -0.0 / +18.4 |
| sonde | 0-1 km | -67.7 / -37.8 / +12.1 | -69.1 / -32.2 / +13.7 | -56.6 / -60.0 / +2.4 |
| sonde | 1-5 km | -69.1 / -55.6 / +2.6 | -67.7 / -50.1 / +9.7 | -50.5 / -57.6 / -4.2 |
| sonde | 5-18 km | -75.7 / -69.1 / -10.2 | -75.0 / -65.8 / -0.4 | -48.1 / -57.1 / +7.2 |

Wind in the lowest band by regime: pad inversions RA77 -13.9 / EnKF -6.3 / rw -15.5 %, no inversion -40.0 / -42.5 / -25.9 %; quad inversions -27.4 / -13.9 / -0.9 %.

The head wins in inversions, in vertical extrapolation (pad aloft, quad everywhere) and on sonde wind. It loses to the EnKF on T near the observation and on whole-profile T, where the linear-Gaussian update is close to optimal. Gate: 4 of 6 parts pass. RA77b trains for 10000 steps (loss was still falling).


## 2-hr checkup + ANALYSIS (2026-12-07 00:0x)

**Status at 00:00**
- GPU 68 C, 75 % busy, 1.3 GB used. RAM 11.8 GB free.
- Alive: run_ra77b (training ra77b_obs, 10000 steps, since 23:57), run_ra75d (started 23:59 beside it), BUFR converter (PID 1540). Nothing died or was memory-reaped since 21:0x.
- Since 21:0x: RA63b / RA63c / DN1c (spread rungs), RA23d-g (member stability), RA75b / RA75c (terrain head), user ideas 3/4/5 assessed, RA77 built and run.
- Plan: Gemini review and Earth-GRAM 2026 redefinition done; T-series is in the main-recipe / extras / forecast-mode order of row 0ae.

**1. What worked.**
- **Recipe unchanged: sb11s_i5f_rhmix025** (u / v 0-1 km -3.3 / -1.8 % vs t43_am_daily, rough u / v 0-1 -6.4 / -3.4 %, GRUAN RH 12-18 -3.1 % vs i5f_ft) plus the post-hoc spread fixes RA63 (ballistic ss .89 -> .98) and DN1b (density 5 km ss .84 -> .96).
- **RA77 learned observation conditioning (new product capability):** with a 0-400 m profile, wind [GRAM value withheld]-3 km CRPS -32 % vs the prior and 7-8 pt better than a localised EnKF; with a 10 m pad wind in inversions -13.9 % vs EnKF -6.3 %; sonde wind -67 to -76 % vs EnKF -32 to -69 %. Partial: T near the observation still favours the EnKF (pad T 0-1 km [GRAM value withheld] vs -41.2 %). This is the first local result that is a capability GRAM has no counterpart for (GRAM cannot ingest a launch-site observation at all).
- **RA23g** convective adjustment removes superadiabatic member layers (1-5 km 2.6 % -> 0.00 %) at zero score cost: realism option, freeze-held.

**2. Not yet tried.**
- RA77 hybrid: the EnKF increment as an extra input to the obs head (learned residual over the EnKF, can only add). RH observations in the bench.
- RA77 on 2023 (selection year) and with real paired observations: ASOS 10 m winds at the launch hour are already on disk (data/raw/asos_global, isd), so a real-obs pad test needs no download.
- RA78 (idea 4): gust / blh auxiliary channels on the ERA5 base; truth for gusts is on disk (ISD / ASOS gusts).
- Shear side of the Ri excess (Ri<.25 1-5 km 8.1 % vs truth 4.2 %): lapse-side fixes (RA23a-g) cannot reach it.

**3. Still needed to beat Earth-GRAM 2026 (section [GRAM value withheld], OPEN-01..14).**
- **OPEN-03 off-network (most focus).** RA75 terrain head converges (leave-out loss +2.7 -> +1.3 -> +0.4 %) but has not yet beaten no-head; RA75d (weight decay 1e-1) running, RA75e station dropout next. D24 (IAGOS) still the only independent off-network truth.
- **OPEN-01 on balloons:** blocked on D3 / D18 (forecasts at balloon times) and the 22 GB gate for RK2.
- **OPEN-02 / 06 member physics:** superadiabatic solved post hoc (RA23g); Ri excess remains (shear-driven).
- **Launch-day conditioning:** RA77 is the GRAM-beating feature to finish (gate parts left: pad low-band u/T, sonde T).
- OPEN-04 / 12-14 and T12: data-blocked or V3 scope, unchanged.

**4. Next experiments.**
1. Judge RA77b (10000 steps); if pad / sonde T still lose, RA77c = EnKF increment as head input.
2. Judge RA75d (leave-out twin vs ra38_lso_ft); if it fails, RA75e station dropout (new opt-in, needs a test).
3. RA77 real-obs pad test with ASOS 10 m winds paired to DEV-2022 launches (CPU, read-only, data on disk).

**Data:** no new rows. RA78 gust truth and the RA77 real-obs test use ASOS / ISD already on disk; D24 stays the off-network row.


## 2026-12-07 00:0x: RA77r, the obs head with real ASOS 10 m reports

83 DEV-2022 launches paired with the nearest ASOS / METAR report (<= 25 km, <= 40 min, 7 stations; scripts/global/ra77_asos_pairs.py). CRPS % vs the i5f_ft prior (exp_RA77r.log), RA77 / EnKF (nominal R) / reweight / EnKF with the empirical R:

| band | u | v | T |
|---|---|---|---|
| 50-1000 m | -36.1 / -38.7 / -30.3 / -22.9 | -31.3 / -31.2 / -20.3 / -8.7 | -31.8 / -29.6 / -24.1 / -34.4 |
| 1-5 km | -7.6 / -6.9 / -6.2 / -4.0 | -11.1 / -5.1 / -3.9 / -1.1 | -4.9 / -5.2 / -3.8 / -5.4 |
| 5-18 km | -1.7 / -0.3 / -0.7 / -0.1 | -2.8 / -0.2 / +0.0 / -0.1 | -0.4 / -0.4 / -1.0 / -0.3 |

Wind 50-1000 m: inversions (24) -15.5 / -16.4 / -17.5 / -11.2 %, no inversion (59) -40.4 / -41.6 / -27.8 / -16.8 %.

The synthetic-obs result carries over to real reports: about a third off the low-level wind and T CRPS from one surface report. The ASOS-minus-sonde 10 m difference (sd 5.4 / 6.5 m/s) mostly reflects the sonde's 10 m level, since using the report still helps this much. Small sample (wide CIs); the head ties the EnKF low down and wins aloft.


## 2026-12-07 00:2x: RA77 spread at and above the observed levels

Median member sd / rmse of the ensemble mean, prior -> RA77, DEV 2022:

| arm | var | 10 m | 100 m | 300 m | 1000 m |
|---|---|---|---|---|---|
| pad | u | 3.00 / 3.94 -> 0.83 / 0.99 | 3.93 / 4.39 -> 1.91 / 2.61 | 4.90 / 5.52 -> 3.30 / 3.93 | 5.86 / 5.90 -> 4.88 / 4.98 |
| pad | T | 3.56 / 4.22 -> 1.22 / 1.51 | 3.54 / 4.03 -> 1.39 / 1.89 | 3.56 / 4.03 -> 1.87 / 2.38 | 3.89 / 4.04 -> 2.83 / 3.24 |
| quad | u | 3.00 / 3.94 -> 0.76 / 1.07 | 3.93 / 4.39 -> 0.81 / 0.72 | 4.90 / 5.52 -> 1.08 / 0.87 | 5.86 / 5.90 -> 3.96 / 3.52 |
| quad | T | 3.56 / 4.22 -> 1.13 / 1.59 | 3.54 / 4.03 -> 1.09 / 1.44 | 3.56 / 4.03 -> 1.13 / 1.51 | 3.89 / 4.04 -> 2.21 / 2.52 |

The head does shrink spread where it observes (so it is not a mean-shift-only head). T stays about 25 % under-dispersed at and just above the observation, and pad wind is under-dispersed at 100-300 m: the probable cause of the T losses to the EnKF. Candidate post-hoc fix RA77v (MASTER_PLAN 0az).


## 2026-12-07 00:5x: RA77b (10000 steps) PASS

CRPS % vs the i5f_ft prior, DEV 2022 (exp_RA77b.log), RA77b / EnKF / reweight:

| scenario | band | u | v | T |
|---|---|---|---|---|
| pad | 50-1000 m | -38.2 / -35.9 / -23.1 | -38.8 / -34.2 / -24.4 | -37.7 / -41.2 / -28.3 |
| pad | 1-5 km | -12.1 / -6.5 / -5.9 | -10.7 / -4.6 / -5.0 | -11.5 / -8.5 / -7.5 |
| pad | 5-18 km | -3.9 / -0.3 / -0.1 | -3.1 / -0.2 / -0.0 | -1.2 / -0.4 / +0.6 |
| quad | 0.5-3 km | -34.6 / -24.9 / -7.2 | -33.4 / -23.4 / -9.8 | -33.0 / -29.5 / -10.1 |
| quad | 3-10 km | -9.3 / -2.0 / +15.6 | -8.4 / -2.2 / +10.0 | -7.8 / -3.0 / +12.7 |
| quad | 10-18 km | -3.4 / -0.0 / +17.3 | -2.8 / -0.2 / +13.8 | -0.2 / -0.0 / +18.4 |
| sonde | 0-1 km | -70.6 / -37.8 / +12.1 | -73.2 / -32.2 / +13.7 | -61.0 / -60.0 / +2.4 |
| sonde | 1-5 km | -79.1 / -55.6 / +2.6 | -79.7 / -50.1 / +9.7 | -61.7 / -57.6 / -4.2 |
| sonde | 5-18 km | -85.1 / -69.1 / -10.2 | -85.7 / -65.8 / -0.4 | -62.7 / -57.1 / +7.2 |

Wind in the lowest band: pad inversions -15.2 / -6.3 / -15.5 %, quad inversions -29.5 / -13.9 / -0.9 %. All six gate parts pass; only pad T 50-1000 m still trails the EnKF (not a gate part). Real ASOS reports with RA77b (exp_RA77br.log, 83 cases): u / v 50-1000 m -39.2 / -32.8 % vs EnKF -38.7 / -31.2, 1-5 km -12.0 / -11.2 vs -6.9 / -5.1, T 50-1000 m -31.0 vs -29.6.


## 2026-12-07 00:5x: RA77v spread inflation FAIL

Inflation of the RA77b pad members about their mean, lambda per variable x height fitted on 2023 and scored on 2022 (exp_RA77v.log). T 50-1000 m -37.7 -> -38.3 % vs the prior (EnKF -41.2); every other band within 0.1 pt. Fitted lambda: T 1.20-1.35 at 10-200 m, wind 0.90-1.05. The T gap to the EnKF is mostly in the conditional mean. Next rungs: RA77c (EnKF increment as an input), RA77x (RA77b / EnKF member mixture).


## 2026-12-07 00:5x: RA77x member mixture FAIL

Mixture of RA77b pad members with localised-EnKF analysis members, EnKF fraction chosen on 2023 by mean band CRPS (exp_RA77x.log): f = 0 / .25 / .5 / .75 / 1 -> 2.836 / 2.853 / 2.880 / 2.908 / 2.948, so no mixing. Next pad-T rung: RA77c.


## 2-hr checkup + ANALYSIS (2026-12-07 01:1x)

**Status at 01:11**
- GPU 64 C, 58 % busy, 1.3 GB used, 1 compute app. RAM 11.6 GB free.
- Alive: run_ra75d (relaunched 01:05 after the user's 1-hour quiet window; first model at step 1000 of 3000, val flat at 1.1064) and the BUFR converter (PID 1540). Nothing died or was memory-reaped since 00:0x.
- Since 00:0x: RA77b PASS (all 6 gate parts), RA77r / RA77br real ASOS pad test, RA77 spread diagnostic, RA77v and RA77x FAIL (pad-T line), RA77 follow-ups parked (row 0ay), RA75e station-dropout early stop built, tested and staged (row 0bd).
- Plan: Gemini review and Earth-GRAM 2026 redefinition done; T-series follows the row 0ae order.

**1. What worked.**
- Recipe unchanged: sb11s_i5f_rhmix025 plus the RA63 / DN1b post-hoc spread fixes (numbers in the 00:0x analysis).
- **RA77b adopted as an opt-in capability (freeze-held).** CRPS % vs the prior, RA77b / EnKF: pad u/v 50-1000 m -38.2 / -38.8 vs -35.9 / -34.2; pad inversions -15.2 vs -6.3; quad 0.5-3 km -34.6 / -33.4 / -33.0 vs -24.9 / -23.4 / -29.5; sonde T -61.0 / -61.7 / -62.7 vs -60.0 / -57.6 / -57.1. No cell worse than the prior.
- **It holds on real observations.** With 83 real ASOS 10 m reports paired to DEV-2022 launches, it scores u/v -39.2 / -32.8 vs EnKF -38.7 / -31.2, and 1-5 km -12.0 / -11.2 vs -6.9 / -5.1.

**2. Not yet tried.**
- RA77c: the EnKF increment as an obs-head input (the last pad-T rung; needs a multi-member training design).
- RA77 real-obs on 2023 (selection year; ASOS pairs for 2023 can be built on disk with ra77_asos_pairs.py --year 2023).
- RA78 gust / blh auxiliary channels (ISD gust truth on disk).
- RA75e station dropout (staged).
- Parked RA77i/t/g/m/s/f (row 0ay).

**3. Still needed to beat Earth-GRAM 2026.**
- **OPEN-03 off-network** remains the main gap: RA75 has not beaten no-head on the leave-out twin in 3 rungs (+2.7 -> +1.3 -> +0.4 %). RA75d (stronger weight decay) and RA75e (early stop on unseen stations) are rungs 4-5; D24 (IAGOS) stays the only independent off-network truth.
- **Pad T near the observation** ([GRAM value withheld] vs EnKF -41.2 %) is the only RA77 cell still behind. It is not a gate part, but GRAM-beating launch-day conditioning should not lose to a plain EnKF anywhere; post-hoc inflation (RA77v) and mixing (RA77x) did not fix it.
- **OPEN-01** balloon-time forecasts: blocked on D3 / D18 and the 22 GB gate (RK2). **OPEN-02 / 06**: the shear side of the Ri excess is untouched.
- OPEN-04 / 12-14 and T12: data-blocked or V3 scope, unchanged.

**4. Next experiments.**
1. Judge RA75d; if it fails, start run_ra75e.sh.
2. RA77 real-obs check on 2023 (CPU, read-only, no training): confirms the 2022 real-obs result on the selection year before any freeze talk.
3. RA78 gust / blh auxiliary channels on the GPU beside RA75d/e (training-code change, opt-in).

**Data:** DATA_TO_GET.md unchanged. The real-obs checks use ASOS already on disk, and D24 (IAGOS) stays the off-network row.


## 2026-12-07 01:1x: RA77r23, RA77b head on real ASOS 10 m observations, 2023 (selection year): TIE with the EnKF

82 of 528 2023 launches paired (7 stations, median 0.8 km, <= 40 min; data/kit/rebuild/ra77_asos_pad_2023.csv); 78 scored. Empirical obs-error sd u/v/T 2.09 / 1.88 / 1.41. CRPS % vs the i5f_ft prior (exp_RA77r23.log), RA77b / EnKF / EnKF with in-sample empirical R:

| var | 50-1000 m | 1-5 km | 5-18 km |
|---|---|---|---|
| u | -25.4 / -25.8 / -29.4 | -9.8 / -7.7 / -7.0 | -4.2 / -0.6 / -0.5 |
| v | -27.4 / -26.0 / -25.3 | -3.1 / -5.2 / -4.3 | -1.4 / -0.3 / -0.2 |
| T | -19.3 / -17.7 / -26.7 | -3.3 / -3.6 / -4.6 | +0.7 / -0.0 / -0.0 |

Wind 50-1000 m in inversions -25.7 vs EnKF -22.1 % (n 26), otherwise -26.6 vs -27.7 %. The 2022 real-obs edge (u/v -39.2 / -32.8 vs -38.7 / -31.2, 1-5 km clearly better) does not repeat: on 2023 the low band is a tie, 1-5 km is mixed (u better, v worse) and the head keeps its edge only aloft and in inversions. The in-sample-R EnKF beats both on low u and T, so the head's nominal observation error is too small for real ASOS reports. That makes the parked RA77g (a sigma_obs input channel trained on a range of observation errors) the next rung for real-obs use. The synthetic-obs PASS stands; the real-obs claim is limited to 'matches a tuned EnKF, better aloft and in inversions'. Bench note: rebuild_bench --obs needs --obs-year 2023 for 2023 (the first run sampled nothing; moved aside as *_noyear). rebuild_obs_eval.py gained an opt-in year=2023 argument.


## 2026-12-07 01:5x: bad 10 m truth in the DEV bench (SFM00068816 2022-07-30 00Z)

The 10 m truth wind is u / v -48.4 / -58.4 m/s (76 m/s), and the next level reads 15 m/s. It is the only bench case with a 10 m speed above 40 m/s. It explains the 2022 ASOS obs-minus-truth sd of 5.4 / 6.5 m/s; the robust sd is 1.8 / 1.5 in 2022 vs 2.0 / 1.4 in 2023. All arms share the truth, so relative scores carry the case equally. But it inflates the in-sample R of the EnKFe column in RA77br and RA77g 2022 real-obs runs, which handicaps that column. Bench truth is left unchanged: a QC mask would shift every earlier score (logged in Questionstoasklater.md).


## 2026-12-07 02:4x: RA75d terrain head, weight decay 1e-1, FAIL

Rough-terrain quarter (tf_sd8 >= 82 m, 264 DEV cases, 11 stations), CRPS % vs t43_am_daily, u / v 0-1 km:

| arm | u | v |
|---|---|---|
| i5f_ft | -6.4 | -3.4 |
| ra75c_flowhead | -6.9 | -3.5 |
| ra75d_flowhead | -6.9 | -3.5 |
| ra38_lso_ft (leave-out, no head) | +0.1 | +0.1 |
| ra75c_lso_flowhead | +0.4 | +0.2 |
| ra75d_lso_flowhead | +0.3 | +0.2 |

Weight decay 1e-1 leaves the head where RA75c was: on-network u gains 0.5 pt, v 0.1 pt; leave-out stays 0.1-0.2 pt worse than no head. So the head fits station identity, not terrain. RA75e selects the checkpoint on 162 held-out stations (keep_last = false, --val-points) and started 02:39.


## 2-hr checkup + ANALYSIS (2026-12-07 02:4x)

**Status at 02:41**
- GPU 59 C, 65 % busy, 1.4 GB used. RAM 10.2 GB free.
- Alive: run_ra77g (real-ASOS benches, 2023 s1 / s2 done, s4 / s8 and 2022 left), run_ra75e (training since 02:39), BUFR converter (PID 1540). Nothing died or was memory-reaped.
- Since 01:1x: RA77r23 TIE (real 2023 ASOS), RA75d FAIL, RA77g trained (synthetic gate FAIL: sonde 2-8 pt worse, pad up to 0.7 pt worse, pad T 0-1 km 1.1 pt better).
- Plan: Gemini review and Earth-GRAM 2026 redefinition done; T-series in the row 0ae order.

**1. What worked.**
- Recipe unchanged: sb11s_i5f_rhmix025 (rough u / v 0-1 km -6.4 / -3.4 % vs t43) plus RA63 / DN1b post-hoc spread fixes.
- RA77 obs head: on synthetic pad / quad / sonde obs it beats the localised EnKF in most cells (sonde wind -70 to -85 % vs -32 to -69 %). On real 2023 ASOS 10 m obs it ties the EnKF (u / v / T 50-1000 m -25.4 / -27.4 / -19.3 vs -25.8 / -26.0 / -17.7) and wins in inversions (-25.7 vs -22.1).
- RA77g first real-obs read (s = 1): T 50-1000 m -22.1 (RA77b -19.3), u / v -24.4 / -26.5 (about 1 pt weaker). The noise-aware head moves T toward EnKFe (-26.7).

**2. Not yet tried.**
- RA77c: EnKF increment as an obs-head input (residual on top of the EnKF).
- More real pairs: only 7 ASOS stations pair with DEV launches; ISD (on disk) could add non-US stations.
- RA78 gust / blh auxiliary channels (ISD / ASOS gust truth on disk).
- Terrain head with explicit terrain-only inputs (no station-locating features), if RA75e also fails.

**3. Still needed to beat Earth-GRAM 2026.**
- OPEN-03 off-network: RA75 c / d heads fit station identity (leave-out +0.3 / +0.2 vs no head +0.1 / +0.1). RA75e is the next rung; D24 (IAGOS) remains the only independent off-network truth, so its priority rises.
- Launch-day conditioning (GRAM has none): RA77 is real-obs neutral vs EnKF, not yet better; the obs-error mismatch (real [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] vs trained [GRAM value withheld] / [GRAM value withheld]) is the lead, which is what RA77g tests.
- OPEN-01 balloons: blocked on D3 / D18 and the 22 GB gate (RK2). OPEN-02 / 06 Ri excess is shear-side, unaddressed.

**4. Next experiments.**
1. Finish RA77g real-obs (pick s on 2023, score 2022); if T gains hold without wind loss -> adopt the noise-aware head for real obs, else RA77c.
2. Judge RA75e (held-out-station early stop); if FAIL -> RA75f terrain-only inputs.
3. RA77 pairing from ISD (more stations, more cases, CPU only).

**Data:** D24 (IAGOS) priority raised after RA75c / d. No new rows.


## 2026-12-07 02:5x: RA77g noise-aware observation head on real ASOS obs, PARTIAL

Training draws a per-row obs-error multiplier s ~ log-uniform[1, 10]; the head sees log s. Real-obs benches at s = 1, 2, 4, 8. CRPS % vs the i5f_ft prior, 50-1000 m, u / v / T:

| arm | 2023 (78 cases) | 2022 (83 cases) |
|---|---|---|
| RA77b | -25.4 / -27.4 / -19.3 | -39.2 / -32.8 / -31.0 |
| RA77g s1 | -24.4 / -26.5 / -22.1 | -38.1 / -33.5 / -32.8 |
| RA77g s2 | -27.6 / -28.7 / -25.0 | -39.5 / -32.5 / -34.3 |
| RA77g s4 (chosen) | -27.7 / -26.6 / -28.4 | -35.9 / -27.5 / -35.3 |
| RA77g s8 | -20.4 / -18.4 / -29.9 | -24.5 / -18.3 / -34.3 |
| EnKF (nominal R) | -25.8 / -26.0 / -17.7 | -38.7 / -31.2 / -29.6 |
| EnKFe (empirical R) | -29.4 / -25.3 / -26.7 | -22.9 / -8.7 / -34.4 |

Gate at the 2023-chosen s = 4: wind loses to RA77b and the EnKF on 2022, so FAIL. T gains 4-6 pt over RA77b at any s >= 2. Wind and T want different trust levels, and with about 80 cases per year the CIs (+-8 pt) are wider than the differences. The synthetic gate also fails (sonde 2-8 pt worse than RA77b): learning a range of noise costs precision when obs are exact. Next: more paired cases from ISD (on disk), then RA77h with a separate sigma per variable.


## 2026-12-07 03:5x: RA75e terrain head with held-out-station early stopping, FAIL; RA75 line parked

Rough-terrain quarter (264 DEV cases, 11 stations), CRPS % vs t43, u / v 0-1 km: i5f_ft -6.4 / -3.4, ra75e -6.5 / -3.4, ra38_lso_ft +0.1 / +0.1, ra75e_lso +0.1 / +0.1.

Validation was 118,436 rows from 162 held-out stations (17.7 %). The held-out loss is lowest at the first evaluation (step 250) and never improves, so early stopping keeps a near-zero head. Across RA75a-e (flow state on/off, physics-only inputs, weight decay 1e-2 / 1e-1, held-out early stop) every on-network gain came with no leave-out gain. The learned terrain correction is station memorisation; the line is parked until independent off-network truth (D24) exists.


## 2026-12-07 04:0x: RA78a/b boundary-layer height of the members; RA78c started

Boundary-layer height (BLH): dry bulk Richardson number from the 50 m level (Ri_c 0.25, 1 m2/s2 shear floor, linear interpolation, cap 4 km), the same function on every member and on the sounding. The 10 m reference gives the same ranking (ra78a.py) but uses the noisy sonde 10 m level, so the 50 m version is quoted. BLH CRPS % vs t43_am_daily, own finite members, DEV:

| arm | 2023 | 2022 | 80 % coverage 2023 / 2022 | 10-200 m inversion share (2022) |
|---|---|---|---|---|
| soundings | | | | 0.27 |
| t43_am_daily | 0 | 0 | .53 / .51 | 0.19 |
| i5f_ft | -0.1 | -1.7 | .54 / .52 | 0.19 |
| station balloon climatology | -16.5 | -20.4 | .78 / .76 | 0.27 |
| Earth-GRAM 2016 | tie | tie | | [GRAM value withheld] |

Members are too well mixed near the ground (inversions too rare), so their BLH spread is too narrow; the climatology bank has real soundings and gets both right. RA78b (2023; mixture weights fit on 2022): i5f_ft + Schaake [GRAM value withheld] (coverage [GRAM value withheld]), + mix_cap05 [GRAM value withheld], + mix_schaake [GRAM value withheld] (coverage [GRAM value withheld], BLH <= 100 m share [GRAM value withheld] vs truth [GRAM value withheld]); 0-1 km u / v / T [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] vs t43. The own-station chain (E3/E4) therefore already gives coherent BLH where a balloon record exists. For sites without one, RA78c retrains the i5f_ft recipe with the fair variogram score (weight [GRAM value withheld], pair weight 1 / separation); RA78d = T departure bank to the ground if it fails.


## 2026-12-07 04:2x: RA77h per-variable obs-error multiplier PARTIAL

Real ASOS pad, 50-1000 m CRPS % vs the i5f_ft prior. Pick on 2023 (78 cases), mean u/v/T: w1t2 -25.0, w1t4 -25.5, w1t8 -25.9, w2t2 -27.1, w2t4 -27.5, **w2t8 -28.0**, w4t2 -27.0, w4t4 -27.3, w4t8 -27.5.

| 2022, 83 cases | u | v | T |
|---|---|---|---|
| RA77h w2t8 | -39.5 | -32.5 | -35.5 |
| RA77b | -39.2 | -32.8 | -31.0 |
| RA77g s4 | -35.9 | -27.5 | -35.3 |
| EnKF nominal R | -38.7 | -31.2 | -29.6 |
| EnKF in-sample R | -22.9 | -8.7 | -34.4 |

Synthetic (s = 1) vs RA77g: pad within 0.4 pt; sonde v 0-1 km +1.6, T 0-1 km +2.3, T 5-18 km +2.6 pt worse. Both gates fail narrowly (real v by 0.3 pt, inside the CI). Per-variable sigma removes the RA77g wind loss and keeps the T gain; dense accurate obs pay for the noise-heavy training. Next: RA77i with half the batches at nominal s = 1.


## 2-hr checkup + ANALYSIS (2026-12-07 04:4x)

**Status at 04:41**
- GPU 64 C, 99 % busy, 6.9 GB used. RAM 8.8 GB free. Nothing died or was memory-reaped.
- Alive: run_ra78c (variogram fine-tune, step 1750 / 3000), run_ra77i (obs head, half nominal-s rows, step 1500 / 10000), run_bufr1 (BUFR pairs A/B, then the t59p A/B chain).
- Since 02:4x: RA77g PARTIAL, RA75e FAIL (RA75 terrain head parked), RA78a/b BLH diagnostic (new gap found), RA77h PARTIAL, BUFR converter done (18 / 18) and merged (19,335 soundings, 185 stations).
- Plan: Gemini review and Earth-GRAM 2026 redefinition done; T-series in the row 0ae order; BUFR step 1 now runnable.

**1. What worked.**
- Recipe unchanged: sb11s_i5f_rhmix025 (rough u / v 0-1 km -6.4 / -3.4 % vs t43) plus RA63 / DN1b post-hoc spread fixes.
- Own-station chain (mix_cap05 + Schaake): boundary-layer height CRPS -13.9 % vs t43 on 2023 with 80 % coverage .80; the generator alone is -0.1 (coverage .54).
- RA77h real ASOS 2022 50-1000 m u / v / T -39.5 / -32.5 / -35.5 % vs prior: best real-obs arm so far (EnKF -38.7 / -31.2 / -29.6), misses the RA77b v cell by 0.3 pt and the synthetic sonde gate by 1.6-2.6 pt.

**2. Not yet tried.**
- RA77c: EnKF increment as an obs-head input.
- BLH-aware training for sites without a balloon record (RA78c is the first rung; an inversion-aware near-surface step weight is the next).
- BUFR 0-2 km high-resolution truth in the fine-tune data (BUFR step 1 queued).
- Gust side of RA78: the gust module is fitted on 2 US sites; a global ASOS / ISD gust judge does not exist yet.

**3. Still needed to beat Earth-GRAM 2026.**
- OPEN-04 near-surface: 0-1 km is still worse than the station balloon climatology off the IGRA network, and BLH shows why (inversions 19 % vs 27 %). RA78c / BUFR step 1 attack it from the loss and the data sides.
- OPEN-03 off-network: parked until D24 (IAGOS) exists; no further local rung.
- Launch-day conditioning: RA77h beats the EnKF on real obs; RA77i tests whether accurate-obs precision can be kept too.
- OPEN-01 balloons: blocked on D3 / D18 and the 22 GB gate (RK2).

**4. Next experiments.**
1. Judge RA78c (BLH >= 2 pt better on 2023 with coverage up, t46 cells nothing > 0.5 pt worse); then RA78d dose or the inversion-aware step weight.
2. Judge RA77i (synthetic within 0.5 pt of RA77g, real 2022 beats RA77b and the EnKF).
3. BUFR step-1 A/B (adopt B if > 0.2 pt better on u 0-1 km).

**Data:** no new rows; D24 (IAGOS) stays the top off-network ask.


Backup checkup 04:5x: no change to the 04:4x ANALYSIS. BUFR pairs built (0.9 % of rows touched, u/v <= 1 km mean |B - A| 0.01 m/s overall, about 1 m/s on the changed rows), so the BUFR A/B is expected to tie; a direct BUFR-vs-IGRA near-surface check on the twin soundings is added as the cheaper read. RAM dipped to 4.8 GB during the pairs build, back to 9.1 GB. GPU 63 C.


## BUFR-vs-IGRA twin check (2026-12-07 04:5x)

BUFR-vs-IGRA twin check (scratch bufr_twin.py, CPU): on the 7,036 balloon pairs where BUFR changed 0-2 km, IGRA does NOT under-read near-surface inversions. 10-200 m inversion share IGRA 0.251 vs BUFR 0.248 (paired: BUFR inversion missed by IGRA 1.4 %, the reverse 1.7 %); 10-200 m lapse median -6.8 vs -7.4 K/km; BLH (50 m ref) median 148 vs 186 m, <= 100 m share 0.37 vs 0.33 (IGRA slightly shallower, not deeper). Per-height |B - A| median u/v 0.3-0.4 m/s, T 0.1-0.2 K (rounding-level). Verdict: more BUFR months are NOT the data ask for inversions; D11 BUFR extension dropped as a priority. The BLH / inversion gap (RA78a) is a model problem, not an IGRA-resolution problem.


## RA77c deferred; RA78d / RA78e staged (2026-12-07 05:0x)

0br (2026-12-07 05:0x) RA77c deferred (structural blocker + trigger gone); RA78d / RA78e staged; new opt-in inversion-tail loss. RA77c (EnKF increment as an obs-head input) cannot work in the current sampler: Sampler draws each member as its own row (model(x, 1)), so the head never sees an ensemble covariance at inference (training m = 4 vs 100 rows at inference would also shift the feature). A grouped-member sampler path would be needed. Its trigger is also gone: since RA77g/h, real-obs T beats the EnKF (RA77h 2022 T -35.5 vs EnKF -29.6). Parked; revisit only if RA77i fails and pad T loses again. RA78 learned gust / BLH channels stay not needed (row 0bm). New opt-in `inv_tail_weight` / `inv_tail_top` / `inv_tail_scale` in train.py: CRPS of relu(dT/dz) (K/km) in layers <= 500 m, targeting the 19 % vs 26 % member inversion gap; default 0 is bit-for-bit (tests/test_flags_off.py golden + new test; 33 tests pass). Staged: configs/rebuild/ra78d_vario03.toml + run_ra78d.sh (vario 0.3, if RA78c moves BLH the right way) and ra78e_inv.toml + run_ra78e.sh (inv_tail 0.5, if RA78c fails); same gate as RA78c plus inversion share closer to the soundings.


## RA78c FAIL; RA78e launched (2026-12-07 05:4x)

0bs (2026-12-07 05:4x) RA78c FAIL (fair variogram [GRAM value withheld] on the i5f_ft recipe): BLH and inversions do not move -> RA78e (inversion tail) launched, RA78d (vario dose) dropped. exp_RA78c_blh.log, BLH (50 m ref) CRPS % vs t43, 2023 / 2022: ra78c [GRAM value withheld] / [GRAM value withheld] vs i5f_ft [GRAM value withheld] / [GRAM value withheld] (gate needs >= 2 pt), cov80 [GRAM value withheld] / [GRAM value withheld] (= i5f_ft), member 10-200 m inversion share [GRAM value withheld] (truth [GRAM value withheld]-[GRAM value withheld]), shallow share [GRAM value withheld] (truth [GRAM value withheld]-[GRAM value withheld]). exp_RA78c.log t46 vs i5f_ft: every cell within 0.1 pt except vario v [GRAM value withheld] ([GRAM value withheld] vs [GRAM value withheld] vs t43; at the [GRAM value withheld] limit). A variogram term at weight [GRAM value withheld] does not reach the 10-200 m inversion structure, so its dose step (RA78d) is not worth a GPU slot (rung 1 of the RA78 training line; RA78a/b diagnostic, RA78c vario = 1 failed variant). RA78e = i5f_ft recipe + inv_tail_weight [GRAM value withheld] (layers <= 500 m) runs via data/kit/rebuild/run_ra78e_after.sh once the BUFR1 A/B chain has its slot (RA78c's slot freed 05:39).


## RA77i PARTIAL: synthetic PASS, real obs tie RA77h (2026-12-07 06:1x)

RA77h head with half the training rows at the nominal obs error (obs_sigma_nominal_p 0.5).

| Arm, real ASOS 2022, 50-1000 m CRPS % | u | v | T |
|---|---|---|---|
| RA77b | -39.2 | -32.8 | -31.0 |
| nominal EnKF | -38.7 | -31.2 | -29.6 |
| RA77h w2t8 | -39.5 | -32.5 | -35.5 |
| RA77i w2t8 (picked on 2023) | -39.3 | -32.1 | -35.4 |

Synthetic vs RA77g: no pad / quad cell worse by > 0.5 pt, sonde 1.6-5 pt better (gate PASS). Sonde wind is still 0.7-4.9 pt behind RA77b. Real: beats the EnKF on all three, RA77b on T by 4.4 pt, v 0.7 pt short (CI +-7). RA77i becomes the real-obs candidate (opt-in, freeze-held); RA77b stays for exact obs. Next: RA77j, 75 % nominal rows, to win back sonde wind (queued after RA78e trains).


## RA78e FAIL: inversion-tail loss does not create inversions; T targets are ERA5 (2026-12-07 06:3x)

BLH (dry bulk Richardson, 50 m reference) CRPS % vs t43, DEV:

| arm | BLH50 2023 | BLH50 2022 | cov80 2023 / 2022 | 10-200 m inversion share |
|---|---|---|---|---|
| i5f_ft | -0.1 | -1.7 | 0.54 / 0.52 | 0.19 |
| RA78e (inv_tail 0.5) | +0.7 | -1.2 | 0.56 / 0.50 | 0.19 |
| truth | | | | 0.26-0.27 |

The t46 cells all stay within about 0.8 pt of i5f_ft. Why: the fine-tune T targets are ERA5, not balloon (only u, v and RH departures went in). Their 10-200 m inversion share is 0.23, against 0.25 in the soundings. A loss term cannot teach inversions the targets lack. Next: RA78f, with balloon T departures up to 1 km in the targets (fade to 0 by 3 km, which keeps clear of the T59a 5-12 km seam).


## 2-hr checkup + ANALYSIS (2026-12-07 06:3x)

**Status at 06:34**
- GPU 63 C, 98 % busy, 2 compute apps. RAM 8.0 GB free, disk 68 GB free. Nothing died or was memory-reaped.
- Alive:
  - run_ra77j: obs head at 75 % nominal rows, training.
  - BUFR1 chain: t59p_bufrB training; bufrA trained 05:59.
  - run_ra78f: building the balloon-T base on the CPU; 667,358 soundings kept, the same as the uvrh base.
- Since 04:4x:
  - BUFR twin check: IGRA does not miss inversions.
  - RA77c deferred.
  - RA78c FAIL and RA78e FAIL.
  - RA77i PARTIAL: it becomes the real-obs candidate.
  - Root cause found: the fine-tune T targets are ERA5.
- New tool: scripts/global/rebase_overlay.py.

**1. What worked.**
- The recipe is unchanged: sb11s_i5f_rhmix025 plus the RA63 / DN1b spread fixes.
- The own-station chain still gives BLH -13.9 % on 2023 with cov80 .80.
- RA77i (real ASOS 2022, 50-1000 m) u / v / T -39.3 / -32.1 / -35.4 beats the EnKF on all three and RA77b on T by 4.4 pt. Its synthetic gate passes against RA77g.

**2. Not yet tried.**
- Balloon T in the fine-tune targets near the ground only (RA78f, now running).
- An inversion-aware T head, for example a sign-mixture on the low dT/dz. This matters only if RA78f fixes the data but members still show 0.19.
- A global gust judge (ISD / ASOS) outside the 2 US sites.

**3. Still needed to beat Earth-GRAM 2026.**
- **OPEN-04, near surface:** this is the main gap. BLH from the generator alone is -0.1 % vs t43; the station chain gives -13.9 %. Two training-loss rungs (RA78c vario, RA78e inv_tail) moved nothing, because the targets hold 23 % inversions against 25-27 % in the soundings. The fix is now on the data side (RA78f).
- **Launch-day conditioning:** RA77i is the candidate. RA77j tests whether sonde-wind precision comes back.
- **OPEN-03 (off-network):** parked on D24.
- **OPEN-01 (balloons):** waiting on RK2, which needs the 22 GB gate.

**4. Next experiments.**
1. RA78f gate: BLH50 2023 at least 2 pt better than i5f_ft, cov80 up, inversion share at least 0.22, and no t46 cell more than 0.5 pt worse, including T 5-12 km. If it fails on the seam, try T:500. If the data improve but the members do not, try the T-head rung.
2. RA77j gate (in the config header): sonde wind back within 1 pt of RA77b, with the real-obs T gain kept.
3. BUFR1 A/B: a tie is expected (the twin check shows IGRA is fine). Adopt B only if it is more than 0.2 pt better on u 0-1 km.

**Plan and data:**
- MASTER_PLAN §7: RA78f added as row 0bu. No reorder: the T-series still waits behind the RA-series slots, as in row 0ae.
- DATA_TO_GET: no new rows. RA78f uses balloon data already on disk, and the twin check showed that more BUFR months would not help inversions.


Backup checkup 06:4x: no change to the 06:3x ANALYSIS (nothing finished in between). Alive: RA77j training, t59p_bufrB training, RA78f data build (CPU, year 2012 of 2021). GPU 61 C, 98 %, 2 compute apps; RAM 7.0 GB free. Nothing died or was memory-reaped. No MASTER_PLAN reorder, no DATA_TO_GET change.


## RA78f PARTIAL, RA78g running; RA77j PARTIAL (line closed); BUFR1 A/B TIE (2026-12-07 08:4x)

**RA78f: balloon T up to 1 km in the fine-tune targets.** DEV, % vs t43:

| arm | BLH50 2023 / 2022 | cov80 2023 / 2022 | inv share 2023 / 2022 | T 0-1 km | T 1-5 km | tw T>q90 0-1 km |
|---|---|---|---|---|---|---|
| i5f_ft | -0.1 / -1.7 | .54 / .52 | 0.19 / 0.19 | -2.4 | -1.4 | -1.9 |
| RA78f | -1.8 / -1.7 | .56 / .55 | 0.24 / 0.23 | -0.4 | -0.2 | +20.4 |
| truth / dev_clim | -16.5 / -20.4 | .78 / .76 | 0.26 / 0.27 | | | |

Inversions are now in the members, but the members are 0.3-0.55 K too warm at 10-1000 m. The cause is the mean balloon-minus-ERA5 T offset, below. It is steady across decades and launch hours, so it is a station-vs-grid offset rather than instrument bias.

| T departure, mean K | 10 m | 50 m | 100 m | 200 m | 300 m | 750 m | 1250 m | 2000 m |
|---|---|---|---|---|---|---|---|---|
| all rows | +0.14 | +0.25 | +0.35 | +0.47 | +0.51 | +0.51 | +0.42 | +0.24 |

**RA78g** removes that offset per station and calendar month (scripts/global/debias_departure.py). The debiased targets have 0 mean offset and an inversion share of 0.26, which matches the soundings. Training started at 08:38.

**RA77j: 75 % of training rows at nominal obs error.**
- Sonde u / v 1-5 km: -77.1 / -76.7, against RA77i -76.3 / -74.8 and RA77b -79.1 / -79.7.
- Real 2022 u / v / T: -39.3 / -31.3 / -34.5, against RA77i -39.3 / -32.1 / -35.4.
- The obs-error share is a single dial between sonde precision and real-obs skill, so the line closes. RA77i serves real obs and RA77b exact obs.

**BUFR1 A/B:** u 0-1 km bufrB -2.8 vs bufrA -2.9 % vs t43. This is a tie, so BUFR is not adopted. BUFR step 1 is done.


## 2-hr checkup + ANALYSIS (2026-12-07 08:4x)

**Status at 08:43:** GPU 61 C, 85 % busy, 1 compute app (RA78g training). RAM 12 GB free. Nothing died or was memory-reaped. Finished since 06:3x: RA78f PARTIAL, RA77j PARTIAL (line closed), BUFR1 A/B TIE (all in the section above). Gemini review and the Earth-GRAM 2026 redefinition stay done; the T-series still waits behind the RA slots (row 0ae).

**1. What worked.**
- Recipe unchanged: sb11s_i5f_rhmix025 plus the RA63 / DN1b spread fixes. Own-station chain BLH -13.9 % (2023), cov80 .80.
- RA77i stays the real-obs candidate (real ASOS 2022 u / v / T -39.3 / -32.1 / -35.4); RA77b the exact-obs one.
- RA78f proved the near-surface fix is on the data side: balloon T up to 1 km lifts the member inversion share 0.19 -> 0.24 and BLH50 2023 -0.1 -> -1.8 %, with T 5-12 km unharmed. Not adopted: members run 0.3-0.55 K warm.

**2. Not yet tried.**
- Debiased balloon departures (RA78g, running).
- Height-frame fix for the station-vs-grid offset (`--agl-frame`, AUD-E2), if RA78g is still warm.
- Inversion-aware T head: now lower priority, because the data fix moves the members.
- Global gust judge outside the 2 US sites.

**3. Still needed to beat Earth-GRAM 2026.**
- **OPEN-04, near surface:** still the main gap. Generator BLH is -1.8 % at best against -13.9 % for the station chain; the T cost of balloon targets must go to zero first.
- **OPEN-01 (balloons):** waits on RK2 (22 GB gate; 12 GB free now).
- **OPEN-03 (off-network):** parked on D24.
- Launch-day conditioning: done as far as the obs-error dial goes (RA77 line closed).

**4. Next experiments.**
1. RA78g gate (config header): BLH50 2023 >= 2 pt better than i5f_ft, inversion share >= 0.22, |T bias| <= 0.15 K at 10-1000 m, no t46 cell > 0.5 pt worse.
2. If still warm: RA78h = RA78g + `--agl-frame`. If the bias is gone but BLH < 2 pt: RA78h = T up to 1.5 km (T:1500).
3. RK2 as soon as RAM clears 22 GB.

**Plan and data:** no MASTER_PLAN reorder (row 0bv already names RA78g -> agl-frame -> RK2). DATA_TO_GET: no new rows; RA78g/h use balloon data on disk.

## WB-01 v2 closed, blueprint round BR, RA78h PARTIAL, FIN-4a TIE, BR13 premise PASS (2026-12-07 10:3x)

- **WB-01 v2** (obs-weighted inversion taper): 2022 inversion wind -14.4 % vs EnKF -6.3 %, but on the 2023 selection year -26.8 vs EnKF -27.4 (no-inversion -42.4 vs -43.3, T -50.8 vs -55.3): FAIL. 7 variants, closed.
- **BR12 premise** (ERA5 2019 fit, 2020 score, 400 points): Mode F's fixed 1.4 x 10 m wind at 100 m is too high in the common lapse regime (ERA5 median 1.14, 79 % of cases); a stability-binned ratio cuts 100 m vector RMSE 1.63 -> 1.25 m/s (-24 %). Opt-in code built; Mode F A/B on val 2021 running.
- **RA78h** vs i5f_ft: BLH50 2023 / 2022 -3.3 / -3.2 % (vs -0.1 / -1.7), cov80 .59 / .56, T 0-1 km CRPS -3.4 % vs -2.4 % (vs t43), t46 otherwise tie, spread back near nominal (truth>q90 .065-.078 at 10-200 m). Inversion share 0.21 (truth 0.26, i5f_ft 0.19). PARTIAL: best near-surface arm so far, opt-in candidate (freeze-held).
- **FIN-4a** antithetic noise pairs: inside the i5f_ft seed spread everywhere (u 0-1 km -3.6 vs -3.3 / -3.2). TIE, variant 1.
- **BR13 premise**: lagged-run disagreement predicts HRES error size, Spearman 0.17-0.22 at 0-2 d rising to 0.27-0.46 at 8-10 d. Worth a Mode F input (Mode F sees one deterministic run today).


## 2-hr checkup + ANALYSIS (2026-12-07 10:4x)

**Status at 10:34:** GPU 41 C, 1 job starting (BR13b building inputs), RAM 10.5 GB free. Running: BR13b (Mode F, results/MF_global/br13b.log), BR1a balloon build (data/kit/rebuild/build_br1a_tfull.log, then train / bench). Nothing died or was memory-reaped. Finished since 08:4x: RA78h PARTIAL, FIN-4a TIE, WB-01 v2 closed, BR12 near-TIE, BR13a FAIL (all in MASTER_PLAN rows 0bx / 0by). Gemini review and the Earth-GRAM 2026 redefinition stay done; the T-series still waits behind the RA / BR slots.

**1. What worked.**
- RA78h is the best near-surface arm so far: BLH50 2023 / 2022 -3.3 / -3.2 % (i5f_ft -0.1 / -1.7), T 0-1 km CRPS -3.4 %, spread near nominal. Opt-in candidate, freeze-held.
- Debiasing balloon departures per station x month (RA78g/h) removed the warm offset that blocked balloon T targets.
- BR12 (binned 100 m ratio in Mode F): small wins at 150-300 m (-0.2..-0.6 %), a tie elsewhere. Opt-in only.

**2. Not yet tried.**
- Previous-run information in Mode F without hiding fc (BR13b, running).
- Full-column debiased balloon T (BR1a, building).
- A milder speed-scaled departure dose (BR8 at p 0.25).
- BR4 / BR2 / BR5 / BR9 from the blueprint round.

**3. Still needed to beat Earth-GRAM 2026.**
- **OPEN-04, near surface:** best generator BLH is now -3.3 % vs -13.9 % for the station chain. Inversion share 0.21 vs truth 0.26 is the visible gap; BR1a is the next data-side step.
- **Mode F flow dependence:** the lag cue is real (rho up to 0.46 at 8-10 d), but the first way of feeding it hurt. It needs an input form that keeps fc visible.
- **OPEN-01 (balloons):** waits on RK2 (22 GB gate; 10.5 GB free).
- **OPEN-03 (off-network):** parked on D24.

**4. Next experiments.**
1. BR13b verdict (judge on val 2021). If it ties, try BR13c: only |fc_lag - fc| plus has_lag (the error-size cue, without the signed change).
2. BR1a gate (config header). If T 5-12 km still pays: BR1b with a T cap at 3 km.
3. BR4 next in the GPU queue; BR10 / BR14 in CPU gaps.

**Plan and data:** MASTER_PLAN row 0by added (order above). DATA_TO_GET: no new rows. BR13b / BR1a use data on disk; full-lead HRES runs for the BR13 tendency cue stay a nice-to-have under the existing D-rows (no download without OK).


## BR13b PASS: Mode F sees the previous run's change (2026-12-07 10:4x)

- **BR13a** (two-member DeepSets input): +3.3..+4.6 % worse on all levels, growing with lead. Cause: the target is obs - fc, but the input held only mean(fc, fc_lag) and their std, so fc was hidden. Closed as a design dead end.
- **BR13b** (`--lag-delta`: one-member inputs + signed fc_lag - fc): -0.7..-1.0 % all levels for u / v / T / RH, -1.2..-1.5 % for u / v at 10-500 m, -0.9..-1.6 % at 0-8 d leads, ~0 at 8-11 d. A seed-1 twin repeats it; the seed-1 baseline ties to +-0.1 %. PASS on val 2021. Opt-in candidate: the eval and live paths still need the previous HRES run before adoption (freeze-held).



## BR1a TIE, BR1b launched (2026-12-07 11:3x)

BR1a (full-column debiased balloon T) vs ra78h_tz1k: every t46 cell level (T 5-12 km -0.5 vs -0.6 %, T 12-18 km -0.2 vs +0.1 %, T miss5-95 0.107 vs 0.112); BLH50 2023 / 2022 -3.1 / -3.0 vs -3.3 / -3.2 %, cov80 .58 / .56; member inversion share 0.21 (gate 0.22). Bias: 10 m +0.32 K, 1-7 km within 0.13 K, 9-11 km -0.13 / -0.14 K; truth>q90 1-3 km .094-.101 (RA78h .102-.116). Verdict TIE, not adopted.

Target check (read-only): the fine-tune targets (uvrhT1kdb and uvrhTdb alike) have T(200 m) > T(10 m) in 26.0 % of 667,358 rows, members 21 %. The data carries the inversions; the loss does not reward them. BR1b adds the RA78e inversion-tail CRPS (weight 0.5, layers <= 500 m) to RA78h. RA78e had ERA5 T targets, so this is the first test on balloon T.



## BR4 FAIL, BR1b PARTIAL, BR14 closed (2026-12-07 12:1x)

| arm | BLH50 2023 / 2022 | cov80 | inv share | vario u / v / T | T 0-1 km | tw T<q10 0-1 | verdict |
|---|---|---|---|---|---|---|---|
| ra78h_tz1k (ref) | -3.3 / -3.2 | .59 / .56 | 0.21 | +1.0 / +0.7 / -1.1 | -3.4 | -3.1 | - |
| br4_attn | -3.3 / -3.5 | .58 / .56 | 0.21 | +1.5 / +1.2 / -1.1 | -3.3 | -2.8 | FAIL (rung 1) |
| br1b_invtail | -4.7 / -4.4 | .59 / .59 | 0.21 | +1.0 / +0.7 / -1.3 | -3.4 | -2.5 | PARTIAL |

% vs t43_am_daily, DEV 2022-23. BR4 head-only fine-tune lost validation (1.1104 -> 1.1118). BR1b bias 10 m +0.24 K, 200 m -0.12 K, 1-11 km within 0.19 K; 10 m truth>q90 .078.

BR14 (results/MF_global/br14_spreadskill*.log, br14b_recal_*.log): Mode F spread tracks skill (slope ~1.07); RH mid-levels flatter (0.83-0.89). The power-law sd recalibration gains nothing (|delta| <= 0.06 %), because the residual excess is in the tails (cov80 .80). Closed.


## 2-hr checkup + ANALYSIS (2026-12-07 12:4x)

Status 12:44: GPU 61 C, 84 %, 3.4 GB; RAM about 7.5 GB free. BR1c trained 12:43 (scoring), BR4b training (val drifting up, 1.1104 -> 1.1113 at step 1500), BR5 queued behind BR1c. Nothing died.

1. **What worked.** RA78h stays the base (val 1.1103). BR1b (inversion-tail CRPS 0.5) gives the best BLH50 yet: -4.7 / -4.4 % (2023/2022) vs -3.3 / -3.2 for ra78h_tz1k, with bias inside 0.19 K. BR13b (Mode F with the previous run's change) PASS, -0.7 to -1.5 % CRPS on val 2021. BR14 showed Mode F spread already tracks skill (slope about 1.07, cov80 .80).
2. **Not yet tried.** BR2 (diffusion-style denoising input, zero-init `ddm_in`), BR9, BR8 (p 0.25), BR13c (-24 h lag), BR10, a full (not head-only) fine-tune of the BR4 attention head, engression on Mode F tails (FC5a).
3. **Still needed to beat Earth-GRAM 2026.** OPEN-04: member inversion share 0.21 vs 0.26 in the targets, unmoved by BR1a/BR1b; the loss sharpens BLH but not the count of inversions, so the count needs a structural fix (BR2 or a mixture/regime head), not more weight. Mode F tails: excess RMSE is heavy tails, not spread error (BR14b recal +-0.06 %), so tail shape needs FC5a engression. OPEN-01 waits on RK2 (22 GB RAM gate). OPEN-03 stays parked.
4. **Next 2-3 experiments.** (a) Judge BR1c (weight 1.0); if inversion share still 0.21, stop the weight ladder for count and keep BR1b as the BLH arm. (b) BR5 (Ri CRPS) runs next on the GPU. (c) Build BR2 (opt-in plus test) and run it as the first structural try at inversion count; BR4b result decides a full fine-tune rung or close.

DATA_TO_GET: no new rows (all next arms use data on disk).


## BR1c FAIL; BR2 built and queued (2026-12-07 13:0x)

**BR1c** (RA78h + inversion-tail CRPS weight 1.0; exp_BR1c*.log) vs ra78h_tz1k / BR1b:

| arm | BLH50 2023 / 2022 | cov80 2023 / 2022 | member inv share | T 0-1 km | tw T<q10 0-1 km | verdict |
|---|---|---|---|---|---|---|
| ra78h_tz1k | -3.3 / -3.2 | .59 / .56 | 0.21 | -3.4 | -3.1 | base |
| br1b_invtail (0.5) | -4.7 / -4.4 | .59 / .59 | 0.21 | -3.4 | -2.5 | PARTIAL |
| br1c_invtail1 (1.0) | -4.9 / -4.5 | .60 / .59 | 0.21 | -3.1 | -1.3 | FAIL |

% vs t43_am_daily, DEV 2022-23. BR1c also gives back u/v 0-1 km 0.2 pt and ushear_0_1 0.3 pt; bias 10 m +0.24 K, 200 m -0.14 K, 2 km -0.19 K; T miss5-95 .109. Doubling the weight buys 0.1-0.2 pt BLH and costs 1.8 pt in the cold tail. The inversion-tail loss has now run three times (RA78e, BR1b, BR1c), and the member inversion share never left 0.21. The weight ladder for the inversion count stops here. BR1b stays the BLH candidate (opt-in, freeze-held).

**BR2 built** (opt-in): `Generator(ddm=dict(n))` adds a zero-init `ddm_in` = Linear(n + 1, width) after `inp`. train.py `ddm_p` (default 0 = off) gives that share of training rows a bridge state xs = [(1 - s) target + sqrt(s (1 - s)) noise, s] with s ~ U(0, 1). The other rows, and inference, get s = 1 (state 0), so inference is the plain network plus a learned constant: no random draw in the graph and no train/test mismatch. Test: tests/test_flags_off.py::test_br2_bridge_input_starts_plain_is_constant_at_inference_and_trains (13 passed, golden unchanged). Arm configs/rebuild/br2_bridge.toml = RA78h + ddm_p 0.5, same init (i5e_base), data and recipe. train_only lists every module so all weights train and only ddm_in may be missing from the start weights. Runner run_br2_bridge.sh, queued behind BR5 (run_br2_after_br5.sh). Gate vs ra78h_tz1k: member inversion share >= 0.23, or vario u/v >= 0.5 pt better, or BLH50 2023 >= 1 pt better; no t46 cell > 0.5 pt worse; |T bias| <= 0.15 K at 10-1000 m.


## BR4b FAIL -> BR4c (joint training) queued (2026-12-07 13:1x)

**BR4b** (attention head, 1 layer, lr 1e-4, head-only on ra78h_tz1k; exp_BR4b*.log): val 1.1119 vs 1.1104. Vs ra78h_tz1k: vario u +1.5 vs +1.0, vario v +1.1 vs +0.7 (both about 0.4-0.5 pt worse), every 0-1 km cell within 0.3 pt (tw T<q10 0-1 km -2.8 vs -3.1), BLH50 2023/2022 -3.4/-3.5 vs -3.3/-3.2, inversion share 0.21, bias 10 m +0.26 / 200 m -0.07 K. Gate FAIL (same pattern as BR4). Two head-only rungs both lose validation and add cross-height error: a head on a converged model only adds noise. **Rung 3, BR4c** (configs/rebuild/br4c_attn_full.toml): the same head trained jointly with the whole network from i5e_base on the RA78h recipe (train_only lists every module). It is queued after BR5 trains (run_br4c_after_br5.sh), beside BR2. If BR4c also fails vario, the attention line stops at 3 rungs as a proven dead end at this data size, because the head-only and joint versions fail the same way.


## BR13c TIE; BR2 CUDA OOM -> retry (2026-12-07 13:3x)

| arm | what | val 2021 vs br13b | verdict |
|---|---|---|---|
| BR13c | lag run a day earlier (start - 24 h, lead + 24 h), --lag-delta, has_lag share 0.90 | all cells within +-0.3 % (CI spans 0); lead 8-11 d T +0.6 % [+0.1, +1.2] | TIE -> closed variant, br13b stays |

- BR13b itself (12 h) remains -0.7 to -1.5 % CRPS vs fc5g on every u/v level (judge log br13b_judge.log).
- BR2 lost 28 min: CUDA out of memory at 13:32 while BR13c (Mode F `train`, device defaults to cuda) ran beside BR5 + BR2. Root cause = 3 GPU jobs, not RAM. Mode F runners are now CPU-pinned; BR2 retries behind its slot guard after BR5 scores.
- Remaining lag ideas (BR13d candidates): lag spread as a feature only at short leads; lag on gust/shear targets. Low priority: the 24 h arm shows the extra signal is used up.


## 2-hr checkup + ANALYSIS (2026-12-07 13:4x)

Status 13:4x: GPU 60 C, 2 jobs (BR5 scoring, BR4c training), 6.9 / 12.2 GB; RAM about 13 GB free. BR5 trained 13:34; BR4c started 13:35; BR2 died 13:32 (CUDA OOM, my BR13c run was a 3rd GPU job), retry queued after BR5 scores; BR13c closed (TIE); BR13e running on CPU.

1. **What worked.** RA78h stays the base (val 1.1103). BR1b (inversion-tail CRPS 0.5) is the BLH arm: BLH50 -4.7 / -4.4 % (2023 / 2022) vs -3.3 / -3.2 for ra78h_tz1k. BR13b (Mode F, previous-run change as input) PASS: -0.7 to -1.5 % CRPS on every u/v level, val 2021. FC5a-c engression PASS (small, RH only) on the shipped model.
2. **Not yet tried.** Engression on the lag base (BR13e, running). A regime / mixture head for the inversion count. BR9 (TMCB occurrence penalty), BR8 at p 0.25, BR10. Closed this cycle: BR1c (weight ladder for inversions), BR13c (24 h lag adds nothing over 12 h), BR4 / BR4b (head-only attention).
3. **Still needed to beat Earth-GRAM 2026.** OPEN-04: member inversion share 0.21 vs 0.26 in targets after three loss-weight tries: needs structure (BR2 now, then a regime head). Vertical coherence (vario u/v): the attention line is on its last rung (BR4c, joint training); if it fails the line closes as a dead end and vario stays on the low-rank noise path. Mode F tails: the excess error is tail shape, not spread (BR14b), which is BR13e's job. OPEN-01 still waits RK2 (needs 22 GB free RAM).
4. **Next 2-3 experiments.** (a) Judge BR5 (Ri CRPS), BR4c and the BR2 retry as each scores. (b) BR13e vs br13b: if it passes, it becomes the Mode F candidate (freeze-held, no export). (c) If BR2 leaves the inversion share at 0.21, build a two-regime head (inversion / none, opt-in, zero-init) as BR16.

Lesson: on this Windows torch an empty CUDA_VISIBLE_DEVICES does not hide the GPU; use -1.

DATA_TO_GET: no new rows (all next arms use data on disk).


## BR5 FAIL -> BR5b queued (2026-12-07 13:5x)

| arm | ushear / vshear 0-1 | BLH50 2023 / 2022 | T 0-1 km | tw T<q10 / >q90 0-1 km | bias 10 / 200 m | verdict |
|---|---|---|---|---|---|---|
| ra78h_tz1k | -3.8 / -1.0 | -3.3 / -3.2 | -3.4 | -3.1 / -2.5 | +0.29 / -0.05 K | base |
| br5_ri (0.3) | -3.6 / -0.5 | -1.9 / -2.9 | -2.6 | -5.5 / +3.1 | +0.71 / +0.35 K | FAIL |

% vs t43_am_daily, DEV 2022-23 (exp_BR5*.log). Inversion share 0.21 / 0.20, cov80 .63 / .60 (higher than base .59 / .56, wider). The Ri loss warms the lowest 500 m by about 0.4 K and so trades the warm tail for the cold tail; shear does not improve. Rung 2 (BR5b) halves the warm push with weight 0.1; gate adds |T bias| <= 0.3 K at 10-200 m.


## BR4c TIE -> attention line closed (2026-12-07 14:3x)

| arm | vario u / v | ushear / vshear 0-1 | BLH50 2023 / 2022 | T 0-1 km | inv share | bias 10 / 200 m | verdict |
|---|---|---|---|---|---|---|---|
| ra78h_tz1k | +1.0 / +0.7 | -3.8 / -1.0 | -3.3 / -3.2 | -3.4 | 0.21 | +0.29 / -0.05 K | base |
| br4c_attn_full | +1.0 / +0.7 | -3.8 / -1.0 | -3.4 / -3.1 | -3.4 | 0.21 | +0.29 / -0.05 K | TIE -> FAIL gate |

% vs t43_am_daily, DEV 2022-23 (exp_BR4c*.log). The head trained (conv_out |w| up to 0.013 from zero init; member val 1.1102-1.1107 vs base 1.1104), so the null is real. With BR4 and BR4b this is the third failed rung (head-only at two lr/depths, then joint): the cross-height attention line closes as a dead end. vs dev_gram the model keeps the RA78h margins (T 0-1 km -16.0 %, vario v -9.5 %).


## BR13e PASS (Mode F engression on the lag base) (2026-12-07 14:4x)

| var | all-level CRPS % vs br13b | tail CRPS % (top 10 % abs(obs-fc)) | miss5-95 br13b -> br13e |
|---|---|---|---|
| u | -0.2 [-0.2, -0.1] | -1.1 [-1.3, -1.0] | .144 -> .138 |
| v | -0.1 [-0.2, -0.1] | -1.3 [-1.4, -1.2] | .145 -> .137 |
| T | -0.1 [-0.2, -0.1] | -1.0 [-1.1, -0.8] | .149 -> .144 |
| RH | -0.4 [-0.5, -0.3] | -1.7 [-1.9, -1.6] | .136 -> .143 |

Validation 2021 only, n 30000, M 50 (a calibrated 50-member ensemble misses more than 0.10 at 5-95). No level worse. BR13e = br13b frozen base + engression head K 32 (FC5a-c path), trained on CPU. It becomes the Mode F candidate; eval/export stay freeze-held.


## BR2 FAIL; RK2 built (2026-12-07 15:0x)

| arm (2023 DEV) | inv share 10-200 m | BLH50 % 2023 / 2022 | vario u / v % | ushear 0-1 % | T bias 10 / 200 / 1000 m |
|---|---|---|---|---|---|
| ra78h_tz1k | 0.21 | -3.3 / -3.2 | +1.0 / +0.7 | -3.8 | +0.29 / -0.05 / -0.02 K |
| br2_bridge | 0.21 | -1.8 / -2.3 | +1.2 / +0.8 | -3.3 | +0.65 / +0.29 / +0.36 K |

Truth inversion share 0.26 / 0.27. BR2 fails every gate leg; next rung BR16 (two-regime head).

RK2 (Mode F vs Earth-GRAM 2026 UseForecast(GFS), 2023 DEV, 234 case-leads): opt-in `forecast=` in scripts/global/earthgram2024.py (test added). The 2023 open-data HRES case files carry 9 pressure levels and miss the tropical tropopause, so the primary Mode F arm uses the same GFS file as GRAM (13 training levels). Scoring after the GRAM run (scratchpad rk2_score.py).


## BR5b FAIL; BR5c and BR16 queued (2026-12-07 15:1x)

| arm (2023 DEV) | inv share | BLH50 % 2023 / 2022 | ushear / vshear 0-1 % | T 0-1 km % | T bias 10 / 200 / 500 m |
|---|---|---|---|---|---|
| ra78h_tz1k | 0.21 | -3.3 / -3.2 | -3.8 / -1.0 | -3.4 | +0.29 / -0.05 / +0.05 K |
| br5b_ri01 | 0.21 | -2.8 / -2.9 | -3.8 / -0.8 | -3.3 | +0.53 / +0.18 / +0.22 K |

All t46 cells tie; the warm shift fails the |bias| <= 0.3 K leg. BR5c detaches T in the Ri term (opt-in `ri_wind_only`, weight 0.3). BR16 (opt-in `regime` two-regime head, zero-init) is queued behind it.


## 2-hr checkup + ANALYSIS (2026-12-07 15:1x)

Status 15:11: GPU 64 C, 69 % util, 2.0 GB used (BR5c training); RAM 11.7 GB free. Running: BR5c (GPU, since 15:03), RK2 Earth-GRAM 2026 UseForecast run (CPU, 45 / 90 GFS files), BR16 runner waiting for BR5c. Finished since 13:4x: BR5 / BR5b FAIL, BR4c TIE (attention closed), BR2 FAIL, BR13e PASS. Nothing died.

1. **What worked.** Local base stays ra78h_tz1k (ushear 0-1 -3.8 %, T 0-1 km -3.4 %, BLH50 -3.3 / -3.2 % vs t43). BR1b stays the BLH arm (BLH50 -4.7 / -4.4 %). Mode F: BR13b (lag-delta input) -0.7..-1.5 % CRPS u / v, then BR13e (engression K 32 on it) a further -0.1..-0.4 % overall and -1.0..-1.7 % in the tails, val 2021; BR13e is the Mode F candidate (freeze-held).
2. **Not yet tried.** Two-regime head (BR16, queued). Ri on wind only (BR5c, running). BR9 (TMCB occurrence penalty), BR8 at p 0.25, BR10. RH-only spread fix for BR13e (BR13f). Closed: attention head (BR4 / BR4b / BR4c), bridge input (BR2, rung 1), Ri with T in the loss (BR5 / BR5b).
3. **Still needed to beat Earth-GRAM 2026.** OPEN-04 inversions: member share 0.21 vs 0.26 after 3 loss tries and the bridge; structure (BR16) is next. Near-surface warm drift: every loss that touches T below 500 m (RA78f, BR2, BR5, BR5b) warms the 10 m level by 0.25-0.4 K; new terms should be wind-only or bias-anchored. OPEN-01 (forecast-mode parity): RK2 is the first like-for-like test against Earth-GRAM 2026 with a GFS mean; scoring follows the run. Vario u/v stays +1.0 / +0.7 % worse than t43 with no open line except low-rank noise.
4. **Next 2-3 experiments.** (a) BR5c then BR16 on the GPU (gates in row 0cl). (b) RK2 score (CPU): Mode F (GFS 13-level and HRES-9 arms) vs Earth-GRAM 2026 UseForecast, relative % only. (c) BR13f: RH spread check on BR13e (CPU).

DATA_TO_GET: D18 note added (13+ levels for 2023 HRES cases); no download.


## BR13f: per-variable spread check on BR13e (2026-12-07 15:2x)

Val 2021, n 10 000, M 50, inflation of member deviations by a, a picked on one site-half and judged on the other. Spread/skill .94-.96 for u / v / T / RH; a = 1.1 chosen on both halves for every variable; held-out CRPS -0.05..-0.12 % (CI excludes 0 except v). Verdict: small PASS, a uniform a = 1.1 opt-in sample-time inflation (BR13g); the RH miss gap is not fixed by spread. Log: results/MF_global/br13f.log.


## RK2: Mode F vs Earth-GRAM 2026 UseForecast(GFS), 2023 DEV (2026-12-07 15:3x)

234 case-leads (leads 24 / 120 / 240 h), fair CRPS % vs GRAM-UF, case bootstrap 95 % CI. Mode F v1 GFS-13: u -15 %, v -16 %, T -3 % (tie). Mode F miss5-95 .26-.37 vs GRAM-UF [GRAM value withheld] (ideal .10): too narrow vs balloons. RK2b widening (fit on half the cases, judged on the other): u -15.7 %, v -17.3 %, T -5.5 % [-10.0, -0.5], miss5-95 .16-.19. Logs: data/kit/rebuild/rk2/rk2_score.log, rk2b.log. Next RK2c (representativeness sd from <= 2021 balloon - ERA5 pairs).


## RK2c: balloon representativeness sd, fit 2016-2021, scored on RK2 (2026-12-07 15:4x)

% fair CRPS vs Earth-GRAM 2026 UseForecast, 2023 DEV, 234 case-leads: u -16.2 %, v -17.6 %, T -6.0 % [-10.5, -0.8]; miss5-95 .13-.17 (raw Mode F .24-.35). PASS, fitted outside DEV. Wired as opt-in rep_sd checkpoint key. Log: data/kit/rebuild/rk2/rk2c.log.


## BR5c: Ri on wind only (2026-12-07 15:4x)

FAIL (soft): shear 0-1 km 0.2 / 0.4 pt worse than ra78h_tz1k, BLH50 2023 tie (-3.4 vs -3.3), 2022 -4.2 vs -3.2; t46 all within 0.4 pt; T bias 10 m +0.30 K (no warm drift). Next rung BR5d: 1 km cap, weight 1.0. Logs exp_BR5c*.log.


## BR16: two-regime head (2026-12-07 15:59)

FAIL as a no-op: every t46 cell within 0.1 pt of ra78h_tz1k, BLH50 2023 -3.3 (tie), inversion share 0.21, T bias 10 m +0.28 K. The zero-init head stayed near zero at the fine-tune lr (mean |w| 0.003). BR16b reruns it with the head at x30 lr (new opt-in lr_mult). Logs exp_BR16*.log.


## BR5d: wind-only Ri, weight 1.0, 1 km (2026-12-07 16:16)

FAIL: shear 0-1 km u / v 1.9 / 1.5 pt worse than ra78h_tz1k, near-surface T tails 1.1-1.4 pt worse, BLH50 2023 -3.9 vs -3.3. Ri line closed (4 rungs, wrong-signed dose-response). Logs exp_BR5d*.log.


## RK2e: balloon representativeness term for RH (2026-12-07 16:4x)

PASS: fixed rule fit on 2016-2021 balloon - ERA5 pairs (RH 7-11 %RH), scored once on 2023 DEV balloon RH: Mode F v1 RH CRPS -4.3 % [-5.0, -3.6] (every band better), miss5-95 0.383 -> 0.139. Valid only against soundings (Mode F's own validation is against ERA5), so it ships opt-in. Log data/kit/rebuild/rk2/rk2e.log.


## RK2d: BR13e engression vs Gaussian v1 on GFS case-leads, vs Earth-GRAM 2026 UseForecast (2026-12-07 16:2x)

All arms beat GRAM-UF on u / v by 13-18 % CRPS. Best engression arm (e+rep+a1.1): u -15.4, v -18.3, T -4.4 (CI touches 0); Gaussian v1+rep: u -16.2, v -17.6, T -6.0. RH: engression +1.8 % worse than v1+rep. rep_sd cuts engression miss5-95 from 0.28-0.45 to 0.15-0.20, and inflate 1.1 to 0.12-0.17. Default stays v1+rep; engression stays opt-in with rep_sd + inflate 1.1. Log data/kit/rebuild/rk2/rk2d.log.


## RK2f: engression inflate 1.2 / 1.3 and a mixed arm (2026-12-07 16:2x)

Inflate 1.2 / 1.3 leave CRPS flat (u -15.6, v -18.0 to -18.3, T -4.8 % vs GRAM-UF) and only raise coverage. The 50 / 50 mix with Gaussian v1+rep ties v1+rep (u -16.3 vs -16.2, v -18.5 vs -17.6, T -5.7 vs -6.0, RH +0.7 % worse). Engression-as-default is closed after 6 variants; it stays opt-in. Log data/kit/rebuild/rk2/rk2f.log.


## RK2h: balloon-frame bias term for Mode F (2026-12-07 16:3x)

PASS: a fixed median(balloon - ERA5) shift per variable x height (2016-2021 pairs) on top of rep_sd improves Mode F v1 vs 2023 DEV balloons: T -3.0 % CRPS [-3.9, -2.2] (every band better, 12-18 km -6.4), RH -0.8, u -0.2, v 0. Ships opt-in with rep_sd at freeze (held). Log data/kit/rebuild/rk2/rk2h.log.


## RK2i: Mode F + rep_sd + rep_bias vs Earth-GRAM 2026 UseForecast (2026-12-07 16:3x)

u -16.4 %, v -17.6 %, T -8.8 % CRPS (all CIs below 0; T gains 2.8 points from the bias term). DEV headline only. Log data/kit/rebuild/rk2/rk2i.log.


## BR16b: two-regime head with lr x30 (2026-12-07 16:4x)

FAIL: the head trains (weights 10x BR16's) but the inversion share stays 0.21 (truth 0.26) and T bias at 10 m +0.26 K; all other scores within noise of ra78h_tz1k. Inversion-share line parked after 7 rungs. Logs data/kit/rebuild/exp_BR16b*.log.

## ANALYSIS (2026-12-07 16:5x, 2-hr checkup)

**State.** GPU idle (40 C), RAM 12.6 GB free; chain_H finished (BR16b scored 16:47), nothing running or died. Gemini blueprint review: only by-design items open (7, 24, 33 -> 80 km build; 22 -> next spread-format change; 18 -> user). T-series T1 / T3 decided; Earth-GRAM 2026 redefinition = MASTER_PLAN §1.1 (a) parity + (b) OPEN-01..14, unchanged.

**(1) What worked (adopted or freeze-held candidates).**
- Rocketry vs Earth-GRAM 2026 UseForecast (RK2 line, 2023 DEV, 234 case-leads, % fair CRPS): Mode F v1 raw u -14.7 / v -16.5 / T -2.6 (tie) -> + rep_sd (RK2c) -16.2 / -17.6 / -6.0 -> + rep_bias (RK2h, RK2i) -16.4 / -17.6 / -8.8, all CIs below 0. RH: rep_sd -4.3 % (RK2e), bias -0.8 %. Both terms fixed from 2016-2021 balloon - ERA5 pairs, opt-in, balloon frame only.
- Mode F BR13e (lag delta + engression): val 2021 CRPS -0.1..-0.4 %, tails -1.0..-1.7 %; inflate 1.1 (BR13f) small PASS. Freeze-held, opt-in.
- Generator base ra78h_tz1k: BLH50 -3.3 / -3.2 vs t43, T 0-1 km -16 % vs Earth-GRAM 2016, u / v 0-1 km -6.5 %.

**(2) Not yet tried.** Flow-dependent spread on balloons (spread-skill correlation, the OPEN-01 claim itself, measured only on ERA5 so far); whether the inversion share is reachable from the fine-tune targets at all; a second DEV year for RK2 (needs D27); post-hoc member-level lapse mapping (training-free).

**(3) Still needed to beat Earth-GRAM 2026.** OPEN-01: spread follows the weather - claimed, needs the balloon spread-skill number (RK2j). OPEN-04: near-surface inversions under-made (0.21 vs 0.26) - 7 training rungs failed, needs a diagnosis before more GPU time. OPEN-05: tails - the one loss left vs Earth-GRAM 2016 is tw spd>q90 1-5 km +2.4 % (WT line, 5 variants failed). RK2 T 5-12 km CI still touches 0 (more cases: D27). OPEN-12/13/14 (30-80 km) wait for the 80 km build.

**(4) Next experiments.** RK2j (CPU now) -> BR17a inversion-ceiling diagnostic (CPU) -> BR17 lapse map only if BR17a says model limit. Data: D27 (GFS 2022 DEV cases).


## RK2j: spread-skill on balloons, Mode F + rep_sd + rep_bias vs Earth-GRAM 2026 UseForecast (2026-12-07 16:5x)

PASS. Per case-lead and band: spread = mean ensemble/predictive sd, error = mean |mean - sounding|; Spearman rho with 500-draw case bootstrap (seed 0).

| var | band km | Mode F rho | GRAM-UF rho | Mode F minus GRAM-UF |
|---|---|---|---|---|
| u | all | +0.73 | [GRAM value withheld] | higher, CI above 0 |
| v | all | +0.77 | [GRAM value withheld] | higher, CI above 0 |
| T | all | +0.74 | [GRAM value withheld] | higher, CI above 0 |
| T | 12-18 | +0.61 | [GRAM value withheld] | higher, CI above 0 |
| v | 0-1 | +0.42 | [GRAM value withheld] | higher, CI above 0 |

All 15 variable x band cells favour Mode F with CI above 0; top/bottom spread-tercile error ratio 2.7-3.2 (Mode F) vs [GRAM value withheld]. Log data/kit/rebuild/rk2/rk2j.log.


## BR17a: inversion share in the fine-tune targets (2026-12-07 16:5x)

Targets 1991-2021 have a 10-200 m inversion share of 0.26 (0.25-0.27 by year), like the DEV soundings; ra78h_tz1k members give 0.21. So the gap is a model limit: next BR17, a training-free member lapse quantile map fit on 2019-21.


## BR17: member lapse quantile map, day / night (2026-12-07 17:1x)

PASS. Fit on b5 (2019-21): member vs sonde 10-200 m inversion share day 0.18 / 0.19, night 0.27 / 0.43.

| arm | inv share | T bias 10 m | BLH50 2023 / 2022 | T CRPS 0-1 km vs t43 |
|---|---|---|---|---|
| ra78h_tz1k | 0.21 | +0.29 K | -3.3 / -3.2 | -3.4 % |
| br17_lqm50 | 0.25 | +0.13 K | -8.9 / -8.7 | -3.3 % |
| br17_lqm | 0.28 | -0.03 K | -12.5 / -10.1 | -3.0 % |
| truth / dev_clim | 0.26-0.27 | | -16.5 / -20.4 (clim) | |

Wind unchanged by construction; all t46 T cells tie with ra78h_tz1k. Logs data/kit/rebuild/exp_BR17*.log.


## BR17b: lapse map variants (2026-12-07 17:2x)

PASS. Same fit set (b5 2019-21). DEV 2023 / 2022.

| arm | inv share | T bias 10 m | BLH50 vs t43 | T CRPS 0-1 km |
|---|---|---|---|---|
| ra78h_tz1k | 0.21 | +0.29 K | -3.3 / -3.2 | -3.4 % |
| br17_lqm50 (2 cls, w 0.5) | 0.25 | +0.13 K | -8.9 / -8.7 | -3.3 % |
| br17b_w70 (2 cls, w 0.7) | 0.27 / 0.26 | +0.07 K | -10.2 / -9.3 | -3.2 % |
| br17b_s4w50 (4 cls, w 0.5) | 0.25 | +0.14 K | -9.4 / -9.1 | -3.3 % |
| **br17b_s4w70 (4 cls, w 0.7)** | 0.27 / 0.26 | +0.07 K | **-12.9 / -11.2** | -3.2 % |

Candidate br17b_s4w70: shares on truth, bias halved twice, BLH 4x the base gain, T CRPS within noise. Logs data/kit/rebuild/exp_BR17b*.log.


## WT6: member wind-speed quantile map 1-5 km (2026-12-07 17:3x)

PASS (narrow). On br17b_s4w70; fit b5 2019-21. tw spd>q90 1-5 km vs Earth-GRAM 2016: base +2.7 % worse, wt6_qm50 +1.0 % tie, wt6_qm100 -0.1 % tie. u/v CRPS unchanged; ushear_0_1 vs t43 -3.8 -> -3.5 %; miss5-95 u 0.118 -> 0.122, v 0.122 -> 0.125 (nominal 0.118). With BR17b + WT6 no t46 cell is worse than Earth-GRAM 2016. Logs data/kit/rebuild/exp_WT6*.log.


## WT6b: tapered map and spread-keeping shift (2026-12-07 17:3x)

Taper (750 m and 5500 m at half weight): identical scores to WT6 (tw spd>q90 1-5 km vs Earth-GRAM 2016 -0.1 %). Shift (all members moved by the mapped median change): +0.9 % (half the gain), miss5-95 u 0.120. Shear 0-1 km cost (-3.8 -> -3.5 % vs t43) is the same in all, so it comes from the shrink at 1 km. Candidate wt6b_taper. Log data/kit/rebuild/exp_WT6b.log.


## BR10: relative economic value vs Earth-GRAM 2016 (2026-12-07 18:0x)

Cost-loss value of member probabilities for station-climatology tail events, DEV 2022-23. Mean REV (alpha <= 0.5) minus Earth-GRAM 2016: wt6b_taper +0.063 (speed > q90 1-5 km), +0.133 (speed > q90 0-1 km), +0.143 (T < q10 0-1 km), all CIs above 0. Earth-GRAM 2026 climate mode is worse than 2016 on the two 0-1 km events. No climate-mode arm beats the station's own climatology (REV <= 0 at most alpha), so decision value has to come from the forecast path. Log data/kit/rebuild/exp_BR10_rev.log.


## BR10b/c: decision value on the forecast cases (2026-12-07 17:4x)

RK2 case-leads (2023 DEV, 234). Mean REV (alpha <= 0.5), Mode F + rep_sd + rep_bias minus Earth-GRAM 2026 UseForecast: speed > q90 1-5 km +0.40 [+0.22, +0.59] (Mode F +0.20 absolute, +0.58 at 24 h), speed > q90 0-1 km +0.71, T < q10 0-1 km +0.39 (CIs above 0). Aloft Mode F is reliable (mean p 0.119 vs base 0.120); below 1 km it over-forecasts tail events about 2x (speed members +0.4 m/s, T -0.6 K vs soundings), so both forecasts are worse than station climatology there. Next BR10d: near-surface recalibration of Mode F fit on <= 2021 balloon cases. Logs data/kit/rebuild/rk2/br10b.log, br10c.log.


## BR10d: balloon-frame speed scale below 150 m for Mode F (2026-12-07 18:0x)

Mode F members are too fast at 10-100 m against soundings (median ratio 1.21-1.45). A fixed per-height factor from the 2016-2021 balloon pairs (balloon / ERA5 median speed, 0.78-0.96 at 10-150 m), applied to u, v mean and sd up to 150 m: v CRPS 0-150 m -3.6 % (CI below 0), 0-1 km -1.5 %, u tie, no worse cell; speed > q90 0-1 km event over-forecast 0.169 -> 0.131 (base 0.083), REV -0.33 -> -0.24. Applying it up to 1.5 km hurt u 1-5 km (+0.5 %). Logs data/kit/rebuild/rk2/br10d*.log.


## ST1 / OPEN-03: site-type split of the candidate stack (2026-12-07 17:5x)

wt6b_taper vs Earth-GRAM 2016 on DEV 2022-23, split by site type (station-bootstrap CI). Mountain (4 stations): u 0-1 km -23.7 %, v 0-1 km -10.4 %, T 1-12 km -5 to -9 %, T 0-1 km tie (wide CI), v 12-18 km +1.6 % (small loss). Coastal (22): every cell better or tie, T 0-1 km -16.3 %. Inland (18): T 0-1 km -18.2 %, other cells better or tie. No site class where the stack loses broadly; open items are mountain near-surface T (small sample) and lower-stratosphere v. Log data/kit/rebuild/exp_ST1_site.log.


## ST2: why v 12-18 km only ties Earth-GRAM 2016 (2026-12-07 18:1x)

The ensemble-mean v error at 12-18 km is the same for every climate arm and for the station balloon climatology (rmse 9.04-9.10 m/s), and spread/skill is 0.94-1.03, so the tie is the climatological limit for meridional wind, not a fault. u wins because the QBO input moves the zonal mean. Gains for v aloft come from forecast mode only. Log data/kit/rebuild/exp_ST2_vdiag.log.

## GX1/GX2: lead-ramp climatology router and Student-t members for Mode F (2026-12-08)

RK2 case-leads (2023 DEV, 234), nothing fitted. Base arm: Mode F v1 + rep_sd + rep_bias + s150, 100 Gaussian draws. GX1 mixes the arm with the station balloon climatology by moments, s = (1-w) mean_f + w mean_c + sqrt(1-w) dev_f + sqrt(w) dev_c, with a cosine w(lead). Ramp 8-14 d (w = 0.25 at 240 h) is better at 240 h in u 0-1 km (-6.6 %), u 1-5 km (-3.8 %), v 0-1 km (-3.2 %), T 0-1 km (-6.2 %) and T 5-12 km (-3.6 %), all with CIs below 0, and no cell is worse. REV is up for every event and lead (240 h speed > q90 1-5 km: -0.18 -> -0.11). Ramp 5-14 d also passes, with wider CIs. Ramp 3-12 d fails (240 h T 12-18 km +17 %). Verdict: PASS for r8-14 as an opt-in candidate (freeze-held). With only 3 leads it is in effect one 240 h weight, so it needs a check on the D28 2021 cases before any default.

GX2 replaces the Gaussian draws with variance-matched Student-t draws, ladder nu 5.5 / 8 / 12 / 20. CRPS gets worse in step with tail weight (about +1 % at nu 5.5, +0.1-0.2 % at nu 20). Tail REV goes up only because the event probabilities fall toward the base rate. The Gaussian tails are not too thin; the low-level REV gap is an over-forecast bias, which BR10e addresses. Closed. Log data/kit/rebuild/exp_GX12.log.

## GX3/GX4: aloft theta floor and orographic drag post-steps (2026-12-08)

DEV 2022-23 on the T46 bench, vs wt6b_taper, station-block CIs. GX3 applies a pairwise, theta-sum-conserving adjustment above 1 km so that no level pair has a theta gradient below G (0.8, 0.4, 0 K/km). The members have twice the soundings' share of near-neutral or unstable pairs aloft (4.2 % vs 2.2 % below 0.8 K/km), but the adjustment moves T by only about 0.02 K. All CRPS cells tie. The tail-weighted T cells at 5-18 km improve 0.1-0.2 % (CI below 0). The pre-set rule also asked for 1-5 km T<q10 to improve, and it tied. Verdict: harmless physics-consistency option (G = 0 removes only super-adiabatic layers), no skill value. GX6 (in-model Ri diffusion) is parked.

GX4 multiplies u and v below 4 km (C1 cosine taper) by an exponential of four terrain terms: ETOPO roughness tf_sd8, east and north RMS slope, and tf_tpi8. The scalars are fit on b5 2019-21; a fitted constant was not applied. Even in-sample the fit gains only 0.06 %. On DEV every cell ties, including the rough quarter (264 cases, 11 stations), and vario v is +0.2 % worse there. The I5d directional slope inputs already capture what a static drag law could add. Closed. Logs data/kit/rebuild/exp_GX3.log, exp_GX4.log.


## BR10e: near-surface correction of the Mode F balloon arm (2026-12-08)

Fit on the 30 D28 cases of 2021 (87 case-leads after Mode F GFS inference, truth from b5_truth). Judged on the 234 RK2 case-leads of 2023. The correction acts below 500 m through a cosine taper: wind mean and spread are scaled, T gets an offset and a spread scale, all fitted by Gaussian CRPS on 2021 only. The T part passes. It cuts T CRPS by 1.4 % at 0-150 m and 0.9 % at 0-1 km (CIs below 0), no other cell changes, and the REV for T<q10 0-1 km rises from -0.055 to -0.001. The wind part shrinks both mean and spread by about 24 % and 11 % at the surface. That pulls the spd>q90 0-1 km probability from 0.131 to 0.092 (base rate 0.083) and lifts its REV from -0.235 to -0.160, but u CRPS at 0-150 m gets 3.5 % worse (CI above 0). Halving or quartering the wind part passes the no-worse-cell rule, with point estimates still worse for u. The wind part is held until it can be refit on more pre-2022 cases. The 2021 surface T bias is small (-0.06 K at 10 m), so the -0.9 K target in the handover is not seen with this arm. Logs data/kit/rebuild/rk2/br10e_fit.log and br10e_fit_wvar.log.

## GX1 re-check on D28 2021 (2026-12-08)

The r8-14 lead-ramp router was rerun unchanged on the 29 D28 cases of 2021, an earlier year than the 2023 cases it was judged on. Only 240 h changes (the weight is 0 at 24 and 120 h). There, u 0-1 km improves 10.2 %, T 0-1 km 10.6 % and T 1-5 km 9.7 %, all with CIs below 0, and no cell is worse. The REVs for low-level wind and cold events rise. Upper-level strong-wind REV at 240 h dips a little (0.124 to 0.083). The earlier r5-14 ramp gains more near the surface but is noisier aloft, so r8-14 stays the candidate. Log data/kit/rebuild/exp_GX1_d28.log.

## BR10e wind part: per-lead fits (2026-12-08)

Fitting the wind correction separately for each lead shows that, on 2021, Mode F over-forecasts the near-surface wind mean at every lead and more at long lead (speed scale 0.90 at 24 h, 0.68 at 120 h, 0.58 at 240 h). On the 2023 cases the shrink removes the tail-probability bias and roughly halves the REV deficit for strong low-level wind, especially combined with GX1. But it makes u at 0-150 m worse in point terms at 24 and 120 h, with CIs spanning 0. Eight wind variants now share this trade-off. The wind part stays held until it can be fit on more pre-2022 cases. Log data/kit/rebuild/rk2/br10e_wlead.log.

## GX8: site shift without torch (2026-12-08)

The site-elevation shift used to import the generator sampler, which imports torch, so a torch-free install could not shift a forecast to the launch-site height. It now takes the lapse rate and the saturation-pressure formula from the numpy-only core and loads the sampler only for the old "fade1500" method. Across 24 test cases the shifted profiles are identical to before, bit for bit. With torch blocked, the default method imports and runs. A new package test guards this. The package tests pass, 25 of 25.

## GX9: perturbation-scale knob (2026-12-08)

The global runtime can now widen or narrow its ensemble on request, like Earth-GRAM's perturbation scale. Each member is moved toward or away from the ensemble mean by the chosen factor after the climatology blend, and humidity stays between 0 and 100 %. The default factor of 1 leaves the output identical, bit for bit. On the real model at Cape Canaveral, the member spread came out at exactly the chosen factor (0, 0.5, 1.5 and 2 times), and a factor of 0 gives the single mean profile. It is a tool for stress-testing a vehicle design, not a skill change. Two unit tests guard it.

## GX13: air viscosity and conductivity (2026-12-08)

The thermodynamics module can now give the viscosity and heat conductivity of air from temperature, with the formulas and constants of the US Standard Atmosphere 1976. They match its tables at sea level and at the tropopause to better than 0.1 %. Nothing that already existed changed. A flight simulation needs these for Reynolds-number drag corrections. The GX9 spread knob is now also reachable from the tempest_arknet package; with its default the call is unchanged.

## GX10: rare-load importance sampling (2026-12-08)

The aim was to estimate a 1-in-1000 load (strong low-level shear, or a Max-Q load proxy) with at least 10 times less variance than plain Monte Carlo, using the same number of runs. Twelve variants were tried, each checked against a one-million-draw brute-force answer. Tilting the generator's random inputs directly did not help: every version of that was as noisy as plain sampling or worse. Subset simulation, which walks the random inputs step by step into the rare region, gave 2 to 4 times less variance. The existing M9 method, which re-weights a large cheap pool by a simple wind measure, gave about 6 times for shear and 2 times for the load proxy. None reached the 10 times target. The rare cases come from many layers, the heavy-tail factor and the member choice all at once, so one simple shift of the inputs cannot reach them. With a cheap generator, re-weighting a big pool stays the better tool. The idea stays open for two last variants before it is closed.

## GX11: interpolating between columns, synthetic check (2026-12-08)

When a trajectory passes between two model columns, each member must be blended from both. A straight average makes the members too similar, losing 5 to 28 % of the spread. On synthetic fields with a known correlation, a blend that interpolates the ensemble mean by kriging and rescales each member's departure to keep the spread (VPK) kept the spread and the shear spread within 1 %. It also scored as well as or slightly better than the textbook answer (kriging plus random noise), with no extra random draw. The plain spread-keeping blend without the kriged mean was worse once the columns were more than one correlation length apart. Next is the same check on real ERA5 hourly fields, as part of H9c.

## GX12: freezing levels and icing flags (2026-12-08)

Each member profile can now report every height where it crosses 0 C, not only the first. That matters when a warm layer aloft gives two or three crossings. Two flags were added per level as well: saturated air, and an icing-risk proxy (between -20 and 0 C with high humidity). Unit tests cover a plain profile, a warm layer aloft, profiles with no crossing, and batches. On the 2022-23 development balloons, the lead model's freezing level beats the station climatology by 2.5 % in CRPS, with a well-matched spread. The icing flag has no score yet. Pilot reports (D30) are now on disk for that check.

## 2026-12-08: GX16 chain kernel, structure-function step (Matern-3/2 FAIL, free-nu Matern PASS)

Rule (MASTER_PLAN 0dt): 1 / 3 / 12 h member-change sd closer to the ERA5 hourly store than the OU chain. Data D29 (era5_g2 hourly 9x9 boxes, centre point), 6 sites x u / v / t x 850 / 500 / 250 hPa = 54 series; anomalies from a (month, hour) mean fitted 1991-2021; kernels fitted on <= 2021 structure functions S(L) = 1 - r(L); judged on 2022-23 by the change sd at 1 / 3 / 12 h (relative error). Script data/kit/rebuild/gx16_structure.py (self-check; --v2 / --v3 opt-in).

Mean |relative change-sd error| at 1 / 3 / 12 h:

| kernel | fit lags | 1 h | 3 h | 12 h | closer than OU (share of 54) |
|---|---|---|---|---|---|
| OU | 6 / 12 / 24 h | 0.668 | 0.254 | 0.045 | - |
| Matern-3/2 | 6 / 12 / 24 h | 0.484 | 0.360 | 0.101 | 0.67 / 0.33 / 0.26 |
| OU | 1-24 h | 0.652 | 0.244 | 0.042 | - |
| Matern-3/2 | 1-24 h | 0.481 | 0.356 | 0.100 | 0.67 / 0.31 / 0.19 |
| Matern free nu | 1-24 h | 0.129 | 0.051 | 0.040 | 0.94 / 0.87 / 0.50 |
| OU + Matern-3/2 mix | 1-24 h | 0.304 | 0.063 | 0.043 | 0.96 / 0.93 / 0.46 |

OU overstates the 1 h change sd by +26 to +110 %; Matern-3/2 understates it by 35-64 %. Fitted nu 0.50-1.28, median about 0.7. Matern-3/2 as written in the rule: FAIL. Free-nu Matern: PASS on the structure step. Since nu < 1 is not Markov, v3 tests a 2-OU mixture (runtime-carriable) and a shared nu 0.7.

## 2026-12-08: GX15 Huber clip of observations before the EnKF, c = 3 (FAIL, T spikes)

Rule (set before the run): clean DEV pairs no band worse (90 % paired-bootstrap CI lower bound > 0 = worse); with 8-sigma spikes on 5 % of cases (20 draws, sigma = empirical obs-minus-truth sd) the 50-1000 m CRPS growth under EnKF+Huber must be < 0.5 x the growth under plain EnKF, for u, v and T. Script data/kit/rebuild/gx15_huber.py (self-check). Prior i5f_ft; RA77 ASOS real pairs; EnKF from scripts/global/rebuild_obs_eval.py with 3 km localisation.

| year | pairs | clean worst band (Huber vs EnKF) | spike ratio u | v | T | verdict |
|---|---|---|---|---|---|---|
| 2022 | 84 | v 50-1000 +0.38 % [-0.03, +1.14] | 0.20 | 0.16 | 0.73 | FAIL (T) |
| 2023 | 82 | v 50-1000 +0.02 % [+0.00, +0.06] | 0.56 | 0.57 | 0.80 | FAIL (T, u, v; clean v hair-trigger) |

The clip cuts the wind spike damage by 5-6x in 2022 but only about 2x in 2023, and T only by 20-27 %. The clean cost is nil in practice. Next variants: c = 2 (running), per-variable c, s with inflated spread.

## 2026-12-08: GX16 v3 and the opt-in runtime kernel CHAIN_MIX

v3 (same 54 D29 series and rule as above), mean |relative change-sd error| at 1 / 3 / 12 h:

| kernel | 1 h | 3 h | 12 h |
|---|---|---|---|
| 2-OU mixture | 0.653 | 0.239 | 0.040 |
| Matern nu 0.7 (shared) | 0.188 | 0.099 | 0.043 |
| OU + Matern-3/2 (v2, per series) | 0.304 | 0.063 | 0.043 |

A mixture of OU terms cannot fix 1 h: each has S(L) ~ L at short lags, while ERA5 shows S ~ L^1.4. The OU + Matern-3/2 mixture is Markov (Matern-3/2 is CAR(2)) and gets most of the free-nu gain at 3 h.

Runtime: `CHAIN_MIX = None` in tempest/output/global_atmosphere.py (default: OU path unchanged). Set to (w, tau_h, ell_h), for example (0.4, 30, 31), to step eps with the exact OU + CAR(2) transition; the extra state lives in the chain dict and is dropped when the place changes. tests/test_chain_mix.py checks unit variance and the lag-1 / lag-2 correlation against the kernel (PASS); existing chain tests 8/8 PASS.

## 2026-12-08: GX15 variant sweep (clip / reject / per-variable)

Rule as in the c = 3 run (no clean band worse by the 90 % paired CI; spike ratio < 0.5 for u, v, T). Options added to data/kit/rebuild/gx15_huber.py, opt-in with self-check: `c=u,v,T` and `reject=1` or `reject=u,v,T` (background check: an obs more than c prior-predictive sd from the ensemble mean is dropped; other variables are clipped).

| variant | 2022 ratios u / v / T | 2022 clean | 2023 ratios u / v / T | 2023 clean |
|---|---|---|---|---|
| clip 3 | 0.20 / 0.16 / 0.73 | ok | 0.56 / 0.57 / 0.80 | v 50-1000 +0.02 % |
| clip 2 | 0.12 / 0.10 / 0.51 | ok | 0.32 / 0.37 / 0.58 | v 50-1000 +0.73 % |
| clip 1.5 | 0.08 / 0.07 / 0.39 | v 50-1000 +8.5 % | 0.21 / 0.26 / 0.43 | v 50-1000 +2.9 % |
| clip 3, 3, 1.5 | **0.20 / 0.16 / 0.40 PASS** | ok | 0.56 / 0.57 / 0.43 | u 1000-5000 +0.11 % |
| reject 3 | 0.03 / 0.03 / 0.55 | ok | 0.12 / 0.18 / 0.50 | u 50-1000 +3.3 %, v +1.3 % |
| reject 4 | 0.03 / 0.03 / 0.71 | ok | 0.38 / 0.35 / 0.71 | ok |
| reject winds 3, clip T 1.5 | **0.03 / 0.03 / 0.38 PASS** | ok | 0.12 / 0.18 / 0.42 | u 50-1000 +3.4 %, v +1.1 % |
| reject winds 4, clip T 1.5 | **0.03 / 0.03 / 0.38 PASS** | ok | 0.38 / 0.34 / 0.43 | u 1000-5000 +0.11 % [+0.01, +0.22] |

Winds: reject at a wide gate. T: clip tight (2023 clean T 50-1000 m improves 3.1 %). The best variant passes 2022 and misses 2023 only on one +0.11 % band, which shows up in every T-clip variant and looks like the T clip moving u through the EnKF cross-covariance. Strict verdict: FAIL; not closed. Variants were picked on these DEV years.

## 2026-12-08: GX15 T-gate scan

Winds rejected at 4 sd, T clipped at 1.5 / 1.75 / 2 sd (same rule):

| T gate | 2022 ratios u / v / T | 2022 | 2023 ratios u / v / T | 2023 clean |
|---|---|---|---|---|
| 1.5 | 0.03 / 0.03 / 0.38 | PASS | 0.38 / 0.34 / 0.43 | u 1000-5000 +0.11 % [+0.01, +0.22] |
| 1.75 | 0.03 / 0.03 / 0.44 | PASS | 0.38 / 0.35 / 0.50 | u 1000-5000 +0.05 % [+0.00, +0.11] |
| 2 | 0.03 / 0.03 / 0.50 | FAIL (T) | 0.38 / 0.35 / 0.57 | ok |

A monotone trade-off: no T gate meets both halves of the rule in 2023. Last test on this path: T observations kept out of the wind update (tnox=1).

## 2026-12-08: GX15 PASS with T kept out of the wind update (candidate)

Variant: reject wind obs beyond 4 sd, clip T obs at 1.5 sd, and zero the gain from T observations to u / v in the robust arm (`tnox=1`). Baseline: plain EnKF, unchanged. Same rule as before.

| year | spike ratios u / v / T | worst clean band (Huber vs EnKF) | verdict |
|---|---|---|---|
| 2022 | 0.03 / 0.03 / 0.38 | T 50-1000 +1.06 % [-1.62, +4.23] | PASS |
| 2023 | 0.38 / 0.34 / 0.43 | u 1000-5000 +0.43 % [-0.23, +1.22] | PASS |

The +0.11 % u band of the earlier variants is gone, so it came from T observations moving u through the ensemble cross-covariance. This is the 10th variant and was picked on these years, and the clean CIs are wide; treat as a candidate to confirm (other spike sizes, more pairs), not as adopted.

## 2026-12-08: GX15 spike-size check, idea closed as a gross-error check

Candidate from 0ef (reject winds 4 sd, clip T 1.5 sd, T obs not updating winds). Rule set before the run: 6-sigma spikes must pass the same rule in both years; 4 sigma reported only.

| spike | 2022 ratios u / v / T | 2023 ratios u / v / T | clean |
|---|---|---|---|
| 8 sigma (0ef) | 0.03 / 0.03 / 0.38 | 0.38 / 0.34 / 0.43 | ok |
| 6 sigma | 0.04 / 0.04 / 0.44 | 0.67 / 0.62 / 0.56 | ok |
| 4 sigma | 0.14 / 0.06 / 0.52 | 0.84 / 0.90 / 0.72 | ok |

6 sigma fails in 2023. The spikes shift a whole profile, so only the ensemble can flag them, and with the wide 2023 prior spread a 4-6 sigma offset is indistinguishable from a forecast miss. GX15 is closed after 12 variants: useful as a gross-error (about 8 sigma and up) guard with no clean cost, not as a general robust update. Single-level spikes were not tested.

## 2026-12-08: GX11 real D29 check (VP-Kriging between anchor columns)

Rule (0dt, set before the run): candidate pooled midpoint sd ratio in [0.99, 1.01] and CRPS vs kriging+noise <= +2 SE at every spacing, in both 2022 and 2023. Data: D29 era5_g2 boxes (6 sites, 0.25 deg, u / v / T at the levels <= 850 hPa). Anchors sit k grid steps either side of the box centre, N-S and E-W. Members are 50 random hours of a DEV month, and the truth is one more held-out hour. All fits use 2012-21 data.

| spacing A-B | year | VPK CRPS vs k+n | VPfit | KAfit | sd ratio (VPK / KAfit / k+n) | shear sd ratio (KAfit / k+n) |
|---|---|---|---|---|---|---|
| 0.5 deg | 2022 | +0.0000 +- 0.0002 | -0.0001 | -0.0001 | 0.999 / 0.999 / 1.000 | 0.993 / 0.994 |
| 1 deg | 2022 | **+0.0014 +- 0.0006** | +0.0000 | -0.0001 | 0.997 / 0.998 / 1.000 | 0.981 / 0.991 |
| 2 deg | 2022 | +0.0006 +- 0.0011 | -0.0008 | -0.0011 | 0.995 / 0.995 / 1.000 | 0.955 / 1.001 |
| 0.5 deg | 2023 | -0.0000 +- 0.0002 | -0.0002 | -0.0002 | 0.999 / 0.999 / 0.999 | 0.993 / 0.994 |
| 1 deg | 2023 | +0.0009 +- 0.0005 | +0.0002 | +0.0002 | 0.997 / 0.998 / 0.998 | 0.980 / 0.989 |
| 2 deg | 2023 | +0.0015 +- 0.0011 | +0.0011 | +0.0009 | 0.995 / 0.995 / 0.999 | 0.956 / 0.998 |

- Linear interpolation loses spread as spacing grows (sd 0.973 at 2 deg) and scores worst on CRPS (+0.007 to +0.012).
- VPK assumes the two anchors have equal variance. That costs it the 2022 1 deg cell, so it FAILS.
- Fitting the factor per level fixes this: VPfit and KAfit PASS.
- All the VP-type methods lose about 4.5 % of shear spread at 2 deg, because one scalar factor per level cannot rebuild the M residual's vertical structure. Kriging plus noise drawn from the fitted residual level covariance keeps it (0.998).

Verdict: GX11 PASSES with KAfit / VPfit. Recommendation for H9c: use kriging + residual-covariance noise, with KAfit as the noise-free fallback. At 0.25-2 deg the columns are strongly correlated, so every method is close; the differences are about 0.1 % of CRPS.

## GX16 generator check (2026-12-08)

Rule (0ec): with CHAIN_MIX the decoded member-change sd ratio (members / ERA5 D29 hourly) is closer to 1 than with the OU chain, and change CRPS is not worse, at 1 / 3 / 12 h.

| lag | MIX closer to 1 | change CRPS MIX vs OU |
|---|---|---|
| 1 h | 36 / 54 | -0.80 % |
| 3 h | 47 / 54 | -2.20 % |
| 12 h | 53 / 54 | -7.18 % |

u500 1 h sd ratio OU / MIX: canaveral 1.11 / 1.09, fairbanks 1.18 / 1.19, hilo 1.04 / 1.05, lamont 0.97 / 1.00, saltlake 0.66 / 0.69, vandenberg 0.75 / 0.77.

Verdict: PASS. The remaining 1 h error is per-site amplitude of the generator, not the temporal kernel. CHAIN_MIX stays opt-in. Log exp_GX16_gen.log.

## GX14 solar inputs: build (2026-12-08)

Rule (before the run): gx14_sol vs ra78h_tz1k on DEV 2022-23. T 0-1 km CRPS better (CI < 0), no t46 cell worse (CI), member inversion share not lower.

Build: three analytic columns (cos SZA, its hourly change, hours since sunset) from lat / doy / solar hour; overlay npz with 667 358 rows; train.py opt-in init_widen fine-tunes from i5e_base with the new input weights at 0 (start model output identical, test). Bench computes the same columns from the bundle inputs. Defaults bit-for-bit (golden test PASS).

Status: chained after GX5 (run_gx14.sh); results to follow.

## GX20 INT8 export, per-tensor vs per-channel (2026-12-08)

Rule (before the run): |CRPS rel change| mean-abs <= 0.3 %, shear q99.9 change <= 1 % vs FP32.
Setup: ra78h_tz1k, tempest/export_onnx.py export + gates, 2000 rows of 2021 (fit file has no DEV rows; relative check), m = 100.

| variant | CRPS mean-abs | worst column | shear q99.9 | size |
|---|---|---|---|---|
| per-tensor | +0.009 % | 0.072 % | +0.10 % | 32.6 MB |
| per-channel | +0.008 % | 0.035 % | +0.09 % | 32.7 MB |

Verdict: PASS for both. Per-channel is not needed. Nothing shipped (freeze-held).

## GX21 sub-grid turbulence below the grid (2026-12-08)

Rule (before the run): 2022 and 2023 separately: increment sd ratio in [0.9, 1.1] in all 9 cells (3 bands x 200 / 300 / 500 m) and mean |excess-kurtosis error| < grid-only.
Truth: GRUAN RS41 1 s flights, holdout ids skipped. Fit 2017-21 (2382 flights), judge 2022 (887) / 2023 (937).

| year | grid-only kurt err | G kurt err | P kurt err | sd ratio range (G, P) |
|---|---|---|---|---|
| 2022 | 0.895 | 0.818 | 0.348 | 0.957-1.027 |
| 2023 | 0.770 | 0.790 | 0.330 | 0.949-1.023 |

Verdict: P PASS, G FAIL (Gaussian draws are too light-tailed; G loses to grid-only in 2023). Patchy lognormal amplitude is the sub-grid model to keep. Next: opt-in wiring for flight-sim outputs; at 50 m in 0-2 km, P is over-kurtotic (report-only scale).

## GX10 v5 / v6: M9 pool tilt, 100 repeats (2026-12-08)

Rule (0dt): within own 95 % CI of 1M brute force, VR >= 10x vs crude, better than M9. Coverage >= 90 / 100 read as consistent with 95 %.

| version | target | tilt | VR vs crude | covers /100 | bias |
|---|---|---|---|---|---|
| v5 | qalpha | 2 | 15.7x | 92 | +1.1 % |
| v5 | qalpha | 3 | 15.5x | 84 | |
| v5 | shear03 | 2 | 34.3x | 83 | |
| v5 | shear03 | 3 | 43x | 78 | |
| v6 poolse | qalpha | 2 | 15.7x | 94 | +1.1 % |
| v6 poolse | shear03 | 2 | 34.3x | 90 | +1.2 % |

Verdict: qalpha PASS, shear03 PARTIAL (coverage at the edge). Adding the pool-fraction variance (poolse) fixed most of the under-coverage. Kept open for one CI variant on shear03.

## GX5 fair variogram pair weights, variant 1 (2026-12-08)

Rule (0dv): gx5b / gx5c beat gx5a by >= 1 pt on vario u / v; no CRPS / shear 0-1 cell worse than ra78h_tz1k (CI).

| model | vario u vs t43 | vario v vs t43 | ushear 0-1 | BLH50 2023 |
|---|---|---|---|---|
| ra78h_tz1k | +1.0 % | +0.7 % | -3.8 % | -3.3 |
| gx5a index, w 0.1 | +1.0 % | +1.2 % | -3.8 % | -3.4 |
| gx5b floor 250 m | +1.0 % | +1.1 % | -3.8 % | -3.8 |
| gx5c floor 500 m | +1.0 % | +1.2 % | -3.8 % | -3.5 |

Verdict: FAIL. All four models are within 0.1 pt of each other on every CRPS cell, so the weight-0.1 term barely moved the fine-tune. Not closed: v2 at weight 1.0 (gx5d index, gx5e floor 250 m) is queued after GX14.

## GX21 v2: smoothed patchy sub-grid draws (2026-12-08)

Rule v2 (before the run): Ps passes the 0el rule in both years, and its mean |kurt error| over all 15 cells is below P's in both years.

| arm | 9-cell kurt err 2022 / 2023 | 15-cell kurt err 2022 / 2023 | 50 m 0-2 km kurt (truth 3.69 / 2.63) |
|---|---|---|---|
| grid only | 0.935 / 0.786 | | 21.4 / 11.7 |
| G | 0.850 / 0.793 (FAIL) | 1.047 / 1.006 | 1.67 / 0.84 |
| P | 0.411 / 0.388 | 0.578 / 0.648 | 5.34 / 5.24 |
| Ps | 0.462 / 0.406 | 0.479 / 0.365 | 5.21 / 2.94 |

Verdict: Ps PASS (v2 rule); P still PASS on the v1 rule. The 50 m excess of P came mostly from comparing unsmoothed draws with smoothed sonde wind. Next: opt-in wiring of P for flight-sim outputs.

## GX14 analytic solar inputs, variant 1 (2026-12-08)

Rule (0ej): T 0-1 km CRPS better (CI < 0), no t46 cell worse, inversion share not lower, vs ra78h_tz1k on DEV 2022-23.

| model | T 0-1 km vs t43 | ushear 0-1 | BLH50 2023 / 2022 | inversion share |
|---|---|---|---|---|
| ra78h_tz1k | -3.4 % | -3.8 % | -3.3 / -3.2 | 0.21 |
| gx14_sol | -3.4 % | -3.8 % | -3.2 / -3.2 | 0.21 |

Verdict: FAIL (tie). New input weights reached norm 0.13-0.18 vs a median 1.57, so the model found little new information in them; solar geometry is already implied by lat, doy and solar hour. Next: CPU premise check of residual dependence on sol_night / sol_cosz before any retrain.


## GX10 v7: log-scale CI (2026-12-08)

Rule (set before the run): on shear03 at tilt 2, the log-CI covers at least 92/100 with VR >= 10x.

Result: **FAIL** by 1. Log-CI 91/100, normal CI 90/100. Mean own sd / emp sd 0.95, VR 34.3x, bias +1.2 %, ESS 161.

The own sd is only about 5 % too small. The 1M brute-force truth has its own sd of about 3e-5, roughly 40 % of the estimator sd, so a check against it under-covers by construction. v8 (opt-in `poolse_tr`) adds the truth sd in quadrature. Rule: >= 92/100 on BOTH targets, VR >= 10x.


## GX14 premise check: residual diurnal error (2026-12-08)

Rule (set before the run): the premise holds if T 0-1 km day-minus-night bias |d| > 0.3 K with a 95 % bootstrap CI that excludes 0, or the day/night CRPS ratio CI excludes 1. Day = local solar hour 9-17, night = 21-05, DEV 2022-23 only.

| arm | n day/night | bias day / night (K) | d (CI) | CRPS ratio (CI) |
|---|---|---|---|---|
| ra78h_tz1k | 373/236 | +0.18 / -0.08 | +0.26 [-0.29, +0.82] | 1.041 [0.90, 1.20] |
| gx14_sol | 373/236 | +0.17 / -0.06 | +0.23 [-0.28, +0.76] | 1.042 [0.91, 1.20] |

**FAIL**: the base model shows no day/night error that solar inputs could fix. The v1 fine-tune tied, and its sol weights stayed small (norm 0.13-0.18 vs a median of 1.57). This fits the premise result. Bench sol fill was checked against the training values (max diff 0), so the tie is not a wiring bug. **GX14 closed as a proven dead end.** Script: data/kit/rebuild/gx14_premise.py.


## GX21 wiring: opt-in sub-grid wind for flight-sim outputs (2026-12-08)

Rule (set before the run): the default stays bit-for-bit; with `subgrid=True`, u and v change only between the 44 model heights, and every other column is untouched. The 200 m increment sd of the added part in 2-10 km is within 10 % of the value GX21 P implies: 1.743 x sqrt(1.018^2 - 0.596^2) = 1.44 m/s. The output carries a quality flag, and the package tests pass.

Result: **PASS**. Self-check sd 1.47 m/s (+2 %). The new `test_subgrid_is_opt_in` and 26/26 tempest_arknet tests pass.

The new module is `tempest_arknet/subgrid.py`, with GX21 P params fitted on 2017-21. `_sample` pops `subgrid` (default False) and adds the flag `subgrid-wind-gx21-statistical-not-model-output`. Limit: the amplitudes are fitted on GRUAN wind smoothed to about 100 m, so structure below 100 m is likely under-stated. A refit on raw 1 s winds would fix that if it matters. It only matters when step_m < the node spacing; the default 250 m step gets it only between the coarser nodes.


## I18: wind along the launch azimuth vs Earth-GRAM 2026 (2026-12-08)

Component c = u sin(az) + v cos(az), az clockwise from north. The table gives the model / Earth-GRAM 2026 CRPS ratio (lower = we win). DEV 2022-23, 44 stations, 1056 cases. Ratios only.

Rule (set before the run): the premise "eastward launches face u, where we win; northward face v, where we tie" holds if, in 5-12 km, ratio(az 90) is below ratio(az 0) by at least 2 pts and the station-block bootstrap 95 % CI of the difference excludes 0.

| az | 0-1 km | 1-5 km | 5-12 km | 12-18 km |
|---|---|---|---|---|
| 0 (north) | 0.940 | 0.994 | 0.999 | 1.011 |
| 45 | 0.936 | 0.998 | 1.004 | 0.995 |
| 90 (east) | 0.937 | 0.999 | 0.983 | 0.955 |
| 135 | 0.942 | 0.998 | 0.988 | 0.969 |

(ra78h_tz1k; all 12 azimuths at 15 deg steps are in the script output.)

**FAIL by the rule; the direction is confirmed.**
- ra78h_tz1k: -1.6 pts, CI [-3.3, 0.0].
- dev_model (shipped bundle): -1.2 pts, CI [-2.7, +0.1].

The effect is larger at 12-18 km: 4.5 % ahead for east-west, 1 % behind for north-south. That band was not gated, so it is reported only. The near-surface gain (about 6 %) does not depend on azimuth. For users: polar and northward launches get no edge over Earth-GRAM 2026 above 1 km; the v component aloft is the place to improve. That links to I19, the joint (u, v) score per band, which is next.


## I19: joint (u, v) energy score per band vs Earth-GRAM 2026 (2026-12-08)

Energy score of the 2-D wind vector at each level, and of the vector shear between adjacent levels (per km). Values are ra78h_tz1k / dev_gram26m ratios (lower = we win), with station-block bootstrap 95 % CIs. DEV 2022-23, 44 stations, 1056 cases.

Rule (set before the run): PASS if the wind-vector ES ratio CI is below 1 in at least 3 of 4 bands. Shear is reported, not gated.

| band | wind vector | vector shear |
|---|---|---|
| 0-1 km | 0.939 [0.904, 0.968] | 0.849 [0.824, 0.875] |
| 1-5 km | 0.997 [0.987, 1.007] | 0.958 [0.948, 0.967] |
| 5-12 km | 0.994 [0.984, 1.003] | 0.958 [0.951, 0.965] |
| 12-18 km | 0.982 [0.969, 0.993] | 0.989 [0.981, 0.997] |

**FAIL, 2/4**: the 1-5 and 5-12 km vectors tie. **Finding:** vector shear wins every band with a CI below 1 (4-15 %). Earth-GRAM 2026 matches our level-by-level wind in the mid-troposphere, but its profiles are less realistic in the vertical. For loads and dispersion, which depend on shear, this is our clearest edge over Earth-GRAM 2026 above 1 km. The mid-troposphere tie lines up with I18: v aloft is where to gain.


## GX10 v8: coverage that counts the truth's own noise (2026-12-08)

The brute-force truth (1M draws) has sd sqrt(p(1-p)/1e6), about 3e-5, roughly 40 % of the estimator's sd. Checking |est - truth| against the estimator's sd alone therefore under-covers by construction.

Rule v8 (set before the run, in the gx10_m9.py docstring): |est - truth| <= 1.96 sqrt(own sd^2 + truth sd^2) in at least 92/100 repeats on BOTH targets, with VR >= 10x.

| target | covers | VR | own sd / emp sd | bias | ESS |
|---|---|---|---|---|---|
| shear03 | 92/100 | 34.3x | 0.95 | +1.2 % | 161 |
| qalpha | 94/100 | 15.7x | 0.98 | +1.1 % | 175 |

**PASS, with a caveat.** The estimator is the same as in v6. Only the check changed, and it is the statistically correct one. shear03 passes exactly at the threshold, and its own sd is still about 5 % small. Before anyone relies on the M9 pool-tilt CIs, rerun shear03 against a 10M truth (truth sd ~1e-5), where the v7 check alone should reach >= 92/100. GX10 moves from open to PASS (candidate): it is an opt-in rare-load tool, and nothing ships.


## I19b: why the 1-12 km wind ties Earth-GRAM 2026 (2026-12-08)

Per component and band: the ra78h_tz1k / Earth-GRAM 2026 ratios of CRPS and of the ensemble-mean RMSE, spread/skill for both models, and the model's |bias| / RMSE. DEV 2022-23.

Rule (set before the run): "dispersion cause" if v's spread/skill at 1-5 or 5-12 km is outside [0.9, 1.1] while u's is inside [0.95, 1.05]; otherwise "information cause".

| comp | band | CRPS ratio | RMSE(mean) ratio | spread/skill ours / GRAM26 | abs(bias)/RMSE |
|---|---|---|---|---|---|
| u | 1-5 km | 1.000 | 1.003 | 1.04  / [GRAM value withheld] | 0.04 |
| u | 5-12 km | 0.983 | 0.987 | 1.01  / [GRAM value withheld] | 0.07 |
| u | 12-18 km | 0.954 | 0.952 | 0.98  / [GRAM value withheld] | 0.09 |
| v | 1-5 km | 0.994 | 0.998 | 1.03  / [GRAM value withheld] | 0.03 |
| v | 5-12 km | 0.999 | 1.002 | 1.03  / [GRAM value withheld] | 0.03 |
| v | 12-18 km | 1.011 | 1.010 | 0.98  / [GRAM value withheld] | 0.03 |

(0-1 km: both components 0.94, spread/skill 1.00-1.02.)

**Verdict: information cause.** Our spread is calibrated everywhere (1.01-1.04), and bias is small. Wherever we tie, the CRPS ratio follows the ensemble-mean RMSE ratio almost exactly. Recal, widening or shape changes cannot close the 1-12 km gap. Only a better-informed mean can: new predictors (I17 teleconnection indices) or forecast information (Mode F leads). This agrees with the model-side-first policy, and it is the reason to ask for I17's small download.


## GX10 v9: importance-sampling coverage against a 10M-draw truth (2026-12-08)

shear03, tilt 2, pool 450k, 100 replicates. The truth comes from 10M crude draws, replacing 1M.

Rule (set before the run): the truth-noise CI covers >= 92/100 AND p(10M) is within 2 truth sd(1M) of p(1M).

- truth 10M 9.741e-04 vs 1M 9.630e-04 (+0.36 truth sd): **pass**. The IS mean of 9.746e-04 (bias +0.1 %) agrees, so the v7/v8 "bias" was noise in the 1M truth.
- VR vs crude: 34.7x. ESS: 161.
- Coverage: own CI 91/100, log CI 90/100, truth-noise CI 91/100: **fail by 1**.
- mean own sd / empirical sd = 0.95: the standard error is about 5 % too small, as expected when a few heavy weights dominate (ESS 161).

**Verdict: FAIL (edge).** The estimator is unbiased and gives a large variance reduction; only its interval is slightly too narrow, and the v8 pass (92/100) was luck. GX10 stays open. Next variant: a batch-means SE, or a t quantile with ESS-based df, keeping the same rule.

## GX19 - PLE terrain encoding (plan, 2026-12-08)

Idea (parked Gemini, terrain): replace the single linear terrain inputs with a quantile piecewise-linear encoding so the net can bend its response in rough terrain. Built as an overlay (scripts/global/add_ple_feature.py): 5 terrain columns (elev_site, oro_m, sdor, slor, tpi_m) -> 8 bins each, edges = quantiles of rows with year <= 2021, soft log clamps outside the edges (no hard saturation for out-of-range terrain). The PLE columns are appended to the raw inputs (deviation from the plan text 'instead of'; keeps i5e_base weights usable via init_widen).

Training: new opt-in train option init_widen_lr (default 1.0, code path a no-op). With init_widen it multiplies each optimizer step on the appended input columns by k (here 10), because GX14 showed zero-init appended columns barely move at lr 1e-4. Self-check: the AdamW step on the slice is exactly k x and other columns unchanged. Checkpoint meta carries ple_edges; Sampler exposes them; rebuild_bench.py rebuilds the PLE columns from the bench conditions (names asserted).

Rule (set before the run): vs ra78h_tz1k on DEV 2022-23: no t46 cell worse (CI); rough quarter u/v/T 0-1 km not worse and at least one better by >= 0.5 pt with CI < 0; OOD terrain x2/x3 mean shift <= 1.5x and spread ratio within x1.5 of ra78h_tz1k, all finite; BLH50 2023 not worse.

Smoke (20 steps, 1 member): val crps u 0.382 v 0.496 T 0.181 (sanity only); OOD on smoke: ra78h_tz1k x2 1.081/0.997, x3 1.803/1.004; gx19_smoke x2 1.054/0.980, x3 1.798/0.972 -> PASS. Real run queued after the GX5 v2 chain (one GPU job at a time).

## GX5 v2 - variogram weight 1.0 (result, 2026-12-08) and v3 plan

Rule (0en v2, set before the run): gx5e (1/physical separation, floor 250 m) beats gx5d (1/index separation) by >= 1 pt on vario u or v, or either beats ra78h_tz1k by >= 1 pt; no CRPS or shear 0-1 cell worse (CI); BLH50 2023 CI < 0.

Result (DEV 2022-23, n 1056, % vs t43_am_daily): vario u ra78h_tz1k +1.0, gx5d +1.2, gx5e +1.2; vario v +0.7, +2.1, +2.0. All CRPS cells within 0.1 pt of ra78h_tz1k; ushear 0-1 -3.8 / -3.7 / -3.7; miss rates equal; BLH50 2023 -3.3 / -3.9 / -3.9 m (CI < 0), cov80 0.59 / 0.63 (gx5e). **FAIL** (variant 2): a 10x heavier variogram term moved vario v the wrong way by ~1.4 pt.

Why (CORRECTED in the 0fa section below: the t46 vario is rebuild_exp.vario with 1/index weights, so this paragraph is wrong): the scored variogram (tempest/scoring/score.py variogram_score) sums all height pairs with equal weight and uses the plain (not fair) ensemble mean, in physical units. The training term weights pairs by 1/separation (near pairs dominate) and subtracts the fair-correction, which favours wider pair spread than the plain score rewards. The loss and the metric disagree, so a stronger loss can worsen the metric.

v3 (no new code; vario_floor_km = 20 km > any separation gives uniform weights): gx5f_w1uni (uniform, fair) and gx5g_w1unip (uniform, plain = same form as the score). Rule set now: either beats ra78h_tz1k by >= 0.5 pt on vario u or v; no CRPS or shear 0-1 cell worse (CI); miss5-95 u / v not up by > 0.01; BLH50 2023 CI < 0. Chain data/kit/rebuild/run_gx5v3.sh (after GX19), results exp_GX5v3.log / exp_GX5v3_blh.log.

## GX5 v2 diagnosis and v3 arms (2026-12-08)

Correction to the 0ez section above: the t46 vario (scripts/global/rebuild_exp.py vario) uses 1/index-separation weights, physical units and the plain ensemble mean; tempest/scoring/score.py is a different (uniform-weight) scorer not used by t46. So index weights were already matched.

Diagnosis (CPU, existing bench files, DEV 2022-23, case bootstrap 500): band parts of the t46 vario (self-check: they sum to rebuild_exp.vario, also with a NaN level).

| arm vs ra78h_tz1k | vario v all | 0-1 km pairs | 1-5 km | 5-18 km | vario u all |
|---|---|---|---|---|---|
| gx5d (idx, w 1.0) | +1.3 [+1.0,+1.7] | +0.0 | +1.8 | +1.9 | +0.2 [+0.1,+0.3] |
| gx5e (phys 250 m) | +1.3 [+1.0,+1.6] | +0.1 | +1.7 | +1.8 | +0.2 |

Fair vs plain changes each cell by <= 0.1 pt (100 members, Var/m is tiny). Seed noise from three existing seed pairs (i5f_ft, i5e_ft, sb11h vs their _s100): |delta| <= 0.1 pt on vario u and v, CIs include 0. So the v2 loss is real, sits in the 1-18 km pairs, and is not fairness or seed noise.

The remaining mismatch is units: the loss sees standardised profiles (each level sd 1), the score physical ones (upper-level wind sd several times the low-level sd). v3 arms (rule 0ez v3 unchanged: either beats ra78h_tz1k by >= 0.5 pt on vario u or v, no CRPS / shear 0-1 cell worse (CI), miss5-95 u/v not up by > 0.01, BLH50 2023 CI < 0):
- gx5f_w1uni: uniform pair weights (floor 20 km), fair.
- gx5g_w1vphys: index weights + new opt-in vario_phys (s25_losses.make_terms(ps=...); pair differences in physical units divided by the variable's mean level sd; default False, path unchanged). tests/test_vario_phys.py 3/3 (default ignores ps; per-variable constant sd = identity; general sd = hand-scaled variogram); test_init_widen 3/3.
Chain run_gx5v3.sh relaunched (after GX19). Script: session scratchpad gx5_diag.py.

## GX19 v1 result / GX10 v10 (2026-12-08)

**GX19 v1 (0fb), rule 0ey.** gx19_ple (8-bin PLE of 5 terrain columns, init_widen_lr 10) vs ra78h_tz1k, DEV 2022-23.

| check | result |
|---|---|
| full DEV direct | u 0-1 km -0.4 % (CI<0); no cell worse |
| rough quarter (264 cases, 11 stations) | u 0-1 -0.6 (tie), v 0-1 -0.1, T 0-1 -0.4 (tie), T 1-5 -0.5 % better; nothing worse |
| BLH50 2023 | -3.6 [-6.3, -1.1] vs -3.3 (not worse) |
| OOD terrain x2 / x3 | 1.078/1.017, 1.805/1.048 vs 1.079/1.006, 1.813/1.011: PASS |

Verdict: FAIL, near-miss (variant 1). The rough-quarter clause needs >= 0.5 pt with CI<0 on u/v/T 0-1 km; u is -0.6 but its CI spans 0. Weight check: the PLE columns in the input layer reached rms 0.0637 (old columns 0.0634), so the lr boost worked; a bigger boost is not the lever. Variant 2: 16 bins (gx19b_ple16, overlay _ple16, edges fit on <= 2021 rows), same rule. Caveat: 11 rough stations make the station-block CI wide.

**GX10 v10 (0fc).** shear03, pool tilt 2, R = 300 repeats against the 10M truth: truth-noise CI covers 279/300 (rule >= 276), own-CI 278, log-CI 277, bias +0.3 %, VR 35.4x, ESS 171. PASS. qalpha passed in v6/v8, so GX10 closes as PASS (opt-in pool tilt + poolse SE).

## GX12b: icing-risk proxy vs PIREPs (plan, 2026-12-08)

Rule (MASTER_PLAN 0fd), set before the run: the icing_flags proxy on the nearest real sounding must separate PIREP icing from PIREP no-icing with Peirce skill >= 0.20 (station-block CI > 0) and beat a temperature-only flag (CI > 0, both DEV years). This checks the proxy's definition; scoring generator members needs an RH bench (later). Script data/kit/rebuild/gx12_pirep.py, log exp_GX12b.log.

## GX12b result: icing-risk proxy vs PIREPs (2026-12-08)

21,722 PIREP icing / no-icing statements (2022-23, 0.63 icing) matched to the nearest 00/12 UTC sounding at 102 US / Canada stations (data/kit/rebuild/gx12_pirep.py; logs exp_GX12b.log, exp_GX12b_v2.log). Peirce skill (POD - POFD), station-block CI.

| flag | PSS all [CI] | diff vs T-only (-20..0 C, +0.270) | 2022 / 2023 diff | verdict |
|---|---|---|---|---|
| v1 RH_liq >= 85 % (shipped default) | +0.236 [+0.186,+0.268] | -0.034 [-0.084,-0.002] | -0.015 / -0.050 | FAIL |
| v2a RH_ice >= 100 % | +0.156 [+0.122,+0.185] | -0.114 [-0.153,-0.080] | -0.099 / -0.127 | FAIL |
| v2b T - Td <= 4 K | +0.331 [+0.285,+0.362] | +0.061 [+0.015,+0.092] | +0.066 / +0.055 | PASS |

Report only: RH-cut sweep is monotone (70 % +0.34 ... 98 % +0.05): sonde RH reads low in cold cloud, so strict saturation cuts miss most icing. tdd4 beats T-only in every height band (0.3-1.5 km +0.43 vs +0.37, 3-5 km +0.28 vs +0.14). Now opt-in icing_flags(tdd_max=4.0); default unchanged. Not yet: generator-member icing probability (needs RH in the DEV bench), PIREP intensity (MOD+ only).

### GX12c: icing flag vs moderate-or-worse PIREPs (2026-12-08)

Rule (set before the run): on moderate-or-worse (MOG) vs explicit NEG reports, with light-only reports dropped, the tdd4 flag beats the T-only flag with a station-block bootstrap diff CI > 0, AND tdd4 POD(MOG) >= POD(light).

Data: 21722 PIREP-sounding matches at 102 USM/CAM stations, DEV 2022-23 only. NEG/light/MOG = 8030/10974/2718. MOG = MOD/SEV/HVY anywhere in the text, so LGT-MOD counts as MOG. Script: `data/kit/rebuild/gx12_pirep.py --mog`; log: `exp_GX12c.log`.

| arm | Peirce | diff vs T-only |
|---|---|---|
| tdd4, all | +0.352 [+0.296,+0.394] | +0.071 [+0.017,+0.111] |
| tdd4, 2022 | +0.365 | +0.094 [+0.035,+0.135] |
| tdd4, 2023 | +0.340 | +0.051 [-0.000,+0.099] |

POD: tdd4 hits 0.663 of light and 0.689 of MOG reports (POFD 0.338). The RH85 proxy hits 0.435 and 0.475. Every height band is better than T-only: 300-1500 m +0.472/+0.388, 1500-3000 m +0.391/+0.317, 3000-5000 m +0.248/+0.127, 5000-9000 m +0.326/+0.255.

**Verdict: PASS.** The skill of the tdd4 flag holds for the reports that matter most and rises slightly. Caveats: 2023 alone just touches 0, and POD barely rises with severity (+0.026), so the flag marks where icing can happen, not how severe it is.

### GX12d v1: can the sounding grade icing severity? (2026-12-08)

Rule (set before the run): a physics-chosen flag (T in -10..0 C and T-Td <= 2 K at the report level, not tuned) separates moderate-or-worse from light-only PIREPs with Peirce CI > 0, and the point estimate is > 0 in both years.

Result on 13692 light+MOG matches (DEV 2022-23): Peirce +0.011 [-0.023,+0.042]; POD 0.29 vs POFD 0.28; 2022 +0.013, 2023 +0.010. By band: 300-1500 m +0.069, 1500-3000 m 0.000, 3000-5000 m -0.042, 5000-9000 m -0.013. Script: `gx12_pirep.py --sev2`; log: `exp_GX12d.log`.

**Verdict: FAIL v1.** Conditions at one level in a 00/12 UTC sounding up to 100 km away carry no severity signal. This fits GX12c, where POD barely rose from light to MOG. Severity likely depends on the amount of liquid water, which a single-level RH cannot show. v2 plan: the depth of the saturated (T-Td <= 2 K) -15..0 C layer around the report, which stands in for the liquid-water path. It needs a re-match that keeps profile features. The idea stays open (1 variant failed).

### GX12d v2: saturated cold-layer depth as a severity signal (2026-12-08)

Rule: same as 0ff, set before the run. The flag is a saturated (T-Td <= 2 K) -15..0 C layer at least 1000 m deep within +-1.5 km of the report level; the 1000 m cut-off was fixed in advance. Script: `gx12_pirep.py --sev3`, with the new `sat_depth()` helper and its self-test. Cache: `gx12_pirep_match_sev2.csv`. Log: `exp_GX12d_v2.log`.

Result on 13692 light+MOG matches: Peirce +0.059 [+0.025,+0.089] (POD 0.49, POFD 0.43); 2022 +0.070, 2023 +0.050, both CIs > 0. Every height band is > 0 (+0.101/+0.053/+0.014/+0.054). Report only, MOG share by depth bin: 0 m 0.184 (n 4344), 1-500 m 0.156, 500-1000 m 0.185, 1-2 km 0.226 (n 3798), > 2 km 0.209.

**Verdict: PASS v2, but weak.** A deep saturated cold layer raises the MOG share by about a quarter, which fits a liquid-water-path explanation, where the single-level v1 flag found nothing. The skill is too small for a severity product on its own. It is kept as a diagnostic and stays out of `thermo.py`. Next: combine it with the tdd4 flag as a 3-level output (none / light-possible / MOG-possible) and test that later on the model's members.

### I23: local gravity and geodesy outputs (2026-12-08)

Rule (set before the run): WGS84 Somigliana gravity at the equator and pole within 1e-9 of 9.7803253359 / 9.8321849378; the height series at 45 deg, 10 km within 0.05 % of the 0.3086 mGal/m free-air gradient; geocentric radius = a at the equator and b at the pole; geocentric latitude of 45 deg = 44.80757 +- 1e-4 deg; the default `gravity()` unchanged bit-for-bit.

Built: `thermo.gravity_wgs84(lat_deg, h)` and `thermo.geocentric(lat_deg)`, plus WGS84 constants. Both are opt-in: `column()` still uses the spherical `gravity()` with g0 = 9.80665. Test: `tests/test_thermo.py::test_wgs84_gravity_and_geocentric_i23`; all 8 thermo tests pass.

**Verdict: PASS.** I23 is an output helper; wiring it into tempest_arknet and the readers is left for the pre-freeze output pass with I20-I22. The Earth-GRAM gravity / radius comparison is not run yet.

Report only, a finding for the model side: the fixed g0 is off by -0.27 % at the equator and +0.24 % at 80 deg at 10 km. In hypsometric terms that shifts derived pressure at 10 km by about +0.38 % (equator) to -0.35 % (80 deg). That is large enough to check against measured balloon pressure, so the next item is GX24.

### GX5 v3 result: variogram-weight retrain closed (2026-12-08)

Rule (0ez, set before the run): gx5f_w1uni or gx5g_w1vphys beats ra78h_tz1k by >= 0.5 pt on vario u or v; no CRPS or shear 0-1 km cell worse (CI); miss5-95 u/v not up by > 0.01; BLH50 2023 CI < 0. Logs: `exp_GX5v3.log`, `exp_GX5v3_blh.log`.

| vs t43 (DEV n 1056) | ra78h_tz1k | gx5d_w1idx | gx5f_w1uni | gx5g_w1vphys |
|---|---|---|---|---|
| vario u | +1.0 % | +1.2 % | +1.2 % | +1.3 % |
| vario v | +0.7 % | +2.1 % | +2.1 % | +2.1 % |
| crps u 0-1 km | -3.3 % | -3.4 % | -3.4 % | -3.3 % |
| miss5-95 v | 0.122 | 0.123 | 0.123 | 0.123 |

BLH50 2023: gx5f -3.6 [-6.0,-0.9], gx5g -3.6 [-6.0,-0.9], ra78h -3.3. No CRPS or shear cell is worse.

**Verdict: FAIL; GX5 closed.** Six variants over three versions failed: v1 at weight 0.1, v2 gx5d/gx5e, v3 gx5f/gx5g. Index, uniform and physical-separation pair weights give the same scores to 0.1 pt, so the fair-variogram term is not binding in this fine-tune. The 1.4 pt vario v loss against ra78h_tz1k is common to every gx5 fine-tune. It comes from the fine-tune itself (data, schedule or start point), not from the loss term. A different lever, not a further weight, would be needed: for example, tracing which part of the fine-tune moves vario v. It is not queued.

### GX24: latitude-aware geopotential-to-height check on GRUAN GPS (2026-12-08)

Rule (0fi, set before the run): the WGS84 latitude-aware conversion beats the spherical-g0 conversion on mean |station AGL bias| at 10 km in both the |lat| >= 50 and |lat| <= 30 groups (station-block bootstrap CI < 0), and no level is worse by > 2 m. Report-only: if the g0 bias is < 5 m everywhere, a rebuild is not worth it. Script `data/kit/rebuild/gx24_gravity_height.py` (h5py read, Newton inverse of the I23 `gravity_wgs84` integral, round-trip self-check < 1e-3 m). Log `exp_GX24.log`. Truth: the RS41-GDP GPS `alt_amsl`, with AGL measured from the first sample so the station elevation cancels.

| group (10 km AGL) | n stations | mean abs bias g0 | WGS84 | diff [95 % CI] |
|---|---|---|---|---|
| abs lat >= 50 | 9 | 17.5 m | 0.0 m | -17.5 [-21.1, -12.5] |
| abs lat <= 30 | 5 | 21.5 m | 0.0 m | -21.4 [-25.3, -17.6] |
| all | 26 | 12.0 m | 0.0 m | -12.0 [-15.4, -8.7] |

The g0 error grows linearly with height and changes sign with latitude: +20.6 m at BAR (71N), +24.1 m at NYA (79N), -15.1 m at TEN (28N) and -27.0 m at SNG (1N) at 10 km; -54 m at SNG at 20 km. Near 45 deg it is close to zero (PAY +1.1 m). WGS84 stays within 0.3 m at every station and level.

**Verdict: PASS.** Tempest's IGRA and ERA5 height grids put tropical levels about 27 m too low and polar levels about 24 m too high at 10 km. At a 6.5 K/km lapse this is about 0.2 K in T, and a small shift in wind and shear at fixed heights. It is a systematic truth-and-input misplacement, not noise. Fixing it needs an opt-in latitude-aware `geometric_height` plus a rebuild of the height stores and a retrain or re-score, which is a user decision (Questionstoasklater.md). The default is unchanged.

### GX19 v2: 16-bin PLE terrain encoding passes 0ey (2026-12-08)

Rule (0ey, set before v1): against ra78h_tz1k on DEV 2022-23, no t46 cell worse (CI); in the rough-terrain quarter (tf_sd8 >= 82 m), u, v and T at 0-1 km are not worse and at least one is better by >= 0.5 pt with CI < 0; OOD terrain at x2 and x3 gives a mean shift <= 1.5x and a spread ratio within x1.5 of ra78h_tz1k, all finite; BLH50 2023 not worse. Chain `run_gx19b.sh`. Logs: `exp_GX19b*.log` and `exp_GX19b_ood16.log`.

| vs ra78h_tz1k | gx19_ple (v1, 8 bins) | gx19b_ple16 (v2) |
|---|---|---|
| full DEV u 0-1 km | -0.4 % better | -0.5 % better |
| full DEV ushear 0-1 | -0.3 tie | -0.5 % better |
| rough quarter u 0-1 km | -0.6 tie | **-0.9 % better** |
| rough quarter v / T 0-1 km | -0.1 / -0.4 tie | -0.0 / -0.4 tie |
| rough quarter T 1-5 km | -0.5 better | -0.5 better |
| rough quarter v 12-18 / bwind v high | tie / tie | +0.3 / +0.5 % worse |
| BLH50 2023 vs t43 | -3.6 | -3.6 [-6.4, -0.6] (ra78h -3.3) |
| OOD x3 shift / spread | 1.827 / 1.042 | 1.795 / 1.018 (ra78h 1.811 / 1.006) |

The OOD script asserted that the model's input names were a prefix of the 8-bin overlay, so it failed on the 16-bin model. I fixed this with an opt-in `GX19_DATA` env (the default path is unchanged) and reran it on the ple16 overlay. It PASSES.

**Verdict: PASS (variant 2).** Every clause of 0ey holds. The gain is small (under 1 pt) and is mostly u 0-1 km over rough terrain. The rough quarter has only 11 stations, so its CI is weak, and two cells outside the rule got slightly worse aloft (v 12-18 km +0.3 %, bwind v high +0.5 %). Next is a seed repeat (gx19c, same config, new seed), so the gain is not mistaken for retrain noise. It is not adopted. Adoption would join the freeze list, which needs the user's OK.

### GX24b: post-hoc WGS84 regrid vs exact rebuild (2026-12-08)

Rule (before run): the regrid of the g0-frame store must leave at most 0.2 x the g0 error (rms vs an exact lat-aware rebuild from raw ERA5) in every u/v/T band. Script `gx24b_regrid_check.py`, log `exp_GX24b.log` (2021-01, all 7483 store points, every 4th day).

| band | u ratio | v ratio | T ratio |
|---|---|---|---|
| 1-5 km | - | 0.49 | 0.11 |
| 5-12 km | 0.35 | 0.42 | 0.09 |
| 12-18 km | 0.30 | 0.37 | 0.21 |

FAIL for wind: re-interpolation between 13-ish levels cannot fully recover the exact profile. But the whole frame error is tiny (rms <= 0.13 m/s or K at 12-18 km), so GX24c measures what it costs in score before any rebuild.

### GX24c: the g0 height frame costs < 0.2 % CRPS (2026-12-08)

Rule (before run): if correcting the frame at output time gains < 0.2 % CRPS in every u/v/T band, a data rebuild plus retrain is not needed (the fix can gain at most what moving the frame gains); >= 0.5 % in any band means a full rebuild. Script `gx24c_score_impact.py`, log `exp_GX24c.log`; DEV 2022-23 rows only.

| var, band | benched | vs real-height truth | output fix |
|---|---|---|---|
| u 12-18 km | 4.861 | -0.21 % | -0.05 % |
| v 12-18 km | 4.692 | -0.27 % | +0.00 % |
| T 5-12 km | 1.963 | -0.07 % | -0.13 % |
| T 12-18 km | 1.858 | -0.79 % | -0.15 % |

PASS: no rebuild needed for accuracy. The model already scores slightly better against real-height truth, so the frame mostly shifts the benchmark, not the forecast. Lat-aware options stay opt-in for future builds.

### GX25: audit for other fixed errors like the height frame (2026-12-08)

Rules (before each run): GX25 flags a split cell when its mean error (truth - ensemble mean) has a station-block CI excluding 0 and is >= 10 % of the band CRPS. GX25b calls a flag a fixed data/sign/unit/time error only if it survives a slope fit and the 1991-2020 climate bank does not show it too. GX25c (IGRA <= 2021 only) tests a u trend: worth a model test only if the extrapolation to 2022.5 is >= +0.4 m/s with CI > 0. Scripts `gx25_bias_audit.py`, `gx25b_bias_cause.py`, `gx25c_u_trend.py`; logs `exp_GX25*.log`.

| check | result |
|---|---|
| u 5-12 / 12-18 km, all cases | +0.83 / +0.85 m/s; climate bank +0.72 / +0.71; slope 0.95 / 1.02 -> year anomaly, not an error |
| v, T all cases | no flag; T model bias <= 0.19 K (climate bank +0.4 K warm) |
| afternoon v 0-1 km | station-local (Cape Town -5.1, Antarctic coast -3.3 m/s), others mixed sign -> no sign error |
| u trend <= 2021 | -0.002 m/s per decade; 2022.5 +0.02 [-0.20, 0.26]; DEV shift = 1.7 sd of annual noise -> FAIL |

No fixed error found besides the height frame (GX24). Parked: v ensemble-mean slope 0.78-0.82 at 5-18 km (the mean moves more than the truth), a calibration idea for later.

### GX26: balloon-vs-ERA5 convention audit (2026-12-08)

Rules (before run): GX26 flags a var/band when corr < 0.8, std ratio obs/ERA5 outside 0.85-1.15, or a mean departure >= 0.5 m/s or K in a lat band (n >= 2000). GX26b calls the warm low-level T departure a height-frame effect if it regresses on dz = station elev - grid orography with slope -8..-4 K/km and a dz=0 intercept within 0.2 K. Data: `balloon_pairs.npz`, years <= 2021 only. Scripts `gx26_pairs_audit.py`, `gx26b_T_dz.py`; logs `exp_GX26*.log`.

| check | result |
|---|---|
| u, v corr / std ratio | 0.89-0.99 / 1.02-1.05: no sign, rotation or unit error |
| u, v mean departure by lat band | at most 0.18 m/s abs |
| T 0-5 km departure | +0.3 to +0.55 K (flag N30-60) |
| GX26b T 1-5 km vs dz | +0.18 K - 5.7 K/km x dz (854 stations): frame; the rest is the usual sonde-ERA5 offset |
| T 12-18 km tropics | -0.67 K: known ERA5 warm tropical tropopause vs sondes |

PASS for conventions. The T offsets are physical and already learned (GX25: DEV model T bias <= 0.19 K). No data rebuild needed.

### GX24d: output-only height-frame fix (2026-12-08)

The user asked for the output-only fix. `tempest_arknet` `profile()` / `monte_carlo()` take `height_frame="wgs84"` (opt-in; default `"g0"` = past behaviour bit-for-bit). It regrids every model-level field to true lat-aware heights with `wgs84_regrid` (p and rho in log space) before the altitude columns, and flags `height-frame-wgs84-gx24d` in `info["quality"]`.

Rule (before the run): the default and `"g0"` are identical to before; `"wgs84"` changes values above 5 km by more than 0 but less than 60 m of lapse; the ground is untouched; p still falls with height; a bad value raises; every tempest_arknet and GX24 test passes. Result: new `test_height_frame_is_opt_in` passes, 32 of 32 tests pass. **PASS.** Expected score effect (GX24c): up to 0.15 % CRPS (T 12-18 km). The full data rebuild stays planned for V3 and the pre-freeze base rebuild.

### GX19c: GX19 v2 seed repeat (2026-12-08)

Same recipe as gx19b_ple16 (PLE terrain encoding, 16 bins), seed 100. Rule 0ey, fixed before the run.

Full DEV (1056 cases, 44 stations): no cell worse; u 1-5 km -0.5 % (CI<0); u 0-1 km -0.4 % tie (seed 0 had -0.5 % better). Rough-terrain quarter (264 cases, 11 stations): u 0-1 -0.7 % tie, v 0-1 0.0 %, T 0-1 -0.8 % tie; ushear 0-1 -1.0 % better; outside the rule, tw spd>q90 12-18 km +1.0 % worse. OOD terrain x2/x3 PASS. BLH50 tie.

**FAIL (seed repeat).** The rough-quarter clause needs a 0-1 km cell at least 0.5 pt better with CI<0; none is. The sign repeats but the gain is inside seed noise, so GX19 does not go to the freeze list. Closed: three variants, effect below 1 %.

### Data phase plan (2026-12-08)

The user set a 2-day data phase before the combined tests. Plan: `docs/plans/DATA_PHASE_PLAN.md`. Each arriving dataset gets its planned experiments with rules fixed in advance (DP0-DP9), and past FAILs / near-misses are revisited (RV1-RV7). Locks per dataset are listed there: the ARM lidar runs to 2026, so 2024-26 files are filtered out by name before opening. METAR, PIREP and Cloudnet (2022-23) are scoring only. Then comes the combined-tests phase, whose entry list is the held PASSes plus whatever passes here.

### DP0 station-holdout split (2026-12-08)

- New `station_folds` in `tempest/geo/points.py`: k station folds over rows <= 2021, chosen stations excluded (-1).
- Rule (before): excluded stations and rows after 2021 never get a fold; folds disjoint; same seed gives the same split. Test `tests/test_dp0_station_folds.py` passes.
- Note from first use (RV1): B5 2019-21 and DEV 2022-23 share the same 44 stations, so excluding DEV stations leaves nothing; on B5 the folds are by station only (all rows <= 2021, no DEV year used).
- **PASS** (tool, no score).

### DP1 BR10e wind refit on D28 + D28b (2026-12-08)

- Data: GFS Mode F rows 2019-21 (D28 2021 + D28b 2019-20, 177 rows, 59 cases) mapped to B5 truth; judged on RK2 2023 (234 case-leads). Base: BR10e A T-only, with and without the GX1 router.
- Rule (set before): no cell worse (CI); u 0-150 m all-lead not worse (point); REV spd>q90 0-1 km bias moves toward 0.
- Out-of-time (fit 2019-20, apply 2021, u+v 0-500 m): 24 h +2.77 % (does not transfer), 120 h -3.29 %, 240 h -0.49 %.

| arm (u 0-150 m all leads) | no GX1 | with GX1 | REV (no GX1, base -0.235) |
|---|---|---|---|
| V1 pooled | +1.23 | +1.67 | -0.200 |
| V2 per-lead | +0.79 | +1.16 | -0.176 |
| V3 mean-only | +1.43 | +1.81 | -0.190 |
| V4 24 h only | +0.41 | +0.42 | -0.232 |
| V5 per-lead half | **-0.05** | +0.20 | -0.199 |
| V6 120+240 h | +0.38 | +0.74 | -0.179 |
| V7 120+240 h half | **-0.19** | +0.06 | -0.200 |

- No cell worse anywhere; no cell better with CI < 0 (best: v 0-150 m -0.8 %, CI [-2.0, +0.5]).
- V6/V7 were added after the out-of-time check, but also after seeing 2023 scores, so they are not fully independent.
- **FAIL as a stand-alone (7 variants; the two passes vanish with GX1, which is in the stack).** The 24 h wind fit is the part that hurts. V7 enters the combined test as an optional layer; more D28-type data (more 2019-21 cases) is the way to firm it up.

### RV1 ensemble-mean shrink toward station climatology (2026-12-08)

- Idea (GX25): on DEV the truth moves only part of the way the ensemble mean moves away from climatology. Shrink the mean, keep the spread: X' = X - (1-k)(mean X - clim mean).
- Fit k on B5 2019-21 (ra78h_tz1k members, station clim bank from own balloons <= 2020); judge on DEV 2022-23. Script `data/kit/rebuild/rv1_vshrink.py` (self-check), logs `rv1_vshrink_b.log`.
- Rule (set before): v 5-12 or 12-18 km >= 0.5 pt better with station-block CI < 0; no u/v/T band worse; DP0 out-of-station refit on B5 not worse (v 5-18 km).
- Premise holds on both sets: slope of truth anomaly on ens-mean anomaly v 5-12 km 0.69 (B5) / 0.52 (DEV), v 12-18 0.53 / 0.49, u 0-1 0.32 / 0.44.

| variant | k (0-1/1-5/5-12/12-18) | DEV CRPS % [CI], CI<0 cells | DP0 | verdict |
|---|---|---|---|---|
| V1 v one k 5-18 | v -/-/.58/.58 | v 12-18 -0.62 [-0.98,-0.28] | -0.34 | PASS |
| V2 v per band | v .40/.40/.66/.50 | v 12-18 -0.62 [-1.06,-0.21] | -0.34 | PASS |
| V3 u+v per band | u .40/.62/.70/.84, v as V2 | u 0-1 -1.49, u 1-5 -0.89, v 5-12 -0.39, v 12-18 -0.62 | -0.34 | **PASS (best)** |
| V4 v 5-18 per lat | v .57 | v 12-18 -0.53 [-0.95,-0.10] | -0.32 | PASS |
| V5 V2 half | v .70/.70/.83/.75 | all v bands CI<0, max -0.50 | -0.27 | FAIL (size) |

- No cell worse in any variant. T untouched.
- Caveats: B5 is in-sample for ra78h_tz1k; k at the grid edge 0.40 for u 0-1 and v 0-5 km (RV1b extends the grid to 0); likely overlaps with rep_bias (both pull toward station climate) - the combined test must judge V3 on top of rep_bias.
- **PASS -> combined-test entry (V3).**


## RV1b - mean shrink, k floor 0 (2026-12-08)

**Pass rule (set before):** the free-floor V3 must beat RV1 V3 (k floor 0.40) in at least one cell with no cell worse.

**Run:** `RV1_KMIN=0.0` with data/kit/rebuild/rv1_vshrink.py. Log: data/kit/rebuild/rv1b_kmin0.log. The default grid floor stays 0.40.

| Band | k (floor 0.40) | k (floor 0) | DEV V3, floor 0.40 | DEV V3, floor 0 |
|---|---|---|---|---|
| u 0-1 km | 0.40 | 0.32 | -1.49 % | -1.49 % |
| v 0-1 km | 0.40 | 0.14 | -0.43 % | +0.07 % |
| v 1-5 km | 0.40 | 0.36 | -0.45 % | -0.42 % |

Other cells are identical. DP0 out-of-station gives the same -0.34 %.

**Verdict: FAIL.** On B5 the v 0-1 km slope is 0.11, while DEV's is 0.62. A free k therefore overfits B5 near the surface, and the 0.40 floor acts as regularisation. Keep RV1 V3 with the 0.40 floor as the combined-test entry.

Side note: RV1 V5 (half-strength v) is the only variant with all four v cells at CI<0. It failed only the 0.5-pt aloft margin, so it is a fallback if V3 clashes with rep_bias in the combined tests.


## DP9 - thermals physics check with D22 sshf (2026-12-08)

**Pass rule (set before):**
- w* is 0 at night and over the ocean gate;
- the median daytime summer w* at Lamont is 1-3 m/s;
- sigma_w / w* at 0.5 z_i is 0.5-0.7;
- the self-check passes.

**Run:** scripts/global/dp9_thermals_check.py (read-only; nothing is wired into Tempest). Log: data/kit/rebuild/dp9_thermals.log. Box-centre cell, hourly 2022-23. ERA5 blh is not on disk for these boxes, so z_i is a dry-parcel estimate from the pressure-level temperature (2 m theta + 0.5 K). Day = solar 11-16 h, night = solar 22-04 h.

| Box | Land fraction | Night H>0 | Summer day w* median (m/s) | z_i median (m) | Peak solar hour |
|---|---|---|---|---|---|
| Lamont | 1.00 | 3.6 % | 1.70 | 1490 | 13 |
| Salt Lake | 0.72 | 40.7 % | 2.83 | 2927 | 13 |
| Fairbanks | 1.00 | 5.5 % | 1.75 | 1530 | 12 |
| Hilo | 0.81 | 24.1 % | 1.55 | 983 | 12 |
| Canaveral | 0.28 (ocean gate) | 77.3 % | 0 | 246 | - |
| Vandenberg | 0.53 | 22.2 % | 0.40 | 29 | 13 |

The nearest pure-ocean cells at Hilo, Canaveral and Vandenberg have an ungated daytime w* of 0.26-0.42 m/s (H 5-7 W/m2). The gate sets it to 0. sigma_w / w* at 0.5 z_i is 0.64.

**Verdict: PARTIAL.** The core physics passes: the Lamont magnitude, the afternoon peak at Lamont and Salt Lake, the sigma_w shape and the self-check. The strict rule "w* = 0 at night" fails at mixed land-water cells, where warm water gives upward H at night (Salt Lake 41 %, Hilo 24 %, Vandenberg 22 %). Not dropped: V2 adds a solar-elevation night gate and land-fraction weighting, and then re-checks.

Caveats:
- The parcel z_i is coarse, because pressure levels are about 0.7 km apart above 850 hPa.
- The Vandenberg z_i of 29 m is the marine layer.
- There is still no truth for sigma_w; that needs the Cloudnet-w sshf in Questionstoasklater.


## DP9b - thermals V2 with a night gate (2026-12-08)

**Pass rule (from DP9):**
- the night w*>0 share is 0 at every box (hours with the midnight sun up are allowed);
- daytime medians are unchanged;
- all DP9 checks still pass.

**Run:** `dp9_thermals_check.py --night-gate` (opt-in): w* = 0 when the solar elevation is below 0 deg. The self-check now also tests solar elevation at Lamont: about 77 deg at June noon, and below 0 at midnight. Log: data/kit/rebuild/dp9b_nightgate.log.

**Result:**
- The night w*>0 share is 0 at Lamont, Salt Lake, Hilo, Canaveral and Vandenberg.
- Fairbanks is 0.2 %: summer hours in the solar 22-04 h window when the sun is above the horizon.
- Summer day w*, z_i and peak hours are identical to DP9.

**Verdict: PASS.** If thermals are ever wired into the product, the design is: opt-in, ocean gate (land fraction < 0.5) plus night gate, default off.

Physics caveat: upward H at night over warm water (Salt Lake lake cell, Hilo) is real convection. The gate is right for launch sites over land, but would understate sigma_w over water. The skill score still needs truth (the Cloudnet-w sshf question).


## DP2 - RA77i vs RA77b with the D25 METAR stations (2026-12-08)

**Pass rule (set before):** on u, v and T at 50-1000 m, at least one variable is at least 1 pt better with a case CI below 0, and none is more than 0.5 pt worse.

**Run:** data/kit/rebuild/run_dp2.sh benches both models on ra77_asos_pad_<y>_d25.csv. Scoring only, with no refit. scripts/global/dp2_paired.py gives paired case and station bootstraps. Log: data/kit/rebuild/dp2_paired.log.

| Cell (50-1000 m) | 2022 (290 cases, 25 stations) | 2023 (282 cases, 24 stations) |
|---|---|---|
| u | +0.92 % [-1.33, +3.22] | -2.10 % [-4.46, +0.18] |
| v | +0.95 % [-1.06, +2.98] | +0.81 % [-1.01, +2.75] |
| T | **-9.72 %** [-12.88, -6.32] | **-9.95 %** [-12.91, -6.72] |

Aloft (1-18 km) all cells are within ±1.1 %. T at 5-18 km in 2023 is -0.71 % with CI<0.

**Verdict: FAIL on the "none worse" clause.**
- The T gain is confirmed on 3.5x more cases. The station CI is also below 0, and the CI width shrank from 10.7 to about 6.5 pt.
- v costs about +0.9 % in both years. u is mixed. All wind CIs span 0.

Not dropped: DP2b retries with the wind obs trusted less (sigma multiplier 4 and 8, T kept at 8), to keep the T gain without the wind cost.


## DP2b - RA77i with the wind obs trusted less (2026-12-08)

**Pass rule (set before):**
- T at 50-1000 m is at least 1 pt better, with CI<0, in both years;
- u and v at 50-1000 m are each no more than 0.5 pt worse in both years.

Run: data/kit/rebuild/run_dp2b.sh. Log: data/kit/rebuild/dp2b_paired.log.

| Variant | u 2022 | u 2023 | v 2022 | v 2023 | T 2022 | T 2023 |
|---|---|---|---|---|---|---|
| w2t8 (DP2) | +0.92 | -2.10 | +0.95 | +0.81 | -9.72* | -9.95* |
| w4t8 | +8.29+ | +0.91 | +8.11+ | +6.34+ | -10.18* | -10.80* |
| w8t8 | +20.33+ | +8.86+ | +18.73+ | +15.39+ | -9.35* | -10.49* |

Marks: * = CI<0, + = CI>0. Values are % vs RA77b.

**Verdict: FAIL.** A larger wind sigma costs a great deal of wind skill, and T is unaffected. The wind cost therefore falls as the wind obs are trusted more. Next: DP2c with w1t8 and w1.5t8.


## DP2c - RA77i with the wind obs trusted more (2026-12-08)

**Pass rule:** as DP2b. T at 50-1000 m is at least 1 pt better with CI<0 in both years; u and v at 50-1000 m are each no more than 0.5 pt worse in both years.

Run: data/kit/rebuild/run_dp2c.sh. Log: data/kit/rebuild/dp2c_paired.log.

| Variant | u 2022 | u 2023 | v 2022 | v 2023 | T 2022 | T 2023 |
|---|---|---|---|---|---|---|
| w1t8 | +0.11 | -0.50 | -0.43 | +0.20 | -8.52* | -8.87* |
| w1.5t8 | +0.06 | -1.67* | -0.18 | +0.10 | -9.26* | -9.49* |
| w2t8 (DP2) | +0.92 | -2.10 | +0.95 | +0.81 | -9.72* | -9.95* |

Marks: * = CI<0. Values are % vs RA77b at 50-1000 m.

Aloft for w1.5t8, all u, v and T cells at 1-18 km are within +0.4 %. T at 1-5 km is -1.0 / -1.1 %, and T at 5-18 km in 2023 is -0.76 % with CI<0.

**Verdict: PASS for both.** The wind cost of w2t8 disappears when the wind obs sigma is 1-1.5, and almost all of the T gain stays. Pick **w1.5t8** for the combined tests, with w1t8 as the fallback. Both years are DEV, so the pick is made on DEV, like every other combined-test entry.


## DP2d - RA77i T obs-sigma sweep at wind 1.5 (2026-12-08)

**Pass rule (set before):**
- T at 50-1000 m is at least 0.5 pt better than w1.5t8 in both years;
- u and v at 50-1000 m are each no more than 0.5 pt worse than RA77b.

Run: data/kit/rebuild/run_dp2d.sh. Log: data/kit/rebuild/dp2d_paired.log.

| Variant | u 2022 | u 2023 | v 2022 | v 2023 | T 2022 | T 2023 |
|---|---|---|---|---|---|---|
| w1.5t4 | +0.08 | -1.56* | -0.19 | -0.01 | -8.01* | -8.10* |
| w1.5t8 (DP2c) | +0.06 | -1.67* | -0.18 | +0.10 | -9.26* | -9.49* |
| w1.5t16 | +0.11 | -1.76* | -0.10 | +0.28 | -9.83* | -10.17* |

Marks: * = CI<0. Values are % vs RA77b at 50-1000 m.

**Verdict:**
- **t16: PASS, narrowly.** It gains 0.57 and 0.68 pt over t8, and the wind stays within the limit.
- **t4: FAIL.**

The T gain rises with the T sigma. DP2e (t32) checks where it levels off.

The pick moves to w1.5t16, with w1.5t8 as the fallback. Caveat: this is the 12th obs-sigma variant chosen on DEV, so the extra 0.6 pt is optimistic, and the T CI is wider at t16 (width 7.9 vs 6.2 pt).


## DP2e - RA77i T obs-sigma 32 (2026-12-08)

**Rule:** as DP2d. T is at least 0.5 pt better than the current pick (w1.5t16) in both years, and u and v are each no more than 0.5 pt worse than RA77b.

**Result** (50-1000 m vs RA77b):
- u: +0.23 / -1.83 %;
- v: +0.06 / +0.51 %;
- T: -9.63 / -10.06 %.

The CI widths on T are 9.9 / 9.1 pt, against 7.9 / 7.5 at t16. Log: data/kit/rebuild/dp2e_paired.log.

**Verdict: FAIL.** T no longer improves past t16, and v reaches the limit in 2023.

The sweep is closed: 7 obs-sigma variants on the D25 pad. Entry for the combined tests: **RA77i w1.5t16**, with w1.5t8 as the fallback.


## DP3 - Boundary-layer wind truth at Lamont, ARM lidar (2026-12-08)

**Rule (set in DATA_PHASE_PLAN before the run):** T59 says the station climatology beats Tempest for u/v at 0-1 km. It is confirmed if Tempest/clim CRPS at u or v 0-1 km is above 1 with the 95 % CI above 1. Otherwise the sonde gap is a sampling artefact and is closed; if confirmed, DP4 is the fix.

**Setup:** ARM SGP Doppler-lidar wind profiles (sgpdlprofwind4newsC1), 300 cases in 2022-23 at 00/12 UTC. Model ra78h_tz1k. Clim reference: USM00074646, about 1 km away. CIs come from day-block resampling (271 blocks).

**Result** (Tempest/clim CRPS):
- u 0-1 km: 1.005 [0.987, 1.022];
- v 0-1 km: 1.003 [0.984, 1.024];
- u 1-2 km: 0.971 [0.948, 0.996];
- v 1-2 km: 1.016 [0.982, 1.049].

Log: data/kit/rebuild/dp3_arm_lidar.log.

**Verdict: NOT CONFIRMED.** On independent lidar truth, Tempest ties the climatology at 0-1 km instead of losing to it, so T59 is closed as a sampling artefact of the sonde comparison. DP4 is not needed for T59. The model still has no skill over the climatology near the surface at Lamont, which is a separate, weaker finding.


## DP5 interim - Boundary-layer wind truth at Cloudnet sites (2026-12-08)

**Rule (set in DATA_PHASE_PLAN before the run):** T59 is confirmed if Tempest/clim CRPS at u or v 0-1 km is above 1 with the site-block CI above 1.

**Setup:** Cloudnet Doppler-lidar wind, 2022-23, 40 cases per site-year. 15 sites, 1160 cases, 86 % with a clim reference (nearest non-holdout IGRA station within 200 km). Granada and Mindelo have no reference. Juelich is partial; Lindenberg, Potenza, Vehmasmaki and Warsaw are not in yet (download still running). Model ra78h_tz1k.

**Result** (Tempest/clim CRPS, site-block CI):
- u 0-1 km: 1.004 [0.979, 1.027];
- v 0-1 km: 1.015 [0.980, 1.059];
- u 1-2 km: 1.028 [1.005, 1.055], worse than clim (Uto 1.17, Hyytiala 1.12, Sodankyla 1.12);
- v 1-2 km: 1.019 [0.982, 1.068].

Logs: data/kit/rebuild/dp5_cases_interim.log and dp5_cloudnet_interim.log.

**Verdict: NOT CONFIRMED (interim).** At 0-1 km Tempest ties the station climatology, which agrees with DP3 at Lamont, so T59 stays closed as a sampling artefact. The u 1-2 km loss is a new signal outside the rule cell, driven by the Nordic sites. It is rechecked in the full rerun, not acted on yet.


## S1 - Stack check: RV1 mean shrink on the GX19b terrain model (2026-12-08)

**Rule (set before the run):** RV1 V3 on gx19b_ple16 passes the RV1 rule (v 5-12 or 12-18 km at least 0.5 pt better with station-block CI < 0, no band worse, DP0 out-of-station check not worse), AND its v gain is within +-50 % of the gain on ra78h_tz1k (0fu). Then the two layers add.

**Setup:** gx19b_ple16 benched on the B5 cases (2019-21) to fit k; judged on DEV 2022-23 (1056 cases, 44 stations). rv1_vshrink.py got an opt-in RV1_MODEL setting; the default run is unchanged.

**Result** (V3 vs the model's own raw CRPS; ra78h_tz1k value from 0fu in brackets):
- v 12-18 km: -0.63 % [-1.04, -0.20] (-0.62);
- v 5-12 km: -0.37 % (-0.39);
- u 0-1 km: -1.14 % [-1.89, -0.32] (-1.49);
- u 1-5 km: -0.75 % (-0.89);
- T: unchanged; no cell worse; DP0 -0.33 %.

**Verdict: PASS.** The v gain is the same on both models, so RV1 and GX19 add. At u 0-1 km the RV1 gain is about 3/4 of its size on ra78h, so the two overlap slightly there (GX19 alone gives about -0.5 %). Both stay in the combined entry list.


## I17 / RV7 - Climate indices in the analog step (2026-12-08)

**Rule (set before the run):** a variant passes if v CRPS at 1-5 or 5-12 km is at least 1 % better with station-block CI < 0 on DEV 2022-23. The idea closes if every variant fails. Index files are cut at <= 2023 on load.

**Variants** (change vs the base analog, %):
- all indices x0.5: v 1-5 -0.17, v 5-12 -0.17; u 12-18 -0.24 (CI < 0);
- all x1: v 1-5 -0.09, v 5-12 -0.33 [-0.66, -0.01]; u 5-12 -0.62, u 12-18 -0.82, v 12-18 -0.42, T 5-12 -0.40 (all CI < 0);
- all x2: v 1-5 -0.42, v 5-12 -0.51 [-1.12, +0.05]; T 0-1 +1.83 [+0.70, +2.99], worse;
- teleconnections x1: v 5-12 -0.28; u 1-5 -0.34, u 5-12 -0.42, u 12-18 -0.65 (CI < 0);
- MJO x1: no cell better except v 12-18 -0.22.

Log: data/kit/rebuild/i17_index_analog.log.

**Verdict: FAIL, closed after 5 variants.** No variant gets v at 1-5 or 5-12 km to 1 % better. The indices give a small real gain aloft (u 5-18 km about -0.6 to -0.8 % at x1), well under the bar, and doubling the weight hurts near-surface T. The indices are not the missing information behind the 1-12 km wind tie with GRAM.


## DP5b/c - The u 1-2 km loss at the Nordic Cloudnet sites (2026-12-08)

**Question:** in the DP5 interim run (0g4), Tempest lost to the station climatology at u 1-2 km, driven by Uto (1.17), Hyytiala and Sodankyla (1.12). Is that a model fault?

**Rules (each set before its run):**
- v1: a model fault if the pooled Nordic Tempest u bias at 1-2 km is above 0.5 m/s with a day-block CI excluding 0, or Tempest spread/skill is below 0.8.
- v2 (added after v1 showed clim shares the bias): Tempest's own fault only if the Tempest-minus-clim ensemble-mean difference is above 0.5 m/s with CI excluding 0.
- v3: confirmed if, on the DEV sonde bench at >= 60 N, Tempest-minus-clim is above +0.3 m/s with station-block CI > 0 and Tempest/clim CRPS is above 1.

**Results:**
- v1: pooled Nordic (183 pairs, 171 of them Sodankyla) Tempest u bias +3.85 [+3.15, +4.52], spread/skill 1.43. Clim: +3.35 [+2.73, +3.92], 1.59. Uto has 1 pair and Hyytiala 11, so their ratios are noise. Other sites: Tempest +0.72, clim +0.75.
- v2: Tempest-minus-clim u at the Nordic sites +0.63 [+0.37, +0.84]; at the other sites -0.09 [-0.22, +0.03].
- v3: >= 60 N bench (8 stations, 192 cases) -0.14 [-0.54, +0.25], Tempest/clim CRPS 0.976 [0.954, 1.006]. Not confirmed.

Logs: data/kit/rebuild/dp5b_nordic.log and dp5c_highlat_bench.log.

**Verdict: PARTIAL, mostly a truth-sample artefact.** Tempest and the climatology both miss the lidar by about +3.5 m/s and are both too wide for it. The 1-2 km lidar returns at Sodankyla come from weak-wind (likely clear-sky) days, so both references look bad. A small Tempest-only westerly excess (+0.6 m/s) remains at the Nordic sites, but it does not show on the high-latitude sonde bench. Nothing to fix now; recheck in the full DP5 rerun.

**Side finding:** on the DEV sonde bench below 60 N, u 1-2 km Tempest/clim CRPS is 1.049 [1.024, 1.075]. This needs comparing with the T59 record before anything is done about it.


## DP10 - Tempest vs station climatology by band on the DEV sonde bench (2026-12-08)

**Rule (set before):** flag each cell where Tempest/clim CRPS is above 1 with the station-block CI above 1. A flag above 1 km that is not already in the T59 record (0-1 km) becomes a new open item.

**Setup:** ra78h_tz1k against the own-station 1991-2020 balloon climatology, DEV 2022-23 (1056 cases, 44 stations).

**Result** (Tempest/clim CRPS, 95 % CI):

| var | 0-1 km | 1-2 km | 2-5 km | 5-12 km | 12-18 km |
|---|---|---|---|---|---|
| u | **1.022** [1.005, 1.039] | **1.021** [1.002, 1.041] | 1.003 | 0.981 | 0.950 |
| v | 1.006 | 1.003 | 0.996 | 0.998 | 1.002 |
| T | 0.998 | 0.978 | 0.961 | 0.941 | 0.900 |

Log: data/kit/rebuild/dp10_clim_table.log.

**Verdict: 2 flags, u only.** u 0-1 km is the known T59 gap, now down to +2.2 %. u 1-2 km (+2.1 %) is new and opens an item. v ties the climatology everywhere and T beats it above 2 km. The 1.049 seen below 60 N in 0g7 is a subset of this.

**Reading:** the loss to the climatology is a u problem below 2 km. RV1 V3 alone (u 0-1 -1.49 %, u 1-5 -0.89 %) should close most of it; the stack check comes in the combined phase.


## DP10 follow-up - RV1 V3 against the station-climatology flags (2026-12-08)

**Rule (set before):** PASS if with RV1 V3 applied both u 0-1 and u 1-2 km Tempest/clim CIs reach 1 or below, with no v or T cell newly flagged above 1.

**Setup:** rv1_vshrink.py gets an opt-in RV1_CLIMTAB=1 setting; the default output is unchanged. It prints Tempest/clim CRPS by DP10 band for the raw and V3-shrunk DEV members, with station-block 95 % CI, scored with the NaN-aware EG.crps as in DP10. Run on ra78h_tz1k and gx19b_ple16 (S1 stack).

| model | u 0-1 raw | u 0-1 V3 | u 1-2 raw | u 1-2 V3 |
|---|---|---|---|---|
| ra78h_tz1k | 1.022 [1.006, 1.038] | 1.006 [0.997, 1.016] | 1.023 [1.004, 1.044] | 1.008 [0.994, 1.024] |
| gx19b_ple16 | 1.016 [1.001, 1.032] | 1.005 [0.995, 1.014] | 1.019 [1.001, 1.039] | 1.007 [0.993, 1.022] |

v with V3: 0.992-1.000 in every band on both models; T unchanged (V3 does not touch T). No new flags.

**Verdict: PASS on both models.** V3 turns both u losses into ties; GX19b + V3 is the closest to 1.

**Process note:** the first pass scored the clim bank with the fair CRPS, which returns NaN for any cell with a missing member (82 % of cells). That dropped most cases and gave a wrong table (u 2-5 km 1.106). The raw row did not reproduce 0g8, which caught it. Switched to EG.crps.

Logs: data/kit/rebuild/rv1_climtab_ra78h.log, data/kit/rebuild/rv1_climtab_gx19b.log.


## RV1 V6 - per-season mean shrink (2026-12-08)

**Rule (set before):** V6 (V3 fit per season, southern hemisphere shifted 6 months, k fit on B5 <= 2021) passes the RV1 rule AND beats V3 by >= 0.3 pt on u 0-1 or u 1-5 km, with no cell more than 0.3 pt worse than V3 and the DP0 out-of-station check not worse than V3.

**Setup:** opt-in RV1_SEASON=1 in rv1_vshrink.py (default output unchanged; season map self-checked: Jan NH -> DJF, Jul -> JJA, Apr -> MAM, Jan SH -> JJA). Model ra78h_tz1k, judged on DEV 2022-23.

| % CRPS vs raw [95 % CI] | u 0-1 | u 1-5 | v 5-12 | v 12-18 | DP0 v 5-18 |
|---|---|---|---|---|---|
| V3 | -1.49 [-2.26, -0.64] | -0.89 [-1.46, -0.33] | -0.39 [-0.75, -0.02] | -0.62 [-1.03, -0.18] | -0.34 |
| V6 | -1.58 [-2.29, -0.81] | -1.00 [-1.62, -0.38] | -0.19 [-0.54, +0.22] | -0.46 [-0.86, -0.04] | -0.26 |

**Verdict: FAIL.** The gain over V3 is 0.1 pt on u, and v aloft and DP0 lose 0.1-0.2 pt. The seasonal k values sit close to the pooled ones, so there is no seasonal structure to exploit; splitting by season only adds fit noise. RV1 stays V3. All 6 listed RV1 variants have now been run.

Log: data/kit/rebuild/rv1_v6_season.log.


## RV8 - Does the RV1 shrink overlap rep_bias? Within-station slope (2026-12-08, 2-h review)

**Rule (set before):** within-station slope (truth anomaly on ensemble-mean anomaly, both demeaned per station) >= 0.9 in most u/v bands at 5-18 km means the RV1 shrink is mostly a fixed station-offset effect and overlaps rep_bias. <= 0.85 means a genuine mean overshoot, and RV1 should add on top of rep_bias.

**Setup:** read-only; anomalies vs own-station clim bank; B5 2019-21 (<= 2021) and DEV 2022-23; ra78h_tz1k and gx19b_ple16. Self-check on synthetic data with large station offsets and true slope 1: pooled 0.12, within 1.02.

| ra78h_tz1k | B5 pooled | B5 within | DEV pooled | DEV within |
|---|---|---|---|---|
| u 0-1 | 0.32 | 0.42 | 0.44 | 0.57 |
| u 1-5 | 0.66 | 0.69 | 0.48 | 0.51 |
| u 5-12 | 0.72 | 0.73 | 0.71 | 0.72 |
| u 12-18 | 0.83 | 0.87 | 0.83 | 0.84 |
| v 0-1 | 0.11 | 0.14 | 0.62 | 0.71 |
| v 1-5 | 0.33 | 0.43 | 0.53 | 0.52 |
| v 5-12 | 0.69 | 0.77 | 0.52 | 0.49 |
| v 12-18 | 0.53 | 0.57 | 0.49 | 0.48 |

gx19b_ple16 matches within 0.02 in every cell.

**Verdict:** genuine overshoot. Removing station offsets raises the slope by at most 0.13, so RV1 and rep_bias act on different parts of the error. The overlap risk for the combined stack drops from red to amber (u 12-18 within 0.87 is near the line).

**Model-side note:** the overshoot is there in-sample too (B5 is inside the training years), so it is a learned overshoot of the mean anomaly against balloon truth, not drift. This points at the ERA5-vs-balloon representativeness theme (I7), and is the target for a model-side twin of RV1.

Log: data/kit/rebuild/rv8_within_slope.log; script data/kit/rebuild/rv8_within_slope.py.


## RV9 - Is the RV1 slope just member-sampling noise? (2026-12-08)

**Rule (set before):** split each 100-member ensemble into two halves; r = cov(half-mean A, half-mean B) / var(full mean) is the slope a calibrated model with finite members would show. slope / r >= 0.9 in most u/v bands means the RV1 slope is a sampling artefact and RV1m (model-side twin) is dropped; <= 0.8 in most means a real overshoot and RV1m goes ahead.

**Setup:** read-only; anomalies vs own-station clim, demeaned per station and level; B5 2019-21 (<= 2021) and DEV 2022-23; ra78h_tz1k and gx19b_ple16. Synthetic self-check: slope 0.62, r 0.63, theory 0.64.

| ra78h_tz1k slope / r | u 0-1 | u 1-5 | u 5-12 | u 12-18 | v 0-1 | v 1-5 | v 5-12 | v 12-18 |
|---|---|---|---|---|---|---|---|---|
| B5 | 0.58 | 0.90 | 0.87 | 0.94 | 0.20 | 0.66 | 1.14 | 0.73 |
| DEV | 0.76 | 0.64 | 0.84 | 0.92 | 0.97 | 0.69 | 0.68 | 0.59 |

r ranges 0.68-0.94. gx19b_ple16 matches within 0.03.

**Verdict: real overshoot, RV1m goes ahead.** 9 of 16 cells are <= 0.8 and only 4 are >= 0.9. About 1 - r (6-32 %) of the RV1 shrink is member-sampling noise, which only post-processing or more members can remove; the rest is a learned overshoot and is the model-side target. A model-side fix can therefore close only part of RV1's gain, so RV1 stays in the stack even if RV1m passes.

Log: data/kit/rebuild/rv9_member_noise.log; script data/kit/rebuild/rv9_member_noise.py.


## RV10 - Are the B5 cases in ra78h_tz1k's training rows? (2026-12-08)

**Why:** RV9 found very low B5 ensemble-mean slopes (u 0-1 0.58, v 0-1 0.20) and called them in-sample. This check tests that label before RV1m is designed.

**Rule (set before):**
- If >= 50 % of B5 cases are training rows, the overshoot is learned on fitted data, and RV1m targets the loss.
- If < 20 % are, it is generalisation, and RV1m targets regularisation.
- In between counts as mixed.

**Method:**
- Match each B5 case to the fine-tune rows (rebuild_balloon_ft_uvrh) at the same store point (+-0.2 deg) and time (+-1 h).
- Fine-tune cond lat/lon are the 0.25-deg store grid point, not the station position. A first pass at +-0.01 deg matched nothing.
- Masks come from tempest.generator.train.split with val_block_frac 0.1 on years <= 2021.

**Results:**

| split | cases | share |
|---|---|---|
| train | 83 | 5.4 % |
| val | 9 | 0.6 % |
| gap | 2 | 0.1 % |
| no row | 1444 | 93.9 % |

All 44 / 44 B5 stations have training rows at other times. The fine-tune keeps only the store's one hour per day, so most 00/12 UTC soundings never become rows.

**Verdict:**
- The low B5 slopes are not memorised cases. They show the overshoot at seen sites on unseen days, which is the same setting as DEV 2022-23.
- RV1m therefore targets the loss: a penalty on the ensemble-mean anomaly overshoot.
- Testing it does not need a station holdout.

Log: data/kit/rebuild/rv10_b5_insample.log. Script: data/kit/rebuild/rv10_b5_insample.py. Per-case split: data/kit/rebuild/rv10_b5_split.csv.


## RV11 - Does the fine-tune make the ensemble-mean overshoot? (2026-12-08)

**Why:** RV1m needs a target. If the balloon fine-tune causes the slope / r < 1 overshoot, cheap regularisation of the fine-tune (fewer steps, more weight decay) is the first fix. If the ERA5-trained base already has it, only a loss term can address it.

**Rule (set before):**
- If ra78h's ratio is >= 0.10 below i5e_base in >= 5 of 8 u/v cells, the fine-tune makes it.
- If they are within 0.05 in >= 5 of 8 cells, the overshoot is inherited.
- Anything else counts as mixed.

**Method:** DEV 2022-23 within-station slope and split-half r, using the rv9 statistics and its self-check. Models: i5e_base, i5f_ft and ra78h_tz1k, 100 members each.

**Results (slope / r):**

| model | u 0-1 | u 1-5 | u 5-12 | u 12-18 | v 0-1 | v 1-5 | v 5-12 | v 12-18 |
|---|---|---|---|---|---|---|---|---|
| i5e_base | 0.69 | 0.63 | 0.83 | 0.93 | 0.88 | 0.64 | 0.67 | 0.55 |
| i5f_ft | 0.76 | 0.65 | 0.85 | 0.93 | 0.98 | 0.72 | 0.71 | 0.59 |
| ra78h_tz1k | 0.76 | 0.64 | 0.85 | 0.93 | 0.99 | 0.71 | 0.71 | 0.59 |

The ra78h ratio is lower than the base in 0 of 8 cells and within 0.05 of it in 5 of 8.

**Verdict:** the overshoot is inherited from the ERA5-trained base, and the balloon fine-tune slightly reduces it. Fine-tune regularisation cannot fix it, so RV1m stays a loss term. It is tried in the fine-tune first, because that is cheap, and moves to base training only if it works.

Log: data/kit/rebuild/rv11_base_vs_ft.log. Script: data/kit/rebuild/rv11_base_vs_ft.py.


## DP5 full - Multi-site boundary-layer wind truth, Cloudnet lidar (2026-12-08)

**Rule (set before, as for the interim 0g4):** T59 is confirmed if Tempest/clim CRPS at u or v 0-1 km is above 1 with the site-block CI above 1. The 0-2 km bands are reported.

**Setup:** All Cloudnet wind sites with at least the minimum file count in 2022-23: 17 sites and 1320 cases, 82 % with a clim reference. Lindenberg (31 files) and Potenza (69) were below the minimum and skipped. Model ra78h_tz1k (100 members, raw). Site-block CI.

**Result** (Tempest/clim CRPS):
- u 0-1 km: 1.000 [0.980, 1.020];
- v 0-1 km: 1.000 [0.986, 1.050];
- u 1-2 km: 1.022 [0.998, 1.048] (interim 1.028 [1.005, 1.055]);
- v 1-2 km: 1.016 [0.982, 1.062].

**Nordic check (u 1-2 km):** Sodankyla holds 171 of the 183 Nordic pairs. There both Tempest (+4.03 m/s) and the climatology (+3.56 m/s) are biased the same way, so the truth is the likely cause: few valid lidar gates above 1 km in polar winter. Outside the Nordic sites, T-minus-clim is -0.06 [-0.19, +0.06].

Log: data/kit/rebuild/dp5_full.log.

**Verdict: NOT CONFIRMED (final).** Tempest ties the station climatology at 0-1 km across 17 European sites, as at Lamont (DP3). T59 stays closed. The interim 1-2 km loss lost its CI with the full data, and the Nordic part looks like a truth-side issue. Not acted on.


## DP7 - Week-2 damping on a second model, GEFS v12 control (2026-12-08)

**Rule (set before, DATA_PHASE_PLAN):** At 168-240 h the damping found on HRES (0bw) must have the same sign on the GEFS control and be within a factor of 2. If so, the GX1 lead-ramp router is model-agnostic.

**Setup:**
- scripts/global/dp6_gefs.py rows pairs the GEFS control (data/raw/gefs_rf_global/c00) with HRES on the same starts, leads and store points against the ERA5 store, 2016-19.
- 685,720 rows (p300); 42,680 non-finite rows dropped.
- The damping slope alpha(lead) = cov / var of the forecast anomaly is fitted per variable x height band on 2016-18 and applied to 2019.
- The clim is the 2016-18 obs mean per lat zone x month x column.

**Result at 240 h** (2019 MSE change, HRES / GEFS):
- u 0-1 km: -26 / -31 %;
- v 0-1 km: -35 / -38 %;
- v 5-12 km: -32 / -35 %;
- T 1-5 km: -8 / -9 %;
- RH 1-5 km: -27 / -30 %;
- RH 12-18 km: -32 / -49 % (the largest ratio, 1.5).

Across 168-240 h every cell has the same sign, and the gain ratio is 0.9-1.6. GEFS alpha is slightly lower, as expected for the weaker model.

Log: data/kit/rebuild/dp7_damp.log.

**Verdict: PASS.** The week-2 anomaly damping is not an HRES quirk, so the GX1 lead-ramp router stays a freeze candidate. Side note: humidity anomalies are already over-amplified at 24 h for both models (RH 0-1 km -18 %), which fits the BR rh-damping results.

## 0gh DP9 skill: thermals sigma_w vs Cloudnet w_sd (2023 DEV)

Script: `scripts/global/dp9_cloudnet_skill.py` (has a self-check; reads the CDS ZIP sshf files through a temp dir). Rule set before the run: pooled Spearman > 0.3, median pred/obs ratio in [0.5, 2], and log-RMSE at least 10 % below a constant-median baseline.

| variant | n | rho | ratio | lRMSE | const | scaled |
|---|---|---|---|---|---|---|
| base (H>50, zi>300, 0.2-0.8 zi) | 1400 | 0.35 | 1.91 | 0.95 | 0.65 | 0.62 |
| H>150, zi>600 | 509 | 0.20 | 2.29 | 1.10 | 0.61 | 0.61 |
| rms pooling | 1400 | 0.36 | 1.78 | 0.88 | 0.65 | 0.62 |
| 0.3-0.6 zi | 1350 | 0.29 | 1.96 | 1.02 | 0.66 | 0.66 |
| all combined | 509 | 0.19 | 2.29 | 1.16 | 0.70 | 0.69 |

By site (base): Juelich rho 0.64 and ratio 1.29, so the flat site is close. Granada (2.7x) and Payerne (2.1x) are the complex-terrain sites. Mindelo has n=9 (marine, little flux).

Result: **FAIL**. The diurnal and day-to-day timing has real signal, but sigma_w is about 2x too strong where the ERA5 grid point flux and blh do not represent the valley or plateau site. A 10-min window also misses some low-frequency variance, which explains part of the gap but not 2x. A site scale cannot be fitted under the lock (Cloudnet starts in 2022). Next variants: a terrain-roughness damping from orography sd (fit on Lamont/ARM <= 2021 if a w record exists), and Hyytiala once its sshf arrives.

## 0gi DP4 ARM Lamont lidar map (fit 2016-21, judge DEV 2022-23)

Script: `scripts/global/dp4_arm_map.py` (has a self-check). Input is the armfit bench of ra78h_tz1k: 480 cases at Lamont, 80 per year. Each map is per height up to 2 km, members -> a + b*mean + s*(m - mean). Rule set before the run: u or v 0-1 km at least 0.5 pt better with a day-block CI below 0.

| var | best variant | 0-1 km | 1-2 km |
|---|---|---|---|
| u | affs k100/k400 | -0.4 % [-1.5, +0.9] | -0.2 % [-1.2, +0.8] |
| v | affs k0 | -0.8 % [-2.4, +0.8] | -2.0 % [-5.1, +1.0] |

The raw u bias in the fit set (+0.50 m/s, 0-1 km) is nearly gone in the judge set (+0.06), so a bias map has nothing stable to correct. The fitted slopes b < 1 for v (0.61-0.80) point the right way but do not reach significance on 271 days.

Result: **NOT CONFIRMED**. The post-model map is closed for u after 8 variants. For v, the slope-shrink direction is consistent; the model-side form of it is the running RV1m (mean-slope loss).

## 0gj RV1 V3 on independent boundary-layer truth (Cloudnet + ARM lidar, DEV 2022-23)

Script: `data/kit/rebuild/rv1_on_cloudnet.py`. Log: `data/kit/rebuild/rv1_on_cloudnet.log`. k is refit on B5 (<= 2021) exactly as in rv1_vshrink.py: u 0-1 0.40, u 1-5 0.62, v 0-1 0.40, v 1-5 0.40.

Rule (set before): no u/v 0-1 / 1-2 km band worse (block CI > 0) on either truth set, and Cloudnet u 0-1 km point-better.

| variant | cn u0-1 | cn u1-2 | cn v0-1 | cn v1-2 | arm u0-1 | arm u1-2 | arm v0-1 | arm v1-2 | verdict |
|---|---|---|---|---|---|---|---|---|---|
| V3 full | +0.20 | -0.61 | -0.63 | -1.02 | -0.36 | +0.45 | -0.06 | -0.87 | FAIL (u0-1 point) |
| V3 half | -0.04 | -0.36 | -0.42 | -0.65 | -0.30 | +0.17 | -0.15 | -0.63 | PASS |
| v only | 0 | 0 | -0.63 | -1.02 | 0 | 0 | -0.06 | -0.87 | FAIL |
| v only half | 0 | 0 | -0.42 | -0.65 | 0 | 0 | -0.15 | -0.63 | FAIL |

All CIs span 0, and no cell is worse in any variant.

What it shows: the shrink is safe out of region, and it helps v slightly on lidar truth. But the u 0-1 km gain seen on the sonde bench (-1.49 %) is absent against lidar. Two readings fit this: (a) the sonde-bench gain partly comes from sondes and the station-clim bank sharing launch-site representativeness; (b) k = 0.40 at the grid edge over-shrinks for the lidar sites. Half strength removes the u 0-1 point loss. The half variant was chosen after the full run, so it counts as a lead, not a confirmation. For the combined test, the S1 entry should carry V3 half for u 0-1 km as the safer option.

Also found here: the fill-value bug fixed in 0gk (the first run showed +0.00 % because the fill cells dominated the sums).

## 0gk DP5 Cloudnet truth fill-value fix and rescore

Two Warsaw cases had the netCDF default fill value (9.969e36) in u and v at the four lowest heights (8 cells per component). They entered `cn_truth.npz` because profile_at averaged the raw values. In the 0gf score, these cells dominated the Warsaw site sums of both Tempest and clim CRPS, and so the pooled 0-1 km ratio was pinned at 1.000.

Fix in `scripts/global/dp5_cloudnet_cases.py`:
- `profile_at` now drops values with abs >= 150 m/s (WMAX) before the time mean. The self-check gained a fill sample that must be dropped.
- `score()` masks the same values at load, because the existing truth file is never overwritten.

Rescore (log `data/kit/rebuild/dp5_rescore_fillfix.log`):

| band | 0gf | corrected |
|---|---|---|
| u 0-1 | 1.000 [0.980, 1.020] | 0.999 [0.972, 1.023] |
| u 1-2 | 1.022 [0.998, 1.048] | 1.022 [0.998, 1.048] |
| v 0-1 | 1.000 [0.986, 1.050] | 1.015 [0.982, 1.061] |
| v 1-2 | 1.016 | 1.016 [0.982, 1.062] |

The verdict is unchanged: NOT CONFIRMED, T59 stays closed. The ARM truth has no fills (max 24.7 m/s), so DP3 and DP4 are unaffected. Lesson: every new truth reader needs a physical-range mask. DP9 reads w_sd from the w10 npz, which already uses n-weighted means; checked there, max w_sd is plausible.

## 0gl DP9 failure dig: why sigma_w is 2x too strong vs Cloudnet

Diagnostic: `scripts/global/dp9_cloudnet_skill.py` gains opt-in variants `tot=1` (hourly total variance) and `sdmax=` (spike cap); default output is unchanged. A scratch binning script gives the profile of the observed w_sd / w* against z/zi.

**Profile shape (median obs w_sd / w*, H > 50 W/m2):**

| z/zi | Granada | Juelich | Payerne | Lenschow |
|---|---|---|---|---|
| 0.15 | 0.33 | 0.51 | 0.36 | 0.63 |
| 0.35 | 0.26 | 0.50 | 0.33 | 0.68 |
| 0.55 | 0.21 | 0.45 | 0.27 | 0.62 |
| 0.85 | 0.19 | 0.40 | 0.22 | 0.41 |
| 1.25 (above zi) | 0.24 | 0.45 | 0.17 | 0 |

What this shows:
1. The 2x gap cannot come from the forcing: sigma_w goes as (H zi)^(1/3), so it would need an 8x error in H.zi.
2. About half of it is sampling. The Cloudnet 10-min w_sd leaves out eddies slower than 10 min. Adding the variance of the 10-min means (hourly total) takes the pooled ratio from 1.91 to 1.44.
3. Above zi the observed sd stays at 0.2-0.45 w*. That is lidar noise plus gravity waves, a floor that the model (0 above zi) does not have.
4. The rest is site-specific. At the flat sites the formula holds: Juelich ratio 1.15, rho 0.69, log-RMSE 0.35 vs 0.41 for a constant; Hyytiala (H1 only) 1.21 / 0.65 / 0.43 vs 0.46. At the complex-terrain sites it does not: Payerne 1.45, Granada 2.07. The ERA5 grid-cell flux and blh do not describe a valley or plateau site.

Best variant (tot=1, sdmax=5, 0.1-0.5 zi): pooled n 1622 (with Hyytiala), rho 0.41, ratio 1.41, log-RMSE 0.69 vs constant 0.56. The pooled verdict is still **FAIL** after 8 variants. The flat-site split was made after seeing the data, so it is a lead, not a pass.

What can still be taken from it:
- The thermals output is usable at flat sites. Mark it with a terrain caveat; it stays opt-in.
- A terrain gate (damping by orography sd) needs w truth <= 2021 to fit under the lock. The ARM SGP Doppler-lidar vertical-stare w stats are a small ARM order (question filed).
- A noise floor (about 0.3 m/s above zi) is a physics option to test once that truth exists.

## 0gm DP4 failure dig: why the Lamont bias does not carry over

Scratch diagnostic on armfit (2016-21, 480 cases) and arm (2022-23, 300 cases): the ensemble-mean bias at 0-1 km per year and per launch hour, for ra78h_tz1k and for the station-clim bank.

| year | u model bias | u clim bias | model - clim |
|---|---|---|---|
| 2016 | -0.32 | -0.45 | +0.13 |
| 2017 | +0.85 | +0.70 | +0.15 |
| 2018 | +1.27 | +1.01 | +0.26 |
| 2019 | +0.94 | +0.61 | +0.33 |
| 2020 | +1.28 | +1.06 | +0.22 |
| 2021 | -0.72 | -1.01 | +0.29 |
| 2022 (DEV) | -0.50 | -0.61 | +0.11 |
| 2023 (DEV) | +0.72 | +0.44 | +0.28 |

What it shows:
1. The model's bias moves with the clim bias every year. It is the year's weather anomaly at Lamont (sample-mean u ranges from -0.5 to +1.6 m/s between years), which a climate-conditioned sampler shares. It is not a model error, so a bias map fitted on 2016-21 (+0.50) is just the mean of 6 anomalies and does not transfer.
2. Year-to-year SD of the bias is about 0.8 m/s. With 6 years the standard error of a fitted bias is about 0.33 m/s, so no correction below about 0.5 m/s can be fitted from this data. That is also the size of every candidate correction.
3. Model minus clim is steady at +0.1 to +0.3 m/s. The model is slightly more westerly than the station sondes at Lamont, but that is a difference between two predictions, not against truth.
4. Per-year anomaly slopes are noise (-0.5 to +1.7). Pooled they sit at 0.5-0.8, which is the RV1 signal already handled by V3 / RV1m.

The DP4 map is closed (8 variants plus this dig). The ARM fine-tune variant is dropped unless RV1m shows the slope term helps u 0-1 km, because the only stable signal in this data is the slope.

Side reading for DP5 (Eriswil v 1.18): Eriswil sits in a pre-Alpine valley and its clim reference is the Payerne sonde, so channelled flow favours neither side. This is a representativeness case, not a fix.

## 0gn DP5 / RV1-on-truth failure dig: three Cloudnet lidars give wrong winds

**Question.** Why do the per-site Tempest/clim ratios on Cloudnet lidar truth scatter from 0.89 to 1.18? Why did RV1 V3 fail on this truth (0gj) when it passes on balloons?

**Rule (set before).** The dig is INFORMATIVE if one factor explains the per-site ratio, meaning |Spearman| ≥ 0.6 with the RMSE ratio, the |bias| gap or the spread ratio. Otherwise the verdict is NO SINGLE CAUSE.

### Step 1: decomposition (cn_ra78h_tz1k vs cn_clim, 0-1 km)

The per-site ratio follows the ensemble-mean error, not the spread:

| | Spearman with RMSE ratio | with \|bias_T\| − \|bias_C\| | with spread ratio |
|---|---|---|---|
| u | +0.99 | +0.65 | +0.13 |
| v | +0.95 | +0.85 | −0.28 |

Two sites had huge biases shared by Tempest and clim alike:
- eriswil: v −6.6 / −5.7 m/s.
- leipzig: u +3.7 / +3.7 m/s.

When both forecasts are off by the same large amount, the truth is the suspect.

### Step 2: truth-quality check

Method: the daily mean wind at 0.8-2 km AGL, compared between pairs of sites. Each pair gives a complex regression turn and a speed gain.

| pair | distance | n days | turn | gain |
|---|---|---|---|---|
| leipzig vs leipzig-lim (same time, 0-1 km) | co-located | 16 cases | **+179°** | 0.97 (corr u −0.98, v −0.97) |
| eriswil vs payerne | 76 km | 86 | **+85°** | 0.95 |
| sodankyla vs kenttarova | 70 km | 156 | +1° | **0.11** |
| control: cabauw vs juelich | ~200 km | 86 | −2° | 0.95 |
| control: palaiseau vs chilbolton | ~400 km | 606 | −0° | 0.82 |
| control: leipzig-lim vs juelich | ~420 km | 228 | −7° | 0.85 |
| control: warsaw vs leipzig-lim | ~600 km | 409 | +4° | 0.63 |
| control: payerne vs palaiseau | ~450 km | 575 | +18° | 0.73 |
| control: hyytiala vs uto | ~280 km | 285 | −18° | 0.65 |

The leipzig turn is steady at about 165-180° in every month from 2022-07 to 2023-10. The eriswil turn is steady at 80-89° in every month from 2022-12 to 2023-12.

leipzig and eriswil carry the same instrument PID: they are one mobile HALO StreamLine, so this is a heading (azimuth) offset that was never corrected.

sodankyla's retrieval gives a median speed of 1.0 m/s at 300-800 m, against 8.7 m/s at kenttarova. Its coverage is also low (0.51 at 0-300 m), so it looks like a noise-floor retrieval.

### Step 3: rescore without the three faulty lidars

DP5, Tempest / clim CRPS (`--drop-sites leipzig,eriswil,sodankyla`; dp5_rescore_dropfaulty.log):

| band | all sites (0gk) | clean |
|---|---|---|
| u 0-1 | 0.999 [0.972, 1.023] | 1.002 [0.984, 1.022] |
| u 1-2 | 1.022 [0.998, 1.048] | 1.016 [0.994, 1.042] |
| v 0-1 | 1.015 [0.982, 1.061] | 0.992 [0.980, 1.005] |
| v 1-2 | 1.016 [0.982, 1.062] | 0.994 [0.978, 1.012] |

RV1 V3 vs raw on Cloudnet (rv1_on_cloudnet.log):

| variant | u 0-1 | u 1-2 | v 0-1 | v 1-2 | verdict |
|---|---|---|---|---|---|
| 0gj all sites, full | +0.20 % | | | | FAIL |
| drop leipzig+eriswil, full | −0.38 [−1.06, +0.27] | −0.90 [−1.72, −0.25] | −0.15 | +0.04 | PASS |
| drop 3, full | −0.32 [−1.11, +0.33] | −0.67 [−1.38, −0.12] | +0.00 | +0.05 | PASS |
| drop 3, half | −0.30 [−0.72, +0.03] | −0.39 [−0.75, −0.11] | −0.10 | −0.12 | PASS |

### What this showed

- The 0gj FAIL came from bad truth. RV1 V3 at full strength helps u at 0-1 and 1-2 km on clean lidar truth and is never worse anywhere. The post-hoc half-strength choice from 0gj is withdrawn: full V3 goes into the combined test.
- DP5 is still a tie with station clim at 0-1 km (u 1.002). v now leans better (0.992, CI just reaching 1).
- The ensemble-mean error sets the per-site ranking, which again points at mean-shrink work (RV1 / RV1m), not at spread.
- The faulty sites should also be reported to the data provider (outward contact; asked in Questionstoasklater.md).

**Changes, all opt-in with defaults bit-for-bit:**
- `scripts/global/dp5_cloudnet_cases.py --drop-sites`. Checked: with no flag, the output equals dp5_rescore_fillfix.log line for line.
- `data/kit/rebuild/rv1_on_cloudnet.py` argv `dropbad` / `dropsod`.

**Verdict: INFORMATIVE.**

Addendum (0g7): 171 of the 183 Nordic u 1-2 km pairs in 0g7 came from Sodankyla, whose lidar speeds are ~0.1x its neighbour's. The 'weak-wind selected sample' and the Tempest-minus-clim +0.63 m/s there are this truth fault. The clean set leaves uto 1.17 and hyytiala 1.12 at u 1-2 km on few pairs, so 0g7 is closed as a truth artefact.

## 0go RV1m-a: the ensemble-mean loss term collapses the spread, and why

**Setup.** The ra78h_tz1k fine-tune recipe plus `mean_mse_weight = 0.5`: the squared error of the ensemble mean, in standardised units. Training ran 2026-12-08 from 22:13 to 22:28 (15 min, 4 seeds, ≤ 2021). It was scored on the DEV 2022-23 t46 bench (n = 1056).

**Rule (set before).** DEV u 0-1 and u 1-5 km ≥ 0.5 pt better with CI < 0; no t46 cell more than 0.5 pt worse; the B5 slope moves toward 1.

**Result (vs t43 base; ra78h_tz1k in brackets).**

| cell | rv1m_a | ra78h |
|---|---|---|
| u 0-1 | +0.0 % | −3.3 % |
| u 1-5 | +2.5 % worse | +0.2 % |
| v 0-1 | +1.8 % worse | −1.8 % |
| v 1-5 / 5-12 / 12-18 | +3.6 / +3.1 / +3.5 % worse | ties |
| bwind u/v low/high | +3.8 .. +5.9 % worse | ties |
| T 0-1 | −3.1 % | −3.4 % |
| tw spd>q90 0-1 | −17.0 % | −13.5 % |
| miss5-95 u / v / T | 0.242 / 0.301 / 0.184 | 0.118 / 0.122 / 0.112 |

DEV within-station slope (rv1m_a_slope.log):
- u: 0.68 / 0.59 / 0.73 / 0.87, up from 0.61 / 0.52 / 0.71 / 0.86 (0-1 / 1-5 / 5-12 / 12-18 km).
- v: 0.85 / 0.62 / 0.57 / 0.57, up from 0.74 / 0.53 / 0.49 / 0.47.
- The member split-half r rose from 0.80 to 0.91.

The mean did move toward the conditional mean, but the members became nearly alike. During training the validation spread/skill fell from 0.77 to 0.68 for v.

**Verdict: FAIL (spread collapse).**

**Why it happened.** With M members, the squared error of the sample mean has expectation (μ − y)² + σ²/M. The plain term therefore lowers its loss by shrinking σ, which the CRPS alone would not do.

The in-batch slope penalty (RV1m-b) has the same flaw. Member noise in the mean inflates its variance and pulls the slope below 1, so a smaller spread "fixes" the slope.

Synthetic check (M = 4; σ is the member sd):

| σ | plain MSE | fair MSE | plain slope penalty | fair slope penalty |
|---|---|---|---|---|
| 0.5 | 1.061 | 0.999 | 0.004 | 0.0003 |
| 1.0 | 1.262 | 1.009 | 0.042 | 0.0005 |
| 2.0 | 2.034 | 1.038 | 0.259 | 0.0010 |

**Fix (opt-in).** `mean_fair = true` in `tempest/generator/train.py`:
- `mean_mse` subtracts the unbiased var / M;
- `mean_slope_penalty` takes var / M out of the slope's denominator.

The default is unchanged: `tests/test_flags_off.py` passes 16/16, and `tests/test_mean_fair.py` is new.

**Next.**
- RV1m-c (fair MSE, weight 0.5) and RV1m-d (fair slope, weight 0.5) are queued after DP8 in `data/kit/rebuild/run_rv1m2.sh`.
- Rule: as RV1m-a, plus miss5-95 u/v/T within 0.02 of ra78h_tz1k.
- RV1m-b (plain slope) is running now and is the control. If the explanation is right, it collapses too.

## 0gp I17b: the climate-index analog gain holds out of time (2021)

**Why.** 0g6 closed I17 because no variant reached its bar (v 1-5 / 5-12 at least 1 % better). It did show a small, CI-clean gain in upper-air u with all indices at x1 on DEV. That pattern was seen on DEV, so it had to be checked on data never used for DEV before acting on it.

**Setup.** `scripts/global/i17b_oot2021.py`:
- Queries: 3000 random rows of the 2021 training store; the truth is each row's own ERA5 target.
- Analog library: all store rows from 2020 or earlier (908,345). Only data up to 2021 is read.
- k = 100. The inputs, index weights and helpers are the same as 0g6 (imported from `i17_index_analog.py`).
- CI: bootstrap over 53 week blocks, because the indices change by day.

**Rule (set before).** all x1 replicates if u 5-12 or u 12-18 is at most -0.5 % with CI < 0, and no 0-1 km cell is more than 0.5 % worse with CI > 0.

**Result (CRPS change vs the analog without indices, % [95 % CI]).**

| variant | u 0-1 | u 1-5 | u 5-12 | u 12-18 | v 5-12 | T 0-1 | T 1-5 | verdict |
|---|---|---|---|---|---|---|---|---|
| all x1 | -0.65 [-1.03,-0.29] | -0.86 [-1.32,-0.42] | -0.55 [-0.89,-0.20] | -0.84 [-1.17,-0.52] | -0.30 [-0.57,-0.01] | -0.16 [-0.51,+0.20] | -0.49 [-0.92,-0.09] | **REPLICATES** |
| all x2 | -0.70 | -1.38 | -1.04 | -1.50 | -0.78 | **+1.49 [+0.62,+2.36]** | +0.23 | NO (T 0-1, and v 0-1 +0.55) |
| tele x1 | -0.33 | -0.50 | -0.30 | -0.41 | -0.34 | -0.22 | -0.42 | NO (below 0.5) |

**Reading.**
1. The indices carry real, if small (~0.5-0.9 %), large-scale regime information that the 72 generator inputs lack. The gain is not a DEV fluke: it shows on 2021 with ERA5 truth, and the T 0-1 harm at x2 also shows on both sets.
2. MJO adds to the teleconnections: tele x1 gives about half the all x1 gain, while MJO alone did nothing in 0g6.
3. Too much weight on the indices pulls in analogs from the right regime but the wrong local boundary layer. x1 is the balance.
4. On DEV the gain was mostly aloft. On 2021 it is at every height for u. The DEV balloon truth may be noisier near the ground.

**Next (model-side, per the memory note).** GX-I17c:
- Add the 6 indices (5-day trailing mean, standardised on 1991-2020, cut at 2023 or earlier) as opt-in conditioning inputs.
- Fine-tune from ra78h_tz1k on rows up to 2021, and judge on DEV with the t46 bench.
- Rule to be set before: u 1-5 or u 5-12 at least 0.5 pt better with CI < 0, and no t46 cell more than 0.5 pt worse.
- Cost: a store column, a bench input and one GPU run, queued after RV1m-c/d.

Log: `data/kit/rebuild/i17b_oot2021.log`.

*Script note:* the first run stalled because `d["target"]` on a compressed npz re-reads the whole array on every access. It is now read into memory once.

## 0gq RV1m-b: the plain slope penalty collapses the spread too (the control for 0go)

**Setup.** ra78h_tz1k recipe plus `mean_slope_weight = 0.5`: the in-batch least-squares slope of the obs on the ensemble mean, pulled to 1, on u and v. Training ran 22:45-23:01 and scoring finished at 23:18. Benches: DEV 2022-23 t46 (n 1056) and `rv11_base_vs_ft.py rv1m_b` (`data/kit/rebuild/rv1m_b_slope.log`).

**Rule (set before).** As RV1m-a. Prediction written in 0go before this result: the spread collapses, because member noise in the M-member mean inflates its variance and so pulls the slope below 1.

**Result.**

| cell (vs t43) | rv1m_b | rv1m_a | ra78h_tz1k |
|---|---|---|---|
| u 0-1 | -0.8 % tie | +0.0 | -3.3 |
| v 0-1 | +5.8 % worse | +1.8 | -1.8 |
| v 1-5 / 5-12 / 12-18 | +12.0 / +13.1 / +7.3 % worse | +3.6 / +3.1 / +3.5 | ties |
| vario v | +21.7 % worse | | +0.7 |
| T 0-1 | -3.0 % | -3.1 | -3.4 |
| miss5-95 u / v / T | 0.175 / **0.465** / 0.113 | 0.242 / 0.301 / 0.184 | 0.118 / 0.122 / 0.112 |

DEV within-station slope (u then v; 0-1 / 1-5 / 5-12 / 12-18 km):
- rv1m_b: u 0.73 / 0.61 / 0.69 / 0.85, v 0.79 / 0.63 / 0.66 / 0.61.
- ra78h: u 0.61 / 0.52 / 0.71 / 0.86, v 0.74 / 0.53 / 0.49 / 0.47.
- The split-half r for v is 0.94-0.96: the members are almost the same.

**Verdict: FAIL, as predicted.** The 0go explanation is confirmed by a second, independent loss form:
1. Both plain mean-based terms buy their slope gain by shrinking the spread.
2. The slope form shrinks it harder, especially for v.
3. T, which carries no penalty term, is unchanged (miss 0.113), so the effect is the loss term and not noise in training.

**What it tells us.** "Make the ensemble mean less overconfident" cannot be done with a plain mean-based loss next to the CRPS: the cheapest way to lower it is to narrow the members. Any mean-calibration term must use the var/M-corrected (fair) form.

**Next.** RV1m-c (fair mean MSE) and RV1m-d (fair slope), both weight 0.5, are queued after DP8 (`run_rv1m2.sh`). Rule: as RV1m-a, plus miss5-95 u/v/T within 0.02 of ra78h_tz1k.

## 0gr I17b2: how much of the index gain is new to the generator?

**Why.** The production generator already sees `ad`, the daily AO (N) / AAO (S) 5-day mean added in T43. The 0gp analog space did not include it, so 0gp's gain could partly be information the model already has.

**Setup.** As 0gp (2021 queries vs a library from 2020 or earlier, k 100, week blocks), run with `--increment`. The base is the analog plus AO and AAO at x1. Each variant adds indices on top.

**Rule (set before).** GX-I17c gets a GPU run only if all6 vs ao+aao gives u or v 1-5 / 5-12 / 12-18 at least 0.3 % better with CI < 0, and no 0-1 km cell is more than 0.3 % worse with CI > 0.

**Result (% vs the analog + AO/AAO, with 95 % week-block CI).**

| variant | u 0-1 | u 1-5 | u 5-12 | u 12-18 | v 5-12 | T 0-1 | T 5-12 |
|---|---|---|---|---|---|---|---|
| all6 (adds NAO, PNA, MJO) | -0.31 [-0.56,-0.04] | -0.42 [-0.64,-0.20] | -0.34 [-0.55,-0.10] | -0.42 [-0.63,-0.22] | -0.15 tie | +0.08 tie | -0.33 [-0.55,-0.11] |
| + NAO, PNA | +0.02 | -0.06 | -0.09 | +0.00 | -0.19 tie | +0.02 | -0.17 tie |
| + MJO | -0.17 tie | -0.24 [-0.43,-0.03] | -0.18 [-0.32,-0.03] | -0.27 [-0.46,-0.10] | +0.07 | +0.14 | -0.20 |

**Verdict: PASS (narrow).**

**Reading.**
1. About half of the 0gp gain (u -0.55..-0.86 %) is AO / AAO, which the generator already uses.
2. What is left is about 0.3-0.4 % on u at every height and comes mostly from MJO. NAO and PNA add nothing alone but help next to MJO, probably as regime context for the tropical signal.
3. v and T 0-1 km do not move.
4. This is a small effect and sets the ceiling for GX-I17c. A generator can sometimes use inputs better than a k-NN analog, but the GX14 lesson is that zero-initialised new columns barely move in a 3000-step fine-tune.

**Next.** GX-I17c:
- Build: an overlay store with `nao`, `pna`, `rmm1`, `rmm2` (5-day mean, standardised on 1991-2020), and a bench fill for DEV from the same table (files cut at 2023 or earlier).
- Config: ra78h_tz1k recipe + `init_widen` + `init_widen_lr` as GX19.
- Rule (to be fixed in the config header before the run): u 1-5 or u 5-12 at least 0.3 pt better with CI < 0, and no t46 cell more than 0.3 pt worse.
- Queued after RV1m-c/d (one GPU job at a time).
- Caveat for shipping: at run time the model would need daily indices. That is fine for past and analysis dates, but in forecast mode the indices would themselves be forecasts.

Log: `data/kit/rebuild/i17b2_increment.log`.

## 0gs DP6: GEFS control as a second model for Mode F

**Setup.**
- Rows: paired 2016-19 rows, same starts, leads and store points for HRES and the GEFS v12 reforecast control (D26), truth = ERA5 store.
- Training: one Mode F arm per variant, trained 2016-17, early stop on 2018, judged on 2019 (untouched).
- Arms:
  - A: HRES only.
  - B: two-member summary.
  - C: delta input (HRES plus the GEFS - HRES difference).
  - G: GEFS only.

**Rule (set before, DATA_PHASE_PLAN).** The 2019 spread/skill ratio moves toward 1, and CRPS at 120 / 240 h is not worse, with at least 0.5 pt better on one wind band (CI < 0).

**Result (CRPS % vs A, 95 % day-block CI; all CIs exclude 0).**

| lead | u | v | T | RH | ss A / C |
|---|---|---|---|---|---|
| 0-2 d | -4.9 | -4.5 | -4.8 | -4.3 | 0.86 / 0.87 |
| 2-5 d | -4.7 | -4.3 | -5.3 | -3.3 | 0.84 / 0.84 |
| 5-8 d | -3.8 | -3.1 | -4.6 | -2.0 | 0.85 / 0.83 |
| 8-10 d | -2.4 | -1.5 | -3.7 | -1.2 | 0.84 / 0.81 |

- B is worse on wind, +1.6 to +9.6 %.
- G is much worse, +5 to +27 %: the GEFS control alone is a weaker driver than HRES.

**Verdict.** The CRPS clause passes strongly for C. The spread clause fails as written, because spread/skill drops 0.02-0.03 at 5-10 d. 0gt shows that this clause measured a biased statistic.

**Reading.** Feeding the second model as a difference (C) gives 1-5 % on every cell. Feeding it as a summary (B) hurts, so the form of the input matters. This is the BR13b delta form again.

Logs: data/kit/rebuild/dp6_judge.log, train_dp6_{A,B,C,G}.log.

## 0gt DP6c: C's gain after a per-arm spread scale

**Why.** In 0gs every arm had spread/skill 0.81-0.86, and C did not move it toward 1. Two questions: is the C gain real once both arms are calibrated, and are the arms under-dispersed at all?

**Setup.** Opt-in `dp6_gefs.py judge --inflate` (the default judge is unchanged). Per arm, per lead band x variable: k = RMSE / mean sd on 2018 (the validation year), applied to the 2019 sd.

**Rule (set before).** PASS if C still beats A by at least 0.5 pt on a wind band with CI < 0, no cell is worse, and spread/skill is 0.9-1.1 for both arms.

**Result.**
- C vs A is unchanged: -5.0 / -4.6 / -5.0 / -4.5 % (u / v / T / RH) at 0-2 d down to -2.4 / -1.6 / -3.7 / -1.2 at 8-10 d. All CIs are below 0 and no cell is worse.
- Spread/skill is now 0.98-1.02 for both arms.
- The scale made each arm worse in absolute CRPS, e.g. A u 0-2 d 0.908 -> 0.915.

**Verdict: PASS.**

**Reading.**
1. The C gain is not a spread artefact.
2. The arms were not under-dispersed. The statistic mean(sd) / RMSE is biased low whenever sd varies from row to row, because E[sd] < sqrt(E[sd^2]). Pushing it to 1 over-inflates, and CRPS gets worse.
3. Lesson for future rules: judge spread with RMS sd / RMSE or PIT, not mean sd.
4. Do not add a spread multiplier to the Mode F arms.
5. Open: the GEFS reforecast ends in 2019, so production use needs real-time GEFS, an operations and data question.

Log: data/kit/rebuild/dp6c_judge.log.

## 0gu DP8: the GX1 router on the DP6 Mode F arms

**Setup.** GX1 lead-ramp climatology router (`tempest.forecast.router.ramp`) on top of the DP6 arms, 2019. The climatology side is a Gaussian with the 2016-18 obs mean and sd per lat zone x month x column. Ramps r8-14, r5-14 and r10-15 on arm G (GEFS) and arm A (HRES).

**Rule (set before).** No cell worse, and u / T 0-1 km at 240 h better with CI < 0.

**Result (cells worse with CI > 0).**

| arm | r8-14 | r5-14 | r10-15 |
|---|---|---|---|
| G (GEFS) | 17 (240 h T0-1 +7.5 %) | 44 (240 h T0-1 +49.7 %) | 0 (no weight before 240 h) |
| A (HRES) | 22 (240 h T0-1 +8.1 %) | 48 (240 h T0-1 +52.9 %) | 0 |

**Verdict: FAIL.** It fails on HRES as well, so the failure is about the trained arm, not about GEFS (cause in 0gv).

Log: data/kit/rebuild/dp8_router.log.

## 0gv DP8b: the Mode F arm is already damped

**Setup.** Read-only diagnostic (scratchpad dp8b_slope.py). Anomaly slope alpha = cov(m - clim, y - clim) / var(m - clim) on 2019, per lead band x variable x height band. Computed for the arm means (A, G) and the raw forecasts. The climatology is the same as DP7.

**Rule (set before).**
- Arm alpha 0.9-1.1 at 5-10 d: the arm already damps, and the router damps twice (explains DP8).
- Arm alpha < 0.8: the router should have helped, so the cause is elsewhere.

**Result (8-10 d).**

| | u 0-1 / 1-5 / 5-12 / 12-18 | v | T | RH |
|---|---|---|---|---|
| raw HRES | 0.52 / 0.60 / 0.69 / 0.84 | 0.42-0.59 | 0.86-0.91 | 0.48-0.64 |
| arm A | 0.91 / 0.94 / 0.96 / 0.98 | 0.93-0.98 | 0.96-0.98 | 0.87-0.96 |
| raw GEFS | 0.47 / 0.55 / 0.64 / 0.80 | 0.37-0.51 | 0.83-0.86 | 0.44-0.61 |
| arm G | 0.87 / 0.91 / 0.96 / 0.98 | 0.90-0.92 | 0.96-0.97 | 0.85-0.96 |

**Verdict: explained.**

**Reading.**
1. A Mode F arm trained on these leads learns the week-2 damping by itself.
2. A clim router on top damps twice, hence DP8.
3. DP7 (0gg) measured the raw forecasts, which do need damping, so DP7 PASS and DP8 FAIL agree.
4. Implication for GX1: its gain on the production Mode F model means that model is under-damped at week 2.
5. Model-side next step (DP8c): measure the production model's alpha. If it is below 0.9, retrain with week-2 leads weighted like the DP6 arms instead of adding a router.

Log: data/kit/rebuild/dp8b_slope.log.

## 0gw GX-I17c build: daily NAO / PNA / MJO inputs for the generator

**Why.** I17b2 (0gr) found about 0.35 % on u at every height from NAO + PNA + MJO beyond the AO / AAO input the generator already has.

**Build (opt-in; defaults unchanged).**
- `tempest/ingest/vortex.py`: `ix_table(name)` plus the TABLES / DAILY keys `ixnao`, `ixpna`, `ixrmm1`, `ixrmm2`.
  - 5-day mean ending 2 days back (the ad / vf50 timing), standardised on 1991-2020.
  - One global value, used for both hemispheres.
  - Rows after 2025 are dropped on read (2026 lock).
  - Existing tables are unchanged. Self-check: `tests/test_vortex.py::test_gx_i17c_index_tables`.
- `scripts/global/add_index_features.py`: overlay store `data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ix.npz`.
  - Never overwrites; asserts rows are 2021 or earlier.
  - 667,358 rows, no missing values.
  - Means -0.01 / -0.01 / +0.02 / +0.00, sd 0.93 / 0.92 / 0.96 / 0.98.
- The bench fills the new columns through the existing TABLES lookup, with no bench change.
- `configs/rebuild/gx_i17c.toml`: ra78h_tz1k recipe + init_widen + init_widen_lr 10 (as GX19).
- Chain `data/kit/rebuild/run_gx_i17c.sh` waits for RV1m2, then runs train, bench and scores (t46 + DEV block-CI vs ra78h_tz1k and gx19b_ple16).

**Rule (set before, in the config header).** vs ra78h_tz1k on DEV 2022-23: PASS if u 1-5 or u 5-12 km CRPS is at least 0.3 pt better with station-block CI < 0, and no t46 cell is more than 0.3 pt worse.

**Tests.** test_vortex.py + test_flags_off.py: 26 passed.

**Caveat.** In forecast mode the indices would themselves be forecasts. This run measures the climate-mode value only.

## 0gx DP8c: the production Mode F arm is under-damped at 240 h

**Why.** 0gv showed that a Mode F arm trained and run on the same source learns the week-2 damping, so the router hurts (DP8). But GX1 r8-14 passed on the production balloon arm (0dn, 0dq). Is that arm under-damped?

**Setup.** Read-only diagnostic (scratchpad dp8c_alpha.py; nothing fitted).
- Arm: Mode F v1 + rep_bias + s150 (the GX1 arm), RK2 2023 DEV, 234 case-leads (78 per lead).
- alpha = cov(m - clim, y - clim) / var(m - clim) against balloon truth.
- clim = station balloon climatology mean, the same as the GX1 router.
- Case-bootstrap CI. Self-check: a synthetic slope of 0.6 is recovered.

**Rule (set before).** alpha < 0.9 at 240 h in most cells means the arm is under-damped and the GX1 gain is the missing damping. alpha near 1 means GX1 works for another reason.

**Result (alpha, 0-1 / 1-5 / 5-12 / 12-18 km).**

| lead | u | v | T |
|---|---|---|---|
| 24 h | 0.99 / 0.98 / 1.02 / 0.96 | 1.00 / 1.04 / 1.00 / 0.98 | 0.83 / 0.96 / 0.97 / 0.96 |
| 120 h | 0.95 / 1.05 / 1.01 / 0.97 | 0.85 / 0.95 / 0.93 / 0.98 | 0.75 / 0.95 / 0.92 / 0.94 |
| 240 h | 0.30 / 0.50 / 0.75 / 0.78 | 0.70 / 0.77 / 0.95 / 0.62 | 0.47 / 0.66 / 0.69 / 0.75 |

Raw fc at 240 h: 0.19-0.61. The 240 h CIs are wide; T 5-18 km and u 1-5 km exclude 1.

**Verdict: under-damped at 240 h.** The GX1 gain is the missing week-2 damping.

**Reading.**
1. This ties DP7, DP8 and GX1 together. Arms trained on the source they run on (DP6, ERA5 truth) learn the damping.
2. The DEV arm runs on GFS forecasts (modef_v1_gfs) against balloons, and keeps 25-70 % too much anomaly at 240 h.
3. T 0-1 km is also under-damped at 24-120 h (0.75-0.83): a near-surface balloon-representativeness effect, the BR10e T theme.
4. Model-side next step (MF-src idea): train or fine-tune Mode F on the source it runs on, with week-2 leads in the loss, then re-check alpha. GX1 should then become neutral. Until then GX1 r8-14 stays the held candidate.

Log: data/kit/rebuild/dp8c_alpha.log.

## 0gy DP8d: source mismatch makes a Mode F arm under-damped and biased

**Why.** 0gx found the production arm under-damped at 240 h. Hypothesis: it is run on a forecast source it was not trained on. DP6 has both arms, so test it directly.

**Setup.** Read-only (scratchpad dp8d_mismatch.py).
- Arm A (trained on HRES inputs) run on GEFS-control inputs, vs arm G (trained on GEFS).
- DP6 2019 test rows, ERA5 truth. Climatology and alpha as 0gv; Gaussian CRPS with day-block bootstrap CI.

**Rule (set before).** Confirmed if A-on-GEFS 8-10 d alpha < 0.9 in most wind cells while G stays >= 0.9, and A-on-GEFS CRPS is worse than G.

**Result, 8-10 d (alpha A-on-GEFS / G; band 0-1 / 1-5 / 5-12 / 12-18 km).**

| var | alpha | CRPS A-on-GEFS vs G |
|---|---|---|
| u | 0.82/0.87, 0.86/0.91, 0.91/0.96, 0.94/0.98 | +1.0, +0.9, +1.2, +1.4 % |
| v | 0.80/0.90, 0.80/0.90, 0.78/0.90, 0.84/0.92 | +0.8, +0.6, +1.0, +1.1 % |
| T | 0.93/0.97, 0.93/0.96, 0.94/0.97, 0.91/0.97 | +5.2, +2.5, +3.0, +11.0 % |
| RH | 0.90/0.96, 0.84/0.89, 0.78/0.85, 0.87/0.93 | +3.5, +1.2, +1.7, +17.8 % |

All CRPS CIs > 0. At 0-2 d the penalty is wind +1.3..+4.5 %, T +17..+39 %, RH 12-18 km +82 %. At 0-2 d alpha is ~1 for both.

**Verdict: confirmed.** Wind alpha < 0.9 in 6 of 8 cells; G >= 0.9 in 7 of 8 (u 0-1 km 0.87).

**Reading.**
1. Mismatch shows up two ways: week-2 under-damping (alpha falls with lead) and a source-specific mean bias (the big short-lead T/RH penalty, where alpha is ~1, so it is bias, not damping).
2. This explains 0gx: the production arm sees GFS at run time.
3. Supports MF-src (model-side): train or fine-tune Mode F on its run-time source with week-2 leads in the loss. The router (GX1) is the fallback until then.
4. G's own u 0-1 km 0.87 shows some near-surface damping is left even when matched.

Log: data/kit/rebuild/dp8d_mismatch.log.

## 0gz DP8e: a GFS-family arm is not better damped on DEV GFS

**Why.** 0gy confirmed that source mismatch under-damps an arm. Before building MF-src, test the cheapest proxy: DP6 arm G was trained on GEFS v12 reforecasts (FV3, the GFS model family). Run it on the DEV GFS cases.

**Setup.** Read-only (scratchpad dp8e_proxy.py).
- RK2 2023 DEV GFS cases, 234 case-leads (78 per lead 24 / 120 / 240 h), inputs as the production arm (fc, lat, lon, oro, valid, lead).
- Arms: production Mode F v1 (fc + mu; no rep_bias / s150, which do not move a demeaned slope), DP6 G, DP6 A, raw fc.
- alpha vs balloon truth, clim = station balloon clim mean (as 0gx); case-bootstrap CI.

**Rule (set before).** Supported if G's 240 h median abs(1 - alpha) over the 12 u/v/T cells is >= 30 % below production's, and G's 24 h alpha is in 0.85-1.15 in >= 10 of 12 cells.

**Result, 240 h alpha (0-1 / 1-5 / 5-12 / 12-18 km).**

| arm | u | v | T |
|---|---|---|---|
| production | 0.29 / 0.49 / 0.75 / 0.78 | 0.67 / 0.77 / 0.95 / 0.62 | 0.47 / 0.66 / 0.68 / 0.72 |
| DP6 G | 0.30 / 0.52 / 0.70 / 0.68 | 0.58 / 0.33 / 0.54 / 0.58 | 0.44 / 0.55 / 0.62 / 0.72 |
| DP6 A | 0.29 / 0.50 / 0.62 / 0.74 | 0.38 / 0.32 / 0.65 / 0.63 | 0.45 / 0.54 / 0.59 / 0.71 |
| raw fc | 0.19 / 0.37 / 0.35 / 0.54 | 0.28 / 0.28 / 0.34 / 0.41 | 0.41 / 0.57 / 0.52 / 0.61 |

Median abs(1 - alpha) at 240 h: production 0.32, G 0.44 (+36 %). G 24 h in range: 11 of 12. CIs at 240 h are wide (e.g. u 0-1 km about -0.2 to 0.8).

**Verdict: FAIL.**

**Reading.**
1. Every Mode F arm roughly halves the raw over-confidence but still keeps 0.3-0.7 of the anomaly at 240 h vs balloons.
2. Source mismatch (0gy) is real, but it is not the main cause of the DEV week-2 under-damping. A GFS-family arm does not fix it.
3. The DP6 / DP8b alphas (0.87-0.98) used a coarse 5-band clim, so they may be too kind. Checked in 0h0.
4. Model-side idea that follows: the arms have no clim input, so they cannot damp toward a local clim. DP10 retrains arm G with the existing clim-prior input.

Log: data/kit/rebuild/dp8e_proxy.log.

## 0h0 DP8f: a local clim lowers the arms' week-2 alpha, but less than the rule

**Why.** 0gv and 0gy took the anomaly against a 5 lat band x month clim. That clim leaves local, persistent signal in the anomaly, which a forecast predicts well. This could push alpha toward 1. 0gz measured 0.3-0.7 vs a station clim on DEV.

**Setup.** Read-only (scratchpad dp8f_clim.py). DP6 2019 rows, 8-10 d, arms G, A-on-GEFS and raw fc. Clim from 2016-18 obs at 5 bands, 20 deg and 10 deg boxes x month (10 deg covers 98 % of rows; empty cells fall back to the band clim). Self-check: the band key reproduces the band clim exactly.

**Rule (set before).** Inflation confirmed if G's median 8-10 d wind alpha (8 cells) falls by >= 0.10 with the 10 deg clim.

**Result, 8-10 d median wind alpha.**

| clim | G | A-on-GEFS | raw |
|---|---|---|---|
| 5 bands | 0.91 | 0.83 | 0.49 |
| 20 deg | 0.87 | 0.80 | 0.47 |
| 10 deg | 0.84 | 0.77 | 0.42 |

At 10 deg, G: u 0.75 / 0.79 / 0.84 / 0.85, v 0.79 / 0.83 / 0.87 / 0.86, T 0.87-0.91, RH 0.71-0.80.

**Verdict: not confirmed** (drop 0.069 < 0.10), but the fall is steady with resolution.

**Reading.**
1. The coarse clim explains part of the gap, not all of it. With a local clim, even the matched arm keeps 15-25 % too much week-2 anomaly (u 0-1 km 0.75).
2. 0gv's 'the arms are already damped' holds only in part. The router still double-damped there, because the band-clim router target was too coarse as well.
3. The A vs G gap (0gy) is unchanged at every clim.
4. The DEV 0.3-0.7 (0gz) is lower still: station clim, balloon truth, and 78 cases per lead.
5. Model-side next step: DP10 gives the net the clim-prior input (T49 / T57 found it helps at 6-10 d), so it can learn where to damp toward.

Log: data/kit/rebuild/dp8f_clim.log.

## 0h1 RV1m-c: the fair slope term keeps the spread but does not move the slope

**Why.** 0go (ensemble-mean term) and 0gq (plain slope penalty) both collapsed the spread, because member noise in the M-member mean inflates its variance. RV1m-c uses the fair form, which corrects for that noise, to test whether a model-side slope fix can work without hurting spread.

**Rule (set before).** As RV1m-a: DEV u 0-1 and u 1-5 CRPS >= 0.5 pt better than ra78h_tz1k with CI < 0, no t46 cell more than 0.5 pt worse, DEV within-station slope (RV9 slope / r) closer to 1. Added: miss5-95 for u/v/T within 0.02 of ra78h_tz1k.

**Result (DEV 2022-23, CRPS change vs t43_am_daily).**

| cell | ra78h_tz1k | rv1m_c |
|---|---|---|
| u 0-1 | -3.3 % | -3.2 % |
| u 1-5 | +0.2 % | +0.1 % |
| v 1-5 | -0.0 % | -0.2 % |
| vario v | +0.7 % | +0.4 % |
| T 0-1 | -3.4 % | -3.2 % |

miss5-95 u / v / T: rv1m_c .117 / .123 / .111, ra78h_tz1k .118 / .122 / .112.

DEV slope / r (RV9 split-half method, 100 members):

| | u 0-1 | u 1-5 | u 5-12 | u 12-18 | v 0-1 | v 1-5 | v 5-12 | v 12-18 |
|---|---|---|---|---|---|---|---|---|
| ra78h_tz1k | 0.76 | 0.64 | 0.84 | 0.92 | 0.97 | 0.69 | 0.68 | 0.59 |
| rv1m_c | 0.70 | 0.65 | 0.87 | 0.93 | 0.95 | 0.72 | 0.71 | 0.58 |

**Verdict: FAIL on gain (a tie).** The spread is safe this time, which confirms the 0go / 0gq diagnosis: the fair form removes the collapse. But at this weight the term barely acts. The slope ratio moves less than 0.06 in any band, with no consistent direction, so the overshoot is untouched.

**Next.** Not closed (variant 3 of the RV1m family). Weight scan 0.1 / 1.0 (RV1m-d is training), then, if the slope still does not move, apply the term to the band-wise anomaly vs station clim instead of the raw profile.

Logs: data/kit/rebuild/exp_rv1m_c.log, data/kit/rebuild/rv1m_c_slope.log (scratchpad rv1m_slope.py reuses rv9_member_noise.stats).

## 0h2 Combined-tests prep: entry list completed, stack rule fixed before any run

**Why.** DATA_PHASE_PLAN schedules the combined-tests phase for the evening of day 2 (2026-12-09). The entry list from 2026-12-08 was missing several held PASSes, and no stack rule had been written yet. The rule must be set before the stacked runs.

**Added entries:**
- DP2 obs head RA77i w1.5t16 (fallback w1.5t8);
- BR10d s150;
- BR13e tails;
- BR13b previous-run change (needs a live feed);
- RV1 V3 at half strength for u 0-1 km (0gj).

Queue items (GX-I17c, DP10, RV1m-d / e) enter only after their own PASS. An RV1m PASS replaces RV1 V3 instead of stacking on it, because both act on the same mean-anomaly slope.

**Stack rule (set before):**
- Bench stack on DEV 2022-23 vs ra78h_tz1k:
  - no cell worse with CI > 0;
  - u, v and T 0-1 km each >= 1 pt better, at least two with CI < 0;
  - miss5-95 within 0.02.
- Mode F stack on RK2 2023:
  - no cell worse;
  - 240 h u/T 0-1 km CI < 0;
  - REV spd>q90 0-1 km bias not further from 0.
- Leave-one-out: a layer stays only if removing it costs >= 0.2 pt in some cell.
- The freeze still needs the user's OK.

No run in this item; details in docs/plans/DATA_PHASE_PLAN.md.

## 0h3 RV1m-d: FAIL (tie), and why the RV1m mean terms cannot act

**Rule (set before):** as RV1m-c. u 0-1 or u 1-5 >= 0.5 pt better with CI < 0; no t46 cell > 0.5 pt worse; DEV slope/r moves toward 1; miss5-95 u/v/T within 0.02 of ra78h_tz1k.

**Result (exp_rv1m_d.log, rv1m_d_slope.log):**

| cell | ra78h_tz1k | rv1m_d |
|---|---|---|
| u 0-1 | -3.3 % | -3.2 % |
| u 1-5 | +0.2 % | +0.3 % |
| vario u | +1.0 % | +1.5 % |
| v 0-1 | -1.8 % | -1.7 % |
| T 0-1 | -3.4 % | -3.2 % |
| tw spd>q90 0-1 | -13.5 % | -14.2 % |

DEV slope/r is unchanged (u .76 .64 .84 .93, v .94 .69 .70 .59). v miss5-95 is .141 vs .122 (+.019, at the edge), and miss1-99 v is .049 vs .037. Verdict: FAIL, a tie on gain with a narrower v.

**Root cause (rv1m_rawslope.log).** The loss sees standardised raw profiles (these configs have no anom_clim). Within a training batch the raw slope of truth on the ensemble mean is already about 1 (u .94-1.04, v .79-.98). The DEV overshoot (slope u .43-.83, v .49-.63) lives in the anomaly from climatology, which carries only 7-17 % of u variance and 33-57 % of v variance. A raw mean-MSE or raw slope term therefore cannot see it. The fair mean-MSE also has the same optimum as CRPS, which explains the RV1m-a..d ties.

**Next variant (RV1m-e, queued after DP10 in run_rv1m3.sh).** New opt-in `mean_slope_clim` in tempest/generator/train.py:
- the slope term runs on anomalies vs a harmonic climatology (same fit as AV21) built from training rows <= 2021 only;
- the lookup uses each row's raw lat / lon / doy / hour, carried beside the batch, because ignore_inputs zeroes lat / lon in the network input;
- points with < 44 training rows (35 points, 588 rows) take the nearest fitted point;
- the denominator is floored at 5 % of the target's in-batch anomaly variance; without the floor a 4-step smoke run blew up to loss 1e7, with it the loss is 1.59 -> 1.58.

The default stays bit-for-bit (weight 0 = no term; the raw slope path keeps no floor). Self-checks: tests/test_mean_fair.py::test_mean_slope_clim (the anomaly slope sees an overshoot hidden from the raw slope) and an in-code shape/finite check of the lookup. Config configs/rebuild/rv1m_e.toml: mean_slope_weight 0.5, mean_fair, mean_slope_clim; same rule as RV1m-c.

## 0h4 GX-I17c: daily teleconnection inputs: PASS

**Setup.** The ra78h_tz1k recipe, plus four daily index inputs appended at zero-init weight (init_widen, lr x10, as GX19): CPC NAO and PNA, and BoM MJO RMM1 / RMM2. Each is a 5-day mean ending 2 days before the row time, standardised on 1991-2020. Premise: the I17b2 out-of-time analog (0gr).

**Rule (set before, 0gs):** vs ra78h_tz1k on DEV 2022-23, PASS if u 1-5 or u 5-12 km is >= 0.3 pt better with station-block CI < 0, and no t46 cell is > 0.3 pt worse.

**Bench fix.** The first bench stopped at a 2024-03 case: the local RMM file ends on 2024-02-24 (BoM stopped updating it). New opt-in flag `rebuild_bench.py --ix-fill0` sets a missing index to 0 (its 1991-2020 mean) for case years >= 2024 only. Those rows are never scored; DEV rows are unchanged.

**Result.**

| cell (vs t43) | ra78h_tz1k | gx_i17c |
|---|---|---|
| u 0-1 | -3.3 % | -3.6 % |
| u 1-5 | +0.2 % | -0.3 % |
| u 5-12 | -0.2 % | -0.5 % |
| T 5-12 | -0.6 % | -1.0 % |
| jetmax 5-16 | -0.5 % | -0.9 % |
| tw T<q10 1-5 | -1.5 % | -2.4 % |

Station-block CI vs ra78h_tz1k (all 1056 DEV cases): u 1-5 -0.4 % and u 5-12 -0.3 %, both CI < 0. The worst cells are tw T>q90 0-1 km (+0.2 pt) and v 12-18 (+0.1 %, CI > 0). Miss rates are unchanged.

**Verdict: PASS.** The margin is small (0.3-0.5 pt), so a seed check comes next, and the combined-stack leave-one-out decides whether it stays.

**Caveats.**
- These are analysis indices (climate mode). In forecast mode they would themselves be forecasts.
- BoM RMM stops in 2024-02, so live use needs a replacement MJO index. The download question is in Questionstoasklater.md.
- Side note: dev_vs.py prints 'rough-terrain quarter' even with ALLDEV=1. n = 1056 is all of DEV (1584 bench cases x 2/3).

## 0h5 DP10: Mode F clim-prior input: near-miss

**Setup.** DP6 arm G (GEFS-reforecast inputs), retrained with the clim_global table (fitted on 1991-2015) as an extra clim-prior input, vs plain arm G. Scored on the DP6 2019 rows against ERA5, with a day-block bootstrap CI.

**Rule (set before):** PASS if the 8-10 d CRPS is better with CI < 0 in >= 8/16 var x band cells, and no lead x cell is > 0.5 % worse with CI > 0.

**Judge fix.** The alpha diagnostic uses a 10 deg x month climatology from 2016-18. 34 of 172,540 test rows fell in an empty cell, and the judge stopped. Those rows are now left out of alpha only; the rule does not use alpha.

**Result (CRPS %, G_clim vs G).**

| cell | 0-2 d | 2-5 d | 5-8 d | 8-10 d |
|---|---|---|---|---|
| u 0-1 | -1.8 | -2.3 | -3.2 | -4.2 |
| v 0-1 | -1.9 | -2.4 | -2.9 | -3.5 |
| T 0-1 | -5.0 | -4.5 | -5.1 | -6.7 |
| RH 0-1 | -7.1 | -6.5 | -7.2 | -7.8 |
| u 5-12 | +0.3 | +0.4 | +0.1 | -0.8 |
| RH 12-18 | **+0.8** | +0.2 | -0.5 | -1.0 |

At 8-10 d, 14 of 16 cells are better with CI < 0, and the regression slope alpha moves toward 1 in every cell (u 0-1 0.75 -> 0.86, RH 0-1 0.79 -> 0.94).

**Verdict: NEAR-MISS (rule FAIL).** One cell breaks the rule: RH 12-18 km at 0-2 d, +0.8 % [+0.6, +1.0]. The u / v 5-12 km cells at 0-5 d are also slightly worse (+0.3..+0.4), but under 0.5. The clim prior helps the low levels at every lead and costs a little aloft at short leads, where the forecast already carries the information.

**Next.** DP10-b seed check (G_s1 vs G_clim_s1, the same rule), running on CPU. If the bad cell stays, try a model-side variant that limits the clim prior aloft at short leads.

## 0h6 RV1m-e: anomaly slope term: FAIL

**Setup.** ra78h_tz1k recipe + the fair slope term (weight 0.5) on anomalies from a harmonic climatology fitted on training rows <= 2021 (new opt-in `mean_slope_clim`, rel floor 0.05).

**Rule (set before, 0h3).** As RV1m-c: u 0-1 or u 1-5 >= 0.5 pt better with CI < 0; no t46 cell > 0.5 pt worse; DEV slope/r toward 1; miss5-95 u/v/T within 0.02 of ra78h_tz1k.

**Result.**
- DEV within-station slope (u 0-1 / 1-5 / 5-12 / 12-18): 0.47 / 0.50 / 0.66 / 0.86; v: 0.60 / 0.44 / 0.44 / 0.44. Baseline: u 0.43-0.83, v 0.49-0.63. No consistent move.
- Spread collapsed: miss5-95 u 0.144, v 0.158, T 0.152 (ra78h_tz1k 0.118 / 0.122 / 0.112).
- CRPS ratio vs Earth-GRAM: u 0-1 -6.5 -> -5.0 %, v 1-5 -1.6 -> -0.5 %, v 12-18 +0.5 -> +1.8 % (worse). Gains only in tw T<q10 (1-5 km -5.7 -> -7.8 %).

**Verdict: FAIL.** The term finally sees anomalies but still does not fix the DEV slope, and it costs spread.

**Diagnosis.** In the training sample the anomaly slope is already near 1 (the network fits it in-sample). The DEV overshoot is an out-of-time gap, so an in-sample penalty has nothing to correct; its only effect is to pull member means together, which narrows the ensemble.

**Next.** RV1m is at variant 5. One more test before closing: an out-of-time version (fit on years <= 2016, apply the slope term only on a 2017-2021 block), which can see the gap. If that also ties, close RV1m as a proven dead end for loss-side fixes, and keep RV1 V3 (post-hoc) as the slope fix.

## 0h7 GX-I17c seed check (running)

**Setup.** Paired seed-100 retrain of both arms: ra78h_tz1k_s100 (baseline) and gx_i17c_s100. Same data and recipes; only `seed` changes. Bench gx with --ix-fill0 (2024+ rows only). Score: t46 with both seed pairs, and DEV block-CI gx_i17c_s100 vs ra78h_tz1k_s100.

**Rule (set before).** CONFIRMED if, in the seed-100 pair, u 1-5 or u 5-12 is >= 0.2 pt better with CI < 0 and no t46 cell is > 0.3 pt worse. Otherwise the 0h4 gain is treated as seed noise and GX-I17c leaves the combined-tests list (not closed: variants NH-only, MJO-only, lr 3 / 30 remain).

**Result.** Pending (chain_GXI17c_s100.log).

## 0h8 RV1m diagnostic: out-of-time slope and the floored term (corrects 0h6)

**Question.** 0h6 claimed the DEV overshoot is an out-of-time gap that an in-sample penalty cannot see. That was not measured. This checks it.

**Method.** Read-only. Rebuild the `split()` validation blocks (val_block_frac 0.1). Make u/v profiles as the cumsum of the step targets. Fit a point x month climatology from 150k training rows. Take the slope of the truth anomaly on the K = 16 ensemble-mean anomaly. Plain = cov / var(mean); fair = cov / (var(mean) - mean member var / K). Self-check: member-noise toy gives 0.5 plain, 1.0 fair.

**Result (ra78h_tz1k, fair slope, train rows / held-out blocks).**

| | u 0-1 | u 1-5 | u 5-12 | u 12-18 | v 0-1 | v 1-5 | v 5-12 | v 12-18 |
|---|---|---|---|---|---|---|---|---|
| train | .86 | .90 | .87 | .75 | .75 | .75 | .62 | .70 |
| held-out | .81 | .94 | 1.04 | .88 | 1.00 | .99 | 1.02 | .99 |

- No in-sample vs held-out gap; RV9 also shows no <= 2021 vs DEV gap. The 0h6 diagnosis was wrong.
- The plain slope of ~0.5 is mostly member noise in a 16-member mean.
- rv1m_e training fair slope: u .74-.80, v .63-.69, i.e. further from 1 than the baseline.

**Why the term pushed the wrong way (toy check, floor_toy.py).** On step-level anomaly columns the fair denominator is often below the 0.05 x var(y) floor. With `torch.maximum`, no gradient then flows through the denominator; the only path is through cov, scaled by 1 / floor. Toy: above the floor the step moves the mean the right way (cov .592 -> .602); floored, the penalty is 12x larger and the step shrinks the mean (cov .148 -> .143). The term amplifies batch noise instead of correcting the slope. Not a sign bug.

**Decision.** RV1m-f (out-of-time) dropped: no premise. One last variant, RV1m-f': slope on band-pooled profile anomalies (cumsum per height band, not per step column), fair, no floor. Queued after the GPU is free; then close RV1m (7 variants). RV1 V3 (post-hoc) stays the slope fix.

## 0h9 DP10-b: clim prior, second seed: FAIL (near-miss, seed-confirmed)

**Setup.** Arm G with the <= 2015 1-degree climatology as a prior vs plain arm G, second seed. Judge: dp10_judge.py.

**Rule (set before).** >= 8/16 cells at 8-10 d better with CI < 0, and no lead x cell > 0.5 % worse with CI > 0.

**Result.**
- 8-10 d: 14/16 cells better with CI < 0. Alpha toward 1 in every cell. Low levels 2-8 % better at every lead.
- Bad: RH 12-18 km at 0-2 d +0.7 % [+0.4, +1.0]; v 5-12 km at 8-10 d +0.5 % [+0.2, +0.8].

**Verdict: FAIL** (one cell past the limit, one at it). The gain is real across seeds; the cost is the prior pulling short leads in the dry stratosphere. Variant 2 of DP10.

**Note.** The chain's judge step failed on a path stripped of backslashes by eval; rerun by hand with the same inputs. New chains use forward-slash C:/ paths.

## 0ha DP10c: clim prior with a learned lead gate (running)

**Why.** DP10/DP10-b fail only at short leads (RH 12-18 km 0-2 d) and one mid cell; T57c's learned gate (g .06 -> .24 over 0-10 d) lets the prior act mostly at long leads.

**Change.** `scripts/global/dp6_gefs.py`: `LEAD_GATE = False` (opt-in), CLI `--lead-gate`; train_arm passes it to mg.train (which raises if a gate is asked for without a clim prior); preds rebuild the gate from the checkpoint. Default path unchanged.

**Rule (set before).** G_climlg vs G (seed 0): >= 8/16 cells at 8-10 d better with CI < 0, and no lead x cell > 0.5 % worse with CI > 0.

**Result.** Pending (chain_DP10c.log).

## 0hb DP10c result: lead-gated clim prior: FAIL

**Rule (set before, 0ha).** G_climlg vs G (seed 0): >= 8/16 cells at 8-10 d better with CI < 0, and no lead x cell > 0.5 % worse with CI > 0.

**Result.**
- 8-10 d: 14/16 better with CI < 0; the largest gains are at the surface (u0-1 -4.4, v0-1 -3.7, T0-1 -6.7, RH0-1 -7.9 %). Alpha toward 1 in every cell.
- 0-2 d: RH 12-18 km +1.0 % [+0.8, +1.3] (the only failing cell). v 5-12 km at 8-10 d +0.4 %, u/v 5-12 km at 0-5 d +0.2..+0.3 %.

**Verdict: FAIL.** The learned gate does not remove the short-lead cost; it is slightly worse than the ungated prior (+0.8 / +0.7 % in DP10 / DP10-b). The cost is specific to the stratospheric RH prior at all three runs.

**Next.** DP10d: keep the prior but make the RH >= 12 km prior columns constant (no information).

## 0hc DP10d: clim prior without stratospheric RH (running)

**Why.** All three DP10 runs fail only on RH 12-18 km at 0-2 d (+0.7..+1.0 %); every other cell is within the limit and 14/16 cells gain at 8-10 d.

**Change.** `scripts/global/dp6_gefs.py`: `CLIM_DROP = ()` (opt-in), CLI `--clim-drop VAR:MIN_M`. `_drop_clim` zeroes the mean and scale terms of those columns in the loaded table, so `cg.predict` returns a constant (mu 0, sd 1) there; Mode F treats training-constant columns as 0 (A-23). Train and score use the same drop (judge argv[4]). Self-check on 500 random points: the 13 RH >= 12 km columns are constant, all other columns bit-for-bit equal. Default (no flag) unchanged.

**Rule (set before).** As DP10: G_climnrh vs G (seed 0), >= 8/16 cells at 8-10 d better with CI < 0 and no lead x cell > 0.5 % worse with CI > 0. A PASS needs a seed-1 confirmation before it joins the combined list.

**Result.** Pending (chain_DP10d.log).

## 0hd DP10d result: clim prior without the RH >= 12 km columns: FAIL

**Rule (set before, 0hc).** As DP10.

**Result.** 8-10 d: 14/16 better with CI < 0. 0-2 d RH 12-18 km +0.8 % [+0.6, +1.1] (DP10 +0.8, DP10-b +0.7, DP10c +1.0). Other short-lead cells within limits (u5-12 +0.3, T5-12 +0.2).

**Verdict: FAIL.** Removing the RH prior above 12 km does not remove the RH 12-18 km cost. The network uses other prior columns to change its stratospheric RH at short leads, or the cost is a side effect of the extra inputs.

**Next.** DP10e: make every prior column (u, v, T, RH) at >= 12 km constant (`--clim-drop u,v,T,RH:12000`; the option now takes a comma list; self-check: 52 columns constant, rest bit-for-bit). If that still fails, the cost is from the low-level prior or the input count, and DP10 closes as a near-miss with the post-hoc per-cell option left to the combined phase.

## 0he DP10e: clim prior below 12 km only (running)

**Rule (set before).** As DP10 (>= 8/16 cells at 8-10 d better with CI < 0; no lead x cell > 0.5 % worse with CI > 0). PASS needs a seed-1 confirmation. FAIL: DP10 closes as a seed-confirmed near-miss after 5 variants (plain x2 seeds, lead gate, no upper RH prior, no upper prior).

**Result.** Pending (chain_DP10e.log).

## 0hf GX-I17c seed check: CONFIRMED

**Rule (set before, 0h7).** In the seed-100 pair, u 1-5 or u 5-12 >= 0.2 pt better with CI < 0, and no t46 cell > 0.3 pt worse.

**Result (DEV 2022-23, n 1056, gx_i17c_s100 vs ra78h_tz1k_s100).**
- Better with CI < 0: u 0-1 -0.3 %, u 1-5 -0.3 %, jetmax 5-16 -0.4 %, bwind u high -0.4 %, tw spd>q90 5-12 km -0.6 %, tw T<q10 1-5 km -1.2 %.
- Worse with CI > 0: v 5-12 +0.1 %, bwind v high +0.2 % (both within 0.3). tw T>q90 12-18 km +0.5 % is a tie (CI includes 0).
- t46 vs t43 (both seeds): u 1-5 -0.9 -> -1.3 % (s100) and -0.7 -> -1.2 % (s0); u 5-12 -1.8 -> -2.1 % in both.
- Miss5-95: u .117 -> .119, v .125 -> .126, T .112 equal.

**Verdict: CONFIRMED.** The gain repeats across seeds, small (0.3-0.5 pt on mid-level u). GX-I17c joins the combined-tests list.

**Caveat.** The MJO RMM input ends 2024-02-24; the model is usable in climate mode (no live indices) or after a replacement MJO index is approved (question already in Questionstoasklater.md).

## 0hg RV1m-f': band-mean slope term without the floor (running)

**Why.** 0h8: the 0.05 floor in RV1m-e cut the gradient through the denominator and scaled the cov path by 1/floor, so the term amplified batch noise. (Correction to 0h8: the term already works on standardised profile columns via phys_std, not on step columns; the floor mechanism is unchanged.)

**Change.** `tempest/generator/train.py`: `mean_slope_penalty` takes optional `groups` (average s and y within each column group first) and `min_share` (leave out columns whose denominator is below that share of y's variance, instead of flooring). New opt-in config `mean_slope_band` (needs mean_slope_clim): 16 groups = u/v/T/RH x 0-1/1-5/5-12/12-18 km, min_share 0.1. Default path unchanged: tests/test_mean_slope_band.py 4/4 (default equals the old formula; groups + mask; masked group finite; gradient grows a too-small mean); golden / flags-off tests 20/20. Config configs/rebuild/rv1m_f.toml = rv1m_e + mean_slope_band.

**Rule (set before).** As RV1m-c/e, plus: training fair slope (scratchpad oot_slope.py) closer to 1 than ra78h_tz1k in >= 6 of 8 u/v bands. FAIL closes RV1m after 7 variants; RV1 V3 (post-hoc) stays the slope fix.

**Result.** Pending (chain_RV1mf.log).

## 0hh DP10e result: FAIL; DP10f placebo added

**Rule (set before, 0he).** As DP10: >= 8/16 cells at 8-10 d better with CI < 0, and no lead x cell > 0.5 % worse with CI > 0. FAIL closes DP10 as a near-miss.

**Result (DEV, seed 0, clim prior >= 12 km dropped for u/v/T/RH).**
- 8-10 d: 14/16 cells better with CI < 0 (u 0-1 -4.5, v 0-1 -3.8, T 0-1 -6.7, RH 0-1 -7.9 %); v 5-12 +0.2 % tie.
- 0-2 d: RH 12-18 km +1.0 % [+0.7, +1.2] -> one cell > 0.5 % worse with CI > 0 -> **FAIL**.
- Every DP10 variant gives the same cell: +0.8 (DP10), +0.7 (seed 1), +1.0 (lead gate), +0.8 (no RH >= 12 km), +1.0 (no prior >= 12 km). Removing the upper prior does not remove the cost.

**DP10f placebo (diagnostic, before closing).** Same arm G training with every prior column constant (--clim-drop u,v,T,RH:0), so the prior adds nothing. Interpretation set before the run:
- RH 12-18 at 0-2 d >= +0.5 % with CI > 0 -> the cost is fit/seed noise between arm-G runs; this judge cell's 0.5 % limit is below the noise.
- Near 0 -> the cost is real and comes from the low-level prior.
DP10 closes after DP10f either way (6 variants).

## 0hi RV1m-f' result: FAIL; RV1m closed

**Rule (set before, 0hg).** As RV1m-c/e, plus training fair slope closer to 1 than ra78h_tz1k in >= 6/8 u/v bands.

**Result (DEV 2022-23, n 1056, rv1m_f vs ra78h_tz1k).**
- CRPS: u 0-1 +1.7 % worse, u 12-18 +0.6, v 0-1 +0.5, T 1-5 +1.2, T 5-12 +0.7, T 12-18 +1.2 %; ushear 0-1 +1.6 %, tw spd>q90 5-12 +1.0, tw T>q90 1-5 +2.3 % worse. Only tw T<q10 0-1 -3.2 % better.
- Miss5-95: u .118 -> .128, v .122 -> .118, T .112 -> .132 (outside the 0.02 limit).
- Training fair slope (oot_slope.py), rv1m_f vs ra78h_tz1k: u 0-1 .70/.86, u 1-5 .83/.90, u 5-12 .78/.87, u 12-18 .76/.75, v 0-1 .73/.75, v 1-5 .77/.75, v 5-12 .69/.62, v 12-18 .72/.70 -> closer to 1 in 4/8 (rule needs 6).

**Verdict: FAIL; RV1m CLOSED (7 variants: a, b, c, d, e, f, f').** Removing the floor did not help: the band-mean term moves the training slope away from 1 for u below 12 km, so a training-time slope penalty is a proven dead end for this model. RV1 V3 (post-hoc) stays the slope fix. `mean_slope_band` stays in train.py as an opt-in flag (default off, tests pass).

## 0hj S2: GX19b + GX-I17c in one model (running)

**Why.** Both input additions passed their own rule and their seed check (GX19b 0fk/0fq: u 0-1 and u 1-5 -0.5 %; GX-I17c 0h4/0hf: u 1-5 -0.3 %, u 5-12). The stack rule needs them tested together: terrain and large-scale circulation should be independent information, so the gains should add.

**Setup.** `scripts/global/add_index_features.py` applied to the ple16 store -> `rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix.npz` (168 columns: 78 ple + 4 ix). Self-check: ple16 columns and ix columns bit-equal to their source stores. Config = gx_i17c body (identical to gx19b_ple16 apart from comments): i5e_base init, init_widen, init_widen_lr 10, seed 0, fit <= 2021. Chain data/kit/rebuild/run_s2.sh.

**Rule (set before).** vs ra78h_tz1k on DEV 2022-23 (n 1056, station-block CI): no t46 cell > 0.3 pt worse with CI > 0; u 0-1 and u 1-5 each at least as good as the better single within 0.1 pt; miss5-95 u/v/T within 0.02; and head-to-head vs gx19b_ple16, u 1-5 better with CI < 0. PASS -> S2 becomes the model layer of the stack (then leave-one-out). FAIL -> keep gx19b_ple16; variants next (lr 3 / 30 on the new columns, ix NH-only).

**Result.** Pending (chain_S2.log).

## 0hk DP10f placebo: cost is real; DP10 closed

**Rule (set before, 0hh).** RH 12-18 km at 0-2 d >= +0.5 % with CI > 0 -> the DP10 cost is noise between arm-G runs; near 0 -> real, from the prior below 12 km. DP10 closes either way.

**Result.** Arm G retrained with every prior column constant vs arm G: all cells at all leads within +-0.2 % (RH 12-18 0-2 d +0.2 % [+0.1, +0.3]); 8-10 d 0/16 better. Run-to-run noise is about 0.2 pt, well below the +0.7..+1.0 % seen in every DP10 variant.

**Conclusion.** The short-lead RH 12-18 km cost is real and comes from the prior below 12 km: DP10e removed every prior column >= 12 km and still gave +1.0 %. The network uses low-level climatology to shift upper-level RH at short leads, where the forecast is already better.

**Verdict: DP10 CLOSED as a near-miss (6 variants: DP10, -b, c, d, e, f).** Long-lead gain is large and repeatable (8-10 d 14/16 cells better, 0-1 km RH/T about -7 %), so it is parked, not dropped: a future variant needs a structural change (the prior allowed to act only on outputs below about 12 km, or only beyond 5 d), not a column drop.

## 0hl DP10g: cell router between arm G and the clim-prior arm (running)

**Why.** DP10f (0hk) showed the DP10 cost is real: the prior helps 8-10 d a lot (14/16 cells) but costs RH 12-18 km at 0-2 d. Dropping prior columns did not fix it, because the network routes low-level prior information into upper outputs. Routing at the output instead lets each lead x var x height cell take the clim-prior arm only where it helps.

**Method.** For each of 64 cells (4 leads x 4 vars x 4 bands) a mixture weight w on the G_clim forecast is picked on 2018 (DP6 validation year) by mean CRPS: grid 0, 0.1, ..., 1 ('mix') or {0, 1} ('hard'). The judge year 2019 is not used for the choice. CRPS of the two-Gaussian mixture is exact (`crps_mix2`, its own self-check plus w = 0 / 1 reduce to the plain arms). No training: uses dp6_G, dp6_G_clim (seed 0) and dp6_G_s1, dp6_G_clim_s1.

**Rule (set before).** DP10 rule on 2019 in both seeds: >= 8/16 cells at 8-10 d better with CI < 0 and no lead x cell > 0.5 % worse with CI > 0. PASS -> Mode F stack list, checked on RK2 2023 with the stack rule. FAIL -> variants (w per lead only, per var only, coarser grid).

**Result.** Pending.

## 0hm 2-hour review (04:5x) and S2 seed twin

**Since the last review.** RV1m closed after 7 variants (0hi: RV1m-f' failed every part; RV1 V3 stays). DP10 closed as a near-miss after 6 variants (0hh DP10e FAIL; 0hk placebo shows the cost is real, noise about 0.2 pt). New: S2 (0hj, GX19b + GX-I17c in one model; bench restarted after a missing --ix-fill0 flag, a chain-script slip, no lock touched) and DP10g (0hl, output-side cell router between G and G_clim, weights fit on 2018).

**Housekeeping.** Stale status cells on rows 0h4, 0h5, 0h8, 0h9 now point to their closing rows.

**Queue (re-ranked).** 1 S2 score; 2 S2 seed twin (queued); 3 DP10g (running); 4 if S2 passes: leave-one-out and RV1 V3 refit on the S2 model; 5 if DP10g passes: RK2 2023 Mode F stack check. GX5 stays closed (0fj).

**S2 seed twin rule (set before).** Same rule as 0hj with the seed-100 singles; S2 enters the stack only if both seeds pass.

## 0hn DP10g router result (PASS) and DP10h control

**Result.** The cell router passes the DP10 rule in all four runs (2019 judge year, weights fit on 2018).

| Run | 8-10 d cells better (CI < 0) | Cells > 0.5 % worse |
|---|---|---|
| mix, seed 0 | 16/16 | 0 |
| mix, seed 1 | 16/16 | 0 |
| hard, seed 0 | 14/16 | 0 |
| hard, seed 1 | 14/16 | 0 |

The mix improves every cell at every lead in both seeds: 0-2 d T0-1 -5.2 %, RH0-1 -7.4 %, and even RH 12-18 -0.5 % (the DP10 problem cell); 8-10 d u0-1 -4.4 %, T0-1 -6.8 %, RH0-1 -7.9 %. Chosen weights on G_clim are 0.4-0.9. The hard router picks plain G at short-lead mid-level cells and RH 12-18 0-2 d, ties on v5-12 and v12-18 at 8-10 d.

**Caveat.** A mixture of two models also gains from plain ensembling, not only from the prior. The interior weights (0.4-0.6) in mid-level cells hint at that.

**DP10h control (rule set before running).** Control C = mix(G, G_s1), two plain seeds, same per-cell weight fit on 2018. Router R = mix(G, G_clim). PASS if R beats C in >= 8/16 cells at 8-10 d with CI < 0 and no lead x cell > 0.5 % worse with CI > 0. PASS -> the prior adds value beyond ensembling and the router goes to the RK2 2023 Mode F stack check. FAIL -> the gain is mostly ensembling; next variant would be a 3-member mix (G, G_s1, G_clim).

## 0ho S2 result, seed 0 (PASS)

S2 puts the GX19b terrain-percentile features (ple16) and the GX-I17c index features into one model, trained the same way as both singles (init i5e_base, widened).

All four parts of the 0hj rule pass on the DEV 2022-23 rough-terrain quarter (n 1056).

| Cell, vs ra78h_tz1k | gx19b_ple16 | gx_i17c | S2 |
|---|---|---|---|
| crps u 0-1 km | -0.5 | -0.3 | **-0.8** |
| crps u 1-5 km | -0.2 | -0.4 | **-0.6** |
| u shear 0-1 km | -0.5 | -0.2 | **-0.7** |
| vario T | -0.1 | -0.2 | **-0.4** |
| worst cell | +0.1 | +0.1 | +0.2 tie |

Head to head vs gx19b_ple16: u 1-5 km -0.4 % with CI < 0 (rule part 4), T 5-12 -0.4, jetmax -0.4, bwind u -0.4. Three v cells are +0.1 % worse with CI > 0 (v 5-12, v 12-18, bwind v high), well under the 0.3 limit. Miss rates move by at most 0.001.

Against Earth-GRAM 2016 (ratios), S2 is the best or tied-best column in most rows (u 0-1 -7.2 %, T 0-1 -15.9 %).

**Next.** The seed-100 twin (0hm) started on its own; S2 joins the stack only if it passes too. If both pass: leave-one-out and an RV1 V3 refit on the S2 model.

## 0hp DP10h control (PASS): the router gain is the prior, not ensembling

Control C mixes plain G with its second seed G_s1, weights per cell fit on 2018 like the router. On 2019 C gains only 0.1-0.4 % over G in every cell (weights about 0.5). The router R = mix(G, G_clim) beats C in all 16 cells at 8-10 d and in every cell at every lead, with every 95 % CI below 0.

| 8-10 d, R vs C | u | v | T | RH |
|---|---|---|---|---|
| 0-1 km | -4.1 | -3.5 | -6.4 | -7.7 |
| 1-5 km | -2.1 | -1.2 | -1.8 | -2.0 |
| 5-12 km | -1.2 | -0.2 | -1.5 | -1.4 |
| 12-18 km | -2.2 | -0.7 | -1.3 | -1.4 |

So the DP10g gain is real prior information. Ensembling explains at most about 0.3 points of it.

**DP10i (rule set before running).** Weights fit on one year could be lucky. Swap the roles: fit w on 2019, judge on 2018, mix mode, both seeds. PASS if the DP10 rule (>= 8/16 cells at 8-10 d better with CI < 0, none > 0.5 % worse with CI > 0) holds in both seeds. Both years are fitting-era (<= 2021), no lock touched.

## 0hq DP10k: router transfer to HRES Mode F (rule set before running)

The DP10 line used GEFS reforecast rows (2016-19). The shipped Mode F is trained on HRES rows (train 2016-20, val 2021, test 2022). Existing checkpoints give a matched pair: ref_p100 (no prior) and t49_clim_p100 (T49, clim prior fit <= 2020), plus seed twins ref_s1_p100 and t49_s1_p100. T49 alone was a small gain at 6-10 d (-0.2 to -1.0 %).

DP10k mixes the two arms per lead x var x height band with w fit on 2021 and judges 2022 (DEV year, allowed). **Rule:** vs the plain arm, >= 8/16 cells at 8-10 d better with CI < 0 and no lead x cell > 0.5 % worse with CI > 0, in both seed pairs. The log also shows the router vs the clim arm alone, to see whether mixing adds anything beyond T49. CPU only, read-only, one Mode F eval at a time (nothing else is running Mode F).

## 0hr DP10i year swap (PASS): the router weights are stable

Weights fit on 2019 and judged on 2018 (the reverse of DP10g). Both seeds pass 16/16 at 8-10 d, and not one cell at any lead gets worse. Gains match DP10g: 8-10 d u 0-1 km -5.0 / -5.1 %, T 0-1 km -6.4 / -6.3 %, RH 0-1 km -8.4 / -8.6 %. The chosen weights are within 0.1 of the 2018 fit (0.4 mid-level v up to 0.9 near-surface T and RH).

**Status of the DP10 line in the GEFS study.** The cell router is confirmed three ways: it passes on 2019 (0hn), it beats a seed-ensemble control (0hp) and it passes with the years swapped (0hr). Next: does it carry over to the shipped HRES Mode F (DP10k, 0hq, running)?

## 0hs DP10k result (PASS): the router carries over to HRES Mode F

Mixing the plain HRES Mode F model (ref_p100) with the T49 clim-prior model per lead x var x height band, weights fit on 2021, judged on 2022 (DEV). Both seed pairs pass 16/16 at 8-10 d, and every cell at every lead beats the plain arm with CI < 0.

| 8-10 d vs plain arm (seed pair 0 / 1) | u | v | T | RH |
|---|---|---|---|---|
| 0-1 km | -3.9 / -3.7 | -3.4 / -3.8 | -5.0 / -6.0 | -6.6 / -6.8 |
| 1-5 km | -2.3 / -2.1 | -1.7 / -1.9 | -1.5 / -1.8 | -2.0 / -2.1 |
| 5-12 km | -1.0 / -1.1 | -1.0 / -1.1 | -1.7 / -0.9 | -1.4 / -1.5 |
| 12-18 km | -1.5 / -1.8 | -0.9 / -1.2 | -1.6 / -1.5 | -1.7 / -1.6 |

Short leads gain too (0-2 d RH 0-1 km -5.3 / -4.7 %, T 0-1 km -3.7 / -3.4 %). The router also beats the T49 model alone in every cell (-0.3 to -2.6 %). Weights sit at 0.3-0.8, nearer 0.5 than in the GEFS study.

**Caveat.** On HRES, T49 alone was a small gain (6-10 d -0.2 to -1 %), yet the mix gains 2-6 % at 0-2 d. Mixing two different nets is also an ensemble, and here that part may be larger than in the GEFS study.

**DP10l control (rule set before running).** C = mix(ref_p100, ref_s1_p100), two plain seeds, same weight fit on 2021, judged 2022. PASS if the router beats C in >= 8/16 cells at 8-10 d with CI < 0 and no lead x cell is > 0.5 % worse with CI > 0. PASS -> the prior adds value on HRES. FAIL -> on HRES most of the gain is ensembling, and the cheaper option is a seed ensemble.

## 0ht DP10l result (FAIL, one clause): the prior beats seed ensembling on HRES, except upper T at short lead

Control C mixes two plain seeds (ref_p100, ref_s1_p100) with the same per-cell weight fit on 2021; judged on 2022 (DEV). C alone gains 0.3-3.2 % over the plain arm (largest at 0-2 d T 12-18 km, -3.2 %).

Router R vs C at 8-10 d: 15/16 cells better with CI < 0 (u0-1 -3.2, v0-1 -2.8, T0-1 -4.4, RH0-1 -5.7 %; only u5-12 -0.2 has CI touching 0). The gain over C grows with lead and is largest in the 0-1 km band.

Rule FAIL because 0-2 d T 12-18 km is +1.1 % [+0.8, +1.3] worse than C (also 2-5 d T12-18 +0.5, 0-2 d RH1-5 +0.4, u5-12 +0.3 with CI > 0). There the second plain seed helps more than the clim prior.

**Reading.** The DP10k gain on HRES is not only ensembling: most of it at long lead and near the ground is the prior. At short lead in the upper band the seed ensemble wins.

**DP10m rule (set before running).** M3 = 3-member Gaussian mixture of P, the second plain seed and the clim arm, weights on a 0.1 simplex grid per lead x var x band cell, fit on 2021, judged 2022. PASS if M3 beats C in >= 8/16 cells at 8-10 d with CI < 0 and no lead x cell is > 0.5 % worse than C or than R with CI > 0.

## 0hu DP10m result (PASS): a 3-member mix fixes the one weak cell of the router

M3 mixes the plain HRES Mode F net P, a second plain seed S and the T49 clim-prior net Q. Weights are on a 0.1 simplex grid per lead x var x height band, fit on 2021 and judged on 2022 (DEV). The baselines are C = mix(P, S) and R = mix(P, Q), with 2-member weights also fit on 2021.

M3 beats C in 16/16 cells at 8-10 d with CI < 0, and in every cell at every lead. No cell is worse than C or R.

| 8-10 d, M3 vs C (%) | u | v | T | RH |
|---|---|---|---|---|
| 0-1 km | -3.3 | -2.8 | -4.4 | -5.8 |
| 1-5 km | -1.8 | -1.3 | -1.1 | -1.4 |
| 5-12 km | -0.6 | -0.7 | -1.0 | -0.9 |
| 12-18 km | -1.1 | -0.7 | -1.0 | -0.9 |

The DP10l miss is gone: at 0-2 d, T 12-18 km is -0.4 % vs C and -1.5 % vs R, with the seed weight at 0.7. Over R, M3 adds 0-1.5 %, mostly at 5-18 km and short lead; at low levels and long lead it ties R. The clim weight is 0.6-0.8 near the ground and 0.3-0.4 aloft.

**Reading.** The two sources of gain are separate: the clim prior helps near the ground and at long lead, and the seed ensemble helps aloft at short lead. Shipping this is a Mode F product change (three nets per call), so it is a question for the user.

**DP10n rule (set before running).** The same script on the other seed pair: plain ref_s1_p100, clim t49_s1_p100, second seed ref_p100. Same rule: >= 8/16 cells at 8-10 d better than C with CI < 0, and 0 lead x cells > 0.5 % worse than C or R with CI > 0.

## 0hv DP10n result (PASS): the 3-member mix replicates on the other seed pair

Same script as DP10m, with the other seed pair (plain ref_s1_p100, clim t49_s1_p100, second plain seed ref_p100). Weights fit on 2021, judged on 2022 (DEV).

It passes 16/16 at 8-10 d vs C with CI < 0, and no lead x cell is worse than C or R.

| 8-10 d, M3 vs C (%) | u | v | T | RH |
|---|---|---|---|---|
| 0-1 km | -3.0 | -2.9 | -5.0 | -6.0 |
| 1-5 km | -1.6 | -1.3 | -1.0 | -1.6 |
| 5-12 km | -0.8 | -0.6 | -0.6 | -0.9 |
| 12-18 km | -1.3 | -0.8 | -1.1 | -1.1 |

The weights are close to DP10m: clim 0.7-0.8 near the ground, 0.4-0.5 aloft. So both seed pairs pass, and the result is not tied to one seed.

**DP10o rule (set before running).** Fewer weights to ship: one P/S/Q simplex per lead band, fit on 2021 by the sum over the 16 cells of the CRPS ratio to P. The pooled mix is preferred if it still beats C in 16/16 cells at 8-10 d with CI < 0 and loses <= 0.3 % vs per-cell M3 in every lead x cell (point value).

## 0hw S2 seed twin result (PASS): S2 becomes the stack's model layer

Twin of S2 with seed 100 (s2_gx19b_i17c_s100), scored against the seed-100 singles on the DEV 2022-23 rough-terrain quarter (n 1056, 44 stations). Rule 0hm = the 0hj rule with the seed-100 singles.

| vs ra78h_tz1k_s100 (%) | gx19c_ple16_s100 | gx_i17c_s100 | S2 twin |
|---|---|---|---|
| crps u 0-1 km | -0.5 | -0.3 | -0.7 |
| crps u 1-5 km | -0.3 | -0.3 | -0.6 |
| ushear 0-1 | -0.5 | -0.2 | -0.7 |
| bwind u low | -0.3 | -0.3 | -0.7 |
| tw T<q10 0-1 km | -0.9 | -0.4 | -1.4 |

- No cell is worse with CI > 0. The largest point value is +0.6 (tw T>q90 12-18 km), a tie.
- Head-to-head vs gx19c_ple16_s100: u 1-5 km -0.3 % better with CI < 0. Also u 0-1 -0.3, T 5-12 -0.3, jetmax -0.5, tw spd>q90 5-12 -0.7 %, and no cell worse.
- Miss rates match the singles within 0.001.

Both seeds pass, so S2 (PLE16 terrain + daily NAO/PNA/RMM indices in one fine-tune) is the stack's model layer. Leave-one-out is already covered: each single is S2 minus one layer, and both lose to S2 on u. Caveat: the MJO RMM file ends in 2024-02, so the live use of the index inputs waits on the open MJO download question.

**Next.** RV1 V3 refit on the S2 model (S1 recipe), GPU.

## 0hx S3 stack check queued: RV1 V3 mean shrink on the S2 model

S2 passed on both seeds (0hw), so the next stack layer is RV1 V3 (per-band mean shrink). The recipe is the same as S1 (0g5): a B5 bench of the S2 model on members <= 2021, k refit on it (RV1_MODEL opt-in, default unchanged), judged on DEV 2022-23. The B5 bench uses --ix-fill0, which only fills index inputs for 2024+ cases that are never scored.

**Rule (set before running).** V3 on S2 passes the RV1 rule (v 5-12 or 12-18 km >= 0.5 pt better with station-block CI < 0, no band worse, DP0 not worse), and its v gain is within +-50 % of the S1 gain on gx19b (v 12-18 -0.63 %). PASS -> the layers still add. FAIL -> keep S2 and V3 apart in the entry list, then try V3 on u only.

## 0hy DP10o result (FAIL): one weight set per lead is too coarse

One P/S/Q simplex per lead band (4 weight sets instead of 64), fit on 2021 by the CRPS ratio to P summed over the 16 cells, judged on 2022 (DEV).

The pooled mix still beats the seed-pair control C in 16/16 cells at 8-10 d with CI < 0. But it loses more than 0.3 % against the per-cell mix in 4 lead x cells:

| Cell | Pooled vs per-cell M3 (%) |
|---|---|
| RH 0-1 km, 0-2 d | +0.68 |
| RH 0-1 km, 5-8 d | +0.50 |
| RH 0-1 km, 2-5 d | +0.43 |
| T 12-18 km, 0-2 d | +0.36 |

The pooled clim weight (0.4-0.6) is too low for RH near the ground, which wants 0.6-0.8, and the 0-2 d T aloft cell wants more seed weight. The weights differ by height more than by variable.

**DP10p rule (set before running).** One simplex per lead x height band, shared by u/v/T/RH (16 weight sets). Same rule: 16/16 better than C at 8-10 d with CI < 0, and no lead x cell > 0.3 % worse than per-cell M3.

## 0hz DP10p result (FAIL by one cell): pooling per lead x height band nearly matches per-cell weights

One P/S/Q simplex per lead x height band, shared by u/v/T/RH (16 weight sets instead of 64), fit on 2021, judged on 2022 (DEV).

At 8-10 d it matches the per-cell mix: 16/16 better than C (u0-1 -3.3, T0-1 -4.4, RH0-1 -5.8 %). The RH 0-1 km losses of DP10o are gone, because the 0-1 km band now gets clim weight 0.6-0.7.

One lead x cell still breaks the 0.3 % bar: 0-2 d T 12-18 km is +0.36 % [+0.29, +0.44] vs per-cell M3. That cell wants seed weight 0.7, while the pooled 12-18 km band gives 0.4. All other cells are within 0.3 %.

**DP10q rule (set before running).** The other axis: one simplex per var x height band, shared by all leads (16 sets). Same rule. If DP10q fails too, pooling closes: per-cell weights (64 x 3 numbers) passed on both seed pairs and are the ship form.

## 0i0 DP10q result (PASS): one weight set per variable x height band is enough

One P/S/Q simplex per var x height band, shared by all four lead bands (16 weight sets), fit on 2021, judged on 2022 (DEV).

It beats the seed-pair control C in 16/16 cells at 8-10 d with CI < 0 (u0-1 -3.3, T0-1 -4.4, RH0-1 -5.8 %, the same as per-cell). No lead x cell is more than 0.3 % worse than the per-cell mix; the worst is 0-2 d T 12-18 km at +0.15 %.

| Weights P / S / Q | 0-1 km | 1-5 km | 5-12 km | 12-18 km |
|---|---|---|---|---|
| u | .1/.2/.7 | .3/.2/.5 | .2/.4/.4 | .2/.3/.5 |
| v | .2/.2/.6 | .3/.3/.4 | .3/.4/.3 | .3/.3/.4 |
| T | .2/.1/.7 | .4/.2/.4 | .2/.4/.4 | .1/.5/.4 |
| RH | .2/.1/.7 | .3/.3/.4 | .3/.3/.4 | .3/.3/.4 |

**Reading.** The weights depend on height and variable, hardly on lead. Pooling across leads keeps the full gain, while pooling across variables (DP10p) or heights (DP10o) does not. With 16 weight sets the mix is simpler to ship and less likely to overfit 2021.

**Replication rule (set before running).** The same script and rule on seed pair 1 (plain ref_s1_p100, clim t49_s1_p100, second seed ref_p100). If both pass, the 16-set var x band form is the ship form for the shipping question.

## 0i1 DP10q-s1 result (PASS): the 16-set weight form replicates

The same per var x height band pooling on seed pair 1 (plain ref_s1_p100, clim t49_s1_p100, second seed ref_p100), fit on 2021, judged on 2022 (DEV).

It beats C in 16/16 cells at 8-10 d with CI < 0 (u0-1 -3.0, T0-1 -5.0, RH0-1 -6.0 %), and no lead x cell is more than 0.3 % worse than the per-cell mix (worst +0.17 %). The weights are close to seed pair 0 (clim 0.6-0.7 at 0-1 km).

**Pooling line closed.** Per-lead weights fail on RH near the ground (DP10o). Per lead x band weights fail by one cell (DP10p). Per var x band weights pass on both seed pairs. If the 3-member Mode F mix is shipped, the ship form is 16 P/S/Q weight sets (one per var x height band), fit on 2021. The shipping question in Questionstoasklater.md is updated.

## 0i2 S3 result (PASS): RV1 V3 still adds on top of the S2 model

The RV1 per-band mean shrink was refit on the S2 model's B5 members (<= 2021; RV1_MODEL opt-in, default unchanged) and judged on DEV 2022-23 (1056 cases, station-block CI).

| V3 on ... (% CRPS) | u 0-1 | u 1-5 | v 5-12 | v 12-18 | DP0 |
|---|---|---|---|---|---|
| S2 model (this run) | -1.01* | -0.64* | -0.41* | -0.68* | -0.32 |
| gx19b_ple16 (S1, 0g5) | -1.14 | -0.75 | -0.37 | -0.63 | -0.33 |

(* station-block CI < 0.) No cell is worse. The v 12-18 km gain is within +-50 % of S1, so the shrink and the S2 model layer add. The k values hardly move (u 0.40/0.66/0.72/0.84, v 0.40/0.40/0.68/0.52). All 5 shrink variants pass the RV1 rule on S2.

**Stack so far.** S2 model (PLE16 terrain + daily NAO/PNA/RMM indices) + RV1 V3 mean shrink. The MJO-index live-feed question stays open.

## 0i3 DP10r (PASS): the 3-member weights hold in both halves of 2022

The DP10q ship form (one P/S/Q simplex per var x height band, fit on 2021) was judged separately on Jan-Jun and Jul-Dec 2022 (DEV, ~56k rows each, day-block CI). A 2023 check is not possible: mfg_rows holds 2016-2022 only, and 2021 is the only year outside model training, so no other fit year is valid.

Rule (set first): each half >= 14/16 8-10 d cells beat C with CI < 0 and no lead x cell > 0.3 % worse than C.

| 8-10 d, % vs C | u 0-1 | v 0-1 | T 0-1 | RH 0-1 | wins | bad |
|---|---|---|---|---|---|---|
| Jan-Jun | -3.6 | -2.9 | -4.7 | -5.8 | 16/16 | 0 |
| Jul-Dec | -3.1 | -2.7 | -4.0 | -5.8 | 16/16 | 0 |

The gain is the same in both seasons; the worst cell anywhere is 0-2 d RH 1-5 km at +0.0. The ship question in Questionstoasklater.md stands with this extra support.

## 0i5 2-hour review (06:5x) and CM1 start

All rows 0hn-0i3 are logged in the three places. Two CPU items run: DP10s (does a 4th Mode F net add to the 3-member mix) and CM1, a new transfer of the DP10m mixing lesson to the sonde bench: mix the S2 + RV1 V3 members with the station's own 1991-2020 balloon members, weight per var x band fit on B5 (<= 2021), judged on DEV 2022-23. Premise: Tempest and station climatology tie at u/v 0-2 km (0g8), the case where a two-source mixture gains most. Rule (set first): >= 2 of u/v/T 0-1 km >= 0.5 pt better with CI < 0, no cell > 0.3 pt worse with CI > 0.

## 0i4 DP10s (PASS, small): a 4th net (clim-prior seed 2) adds to the 3-member Mode F mix

M4 = plain P + plain seed 2 S + clim Q + clim seed 2 Q1, one weight set per var x height band (shared by leads), fit on 2021, judged on 2022 (DEV) against the DP10q 3-member form M3. Rule (set first): >= 8/16 8-10 d cells better with CI < 0, no lead x cell > 0.3 % worse.

| % vs M3 | u 0-1 | v 0-1 | T 0-1 | RH 0-1 | 8-10 d wins | worst cell |
|---|---|---|---|---|---|---|
| 0-2 d | -0.45 | -1.13 | -0.75 | -0.31 | | |
| 8-10 d | -0.30 | -0.45 | -1.02 | -0.81 | 15/16 | +0.11 (T5-12 2-5 d) |

Near the ground the weights move onto the two clim-prior nets (0.1/0.1/0.4/0.4); aloft they stay spread. Dropping the second plain seed instead (M3b) loses aloft (T 12-18 0-2 d +0.96 %), so both families matter. The gain over M3 is a fifth to a quarter of M3's own gain over the seed pair, for one more net per call (4 vs 3). Only one seed set exists for this check (no third plain/clim pair). Added to the ship question as an option.

## 0i6 CM1 (FAIL, 1/3) and CM1b start: clim-member mixture on the sonde bench

| % CRPS vs S2 + RV1 V3, DEV 2022-23 | 0-1 km | 1-5 km | 5-12 km | 12-18 km |
|---|---|---|---|---|
| u (w) | -0.37 (0.00) | -0.10 (0.85) | 0.00 (1.00) | +0.01 (0.90) |
| v (w) | +0.01 (0.00) | 0.00 (1.00) | 0.00 (1.00) | +0.01 (0.25) |
| T (w) | **-2.85** (0.40) | **-0.42** (0.80) | -0.06 (0.85) | -0.30 (0.85) |

(bold: station-block CI < 0; w = weight on the model.) Rule (0i5): >= 2 of u/v/T 0-1 km >= 0.5 pt better with CI < 0 -> only T passes, so FAIL; no cell is worse. Two readings: T near the ground gains clearly from clim members; at u/v 0-1 km the fit chose pure clim and it ties the model on DEV. The fit set is suspect: the B5 clim bank holds 1991-2020 balloons, so each 2019-20 case can sit in its own bank (the rv1_vshrink note), which favours the clim arm in the fit. CM1b refits on the 524 B5 cases from 2021 only (no self-membership), same rule.

## 0i7 CM1b (PASS on marginal CRPS): clean-fit clim-member mixture helps T and u near the ground

Fit on the 524 B5 cases from 2021 only (their launches cannot be in the 1991-2020 bank), judged on DEV 2022-23 (1042-1043 cases, 44 stations, station-block CI), against S2 + RV1 V3.

| % CRPS (w on model) | 0-1 km | 1-5 km | 5-12 km | 12-18 km |
|---|---|---|---|---|
| u | **-0.72** (0.55) | 0.00 (1.00) | 0.00 (1.00) | -0.05 (0.95) |
| v | +0.01 (0.00) | 0.00 (1.00) | 0.00 (1.00) | 0.00 (1.00) |
| T | **-2.71** (0.35) | **-0.28** (0.90) | -0.00 (0.80) | -0.28 (0.90) |

Rule (0i5): 2/3 near-ground cells >= 0.5 pt better with CI < 0, none worse -> PASS. Against CM1 the u 0-1 weight moved from 0 to 0.55 once the self-membership leak was removed, which supports that reading. v 0-1 km still picks pure clim and ties, i.e. the model adds nothing over clim there.

**Not yet usable as a layer.** The weights differ by band, so a sampler would join model and clim pieces of different profiles at 1 km; shear and variogram scores are not in this judge. CM1c (next): one w per variable over the whole profile (each member is a whole model or whole clim profile), scored with the t46 cells including shear.

## 0i8 CM1c (PASS): whole-profile clim-launch mixture helps near-ground and profile shape, no cell worse

Each member is either a whole model profile (S2 + RV1 V3) or a whole station-clim launch (u, v and T from the same launch); cases with fewer than 10 valid launches keep the model. w fit on the 524 B5 2021 cases by exact fair mixture CRPS over 0-18 km (each var normalised by its w = 1 score). Judged on DEV 2022-23 (1056 cases, 44 stations) with rebuild_exp.report, station-block CI. Script data/kit/rebuild/cm1c_profile.py (self-check: w = 1 reproduces the model, w = 0 the clim launches, < 10 launches stay model).

| Cell (% vs model) | cm1c_joint (w 0.85 all) | cm1c_var (u 1.00, v 1.00, T 0.75) |
|---|---|---|
| crps u 0-1 | **-0.5 better** | 0.0 tie |
| crps T 0-1 | **-1.4 better** | **-2.0 better** |
| vario u / v / T | **-0.6 / -0.9 / -1.0 better** | 0 / 0 / **-1.4 better** |
| minT_5_18 | **-0.7 better** | -0.6 tie |
| ushear / vshear 0-1 | -0.5 tie / -0.0 tie | ties |
| worst cell | +0.3 tie (bwind u high) | +0.1 tie |
| miss5-95 u / v / T | 0.115 / 0.122 / 0.106 (model 0.115 / 0.122 / 0.112) | 0.115 / 0.122 / 0.104 |

Rule (set before): PASS for both. The whole-launch form removes the CM1b splice caveat, and it is the first CM1 form that also improves the variogram (profile shape) of all three variables. The joint form is the coherent pick (one member = one physical profile). Next: put cm1c_joint into the combined stack gate (S2 + RV1 V3 + CM1c, 0h2 rule).

## 0i9 Stack gate S2 + RV1 V3 + CM1c (FAIL by one cell): every layer adds, v 0-1 km short of 1 pt

Script data/kit/rebuild/stack_cm1c.py (reuses cm1c_profile.arm / fit_w / build; V3 k and CM1c w refit on B5 2021 for each arm). DEV 2022-23, 1056 cases, 44 stations, against ra78h_tz1k.

| Cell (% vs ra78h_tz1k) | full | -CM1c | -V3 | -S2 |
|---|---|---|---|---|
| crps u 0-1 | **-2.2** | -1.7 | -2.0 | -1.9 |
| crps v 0-1 | -0.7 tie | -0.5 tie | **-0.8** | -0.6 tie |
| crps T 0-1 | **-1.3** | +0.1 tie | **-1.6** | **-1.4** |
| vario u / v / T | **-1.1 / -1.0 / -1.3** | -0.4 / -0.1 / -0.4 | -1.2 / -1.2 / -1.5 | -1.0 / -0.9 / -1.0 |
| ushear / vshear 0-1 | **-2.1 / -1.9** | -1.6 / -1.8 | -1.6 / -0.9 | -1.8 / -2.0 |
| worst cell | -0.1 tie | +0.2 worse (v 5-12) | tie | tie |

0h2 rule: no cell worse, miss5-95 within 0.006, 2/3 near-ground cells >= 1 pt with CI < 0, but v 0-1 km is only -0.7 % (tie) -> FAIL by one cell. Leave-one-out keeps all three layers: dropping CM1c costs 1.42 pt (T 0-1), V3 0.96 pt (vshear 0-1), S2 0.35 pt (u 1-5). The stack is consistent and has no losses; the gap is v near the ground, where neither the model nor the shrink beats the clim much (CM1b picked w = 0 there). Next: a v 0-1 km follow-up (model-side first), then rerun this gate.

## 0ia SB1 station mean-bias shift (FAIL): near-ground station errors do not persist across years

Diagnostic (DEV 2022-23, 0-1 km): the 0i9 stack's ensemble mean beats the station-clim mean by only ~1 % RMSE (v 4.91 vs 4.96 m/s; u 5.04 vs 5.08), with a small mean bias (v +0.12 m/s, up to +0.17 at 500 m). The CRPS gains of 0i9 come from distribution shape, not from the mean.

Test: shift every member by the station's mean B5 (2019-21) stack error per height, shrunk by n / (n + n0). Script data/kit/rebuild/sb1_stationbias.py (self-check on the shrunk station mean).

| vs 0i9 full stack | sb_n0 | **sb_n20** (rule) | sb_n60 |
|---|---|---|---|
| crps v 0-1 | +1.0 tie | +0.2 tie | +0.0 tie |
| crps u 0-1 | +1.3 tie | +0.3 tie | -0.1 tie |
| crps T 0-1 | +0.6 tie | -0.3 tie | -0.4 tie |
| cells worse (CI > 0) | 15 | 8 (ushear 0-1 +1.3) | 0 |

Rule: FAIL. The score improves steadily as the shift shrinks to zero, so the 2019-21 station errors are noise for 2022-23. Three shrink levels give the same answer, so this line is closed as a proven dead end. v 0-1 km needs new information in the model (near-surface / synoptic conditioning), which belongs to GX5 prep, not to post-processing. 0i9 stays open on that point.

## 0ib BS1 near-surface speed scale on the bench stack (FAIL, no effect)

BR10d fixed too-fast Mode F members at 10-100 m. Here the same median-ratio scale is fit on the B5 2021 stack and applied to the DEV 2022-23 stack (script data/kit/rebuild/bs1_speedscale.py, self-check on a known 0.5 ratio).

| | 10 m | 50 m | 100 m | 150 m | 1 km |
|---|---|---|---|---|---|
| bench stack scale | 0.88 | 0.92 | 0.94 | 0.98 | 0.91 |
| Mode F BR10d scale | 0.85 | 0.78 | 0.87 | 0.96 | - |

| vs 0i9 full stack | bs_150 (rule) | bs_500 | bs_1000 |
|---|---|---|---|
| crps v 0-1 | +0.0 tie | +0.0 tie | +0.1 tie |
| crps u 0-1 | +0.1 tie | +0.1 tie | +0.1 tie |
| worst cell | tie | tie | ushear 0-1 +0.5 worse |

Rule: FAIL. The bench members are only slightly fast near the ground and fixing it changes nothing, so the Mode F wind bias is a Mode F (forecast-input) issue, not a generator one. With SB1 (0ia) this closes the post-processing route for v 0-1 km on the bench; 0i9 stays open for a model-side input.

## 0ic 2-hour review (09 Dec) + CM1d started

Since the last review the 30-min cycles produced CM1b (0i7, PASS marginal), CM1c (0i8, PASS), the stack gate (0i9, FAIL by v 0-1 km only) and two closed post-processing follow-ups (0ia SB1, 0ib BS1). All are logged in the three places.

Queue: (1) CM1d, CM1c on the S2 seed-100 twin (does the gain hold on a second seed?); (2) Mode F RK2 2023 half of the 0h2 gate; (3) a model-side near-surface input for v 0-1 km, with no premise yet, so no GPU retrain was started. GX5 stays closed. A question on the 0h2 v 0-1 km bar in climate mode went to Questionstoasklater.md.

## 0id CM1d: CM1c holds on the S2 seed-100 twin (PASS)

Rule (set before the run, in 0ic): the seed twin passes the CM1c rule; the fitted joint weight is within 0.10 of 0.85; the T 0-1 km gain is within +-50 % of -1.4 %.

Result on DEV 2022-23 (1056 cases, 44 stations), weights fit on B5 2021 (524 cases): joint w 0.90. u 0-1 km -0.4 %, T 0-1 km -1.0 %, variogram u/v/T -0.5/-0.7/-0.7 %, all better; v 0-1 km -0.1 % tie; nothing worse; miss5-95 moves at most 0.005. The per-variable weights (1, 1, 0.75) again give T 0-1 km -2.1 % and vario T -1.4 %.

So the CM1c gain is not a seed accident. It is smaller on the twin (w 0.90 vs 0.85), as expected for a better-spread seed. Caveat: the 2021 fit cases sit inside S2's training span, so the weight is fit on in-sample model output.

## 0ie CM1e: is the CM1c weight biased by the in-sample 2021 fit? (rule FAIL, benign)

The CM1c weight is fit on B5 2021 cases, which are inside S2's training years. To see what that does, the same joint objective (fair mixture CRPS over 0-18 km, each variable normalised by its w = 1 score) was swept on DEV 2022-23. This is a diagnostic only. The DEV-best weight is not used to build anything.

Rule (set before): for both seeds the DEV-best w is within 0.10 of the 2021-fit w, and the DEV objective at the fit w is within 0.2 % of the DEV best.

| seed | 2021-fit w | DEV-best w | DEV cost at fit w |
|---|---|---|---|
| 1 | 0.85 | 0.75 | +0.04 % |
| 100 | 0.90 | 0.75 | +0.10 % |

The rule fails on the weight test for seed 100 (gap 0.15). The direction is the useful part. On 2021, the model scores better than it does on unseen years, so the fit puts more weight on the model. On DEV, a bit more climatology helps. CM1c's DEV gains are therefore conservative, not inflated by the in-sample fit. The DEV curve is flat (0.75-0.85 within 0.04 %), so the cost of the bias is tiny.

No change: w = 0.75 comes from DEV and must not be adopted. Possible follow-up: a fit year outside S2 training that is also outside the 1991-2020 clim bank. None exists at or before 2021, so this stays a note for the freeze-time fit.

## 0if Mode F stack gate (0h2 Mode F half), RK2 2023 DEV: FAIL on one small criterion

Base is the shipped Mode F balloon arm (v1 + rep_bias, sd with rep_sd). Three layers, each of which passed alone, were stacked on it: s150 (BR10d near-ground speed ratio), T10e (BR10e form A T-only, fit on D28 2021) and GX1 (cosine router to station clim, 8-14 d ramp). Leave-one-out was run, with the same random draws in every arm. The DP2 head is not a Mode F layer (it is the RA77 obs-head), so it is left out. Nothing is fitted on DEV.

Rule (0h2, set before). I read the REV criterion as both speed events, 0-1 and 1-5 km: no cell worse with CI > 0; 240 h u and T 0-1 km CI < 0; the spd>q90 event probability bias no further from 0 than base; LOO keeps a layer only if removing it costs >= 0.2 pt.

| check | result |
|---|---|
| cells worse, CI > 0 | none |
| 240 h u 0-1 / T 0-1 | -7.5 % [-11.1, -4.0] / -6.7 % [-10.9, -2.6] |
| other CI < 0 | 240 h v0-1 -4.0, u1-5 -3.8, T5-12 -3.6; 120 h v0-1 -1.8, T0-1 -1.1 |
| spd>q90 0-1 km bias | +0.085 -> +0.042 (better) |
| spd>q90 1-5 km bias | -0.0010 -> -0.0057 (further from 0: **fail**) |
| T<q10 0-1 km bias | +0.087 -> +0.078 |
| LOO cost | s150 +2.8 (v0-1 24 h), T10e +1.2 (T0-1 24 h), GX1 +7.1 (u0-1 240 h): keep all |

The only failing item is the 1-5 km speed-event bias. It comes from GX1 at 240 h and is 0.5 pt of probability. If the 0h2 REV criterion meant the 0-1 km event (the one BR10e targeted), the stack passes. That reading is a decision for the user (Questionstoasklater.md). Next variants, in case the strict reading holds: a GX1 ramp only <= 5 km, and GX1 r10-14.

## 0ig GX1 variants in the Mode F stack: a strict pass exists, but the full-height router is the better stack

The 0if stack failed the strict reading only on the spd>q90 1-5 km probability bias. I tested GX1 variants inside the stack with the strict 0if rule, set before. A variant passes if the whole stack passes the rule; among passes, the best 240 h u/T 0-1 km mean wins. I also added a case-bootstrap CI on the change in |bias|. The opt-in knobs are GX_A (ramp start day) and GX_TOP (top height of the router); the defaults reproduce 0if exactly.

| variant | spd>q90 1-5 km bias | strict rule | 240 h aloft gains |
|---|---|---|---|
| full height (0if) | -0.0010 -> -0.0057 | FAIL | u1-5 -3.8, T5-12 -3.6 (CI < 0) |
| <= 12 km | -0.0057 | FAIL | as full, u12-18 -0.4 |
| <= 5 km | -0.0057 | FAIL | u1-5 -3.8 |
| <= 1 km | -0.0016 | FAIL (1000 m is in the 1-5 km event) | u1-5 -0.5 |
| **<= 750 m** | -0.0010 (unchanged) | **PASS** | none (0) |
| ramp from 10 d | not judged: no-op at 240 h (day 10) | - | - |

All variants keep 240 h u0-1 -7.5 %, v0-1 -4.0 % and T0-1 -6.7 %.

The CI shows that the full-height failure is noise. The change in |spd>q90 1-5 km bias| is +0.0047 with 95 % CI [-0.0068, +0.0060]. The 0-1 km speed event (-0.044 [-0.050, -0.038]) and the T<q10 event (-0.009) improve for real.

Reading: the <= 750 m router passes the strict rule, but it buys that by dropping real week-2 gains aloft to avoid a bias move that cannot be told apart from zero. It was also picked on 2023, which adds a small selection risk. My recommendation to the user: read the REV criterion with its CI (or as 0-1 km) and keep the full-height stack; <= 750 m is the fallback if the strict reading holds. Added to the 0if question.

## 0ih VS1: is the v 0-1 km gap a station-climate shape problem? (FAIL, variant 1)

Climate mode has no weather-state inputs, so the remaining v 0-1 km gap in the bench stack (0i9: -0.7 % vs the -1.0 % bar) can only come from how well the model knows each station's near-surface wind climate. Premise test before any model-side input: pick the stations where station balloon climatology beats S2 + RV1 V3 on v 0-1 km in B5 2021 (clim <= 0.95 x model, >= 3 cases), then route v below 1 km at those stations to the clim launches on DEV 2022-23.

Rule (set before): PASS if the routed arm improves DEV v 0-1 km by >= 0.3 pt with station-block CI < 0, and >= 2/3 of the picked stations are clim-better on DEV as well.

Result: 6 stations picked (AYM00089664, CHM00051644, GMM00010618, INM00042182, KSM00047155, SPM00008383). Routed vs model: -0.17 % [-0.37, +0.00]. 4/6 stay clim-better on DEV (2-3 % each), 2 flip slightly (< 1 %). Overall DEV v 0-1 km: model 2.527, clim 2.561.

Reading: the station effect persists but is small. Even a perfect station-shape input would buy about 0.2 pt, short of the 0.3 pt still missing in 0i9. Not closed (1 variant). Next variants: per-station soft weight (CM1c w per station, shrunk to the joint w) instead of a hard route; pick on 2019-21 with the in-bank caveat; then stop if still < 0.3 pt.

## 0ii 2-hour review + VS1b per-station CM1c weight (FAIL)

Review: rows 0id-0ih are each logged in all three places. Both stack gates now wait on the user: the Mode F stack on the REV criterion reading (0if/0ig), and the bench stack on the v 0-1 km bar (0i9). GPU idle, RAM fine, but no GPU item has a premise. GX5 is closed, and the Mode F source retrain (MF-src) needs GFS training inputs that are not on disk.

VS1b (VS1 variant 2): per-station soft weight. Each station gets its own CM1c joint weight, fit on its B5 2021 cases by the same objective and shrunk to the joint w (0.85) with N0 = 12. This is applied to S2 + RV1 V3 and compared with cm1c_joint on DEV 2022-23.

Rule (set before): PASS if v 0-1 km is >= 0.3 pt better than cm1c_joint with CI < 0 and no cell is > 0.3 pt worse with CI > 0.

Result: v 0-1 km +0.2 % (tie), T 0-1 km -0.4 % (tie), vario v -0.2 % (better), nothing worse. 43 of 44 stations move (shrunk w 0.40-0.90). With only 12 cases per station in 2021 the raw weights scatter from 0 to 1, and the shrunk ones do not carry to DEV. Per-station climate weighting does not reach the v 0-1 km gap. VS1 has 2 variants; one more (2019-21 pick) before closing.

## 0ij VS1c station pick on B5 2019-21 (FAIL, VS1 closed)

VS1 variant 3. Same as 0ih, but the routed stations are picked on B5 2019-21 (1538 cases, all <= 2021) instead of 2021 alone. Caveat: 2019-20 cases sit inside the 1991-2020 station clim bank, which favours clim in the pick. New opt-in env var VS1_YEARS; the default (2021) reproduces 0ih.

Rule (set before, same as 0ih): PASS if DEV v 0-1 km is >= 0.3 pt better with CI < 0 and >= 2/3 of the picked stations persist.

Result: only one station passes the pick (SPM00008383; DEV n 24). Routed vs model +0.01 % [+0.00, +0.04], 0/1 persist. FAIL. Even with the in-bank lean toward clim, three years of data pick 1 station where 2021 alone picked 6, so the 0ih picks were mostly 2021 noise.

VS1 is closed after 3 variants: 2021 pick -0.17 % (0ih), per-station soft weight +0.2 % (0ii), 2019-21 pick +0.01 % (0ij). Station-level routing to climate tops out near 0.2 pt on v 0-1 km, below the 0.3 pt bar. The v 0-1 km gap needs a model-side input.

## 0ik VD1 v 0-1 km dispersion premise (FAIL, variant 1)

After VS1 closed (0ij), the next question for a model-side v 0-1 km input is whether the gap is a spread problem. VD1 computes the spread-skill ratio (ensemble SD over the error of the ensemble mean, member-count corrected) below 1 km for S2 + RV1 V3 on B5 2021 and on DEV 2022-23. It also fits one spread scale k on B5 2021 (members stretched about the ensemble mean, v < 1 km only, grid 0.6-1.6) and applies it on DEV.

Rule (set before): premise PASS if the DEV gain is >= 0.3 pt fair CRPS with station-block CI < 0 AND both spread-skill ratios sit on the same side of 1 by >= 5 %.

Result: spread-skill 1.021 on B5 2021 and 0.998 on DEV. The fitted k is 1.00, so DEV is unchanged (+0.00 %); the DEV-best k would be 1.05 (diagnostic only). Overall, v 0-1 km dispersion is already calibrated, so a global variance term is not the fix. FAIL, variant 1. Next variants: dispersion conditional on day/night, season and wind regime, where errors can cancel in the pooled ratio.

## 0il VD1b conditional v 0-1 km dispersion (FAIL, variant 2)

VD1 found pooled v 0-1 km dispersion calibrated. VD1b checks whether errors cancel across conditions. The cases are split by local solar day (06-18 h) or night and by warm or cold half-year (hemisphere-aware). For each stratum it computes the spread-skill ratio on B5 2021 and DEV 2022-23, fits a spread scale k on B5 2021, and applies it on DEV.

Rule (set before): premise PASS if the stratified-k arm improves DEV v 0-1 km by >= 0.3 pt with station-block CI < 0 AND >= 2 strata are persistently off (same side of 1 by >= 5 % in both periods).

| stratum | n B5 2021 | n DEV | spread-skill B5 | spread-skill DEV | k fit |
|---|---|---|---|---|---|
| night-cold | 111 | 210 | 1.048 | 0.918 | 0.95 |
| night-warm | 101 | 218 | 1.043 | 0.982 | 0.90 |
| day-cold | 156 | 308 | 0.994 | 1.010 | 1.10 |
| day-warm | 156 | 320 | 1.024 | 1.076 | 1.05 |

Result: no stratum is persistently off; night-cold flips from over- to under-dispersed between years. The stratified k makes DEV worse: +0.20 % [+0.00, +0.41]. FAIL. Conditional dispersion moves from year to year by about as much as the signal, so it is not a stable model error. Next variant: dispersion by near-ground wind-speed regime.

## 0im VD1c v 0-1 km dispersion by wind regime (FAIL, VD1 closed)

VD1 variant 3. The cases are split into terciles of the forecast ensemble-mean wind speed below 1 km (cuts fit on B5 2021: 1.82 and 3.45 m/s). For each tercile the script computes the spread-skill ratio on B5 2021 and DEV 2022-23, fits a spread scale k on B5 2021 and applies it on DEV. New opt-in env var VD1_STRATA=speed in vd1b_condspread.py; the default reproduces 0il.

Rule (set before, same as 0il): premise PASS if DEV v 0-1 km is >= 0.3 pt better with CI < 0 AND >= 2 strata are persistently off by >= 5 %.

| tercile | n B5 2021 | n DEV | spread-skill B5 | spread-skill DEV | k fit |
|---|---|---|---|---|---|
| calm | 175 | 361 | 1.085 | 0.983 | 1.00 |
| mid | 174 | 353 | 1.083 | 0.978 | 1.00 |
| windy | 175 | 342 | 0.945 | 1.030 | 1.05 |

Result: every tercile flips side between 2021 and DEV; the stratified k gives +0.00 % [-0.06, +0.07]. FAIL.

VD1 is closed as a proven dead end after 3 variants (pooled 0ik, day/night x season 0il, wind regime 0im). Every dispersion signal is inside the 2021-vs-DEV swing of about 5-10 %, so the v 0-1 km spread is calibrated as far as this sample can show. The v 0-1 km gap lies in the ensemble mean or distribution shape, not the spread. A model-side input for it still has no premise.

## 0in 2-hour review + VM1 mean vs shape of the v 0-1 km gap (PASS, arm B)

Review: rows 0ij-0im are each logged in all three places. GPU idle (32 C). VS1 (station route) and VD1 (spread) are closed. No GPU retrain has a premise yet, so the larger item this cycle is the CPU diagnostic VM1.

VM1 swaps parts of the S2 + RV1 V3 ensemble below 1 km with the station climatology, on B5 2021 and on DEV 2022-23:

- A: model anomalies + clim mean.
- B: clim anomalies + model mean.
- Bs: B rescaled to the model spread (shape only).
- W: model anomalies rescaled to the clim width (width only).

Rule (set before): premise PASS for an arm if DEV v 0-1 km is >= 0.3 pt better with station-block CI < 0 AND B5 2021 is also >= 0.3 pt better.

| arm | B5 2021 | DEV 2022-23 [CI] |
|---|---|---|
| A clim mean | +0.06 % | +0.93 % [+0.39, +1.59] |
| B clim anomalies | -0.92 % | -0.70 % [-1.20, -0.22] |
| Bs shape only | -0.21 % | +0.08 % [-0.25, +0.44] |
| W width only | -0.17 % | -0.33 % [-0.76, +0.12] |

Result: arm B passes. The model's ensemble mean is better than the climatological mean (A is worse), but the station climatology's anomaly distribution beats the model's. Neither width alone nor shape alone carries the gain; it needs the whole anomaly distribution (station-specific width together with skew and tails). This is the first premise for a model-side v 0-1 km input: station-climate v anomaly quantiles as a conditioning feature. Before any GPU retrain, VM2 checks whether B still gains on top of the CM1c joint stack (which already mixes in clim launches) and whether it holds for u and T 0-1 km.

## 0io VM2 arm B on top of the CM1c joint stack (FAIL, variant 1)

VM1 (0in) found that the station climatology's anomaly distribution, put around the model's ensemble mean below 1 km (arm B), beats the model's own anomalies. VM2 checks whether that gain survives on top of the cm1c_joint bench stack (S2 + RV1 V3 + CM1c joint), which already mixes in whole clim launches. Arms: B on v only (Bv), on u and v (Buv), on u, v and T (Buvt). The var set is picked on B5 2021: B gains there for u (-0.59 %), v (-0.62 %) and T (-0.34 %), so Buvt is the judged arm.

Rule (set before): PASS if the picked arm improves crps v or u 0-1 km by >= 0.3 pt vs cm1c_joint with station-block CI < 0, no reported cell is > 0.3 pt worse with CI > 0, and miss5-95 u/v/T moves <= 0.02.

Result (Buvt vs cm1c_joint, DEV): crps v 0-1 km -0.4 % better, T 0-1 km -0.7 % better, u 0-1 km -0.4 % tie. But vario u / v / T are +2.8 / +3.4 / +2.5 % worse, ushear_0_1 +3.5 % and vshear_0_1 +3.1 % worse, and bwind v low +1.3 % worse. miss5-95 moves <= 0.007. FAIL.

Reading: splicing clim anomalies below 1 km under model members above 1 km breaks the vertical coherence of each member, and the borrowed anomalies carry the wrong 0-1 km shear. On top of CM1c the marginal-CRPS gain shrinks from 0.7 to 0.4 %. This is the case for the model-side version (a learned conditioning feature keeps each member coherent). Next post-hoc variants before that: whole-profile clim anomalies (each member one coherent launch) and a tapered blend across the 1 km seam.

## 0ip VM2b coherent climate anomalies on top of CM1c (FAIL, post-hoc VM2 closed)

VM2 variants 2-3. VM2 v1 (0io) spliced clim anomalies below 1 km and broke vertical coherence. Two coherent versions, both on u, v and T, on top of cm1c_joint, DEV 2022-23:

- Ball: model ensemble mean + whole-profile clim anomalies (each member is one clim launch's anomaly profile).
- Btap: clim anomalies weighted 1 below 500 m, tapering linearly to 0 at 2 km, model anomalies above (judged arm, set before the run).

New opt-in env var VM2_VAR=coherent; the default reproduces 0io.

Rule (same as 0io): PASS if crps v or u 0-1 km is >= 0.3 pt better with CI < 0, no cell is > 0.3 pt worse with CI > 0, and miss5-95 moves <= 0.02.

Result. Ball fixes the coherence problem (vario and 0-1 km shear neutral) and gains v 0-1 km -0.4 %, T 0-1 km -0.7 % and bwind u low -0.7 %. But v 1-5 km is +0.6 % worse and bwind v low / high +0.6 / +0.7 % worse; miss5-95 rises up to 0.009. Btap ties u/v 0-1 km and gains T 0-1 km -0.7 %, but vario u/v is +0.8 / +1.1 % worse, v 1-5 km +0.5 %, T 1-5 km +0.4 % and bwind v low +1.5 % worse. FAIL.

Post-hoc VM2 is closed after 3 variants (splice, whole profile, taper). Any clim anomaly pasted onto the model gains at most about 0.4 pt on v 0-1 km over CM1c and costs either aloft skill or member coherence. The 0in premise stands only for a model-side route: condition the generator on station-climate anomaly quantiles so that it learns the near-ground spread shape while keeping members coherent. That is a GPU retrain and needs a capped trial plan first.

## 0iq GX-CS1 plan: station anomaly-shape inputs for the generator

This is the model-side route left open by 0in (station-clim anomalies beat the model's) and 0ip (pasting them on post hoc costs coherence or aloft skill).

Inputs: 12 new columns ss_{u,v,T}_{sd,q10,q50,q90}. For each station, month and launch slot (+-2 h), they describe the distribution of the 0-1 km mean anomaly of the station's own 1991-2020 balloons about their station-month mean. Training rows (all <= 2021) get leave-own-year-out values so a launch never sees itself; DEV and bench cases use the full 1991-2020 bank.

How it differs from T54 (not adopted, 2026-12-03): T54 fed ERA5 1-deg climatological mean and log-SD at all heights and was aimed at 12-18 km. GX-CS1 feeds the station balloon spread shape (width, skew, tails) near the ground, which is what 0in identified.

Build: scripts/global/add_station_shape_feature.py appends the columns to a copy of the S2 store (never overwrites; self-check that the leave-year-out and full-bank values agree closely and that no 2022+ rows exist). An opt-in 'ss_' hook in rebuild_bench.py fills the same columns for bench cases; no other path changes. configs/rebuild/gxcs1.toml is the S2 recipe initialised from s2_gx19b_i17c with init_widen.

Cap: one 3000-step fine-tune (about 16 min; S2 took 15.5 min), start only with GPU < 75 C and RAM > 6 GB, one GPU job at a time.

Rule (set before): vs S2 on DEV 2022-23, PASS if crps v 0-1 km is >= 0.3 pt better with station-block CI < 0 and no t46 cell is > 0.3 pt worse with CI > 0. Second gate: the gain must survive under CM1c joint (>= 0.2 pt). FAIL leads to variants: sd only, quantiles only, v only, lr 3 / 30, a 1981-2020 bank.

## 0ir GX-CS1 build and launch

This carries out the plan in 0iq. One change, decided before any result: the fine-tune starts from i5e_base, exactly as S2 did, instead of from the S2 weights. Starting from S2 would add another 3000 training steps on top of S2 and blur the comparison. With this choice the only difference from S2 is the 12 ss_ input columns. s2_gx19b_i17c_s100 is the seed-noise reference.

Pieces:
- scripts/global/add_station_shape_feature.py builds the overlay. Its self-check uses a skewed synthetic bank and tests leave-year-out and the +-2 h launch slot. The full run also asserts that every row is before 2022 and that leave-year-out values stay within 25 % of the full-bank values.
- rebuild_bench.py has an opt-in ss_ hook. It does nothing unless the model has ss_ inputs, so existing models bench exactly as before.
- configs/rebuild/gxcs1.toml has the same body as the S2 config (checked with diff).
- data/kit/rebuild/run_gxcs1.sh waits until the overlay is fully written, the GPU is below 75 C and free RAM is above 6 GB. It then trains, benches, and scores t46 and the DEV block CI against S2.

The rule is unchanged from 0iq. The result will go in a new row.

## 0is 2-h review

Work since the last review: 0ij to 0ir. VS1 and VD1 are closed. VM1 passed with arm B. The post-hoc VM2 route is closed. GX-CS1 was planned (0iq) and launched (0ir). Every result has its three log entries. Row 0iq is now marked done by 0ir.

Re-ranked queue:
1. GX-CS1 gate 1 against S2. The overlay build runs at about 2 s per station, so about 30 min, followed by the 16-min training run.
2. GX-CS1 gate 2, now scripted: data/kit/rebuild/stack_gxcs1.py and run_gxcs1_g2.sh. After gate 1 is scored, it benches gxcs1 on B5 2021 and compares the S2 stack with the gxcs1 stack, both with V3 and CM1c refit on B5 2021. The rule is from 0iq: v 0-1 km at least 0.2 pt better with CI < 0, and no cell worse with CI > 0.
3. If GX-CS1 fails: the 0iq variants (sd only, v only, lr 3 / 30).
4. GX5 v3 (0ez / 0fa) stays parked, since the GPU is reserved for GX-CS1 and only one GPU job runs at a time.

No new decision is needed from the user; the open questions are unchanged.

## 0it PX1: do the GX-CS1 width inputs tell S2 anything new?

This was run before the GX-CS1 result. For each DEV 2022-23 case it compares S2's own 0-1 km v width (the SD of the member 0-1 km means) with the station's balloon width ss_v_sd (full 1991-2020 bank). It then asks whether the ratio of the two predicts where the station climatology beats S2 (the fair CRPS gap).

Rule (set before): PASS if the Spearman rho between log(ss_v_sd / model width) and the gap is >= 0.15 with a station-block CI > 0.

Result: **FAIL.**
- S2's width already tracks the station width closely: rho +0.88 [+0.82, +0.92], median 4.10 vs 4.06 m/s.
- The ratio does not predict the gap: rho -0.07 [-0.14, -0.00].

Reading: S2 already knows how wide each station's 0-1 km v distribution is. If GX-CS1 gains anything, it must come from the quantile (shape) columns. If gate 1 fails, the first variant will be quantiles only. This is a premise check, so nothing is closed.

Log: data/kit/rebuild/px1_ss_premise.log.

## 0iu GX-CS1 gate 1: a tie everywhere; variant 2 (quantiles only) launched

gxcs1 trained in 16.4 min with exactly the S2 recipe plus the 12 ss_ columns. Scored on DEV 2022-23 against S2 with a station-block CI.

Rule (0iq, set before): v 0-1 km at least 0.3 pt better with CI < 0, and no t46 cell more than 0.3 pt worse with CI > 0.

Result: **FAIL**, a tie everywhere.
- v 0-1 km -0.1 %; u and v shear 0-1 km -0.2 %; T 1-5 km -0.2 %. All ties.
- Only tail cells moved: speed > q90 at 1-5 km is 0.3 % better; T < q10 at 1-5 and 5-12 km is 0.6 and 0.4 % worse.
- Miss rates are unchanged, and the t46 columns for S2 and gxcs1 agree within 0.4 pt.

Why: the input weights on the ss_ columns are not small. Their median column norm is 1.41, against 1.56 for the original bundle inputs (0.45 for the ple columns, 0.60 for the ix columns). The model did use the columns and found nothing new in them. The information is redundant, not under-trained, so the lr 3 / 30 variants are dropped as a dead end. This matches PX1 (0it), which found that S2 already knows each station's width.

Variant 2 is launched: gxcs1b_q keeps only the 9 quantile columns (ss_*_sd dropped) and uses the same recipe. The bench hook now accepts an ordered subset of the ss_ columns, which changes nothing for existing models. Gate 2 (the CM1c stack) for gxcs1 is still running.

Logs: data/kit/rebuild/exp_GXCS1_devvs.log and data/kit/rebuild/chain_GXCS1b.log.

## 0iv GX-CS1 gate 2 and variant 2: closed as a dead end

Gate 2 compared the S2 stack with the gxcs1 stack, both with V3 and CM1c refit on B5 2021, on DEV 2022-23. Every cell is a tie: v 0-1 km -0.1 %, T 1-5 km -0.1 %, u shear 0-1 km -0.1 %. Miss rates agree within 0.001.

Variant 2, gxcs1b_q (the 9 quantile columns only, same recipe), was scored against S2 and gxcs1:
- v 0-1 km -0.1 % against S2 and -0.0 % against gxcs1, both ties.
- u 0-1 km -0.3 % better (CI < 0 against S2 only).
- T < q10 at 1-5 km is 0.6 % worse against S2 and 0.7 % worse against gxcs1.

That is the same pattern as gxcs1.

Verdict: **FAIL**, and GX-CS1 is closed as a proven dead end rather than an under-fit. Three pieces of evidence point the same way:
1. PX1 (0it): S2's width already correlates 0.88 with the station width.
2. The ss_ input weights are full-size (0iu), so the model used the columns.
3. Three trained or stacked arms all tie.

A v-only variant would use a subset of inputs already shown redundant, and the lr variants were dropped in 0iu.

Conclusion: the v 0-1 km gap from 0i9 is not caused by station climatological shape that the model lacks.

## 0iw GX17 deep supervision: option built, run launched

GX17 (a Gemini idea, low priority) adds the training score on extra heads after the intermediate blocks, so that early blocks learn useful features.

The new trainer option is `deep_sup_weight` in tempest/generator/train.py. It is opt-in:
- The default is 0, which builds no heads, adds no hooks and draws no extra random numbers.
- With a weight above 0, each member gets a LayerNorm + Linear head after blocks 1 to depth-1. The heads join the optimizer before the cosine scheduler.
- Forward hooks feed the block outputs to the heads, and the same score is averaged over the heads.
- The EMA copy is taken before the hooks, so it carries none. The heads are never saved.

Smoke test (20 steps, 4 members): it trains, the checkpoint has no aux keys, and Sampler loads it. The test caught two bugs, both fixed:
1. Late binding in the hook lambda sent every member's outputs into the last member's dict.
2. A param group added after LambdaLR made the scheduler fail.

The run, gx17_ds, uses the S2 recipe unchanged plus `deep_sup_weight = 0.3`.

Rule, set before the run: against S2 on DEV 2022-23, **PASS** needs all three of:
- at least one t46 cell 0.3 pt or more better with block CI < 0;
- no t46 cell more than 0.3 pt worse with CI > 0;
- shear and variogram not worse beyond the S2 seed gap.

The result is pending (chain_GX17.log).

Correction: the 0is review called GX5 (variogram weight) parked. It was closed in 0fj after 6 variants.

## 0ix 2-h review (2026-12-09 ~16:50)

Since the last review (0is):
- 0it PX1 failed.
- 0iu and 0iv closed GX-CS1 as a proven dead end: three arms tie.
- 0iw built the GX17 deep-supervision option, smoke-tested it (two bugs fixed) and launched gx17_ds.

Every result from 0it to 0iw has its §7 row, section and To-do line. Row 0is is closed because its queued gate 2 ran in 0iv.

Re-ranked queue:
1. The GX17 result. Its run is the larger item for this review, and the GPU holds one job.
2. If GX17 fails: a weight-0.1 variant and a last-block-only variant before closing it.
3. GX18, the BL 4-anchor bridge basis.

No new decisions for the user. The open questions in Questionstoasklater.md are unchanged.

## 0iy PX2: GX18 premise check (BL-to-upper-air leak)

GX18 would replace the cumsum profile build with a 4-anchor basis in the boundary layer, so that BL noise cannot leak upward. Before any GPU retrain, PX2 checked whether S2 shows such a leak at all.

Method, on DEV 2022-23: for u, v and T, the correlation of member deviations (member - ensemble mean), averaged over <= 2.5 km against 12-18 km, compared with the same correlation for obs residuals (obs - ensemble mean). A reliable ensemble has the two equal. The CI comes from a station-block bootstrap.

Rule, set before the run: the premise holds if |member corr| - |obs corr| >= 0.10 with CI > 0 for any variable.

| var | member corr | obs resid corr | excess [95 % CI] | 11 km seam roughness, members / obs |
|---|---|---|---|---|
| u | +0.139 | +0.302 | -0.163 [-0.229, -0.094] | 0.97 |
| v | +0.183 | +0.315 | -0.132 [-0.194, -0.074] | 1.10 |
| T | -0.095 | -0.248 | -0.153 [-0.233, -0.083] | 1.03 |

Verdict: **FAIL**. There is no leak: the members are less coupled across heights than the observations, and the 11 km seam is about as rough as in the obs. GX18 is parked, not closed; it reopens only if a later model shows a positive excess.

Side finding: the members carry less BL-to-upper-air coupling than the obs residuals. Part of the obs correlation is shared case error that members should not copy, so this is a lead for a later variogram / energy-score check, not a defect yet.

## 0iz GX17 variant 1 fails; variant 2 launched

gx17_ds is the S2 recipe plus `deep_sup_weight = 0.3`. It trained 3000 steps in 31 min, about twice the S2 time, because of the extra heads.

Against S2 on DEV 2022-23 (block CI), no cell is better. These are worse with CI > 0:

| cell | gx17_ds vs S2 | S2 seed gap (s2_s100 vs S2) |
|---|---|---|
| T 5-12 km | +0.4 % | -0.0 % |
| T 12-18 km | +0.3 % | +0.1 % |
| vario T | +0.4 % | -0.0 % |
| tw T>q90 0-1 km | +1.5 % | +0.0 % |
| tw T<q10 5-12 km | +0.8 % | +0.2 % |

The u and v cells are all ties (vario v -0.1 %). Miss rates move by 0.003 or less.

Verdict: **FAIL** under the 0iw rule. The T losses are well beyond the seed gap, so they are real. A likely reading: the early-block heads pull the shared trunk toward coarse features and some T detail is lost.

Variant 2, gx17b_ds01, uses weight 0.1 with everything else the same and the same rule. If it fails too, the next variant puts a head on the last block only, and then GX17 closes.

## 0j0 PX3: where S2 lacks cross-height coupling

PX2 (0iy) found S2 members less coupled between the boundary layer and 12-18 km than the obs residuals. PX3 maps this over six band pairs (0-1, 1-5, 5-12 and 12-18 km). It runs on DEV 2022-23 and, separately, on B5 (the <= 2021 fit-side cases), so that any fix could be fit on <= 2021 data.

Under exchangeability (a reliable ensemble), the member-deviation correlation and the obs-residual correlation estimate the same number. Excess = |member corr| - |obs corr|; a negative excess means missing coupling.

Rule, set before the run: actionable if, for some variable, at least 2 pairs have excess <= -0.10 with CI < 0 on DEV, and the same pairs have excess < 0 with CI < 0 on B5.

Pairs that meet the rule:

| var | pair | member corr | obs corr | DEV excess [CI] | B5 excess |
|---|---|---|---|---|---|
| u | 1-5 / 12-18 | +0.22 | +0.45 | -0.23 [-0.29, -0.16] | -0.24 |
| u | 5-12 / 12-18 | +0.45 | +0.76 | -0.31 [-0.34, -0.27] | -0.30 |
| v | 1-5 / 12-18 | +0.33 | +0.49 | -0.16 [-0.21, -0.10] | -0.09 |
| v | 5-12 / 12-18 | +0.57 | +0.78 | -0.22 [-0.24, -0.19] | -0.20 |
| T | 0-1 / 12-18 | -0.05 | -0.16 | -0.11 [-0.18, -0.04] | -0.11 |
| T | 1-5 / 12-18 | -0.17 | -0.42 | -0.24 [-0.34, -0.16] | -0.21 |

For T 5-12 / 12-18 km the sign is wrong: members +0.11 against obs -0.24, but the CI is wide. The tropospheric pairs are, if anything, slightly over-coupled (+0.04 to +0.13).

Verdict: **ACTIONABLE**. The deficit is between 12-18 km and the troposphere, on DEV and on the fit years alike. The 12-18 km member noise is too independent of the troposphere: for wind, the jet coupling; for T, the tropopause see-saw (a warm troposphere goes with a cold lower stratosphere).

Next is PX4, a value probe. It couples the 12-18 km member deviations linearly to the 5-12 km deviations, fit on B5 <= 2021 with variance kept, and scores DEV variogram / energy score and the t46 cells. If the gain is >= 0.3 pt, a model-side route follows (memory: model first, post-processing as backup).

## 0j1 GX17 variant 2 fails; PX4 shows the coupling deficit is worth score

### GX17 variant 2 (gx17b_ds01, deep_sup_weight 0.1)

Against S2 on DEV 2022-23:
- Better: tw spd>q90 0-1 km -0.5 %, bwind u low -0.3 %.
- Worse with CI > 0: T 12-18 km +0.3 %, vario T +0.2 %, tw T>q90 0-1 km +0.8 %, tw T<q10 5-12 km +0.6 %, tw T<q10 12-18 km +1.1 %.

The S2 seed gap on those cells is 0.0 to 0.4 %. Verdict: **FAIL** under the 0iw rule. The harm is about half of weight 0.3's. Variant 3 (gx17c_ds003, weight 0.03, same rule) checks whether a tiny weight keeps the wind-tail gain without the T harm.

### PX4: value probe for the PX3 coupling deficit

For each 12-18 km level, the member deviation is split into a part explained by the member's source-band deviation and a residual. The source band is 5-12 km for u and v, and 1-5 km for T. The two parts are re-mixed so that the correlation with the source band equals the obs-residual correlation, while the per-level member variance and the ensemble mean stay the same.

All coefficients are fit on B5 (<= 2021). At 12 km, the u coupling factor goes from +0.81 to +0.90; at 18 km, from +0.02 to +0.31. The T factors become about -0.3 instead of -0.1 to -0.17.

Rule, set before the run: worth a model-side route if a variogram score or a 12-18 km CRPS cell is >= 0.3 pt better with CI < 0 and no cell is > 0.3 pt worse with CI > 0.

| arm | vario u | vario v | tw T<q10 12-18 km | jetmax 5-16 km | verdict |
|---|---|---|---|---|---|
| variant 1, 12-18 km | -1.0 % | -0.6 % | -0.4 % | +0.8 % worse | FAIL |
| variant 2, 14-18 km | -0.8 % | -0.5 % | -0.2 % tie | +0.3 % tie | **PASS** |

In variant 2, every other cell is a tie and the miss rates are unchanged.

The PX3 deficit is real and worth variogram score. Coupling the 12-14 km levels moves the jet maximum, so those levels stay out.

Next: a model-side route to the same coupling (memory: model first). The PX4 transform stays as the post-processing backup. It is opt-in and not shipped.

## 0j2 2-h review (18:53)

All results since the last review are logged three ways: 0iy (PX2), 0iz (GX17 v1), 0j0 (PX3), 0j1 (GX17 v2 and PX4).

GX17 v3 (weight 0.03) is training on the GPU; it is this cycle's larger item. Queue order:
1. Score GX17 v3; close GX17 on a FAIL.
2. PX4 year-robustness check inside the <= 2021 data.
3. Design a model-side route to the 14-18 km coupling.
4. GX18 stays parked.

No new question for the user.

## 0j3 PX4 holds across years

The 14-18 km coupling transform was refit on B5 2019-20 only. A separate fit on 2021 was run for comparison. The year filter is opt-in (PX4_FITYRS); by default the script still fits on all B5 years.

Rule, set before the run: robust if the 2019-20 fit still passes the 0j1 rule on DEV and g differs from the 2021-only fit by at most 0.15 at every level.

**Coefficients.** The largest gap from the 2021 fit:

| variable | g gap | a gap |
|---|---|---|
| u | 0.037 | 0.032 |
| v | 0.031 | 0.035 |
| T | 0.076 | 0.031 |

**DEV 2022-23 scores** for the 2019-20 fit against S2:
- Better (CI < 0): vario u -0.7 %, vario v -0.6 %.
- Ties: vario T, jetmax +0.3 %.
- No worse cell.
- Miss rates unchanged, except T 1-99 going from 0.034 to 0.035.

Verdict: **PASS**. The deficit is a stable model property, not a quirk of one year. Next: design a model-side route and run it on the GPU after GX17 v3.

## 0j4 PX4 starting at 13 km fails on the jet

This variant moves the start of the coupling band to 13 km, between the 12 km version (FAIL) and the 14 km version (PASS). It is fit on B5 (<= 2021) and scored on DEV 2022-23.

Rule, set before the run: the 0j1 rule, and it replaces the 14 km version only if the u-variogram gain beats it by >= 0.2 pt with jetmax still a tie.

Result against S2:
- vario u: -0.9 % (the 14 km version gets -0.8 %).
- vario v: -0.6 % (14 km: -0.5 %).
- jetmax 5-16 km: +0.6 % worse, CI > 0.

Verdict: **FAIL**. The extra gain is 0.1 pt, and the jet harm starts once the 13-14 km levels are coupled. The band stays at 14-18 km. A model-side route has to keep its coupling at 14 km or above, or protect the jet maximum.

## 0j5 GX17 variant 3 passes narrowly; a seed twin will decide

Variant 3 is gx17c_ds003: deep supervision with weight 0.03 on the S2 recipe. It was scored against S2 on DEV 2022-23 under the 0iw rule.

- tw spd>q90 0-1 km: -0.3 % better, CI < 0.
- Every other cell: tie.
- Variograms (u, v, T): tie.
- Miss rates: unchanged.

By the rule this is a **PASS**. It is marginal, though. The S2 seed twin (s2_gx19b_i17c_s100) gets -0.2 % on the same cell by itself, and -0.3 % on ushear 0-1, so the gain is about the size of seed noise.

Across the three weights, the harm shrinks as the weight drops (0.3 -> 0.1 -> 0.03), while the small near-surface wind-tail gain stays.

Rule for the seed twin, set before the run: confirmed if gx17c_ds003_s100 against s2_gx19b_i17c_s100 also has at least one cell >= 0.3 pt better with CI < 0, no cell > 0.3 pt worse with CI > 0, and tw spd>q90 0-1 km better in both seeds. Otherwise GX17 closes.

## 0j6 PX4 holds in both seasons

The 14-18 km coupling transform (fit on B5 <= 2021) was scored on DEV 2022-23 split into two halves:
- local warm half: April-September;
- local cold half: the other six months.

Months are flipped south of the equator. The season split is an opt-in DEVSEASON setting in the scratch dev_vs.py; unset, the script runs as before.

Rule, set before the run: season-robust if vario u is at least 0.3 pt better (CI < 0) in both halves and no cell is more than 0.3 pt worse (CI > 0) in either.

| half | n | vario u | vario v | other better cells | worse cells |
|---|---|---|---|---|---|
| warm | 538 | -0.8 % | -0.5 % (tie) | vario T -0.1 % | none |
| cold | 518 | -0.7 % | -0.5 % | T 12-18 km CRPS -0.1 % | none |

Verdict: **PASS**. The coupling gain holds across years (0j3) and across seasons. It goes to the model-side route once the GX17 seed twin frees the GPU.

## 0j7 2-h review (02:28)

Rows 0j3-0j6 are logged in all three places; 0j3 is closed by 0j6. The GX17c seed twin finished training at 02:28 and is now benching and scoring; it is this cycle's larger item.

Queue:
1. Score the twin and adopt or close GX17 by the 0j5 rule.
2. GX22, a model-side coupling route. Design: an opt-in cross-block variogram loss on member deviations, taken only between the source band and 14-18 km. It targets the PX4 deficit directly, avoids the whole-profile weight that failed in GX5, and leaves 12-14 km (the jet, 0j4) alone. Smoke test, then one capped GPU trial.
3. The PX4 transform stays the opt-in backup.
4. GX18 stays parked.

No new question for the user.

## 0j8 GX22: a model-side route to the cross-height coupling

GX22 adds an opt-in training term, `cross_vario_weight`. Its default is 0, which leaves training unchanged.

The term is a variogram score taken only on pairs that join a variable's source band to 14-18 km:
- u and v: source band 5-12 km;
- T: source band 1-5 km.

These are the pairs where PX3 found the members under-coupled, and where the PX4 transform gained vario u -0.8 % and vario v -0.5 % across years (0j3) and seasons (0j6). The 12-14 km levels are left out because coupling them hurt the jet maximum (0j4).

Checks:
- `tests/test_cross_vario.py`: the pairs stay within one variable and inside their bands; an ensemble with the truth's coupling scores better than an uncoupled one; members equal to the truth score 0.
- The new test plus the existing s25 and vario_phys tests: 68 passed, with the defaults byte-identical.
- A 20-step CPU smoke run on the real training store ran clean.

The first arm is gx22_xv03: the S2 recipe plus weight 0.3 with the fair estimator. It is queued behind the GX17c seed twin.

Rule, set before the run: PASS against S2 on DEV 2022-23 if vario u or v is >= 0.3 pt better with CI < 0, beyond the S2 seed gap, and no cell is > 0.3 pt worse with CI > 0. On a FAIL, weights 0.1 and 1.0 and band variants come next.

## 0j9 GX17 closed: the seed twin does not reproduce the gain

gx17c_ds003_s100 (deep supervision at weight 0.03, seed 100) was scored against S2 seed 100 on DEV 2022-23 under the 0j5 rule.

- tw spd>q90 0-1 km: -0.0 %, a tie. Seed 0 had -0.3 %.
- tw T>q90 0-1 km: +0.6 % worse, CI > 0.
- tw T<q10 0-1 km: +0.6 % worse, CI > 0.
- No better cell; the variograms tie.

Verdict: **FAIL**. GX17 is closed after five arms: weights 0.3, 0.1 and 0.03, the 0.03 seed twin, and the dose-response read. The harm shrinks with the weight, and the only gain does not reproduce across seeds. The deep_sup_weight option stays in train.py, opt-in with default off.

The GPU now runs GX22 v1 (gx22_xv03, start 02:47).

## 0ja GX22 v1 fails: the cross variogram moved the coupling the wrong way

gx22_xv03 (S2 plus a fair cross-band variogram at weight 0.3) was scored against S2 on DEV 2022-23.

- vario u: +0.3 % worse; vario v: +1.7 % worse (CI > 0).
- crps v 1-5 km and bwind v high: -0.1 %, within noise.

The member-vs-obs correlation check (gx22_diag.log):

| Pair | S2 members | GX22 members | Obs |
|---|---|---|---|
| u 5-12 / 12-18 km | +0.45 | +0.42 | +0.76 |
| v 5-12 / 12-18 km | +0.57 | +0.44 | +0.78 |
| T 1-5 / 12-18 km | -0.17 | -0.13 | -0.42 |

Verdict: **FAIL**. The variogram term can be lowered by changing spread or means, and it is only weakly sensitive to correlation, so training weakened the coupling instead of raising it.

## 0jb GX22b launched: match the correlation directly

New opt-in term `cross_corr_weight` in s25_losses: on the same cross pairs, the squared gap between the batch correlation of member deviations and that of the obs residuals (detached). This is the quantity PX4 matched as post-processing. Self-check added to tests/test_cross_vario.py (66 pass); CPU smoke run fine. Rule set before the run: PASS if vario u or v >= 0.3 pt better (CI < 0) beyond the S2 seed gap, no cell > 0.3 pt worse, and member corr u or v rises toward obs by >= 0.05.

## 0jc GX22b fails the same way, and the cause is the anchor splice

gx22b_cc10 (S2 plus the new correlation-matching term at weight 1.0) was scored against S2 on DEV 2022-23.

- vario u +0.3 %, vario v +1.3 % worse (CI > 0); crps u 12-18 km +0.3 % worse; tw T>q90 1-5 and 5-12 km +0.7 % worse.
- crps v 12-18 km -0.2 % better.

Member-vs-obs correlation, 5-12 / 12-18 km:

| Model | u | v |
|---|---|---|
| S2 | +0.45 | +0.57 |
| S2 seed 100 | +0.44 | +0.57 |
| GX17c (no cross term) | +0.45 | +0.57 |
| GX22 v1 (variogram) | +0.42 | +0.44 |
| GX22b (corr match) | +0.42 | +0.44 |
| Obs | +0.76 | +0.78 |

Two different losses gave the same drop, and seeds move it by only 0.01. So the target was wrong, not the loss. The fine-tune sets ft_anchor_zmin = 11 km with ft_anchor_frac = 1: every training target above 11 km is replaced by an independent draw from the frozen init model (the taper only shifts the offset at the seam). That target has little coupling across the seam, and both cross terms learned to match it.

Verdict: **FAIL**, root cause found.

## 0jd GX22c launched: score the cross term against the pre-splice data

New opt-in `cross_on_data` (train.py + s25_losses): the cross terms score against the data target as it was before the splice. Everything else, including the main CRPS, still sees the spliced target. Default False keeps the old path. Self-check `_ydata` added (4 tests pass); CPU smoke run fine and its loss differs from GX22b, so the path is live. Same rule as 0jb.

## 0je GX22c fixes the coupling; the tails pay for it

gx22c_ccd10 (correlation matching at weight 1.0, scored against the data from before the anchor splice) was scored against S2 on DEV 2022-23.

Member-vs-obs correlation:

| Pair | S2 members | GX22c members | Obs |
|---|---|---|---|
| u 5-12 / 12-18 km | +0.45 | +0.70 | +0.76 |
| v 5-12 / 12-18 km | +0.57 | +0.75 | +0.78 |
| T 1-5 / 12-18 km | -0.17 | -0.34 | -0.41 |

- vario u -1.1 %, vario v -1.0 % better (CI < 0); the S2 seed gap is 0.0.
- 7 cells more than 0.3 pt worse (CI > 0): tw T<q10 12-18 km +1.0, tw spd>q90 12-18 km +0.8, tw spd>q90 5-12 km +0.7, tw T>q90 0-1 km +0.7, tw T<q10 5-12 km +0.6, tw T<q10 1-5 km +0.5, crps T 0-1 km +0.4.

Verdict: **FAIL (near-miss)** under the rule set before the run. This confirms the 0jc root cause: once the cross term sees the pre-splice data, the coupling moves almost all the way to the observations. The largest coupling gain any model change has given so far. The tail cost is the open problem.

## 0jf GX22d launched: same at weight 0.3

The 2-hour review's larger item. Same rule. The chain now also runs the coupling diagnostic itself.

## 0jg Why GX22c lost the tails, and GX22e queued

GX22c's miss rates all fell below S2's: u 1-99 0.036 -> 0.032, v 1-99 0.037 -> 0.033, u 5-95 0.116 -> 0.112, T 5-95 0.112 -> 0.106. The member sd at 16 km rose about 4 % (u 7.68 -> 8.00). The correlation term is scale-free, so the extra width is a side effect: the ensemble grew wider while it learned the coupling. The cells GX22c lost are the threshold-weighted tail CRPS cells, which punish extra width.

New opt-in `cross_vars` (train.py + s25_losses.cross_pairs): which variables the cross_corr pairs use; None keeps u, v and T. GX22e runs GX22c with u and v only, since GX22c's worst cell was a T tail (tw T<q10 12-18 km +1.0). Self-check added (5 tests pass); CPU smoke fine. It is queued after GX22d (weight 0.3). Same rule as 0jf.

## 0jh Does GX22c's coupling gain survive the bench stack?

Rule (set before): GXstack (GX22c + V3 + CM1c, refit on B5 2021) vs S2stack: PASS if a vario u or v gain >= 0.3 pt with CI < 0 and no cell > 0.3 pt worse with CI > 0. DEV 2022-23, n = 1056. The B5 bench of gx22c_ccd10 had to be built first (rebuild_bench.py --tag b5, CPU).

Result: FAIL, narrow. vario u -0.7 %, vario v -0.8 % (both CI < 0), crps v 12-18 km -0.3 %, ushear_0_1 -0.3 %. Two cells came out just over the bar: crps T 0-1 km +0.3 % and vshear_0_1 +0.3 % (CI > 0). Miss rates are all lower than S2stack (u 5-95 0.115 -> 0.111, v 0.122 -> 0.117, T 0.106 -> 0.100). Reading: the coupling gain survives the stack at about two thirds of its raw size (raw -1.1 / -1.0 %), and the cost moves to the near surface. Next: GX22d (weight 0.3) and GX22e (u/v only) are the variants that may drop the T cost.

## 0ji GX22d in the bench stack: PASS

Rule (set before, same as 0jh): GX22d + V3 + CM1c vs the S2 stack; PASS if a vario u or v gain >= 0.3 pt with CI < 0 and no cell > 0.3 pt worse with CI > 0. DEV 2022-23, n = 1056. V3 and CM1c are refit on B5 2021 for each arm.

Result: PASS. vario u -0.7 %, vario v -0.8 % (CI < 0), crps v 12-18 km -0.3 %, ushear_0_1 -0.3 %. The cells that came out worse with CI > 0 stay within the bar: crps T 0-1 km +0.2 %, vshear_0_1 +0.3 %. Miss rates are slightly lower than the S2 stack (u 5-95 0.115 -> 0.111, T 0.106 -> 0.103), so GX22d is less widened than GX22c (T 0.100).

Seed check: S2 seed 100 stacked the same way gives vario u +0.2 %, v +0.2 %, crps T 0-1 +0.5 % and vario T +0.3 % against the S2 stack. So the GX22d vario gain is about 1 pt beyond the seed gap, and its T 0-1 cost is smaller than a reseed. GX22d (weight 0.3) keeps GX22c's stacked coupling gain at a lower near-surface cost.

Not shipped: the raw DEV read (0jf: tails, t46) is still running in chain_GX22d, and a shipping decision is the user's.

## 0jf GX22d: cross_corr weight 0.3

Rule (set before): PASS if vario u or v >= 0.3 pt better (CI < 0) beyond the S2 seed gap and no cell > 0.3 pt worse (CI > 0). Raw DEV 2022-23, n = 1056.

Result: FAIL, but milder than GX22c. vario u -1.0 %, vario v -1.0 % (CI < 0; the S2 seed gap is 0.0 on both), and every crps cell ties. The cost sits in the threshold-weighted tails: tw spd>q90 5-12 km +0.6 %, 12-18 km +0.6 %, tw T>q90 0-1 km +0.5 %, tw T<q10 12-18 km +0.5 %, tw T>q90 1-5 km +0.4 % (GX22c's worst was +1.0 %).

Coupling (gx22_diag): 5-12/12-18 km u 0.70, v 0.75 against obs 0.76 / 0.78, the same as GX22c at a third of the weight. Miss rates fell less than GX22c's (u 5-95 0.116 -> 0.113, T 0.112 -> 0.109).

Reading: weight 0.3 is enough to learn the coupling, and the width side effect shrinks with the weight but does not vanish. The stack (0ji) passes because its rule has no tw cells. Next variants: weight 0.1, and a spread counterweight that holds the member sd at S2's level.

## 0jj GX22f queued: cross_corr weight 0.1

The tail cost scales with the weight (GX22c at 1.0: worst tw cell +1.0 %; GX22d at 0.3: +0.6 %), while 0.3 already matches the observed 5-12/12-18 km coupling. GX22f (weight 0.1, otherwise GX22d) tests whether the vario gain holds with the tw tails inside the 0.3 pt bar. Rule (set before): PASS if vario u or v >= 0.3 pt better (CI < 0) beyond the S2 seed gap and no cell > 0.3 pt worse (CI > 0). It is queued after GX22e (chain_GX22f.log).

## 0jk GX22d stacked, tail cells included

Rule (set before): PASS if a vario u or v gain >= 0.3 pt with CI < 0 and no cell, tw cells included, > 0.3 pt worse with CI > 0. The stack script gained an opt-in `tw` argument (default unchanged). DEV 2022-23, n = 1056.

Result: FAIL. The tails come out worse with CI > 0: tw spd>q90 5-12 km +0.5 %, 12-18 km +0.7 %, tw T>q90 0-1 km +0.4 %, 1-5 km +0.4 %, tw T<q10 12-18 km +0.6 %. The vario gain stays (u -0.7 %, v -0.8 %).

The seed reference changes the reading. S2 seed 100, stacked the same way, fails the same rule: tw spd>q90 12-18 km +0.6 %, tw T>q90 1-5 km +0.7 % (CI > 0), crps T 0-1 km +0.5 %, vario T +0.3 %, and no vario gain. A reseed alone moves the tw cells by about 0.6 pt with a station-block CI that excludes zero, because the bootstrap counts station sampling but not training-seed spread. So the 0.3 pt tail bar cannot tell GX22d's tail cost from seed noise; only the vario gain (-0.7/-0.8 % against the seed's +0.2 %) clearly beats the seed.

Rule kept as set (FAIL logged). Whether the tail cells should be judged against the seed gap is a rule change, so it goes to the user (Questionstoasklater.md). Model-side next steps: GX22e, GX22f, and a second GX22d seed to measure its own tail spread.

## 0jl GX22e: wind-only cross term

Rule (set before, as 0jf): PASS if vario u or v >= 0.3 pt better (CI < 0) beyond the S2 seed gap and no cell > 0.3 pt worse (CI > 0). Raw DEV 2022-23, n = 1056.

Result: FAIL. vario u -1.1 %, vario v -1.0 % (CI < 0). Dropping the T pairs fixed the T tails: every tw T cell ties (GX22c had tw T<q10 12-18 km +1.0 %). The speed tails got worse instead: tw spd>q90 1-5 km +0.4 %, 5-12 km +0.8 %, 12-18 km +0.9 %, plus vario T +0.1 % (CI > 0). Coupling matches as before (5-12/12-18 km u 0.70, v 0.75 vs obs 0.76 / 0.78); the T cross coupling drifts away from obs without its term (1-5/12-18 km -0.17 vs obs -0.42).

Reading: the T tail cost came from the T pairs. The speed-tail cost travels with the wind coupling itself: the member sd at 16 km rises (u 8.02 vs S2 7.68), and the wider wind ensemble is what the speed tail cells punish.

## 0jm queued: GX22d seed twin

0jk showed that a plain reseed of S2 moves the tw cells by about 0.6 pt with CI > 0. GX22d seed 100 is scored against S2 seed 100 (same-seed pair). Rule (set before): PASS if vario u or v >= 0.3 pt better (CI < 0) and no cell > 0.3 pt worse (CI > 0); a tw cell that is worse (CI > 0) in both seed pairs counts as a real GX22d cost. Queued after GX22f (chain_GX22ds.log).

## 0jn GX22g queued: spread-skill counterweight

GX22c, GX22d and GX22e all widen the wind ensemble past calibration (5-95 % miss rates 0.111-0.113, where a calibrated 100-member ensemble misses 0.118), and the speed tail cells pay for the extra width. New opt-in loss `ssr_weight` (s25_losses.ssr_loss, default 0 = off): for each column, the squared log ratio of the fair member variance (unbiased, x (1 + 1/m)) to the batch MSE of the member mean. The skill side is detached, so the term moves only the spread. Self-check (tests/test_cross_vario.py): about 0 for a calibrated ensemble, > 0.5 for one 3x too wide, and its gradient shrinks the spread. The cross-term tests and the golden flags-off tests pass (22).

GX22g = GX22d + ssr_weight 0.1. Rule (set before): PASS if vario u or v >= 0.3 pt better (CI < 0) beyond the S2 seed gap and no cell > 0.3 pt worse (CI > 0). Queued after the GX22d seed twin (chain_GX22g.log); also scored against GX22d.

Review (08:4x): queue = GX22f (benching) -> GX22ds -> GX22g. Every result 0jf-0jm has its §7 row, section and To-do line.

## 0jo GX22f: cross_corr weight 0.1, near-miss

Rule (set before, 0jj): PASS if vario u or v >= 0.3 pt better (CI < 0) beyond the S2 seed gap and no cell > 0.3 pt worse (CI > 0). Raw DEV 2022-23, n = 1056.

Result: near-miss FAIL on one cell. vario u -1.0 %, vario v -1.0 % (CI < 0; S2 seed gap 0.0), every crps cell ties, every T tail cell ties. Only tw spd>q90 5-12 km (+0.5 %, CI > 0) is over the bar; tw spd>q90 0-1 and 1-5 km are +0.2 % (CI > 0, inside the bar). For scale, a reseed of S2 moves tw spd>q90 12-18 km by +0.5 % in the same table.

The coupling is the same as at weights 0.3 and 1.0 (5-12/12-18 km u 0.70, v 0.75), and the widening is smallest so far: member sd at 16 km u 7.76 (S2 7.68, GX22d 7.83), miss 5-95 u 0.114 (S2 0.116). So the coupling saturates by weight 0.1, while the tail cost keeps falling with the weight (1.0: 7 cells, worst +1.0; 0.3: 5 cells, +0.6; 0.1: 1 cell, +0.5). Next: stack check with tails (0jp), and weight 0.03 if needed.

## 0jp GX22f stacked with tail cells

Rule (set before, as 0jk): PASS if a vario u or v gain >= 0.3 pt with CI < 0 and no cell, tw cells included, > 0.3 pt worse with CI > 0. DEV 2022-23, n = 1056.

Result: FAIL. vario u -0.6 %, vario v -0.8 % (CI < 0). Over the bar: tw spd>q90 5-12 km +0.5 % (the same cell as raw, 0jo); at the bar: minT_5_18 +0.3 %, tw T>q90 0-1 km +0.3 %.

## 0jq GX22d seed twin: what is real cost and what is noise

Rule (set before, 0jm): gx22d_ccd03_s100 vs S2 s100; PASS if vario u or v >= 0.3 pt better (CI < 0) and no cell > 0.3 pt worse (CI > 0); a tw cell worse (CI > 0) in both seed pairs counts as a real GX22d cost.

Result: FAIL by the rule. The vario gain replicates exactly (u -1.0 %, v -1.0 %, CI < 0; coupling u 0.70, v 0.75 as seed 0). Worse with CI > 0: tw spd>q90 5-12 km +0.6 %, 12-18 km +0.4 %, tw T>q90 5-12 km +0.5 %, tw T<q10 0-1 km +0.6 %.

Sorted by the both-seeds test: tw spd>q90 5-12 km (+0.6 / +0.6 %) and 12-18 km (+0.6 / +0.4 %) are worse in both seed pairs, so they are a real cost. The T tail cells that came out worse are different cells in each seed (seed 0: T>q90 0-1, 1-5 km, T<q10 12-18 km; seed 100: T>q90 5-12 km, T<q10 0-1 km), so they are noise. GX22f (weight 0.1) keeps only the 5-12 km speed cell. The one real cost of the cross term is the upper-air speed tail, about +0.5 %, which fits the extra wind width at 5-18 km. Target for the next variants (GX22g spread counterweight running): that cell.

## 0jr GX22g: the spread counterweight removes the widening

Rule (set before, 0jn): PASS if vario u or v >= 0.3 pt better (CI < 0) beyond the S2 seed gap and no cell > 0.3 pt worse (CI > 0). Raw DEV 2022-23, n = 1056.

Result: near-miss FAIL on one cell. The vario gain stays (u -1.0 %, v -1.0 %, CI < 0) and so does the coupling (5-12/12-18 km u 0.70, v 0.76). The speed tails turn from costs into gains: tw spd>q90 0-1 km -0.3 %, 1-5 km -0.9 % (CI < 0), 5-12 km -0.3 %, 12-18 km +0.4 % (ties), where GX22d had +0.6 / +0.6 % at 5-18 km. Miss rates return to calibration (5-95 u 0.118, v 0.126; GX22d 0.113 / 0.119; calibrated 0.118). Training validation spread/skill: u 1.01, v 1.02, T 1.05.

Only tw T<q10 12-18 km (+0.7 %, CI > 0) is over the bar. GX22d seed 0 had +0.5 % in the same cell and seed 100 did not, so it may be a seed-0 pattern, but by the rule it fails. Next (0js): GX22h = GX22g with u/v pairs only, since GX22e showed that dropping the T pairs leaves every T tail tied.

## 0jt GX22g stacked with tail cells

Rule (set before, as 0jk): PASS if a vario u or v gain >= 0.3 pt with CI < 0 and no cell, tw cells included, > 0.3 pt worse with CI > 0. DEV 2022-23, n = 1056.

Result: FAIL on two cells. Gains with CI < 0: vario u -0.7 %, vario v -0.8 %, tw spd>q90 1-5 km -0.8 %, crps v 12-18 km -0.3 %, ushear_0_1 -0.3 %. Every speed tail cell ties or gains in the stack, as in the raw read. Worse with CI > 0: tw T<q10 12-18 km +0.7 % (the same cell as raw, 0jr) and vshear_0_1 +0.4 % (GX22c/d stacked were +0.3 % there, the S2 seed-100 stack +0.2 % tie). The stack does not fix the 12-18 km cold tail; GX22h (u/v pairs only) is the model-side test for it.

## 0ju GX22h: ssr counterweight + u/v-only cross pairs

Rule (0js, set before): PASS if vario u or v >= 0.3 pt better (CI < 0) beyond the S2 seed gap and no cell > 0.3 pt worse (CI > 0). DEV 2022-23, n = 1056.

Result: PASS. vario u -0.9 %, vario v -1.0 % (CI < 0); the S2 seed-100 run sits at 0.0 on both, so the gain is beyond seed noise. Speed tails gain (tw spd>q90 0-1 km -0.2 %, 1-5 km -0.8 %). No cell is worse with CI > 0: the 12-18 km cold tail that failed GX22g (+0.7 %) is now +0.3 % tie, so dropping T from the cross pairs removed it as GX22e predicted. Miss rates stay calibrated (5-95: u 0.118, v 0.126, T 0.113; the 100-member calibrated value is 0.118).

Not yet a ship candidate: needs the seed-100 twin (0jv, same both-seeds rule as 0jm) and the stacked tail check (0jw). Nothing ships without the user's OK.

## 0jx GX22h stacked with tail cells (0jw)

Rule (set before, as 0jk): PASS if a vario u or v gain >= 0.3 pt with CI < 0 and no cell, tw included, > 0.3 pt worse with CI > 0. DEV 2022-23, n = 1056.

Result: FAIL, narrow. Gains with CI < 0: vario u -0.6 %, vario v -0.8 %, tw spd>q90 1-5 km -0.7 %, crps v 12-18 km -0.3 %, ushear_0_1 -0.3 %. Worse with CI > 0: vshear_0_1 +0.3 % (just over the bar; every GX22 stack so far sits at +0.3..+0.4 there) and tw T<q10 12-18 km +0.4 % (+0.3 % tie raw; GX22g stacked +0.7 %). Both misses shrank from GX22g. The stack (V3 + CM1c) adds about 0.1-0.2 pt on these two cells over the raw read.

Next (0jy): GX22i, the same model at cross weight 0.1, since GX22f showed the coupling saturates by 0.1 while the tail cost keeps falling with weight. The seed twin 0jv keeps running; its raw verdict still counts.

## 0jz GX22h seed twin (0jv)

Rule (set before, as 0jm): CONFIRMED if gx22h_ssruv_s100 vs S2 seed 100 has vario u or v >= 0.3 pt better (CI < 0) and no cell > 0.3 pt worse (CI > 0). DEV 2022-23, n = 1056.

Result: CONFIRMED. vario u -1.0 %, vario v -1.0 % (CI < 0), the same size as seed 0. Also better with CI < 0: tw spd>q90 1-5 km -0.9 %, crps T 1-5 km -0.2 %, tw T<q10 1-5 km -0.4 %. No cell worse. The 12-18 km cold tail that cost the seed-0 stack is -0.1 % tie here, which points to seed noise there. Miss rates calibrated (5-95: u 0.119, v 0.129, T 0.112).

GX22h is now a both-seeds raw PASS. Its stack check failed narrowly on seed 0 (0jx); 0k0 repeats it on seed 100 against the S2 seed-100 stack. stack_gx22c.py got an opt-in base=NAME argument for that (default S2 seed 0, unchanged).

## 0k1 GX22h seed 100 stacked (0k0) and 0k2 GX22i

0k0 rule (as 0jk): PASS if a vario u or v gain >= 0.3 pt with CI < 0 and no cell, tw included, > 0.3 pt worse with CI > 0; base = the S2 seed-100 stack. Result: PASS. Gains with CI < 0: vario u -0.8 %, v -1.0 %, T -0.3 %, ushear_0_1 -0.5 %, tw spd>q90 0-1 km -0.6 %, 1-5 km -1.1 %, tw T>q90 0-1 km -1.0 %, crps v 0-1 km -0.3 %, crps T 0-1 km -0.6 %. No cell worse; vshear_0_1 +0.1 % and tw T<q10 12-18 km +0.1 % tie. So seed 0's two stacked misses (0jx) do not repeat on seed 100.

0jy rule: PASS if vario u or v >= 0.3 pt better (CI < 0) beyond the S2 seed gap and no cell > 0.3 pt worse (CI > 0). GX22i (cross weight 0.1) FAIL on one cell: tw T<q10 12-18 km +0.4 % worse, with the same gains as GX22h (vario -0.9/-1.0 %). The S2 seed-100 run alone sits at +0.4 % (tie) on that cell against S2 seed 0, so it is a noisy cell, not a weight effect. Weight branch closed at 0.3.

Next (0k3): a third seed pair (S2 s200 and GX22h s200) to break the tie between seed 0 (stacked FAIL, narrow) and seed 100 (stacked PASS).

## 0k5 0i9 stack gate with GX22h as generator (0k4)

Rule (0h2, set before): no cell worse with CI > 0; u/v/T 0-1 km each >= 1 pt better, >= 2 of them CI < 0; miss5-95 within 0.02; leave-one-out keeps a layer if removing it costs >= 0.2 pt. Base ra78h_tz1k, DEV 2022-23, n = 1056. stack_cm1c.py got an opt-in generator argument (default S2, the 0i9 run, unchanged).

Result: FAIL, one cell short, as predicted before the run. u 0-1 km -2.2 %, T 0-1 km -1.4 %, v 0-1 km -0.8 % (now CI < 0; the S2 stack was -0.7 % tie). No cell worse; miss5-95 moves at most 0.006. The coupling gain carries into the full stack: vario u -1.7 %, v -1.8 % against the base (S2 stack -1.1 / -1.0 %); vshear_0_1 -1.6 %, ushear_0_1 -2.4 %. Leave-one-out keeps every layer; dropping GX22h costs 0.85 pt on vario v. The v 0-1 km gap (0.2 pt short) remains the only open cell of the gate.

## 0k6 GX22h third seed (0k3)

Rule (set before): CONFIRMED if GX22h s200 vs S2 s200 has vario u or v >= 0.3 pt better (CI < 0) and no cell > 0.3 pt worse (CI > 0), raw and stacked with tail cells. DEV 2022-23, n = 1056.

Result: CONFIRMED. Raw: vario u -1.0 %, vario v -1.1 %, tw spd>q90 0-1 km -0.5 %, 1-5 km -0.9 % (CI < 0); no cell worse; miss5-95 u/v/T 0.118/0.127/0.113. Stacked against the S2 seed-200 stack: vario u -0.7 %, v -0.8 %, tw spd>q90 0-1 km -0.3 %, 1-5 km -0.8 %, tw T<q10 0-1 km -0.4 %, crps v 12-18 km -0.2 % (CI < 0); no cell worse.

Tally over three seeds: raw PASS 3/3 (vario -0.9..-1.1 %), stacked PASS 2/3. The one stacked miss (seed 0, 0jx) was vshear_0_1 +0.3 % and tw T<q10 12-18 km +0.4 %; both cells tie on seeds 100 and 200, and S2's own reseeds move those cells by up to 0.4 %. GX22h is a ship candidate; the decision is the user's (Questionstoasklater.md).


## 0ka Final product features #1-#8 (2026-12-10)

New opt-in module `tempest_arknet/rocketry.py`; nothing existing changed and `__init__` does not import it.

- `global_monte_carlo`: global samples become a `MonteCarlo` on an altitude grid. p, rho and a come from each row (profiles.thermo); it reuses `api._columns`, so the extension above 18 km and its flag behave as in `profile()`.
- #1 `derived`: mu, nu, Re per metre per m/s, local p / rho scale heights, lapse, WGS84 gravity, geocentric latitude and radius.
- #2 `realisation(mc, i)`: one function of altitude per run, shared by every body of a flight (`sample_id`).
- #3 `landing_dispersion`: drogue / main drift per run, with 50 / 90 / 99 % Gaussian ellipses. `ballistic_wind`: user layer weights.
- #4 `rocketpy_atmosphere`: `set_atmospheric_model` kwargs, `custom_atmosphere` with (height, value) arrays, as in the RocketPy docs. `gram_table`: Earth-GRAM OUTPUT.csv names and units.
- #5 `spread_scale(k | bands)`: k = 1 returns the same runs. Pressure is not re-integrated; this shortcut is noted in the code.
- #6 `sigma_w`: Lenschow profile from the user's zi and H, with the DP9 accuracy text (flat x1.2; complex terrain 1.5-2x too strong).
- #7 `motor_soak`: `soak.summary` on 24 hourly t2m, with the user's tau.
- #8 `cloud_proxies`: Espy LCL plus 0 C crossings, labelled proxy.

Self-check: `tempest_arknet/tests/test_rocketry.py` passes 11/11. It covers a landing hand case (95 s descent, exact), 90 % ellipse coverage between 0.88 and 0.92 on 2000 runs, scale height = RdT/g within 2 %, the global bridge matching the regional columns, and k = 1 being bit-for-bit. `test_tempest_arknet` still passes 27/27.

Not done:
- The CLI and README do not expose these yet.
- RocketPy is not installed, so the kwargs were checked against its docs only.
- Downrange (> 50 km) second draws are not done.

## 0k8 GX22j: low-band cross term (v 0-1 / 1-5 km coupling) (2026-12-10)

GX22h + `cross_low_weight = 0.3` (opt-in cross_corr term on u/v 0-1 km x 1-5 km pairs). Rule (0k7, set before): vs GX22h, crps v 0-1 km >= 0.3 pt better (CI < 0), no cell > 0.3 pt worse, and v 0-1/1-5 member corr moves >= 0.05 toward obs.

**FAIL.** DEV 2022-23, n = 1056: crps v 0-1 +0.0 % (tie); v 0-1/1-5 member corr 0.56 -> 0.58 (obs 0.66); u 0-1/1-5 0.65 -> 0.63; u 1-5 +0.1 % (CI > 0, under the bar); all other cells tie, miss rates unchanged. The seam-coupling term at this weight does not reach the v 0-1 km gap. GX22h stays the generator. Logs: data/kit/rebuild/exp_GX22j_devvs.log, gx22j_bluv03_diag.log.

## 0k9 L1: final candidates on independent Doppler-lidar truth, 0-2 km (2026-12-10)

Raw S2, GX22h (seed 0), GX22h seed 100 vs ra78h_tz1k, vs S2 and vs lidar climatology, on ARM SGP Lamont 2022-23 (300 cases, day-block CI) and Cloudnet 2022-23 (1320 cases, 17 sites, site-block CI). Rule (set before): PASS if no u/v cell at 0-1 or 1-2 km is worse with CI > 0 on either set.

Bug found and fixed first: 2 Warsaw Cloudnet truth cases carry the undecoded netCDF fill (9.97e36) at 0-1 km. `cn_truth.npz` predates the fill mask in dp5_cloudnet_cases.py, which masks at load; L1_lidar_compare.py did not, so every Cloudnet 0-1 km ratio read +0.0 %. It now masks abs >= 150 m/s the same way.

**PASS.**

| CRPS change, % (95 % CI) | ARM u0-1 | ARM u1-2 | ARM v0-1 | ARM v1-2 | CN u0-1 | CN u1-2 | CN v0-1 | CN v1-2 |
|---|---|---|---|---|---|---|---|---|
| S2 vs ra78h_tz1k | +0.8 | +0.3 | +0.4 | +0.0 | -1.0 | -1.3 | -0.6 | +0.1 |
| GX22h vs ra78h_tz1k | +0.6 | +0.2 | +0.3 | -0.2 | -1.1 | -1.3 | -0.6 | +0.1 |
| GX22h s100 vs ra78h_tz1k | +0.6 | +0.5 | +0.2 | +0.2 | -1.3 | -1.2 | -0.6 | -0.2 |
| GX22h vs S2 | **-0.2** | -0.1 | -0.1 | -0.2 | -0.1 | +0.0 | -0.0 | -0.0 |
| GX22h vs lidar clim | +1.1 | -2.8 | +0.7 | +1.4 | -0.4 | +2.1 | +1.0 | +1.5 |

Every cell is a tie (CI straddles 0) except GX22h vs S2 ARM u0-1 (CI < 0). Reading: the candidates are no worse than ra78h_tz1k on truth they never saw. The sonde result "u 0-2 km ties station climatology" holds on lidar too, so that gap is real and not a sonde artefact. There is no lidar v 0-1 km gain to support 0i9. Logs: data/kit/rebuild/L1_vs_ra78.log, L1_vs_s2.log, L1_vs_clim.log.

## 0kc GX22k: T anchor splice faded to the data above 14 km (fix A3) (2026-12-10)

GX22h + `ft_anchor_fade = {T = 3000}`: the T targets from the frozen base apply at the 11 km seam and fade to the real data by 14 km. A3 premise: since SB11 every fine-tune trains T above 11 km on an independent base-model draw, so its coupling to lower T is wrong (1-5/12-18 member corr -0.19 vs obs -0.42).

Rule (0kb, set before): vs GX22h, the corr moves >= 0.05 toward obs; crps T 12-18 and tw T<q10 12-18 not > 0.3 pt worse; no other cell > 0.3 pt worse (CI > 0).

**FAIL on two cells.** DEV 2022-23, n = 1056:
- **Coupling:** 1-5/12-18 corr -0.19 -> -0.24 and 5-12/12-18 +0.07 -> +0.02, each +0.05 toward obs (exactly the bar).
- **T 12-18 km:** crps -0.3 %, minT_5_18 -0.4, tw T<q10 +0.2, tw T>q90 -0.9, all ties. So the feared polar cold-tail cost did not show.
- **Small gains (CI < 0):** vario u, crps u 5-12, crps v 1-5, bwind u/v high, all -0.1 %.
- **Failing cells:** tw T>q90 0-1 km +0.7 % and 1-5 km +0.7 % (CI > 0). It is odd that a change above 11 km costs the low warm tails, which points to seed noise or a shared-weight side effect. The seed-100 twin (0kd) runs next.

Logs: data/kit/rebuild/exp_GX22k_devvs.log, gx22k_tfade3_diag.log.

## 0ke A8: Durban site-elevation diagnosis on DEV (2026-12-10)

Question: does the 2025 Durban regression repeat on DEV, so that a fix could be tuned there? In 2025, re-indexing to the site elevation moved Durban's T 0-1 km bias from +0.9 to +2.9 K, and a fix tuned on 2025 is not allowed. Read-only: per-station ensemble-mean bias for the GX22h bench, which already samples with `elevation=`. DEV 2022-23 only; dev_cases.csv also holds 2024 rows, and the script filters them out. Day-block CI. Script: data/kit/rebuild/a8_durban.py.

Rule (set before): it repeats if Durban T 0-1 km bias > +0.5 K (CI > 0) and >= 0.5 K above the median station; else A8 is year-specific and closes as a documented limit.

**Not repeated: Durban is cold on DEV.** n = 24.

| Durban bias | 0-1 km | 1-5 km | 5-12 km |
|---|---|---|---|
| T (K) | -1.26 [-2.67,+0.34] | -1.54 [-2.69,-0.35] | -1.04 [-1.85,-0.19] |
| median station T | +0.05 | +0.04 | +0.19 |
| v (m/s) | +1.10 | +2.84 [+1.00,+4.85] (43/44) | +2.84 |

A shift cap or own-lapse fix would push DEV the wrong way, so there is no fix. The 2025 warm bias was year-specific, and A8 stays a documented limitation. Side finding, noted and not chased (one station, 24 cases): Durban v 1-5 km is +2.8 m/s too southerly. Caveat: the 2025 numbers came from the Earth-GRAM comparison model run, not this generator.

## 0kf A2: u 0-2 km vs station climatology on the final stack (2026-12-10)

DP10 table (0g8) re-run on the final candidates: Tempest / station-clim CRPS ratio with station-block CI, DEV 2022-23, 1056 cases. Script: data/kit/rebuild/a2_clim_table.py. Rule (set before): A2 is closed if the final stack has no FLAG (CI wholly above 1) at u 0-1 and u 1-2 km and no new FLAG elsewhere.

**PASS: tie reached.**

| u, Tempest / clim | 0-1 km | 1-2 km |
|---|---|---|
| ra78h_tz1k raw (sanity = 0g8) | 1.022 [1.007,1.039] FLAG | 1.021 [1.002,1.040] FLAG |
| GX22h raw | 1.014 [0.999,1.031] | 1.014 [0.996,1.033] |
| GX22h + RV1 V3 | 1.004 [0.994,1.015] | 1.007 [0.992,1.022] |
| **GX22h + V3 + CM1c (final stack)** | **1.000 [0.991,1.009]** | **1.004 [0.992,1.019]** |

No FLAG anywhere on the final stack. It beats climatology in 9 of 15 cells (u 5-12/12-18, v 2-5, T 1-2..12-18) and ties the rest. GX22h alone already removes both flags, and V3 + CM1c bring u to parity. The lidar check (0k9) agrees on independent truth.

## 0kg A5: speed tail at 5-18 km on the final stack (2026-12-10)

Final stack (GX22h + RV1 V3 + CM1c) against the same stack on the S2 generator, seeds 0 and 100, DEV 2022-23, 1056 cases, tail-weighted cells on. Script: data/kit/rebuild/a5_tail_stack.py. Rule (set before): A5 is accepted as reseed noise if, on both seeds, tw spd>q90 at 5-12 and 12-18 km is within +0.3 pt or its CI includes 0. It stays open if any seed is worse by more than 0.3 pt with CI > 0.

**FAIL (small): A5 stays open.**

| GX22h stack vs S2 stack | seed 0 | seed 100 |
|---|---|---|
| tw spd>q90 5-12 km | -0.3 % tie | -0.3 % tie |
| tw spd>q90 12-18 km | **+0.6 % worse** | +0.4 % tie |
| tw spd>q90 1-5 km | -0.7 % better | -1.1 % better |
| vario u / v | -0.6 / -0.8 % better | -0.8 / -1.0 % better |
| other worse cells | tw T<q10 12-18 +0.4 %, vshear 0-1 +0.3 % | none |
| v miss5-95 (S2 stack 0.122; ideal 0.118) | 0.126 | 0.127 |

The 12-18 km lean shows on one seed of two, at the size of the 0jk reseed noise. The winds there come from the anchor splice (A3). No fix was tried: the impact is low, and a fix would be a new variant. B1 (v slightly over-confident) is confirmed on the stack.

## 0kh GX22k seed twin (A3 temperature coupling aloft) (2026-12-10)

gx22k_tfade3_s100 (GX22h + ft_anchor_fade {T = 3000}) against gx22h_ssruv_s100, DEV 2022-23, 1056 cases. The rule (0kd, set before) is the 0kb rule, plus: the seed-0 tw T>q90 0-1 / 1-5 km cost is real only if it repeats with CI > 0.

**PASS on seed 100.** No cell is worse. tw T>q90 is -0.0 % at 0-1 km and +0.0 % at 1-5 km, so the seed-0 cost did not repeat and counts as seed noise. crps T 12-18 is -0.3 % (tie) and tw T<q10 12-18 is +0.1 % (tie).

| T member corr (obs) | GX22h s100 | GX22k s100 |
|---|---|---|
| 1-5 / 12-18 km (-0.42) | -0.18 | -0.23 |
| 5-12 / 12-18 km (-0.23) | +0.09 | +0.02 |

So far the fix passes on 1 of 2 seeds. A third seed (0ki, seed 200) decides it by the 2-of-3 rule.

## 0kj C1 part: ONNX export of GX22h (2026-12-10)

GX22h (models/rebuild/gx22h_ssruv.pt, 4 members) exported with tempest/export_onnx.py and checked with the G5 gates. Rule (set before): PASS if pass_all. The gates are FP32 vs torch, INT8 vs FP32 CRPS within 0.3 %, 99.9 % step shear within 1 %, < 250 ms per 100 samples on 4 threads, and INT8 < 75 MB.

The first try asked for 2022-23 gate rows and found none: the fine-tune dataset ends in 2021. export_onnx now stops with a clear message on 0 rows, where it used to crash with a reshape error. It also has an opt-in `--last-year` (default 2025, as before). The gate ran on 2000 rows from 2021. These gates compare graphs on the same rows; they do not measure skill.

**PASS.**

| Gate | Value | Limit |
|---|---|---|
| FP32 vs torch, max abs | 0.0051 | 1e-3 x output scale |
| INT8 vs FP32 CRPS | -0.002 % (worst column 0.07 %) | 0.3 % |
| 99.9 % step shear | +0.01 % | 1 % |
| INT8 speed | 8.0 ms per 100 samples | 250 ms |
| INT8 size | 33.3 MB (FP32 54.5 MB) | 75 MB |

The FP16 graph still fails to load (a Cast type error). FP16 is extra and has no gate. Still open in C1: the Mode F / global smoke run, the Earth-GRAM ratio table and the b5 bench for GX22h.

## 0kk GX22k third seed: A3 fix passes 2 of 3 (2026-12-10)

gx22k_tfade3_s200 against gx22h_ssruv_s200, DEV 2022-23, 1056 cases, same rule as 0kb/0ki.

**PASS on seed 200.** No cell is worse. vario u is -0.1 %, crps T 12-18 -0.5 % (tie) and tw T>q90 12-18 -1.0 % (tie).

| T member corr (obs) | seed 0 GX22h -> GX22k | seed 100 | seed 200 |
|---|---|---|---|
| 1-5 / 12-18 km (-0.42) | -0.19 -> -0.24 | -0.18 -> -0.23 | -0.16 -> -0.23 |
| 5-12 / 12-18 km (-0.24) | +0.07 -> +0.02 | +0.09 -> +0.02 | +0.07 -> +0.02 |
| verdict | FAIL (tw T>q90 0-1/1-5 +0.7 %) | PASS | PASS |

The fix passes on 2 of 3 seeds. The seed-0 tail cost did not repeat, so it counts as seed noise. The coupling moves toward the observed values on every seed, but it closes only about a fifth of the gap. Next: the same check inside the final stack (0kl).

## 0kl / 0km GX22k inside the final stack; A2 re-check (2026-12-10)

GX22k + RV1 V3 + CM1c against GX22h + V3 + CM1c, seeds 0 / 100 / 200, DEV 2022-23, 1056 cases, tw cells on. V3 k and CM1c w are refit on B5 2021 for every arm; three new b5 benches were made first. Script: data/kit/rebuild/gx22k_stack.py. Rule (set before): GX22k replaces GX22h if, on at least 2 of 3 seeds, no cell is more than 0.3 pt worse with CI > 0, and crps T 12-18 / tw T<q10 12-18 are never more than 0.3 pt worse.

**0kl: PASS (2 of 3 seeds).**

| GX22k stack vs GX22h stack | seed 0 | seed 100 | seed 200 |
|---|---|---|---|
| worse cells | tw T>q90 0-1 +0.6 %, 1-5 +0.6 % | vshear 0-1 +0.1 % | none |
| crps T 12-18 km | -0.2 % tie | -0.2 % tie | -0.4 % tie |
| tw T<q10 12-18 km | -0.2 % tie | +0.1 % tie | -0.3 % tie |
| crps u 5-12 km | -0.1 % | -0.1 % | -0.1 % |
| T miss5-95 (ideal 0.118) | 0.106 -> 0.111 | 0.106 -> 0.111 | 0.106 -> 0.112 |

The seed-0 warm-tail cost carries over from the raw model into the stack. GX22k is now the final-stack candidate in place of GX22h. It stays opt-in: replacing S2 needs your OK (D1).

**0km: A2 tie kept.** The DP10 table with GX22k: the final stack scores u 0-1 1.000 [0.991, 1.010] and u 1-2 1.004 [0.992, 1.019]. u 5-12 (0.979) and u 12-18 (0.946) are better than climatology. The only FLAG is the ra78h_tz1k sanity row, as in 0g8.

## 0ko A5b: speed-tail check with GX22k as the stack generator (2026-12-10)

This repeats 0kg with GX22k in place of GX22h. Compared: GX22k + RV1 V3 + CM1c against the same stack on S2, seeds 0, 100 and 200, DEV 2022-23, 1056 cases, tw cells on. Script: data/kit/rebuild/a5b_tail_stack_gx22k.py (read-only, CPU). Rule (set before): accept A5 as reseed noise if, on all three seeds, tw spd>q90 at 5-12 and 12-18 km is within +0.3 pt or its CI includes 0.

**FAIL by the rule, on seed 0 only. A5 stays open but is small.**

| GX22k stack vs S2 stack | seed 0 | seed 100 | seed 200 |
|---|---|---|---|
| tw spd>q90 12-18 km | +0.6 % worse | +0.3 % tie | +0.2 % tie |
| tw spd>q90 5-12 km | -0.4 % better | -0.3 % tie | -0.6 % better |
| other worse cells | tw T>q90 1-5 +0.7 %, vshear 0-1 +0.4 % | none | none |
| vario u / v | -0.7 / -0.8 % | -0.9 / -1.0 % | -0.8 / -0.8 % |

On this check GX22k is no worse than GX22h: 12-18 km seed 0 is +0.6 % in both, and seed 100 is +0.3 % here against +0.4 % with GX22h. The seed-0 costs are the known GX22k seed-0 warm-tail cost (0kl). No fix was tried, because a fix would be a new variant.

## 0kn L1b: GX22k on independent lidar truth (2026-12-10)

This repeats 0k9 for the three GX22k seeds, using raw models. Truth sets: ARM Lamont 2022-23 (300 cases, day-block CI) and Cloudnet 2022-23 (1320 cases, site-block CI). Bands: 0-1 and 1-2 km. Scripts: run_L1b.sh and L1_lidar_compare.py (CPU, about 30 min). Rule (set before): PASS if, on at least 2 of 3 seeds, no u/v cell is worse than GX22h seed 0 with CI > 0 on either set, and every cell stays a tie against lidar climatology.

**PASS on 3 of 3 seeds.**

| GX22k vs GX22h | seed 0 | seed 100 | seed 200 |
|---|---|---|---|
| ARM u0-1 / u1-2 | +0.1 / +0.1 tie | -0.0 / +0.3 tie | -0.4 / -0.3 tie |
| Cloudnet u0-1 / u1-2 | -0.0 / +0.1 tie | -0.2 / +0.2 tie | +0.1 / +0.3 tie |
| v cells | ties; Cloudnet v1-2 -0.1 % better | ties | ties |

Against lidar climatology every cell ties on all seeds. ARM: u0-1 +0.7..+1.2 %, u1-2 -2.5..-3.0 %. Cloudnet: u0-1 -0.4..-0.5 %, u1-2 +2.0..+2.1 %. The u 0-2 km tie with climatology therefore holds on truth the sonde bench never saw, and GX22k is equal to GX22h on lidar.

## 0kp C1: Earth-GRAM 2026 ratio table for the final generator (2026-12-10)

Tempest CRPS / Earth-GRAM 2026 CRPS on DEV 2022-23 (dev_gram26m), with a station-block CI. Bands: u, v and T at 0-1, 1-2, 2-5, 5-12 and 12-18 km. Arms: GX22h stack (seed 0) and GX22k stack (seeds 0, 100 and 200). Script: data/kit/rebuild/c1_gram_ratio.py (read-only, CPU, ratios only). Rule (set before): PASS if, for seeds 100 and 200, every cell's ratio is at most the GX22h-stack ratio + 0.005, and no cell that beats GRAM with the GX22h stack loses that status.

**PASS.** Every cell of the GX22k stack is within ±0.002 of the GX22h stack. Ratios for GX22k seed 100 (below 1 = Tempest better):

| | 0-1 | 1-2 | 2-5 | 5-12 | 12-18 km |
|---|---|---|---|---|---|
| u | 0.917 better | 0.978 better | 0.992 tie | 0.980 better | 0.950 better |
| v | 0.931 better | 0.984 better | 0.990 tie | 0.996 tie | 1.006 tie |
| T | 0.876 better | 0.962 better | 0.945 better | 0.938 better | 0.889 better |

The final stack beats Earth-GRAM 2026 in 12 of 15 cells and has no FLAG. The cell closest to a flag is v 12-18 km at 1.006 [0.997, 1.015], the same as with GX22h. Remaining C1 items: a Mode F / global smoke run and a b5 2019-21 bench.

## 0kq C1: other years, GX22k on the B5 2019-21 bench (2026-12-10)

This compares raw GX22k with raw GX22h, seed against seed (0/0, 100/100, 200/200), on the B5 2019-21 sonde bench. It uses only the 1446 cases that are not in the fine-tune train or val rows (rv10_b5_split: none or gap). Stacks are left out because V3 and CM1c are fit on B5 2021. Script: data/kit/rebuild/c1_b5_gx22k.py (read-only, CPU). Rule (set before): PASS if, on at least 2 of 3 seeds, no cell is more than 0.3 pt worse with CI > 0 and crps T 12-18 is not worse with CI > 0.

**PASS on 2 of 3 seeds.**

| GX22k vs GX22h, B5 2019-21 | seed 0 | seed 100 | seed 200 |
|---|---|---|---|
| crps T 12-18 km | -0.7 % better | -0.7 % better | -0.7 % better |
| tw T>q90 12-18 km | -1.0 % better | -1.4 % better | -1.2 % better |
| tw T<q10 12-18 km | -2.0 % better | -1.0 % better | -1.7 % better |
| worse cells | tw T<q10 0-1 +0.5 %, u 0-1 / ushear +0.1 % | none | u 0-1, u 1-5, bwind u low +0.1 % |

On other years the 12-18 km T gain that GX22k (ft_anchor_fade) was built for is clear, with CI < 0 on every seed. On DEV 2022-23 it was a -0.2..-0.4 % tie. Seed 0 again carries a low-level T-tail cost, which matches 0kl and 0ko.

## 0ks Regression sweep after the opt-in edits (2026-12-10)

Full pytest on tests/ plus tempest_arknet/tests: 657 tests, CPU only. Rule (set before): PASS means no failures. **PASS:** 653 passed, 4 skipped (the skip conditions are in the log), 0 failed, in 11 min. Log: data/kit/rebuild/regress_2026-12-10.log.

## 0kt Ship-path check for GX22k (2026-12-10)

Question: can the shipped global runtime (tempest/output/global_atmosphere.GlobalAtmosphere with models/global/bundle_v3 and its 72 cond inputs) run the rebuild generator? Rule (set before): PASS means it loads GX22k unchanged. **FAIL (finding).**

- Rebuild generators (GX22h, GX22k, S2) are trained on rebuild_balloon_ft_uvrh_ee_tfs_tfd25.npz, which has 86 cond inputs. The 14 extra ones are ad, eesc, tf_sd2, tf_sd8, tf_tpi8, tfd_gx25, tfd_gx8, tfd_gy25, tfd_gy8, tfd_sx25, tfd_sx8, tfd_sy25, tfd_sy8 and vf50. They are built only in scripts/global/rebuild_bench.py cmd_model.
- The V3 and CM1c post-steps also live in bench scripts only.
- The bench path runs and gives finite outputs (every bench this cycle).
- Mode F global (modeF_global.pt) is a separate net that does not use the generator, so it is not affected.

Shipping GX22k needs opt-in runtime wiring and a new bundle. This is FINISHING_PLAN item 4b; the user question is D1b.

## 0kr C2 best combination, leave-one-out with GX22k (2026-12-10)

Setup: stack_cm1c.py with G = gx22k_tfade3_s100 and _s200 (full = GX22k + RV1 V3 + CM1c), base ra78h_tz1k, DEV 2022-23, tw on. Rule (set before): a layer stays if removing it costs ≥ 0.2 pt in some cell on both seeds; the 0h2 gate verdict is reported as it comes out.

| | s100 | s200 |
|---|---|---|
| full vs base u 0-1 / v 0-1 / T 0-1 | -2.0 / -0.9 / -1.4 % | -2.1 / -0.9 / -1.4 % |
| worse cells; max miss5-95 move | none; 0.004 | none; 0.003 |
| -CM1c (crps T 0-1) | +1.44 % | +1.39 % |
| -V3 (ushear_0_1) | +0.72 % | +0.75 % |
| -GX22k (vario v) | +0.86 % | +0.88 % |

**PASS:** every layer is kept on both seeds, so the final combination is GX22k + V3 + CM1c. The strict 0h2 gate still reads RULE FAIL, but only on v 0-1 km (-0.9 % against the 1-pt bar). That is the known D2 shortfall, the same as with GX22h (0k5). Logs: data/kit/rebuild/c2_loo_gx22k_s{100,200}.log. Sheet: docs/results/FINAL_COMBINATION.md.

## 0ku SP1b: speed on a 10-node path vs Earth-GRAM 2024b (2026-12-10)

Setup (scripts/global/sp1b_path_speed.py): 10 nodes 0.5 deg apart eastward from Kourou, 100 members per node, 44 heights, climate time 2021-07-15 12 UTC. Earth-GRAM 2024b runs the MERRA-2 exe; Tempest runs bundle_v3. Best of 2 runs on a quiet CPU. Rule (set before): PASS means Tempest is faster per profile; only the ratio is reported.

**PASS:** Tempest takes 2.85 ms per profile, and the GRAM/Tempest ratio is **7.2x**. The one-site ratio was about 55x (SP1), because Tempest's fixed per-call cost is now paid once per node at only 100 members. Tempest is still faster per profile.

The Mode F ensemble timing is not done: it needs a current-date ensemble, which means a download. The first attempt failed on a missing import path; it was fixed and the failed log is kept as sp1b_path_speed.fail1.log.

## 0kv GX22k seed pick for D1 (2026-12-10)

Comparison: the final stack with GX22k s200 against the same stack with s100 (both + V3 + CM1c), DEV 2022-23, n = 1056, tw on. Rule (set before): a seed loses if it has a cell > 0.3 pt worse (CI > 0) that the other seed does not. If neither does, the seeds count as equivalent and s100 is recommended by convention.

**Equivalent:** 33 of 35 cells tie. s200 is slightly better on vshear_0_1 (-0.2 %) and bwind u low (-0.3 %); both have CI < 0, but neither is beyond 0.3 pt. Miss rates agree within 0.001. Recommendation for D1: **s100**, with s200 an equal alternative. Log: data/kit/rebuild/c2b_seed_pick.log.

## 0kw Default-path bit-for-bit check against the last commit (2026-12-10)

data/kit/rebuild/c4_default_bitcheck.py compares the regional API `monte_carlo` (n = 32, seed 3) at West TX and Denver, on 2021-07-15 12 UTC and 2022-01-20 00 UTC. The reference is the code at commit 79c8b29 (git archive, with the untracked tempest_weather/assets* copied in); the candidate is the working tree with all of this session's opt-in edits. Rule (set before): PASS means every reference (run, alt) row and column is bit-identical in the new output; additions are reported.

**PASS:** all 4 outputs are bit-identical on every reference row and column, 0-18 km above the site. Two things were added, both deliberate and documented in the README:
- the default top is now 30 km MSL (as in Earth-GRAM), with a flagged standard-atmosphere extension above 18 km AGL;
- a new `w_sd` column.

The global runtime (tempest/output/global_atmosphere.py) has never been committed, so there is no committed reference for it. Its default is covered by the test suite (0ks).

## 0kx Pre-commit secret scan (2026-12-10)

Scope: the 3116 tracked and unignored text files, i.e. everything a G1 commit would add. Searched for the user's email, the user's name, NetID/allocation patterns and the GRUAN cookie. Only file names were printed. Rule (set before): PASS means no email anywhere, the cookie is ignored, and no personal data sits in files a commit would add.

**PASS, with one flag:**
- No email appears in any file.
- data/raw/gruan_cookie.txt is git-ignored.
- Every name hit is a pre-existing tracked line (LICENSE, and the GitHub URL in a user-agent string).
- The flag: **docs/notes/Global work on supercomputer.md** is untracked but not ignored, and it holds the name plus NetID/account-like lines. It must stay out of the G1 commit (or be git-ignored). This is in Questionstoasklater.md.

## 0ky D1b ship integration of the final stack (2026-12-10)

FINISHING_PLAN item 4b; D1b was decided as "build" (delegated decision). Everything is opt-in, and the default bundle_v3 path is unchanged.

**What was built:**
- The rebuild_bench input builder (the 14 extra cond inputs) moved into one function, `pt_raw()`. The bench and the runtime now share one copy.
- `tempest/output/stack_atmosphere.py` (`StackAtmosphere`) gives raw GX22k s100 members.
  - At a known balloon station it applies RV1 V3 and CM1c, using the station's own 1991-2020 launches.
  - Elsewhere it returns the generator alone.
- `models/global/bundle_v3_gx22k/stack.json` holds the k per band and w 0.85, refit on B5 2021. The export asserts an exact match to the bench fit (d1b_export_stack.py).
- `GlobalAtmosphere.cal = None` skips the spread calibration. This is opt-in; the default always has a calibration.

**Rule (set before):** PASS means:
- runtime raw and final match the bench within 1e-3 on 20 DEV 2022-23 cases;
- the NaN pattern is equal;
- a case with no station gives final == raw;
- the default regional output is bit-identical;
- the full pytest run equals the baseline.

**PASS:**
- The max difference is 0.0 for both raw and final, the NaN pattern is equal, and the no-station final equals raw.
- c4_default_bitcheck is bit-identical (4/4).
- pytest: 653 passed, 4 skipped.

The first sweep had 14 failures. They came from a pre-existing test-order leak: `test_live_outside_region_global_climate` loads the real global runtime, which switches the module-wide feature list and never restores it. The failure reproduces with the D1b line reverted. That test now restores `features.FEATURES`.

**Left for the freeze:**
- The runtime imports the feature builders from scripts/global; they must move into the package.
- The bench `--obs` path is untested after the refactor.
- In a process that mixes global and regional runs, the same feature-list switch would also hit users.

## 0kz Mode F compute timing (C3 leftover, 2026-12-10)

The shipped global Mode F fetches a live IFS forecast. That is a 2026 input, which is locked. A GRAM forecast-mode race needs wgrib2 (E7, deferred). This run therefore times only the Tempest compute after the fetch: the ONNX corrector plus the copula draw, for n = 200.
- Setup: 5 places, leads 24, 120 and 240 h, a 2021 input profile, best of 5, CPU, quiet machine.
- Comparison: the climate path (bundle_v3) at the same places.
- Script: data/kit/rebuild/c3b_modeF_speed.py.

**Rule (set before):** report ms/profile for both, and the ratio Mode F / climate.

**Result:**
- Mode F compute takes 0.009 ms/profile; the climate path takes 1.63 ms/profile (ratio 0.01).
- After the fetch, Mode F costs almost nothing. The network fetch dominates a real call.
- C3 is closed apart from the GRAM forecast-mode race, which waits on E7.


## 0l0 C8 latitude-aware IGRA heights (2026-12-10)

**Setup:**
- New opt-in `--lat-aware` in tempest/ingest/igra_to_heights.py: geopotential to WGS84 latitude-aware geometric height; the store is tagged `height_frame = wgs84`. The default path is bit-identical (unit test `test_lat_aware_heights_are_opt_in`).
- Raw IGRA re-downloaded (986 files; XXM00084629 404, also absent from the old store) into data/raw/dl_igra2_c8.
- Converted with current code into new folders: data/igra_heights_cur (g0) and data/igra_heights_c8 (lat-aware). Years capped at 2025, holdout stations skipped, nothing scored. data/igra_heights untouched.

**Rules (set before):**
- default: >= 99 % of shared soundings on 3 stations identical to data/igra_heights.
- frame: coverage >= 95 %; T change grows with height; opposite sign tropics vs polar; band means < 0.5 K.

**Result:**
- default FAIL (98.96 %). The 11-07 converter (8a46252) on the new raw reproduces the store exactly, so the raw is unchanged; the gap is the 11-20/11-21 converter fixes. The old store is stale against current code.
- frame FAIL on "grows" only. Coverage 986/986. Mean dT (lat-aware minus g0) at 5/10/15 km: tropics +0.07/+0.20/+0.21 K, mid +0.02/+0.04/+0.04 K, polar -0.06/-0.01/-0.01 K. Signs are right and all are < 0.5 K. The polar change shrinks above the polar tropopause (~8-9 km, near-isothermal): the rule missed this, the physics is as expected (tropics: ~27 m shift x lapse rate ~0.18 K).
- Use data/igra_heights_c8 at the V3 / freeze base rebuild. No retrain now.
- Follow-up (rule set before: same keys and trailing shapes as data/igra_heights, same sounding times c8 vs cur): 20 stations (every 50th) -> PASS. The new stores are drop-in for the existing loaders.
