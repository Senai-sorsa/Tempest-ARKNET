# Data phase plan (2026-12-08 to 2026-12-10)

Set 2026-12-08 by the user. For about 2 days each new dataset is used, processed and tested as it arrives. Past FAILs and near-misses that may still be worth including are re-examined in the same phase. Then comes the **combined-tests phase**: stack the held PASSes, find the best combination, then freeze (the freeze needs the user's OK).

Every item gets a pass rule fixed **before** it runs, plus a §7 row in MASTER_PLAN, a section in REBUILD_LOCAL_EXPERIMENTS and a To-do line. A promising idea is not dropped after one FAIL: it is closed only after 5-10 variants or a proven dead end. Ids: **DP** = new data item, **RV** = revisit.

## Locks per dataset (checked in code at load time, with an assert-based self-check)

| Data | Years on disk | Fit (<= 2021) | DEV scoring (2022-23) | Must never be read |
|---|---|---|---|---|
| D28b GFS forecasts at 30 case times | 2019-20 | yes | - | - |
| D25 METAR at DEV launch sites | 2022-23 | **no** | yes | - |
| D30 PIREP icing | 2022-23 | **no** | yes (already used, 0fd / 0fg) | - |
| D12 ARM 915 MHz profiler | 1998-2019 | yes | - | - |
| D12 ARM Doppler-lidar wind | 2010-2026 | 2010-2021 only | 2022-23 only | **2024, 2025 and 2026 files** (no 2024-25 scoring; 2026 never read). Filter by file-name date before opening anything. |
| D12-alt Cloudnet lidar, 14 sites, plus w at 5 sites | 2022-23 | **no** | yes | - |
| D26 GEFS v12 reforecast control | 2016-19 | yes | - (no DEV years exist; validate inside <= 2021 by leaving years out) | - |
| D22 ERA5 sshf at the 6 boxes | 1991-2023 | 1991-2021 | 2022-23 | - |

The station holdout (approved, code only) is a leave-stations-out split **inside <= 2021**, never on DEV stations. It is built first (DP0), and every new fit below must also pass it.

## Arrival order and schedule

| When (approx.) | Data | Items |
|---|---|---|
| now | D28b, D25, D30 (done) | DP0, DP1, DP2, RV1, RV2 |
| +1 h | D12 ARM SGP | DP3, DP4 |
| +6-8 h | D26 GEFS control; D12-alt Cloudnet | DP5, DP6, DP7, DP8 |
| +1-1.5 days | D22 sshf | DP9 |
| later | D26 April 2016 re-fetch, GEFS spread members | DP6b |
| day 2 evening | - | phase review, then the combined tests |

Limits throughout: GPU training jobs one at a time (one Mode F eval at a time); CPU items run beside them; free RAM >= 4 GB; GPU < 80 C.

## New-data items

**DP0 Station-holdout split (code, no data).** Leave-stations-out folds inside <= 2021, excluding every DEV station.
- Rule: folds are disjoint; no DEV station is in any fold; no fold row is after 2021; reruns give the same folds. Unit test.

**DP1 BR10e wind refit on D28 2021 + D28b 2019-20 (about 59 cases).** The wind part has been held because u 0-150 m CRPS was point-worse in all 8 variants (0dr), and the 29-case fit was too small.
- Rule (0dp, plus the blocker): judged on RK2 2023, no cell worse (CI), u 0-150 m **not point-worse**, and the REV spd>q90 0-1 km bias moves toward 0.
- Variants: full fit, per-lead, shrink 0.5, speed-only, 24 h-only, and fit on 2019-20 then check on 2021 (out-of-time).

**DP2 Launch-day conditioning re-judged with D25 METAR (19 more DEV stations).** RA77 obs-head variants (RA77g / RA77h vs base) were within +-8 pt CIs with about 80 cases a year. This is scoring only (2022-23), with no refit.
- Status 2026-12-08: done (data/kit/rebuild/run_dp2.sh, chain_DP2.log). Pairs with D25: 2022 290 (was 84), 2023 282 (was 82); ra77_asos_pairs.py --extra-dir data/raw/asos_dev --suffix _d25 (opt-in). Rule (set before): RA77i (w2t8) vs RA77b paired (scripts/global/dp2_paired.py): u / v / T 50-1000 m, at least one >= 1 pt better with case CI < 0, none > 0.5 pt worse. Old 84 cases: T -6.1 % (CI < 0), u -0.3, v +1.0 (CI +-3).
- Result (rows 0fy, 0fz, 0g0): w2t8 FAIL (v +0.9 %), w4/w8 much worse on wind, w1t8 and w1.5t8 PASS. T-sigma sweep (0g1, 0g2): t16 best, t32 plateau. Combined-test entry: RA77i w1.5t16 (T 50-1000 -9.8 / -10.2 %, wind within 0.3 pt); fallback w1.5t8.
- Rule: the chosen head beats the no-obs base on u/v/T 0-1 km, at least one by >= 1 pt with CI < 0, nothing worse. Report the CI width before and after the added stations.
- Side check (RV5): GX15 Huber clip on **real** METAR gross errors (flagged or > 6 sigma reports). The clip should cut their damage by >= 50 % at nil clean cost.

**DP3 OPEN-04 boundary-layer wind truth at Lamont (ARM lidar 2022-23).** This is a premise / diagnostic check.
- Status 2026-12-08: done (0g3). Lidar 2022-23 arrived. Tempest/clim 0-1 km u 1.005 [0.987, 1.022], v 1.003 [0.984, 1.024]: T59 NOT CONFIRMED, closed as a sampling artefact; DP4 not needed for T59.
- Score ra78h_tz1k, station sounding climatology and Earth-GRAM (ratio only) on lidar u/v at 0-2 km, matched to sonde times.
- Rule: the "station climatology beats us at 0-1 km" sonde result (T59) is confirmed if the lidar gives the same sign with CI < 0. If it does, DP4 is the fix. If the gap disappears, the 0-1 km sonde gap is a sampling artefact and gets closed.

**DP4 Boundary-layer wind correction fit on ARM data <= 2021** (profiler 1998-2019 plus lidar 2010-21). This is a model-side first attempt.
- Variants:
  - fine-tune with ARM 0-2 km wind as an extra target at Lamont;
  - per-height speed / shear map (shrinkage toward the identity);
  - diurnal split;
  - profiler-only fit;
  - lidar-only fit.
- Rule: Lamont lidar 2022-23 u/v 0-1 km >= 0.5 pt better with CI < 0; the DP0 holdout is not worse; the DEV sonde bench has no cell worse.

**DP5 Multi-site boundary-layer wind truth (Cloudnet, 14 sites, 2022-23, scoring only).** This is DP3 across Europe and gives the score on independent truth for the paper.
- Status 2026-12-08: built. scripts/global/dp5_cloudnet_cases.py writes cn_cases.csv, cn_truth.npz and cn_clim.npz (clim = nearest non-holdout IGRA station within 200 km, 1991-2020). Then run `rebuild_bench.py model --pt models/rebuild/ra78h_tz1k.pt --raw --tag cn --model-out cn_ra78h_tz1k` (opt-in tag cn) and `dp5_cloudnet_cases.py --score cn_ra78h_tz1k`. Waiting for the Cloudnet wind pull to finish. Interim run started 2026-12-08 on the files present (Juelich, Lindenberg, Potenza, Vehmasmaki and Warsaw still partial); rerun when the pull ends. Dry run (3 cases per site-year, scratch): 11 sites, 81 % with a clim reference. Premise rule (set before): T59 is confirmed if Tempest/clim CRPS at u or v 0-1 km is > 1 with the site-block CI above 1. GRAM ratio skipped for now (GRAM runs on new sites are slow).
- Rule: report the Tempest vs station-climatology and vs GRAM ratios per 0-2 km band with site-block CI. If DP4 passed, it must not be worse here (out-of-region check).

**DP6 GEFS v12 as a second model for Mode F (BR15 / BP-3).** Disagreement between the GEFS control and HRES is tested as a spread input.
- Fit on 2016-18, validate on 2019 (leave-year-out; there are no DEV years).
- Rule: the 2019 spread/skill ratio moves toward 1 and CRPS at 120 / 240 h is not worse, with >= 0.5 pt better on one wind band (CI < 0).
- Variants: disagreement as an input, as a spread multiplier, and per lead.
- DP6b: repeat with the spread members when they arrive.

**DP7 FCM2 week-2 damping check on a second model.** The damping found on HRES (0bw) is checked on the GEFS control.
- Rule: same sign and within a factor of 2 at 168-240 h. If so, the GX1 lead-ramp router is model-agnostic and stays a freeze candidate.

**DP8 GX1 lead-ramp router on GEFS forecasts (out-of-model check).** GX1 r8-14 is re-run with GEFS in place of HRES, 2016-19.
- Rule: no cell worse; u/T 0-1 km at 240 h better with CI < 0.

**DP9 σw / thermals (T14, GX22) with D22 sshf.**
- Physics check at the 6 boxes:
  - w* from sshf + blh;
  - ocean / stable gate at Hilo, Canaveral and Vandenberg;
  - daytime peak at Lamont and Salt Lake.
- Rule (opt-in, default off and bit-for-bit): w* is 0 at night and over the ocean gate; the median daytime convective w* at Lamont in summer is 1-3 m/s; σw / w* at 0.5 z_i is 0.5-0.7 (textbook range); the self-check passes.
- Truth gap: Cloudnet w stats are at European sites that D22 does not cover, and ARM has no w in this order. Scoring σw needs sshf at the 5 Cloudnet w sites (a small CDS pull), which is in Questionstoasklater. Until then this item is a physics PASS / FAIL, not a skill score.
- Status 2026-12-08: DP9 run (rows 0fw, 0fx): physics PARTIAL, then PASS with the opt-in night gate; z_i from a dry parcel (no blh for the boxes). A skill score still waits on truth.


## Revisits (no new data; run beside the above)

| Id | Item | Why revisit | Rule / plan |
|---|---|---|---|
| RV1 | v ensemble-mean slope shrink (GX25 finding: slope 0.78-0.82 at 5-18 km) | the only unexplained calibration signal left | fit on <= 2021; v 5-18 km CRPS >= 0.5 pt better, CI < 0; u/T not worse; the DP0 holdout agrees. Variants: global, per band, per season, per lat band, shrink toward clim mean |
| RV2 | GX10 importance-sampling interval (FAIL by 1: 91/100 vs >= 92) | a near-miss on the interval method, not the estimator | done before the data phase: v10 PASS (0fc, 279 / 300 with R = 300), GX10 closed; no rerun |
| RV3 | GX19 terrain encoding | sign repeated in both seeds (u, T 0-1 km), CI too wide on 11 stations | no new run; enters the combined test as an optional layer |
| RV4 | BR10e wind | held on u 0-150 m only | = DP1 |
| RV5 | GX15 Huber clip | holds for 8 sigma only | real-spike check in DP2 |
| RV6 | GX24b post-hoc regrid | absolute error <= 0.13 m/s; GX24d opt-in already passes | no new run; GX24d enters the combined test |
| RV7 | I17 indices for the 1-12 km wind tie (an information cause, 0ew) | the only lead for the GRAM tie | user OK 2026-12-08, files in data/raw/indices_i17; test = analog rerun with the indices (scripts/global/i17_index_analog.py), rule v 1-5 or 5-12 km >= 1 % better, CI < 0. **Done 2026-12-08 (0g6): FAIL, 5/5 variants, closed** |
| RV8 | Does RV1 overlap rep_bias? (within-station slope) | stack risk flagged in 0ga | **done 2026-12-08 (0gb)**: within-station slopes 0.12-0.87, at most +0.13 over pooled -> genuine overshoot, overlap risk amber |
| RV1m | Model-side twin of RV1 (user rule: model first, post-processing as backup) | 0gb: the mean-anomaly overshoot vs balloons is in-sample too, so the model learns it | queued (GPU, capped trial first): fine-tune ra78h_tz1k on <= 2021 balloon rows with an opt-in ensemble-mean anomaly penalty toward the station clim mean. Rule (set before): DEV u 0-1 / u 1-5 >= 0.5 pt better with CI < 0 without RV1, no cell worse, and RV1 V3 on top still adds >= 0 (or the model alone matches V3) |

**Not revisited** (dead ends, proven):
- GX3: no skill value.
- GX4: tie, and vario got worse.
- GX5: 6 variants, the term does not bind.
- GX14: premise FAIL.
- Student-t (GX2): CRPS gets worse.
- WB-01 v2: closed on 2023.

## Entry list for the combined-tests phase (held PASSes, as of 2026-12-08)

- BR10e T near-surface;
- GX1 r8-14 router;
- GX15 gross-error guard;
- GX16 CHAIN_MIX;
- GX21 sub-grid P;
- GX12 icing (tdd_max 4);
- GX24d wgs84 frame;
- GX19 (optional, RV3);
- RV1 V3 mean shrink to station clim (0fu PASS; judge on top of rep_bias);
- DP1 V7 wind refit, half strength, leads >= 120 h (0ft, optional: ties only);

plus every DP / RV item that passes in this phase.

Added 2026-12-09 (0h2 review; held PASSes missing above):
- DP2 obs head RA77i w1.5t16 (fallback w1.5t8; 0g0 / 0g2);
- BR10d s150 Mode F speed scale <= 150 m (0dj; joins rep_sd + rep_bias);
- BR13e Mode F tails (-1..-1.7 %) and BR13b previous-run change (needs a live previous-run feed);
- RV1 V3 half for u 0-1 km (0gj lidar truth; full V3 for the other bands);
- pending in the queue: GX-I17c (index inputs), DP10 (Mode F clim-prior input), RV1m-d / RV1m-e (model-side slope twin of RV1). Each enters only if it passes its own rule first. If an RV1m arm passes, it replaces RV1 V3 rather than stacking on it, because both act on the same slope.

Queue status (2026-12-09 02:5x review):
- GX-I17c PASS (0h4). It enters the stack if its seed-100 check (0h7, running) confirms it. Climate mode only: there is no live MJO source after 2024-02, so it is held out of the live forecast path.
- DP10 near-miss (0h5): not in the stack yet; the DP10-b seed check is running.
- RV1m-d and RV1m-e FAIL (0h3, 0h6): RV1 V3 stays the slope fix.
- Update 2026-12-09 03:5x: GX-I17c seed check CONFIRMED (0hf), so it is in the stack (climate mode only). DP10-b, DP10c and DP10d are all near-miss FAILs (0h9, 0hb, 0hd): the cost is RH 12-18 km at 0-2 d, and it is not carried by the RH prior; DP10e (no prior >= 12 km) is running and closes DP10 if it fails. RV1m-f' (band-mean slope term, no floor) is running and closes RV1m if it fails.
- Update 2026-12-09 04:5x (review): RV1m CLOSED (0hi, 7 variants; RV1 V3 stays the slope fix). DP10 CLOSED as a near-miss (0hk; placebo shows the short-lead upper-RH cost is real). In flight: S2 = GX19b + GX-I17c in one model (0hj) with its seed twin queued (0hm); DP10g output-side router G / G_clim (0hl).

**Stack rule (set 2026-12-09, before any stacked run).**
- Bench stack (model + bench post-processing), on DEV 2022-23 vs ra78h_tz1k, rebuild_t46_score cells plus station-block CI:
  - no cell worse with CI > 0;
  - u, v and T 0-1 km each at least 1 pt better, at least two of them with CI < 0;
  - miss5-95 for u, v and T within 0.02 of ra78h_tz1k.
- Mode F stack (GX1, BR10e T, BR10d, BR13e, DP1 V7, DP2 head) is judged on RK2 2023 only, because it uses a different truth set. Rules:
  - no cell worse with CI > 0;
  - 240 h u/T 0-1 km better with CI < 0;
  - REV spd>q90 0-1 km bias not further from 0.
- Leave-one-out from each full stack: a layer stays only if removing it makes some cell at least 0.2 pt worse (point). Otherwise it is dropped, and the simpler stack wins. DP1 V7 and GX19 must clear this to stay.
- The freeze still needs the user's OK. This phase only proposes the stack.

**S1 (first stack pair, started 2026-12-08 review):** GX19b terrain model + RV1 V3. k is refit on gx19b_ple16 B5 members (<= 2021) and judged on DEV 2022-23 (rv1_vshrink.py, opt-in RV1_MODEL; default unchanged). Rule (set before): V3 on gx19b passes the RV1 rule AND its v gain is within +-50 % of the 0fu gain on ra78h_tz1k -> the layers add. Script data/kit/rebuild/run_s1.sh; log s1_rv1_on_gx19b.log.
Layer map for the full stack: model layer (ra78h_tz1k or GX19b); bench post-processing (GX15 guard, RV1 V3, rep_bias); Mode F layer (GX1 router, BR10e, DP1 V7, DP2 obs head); output-only layers that do not change bench CRPS (GX21, GX24d, GX12 flag, GX16 chain kernel) are checked by their own tests, not in the CRPS stack. The combined phase runs them stacked against ra78h_tz1k on DEV 2022-23, then by leave-one-out from the full stack to find what each one adds.
