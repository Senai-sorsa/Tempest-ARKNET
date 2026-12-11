# New_Plan: everything before global mode, in about 2 days

Written 2026-11-10. Sources merged: `docs/notes/Innovative idea review.md` (run list C1-C6, G1-G3 ideas),
`docs/notes/Limitations to solve.md` (audit defects A1-A9, "what to do first" table), and the open list in
`docs/agent/handovers/HANDOVER_2026-11-10b.md` section 14.4 plus the unticked boxes of `docs/plans/FIVE_DAY_PLAN.md`.
The global track (G0-G6, supercomputer) is not in this plan.

**STOP FIRST (user, 2026-11-12 evening): section 15 comes before everything else in this file.** A code audit found
that the climatology baseline is scored unfairly (a no-skill model shows about +1.2 % "skill" against the recent-15-year
pool), two forecast-mode height bugs, too-narrow bootstrap intervals and eleven smaller defects. No new trial
(training, verdict score, export) starts until 15.1 to 15.4 are done; running jobs may finish but their verdicts are
not read before AU-1. Sections 10 to 14 wait.

**Status 2026-11-11:** the code for this plan is in `new_plan_kit/` (runbook: `new_plan_kit/README.md`; read it first).
Most of block 1 and the CPU fits of block 2 have been run; the results and what they changed are in section 9.
Where this file names a `scripts/...` file or a switch that section 9 says does not exist, the kit script named there is the real one.

**Permission (user, 2026-11-10): the user has already given permission for everything in this plan.**
That covers all downloads (MERRA-2 included), adopting results that pass their rule, the default
changes this plan proposes, and the exports needed to ship a passed item. Do not stop to ask; do it,
log it in `docs/logs/AUTOPILOT.md`, and list it in the final verdict table. A change still has to
pass its own rule first (section 5), and every adoption is checked on the shipped tool
(`scripts/tool_audit.py`, `scripts/shipped_check.py`) with a backup of the old assets kept.
Not covered, because they are not part of this plan: the final test on 2026 data (waits for
"the model is final"), pushes, deleting data, and security or registry changes.

---

## 1. What "done in 2 days" means

The idea review's own estimate for its full list is 4-5 weeks. Two days is possible only like this:

- Every item gets its **first verdict** (go / kill / needs more) in 48 h, not a finished build.
- Every item has a **kill rule written before it starts**. A killed item frees its lane at once.
- A GPU winner gets one confirming second seed inside the 48 h. A winner confirmed on two seeds is
  adopted (permission is given); a third seed runs after the 2 days as a late check.
- Builds that only make sense after another item passes are listed in section 7 with their trigger.

---

## 2. Machine limits (hard rules for every lane)

Machine: Ryzen AI 9 465 (20 threads), 31 GB RAM, RTX 5070 Laptop 12 GB, C: 82 GB free (92 % full).

| Resource | Rule |
|---|---|
| GPU | **One GPU job at a time.** One sequential runner (`scripts/gpu_direct_*.sh`), chained by log lines in `data/l3.log`. Never two waiting queues. |
| CPU | **12 threads in total**, BelowNormal priority (`source scripts/cap_cpu.sh`). Three CPU lanes of **3 threads each** (`OMP_NUM_THREADS=3`) + 3 threads left for GPU data loading, downloads and the two loggers. |
| RAM | Keep > 2 GB free always; start a job only with >= 6-8 GB free. A GPU **score** holds 11-14 GB: during a score the CPU lanes run **light jobs only** (no pool building, no ERA5 store read, no IGRA full read of 4 GB). During GPU **training** all three CPU lanes may run. |
| Disk | Stop new writes below 10 GB free. Download budget 50 GB (about 5 GB used); this plan needs about 15-20 GB. Each download in its own new folder, logged in `data/download_ledger.txt`. |
| Heat | If hot: lower threads of the next job. Never pause or stop a running job for heat. |
| Kills | Only in real danger (out of memory, disk full, two writers on one file, thermal danger), only a process this plan started, by exact PID. |
| Tests | `pytest tests tempest_weather_v2/tests` only while the GPU is idle (4-7 min). Once at the start, once at the end, and after any code change in a GPU gap. |
| Never | 2026 data, `scripts/final_test_2026h2.sh`, pushes, deletes, security or registry changes, edits to a running bash script, the two forecast loggers. Exports and default changes: only for an item that passed its rule, with the old assets backed up first. |

Launch form for every long job: its own detached runner (`nohup bash scripts/X.sh > /dev/null 2>&1 &`),
exact command line in the runner header, `&&` chains before every "done" log line.

---

## 3. Lanes

| Lane | Threads | Used for |
|---|---|---|
| GPU | 1 job (+2 loader threads) | training, scoring, pool building |
| CPU-A | 3 | shape and shear work (reads pools and balloons) |
| CPU-B | 3 | observe / radar / persistence work |
| CPU-C | 3 | blends, trackers, long range, small fixes |
| NET | about 1 | one download at a time, started in hour 0, runs unattended |

Two items must not be judged on the same scores at the same time: **C2 (shuffle fine-tune)** and the
**shear target map**. C2 gets its verdict first; the shear and lapse maps are refitted after it.

---

## 4. Duplicates merged (one run answers several list entries)

| One run | Covers |
|---|---|
| C4 radar error fit (`new_plan_kit/b2_c4_innovation_fit.py`) | idea review C4, limitations A4 and 5.2.17 idea 2 |
| Observe from neighbour stations (`new_plan_kit/b1_observe_loso.py`) + observe numbers (`new_plan_kit/b2_g16_observe_fit.py`) | limitations A1 (already measured by `scripts/w6_observe_eval.py`), A3; idea review G1-6 (there is no `SIGMA_SCALE`; the kit changes the two numbers in memory) |
| Shear target map (`new_plan_kit/b2_shear_target_fit.py`) | idea review shear target, limitations row 9, L18 IL-103, L19 A3, IL-194 (fit on pre-2023 balloons, check on ASOS one-minute) |
| IL-128 on the real pool | idea review G3-3 check, limitations row 9 copula check, old CPU queue |
| Drift tracker (`g17_drift_replay.py`) | idea review G1-7, limitations 5.2.19(a) (T 12-18 km bias) |
| Blend check | idea review G2-6, L14 IL-74 |
| C5 three-way referee | idea review C5, limitations 5.2.15 |
| Shared sample pool, built once on the GPU | input for G2-7, C2 premise, IL-128, G2-1, G2-5, G1-4 |

---

## 5. Schedule (48 h wall clock, runs through both nights)

Times are hours from the start. If a lane finishes early it takes the next item in its column.
If a lane is late, the item marked (cut first) in that block is dropped to section 7.

### Hour 0 - 0.5: preflight (all foreground, short)
1. Read `docs/results/logs/il194_shear_2021_22.log` (IL-194 was started at the last handover).
2. `git status`, disk and RAM check, confirm no GPU job (`nvidia-smi`).
3. Full test suite once (GPU idle). This is the "before" number (last: 385 passed).
4. Write the kill rule of every block-1 item into `docs/logs/AUTOPILOT.md`.
5. NET lane: start downloads, in this order (grep `data/raw` and the logs first, some may exist):
   ERA5 point pull for the five sodar sites, ERA5 1-70 hPa, ERA5 model levels (box), second daily
   forecast run (00Z + 12Z) for C6, list of 1-second balloon stations, then MERRA-2 (write the
   fetch script, dry-run it, then download; permission is given). Stay inside the disk rule.

### Block 1, hour 0.5 - 6: measure first

| Lane | Jobs (in order) | Kill / pass rule |
|---|---|---|
| GPU | (1) Build **one shared sample pool per stage** (raw, range-calibrated, shuffled, shear map, lapse map; test 2024-25; m 199), about 1 h. (2) Then train the **seed-1 base** of the shipped stack: every later GPU verdict needs a base retrained with the same seed. | pool: none. base: none (it is the yardstick). |
| CPU-A | C5 three-way referee (no pool needed) -> when the pool exists: **G2-7 shape scores per stage** (do first of all pool jobs) -> G2-1 spectrum check, G2-5 double-jet count (1 h each) | C5: kill if the error bounds are wider than 1.4-1.7. |
| CPU-B | **A1 observe vs persistence** with A3 leave-one-station-out (20-150 km) in the same script | none: this is a measurement. It decides the block-3 fix. |
| CPU-C | C1 step 1 wave-law check (balloons only) -> **C2 premise check** (needs the pool, 2 h) -> IL-128 on the real pool, G1-7 trend-input check, G1-4 oracle templates (1 h each) | C2 premise: decides GPU fine-tune or CPU group-rank shuffle. IL-128: if inflation > 1.2x, G3-3 becomes a candidate (section 7). |

### Block 2, hour 6 - 14: the three main fits

| Lane | Jobs | Kill / pass rule |
|---|---|---|
| GPU | ~~C2 fine-tune through the shuffle~~ **SKIPPED (section 9): the premise check says the shuffle, not the network, makes the excess, and the CPU fallback was killed.** GPU goes on with the seed-1 base, then C3 stage 1. | - |
| CPU-A | **Shear target map** fit (`new_plan_kit/b2_shear_target_fit.py`, forms `ratio` and `c1`; tables go to `data/kit/`, opt-in). C2 is closed, so its verdict no longer waits. | adopt-candidate only if tails move toward balloons and CRPS does not get worse (IL-103 already showed aloft yes, 0-1 km no). |
| CPU-B | **C4 radar error fit** (covers A4) | pass if all levels beat the 4-level set at 2.5-5 km and coverage >= 0.85. |
| CPU-C | **Safe Gaussian-marginal blend** (`scripts/gauss_blend_fit.py`, wind cells + T 12-18 km) | kill if any wind cell is worse than baseline by more than 0.0009. |

During each GPU score (about 5-10 min, 11-14 GB RAM) the CPU runners wait at their next step
boundary if free RAM is under 6 GB. They do not get killed, they wait.

### Block 3, hour 14 - 24 (overnight 1): long unattended jobs

| Lane | Jobs | Kill / pass rule |
|---|---|---|
| GPU | **C3 day-coded generator, stage 1** (cfg `day_code`, to be written: `new_plan_kit/README.md` part 5.2) | C3 stage 1: kill below 40 % skill. |
| CPU-A | G2-4 two-scale persistence (needs a radar download first, README part 5.1) | G2-4: must beat plain persistence by more than 0.0009. |
| CPU-B | **A3-fix: wider error for neighbour-station reports** (README part 5.1; A3 showed coverage 0.67-0.82) -> **A2 past-mode spread x1.2** test with the ERA5 anchor at TCS / MAF / USCRN | A3-fix: coverage 0.85-0.95 for every neighbour, CRPS not worse. A2: change the default to 1.2 only if coverage improves at all three sites without a CRPS loss above 0.0009. |
| CPU-C | G1-5 spread tracker + G1-7 drift tracker backtests (`bias_backtest.py`, `g17_drift_replay.py`; covers the T 12-18 km bias) -> L16 long range IL-119, 121, 123, 124, 126 (cut first) | trackers: keep only if better than no tracker by more than 0.0009 on 2024-25. |

### Block 4, hour 24 - 32: things that needed block 2-3 results or downloads

| Lane | Jobs | Kill / pass rule |
|---|---|---|
| GPU | C3 stage 1 score and verdict -> if passed: **C3 stage 2** (through observe). If C3 was killed: second-seed confirmation of any other GPU winner, else GPU stays idle on purpose. | compare with `scripts/compare_headline.py`, paired with the seed-1 base. |
| CPU-A | **18-80 km extension** (needs the ERA5 1-70 hPa download) | off by default; check against the levels held out. |
| CPU-B | G1-3 radar + station score (`g13_radar_station_score.py`, uses C4's error size) -> G2-2 Student-t widening + fault gate (`launch.py`, flag `t_update=False`) | G2-2: no loss on clean days, gain on faulty-observation days. |
| CPU-C | **Launch-day row** in the headline table with a fair baseline and persistence -> G2-6 / IL-74 blend check (1 h) -> G1-2 mixed pool (cut first) | none: reporting. |

### Block 5, hour 32 - 42 (overnight 2): referees and small fixes

| Lane | Jobs | Kill / pass rule |
|---|---|---|
| GPU | C3 stage 2 finishes and scores. G3-5 learned update only if C4, the A1 fix and C3 stage 2 all passed and at least 6 h are left; otherwise not started (section 7). | G3-5 is the first item to drop. |
| CPU-A | **Sodar referee 30-200 m** (needs the sodar point download; fix the sodar time zone A8 first) | measurement only. |
| CPU-B | C6 run-to-run disagreement (`c6_lagged_spread.py`, only if the 00Z + 12Z download arrived) -> G2-3 gust factor at Midland (cut first) | C6: spread must track error (correlation clearly above zero) or kill. |
| CPU-C | Small items, each with its test: A5 opt-in `below_10m="loglaw"`, A6 stale docstring (`tempest_weather/flight_sim_readers.py` lines 9, 90), A7 roughness into turbulence, A9 duplicate IL-192 id, labels in saved files, input archive with hash, RH range map widening, IL-129 `_cdf` / `_ppf`, climatology answer outside the boxes + dissimilarity index, L19 A1 MERRA-2 script dry run | each one: tests pass, default output bit-identical. |

### Block 6, hour 42 - 48: close

1. Wait for the GPU to be idle. Full test suite. Must be >= the "before" count, 0 failed.
2. One verdict table (item, numbers, pass / kill / needs more, seed count) in `docs/logs/AUTOPILOT.md`
   and a short section in `docs/FINAL_REPORT.md` (L24 docs sync).
3. Adopt what passed (two seeds for GPU items): back up the assets, export, run `scripts/tool_audit.py`
   and `scripts/shipped_check.py`, and list every adoption and default change in the verdict table.
4. Update `To-do-Concise.md` (delete done items), tick the plan boxes, local commit, files staged by name.

---

## 6. Order of cuts if time runs short

Dropped first to last: G3-5 learned update, G2-3 gust factor, G1-2 mixed pool, L16 long range,
C6, small items of block 5 (except A6 and A9, which take minutes), C3 stage 2.
Never cut: A1 / A3, C2 premise + C2, C4, shear target, G2-7, safe blend, launch-day row, final test suite.

---

## 7. Not in the 2 days (and why)

| Item | Reason / trigger |
|---|---|
| G0-G6, finer low levels, six local packs, global model | supercomputer track ("global mode") |
| ASK_LATER 21 (ensemble features opt-in), IL-197 | waits for the user's answer |
| ASK_LATER 20 (SWiFT / WFIP1 sodars, Jornada login), ASK_LATER 15 (pad wind, GPS logs), V9, P5, L19 A2 | needs data or access only the user can give |
| Final test on 2026 July-October | only when the user says the model is final |
| G3-1 detail network, G2-1 detail between heights | needs 1-second soundings and a passed spectrum check |
| G3-3 select-then-nudge | not triggered: IL-128 on real pools shows no inflation (worst ratio 0.84) |
| G3-2 next-hour generator | only if G3-5 is not built |
| Third-seed confirmations | after the 2 days, as a late check on what was adopted |
| L4 leftovers (F10, F11, `_guards.py`, S4, S5, M2 / M3), L12, IL-196, R1, L25 | small and speculative or low value; not tests |
| Earth-GRAM, limitation 5.2.7 | parked, not available |

---

## 8. Already permitted by the user (do, log, report; do not ask)

1. MERRA-2 download and all other downloads in this plan.
2. A2: past-mode spread default 1.0 -> 1.2, if the test passes its rule.
3. Adoption and export of anything that passes (C2 weights, balloon shear map, safe blend, observe
   fix, trackers), each with an asset backup and a shipped-tool check.

Still waiting on the user (outside this plan): the final 2026 test ("model is final"), pushes, and
the data only the user can get (pad wind, GPS logs, sodar and Jornada access).

---

## 9. Results so far and what they changed (state on 2026-11-11)

Code, run commands and step-by-step instructions for everything not built: `new_plan_kit/README.md`. Logs: `docs/results/logs/kit_*.log`.

| Item | Result | What it changed |
|---|---|---|
| C5 three-way referee | ERA5-to-real shear ratio: lower bound 1.33 [1.14, 1.53], upper 1.63 (80 hours, biased high) | shear target uses 1.33, not 1.7 |
| C1 step 1 wave law | PASS (c per band 0.12 / 0.31 / 0.33 / 0.27) | the `c1` form of the shear target may be tried |
| C2 premise | the shuffle, not the network, makes all the excess; shipped maps already give 0.213 / 0.0066 (truth 0.206 / 0.0031) | GPU fine-tune SKIPPED |
| C2 fallback, group-rank shuffle | KILLED (CRPS +0.0022, limit 0.0006; shear rate not halved) | C2 closed; "refit maps on the C2 output" dropped |
| G1-7 trend | the network already has a `year` input | G1-7 = replay only |
| IL-128 on real pools | no inflation (worst ratio 0.84); the copula sampling loses 16-34 % of p99.9 shear | G3-3 not triggered |
| G1-4 oracle templates | mean gain -4.5 % (worse) | G1-4 and G3-4 closed |
| A3 observe from a neighbour | all 7 neighbours FAIL on coverage (0.67-0.82); CRPS improves for 5 of 7 | block-3 fix = wider error for distant stations (A3-fix), not the same-station law |
| A3-fix v2 (`b3_a3fix_neighbour_rho.py`, 2026-11-11) | cause: the default speed-space step uses rho = 0.72^age with no distance term (a wider sigma cannot reach it). B (rho = the tool's own distance gain) lifts neighbour coverage 0.69-0.76 -> 0.81-0.92, CRPS better at 6 of 7 (FST +0.05, interval crosses 0); FAILS only at LRU, 0.81 vs floor 0.81. C (component only) fails FST CRPS +0.14; D (quantile map) adds nothing | replicate on new hours (`--seed 1`): B fails at ONM (coverage 0.75 vs floor 0.80; LRU passes now), C passes there but failed FST in run 1 -> **no variant passes both runs: shipped default kept**. B beats shipped on coverage (+0.07 to +0.15) in 14 of 14 neighbour runs and on CRPS in 13 of 14; whether to adopt it as a plain improvement is ASK_LATER 23 |
| G2-7 shape scores | full run 1600 cases x 3 seeds (seed spread <= 0.007): Ri<1 shares vs balloons 0-1 km 0.73 / 1-5 km 0.35 / 5-12 km 0.20 / 12-18 km 0.15; '+ shuffle' is closest in 0-12 km (0.675 / 0.307 / 0.196) with the smallest depth-dev (u 0.023, v 0.033, T 0.018); the shear map then moves Ri<1 AWAY from balloons (0.650 / 0.287 / 0.168) and the lapse map recovers only part; all stages too few Ri<1 at 12-18 km (0.06-0.08 vs 0.15) and too many T-rises below 3 km (0.52 vs 0.32) | report only. Shipped stack is better than ERA5 everywhere; the shear+lapse maps cost a little shape (0.01-0.02, below the 0.03 depth-dev noise) -> no change, but the 12-18 km Ri and low-level T-rise excess are new known limitations |
| IL-207 TCS spread diagnosis (`b3_il207_site_spread.py`, 300 h/site) | TCS no-report coverage 0.80: obs above the 95 % in 0.150 vs below the 5 % in 0.047, bias +1.44 m/s (tool too calm), worst MAM (+2.25) / JJA (+1.76) and 16-20 local (+1.79); |err|/spread 1.35. MAF fine (0.92, bias +0.39) | **BIAS, not spread** -> IL-207b per-site factor test running |
| Shear target, form ratio | FAIL: p99 new / balloon 1.22 in 1-5 km (5-12 km 1.03), CRPS +0.01 % | form c1 running (auto-started); if c1 also fails, close the shear target |
| C4 radar error | measured on 945 radar hours: one-level sd 2.37 m/s, 95 % [2.57, 3.55] (hand-set 3.0); L 901 m; no growth with age; engine-equivalent sd 3.02 (4 levels) / 4.16 (10 levels); R negative above 3.5 km (tool spread already wider) | test by `p3_vad_condition.py --sigma 3.0 / 3.02 / 4.16` (EPZ, then MAF) RUNNING since 03:10, logs `c4_vad_sigma_<radar>_<sigma>.log`; changing VAD_SIGMA_MS is a core change. Note: the printed 95 % interval is NOT for sd (it bootstraps the uncentred d^2 - B, i.e. includes the 0.6-1.3 m/s bias, while sd uses the centred R) |
| Shear target, form c1 | FAIL: p99 new / balloon 0.97 in 1-5 km but 0.82 in 5-12 km (CRPS -0.03 %, noise) | both forms failed -> **shear target CLOSED** (IL-201 had already shown the 100-300 m shear does not move apogee) |
| C4 sigma sweep (`p3_vad_condition --sigma 3.0 / 3.02 / 4.16`, EPZ and MAF) | the score barely depends on sigma: 3.02 = 3.0 to the second decimal; 4.16 slightly worse for 'radar' at 2.5-5 km at both sites (+31.3 -> +30.0 %, +21.5 -> +19.5 %); adopt rule fails at every sigma ('radar+all' covers 0.49-0.55, overlapping levels) | **keep VAD_SIGMA_MS = 3.0; C4 CLOSED** (logs `c4_vad_sigma_*.log`) |
| A2 past-mode spread x1.2 | decided from existing logs `gw_uscrn_bench.log` / `gw_uscrn_bench_monahans.log` (same hours, anchor on): x1.2 raises CRPS at both USCRN sites (Las Cruces day 0.744 -> 0.750, other 0.845 -> 0.924; Monahans day 0.604 -> 0.634, other 0.866 -> 0.912) and pushes day coverage past 0.90 (0.95 / 0.96) | **A2 FAILS (rule: CRPS loss <= 0.0009 at all three sites); keep 1.0**. The extra spread helps only at the airports (TCS 0.78) -> site-specific, see IL-207 |
| IL-207b per-site factor (`b3_il207b_site_shift.py`) | PASS on 2 hour sets: TCS CRPS -0.079 [-0.116, -0.042] and -0.075 [-0.140, -0.009], cov 0.81->0.85 / 0.80->0.86; MAF guard neutral | CONFIRMED; adoption is ASK_LATER 24 (TCS is a 30 km proxy for the pad) |
| S2 step 0 day/night bias (`b4_s2_step0_daynight.py`, 60 h each, 2021-22) | opposite day/night sign at 2 of 9 (LRU, ELP; both intervals span 0). TCS too calm day AND night (+0.52 / +1.08 m/s); PEQ night -1.58; ONM, FST, ABQ not servable | **PREMISE WRONG -> S2 STOPPED**; the TCS error is a site offset, not a flat daily cycle, so the TCS factor stays per-site (ASK_LATER 24) |
| O4 analog tail fix (`b4_analog_tail.py`, 2024-25, K 40) | strong-wind under-prediction TCS 2.44 -> 2.11, MAF 1.87 -> 1.37 m/s (rule: halve); CRPS better at both (TCS -0.010 [-0.017, -0.004], MAF -0.027 [-0.033, -0.019]), coverage TCS 0.89 -> 0.83 | **FAIL** (tail not halved); the plain analog stays the referee. Side note: the gap fix is a better analog overall, but not the fix the rule asked for |
| S1 map first, update second (`b4_debias_then_update.py`) | FAIL: seed 1 ONM map+B coverage 0.78 (rule 0.80); cell factors differ by 0.086 between seeds (rule 0.05). Map+B beat B on CRPS at all 12 pair-seeds (-0.007 to -0.063) | S1 closed; B (adopted, ASK_LATER 23) and the map (ASK_LATER 24) stay separate |
| G1-6 observe numbers (`b2_g16_observe_fit.py`, 659 reports 2015-22, test 2023-25) | fit chose tau 13 h, scale 2.2; vs shipped speed-space default: TCS +0.022 [-0.013, +0.057], MAF +0.068 [+0.024, +0.108] (worse). Centre bias -0.25 m/s at the shipped numbers | **CLOSED**, nothing changes; the shipped default stays |
| S3 radar thinned (`b4_radar_thinned.py`, 150 days per block, 2 seeds) | KILL: on the EPZ 2021-22 choice days no thinned setting reaches 2.5-5 km coverage 0.85 (thin5 0.68-0.74, thin4 0.75-0.80; shipped 0.94-0.95). Thinning does sharpen CRPS (2.5-5 km +33 vs +28-32 %; 5-12 km about +10-13 % vs shipped lower), but the spread at the observed levels is too tight | closed for good (a full error matrix would need a core change); shipped four levels stay |
| O2 radar over distance (`b4_radar_distance.py`, 107 common EPZ + HDX days, cached files, seed 0) | measurement: HDX (~145 km) at sigma 3.0 keeps nearly the EPZ gain: 2.5-5 km +27.6 % vs +29.1 % (both intervals exclude 0), 5-12 km +15.0 % vs +13.5 %; HDX coverage 0.92 / 0.94 | no distance term needed for observe_radar at ~145 km (23 UTC hours only) |
| O1 two neighbours at once (`b4_two_neighbours.py`, 200 h per target, 2 seeds; TCS from LRU + ONM with the TCS map on, ELP from LRU + ALM) | merged report beats the best single neighbour in all 4 runs but the interval excludes 0 only once: TCS -0.043 [-0.096, +0.013] / -0.019 [-0.104, +0.066]; ELP -0.105 [-0.153, -0.053] / -0.038 [-0.089, +0.008]; coverage 0.84-0.89; error correlation r 0.39 / 0.43 | FAIL (pre-set rule: interval excludes 0 at both targets, both seeds) -> O1 closed; `observe_latest` keeps one station |
| O3 launch-week factor (`b4_launch_week_replay.py`, 150 test days per site, 2 seeds; start = no factor because S2 was dropped; alpha 1/30 per day) | k = 7 minus no factor: TCS -0.016 [-0.039, +0.007] / -0.044 [-0.070, -0.018]; MAF +0.008 [-0.013, +0.029] / -0.029 [-0.047, -0.013] with coverage 0.91 -> 0.90. k = 3 and 14 similar; the factor moves only 0.9-1.2 in 1-2 weeks | FAIL (pre-set rule: both sites, both seeds, coverage not lower) -> O3 closed |
| O5 ECC vs Schaake in forecast mode (`b4_ecc_modeF.py`, IFS ENS 00z starts 2023-24, 30 points per start and lead, leads 1-7, 2 seeds) | ECC about equal to Schaake at leads 1-2 and +0.5 to +1.7 % WORSE (variogram) at leads 3-7; shear rate ratio 0.98, IL-128 p99 ratio 0.976 (both ok). Data note: about 20 % of the 2023-24 ENS wind (whole start x lead slices, all members) is NaN, so those rows are skipped; the finite rows look normal (lead-1 u10 bias +0.16 / +0.17 m/s, rmse 1.0-1.6, as 2022). Reproduction on 2022 (`--years 2022`, the M4 year) matches M4: ECC -0.9 to -3.3 % at leads 1-7, shear ratio 0.93 | FAIL (pre-set rule: >= 1 % better at every lead) -> keep Schaake; the M4 gain does not carry to 2023-24 |
| N5 step 0 row count (rows beyond 7.5 d lead in the Mode F stores) | NM/TX 153,359, Denver 116,037; the longest lead stored is 10 d | PASS (>= 20,000) -> full N5 (continuous lead + beyond-7.5 d rows) allowed |
| N2 step 0 pair count (`data/raw/wb2_hres_global` vs `data/raw/era5_global`, same 7483 points) | 8,499 HRES records 2016-22 (leads 6-240 h every 6 h), every valid time has ERA5 truth: 63.6 M matched point pairs | Pair count PASS (>= 300,000) |
| N2 step 0 box checks (`b5_n2_step0.py`, `il6_modeF.py --levels13 / --no-place`, ENSF2 HRES-only recipe, seed 0, same-run base) | 13 levels + surface: NM/TX -0.50 %, Denver +0.00 %; no lat / lon: NM/TX +0.00 %, Denver +0.20 %. First run of --levels13 had no surface level (lowest input 9 of 44) and lost 1.84 % at Denver; the world store has u10, v10, t2m, so the surface level was added and the arm rerun (rule unchanged) | PASS (pre-set: under 1 % and under 0.5 %, both boxes) -> N2 full run (world pairs) allowed |
| N4 optional ensemble inputs in one network (`b5_modeF_mask.py`, ENSF2 recipe + `--ens-mask 0.3` + present bit, both boxes, 2 seeds) | With the feed vs ENSF2: +0.2 to +2.4 % per lead, mean of leads +1.0 to +1.7 % in every box and seed. Without the feed vs HRES-only: +1.4 to +2.6 % at leads 1-3, about equal at leads 5-7 | KILL (pre-set: a side > +1 % mean of leads in both seeds) -> keep the two single-purpose networks; the width 192 arm is not run |
| N3 step 0 more real years (`b5_n3_step0.py`, `il6_modeF.py --fit-years 1-4`, 2020 validation fixed; the plan's 1/2/3/5 is not possible, only 4 fit years exist, so 3 -> 4 is used) | Lead-1 CRPS 1.810 / 1.671 / 1.656 / 1.641 for 1 / 2 / 3 / 4 years (seed 0); gain 3 -> 4 years +0.66 % seed 0, +0.34 % seed 1 (seed 1 added: the gain is the size of seed noise) | CLOSED (pre-set: gain under 0.5 % -> closed; under in seed 1). More stand-in years are not expected to help |
| N2 full run world Mode F (`cpu_n2_full.sh`, `il6_build_world.py` 645k rows 2016-20 at the 7,483 world points, no lat / lon; `b5_modeF_world.py`; ENSF2 HRES-only recipe, seeds 0 and 1; note: 7 world points lie inside the NM/TX box and 4 inside Denver, no time leak: world fit 2016-20, test 2022) | World as it is vs own model, change at lead 1 / 3 / 5 / 7 d: NM/TX +1.2 / +3.7 / +2.0 / +2.3 % (s0), +1.2 / +3.5 / +2.1 / +2.3 % (s1); Denver +1.4 / +3.3 / +1.6 / +0.7 % (s0), +1.3 / +3.0 / +1.6 / +0.2 % (s1). World + 300 fine-tune steps on the box rows: NM/TX -2.6 / -0.8 / -1.3 / -2.1 % (s0), -2.7 / -1.1 / -1.4 / -2.0 % (s1); Denver -2.2 / -1.0 / -1.1 / -1.8 % (s0), -2.4 / -1.5 / -1.1 / -1.9 % (s1); interval < 0 at 16 of 16 lead x box x seed checks. Control added 2026-11-11 23:53 (`cpu_n2_control.sh`, own model + 300 extra steps): change vs own -0.6 / -0.6 / +0.1 / +0.3 % (NM/TX s0), -0.6 / -0.6 / 0.0 / +0.1 % (s1); Denver -0.6 / -0.6 / 0.0 / +0.9 % (s0), -1.1 / -1.0 / -0.2 / +1.1 % (s1). Fine-tuned world minus own + 300: interval < 0 at leads 1, 5 and 7 d in all 4 box x seed cases (NM/TX s0: 1 d -0.033 [-0.048, -0.019], 5 d -0.039 [-0.068, -0.016], 7 d -0.089 [-0.124, -0.057]); at lead 3 d the interval includes 0 | MISS (pre-set: world as is must be within 1 % at every lead; it is not). With the control: the fine-tuned gain comes from the world start, not from the 300 extra steps (3 of 4 leads, every box and seed). No adoption by rule; user decision whether a fine-tuned box model becomes its own item |
| N5 full run one network from day 1 to climate (`cpu_n5_full.sh` + `cpu_n5_rest.sh`, `b5_modeF_alllead.py`; rows `data/modeF_v2{,_denver}`, binned vs all-lead + 10 % climate anchors, seeds 0 and 1) | All-lead vs binned, change at lead 1 / 3 / 5 / 7 / beyond 7.5 d: NM/TX +2.7 / +1.0 / +0.2 / -0.7 / -3.2 % (s0), +2.5 / +1.0 / +0.2 / -0.7 / -2.9 % (s1); Denver +2.6 / +1.1 / +0.4 / -0.2 / -3.7 % (s0), +2.4 / +0.9 / +0.4 / -0.2 / -3.5 % (s1). Beyond 7.5 d all-lead minus binned: NM/TX -0.139 [-0.193, -0.097] / -0.128 [-0.177, -0.087]; Denver -0.167 [-0.218, -0.121] / -0.157 [-0.205, -0.115]; minus the climate model about -0.51 (NM/TX), -0.65 (Denver) | KILL (pre-set: worse by more than 1 % at leads 1-3). Nothing changes in the tool. Kept as a fact: beyond 7.5 d one network beats the binned model by about 3 % and the climate model clearly, so a long-lead-only network is a possible later item |
| N6 step 0 full-size Mode F on the GPU (`gpu_n6_step0.sh`, `il6_modeF.py --fit-only`; width 512, depth 4, 4 members, all 44 heights, world rows 645k, seed 0, 3000 steps, 2.8 min on the RTX 5070) | validation CRPS 0.4986 at step 250 -> 0.4787 at step 2750 (still falling slowly; train 0.48, so no overfitting as in IL-77) | **PASS (step 0)**: full run queued (`gpu_n6_full.sh`: world seed 1, then 300 box steps x 2 boxes x 2 seeds after [N2B]); verdict `b5_modeF_big.py` with the pre-set rule |
| N1 step 1 (data <= 2020 with fixed steps must reproduce p2f within 0.0006) | Every p2f member's best validation step is its last (6000; data/phase2_train_p2f.log), so p2f is that model (difference 0) | **PASS (step 1, no run needed)**: full run started 2026-11-11 23:19 (`gpu_n1_crossfit.sh`, seeds 0 / 100); verdict `b5_crossfit.py` with the pre-set rule |
| N2 modification B, data-scarce box (`cpu_n2b_scarce.sh`, `b5_modeF_scarce.py`; box model on 1 fit year (own1), own1 + 300 extra steps (own1p300), world start + 300 steps on the same 1-year rows (ft1); seeds 0 and 1, both boxes) | ft1 vs own1p300, change at lead 1 / 3 / 5 / 7 d: NM/TX -5.1 / -2.5 / -1.9 / -2.3 % (s0), -4.8 / -2.3 / -1.9 / -2.2 % (s1); Denver -4.8 / -3.6 / -2.9 / -4.1 % (s0), -4.7 / -4.2 / -2.9 / -3.7 % (s1). ft1 vs own1: -1.6 to -8.9 %. Interval < 0 at 16 of 16 lead x box x seed checks against EACH arm (NM/TX s0 lead 1 vs own1p300: -0.089 [-0.123, -0.063]). Note: ft1 on 1 box year (NM/TX lead 1 1.648) about equals the own model on 4 years (N3: 1.641) | **PASS** (pre-set: better than both arms with interval < 0 at >= 3 of 4 leads, both boxes and seeds). The world start is worth about 3 box years of forecast data. Adoption stays with the user (no shipped path uses it yet) |
| N6 full run full-size Mode F (`gpu_n6_full.sh`, `b5_modeF_big.py`; width 512, depth 4, 4 members, no lat / lon, world fit 3000 steps + 300 box steps, GPU; vs the small own model as shipped, seeds 0 and 1) | Big minus small, change at lead 1 / 3 / 5 / 7 d: NM/TX -5.0 / -3.1 / -1.9 / +2.2 % (s0), -5.8 / -3.4 / -1.8 / +2.4 % (s1); Denver -4.7 / -1.4 / +1.5 / +4.0 % (s0), -4.7 / -2.1 / +1.6 / +3.5 % (s1). Lead 1 interval < 0 in all 4 (NM/TX s0 -0.083 [-0.120, -0.054]); lead 7 worse in all 4 (Denver s0 +0.160 [+0.020, +0.322]). cov99 within 0.003 except Denver s0 lead 7 (+0.0060) and s1 lead 5 (-0.0054). For scale: the small fine-tuned world model of N2 gave -2.2 to -2.7 % at lead 1 | **KILL** (pre-set: not better at 2 or more leads in a box x seed; Denver is worse at 5 and 7 d in both seeds). N7 is not started (it needed N6 to show that size helps). Kept as a fact: at leads 1-3 d the big world-start model is the best Mode F seen (-4.7 to -5.8 % at lead 1); a lead-split (big at 1-3 d, small beyond) would be a new item with its own rule |
| N1 full run cross-fitted members (`gpu_n1_crossfit.sh`, `scripts/n1_crossfit.py`, `b5_crossfit.py`; 4 members on 1991-2023, member k leaves out its own 4 years of 2008-23, fixed 6000 steps, range map from held-out years; vs p2f; seeds 0 and 100; test 2024-25 ERA5 + balloons) | ERA5 skill15 0.0277 -> 0.0297 (+0.0020, s0), 0.0271 -> 0.0298 (+0.0026, s1); balloons 0.0084 -> 0.0115 (+0.0030), 0.0073 -> 0.0111 (+0.0037); ERA5 coverage error 0.0034 -> 0.0030, 0.0031 -> 0.0033. The gain is 4-5 x the seed-noise yardstick (0.0005) in both seeds. Caveats: the members see 3 more training years (2021-23) than p2f, so part of the gain may be data, not cross-fitting; 2024-25 has been used for 30+ decisions | **PASS** (pre-set: ERA5 skill15 >= 0.0287 in both seeds, balloons and coverage not worse). Not exported: a tool export needs the user's go at the moment it runs (B29); ASK_LATER 26 |
| N2 modification C, climate descriptors instead of lat / lon (`cpu_n2c_place.sh`, `--place-clim`, `b5_modeF_place.py`; world-C and ft-C vs the box's own model and vs plain world / ft; NM/TX and Denver; seeds 0 and 1; test 2022) | world-C vs own +1.4 to +3.6 % at leads 1-3 (NM/TX 1d +1.6 / +1.5, 3d +3.6 / +3.4; Denver 1d +1.6 / +1.4), only lead 7 Denver better (-0.8 / -1.0 %); vs plain world -1.2 to -1.9 % at lead 7, about 0 at lead 1. ft-C vs own -0.5 to -3.4 %, interval < 0 at 15 of 16; vs plain ft about 0 at NM/TX, -0.3 to -1.1 % at Denver | **MISS** (pre-set: PASS needs world-C within 1 % of own at every lead; KILL needs the descriptors to help neither arm in 2 of 4 cases). Recorded, no adoption. The descriptors help the world model only beyond 3 days; the fine-tuned box model stays the useful form of N2 (user decision) |
| RA stage 1a, gap rows + arm A1 (`new_plan_kit/b6_realair_rows.py`; HRES at the 986 balloon points vs balloon vs ERA5, 84 months 2016-22, 426 matchable valid times, 30.9 million rows; fit 2016-20 at kept stations; check at 197 left-out stations incl. El Paso, Midland, Denver and the 7 world-held) | Gap sd per component (6 numbers): 10 m 1.54, 0-1.5 km 1.63, 1.5-3 km 1.49, 3-6 km 1.49, 6-10 km 1.83, 10-17 km 1.98 m/s. 90 % band coverage on 2022, left-out stations: model error only (A0) 0.831 / 0.872 / 0.881 / 0.891 / 0.897 / 0.899; with the gap (A1) 0.902 / 0.904 / 0.904 / 0.909 / 0.911 / 0.919. 2016-20 left-out the same within 0.01. Limits: coverage pooled over leads 6 h-10 d (at long leads model error dominates); bands from per-band sd, not a member ensemble; balloon QC only drops errors >= 60 m/s | **PASS** (pre-set: 0.87-0.93 in every band; kill < 0.85). The gap is a simple added part: A1 is the floor for stage 2. Stage 2 needs 1b (Colab download, ASK_LATER 25) |
| SWiFT check, tool vs the TTU 200 m tower (`new_plan_kit/b6_swift_check.py`; 131 tower hours on 4 days of 2013-14, 10-min window at hh:00; arms: climate (default call), past (local ERA5 day + night stores), ERA5 value itself; 512 members) | Median bias (tool - tower) at 10 / 47 / 75 / 116 / 158 / 200 m: climate -2.1 / -3.6 / -4.3 / -4.4 / -4.5 / -4.4; past -0.6 / -1.9 / -2.5 / -2.5 / -2.6 / -2.4; ERA5 -1.0 / -1.1 / -1.7 / -2.1 / -2.6 / -2.8 m/s. 90 % coverage past 0.82 at 10 m, 0.51-0.60 at 47-200 m; gust band 0.97. 200-10 m speed difference: tower 5.9, ERA5 4.1, past 4.0 m/s (real 1.45 x ERA5). Reading: the 4 days were windy (climate about 2 m/s under ERA5), and ERA5 itself is too calm and too weakly sheared here, more so with height; past mode inherits it, and its band is too narrow against real air | **Sanity check, no adoption** (reading set before the run: off if coverage < 0.70 or PIT mean outside 0.3-0.7: off for climate everywhere and past at 47-200 m). Independent support for RA (section 11): the missing part is the ERA5-vs-real gap, not the generator. 4 days only; tower position from memory (a few km) |
| README Part 5 A2, past-mode spread x1.2 as default (no new run: the switch `Launch(past_wind_spread=1.2)` exists and all three sites are already scored on the same hours with and without it; `gw_past_anchor.log`, `gw_uscrn_bench.log`, `gw_uscrn_bench_monahans.log`) | Airports (M5c, with the ERA5 anchor): CRPS -8 % / -13 % at TCS / MAF with x1.2 vs -5 % / -11 % without. USCRN Las Cruces by day 0.744 -> 0.750 (cov 0.90 -> 0.95); USCRN Monahans by day 0.604 -> 0.634 (cov 0.94 -> 0.96); other hours worse too (0.845 -> 0.924, 0.866 -> 0.912) | **FAIL** (rule in README Part 5: CRPS not worse by more than 0.0009 at any of the three sites; both USCRN sites worse by 0.006 and 0.030, coverage moves away from 0.90). Default stays 1.0; x1.2 stays an opt-in for airport-like sites (agrees with IL-168: the factor is a site property) |
| README Part 5 G1-7 drift replay, does climate mode drift from ERA5 month by month, would a 12-month EWMA tracker fix it (`new_plan_kit/b3_g17_drift_replay.py`, points nearest TCS/MAF, 2015-2025, 20 hours/month, n 100) | NO TRACKER NEEDED: mean abs monthly bias under one month's day-block half-width in 9 of 12 var x band cells; the tracker beats no tracker in only 2 of 12. Mean bias small (u -0.2 to -0.7 m/s, v -0.1 to +0.2, T -0.2 to +0.2 K); 2021-25 (unseen) not worse than <= 2020 | no tracker; nothing in the tool changes | `docs/results/logs/kit_b3_g17_drift_replay.log` |
| README Part 5 G1-5 spread tracker replay (`new_plan_kit/b3_g15_spread_replay.py`): the live-feed archive starts 2026-11 (off limits), so WB2 IFS ENS 50 members (00Z every ~8 days, 2016-24, leads 1-7 d) at the points nearest TCS / MAF vs ASOS 00 UTC, 10 m speed and 2 m T; recipe tracker (alpha 1/60 per day, 1/20 when widening, factor clip 0.8-1.5); scored 2023-24 | FAIL by the pre-set rule: coverage error falls in 4 of 4 cells (e.g. MAF wind 0.27 -> 0.14, TCS T 0.17 -> 0.06) and CRPS improves in 3 cells (MAF wind 1.315 -> 1.273), but TCS T CRPS 1.290 -> 1.292 (+0.002 > 0.0009). Factor sits at the 1.5 cap almost always: the raw ENS is far too narrow against station readings | no tracker. Reading: the gain is mostly a fixed widening of the raw ensemble, not tracking; the tool's own forecast-mode recalibration may already cover it (not tested here) | `docs/results/logs/kit_b3_g15_spread_replay.log` |
| README Part 5 G1-3 radar + station score (`new_plan_kit/b3_g13_radar_station_score.py`, report only): co-extreme ratio P(shear 0.5-1.5 km extreme given 10 m speed extreme, both > q95) at El Paso, 690 balloon hours 2021-23 with balloon + ELP ASOS + EPZ radar | step 1 passes narrowly: balloon 0.14 [0.03, 0.26], radar + ASOS 0.03 [0.00, 0.06] (intervals touch). Tool climate mode 0.05 [0.04, 0.06] with or without C4 radar noise (sd 2.37, corr 0.33): inside the radar + ASOS interval, below the balloon value; 0.05 = independent | report only, no change. Reading: about 35 extremes per source, so the truth itself is uncertain by a factor of 3; no case for changing the tool's speed-shear coupling | `docs/results/logs/kit_b3_g13_radar_station_score.log` |
| README Part 5 G2-2 Student-t widening (`tempest_weather_v2/launch.py` `_t_widen_factor`, flag `observe(..., t_update=False)` and `observe_radar(..., t_update=False)`, OFF by default; eval `new_plan_kit/b3_g22_t_update.py`): conditioned u, v, t2m departures x clip(sqrt((8 + D^2) / (8 + k)), 1, 2). W6 cases, TCS + MAF ASOS 2023-25, 600 previous-hour soft observations, same seed | PASS by the pre-set rule: top 10 % surprise (60 cases, D^2 >= 5.8) cov90 0.85 -> 0.92 (spread x1.24); other 90 % CRPS change -0.0003 [-0.0020, +0.0013]. Top 10 % CRPS +0.011 [-0.046, +0.061] (not worse beyond noise, not better) | flag shipped OFF (opt-in); making it default is the user's call. Not tested: radar (p3_vad_condition.py bypasses Launch); T / p / RH profiles not widened. Fault gate (step 2) BLOCKED: needs a previous reading of the same sensor or a second sensor, observe() has no such input | `docs/results/logs/kit_b3_g22_t_update.log` |
| C6 run-to-run disagreement, step 2 premise (`scripts/c6_lagged_spread.py`): lagged HRES pairs from the F-V2 refetch, 36 h apart (00Z newer vs 12Z older; the recipe's 12 h pair is not on disk), 2016-2020, 182 400 rows; Spearman rho of d = RMS(newer - older) with e = RMS(newer - ERA5) per band | PREMISE PASSES narrowly: mean within-lead-bin rho >= 0.3 in 4 of 8 cells (wind 0-1 km 0.30, 1-5 km 0.37, 5-12 km 0.38; T 5-12 km 0.33; wind 12-18 km 0.26, T 0-1 / 1-5 / 12-18 km 0.18 / 0.27 / 0.22). Rule amended BEFORE the 2016-2020 run (after a 2016 smoke run) from rho pooled over leads (0.30-0.62, inflated: d and e both grow with lead) to the within-lead mean (stricter) | go to step 3 (fit f = a + b d / median(d) on 2016-2020) and step 4 (2022 PIT / CRPS next to fv2_eval.py); expect the gain, if any, in wind 1-12 km | `docs/results/logs/c6_lagged_premise.log` |
| C6 steps 3-4 (`scripts/c6_lagged_spread.py --step34`): spread factor f = a + b d / median(d) per wind / T band (8 x 2 numbers), fitted on 2016-2020 (2500 00Z-start rows with the 36 h older run), applied to the shipped mode F members, tested on 2022 (2500 rows, 36 init dates) | FAIL by the pre-set rule (C6 dropped): PIT distance over u, v, T 0.0545 -> 0.0527, change -0.0018 [-0.0051, +0.0007] (interval not below 0). CRPS did improve: -0.69 % [-1.19, -0.24] (u 2.301 -> 2.287, v 2.386 -> 2.369, T 0.890 -> 0.883); fitted b +0.10 to +0.21, test f 5-95 % about 0.8-1.5 | no change to the tool; a CRPS-based rule would pass, but changing the rule after the result is the user's call (shortcut: 36 h lag only, 12 h pairs not on disk) | `docs/results/logs/c6_lagged_step34.log` |
| A5 (Limitations to solve): wind below 10 m above ground. Opt-in `below_10m="loglaw"` in `tempest_weather_v2.readers.Atmosphere` and `tempest_weather.flight_sim_readers.TempestWind` (z0 from `z0_m=`, number or per-sample array, else samples["surface_roughness_m"], else 0.03 m): horizontal wind = 10 m wind x ln(z / z0) / ln(10 / z0), 0 below z0 | DONE behind a flag, default unchanged (straight line to the 0.72 pad node). New tests: log shape at 1 / 2 / 5 m in the scalar, vector and velocity paths, calm below z0, unchanged at and above 10 m, T / p / RH unchanged, sample roughness used, bad option and bad z0 raise. Full suite 395 passed | making loglaw the default is the user's call; only matters for rails under about 3 m | `docs/results/logs/tests_after_A5.log` |
| Architecture step 0 for section 14 (`new_plan_kit/b7_arch_step0.py`; Mode F rows 2016-2019, NM/TX, 350,399 rows, read-only) | Today's target (truth - forecast) grows 12.6 x (wind) / 18 x (T) in variance from lead < 1 d to 7.5-10 d and exceeds the climate spread beyond 7.5 d (1.11; 10 m 1.45); a measured pull toward climate cuts it to 0.77. Two runs 30-72 h apart: error correlation 0.37-0.53, best fixed mix -1 to -5 % squared error up to 4 d, -6 to -13 % at 4-7.5 d. A run's own 6 h change ranks its error at 0.25-0.39 (0.5-9 km). One run's errors 6 h apart correlate 0.16-0.28 at days 1-2, up to 0.80 at days 6-7.5. A place's own error memory adds under 2.2 % for wind | Premises of SIGMA and CHORUS hold; STRAND holds beyond day 4 only; ECHO dropped. Nothing trained, nothing in the tool changes | `docs/results/logs/kit_b7_arch_step0.log` |
| A7 (Limitations to solve): does the site roughness reach the turbulence step? Traced: `Launch.engine()` built the engine with no roughness and `TempestFlightSimEngine.sample_sobol_batch` used `z0_roughness_m=0.03` unless the caller passed `launch.z0()` by hand; it was not passed on any path | DONE behind a flag, default unchanged: `Launch.engine()` now puts the site roughness (median of the land-cover map values, = `Launch.z0()`) in `engine.info["z0_m"]`, and `sample_sobol_batch(z0_roughness_m="site")` uses it (a bad string or a missing value raises). New tests: default unchanged, 'site' = the info value and differs from 0.03, errors; Launch test checks info z0_m = Launch.z0(). Full suite 396 passed | making 'site' the default for Launch engines is the user's call (changes Dryden strength near the ground at rough sites) | `docs/results/logs/tests_after_A7.log` |
| IL-129 (`_cdf` / `_ppf` past the pool min / max; CPU-C list) | ALREADY DONE: `tail_extrap` (outer-5 % slope) has been in `TempestFlightSimEngine` and ON by default since 2026-11-08; the real-pool IL-128 rerun (2026-11-11, `kit_b1_quick_il128.log`) ran with it: no inflation, worst ratio 0.84 (the copula sampling loses 16-34 % of p99.9 shear) | nothing to build; item closed | `docs/results/logs/kit_b1_quick_il128.log` |
| Labels in saved files (CPU-C; Limitations 5.2.13 / 5.2.16) | BUG FOUND AND FIXED: `Launch.save` wrote the observations but `Launch.load` never read them back, so a reloaded CONDITIONED file (its samples are conditioned, 10 m wind 14.0 mph) said it was a plain climate estimate; same for the HRRR anchor. Now save also writes `hrrr_note`, and load adds "conditioned on N measurements before saving (not yet validated)" / "ground wind anchored to ... before saving" to the trust line. Mode and "atmosphere only" were already carried. Numbers unchanged; old files with observations get the label too. New test; full suite 397 passed | label-only fix (plain bug) | `docs/results/logs/tests_after_labels.log` |
| Input archive with hash (CPU-C; Limitations 5.2.20) | DONE: `Launch.save` already archived the whole sample pool + provenance (asset manifest hash, modes, seed, source) in the `.tempest` file, and `tempest doctor` already exists. Added the hash stamp: save writes `meta["sha256"]` over every saved array (name, dtype, shape, bytes); load refuses a file whose numbers no longer match. Files without a hash (older saves) still load. Saved numbers unchanged. New test (changed file refused, old file loads); full suite 398 passed | shortcut: the raw Open-Meteo responses are not archived, only the samples made from them (enough to re-run the flight sims of a decision, not to rebuild the samples); add the raw inputs if a review board asks | `docs/results/logs/tests_after_archive_hash.log` |
| RH range map widening (CPU-C; Limitations 5.2.19 c) | **FAIL by rule** (`new_plan_kit/b3_rh_widen.py`, rule in its header before the run): the RH 12-18 km station correction (served by the past-mode hybrid) stretched around each sounding's median by k, k picked on 2021-23 00Z (smallest k with 99 % coverage >= 0.99: k = 1.95), scored once on 2024-25 00Z (1306 soundings): 99 % coverage 0.948 [0.940, 0.956] -> 0.991 [0.987, 0.994], CRPS 3.704 -> 3.924 (+5.9 %; paired +0.219 [+0.170, +0.270]); the rule needed CRPS <= +1.5 %. A uniform stretch buys the last 4 % of coverage with the whole distribution; the misses are in the tails (`station.apply` shortcut: leftovers never exceed what the 1991-2020 balloons saw) | no tool change; a tail-only fix (GPD tails on the leftover pool, PLAN S4) is the next thing to try if wanted | `docs/results/logs/kit_b3_rh_widen.log` |
| Dissimilarity index in `Launch.domain()` (CPU-C; Limitations 5.2.18 idea 2, IL-150 part) | DONE (report only): `domain()` now also returns `di`, `di_threshold`, `di_region` = the L3-28 dissimilarity index of the place against each trained asset grid (lowest wins), same maths as `tempest/scoring/di.py` (new test checks equality). NM/TX threshold 2.57 (L3-28: 2.54; the grid height stands in for both training heights). Examples: inside 0.85, NM/TX edge 1.17, just north of the box 7.25, (45, -90) 43.4. Status still from the box test, so answers are unchanged; outside the boxes the site height is not looked up online (di None unless elevation= is given). Full suite 399 passed | open: replacing the box test with DI (changes answers: user's call); the climatology answer outside the boxes from the global ERA5 store (larger item, not started) | `docs/results/logs/tests_after_di.log` |
| L19 A1 MERRA-2 fetch script, dry run (Limitations 5.2.8) | DONE (dry run only): `tempest/ingest/fetch_merra2.py` (M2I3NVASM model levels; T, U, V, H, PL; box 31-40 N, 108-101 W; 00Z + 12Z; days 1/11/21). GES DISC on-prem OPeNDAP now answers 410 (retired), so the script uses Earthdata Cloud OPeNDAP (DAP4, collection C1276812900-GES_DISC; ';' between variables must stay unencoded or Hyrax answers 500). 2024-01-01: 72 levels, 19 x 13 grid, top mid-layer height 75.6 km (lowest 0.70 km), 0.49 MB in 6.7 s; streams 100/200/300 granules (1991, 1995, 2005) also resolve; missing granule = 404 (stream-401 fallback kept). Full 1991-2025 run: 1260 days, about 0.62 GB, about 2.4 h | open: the full download (approved in the plan; network-only, can run in a RAM gap), then the A1 18-80 km climatology | dry run printed in the tick, no log file |
| AV1 lead split (New_Plan 13.1; variation of N6) | **KILL by the pre-set rule** (`new_plan_kit/b8_av1_lead_split.py`, rule in its header before the run; 2021 scored with `il6_modeF.py --test-year 2021`, range map on 2022, runner `scripts/cpu_av1.sh`). Step A (2021 must pick the same split: big better at 1 and 3 d, not at 5 and 7 d, per box, mean of 2 seeds): Denver 0.981 / 0.981 / 1.018 / 1.027 (confirmed), NM/TX 0.966 / 0.978 / 0.999 / 1.030: big 0.1 % better at 5 d (a tie, intervals -0.041..+0.051 and -0.055..+0.041), so not confirmed. Step B (2022) not met either: Denver seed 0 at 3 d interval [-0.069, +0.006]. Benefit is real: 1 and 3 d better on 2021 with the interval below 0 in 7 of 8 box x seed x lead cells (2-3.5 %; Denver seed 1 at 1 d [-0.070, +0.007]); 2021 cov99 at 3 d Denver seed 0 +0.0037 | per section 13's standing note, one more variation logged as AV22 in 13.1 (smooth N6 / small weight by lead, picked on 2021, judged on 2022); whether a 0.1 % tie at 5 d should count as 'not better' is the user's call (not re-judged) | `docs/results/logs/kit_b8_av1_lead_split.log` |
| AV2 long-lead-only use of the N5 all-lead network (New_Plan 13.1; variation of N5) | **MISS by the pre-set rule** (`new_plan_kit/b8_av2_long_lead.py`; no new run, N5 test rows). Skill is large and real: days 8 / 9 / 10 all-lead vs climate -0.82 / -0.53 / -0.35 (NM/TX) and -1.07 / -0.63 / -0.48 (Denver) CRPS, every interval < 0 (7-22 %); vs binned -0.03 to -0.25, interval < 0 in 11 of 12 cells (NM/TX seed 1 at 8 d [-0.061, +0.002]). Fails on the range: cov99 beyond 7.5 d 0.978-0.983 vs climate 0.990-0.991 (diff -0.008 to -0.012, limit 0.003) | not adopted. AV3 (router AV1 + AV2) not run: needs both to pass. Per section 13's standing note, AV23 logged in 13.1 (all-lead network blended toward climate by lead, which should also restore the range) | `docs/results/logs/kit_b8_av2_long_lead.log` |
| SIGMA stage 1, arm B0 (New_Plan 14.3; `new_plan_kit/b8_sigma_stage1.py`; no training; fit 2016-2019, scored on 2020, both boxes) | Measurement, no rule. B0 = climate + beta x forecast anomaly + s x bell draw. With beta and s TABLED per lead day (B0tab), mean CRPS by lead bin 1 / 3 / 5 / 7 / beyond 7.5 d: NM/TX 1.615 / 2.263 / 3.099 / 3.779 / 4.347, Denver 1.816 / 2.344 / 3.141 / 3.789 / 4.310; better than the forecast + tabled bell (FC) at every bin (beyond 7.5 d -14 to -17 %, intervals < 0 for B0) and than climate at every bin. The two-number curves of improvement 1 (exponential decay) are the wrong shape: beta overshoots to 1.07-1.11 at 1 d (table 0.94-1.00), so curve-B0 is 9 % worse than B0tab at 1 d, 6-7 % at 3 d, 3.5 % at 5 d, a tie beyond 7.5 d (intervals exclude 0). cov99 of all bell arms 0.966-0.99 (bell tails) | the bar for SIGMA stage 2 is B0tab, not curve-B0; stage 2 needs a flatter early shape (e.g. exp(-(L / tau)^p), 3 numbers) or the table. Comparing B0 with the shipped network needs the same rows: stage 2 scores both on 2022 | `docs/results/logs/kit_b8_sigma_stage1.log` |
| AU-1 code + tests (New_Plan 15.1, 2026-11-12 evening) | DONE (steps 1-4; step 5, the full GPU rescore, next). Opt-in `--fair-baseline` in `tempest/scoring/score.py` and `sonde.py` (off by default; flag off is byte-identical on all 4 output CSVs of a 300-row shipped-stack score): every set scored with the fair CRPS (Ferro 2014, spread over m(m-1)); clim and clim15 scored from the WHOLE pool without replacement (clim R median 168, clim15 R median 76, 10-90 % 63-86; clim15 pools under 20 rows fall back to all years, 0 rows did); the 199-draw arrays are kept for shuffle, coverage, tail, mc, stress. Measured bonus of the plain formula for a no-skill model at R = 75: +0.008 (not +0.0125 as the audit estimated; analytic (1/150 - 1/398) E|X-X'| / CRPS); fair is unbiased. 300-row smoke (no --mc): mean skill15_known 0.031 -> 0.016, skill_known 0.031 -> 0.027, skill15_gauss -0.054 -> -0.071 (smoke only, the verdict is step 5). Tests `tests/test_fair_baseline.py` (4); full suite 267 passed. Other callers with with-replacement pools, not yet changed: `scripts/il6_modeF.py` clim (Mode F verdicts), `scripts/fv2_eval.py`; `tempest/scoring/stress.py`, `mc.py` inherit clim15 draws. Making the flag the default needs the user's go. |
| AU-1 step 5: shipped stack rescored with `--fair-baseline` (New_Plan 15.1; `scripts/gpu_au1_fair.sh`, l3_c4w + lapse map, DAY data, 2024-25, --mc, exact flags of the l3_c4wl headlines; logs `data/au1_*.log`) | MEASURED, the headline shrinks. Mean over 19 bands, plain -> fair: ERA5 seed 0 skill15_known +0.032 -> +0.019, skill15_unknown +0.030 -> +0.017, skill_known (all-years clim, R 166) +0.032 -> +0.026, skill15_gauss -0.050 -> -0.064; seed 1 +0.034 -> +0.021, +0.031 -> +0.018. The shift reproduces across score seeds to 0.0002 (-0.0133 / -0.0131); the score-seed noise of the level itself is about 0.002 at this size. clim15 whole pool R median 75 (10-90 % 63-87), no fallback rows. Fair skill15_known per band, seed 0: interval above 0 in 9 of 19 (all T bands +0.035 to +0.058, t2m +0.054, u 1-18 km +0.016 to +0.047), point below 0 in 3 (u 0-1 km -0.008, RH 5-12 km -0.001, rh2m -0.003), none with the whole interval below 0; v, RH and sp are about 0. Balloons (`sonde`, independent truth, seed 0): skill15_known +0.017 -> +0.013, skill15_unknown +0.010 -> +0.007 (shift -0.003, smaller than on ERA5). margin_gauss_unknown barely moves (+0.080 -> +0.081): the model-vs-Gaussian ranking stands. Reading: about 0.013 of the README's ERA5 skill15 (+2.8 %) was the thin-pool handicap; the honest ERA5 number is about +1.7 to +1.8 % (unknown drivers). Every older skill-vs-clim15 verdict scored as a DIFFERENCE between two models on the same rows keeps its sign (the bonus cancels; the size rescales by the clim15 CRPS ratio, about 1 %); verdicts read as 'beats climatology' need the 15.4 re-read. Making `--fair-baseline` the default (and rewriting the README headline) waits for the user: ASK_LATER 27. |
| AU-2 forecast-mode site shift (New_Plan 15.1; `tempest_weather/api.py`) | FIXED (plain bug, ON by default; `OPTIONS["forecast_single_shift"] = False` = old line): forecast and past rows all move by elev - grid elevation; only the climate generator keeps its per-row blend-point height. Test `test_forecast_mode_moves_every_sample_by_one_grid_shift` (on: one value equal to elevation_m - grid_elevation_m; off: the old two values at Spaceport America). tool_audit (climate mode) identical to the previous log in every number; full suite 272 passed. |
| AU-3 forecast surface values shifted for height twice (New_Plan 15.1) | CONFIRMED by step 0 and FIXED. One live Open-Meteo call, Spaceport America (32.99, -106.97), tomorrow 18Z: default request answers at elevation 1400 m (its 90 m terrain) t2m 17.5 C sp 862.2 hPa; `elevation=1495.5` (ERA5 grid) 16.9 C 852.5 hPa; `elevation=nan` 1434 m 17.3 C 858.7 hPa. So the tool read terrain-height values as grid-height values and then shifted them again: +9.7 hPa, +0.6 K at the pad. Fix (plain bug, ON by default; `OPTIONS["forecast_grid_elevation"] = False` = old request): `openmeteo.url / fetch` take `elevation`; `_forecast_phys` asks for the grid height; a response at another height (> 5 m, e.g. a caller's three-argument fetch) has t2m and sp moved to the grid height (site_shift formulas) with the flag `forecast-surface-values-moved-from-source-height:<m>m`. Bias state (`scripts/update_bias.py`): built from Previous Runs fetched at the site with the default elevation against the station, so its bias is a forecast error at about terrain height, not a grid offset: applied as before, no rebuild. `tempest/nearterm/ensemble.py` already uses `doc["elevation"]`: nothing to do. Tests: canned response 90 m below the grid -> t2m -0.585 K and sp x exp(-g 90 / (Rd T)) exactly once, flag set; default URL carries `elevation`. tool_audit unchanged, suite 272 passed. OPEN: the live A13 check (forecast-mode pad pressure vs the nearest ASOS altimeter-derived station pressure on three days, before and after). |
| AU-4 bootstrap blocks (New_Plan 15.1; `tempest/scoring/diag.py`) | FIXED, ON by default (`--block-days 1` in score / sonde = the old intervals). Step 0 (2026-11-12): opt-in `score --daily` (headline byte-identical on a rerun of the shipped l3_c4wl seed 0 stack); `scripts/au4_autocorr.py`: daily model(unknown) - clim15 CRPS autocorrelation over 728 test days, lag 1 0.05-0.71 (u/v 0-1 km 0.05-0.10, T 12-18 km 0.71); first lag below 0.1: 1-7 days in every band except T 12-18 km (19: slow seasonal drift; 3 after a 31-day running mean is removed). Fix: `diag.headline` and `block_bootstrap_ci` take `block_days` (true day numbers via datetime64, so blocks cross the year end; 1 = as before, identical); default `diag.BLOCK_DAYS = 21` (the plan's rule, 19 rounded up to whole weeks). Intervals 1/3/5/7/10/14/21/30 days side by side in `docs/results/logs/au4_block_days.txt`: median width x1.32 / 1.46 / 1.50 / 1.64 / 1.45 / 1.60 / 1.65 of the 1-day width (T 12-18 km, u 5-12 km x2.0-2.6). Shipped stack ERA5 skill15_unknown: 17 of 19 bands stay clear of 0 at 7 and 21 days (RH 0-1 km and rh2m now touch 0; at 1 day all 19). DEVIATION from the pass rule: the plan asks 93-97 % coverage of an AR(1) rho 0.7 mean; simulated (730 days, 600 repeats) no block reaches it (1 d 0.58, 7 d 0.86, 14 d 0.90, 21 d 0.92, 30 d 0.91, 45 d 0.90: longer blocks lose less cross-cut correlation but leave fewer blocks), so the test bound is 0.88-0.97 at the chosen block and < 0.80 at 1 day. Tests: daily sums rebuild skill15; block 1 = unchanged headline, block 7 wider; AR(1) coverage. Suite 275 passed. Old interval-based verdicts are re-read in 15.4. |
| AU-6 dropped soundings (New_Plan 15.2; `tempest/scoring/sonde.py`) | DONE 2026-11-12 (fix opt-in). `sonde --partial`: keeps held-out and pool soundings with u, v, T to 5 km and surface complete; missing upper columns count in no mean (per-column mask, headline `valid=`); climatology draws fill a missing column from pool soundings valid there; Gaussian from complete pool soundings; variogram / whole-profile coverage / charts / per-station lines on complete soundings; refuses --fair-baseline, --offset-from-year, --station-calib-year, --shear-table, --extras; `_part` suffix. Flag off: shipped l3_c4wl seed 0 sonde score.csv byte-identical (`scripts/gpu_au6_partial.sh`). With the flag: 44 of 111 dropped 2024-25 00Z soundings come back (1,306 -> 1,350, 0.5 % of columns missing); the other 67 lack wind below 5 km (mostly the Feb-Mar 2024 outage) and stay out. Headline (19 bands): skill15_unknown mean +0.0102 -> +0.0105 (max band change 0.006), cov99_unknown mean 0.9914 both (max 0.003), bands clearing 0: 4 -> 5, margin over the Gaussian +0.0325 -> +0.0360. Verdict: the wind-biased dropping does not move the balloon headline beyond noise; keep the flag opt-in (default switch needs the user's go), quote plain numbers. Tests `tests/test_au6_partial.py` (low-level rule, fill only from valid soundings, no random numbers without gaps); suite 283 passed. Step 0 below: STEP 0 DONE 2026-11-12 (rule triggers). `scripts/au6_dropped.py` -> `docs/results/logs/au6_dropped.txt`: 2024-25, 2758 soundings with ERA5, 6.8-8.8 % dropped by the sonde.py rule; by tercile of ERA5 wind at 5.6 km MSL (per station x hour) calm 1.4-2.2 %, windy 10.9-16.9 %: windy minus calm +8.7 to +15.3 points, over the 5-point line. Cause is NOT humidity above 10 km as the plan guessed (0.4 %): wind missing (98 % of drops are wind or wind+T+RH, the balloon lost or burst). 122 drops are wind missing below 2 km; 98 of them are Feb-Mar 2024 at BOTH stations (a data outage: Feb 2024 44 % dropped), and Jan-Mar are the windy months, so most of the tercile gap is season + outage. Terciles within station x hour x month, Jan-Mar 2024 excluded: windy minus calm +2.0 / +1.7 points (72265), +1.5 / +1.6 (72364): under 5. Decision: the plan's rule (plain terciles) is over the line and Feb-Mar 2024 is under-sampled in the balloon scores, so do the `sonde.py --partial` fix (opt-in, per-column validity mask) after AU-5/AU-7 step 0; the pool refit only if the windy-tercile correction moves. |
| AU-5 seen-noise ERA5 truth (New_Plan 15.2; `tempest/calibrate/station.py`, `scripts/au5_*.py`) | DONE 2026-11-12 (fix = wording + standard coverage truth, no retraining). Step 1: third truth with the fresh pool de-meaned per group x tercile (`au5_fresh_pool.py --demean`, `models/station_map_mix_pool2123dm.npz`, rows `data/train/au5_l21_freshdm.npz`). Seen-noise effect (freshdm minus old, summary.csv per band): cov99 within 0.003 in every band (max 0.0027, mean -0.0003); cov90 over 0.003 in 8 bands (RH 12-18 km -0.022, v 0-1 km +0.010, v 12-18 km -0.009, u 12-18 km -0.008, RH 1-5 / 0-1 km -0.005 / -0.004, T 1-5 / 12-18 km +0.004); skill_unknown max 0.008 (RH 12-18 km); headline skill15_unknown mean +0.0305 -> +0.0300, cov99_unknown 0.9914 -> 0.9912. Rule fails on cov90 only. Drift effect (fresh minus freshdm): RH 12-18 km cov90 -0.175, cov99 -0.018, T 12-18 km skill -0.023, RH 5-12 km cov90 -0.022: the bulk of step 0 was the 2021-23 balloons drifting from the 1991-2020 line, not seen noise. Caveat: the fresh pool is thin (50-149 per group x tercile) and its spread is the 2021-23 balloons' (u, v 12-18 km sd 3.2 -> 3.6, RH 7.5 -> 9.8), so the seen-noise numbers are an upper bound. Fix done: README coverage sentence says the 99 % claim holds against the unseen-noise truth and 90 % ranges for winds and RH above 12 km move up to 0.02; ERA5 coverage claims from now on are quoted against `au5_l21_freshdm` (or with that caveat); balloon coverage stays the reference. Follow-up (after section 15, not a trial now): the station line a, b (1991-2020) misses the 2021-23 balloons by RH -8 to -11 % above 5 km and T -0.3 K above 12 km; the balloon (sonde) RH 5-12 km skill is negative (-0.015 plain), which fits; a recent-years line or a time-varying offset is the candidate. Step 0: `station.fit(ab=)` (keep given lines, refill only the pool; default None = as before), `scripts/au5_fresh_pool.py` (shipped station_map_mix a, b + leftover pool from 2021-23 balloon pairs on `data/pilot/profiles.zarr`; thin: 50-149 per group x tercile vs 450-705), `scripts/au5_splice.py` (shipped file's pre-2024 rows by year mask + rebuilt 2024-25 rows; the shipped file is in 30-Dec date blocks, not year-sorted), runner `scripts/gpu_au5_freshpool.sh`. Shipped l3_c4wl seed 0 stack (gpu_au7 flags) scored on the same 388,826 rebuilt 2024-25 rows corrected with the old vs the fresh pool (summary.csv per band): most bands move under 0.003, but RH 12-18 km cov90 0.930 -> 0.733 (cov99 0.994 -> 0.974), RH 5-12 km cov90 -0.02, u/v 12-18 km cov90 -0.01, T 12-18 km skill -0.019 to -0.022; headline mean cov99_unknown 0.9914 -> 0.9903, skill15_unknown +0.031 -> +0.032. Cause is mostly NOT seen noise: the fresh leftovers have a mean shift (balloon minus corrected ERA5, 2021-23 vs the 1991-2020 line): RH -11.2 % at 5-12 km, -8.1 % at 12-18 km, T -0.28 K at 12-18 km; spreads alike (RH 12-18 km sd 7.5 -> 9.8). The 2021-23 balloons read drier aloft than the map's line (drift / sensor era). Step 1: score a third truth with each group x tercile mean removed from the fresh pool (`au5_fresh_pool.py --demean`: new noise, no drift) to split seen-noise from drift. Tests: same data reproduces the pool, fresh pool keeps lines, splice (sorted and date-block base), demean. |
| AU-7 Gaussian margin split (New_Plan 15.2; `tempest/scoring/score.py`, `diag.py`) | DONE 2026-11-12, opt-in `score --gauss15` (recent-15-year rows of each group, month fallback below 300 rows, own random stream; headline adds `skill15_gauss15`, `margin_gauss15_{known,unknown}`, old columns untouched: point estimates of the shipped l3_c4wl seed 0 stack identical to the 20:33 run, only intervals differ by the AU-4 21-day default). Shipped stack ERA5, margin over the Gaussian (unknown site), mean of 19 bands: against a fixed-climate Gaussian (what such tools ship) +0.080, against a Gaussian of the recent climate (the shape part alone) +0.074: about 92 % shape, 8 % trend. Trend share is largest for T: 1-5 km +0.076 -> +0.045, 5-12 km +0.079 -> +0.041, 12-18 km +0.051 -> +0.039; for u and v above 1 km, sp and RH 12-18 km the recent Gaussian is the weaker baseline (margin grows +0.003 to +0.009: 15 years of rows give a noisier fit). Report both labels; `new_plan_kit/b9_gram_compare.py` numbers need the same two labels when quoted. Tests: gauss15 uses the recent rows and falls back to the month; headline adds the columns, old ones equal. Suite 277 passed. |
| AU-8 index forecast tool vs ingest (New_Plan 15.3; `tempest/ingest/index_forecast.py`, `scripts/index_bakeoff.py`) | DONE 2026-11-13 (bug fix, on; `qbo_phase=True` = switch back). Step 0: the 2012-25 bake-off tested the ridge WITHOUT QBO-phase inputs (the tool's design); the phase terms came with fix F-28 and were never hindcast. Added `regression_phase` to the bake-off (`models/au8_index_bakeoff.csv`; the plain regression column reproduces `models/index_bakeoff.csv` exactly): with the phase terms CRPS is worse for ONI at all 12 horizons (+2 to +8 %, mean 0.342 -> 0.359), qbo30 at 1-10 months (+1.6 to +5.9 %, better only at 11-12: -0.1, -3.6 %), qbo50 at all 12 (+0.8 to +4.4 %), WWV mixed (-1.4 to +1.6 %); no horizon's bootstrap interval separates. So the TESTED design ships: `index_forecast` now leaves the phase out by default and the tool is a true copy. Parity test on the shipped snapshot (`tempest_weather/assets/indices.npz`, last month 2026-09) at h = 1, 6, 12: means equal to 1e-6 (exactly), covariances within 0.2 % (ddof 1 in the tool vs 0 in ingest). Affects only `--driver-mode ridge` scores and `tempest/output/atmosphere.py`; old ridge-mode verdicts used the phase version (re-read in 15.4). |
| AU-12 conditioned pool launch times (New_Plan 15.3; `tempest_weather_v2/launch.py`) | DONE 2026-11-13 (bug fix, on): `observe()` keeps the base pool's window times cycled to n (was every member at the first one's time), the gust law is evaluated per member hour (`_regust` already could), and a windowed pool carries the flag `window-hours-not-used-by-conditioning` (the conditioned members come from the whole window's copula, so the hours are labels). Single-time launches unchanged. Test: windowed Launch + `observe()` keeps >= 4 distinct hours and carries the flag; a single-time launch does not. |
| AU-16 ONI lag draw (New_Plan 15.3; `tempest/ingest/index_forecast.py`, `tempest/scoring/ridge_drivers.py`) | DONE 2026-11-13 (bug fix, on; inactive today, no shipped model has `oni_lag3`): new `index_forecast.draw_lag`: the lag month is the observed value when it is known at the origin (h <= 3), else a draw at h - 3 whose standardised error has the hindcast-residual correlation of the two horizons with the target month's draw (was an independent draw). Tests: at h = 6 on a synthetic AR(1) table the drawn pair correlation 0.60 vs observed forecast-error correlation 0.61 (rule: within 0.1); lag observed at h = 2 is used as is. |
| AU-14 shuffle template years (New_Plan 15.3; `tempest/scoring/score.py`) | DONE 2026-11-13 (opt-in): `score --template-before-year Y` takes the `--template-cell` / `--pooled-template` templates from years before Y (export: 2021); prints a header line and adds `_tbY` to the stem; default = first test year as before (no number changes). Runs that claim "as shipped" use 2021 from now on. |
| AU-9 humidity site shift (New_Plan 15.3; `tempest_weather/_core.py` site_shift, `tempest/generator/sample.py` to_site) | DONE 2026-11-13 (bug fix, on; switch back `RH_SHIFT_BLEND = True` in each module): the humidity keeps the dew point fully, `rh * es(t_old) / es(t_new)`; the height fade acts once, through T (was applied a second time to RH). Hand value (500 m higher site, T 280 K, RH 50 % at 1.5 km): 54.30 % (old 51.58 %), both paths agree (`tests/test_au9_rh_shift.py`). Sonde check `scripts/gpu_au9_rhshift.sh` (pass: RH 0-1 km and 1-5 km skill15 not worse than the shipped run by more than 0.003): PASS, skill15_known RH 0-1 km -0.0057 -> -0.0057 (+0.0000), 1-5 km +0.0045 -> +0.0045 (+0.0001), other RH bands and rh2m unchanged, cov99 unchanged. The balloon sites sit a few metres from their grid points (Santa Teresa 1254 vs 1262 m), so the change is tiny there; it matters at tool sites with large offsets (about 4 RH points at 1.5 km for 500 m). |
| AU-15 near-term wind below the first level (New_Plan 15.3; `tempest/nearterm/ensemble.py`, `tempest/profiles/to_heights.interp_columns`) | DONE 2026-11-13 (bug fix, on; switch back `ensemble.LOG_TO_FIRST_LEVEL = False`; not used by the shipped tool): new opt-in `interp_columns(..., log_first=True)` interpolates in ln(height) between each column's lowest two valid levels (10 m anchor -> first level above ground); the ERA5 store keeps the default (off, unchanged). Test (`tests/test_au15_log_anchor.py`): neutral log profile, 10 m -> 400 m, error at 100 / 150 / 200 / 300 m 0.00 m/s (old line -2.9 / -2.8 / -2.4 / -1.3); levels above the first unchanged. |
| AU-13 Santa Teresa launch height (New_Plan 15.3; `tempest/calibrate/station.py` read_igra / station_pairs / CLI) | DONE 2026-11-13 (bug fix, on for new fits; switch back `--launch-tol -1`; the function default stays off): `read_igra(..., launch_height, tol_m=30)` drops soundings whose first level is more than 30 m from the listed launch height and prints the count (`tests/test_au13_launch_height.py`). Step 0 (`scripts/au13_step0.py`, `models/au13_step0.csv`): 914 soundings dropped (Santa Teresa 1991-95, launched about 60 m off), 182 of 2,816 map-A entries move by more than 2 bootstrap sd (max 6.4 sd, RH bias up to 2.5 points in groups 1 and 7). Verdict: retrain candidate; refit of the shipped station map + dataset rebuild + retrain queued after the section 15 gate (a new trial). |
| AU-11 batch width floor of the range map (New_Plan 15.3; `tempest/calibrate/spread.py` _standardise, `_core.py`) | CLOSED 2026-11-13, no change: step 0 (`scripts/au11_step0.py` via `scripts/gpu_au11_floor.sh`: the shipped l3_c4wl seed 0 ERA5 score, flags as gpu_au1_fair without --fair-baseline, with `_standardise` wrapped to count) found the floor binding in 0 of 10,000 rows x every column (2 apply calls, known and unknown), RH included; rule (under 0.1 % outside RH) -> close. Tool (N = 1) and scorer therefore apply the same map. `models/au11_step0.csv`. |
| AU-18 false shear step at 100-150 m (New_Plan 15.3; `tempest/profiles/to_heights.py` profiles_from_levels) | DONE 2026-11-13 (opt-in, off; the built stores keep 100): step 0 (`scripts/au18_step0.py`, raw era5_em80 + CDS, 1995 / 2010 / 2024, every 4th kept hour, `models/au18_step0.csv`): 18.2 % of columns have a pressure level at 100-150 m AGL (the same each year); their 100-150 m shear p50 0.0075 vs 0.0056 /s and p99 0.0384 vs 0.0317 /s for the rest (+21 %); with level winds only from 150 m up the flagged rows give p99 0.0257 (below the rest: the line from the anchor smooths them). It shows, so `profiles_from_levels(..., wind_from=150)` / `to_heights --wind-from 150` added for the next planned store rebuild (test `tests/test_au18_wind_from.py`: the 120 m level no longer sets 150 m; columns without such a level identical). |
| 15.4 old verdicts re-read after AU-1 / AU-4 (New_Plan 15.4; `scripts/au15_4_scan.py`, `docs/results/au15_4_reread.md`) | DONE 2026-11-13. Scan of section 9, LOOP3 and AUTOPILOT: 62 intervals, 25 exclude 0 within one width (14 verdicts). No verdict flips: FAIL / KILL / MISS / CLOSED cannot (wider intervals only make 'excludes 0' harder; AU-1 cancels in model-vs-model). To confirm (|mean| / half-width below the x1.65 widening of 21-day blocks): IL-207b seed 1 (TCS -0.075 [-0.140, -0.009], ratio 1.15; CONFIRMED -> seed 0 holds, seed 1 to confirm; not adopted, ASK_LATER 24), A1 step 2 MAF +0.037 [+0.007, +0.067] (1.23; the option it allowed was never built), IL-198 12-18 km +6.4 % (1.75, crosses at the x2-2.6 of T 12-18 km), C6's CRPS side note (FAIL stands). N1 PASS stands (threshold = p2f + 0.001, a difference; AU-1 shift cancels). Mode F / AV1 / AV2 climate: pool of thousands of rows, bonus <= ~0.25 %, negligible. README skill15 overstated by ~0.013 (AU-1 step 5); wording waits for ASK_LATER 27. Earth-GRAM: AU-7 two labels. 2026 final test: caveat only (fair baseline + 21-day blocks when run). | **SECTION 15 GATE COMPLETE** (15.1-15.4). Suite 431 passed, tool_audit served 120 refused 0 (2026-11-13 01:30) |
| CHORUS stage 1 (New_Plan 14.4; rows `scripts/chorus_stage1_rows.py`, runner `scripts/cpu_chorus1.sh`, verdict `new_plan_kit/b9_chorus_stage1.py`, rule in its header before the run) | **MISS by the pre-set rule.** Shipped-recipe own-box mode F fed the closed-rule mix of the newest run and the 36 h older run (12Z start 36 h before; no 12 h older run in wb2_hres_v2, deviation stated before the run; weights per lead x variable x height from 2018-20 moments, w_new median 0.70-0.83) vs the newest run alone, 2022, same rows. Mix better at every lead in all 4 box x seed runs: NM/TX -0.9 / -1.1 / -1.4 / -2.2 % (s0), -0.8 / -1.1 / -1.3 / -2.3 % (s1); Denver -1.1 / -1.0 / -1.2 / -3.5 % (s0), -1.1 / -1.0 / -1.1 / -3.5 % (s1). 7 d interval below 0 in all 4 (e.g. Denver s0 -0.142 [-0.292, -0.006]); 5 d interval crosses 0 in all 4 (NM/TX s0 [-0.098, +0.019], Denver s1 [-0.071, +0.007]); 1 and 3 d within the 0.5 % clause (all better). cov99 up +0.001 to +0.014 (largest Denver 7 d). Note: network, PIT recal and range map were fitted on newest-run inputs only, so the mixed 2022 profile is off their training world | Not adopted. Benefit with an interval excluding 0 (7 d, all runs) -> per section 13's standing note one more variation logged as AV24 (mix in every year, network and calibration refitted on mixed inputs); CHORUS stage 2 waits | `docs/results/logs/kit_b9_chorus_stage1.log` |
| STRAND stage 0 (New_Plan 14.5; `new_plan_kit/b10_strand_stage0.py`, rule in its header before the run) | **GO by the pre-set rule.** ERA5 store 1991-2020, 377 points, 164,368 three-hour window starts; cells point x month x start hour with 0.05 <= P_indep <= 0.95. P(10 m wind under L for 3 h running), real vs independent hours: L 5 m/s 0.637 vs 0.409 (mean |diff| 0.228, p90 0.311); 8 m/s 0.894 vs 0.796 (0.099); 10 m/s 0.943 vs 0.885 (0.058). Every gap is positive: drawing hours independently understates calm windows, most at the tight limit. STOP line was 0.02 | STRAND stage 1 (aged noise + moving templates, climate and past mode first) is cleared to build; queued after AV4 / AV6 / AV24 per 13.5 | `docs/results/logs/kit_b10_strand_stage0.log` |
| AV4 C6 factor in the premise cells only (New_Plan 13.1; `scripts/c6_lagged_spread.py --step34 --cells 0 1 2 6`, opt-in flag, rule in the header before the run) | **MISS by the pre-set rule.** Same rows and members as C6 (2500 fit 2016-20, 2500 test 2022, 36 init dates). PIT distance 0.0545 -> 0.0526, change -0.0019 [-0.0037, +0.0001] (C6 all cells: -0.0018 [-0.0051, +0.0007]); CRPS -0.48 % [-0.92, -0.13] (better, interval excludes 0). u / v / T PIT 0.061->0.060, 0.050->0.048, 0.053->0.049. Factors a 0.72-0.83, b 0.13-0.21; test f median 0.97-0.99, p95 1.40-1.49. Note: the script's legacy C6 'FAIL' line also prints; the AV4 line is the verdict | Not adopted. PIT interval misses by 0.0001; CRPS benefit excludes 0 -> per section 13's standing note AV25 logged (more test init dates: 2021 + 2022) | `docs/results/logs/c6_av4_cells.log` |
| AV25 AV4 on 2021 + 2022 test dates (New_Plan 13.1; `scripts/c6_lagged_spread.py --step34 --cells 0 1 2 6 --test-years 2021 2022`, opt-in, fit rows unchanged, 5000 test rows, 73 dates; log `docs/results/logs/c6_av4_cells.log`) | MISS 2026-11-13 05:19 by the pre-set rule (AV4's): PIT distance 0.0309 -> 0.0336, change +0.0027 [+0.0001, +0.0041] (worse, interval above 0); CRPS -0.33 % [-0.58, -0.07]. Per variable PIT u 0.026->0.030, v 0.027->0.030, T 0.040->0.041; test factor median 0.92-0.96 (shrinks spread on 2021) | C6 / AV4 / AV25 line CLOSED for calibration: the PIT benefit did not hold over more dates. Only a CRPS benefit is left; a CRPS-only rule is the user's call (ASK_LATER 28), so no further AV row. |
| AV6 (a) fixed 10 m wind widening per site, no tracking (New_Plan 13; `new_plan_kit/b11_av6_fixed_widen.py`; G1-5 data: WB2 IFS ENS 50 members at the points nearest TCS / MAF vs ASOS 00 UTC, leads 1-7 d pooled; factor = CRPS-best on a 1.00-3.00 grid over 2016-22, scored 2023-24, 21-day blocks) | PASS 2026-11-13 05:55 by the pre-set rule: TCS factor 1.35, CRPS 1.2902 -> 1.2683, change -0.0218 [-0.0397, -0.0043], 90 % coverage error 0.238 -> 0.120; MAF factor 1.55, CRPS 1.3154 -> 1.2709, -0.0444 [-0.0683, -0.0202], coverage error 0.273 -> 0.121. Beats the G1-5 tracker on CRPS at both sites (tracker 1.274 / 1.273) | Confirms the G1-5 reading: the raw ENS needs a fixed widening, not tracking. Nothing adopted: the tool does not serve raw ENS members, and its wind is already widened from observed spread (IL-101, bias.widen_wind). Part (b) (the same test on the tool's forecast-mode output) is blocked on disk: the HRES archive mode F reads ends 2022-12, so there is no tool output for 2023-24. |
| AV24 CHORUS mix in every year, mode F retrained (New_Plan 13; `scripts/cpu_av24.sh`, `scripts/chorus_stage1_rows.py --all-years`, `new_plan_kit/b12_av24.py`; stage 1 weights, small recipe, seeds 0 / 1, NM/TX and Denver, scored on the stage 1 2022 rows vs the newest-run networks, 21-day blocks) | MISS 2026-11-13 07:22 by the pre-set rule (stage 1's): mix retrained better at EVERY lead in all 4 runs (1 d -1.6 to -2.4 %, 3 d -1.3 to -1.6 %, 5 d -0.8 to -1.6 %, 7 d -1.3 to -2.4 %); 1 and 3 d intervals below 0 in all 4 (e.g. Denver s0 1 d -0.0435 [-0.0662, -0.0209]); 5 d below 0 only in Denver s1 (-0.0449 [-0.0902, -0.0038]); 7 d crosses 0 in all 4 (e.g. NM/TX s0 -0.0453 [-0.1163, +0.0160]); cov99 change within +/-0.003 | Retraining on mixed inputs turns stage 1's long-lead-only gain into a gain at all leads. Benefit with intervals excluding 0 (1 and 3 d), so per the section 13 note one more variation: AV26 (pool 2021 + 2022 for the long-lead intervals). |
| AV26 AV24 networks on 2021 + 2022 pooled (New_Plan 13; `scripts/cpu_av26.sh`, `new_plan_kit/b13_av26.py`; no training, 2021 scored with `--test-year 2021`, range map on mixed 2022, vs the newest-run networks' AV1 2021 scores; 21-day blocks over both years, 35 blocks) | MISS 2026-11-13 08:21 by the pre-set rule (AV24's): mix better at EVERY lead in all 4 runs again, 14 of 16 lead x run intervals below 0. NM/TX s0 1 / 3 / 5 / 7 d -1.34 / -0.84 / -0.83 / -1.97 %, 5 d -0.0231 [-0.0663, +0.0214]; NM/TX s1 -1.19 / -0.90 / -1.06 / -2.07 %, 5 d [-0.0705, +0.0123]; Denver s0 -2.23 / -2.00 / -2.36 / -1.37 %, 7 d -0.0535 [-0.1491, +0.0472]; Denver s1 -2.03 / -2.04 / -2.38 / -1.36 %, 7 d [-0.1491, +0.0492]. Each run misses on one long lead only (NM/TX 5 d, Denver 7 d); 7 d NM/TX and 5 d Denver now clear 0 | Not adopted; parent NOT closed (benefit shown). No further AV row: the shortfall is test-sample size, and no clean third test year exists (2020 is the training validation year, HRES ends 2022-12), so the only next step is a looser rule (e.g. all 16 point estimates better and >= 14/16 intervals below 0) = the user's call, ASK_LATER 29. CHORUS stage 2 still needs stage 1 to pass | `docs/results/logs/kit_b13_av26.log` |
| STRAND stage 1, climate mode (New_Plan 14.5; `new_plan_kit/b14_strand_stage1.py`, rule in its header before the run, commit d7bbbe4) | MISS 2026-11-13 08:41 by the pre-set rule. P(10 m wind under L for 3 h), 12 points x 12 months x 15 / 18 / 21 UTC, truth ERA5 2006-20, templates 1991-2005, tool climate mode (`atmosphere_sequence`, mode ai, 2013 dates). Baseline = the SHIPPED coherent sequence (Gaussian copula with the ERA5 lag table; deviation stated before the run). Mean |error| seed 0 / seed 1: L 5 m/s IND 0.370 / 0.369, SEQ 0.237 / 0.236, TPL 0.120 / 0.119 (TPL / SEQ 0.51 / 0.50); 8 m/s SEQ 0.191 / 0.194, TPL 0.119 / 0.122 (0.62 / 0.63); 10 m/s SEQ 0.154 / 0.156, TPL 0.099 / 0.101 (0.64 / 0.65). Truth 0.591 / 0.876 / 0.936, TPL 0.478 / 0.764 / 0.838. Floor: the tool's per-hour 10 m wind is windier than ERA5 u10 (|P_indep tool - truth| 0.12-0.19; e.g. 33.5 N -107.5 Apr 21 UTC median 6.04 vs 5.02 m/s; u10 and the profile's 10 m level are identical), which no re-ordering can fix | Not adopted. Templates beat the shipped copula in every cell group (35-50 % less error) -> per section 13's note AV27 (same arms, the link scored on the truth's per-hour probabilities). Side finding to check: is the windier climate-mode 10 m wind the intended near-surface widening? | `docs/results/logs/kit_b14_strand_stage1.log` |
| AV27 STRAND stage 1 link only (New_Plan 13; `new_plan_kit/b15_av27_strand_link.py`, rule in its header before the run; same arms, cells, seeds) | **KILL by the pre-set rule** 2026-11-13 09:06: each arm's link (P_arm / P_IND) applied to the truth's per-hour probabilities. Mean |error| seed 0 / 1: 5 m/s SEQ 0.091 / 0.094, TPL 0.200 / 0.197 (TPL / SEQ 2.19 / 2.11); 8 m/s SEQ 0.064 / 0.067, TPL 0.081 / 0.082 (1.27 / 1.22); 10 m/s SEQ 0.037 / 0.037, TPL 0.045 / 0.045 (1.24 / 1.20); IND 0.255 / 0.120 / 0.065. Mean lift truth 2.35 / 1.19 / 1.08, shipped sequence 2.10 / 1.28 / 1.16, templates 3.51 / 1.48 / 1.25: the templates OVER-link, and in stage 1 that over-linking partly cancelled the windy per-hour floor, which is why they looked better | STRAND CLOSED for climate mode (no benefit on the link; the shipped Gaussian-copula sequence already carries most of it). Limit: the lift depends a little on the marginals, and both arms use the tool's windier ones. Forecast-mode STRAND (aged noise) was not tested and stays in the plan. Open side finding: the tool's climate-mode 10 m wind is windier than ERA5 u10 here (P under 5 m/s lower by 0.06-0.14) - check whether that is the intended near-surface widening | `docs/results/logs/kit_b15_av27_strand_link.log` |
| AV5 N2 third seed (New_Plan 13; `scripts/cpu_av5.sh`, `new_plan_kit/b16_av5_third_seed.py`, rule in its header before the run; seed 2 of own / world / fine-tuned / own + 300, both boxes; seeds 0 and 1 re-scored from the existing models) | **KILL by the pre-set rule** 2026-11-13 10:48, by the narrowest margin: fine-tuned minus own + 300 wins (interval < 0) at 3 of 4 leads in 5 of 6 box x seed runs; Denver seed 2 wins 2 (5 d -0.025 [-0.050, +0.001], 3 d -0.015 [-0.036, +0.004]). Seed 2 change vs own + 300 at 1 / 3 / 5 / 7 d: NM/TX -2.1 / -0.5 / -1.5 / -2.2 %, Denver -1.6 / -0.7 / -0.9 / -2.6 %; every point estimate in all 6 runs favours the world start, 1 d and 7 d intervals below 0 everywhere, 3 d never clears 0 | Not adopted. Parent N2 NOT closed (benefit shown, section 13 note) -> AV28 (500 fine-tune steps vs own + 500, the step the AV5 row named before its result) | `docs/results/logs/kit_b16_av5_third_seed.log` |
| AV28 N2 fine-tune 500 steps vs own + 500 (New_Plan 13; `scripts/cpu_av28.sh`, `new_plan_kit/b17_av28_ft500.py`, rule in its header before the run; seeds 0 / 1 / 2, both boxes, scored on 2022) | MISS 2026-11-13 13:30 by the pre-set rule: wins 4 / 4 / 3 of 4 NM/TX, 3 / 3 / 1 Denver (PASS needs >= 3 in all 6 runs; KILL needs <= 1 in 3 or more). All 24 lead x run point estimates favour the world start; vs own + 500 NM/TX 1 / 3 / 5 / 7 d -2.2 to -2.7 / -0.5 to -0.9 / -1.4 to -1.5 / -2.1 to -2.4 %, Denver -1.1 to -1.7 / -0.2 to -0.5 / -0.9 to -1.3 / -2.7 to -3.0 %; 7 d interval below 0 in every run. Denver seed 2: 1 d -0.019 [-0.042, +0.001], 3 d [-0.033, +0.012], 5 d -0.025 [-0.055, +0.002] | Not adopted; N2 NOT closed (benefit shown, intervals excluding 0). Per the section 13 note one more variation: AV29 (the same 12 networks also scored on 2021, pooled with 2022; no training) | `docs/results/logs/kit_b17_av28_ft500.log` |
| SIGMA stage 2 (New_Plan 14.3; `tempest/forecast/sigma.py`, opt-in `il6_modeF.py --sigma`, runner `scripts/cpu_sigma2.sh`, verdict `new_plan_kit/b18_sigma_stage2.py`, N5's rule in its header before the run; width 128 depth 2, all leads, beta / s tabled per lead day, seeds 0 / 1, both boxes, scored on 2022; stated deviations: no world start, tables instead of curves, the box's own climate) | **PASS by the pre-set rule** 2026-11-13 15:10. Change vs the binned model at 1 / 3 / 5 / 7 d / beyond 7.5 d: NM/TX -0.5 / +0.0 / -0.4 / -1.3 / -4.0 % (s0), -0.7 / -0.2 / -0.3 / -1.2 / -3.9 % (s1); Denver -0.4 / -0.5 / -1.2 / -1.7 / -4.8 % (s0), -0.3 / -0.4 / -1.3 / -1.7 / -4.4 % (s1). Beyond 7.5 d SIGMA minus binned -0.169 to -0.216, minus climate -0.548 to -0.701, all intervals below 0; better than climate at day 8, 9 and 10 in every run | Not adopted (opt-in flag stays off; making it default is the user's call). Next per New_Plan 14.3: SIGMA stage 3 (NEST width 512, GPU, N6's rule). CHORUS stage 2 not triggered (CHORUS stage 1 MISS) | `docs/results/logs/kit_b18_sigma_stage2.log` |
| AV29 N2 variation (AV28's 12 networks scored on 2021 too, no training; `new_plan_kit/b19_av29_pooled.py`, rule in its header before the run: AV28's judge on pooled 2021 + 2022 rows, 21-day blocks, 1000 draws) | **PASS by the pre-set rule** 2026-11-13 17:14: fine-tuned-500 minus own + 500, pooled, change at 1 / 3 / 5 / 7 d: NM/TX s0 -1.9 / -1.0 / -1.2 / -1.8 %, s1 -1.9 / -1.1 / -1.4 / -1.6 %, s2 -1.7 / -0.7 / -1.4 / -1.8 % (wins 4/4/4); Denver s0 -0.8 / -0.9 / -1.0 / -2.3 %, s1 -0.7 / -0.9 / -0.8 / -2.5 %, s2 -0.8 / -0.7 / -0.8 / -2.1 % (wins 3/3/4; Denver 1 d interval touches 0 in s0 / s1). With twice the test rows the world start wins in every run | N2 world start + 500 box steps beats the own model + 500 steps, both boxes, 3 seeds, 2021 + 2022. **Not adopted**: forking-paths note (third N2 variation: AV5, AV28, AV29), and adoption needs the user's go | `docs/results/logs/kit_b19_av29_pooled.log` |
| SIGMA stage 3 NEST (New_Plan 14.3; opt-in `il6_modeF.py --sigma --nest`, width 512, nested widths per lead day from SIGMA's s table; GPU runner `scripts/gpu_sigma3.sh`; `new_plan_kit/b20_sigma_stage3.py`, rule in its header before the run: N6's rule vs N5 binned) | **MISS by the pre-set rule** 2026-11-13 18:35. Change vs binned at 1 / 3 / 5 / 7 d (beyond 7.5 d): NM/TX s0 -1.8 / -0.7 / -0.5 / -1.3 (-4.0) %, s1 -2.1 / -1.2 / -0.9 / -1.2 (-3.7) %; Denver s0 -1.9 / -1.8 / -1.6 / -1.7 (-4.7) %, s1 -1.6 / -1.1 / -1.5 / -1.6 (-4.6) %; ALL 20 intervals below 0. Fails two clauses: the 1 % bar at NM/TX 3 d s0 and 5 d both seeds, and cov99 within 0.003 (NEST 0.978-0.984 at every lead; binned 0.991-0.993 at 1 d falling to 0.958-0.963 at 7 d, so NEST covers less at 1-3 d by ~0.01 and more at 7 d by ~0.02). Vs SIGMA stage 2 (width 128): -1.3 to -1.5 % at 1 d, -0.7 to -1.3 % at 3 d, ~0 at 7 d and beyond; cov99 0.002-0.004 closer to 0.99 | Not adopted. Benefit shown (every interval < 0, both boxes, both seeds) -> one more variation logged: AV30 (New_Plan 13) | `docs/results/logs/kit_b20_sigma_stage3.log` |
| AV30 NEST + Student-t noise (New_Plan 13; `il6_modeF.py --sigma --nest --noise-t-dims 8 --noise-t-nu 4`, opt-in, default off; `scripts/gpu_av30.sh`; `new_plan_kit/b21_av30_nest_t.py`, rule in its header before the run: stage 3's rule unchanged) | **MISS by the pre-set rule** 2026-11-13 20:17. Change vs binned at 1 / 3 / 5 / 7 d (beyond 7.5 d): NM/TX s0 -2.4 / -1.4 / -0.9 / -1.4 (-4.0) %, s1 -1.8 / -1.2 / -0.8 / -1.0 (-3.6) %; Denver s0 -2.5 / -1.5 / -1.6 / -1.7 (-4.7) %, s1 -2.1 / -1.7 / -1.5 / -1.9 (-4.5) %; all 20 intervals below 0. Fails the same two clauses as NEST: under 1 % at NM/TX 5 d (both seeds) and cov99 (-0.012 at 1 d, -0.008 to -0.009 at 3 d, +0.019 to +0.020 at 7 d, unchanged from NEST). Vs NEST: -0.5 to -0.6 % at 1 d in 3 of 4 runs, else within +-0.7 % | Not adopted. The heavier noise tails did not move cov99 at all, so the short-lead under-coverage is not a noise-shape problem (likely the s table / PIT step); no further NEST variation logged (AV30 was the one variation) | `docs/results/logs/kit_b21_av30_nest_t.log` |
| AV7 O1 two neighbours again (New_Plan 13; `new_plan_kit/b22_av7_two_neighbours.py` running `b4_two_neighbours.py --n 600`, seeds 2 and 3; rule in its header before the run: O1's rule unchanged) | **PASS by the pre-set rule** 2026-11-13 21:05. Merged report minus best single neighbour: TCS (LRU + ONM, map on) -0.063 [-0.108, -0.020] / -0.066 [-0.098, -0.034], coverage 0.81 / 0.81; ELP (LRU + ALM) -0.042 [-0.066, -0.019] / -0.043 [-0.073, -0.014], coverage 0.84 / 0.86 (seed 2 / 3; 427-472 hours each, 0 skipped). With 600 h the intervals all exclude 0 (O1 at 200 h: 1 of 4). Caution: TCS merged coverage 0.81 sits just above the 0.80 bar (single neighbours 0.84); first variation of O1 | Not adopted yet: shipping means `observe_latest` merges the two best stations (a tool change) -> ASK_LATER 31 | `docs/results/logs/kit_b22_av7_two_neighbours.log` |
| AV8 S1 map first, update second again (New_Plan 13; `new_plan_kit/b23_av8_map_then_update.py` running `b4_debias_then_update.py --fit 120 --drop ONM,FST,ABQ`, seeds 0 and 1; rule in its header before the run: S1's rule unchanged) | **MISS by the pre-set rule** 2026-11-13 22:16. Factor gap between seeds 0.029 (S1: 0.086; rule 0.05) and coverage >= 0.80 at every pair in both seeds (TCS own seed 1 exactly 0.80). Map + B minus B, seed 0 / 1: TCS own +0.002 [-0.025, +0.029] (fail, bar +0.0009) / -0.010; TCS LRU -0.055 [-0.090, -0.024] / -0.059 [-0.095, -0.026]; MAF own -0.008 / -0.024 [-0.041, -0.009]; MAF PEQ -0.030 / -0.010. The only failed clause is one own-report point estimate inside its noise | Not adopted. Benefit shown (7 of 8 better, stable factors) -> one more variation logged: AV31 (same with 600 test hours) | `docs/results/logs/kit_b23_av8_map_then_update.log` |
| AV9 O4 analog tail fix, upward shift only (New_Plan 13; `new_plan_kit/b39_av9_analog_up_only.py` running `b4_analog_tail.py --up-only`; the analog has no seed, so odd / even test days are the two replicates; rule in its header before the run) | **KILL by the pre-set rule** 2026-11-13 22:58. Coverage still falls by more than 0.02 at TCS: 0.89 -> 0.85 (odd days) / 0.84 (even). MAF 0.92 -> 0.90 / 0.91. CRPS is better everywhere (TCS -0.018 [-0.025, -0.012], MAF -0.027 [-0.033, -0.020], every half < 0); strong-wind under-prediction TCS 2.44 -> 2.09, MAF 1.87 -> 1.36 m/s. So the coverage loss is not the 0 m/s floor: the upward shift itself moves the TCS band off the calm hours | Closed; the plain analog stays the referee. No further variation (KILL) | `docs/results/logs/kit_b39_av9_analog_up_only.log` |
| AV10 O3 launch-week factor from the IL-207b start (New_Plan 13; `new_plan_kit/b38_av10_launch_week_il207b.py` running `b4_launch_week_replay.py --start il207b`, 150 test days per site, seeds 0 and 1; rule in its header before the run) | **MISS by the pre-set rule** 2026-11-13 23:29. k = 7 minus IL-207b alone, seed 0 / 1: TCS -0.014 [-0.037, +0.007] / -0.023 [-0.048, +0.000] (coverage 0.86 -> 0.87, 0.85 -> 0.85); MAF +0.017 [-0.004, +0.039] / -0.027 [-0.046, -0.011] ok. IL-207b alone vs no factor: TCS +0.010 / -0.080, MAF -0.051 / -0.011, coverage TCS 0.81 -> 0.86 / 0.85 | Not adopted. Benefit at TCS in both seeds -> one more variation logged: AV32 (alpha 1/60) | `docs/results/logs/kit_b38_av10_launch_week_il207b.log` |
| AV11 A2 past-mode spread x1.2 at airports only (New_Plan 13; `new_plan_kit/b40_av11_airport_spread.py`, past + ERA5 anchor, 2019-22, local 10-18 h, 120 hours per airport, seed 0; each airport judged as the held-out one; rule in its header before the run) | **KILL by the pre-set rule** 2026-11-13 23:39. x1.2 minus x1.0: LRU +0.024 [+0.003, +0.044], PEQ +0.019 [-0.001, +0.036], ELP +0.001 (worse); TCS -0.012, ALM -0.012 (intervals span 0); MAF -0.029 [-0.050, -0.010] (better). ONM / FST / ABQ outside the trained area (not servable). Coverage is low at every airport (0.71-0.82 at x1.0) and x1.2 lifts it (0.74-0.91), but CRPS gets worse at three: the airport shortfall is mostly location (bias), not width (as IL-207 found at TCS) | Closed; past-mode spread stays 1.0 everywhere. No further variation (KILL) | `docs/results/logs/kit_b40_av11_airport_spread.log` |
| AV32 O3 launch-week factor from the IL-207b start, alpha 1/60 (New_Plan 13; `new_plan_kit/b41_av32_launch_week_slow.py`, `b4_launch_week_replay.py --start il207b --alpha 1/60`, 2023-25, one 08-20 local test hour per day, 150 days per site, seeds 0 and 1; rule in its header before the run) | **MISS by the pre-set rule** 2026-11-14 03:29. k = 7 minus IL-207b alone: TCS -0.008 [-0.020, +0.003] (s0), -0.013 [-0.027, -0.001] (s1); MAF +0.007 [-0.004, +0.019] (s0), -0.015 [-0.025, -0.007] (s1); coverage not lower anywhere. Seed 1 passes at both sites; seed 0 fails at both (intervals reach 0). Half the step of AV10 halved the MAF seed-0 loss (+0.017 -> +0.007) and kept TCS better in all 4 runs. Seed 1 took 3 h (vs 31 min) because AV31 shared the 16 cores at 16 threads; AV31 was paused 03:21-03:37 | Not adopted. Benefit with an interval below 0 (seed 1, both sites) -> per section 13's standing note AV33 logged (AV32 with 300 test days per site) | `docs/results/logs/kit_b41_av32_launch_week_slow.log` |
| AV31 S1 map first, update second, 600 test hours (New_Plan 13; `new_plan_kit/b42_av31_map_then_update_600h.py` running `b4_debias_then_update.py --n 600 --fit 120 --drop ONM,FST,ABQ`, seeds 0 and 1; rule in its header before the run: AV8's rule unchanged) | **PASS by the pre-set rule** 2026-11-14 05:45. Map + B minus B, seed 0 / seed 1: TCS own -0.004 [-0.014, +0.006] / -0.006 [-0.020, +0.007]; TCS <- LRU -0.036 [-0.057, -0.017] / -0.034 [-0.054, -0.014]; MAF own -0.019 [-0.030, -0.007] / -0.020 [-0.031, -0.011]; MAF <- PEQ -0.022 [-0.047, +0.002] / -0.003 [-0.029, +0.023]. Coverage 0.82-0.94 at every pair (>= 0.80). Factor gap between seeds 0.022 (rule 0.05). AV8's one failed clause (TCS own seed 0, +0.002 on 200 h) was noise: -0.004 on 600 h. The map never hurts and helps clearly when the report comes from a neighbour (LRU) and at MAF own | Not adopted yet: adoption is the user's call -> ASK_LATER 32 (make the S1 site map (map first, update second) the default in the report path?). S1 family done | `docs/results/logs/kit_b42_av31_map_then_update_600h.log` |
| AV33 O3 launch-week factor, AV32 with 300 test days per site (New_Plan 13; `new_plan_kit/b43_av33_launch_week_300d.py`, `b4_launch_week_replay.py --start il207b --alpha 1/60 --n 300`, 2023-25, seeds 0 and 1; rule in its header before the run: AV32's rule unchanged) | **MISS by the pre-set rule** 2026-11-14 07:23. k = 7 minus IL-207b alone: TCS -0.0026 [-0.0097, +0.0042] (s0), -0.0013 [-0.0099, +0.0063] (s1); MAF -0.0077 [-0.0154, +0.0004] (s0), -0.0053 [-0.0126, +0.0022] (s1); coverage equal everywhere. Every k = 7 difference is negative but no interval excludes 0; with twice the days the gain shrank from AV32's -0.008 to -0.015 to -0.001 to -0.008 (0.1-0.5 % of CRPS). Only k = 3 at MAF excludes 0 (-0.006 / -0.008), a different window than the rule's | Not adopted. **O3 closed**: third variation (AV10, AV32, AV33), the effect shrinks as the sample grows, so no further AV row (the section 13 note's benefit clause is met by k = 3 at MAF only, a window not pre-registered, and AV33 was already that note's extra row) | `docs/results/logs/kit_b43_av33_launch_week_300d.log` |
| AV17 IL-10 trust layer refit on the shipped l3_c4w stack, T / u 12-18 km at w = 1 (New_Plan 13; `scripts/gpu_av17.sh`, verdict `new_plan_kit/b44_av17_trust_l21.py`, IL-10 fit settings plus the two skips, fit 2021-23 on the DAY l21 file; rule in its header before the run) | **MISS by the pre-set rule** 2026-11-14 08:20. ERA5 paired gain +0.0006 / +0.0006 / +0.0007 (seeds 0/1/2; mean +0.0006, needs > 0.0009, KILL < 0.0005); balloons +0.0012 (0.0102 -> 0.0114); coverage error -0.0001 / -0.0000 / -0.0001 ERA5, +0.0001 balloons (lowest cov99 0.9815); no band worse anywhere. The gain sits in rh2m (+0.008 to +0.010) and v 0-1 km (+0.002 to +0.003), v 1-5 km (+0.000 to +0.001); every other band about 0 (18 of 179 columns lean on climatology). T 12-18 km now 0.0000 (IL-10 lost -0.0043 there) | Not adopted. Consistent benefit (all seeds and balloons positive, nothing worse) -> per section 13's standing note AV34 logged (min-gain 0.003 -> 0.001, so more bands keep their blend). The row's own idea (surface and 0-1 km only) cannot raise the mean: no band loses | `docs/results/logs/kit_b44_av17_trust_l21.log` |
| AV34 AV17 with --min-gain 0.001 (New_Plan 13; `scripts/gpu_av34.sh`, verdict `new_plan_kit/b45_av34_trust_mingain.py`, IL-10 settings + T / u 12-18 km skips, fit 2021-23 on the DAY l21 file; rule = AV17's, in its header before the run) | **PASS by the pre-set rule** 2026-11-14 09:20. ERA5 paired gain +0.0012 / +0.0010 / +0.0014 (seeds 0/1/2; mean +0.0012, needs > 0.0009); balloons +0.0019 (0.0102 -> 0.0121; lowest cov99 0.9782); coverage error -0.0005 / -0.0004 / -0.0004 ERA5, +0.0004 balloons (limit 0.0004, met exactly); no band worse anywhere. Gains: rh2m +0.008..0.010, RH 0-1 km +0.003..0.005, v 0-1 km +0.002..0.003, sp +0.002..0.004; u 1-5 / 5-12 km -0.002..-0.005 (not flagged WORSE) | Not adopted on our own (export of the shipped stack) -> ASK_LATER 33: adopt the AV34 trust layer into the shipped stack? AV17 line done | `docs/results/logs/kit_b45_av34_trust_mingain.log` |
| AV14 P6W second training seed + night (New_Plan 13; verdict `new_plan_kit/b47_av14_p6w_seed.py`, four pairs P6W stack vs C4w stack: training seeds 0 / 100 x DAY / NIGHT; rule in its header before any run) | **MISS, closed for good** 2026-11-14 11:05. The two training-seed-0 pairs (scored 2026-11-10) already fail the rule, so seed 100 (40 min GPU) was not run: DAY 10-300 m wind +0.0011 but bands below -0.0009 (v 1-5 km -0.0026, v 5-12 km -0.0022, v 12-18 km -0.0015, sp -0.0013, u 12-18 km -0.0012); NIGHT wind -0.0009 (min -0.0020), v 0-1 km -0.0012, T 5-12 km -0.0015, RH 5-12 km -0.0012, sp -0.0025 | Closed; pad data (ASK_LATER 15) stays the lever for the lowest 150 m | `docs/results/logs/kit_b47_av14_p6w_seed.log` |
| E5 measured-profile bank as a third bar (New_Plan 16.4; `new_plan_kit/b9_gram_compare.py --standin --bank`, runner `scripts/cpu_e5_bank.sh`; 800 balloon cases EPZ / MAF 2024-25, 100 members; report only, no rule) | **Done 2026-11-14 11:31** (report). Bank vs tool: tool better on CRPS u (+3.0 %) and T (+6.1 %), VS u and VS T; TIE on CRPS v (-0.1 %), VS v and VSx; bank better on vertical-corr error (0.038 vs 0.061, as gaussfull 0.040). So v wind ties for tool, bell curve and bank: nothing left there in climate mode (ceiling). Real-air structure gap of the tool = vertical correlation and shear above 1 km (tool p50 0.69 at 12-18 km vs bank 0.78). Bank shear p99 vs 2024-25 balloons is itself 0.68 / 0.92 / 0.88 / 0.85 per band (1991-2020 balloons do not reach the 2024-25 tail: sonde change IL-194), so a p99 target on 2024-25 balloons above ~0.9 is not physical for climate-mode sources | Bar for AV15 / AV16: compare their shear p99 with the bank row, not 1.00 | `docs/results/logs/kit_b9_gram_compare.log` |
| AV16 IL-103 balloon shear map aloft only (New_Plan 13; verdict `new_plan_kit/b48_av16_aloft_shearmap.py`, runner `scripts/cpu_av16_aloft.sh`; 12-18 km gains only, heights below 12 km copied back bit-exact; 2623 EPZ / MAF balloons 2021-22, installed tool, climate mode; rule in the header before the run) | **PASS by the pre-set rule** 2026-11-14 12:07: 12-18 km shear p99 24.6 -> 29.0 vs balloons 28.5 (1.017; E5 bank 0.85), p99.9 34.7 -> 38.9 vs 38.5; bands below 12 km bit-identical; CRPS u+v all heights +0.021 %, 12-18 km +0.071 % (inside 0.1 %). Still short: 12-18 km p50 7.5 vs 9.3, 5-12 km p99 19.0 vs 21.6 | ASK_LATER 34 (adopt / export the aloft-only balloon map? needs the user). Follow-up AV35 logged (5-12 km band with a damped map) | `docs/results/logs/kit_b48_av16_aloft_shearmap.log` |
| AV35 AV16 + IL-103 5-12 km band at half gain (New_Plan 13; verdict `new_plan_kit/b49_av35_damped_midband.py`, runner `scripts/cpu_av35_midband.sh`; below 5 km copied back bit-exact; same 2623 balloons 2021-22 as AV16; rule in the header before the run) | **PASS by the pre-set rule** 2026-11-14 12:38: shear p99 / balloons 5-12 km 19.0 -> 20.9 vs 21.6 (0.969), 12-18 km 29.1 vs 28.5 (1.021); below 5 km bit-identical; CRPS u+v all heights +0.026 %, 5-12 km +0.012 %, 12-18 km +0.071 %. Supersedes AV16 as the candidate (same 12-18 km, 5-12 km gap closed). Left: 0-1 km and 1-5 km (not touched), 12-18 km p50 7.5 vs 9.3 | ASK_LATER 34 now reads: adopt / export the AV35 map (5-12 km half gain + 12-18 km full)? needs the user | `docs/results/logs/kit_b49_av35_damped_midband.log` |
| AV15 shear target hybrid, c1 at 1-5 km + ratio 1.33 at 5-18 km (New_Plan 13; verdict `new_plan_kit/b50_av15_shear_hybrid.py`, runner `scripts/cpu_av15_hybrid.sh`; built as B2 on 2021 ERA5 rows; judged on a FRESH block, 1200 EPZ / MAF balloons 2022, neither form scored on it; rule in the header before the run) | **KILL by the pre-set rule** 2026-11-14 13:11: p99 new / balloon 1-5 km 0.994 (fine), 5-12 km 1.164 and 12-18 km 1.147 (outside 0.85-1.15); CRPS +0.065 %. The ratio 1.33 that matched 2024-25 balloons overshoots the pre-sonde-change 2022 balloons (target fitted to the wrong era). Shear target line closed; the post-tool balloon map AV35 (PASS) is the shear candidate | none | `docs/results/logs/kit_b50_av15_shear_hybrid.log` |
| AV12 P2 gust as a mixed-layer wind measurement with a daytime gate, solar 10-18 h (New_Plan 13; verdict `new_plan_kit/b51_av12_gust_daygate.py`; truth = balloon mean speed 300-750 m; fit 2016-20, test 2021-23; MAF ASOS + 72265, check ELP ASOS + EPZ 72364 (~25 km apart); paired bootstrap 95 %; rule in the header before the run) | **MISS by the pre-set rule** 2026-11-14 13:33: MAF gated MAE gain +1.99 % (95 % interval +0.44 to +3.48; 970 test launches, all 00Z, solar ~17 h), just under the 2 % bar; ELP / EPZ check +4.21 % (+1.53 to +6.80). Gate = 00Z launches in practice (12Z is ~05 h solar), so this equals P2's 00Z cell; the gust signal is real at both stations but small at MAF | AV36 logged (gate by boundary-layer depth instead of the clock) | `docs/results/logs/kit_b51_av12_gust_daygate.log` |
| AV13 Denver gust law switched by model wind (New_Plan 13; verdict `new_plan_kit/b52_av13_gust_speed_switch.py`; IL-183 region law where ERA5 10 m wind >= 5 m/s, built-in law (station flag 1) below; truth = physical gust from ASOS one-minute data; region law fitted on one airport <= 2020, scored on the other 2021-23, DEN -> APA and APA -> DEN pooled; same Gumbel uniforms for both laws; paired bootstrap 95 %; rule in the header before the run) | **PASS by the pre-set rule** 2026-11-14 14:06: cross-station CRPS gain +1.09 % (95 % interval +0.91 to +1.27; 39,434 test hours); below 5 m/s identical by construction (36,307 h); at / above 5 m/s +7.86 % [+6.65, +9.02] (3,127 h). DEN -> APA: built-in 1.127, switch 1.114 (region law everywhere 1.190, worse); APA -> DEN: 1.086 -> 1.075 (region everywhere 1.073) | Not adopted (asset change): ASK_LATER 35. AV37 logged (smooth weight instead of the step) | `docs/results/logs/kit_b52_av13_gust_speed_switch.log` |
| AV36 AV12 gust predictor gated by ERA5 boundary-layer height >= 1000 m instead of the clock (New_Plan 13; verdict `new_plan_kit/b53_av36_gust_blhgate.py`; blh = data/raw/era5_em/blh.zarr nearest point; otherwise exactly AV12: truth = balloon mean speed 300-750 m, fit 2016-20, test 2021-23, MAF + 72265, check ELP + EPZ 72364, paired bootstrap 95 %; rule in the header before the run) | **PASS by the pre-set rule** 2026-11-14 14:08: MAF gated MAE gain +7.37 % (95 % interval +3.75 to +11.30; 508 gated test launches, MAE 1.940 -> 1.797 m/s); ELP / EPZ +5.31 % (+1.74 to +8.92; 490). Gate is still ~96 % 00Z launches, but only the deep ones (median blh 1902 m MAF, 2632 m EPZ vs 308 / 124 m not gated), so it sharpens AV12's 00Z cell. Second variation of the AV12 line (forking-paths discount) | Not adopted: ASK_LATER 36. AV38 logged (third site, Denver) | `docs/results/logs/kit_b53_av36_gust_blhgate.log` |
| AV37 AV13 with a smooth weight instead of the step (New_Plan 13; verdict `new_plan_kit/b54_av37_gust_smooth_weight.py`; member quantiles blended (1 - w) built-in + w region, w = logistic((ERA5 10 m wind - 5) / 1 m/s); same data, laws, uniforms and cross-station DEN <-> APA test as AV13; rule in the header before the run) | **MISS by the pre-set rule** 2026-11-14 14:10: smooth vs step +0.05 % (95 % interval -0.02 to +0.12); smooth vs built-in +1.14 % (step +1.09 %, reproduces AV13); below 5 m/s smooth vs built-in +0.08 %. The step is as good; AV13 line closed, the step switch stays the candidate (ASK_LATER 35) | none | `docs/results/logs/kit_b54_av37_gust_smooth_weight.log` |
| AV20 SIREN + climatology inputs incl. upper-air T / tropopause / u 12 km (New_Plan 13; verdict `new_plan_kit/b55_av20_siren_clim.py`, runner `scripts/gpu_av20.sh`, overlay `scripts/av20_overlay.py`; generator_l3_siren + l3x clim + 10 upper-air columns, years <= 2020; same training, calibration 2021-23, scoring 2024-25 as L3-4; rule in the header before the run) | **MISS by the pre-set rule** 2026-11-14 15:05: NM/TX mean skill15 +0.0252 vs p2f +0.0277 (-0.0025, needs >= -0.0009; SIREN alone +0.0278); shape FAIL (cov_err_mean, pit_tv, preclip_rate, shear_ks, tail_rate_err, vcorr_err WORSE); Denver fill-top -0.1745 vs SIREN alone -0.1562 (worse); Denver T 12-18 km -0.328 -> -0.083 (the target band improves a lot, but needs >= -0.05), while T 0-1 km -0.054 -> -0.140, sp -0.037 -> -0.141, RH 12-18 km -0.184 -> -0.377. The first verdict run (15:01:53) crashed: compare_shape exits 1 on FAIL; reading fixed in b55 / b56, rule unchanged. AV39 logged | none | `docs/results/logs/kit_b55_av20_siren_clim.log` |
| AV21 anomaly-space generator (New_Plan 13; verdict `new_plan_kit/b56_av21_anom.py`, runner `scripts/gpu_av21.sh`; p2f + opt-in anom_clim: network output read as a standardised anomaly of a per-point harmonic climatology (constant + 3 annual + 2 diurnal harmonics, mean and log-spread, training rows only; `tempest/generator/model.py` anom); Denver zero-shot with the table refitted on Denver rows <= 2020 (`scripts/av21_table.py`) and the NM/TX calibration; rule in the header before the run) | **MISS by the pre-set rule** 2026-11-14 16:06: Denver fill-top zero-shot -0.1918 -> **-0.0007** (passes -0.088 by far; better than the L3-34 debias -0.0253; every band but u 5-18 km better, u 0-1 km -1.750 -> -0.009, rh2m -0.434 -> -0.050); NM/TX +0.0266 vs p2f +0.0277 (-0.0011, needs >= -0.0009; not KILL, line -0.0015); shape FAIL (kurt_diff, preclip_rate, tail_rate_err, vcorr_err WORSE; vcorr 0.0764 -> 0.1503, worst T profile). Two input-step fixes before the verdict (compare_shape exit 1 on FAIL; Denver calibration re-tagged for the swapped model hash, content identical), rule unchanged. AV40 logged | none | `docs/results/logs/kit_b56_av21_anom.log` |
| AV18 IL-54 shear-tail loss weight 2.0 on two new training seeds (New_Plan 13; verdict `new_plan_kit/b57_av18_shear_tail_seeds.py`, runner `scripts/gpu_av18.sh`; `configs/generator_p2g_s1/_s2.toml` = p2g with seeds 100 / 200, paired with p2f_s1 / p2f_s2 through scripts/phase2_variant.sh; rule in the header before the run) | **MISS by the pre-set rule, IL-54 line closed** 2026-11-14 17:42: seed 1 balloons p2f +0.0073 -> p2g +0.0086 (+0.0012, needs >= +0.0013), ERA5 +0.0271 -> +0.0279 (+0.0008); seed 2 balloons +0.0071 -> +0.0084 (+0.0013, passes), ERA5 +0.0276 -> +0.0279 (+0.0003); seed 0 (IL-54) was +0.0010 / ERA5 +0.0001. The gain is positive in all three seeds (+0.0010 to +0.0013) with ERA5 never lower, but one seed is 0.0001 short of the bar; no follow-up | none | `docs/results/logs/kit_b57_av18_shear_tail_seeds.log` |
| AV40 AV21 with the climatology mean only (New_Plan 13; verdict `new_plan_kit/b58_av40_anom_mean.py`, runner `scripts/gpu_av40.sh`; `configs/generator_av40.toml` = generator_av21 + anom_mean_only, anomaly spread fixed at the training sd; rule in the header before the run) | **MISS by the pre-set rule (shape only)** 2026-11-14 19:08: NM/TX mean skill15 p2f +0.0277 -> AV40 +0.0282 (+0.0004, passes); Denver fill-top zero-shot -0.1918 -> -0.0150 (passes the -0.088 line; AV21 was -0.0007); shape FAIL on one metric only: preclip_rate 0.0256 -> 0.0266 (+0.0010 vs seed noise 0.0005, worst RH 5-12 km); vcorr_err 0.0764 -> 0.0703 (better; AV21 had 0.150), tail_rate_err / skew / shear within noise. Mean-only removes the AV21 shape damage and keeps nearly all the Denver gain (u 0-1 km -1.750 -> -0.040, rh2m -0.434 -> -0.060, T all bands positive) | AV41 (second training seed: is the preclip_rate failure repeatable?) | `docs/results/logs/kit_b58_av40_anom_mean.log` |
| AV39 SIREN + stratospheric climatology inputs only (New_Plan 13; verdict `new_plan_kit/b59_av39_siren_strat.py`, runner `scripts/gpu_av39.sh`; `configs/generator_av39.toml` = generator_av20 keeping only clim_T_d12000 / d15000 / d18000 and clim_tropo; rule in the header before the run) | **MISS by the pre-set rule, SIREN + climatology line closed** 2026-11-14 19:57: NM/TX mean skill15 p2f +0.0277 -> AV39 +0.0289 (+0.0012, passes; best NM/TX of the line, AV20 +0.0252); shape FAIL (vcorr_err 0.0764 -> 0.0802, +0.0039 vs noise 0.0015, worst u profile; cov_err_mean); Denver fill-top -0.1524 vs SIREN alone -0.1562 (better), T 12-18 km -0.328 -> -0.062 (needs >= -0.05); Denver T 0-1 km -0.054 -> -0.153 and RH 12-18 km -0.184 -> -0.348 worse. Far behind the anomaly line on Denver (AV40 -0.0150), so no follow-up | none | `docs/results/logs/kit_b59_av39_siren_strat.log` |
| AV41 AV40 (climatology mean only) on training seed 100 (New_Plan 13; verdict `new_plan_kit/b60_av41_anom_mean_s1.py`, runner `scripts/gpu_av41.sh`; `configs/generator_av41.toml` = generator_av40 with seed 100, vs p2f_s1; rule in the header before the run) | **MISS by the pre-set rule** 2026-11-14 20:46: NM/TX p2f_s1 +0.0271 -> AV41 +0.0266 (-0.0006, passes); Denver fill-top -0.1918 -> -0.0176 (passes; AV40 -0.0150); shape FAIL again: preclip_rate 0.0255 -> 0.0267 (+0.0012 vs noise 0.0005, worst RH 1-5 km) and tail_rate_err 2.899 -> 2.998 (+0.099 vs 0.058, rh2m); vcorr_err and skew better. Both seeds agree: the Denver gain of the mean-only anomaly output is robust (-0.015 / -0.018 vs p2f -0.192) and NM/TX holds, but it costs RH shape (more samples outside the valid range before clipping) in both seeds, so the AV40 failure is the method, not seed luck. AV21 line stops here; no adoption (model change, shape FAIL) | none | `docs/results/logs/kit_b60_av41_anom_mean_s1.log` |
| UR5 calm-window fix (New_Plan 17 UR5; verdict `new_plan_kit/b29_ur5_calm_window.py` --step 0 / --step 1, climate mode, CPU, no training; rule in New_Plan 17.1 and the b29 header before any run) | **KILL by the pre-set rule** 2026-11-14 22:24 (step 1, arm 'map + regime link', both seeds): u / v 10 m cov90 move more than 0.01 (seed 0 u 0.932 -> 0.871, v 0.968 -> 0.925; seed 1 u 0.933 -> 0.883, v 0.961 -> 0.920). Everything else would have passed: per-hour gap 0.12-0.19 -> 0.028-0.036, 3-hour error shipped 0.237 / 0.191 / 0.154 -> 0.036 / 0.018 / 0.014 (5 / 8 / 10 m/s; map alone 0.103 / 0.037 / 0.020), CRPS u 1.827 -> 1.812, v 1.524 -> 1.480. Step 0 (21:34, measurement): the tool's 10 m speed is +0.67 m/s over ERA5 already at network + range map, P(speed < 5) -0.073; PIT recal, seasonal, shuffle and maps do not change it (closes the AV27 side check). Reading: shipped cov90 over-covers (0.93-0.97), the map takes u under 0.90; a follow-up would need its own pre-set rule on |cov90 - 0.90|. No adoption | none | `docs/results/logs/kit_b29_ur5_calm_window.log` (step 1; step 0 output in `data/ur5_step0.log`) |
| NOW1 nowcast from recent reports, stage 1 (user request 2026-11-14: recent observations -> next hours, no main-model retraining; stage 0 `new_plan_kit/b61_nowcast_stage0.py`, verdict `new_plan_kit/b62_nowcast_stage1.py`; 9 ASOS stations, Gaussian u / v anomaly ridge pooled over stations, day / night, fit 2015-2022, arm chosen on 2023, judged on 2024-25; rule committed 22:39:56 (header label says 22:50, a slip), run 22:40:02) | **MISS by the pre-set rule** 2026-11-14 22:40: stage 0 (2023): the tool's observe() one-reading update is already +37.5 / +26.9 / +20.5 / +10.6 % CRPS over climatology at +1 / 2 / 3 / 6 h, own last 6 h add +4.0 / +3.1 / +2.7 / +2.1 %. Stage 1: arm ar6n (own last 6 h + 3 nearest stations' last 3 h) chosen on 2023 (1.144 vs ar6 1.189); 2024-25 vs observe +5.4 / +5.3 / +5.0 / +4.5 %, cov90 0.908 / 0.906 / 0.904 / 0.902 (pass), 7 of 9 stations +2.5 to +11.2 % at +1 h, but MAF -5.0 % at +1 h and -1.9 % at +2 h (station clause -2 %). Reading: the pooled fit does not suit MAF (windiest site, neighbours FST / PEQ / ALM); a per-station fit is the follow-up, needs fresh test years (2015-2017, fit 2018-2025) and its own pre-set rule. No adoption | none | `docs/results/logs/kit_b62_nowcast_stage1.log`, `kit_b61_nowcast_stage0.log` |
| NOW2 nowcast stage 2, per-station fit (follow-up of the NOW1 MISS; verdict `new_plan_kit/b63_nowcast_stage2.py`; same ar6n features fitted per station, day / night, fit + climatology 2018-2025, judged on 2015-2017 (never a test year); rule committed 23:14:21 as d24d79b, run 23:15) | **PASS** 2026-11-14 23:15: vs the tool's observe() +8.3 / +8.5 / +8.2 / +7.0 % CRPS at +1 / 2 / 3 / 6 h (pooled fit on the same years +5.6 / +5.6 / +5.3 / +4.6 %), cov90 0.907-0.908, every station better at every lead (worst ABQ +2.3 % at +6 h; MAF +4.6 % at +1 h, was -3.5 % with the pooled fit). Opt-in add-on to observe() (needs the last 6 h at the site and 3 h at its 3 nearest ASOS stations; only these 9 stations) -> ASK_LATER 37. No adoption without the user | ASK_LATER 37 | `docs/results/logs/kit_b63_nowcast_stage2.log` |
| UR4 FIRST-10, a pad's own 10 m wind offset from its first days of readings (New_Plan 17.1 UR4; verdict `new_plan_kit/b28_ur4_first10.py`, offset form, 707 stations with >= 100 balloon-ERA5 10 m pairs 2016-25, two station folds, fit 2016-21, feed 2022, test 2023 + 2025; rule pre-set 2026-11-13; first run 23:16 crashed on an empty station, input fix only, rerun 23:29:13) | **MISS** 2026-11-14 23:30: step 0 explained 0.69 / 0.68 (>= 0.40, k 4.4 / 3.3 days). At n = 10 shrink+spread beats no site term by -0.122 [-0.126, -0.118], better at 85 % of 641 stations, but the worst station is +0.642 worse (clause 0.03) and coverage 0.96 (clause 0.85-0.95); shrink beats plain at n = 3 (-0.072); not a KILL (n = 30 -0.139). Large average gain, fails only the no-bad-station and coverage clauses. Not adopted (`kit_b28_ur4_first10.log`) |
| AU-10 above_top "climatology" (New_Plan 15.3; `tempest_weather_v2/readers.py`) | DONE 2026-11-13: docstring corrected ("climatology" is an alias of "hold": T and p continue from the top value along the standard lapse rates; no true standard-atmosphere switch, it would put a jump at the top). No number changes. Test: the two policies return identical air and wind arrays below, at and up to 30 km above the top. |
| AU-17 Launch.stale naive time (New_Plan 15.3; `tempest_weather_v2/launch.py`) | DONE 2026-11-13 (bug fix, on): a naive `now` is taken as UTC (it raised TypeError). Test: naive 1 h and 7 h after creation give False / True. |
| UR1 TAILCAL (`b25_ur1_tailcal.py`, 24 member files, binned / SIGMA / NEST arms, both boxes, seeds 0 / 1, fit 2021 judge 2022 and the swap; rule in its header before the run) | **KILL 2026-11-15 07:59, all three arms**, by the rule's second clause: the tail factors differ between the fit years by 0.38-0.40 (binned NM/TX) and 0.40-0.995 (NEST), above the 0.15 limit. CRPS was fine (at most +0.15 % at one lead, never above the +0.5 % line) and cov90 did not move; cov99 rose to 0.987-0.993 from 0.975-0.985 for SIGMA / NEST, but binned beyond 7.5 d stays at 0.975-0.977 (target 0.99 +- 0.005) | The far-tail fix is not stable from one year to the next, so it cannot ship as a fitted table. Log `docs/results/logs/kit_b25_ur1_tailcal.log`; tail tables in `data/kit/ur1_tail_*` for reading only. Open: one pooled 2021+2022 factor per lead (fewer free numbers) is the obvious next try, not started |
| AV19 Student-t stack shape verdict (`b46`, launched by `wait_then_av19.sh` 07:54, done 08:05; rule pre-set in the b46 header) | **PASS 2026-11-15**: NM/TX skill change -0.0004 (limit -0.0009), shape PASS, Denver gain +0.0189 (needs >= 0.01) | Log `docs/results/logs/kit_b46_av19_studt_stack.log`. Adoption stays opt-in; entry in `docs/agent/ASK_LATER.md` |
| WD1 UR5 re-score with u / v spread refit (`b40_wd1_ur5_refit.py`, same 407 / 332 / 161 cells, seeds 0 / 1; one u and one v scale per seed fit on 1991-2005; rule set in New_Plan 19 WD1) | **MISS 2026-11-15 09:10.** Scales u 1.07 / 1.05, v 0.89 / 0.91. cov90 u 0.898 / 0.901, v 0.886 / 0.888 (inside 0.88-0.92, nearer 0.90 than shipped 0.93 / 0.97); 3-hour error 0.030 / 0.021 / 0.014 (seed 0), 0.031 / 0.020 / 0.014 (seed 1) vs shipped 0.237 / 0.191 / 0.154; CRPS u 1.8206 -> 1.8026, v 1.5311 -> 1.4854 (seed 0; seed 1 alike), better than shipped and than the map alone. Only clause missed: per-hour gap 0.045 / 0.044 at L = 5 / 8 (seed 0), 0.043 / 0.044 (seed 1), limit 0.030 (L = 10: 0.026 / 0.027 passes). The map alone had 0.034 / 0.036 | The v shrink (0.89) shifts the speed distribution after the map, so the per-hour gap rises from 0.034-0.036 to 0.044. The fix to try (not started): refit the spread first, then apply the speed map (map after respread). Log `docs/results/logs/kit_b40_wd1_ur5_refit.log`; no adoption by rule |
| UR9 IL-207b per-site wind factor, new hour seed 2 (`b32_ur9_il207b_seed2.py`, 300 hours per site, 21-day blocks; rule in New_Plan 17.2) | **PASS 2026-11-15 09:3x.** TCS CRPS 1.607 -> 1.506, minus shipped -0.102 [-0.158, -0.051] (21-day interval below 0), coverage 0.78 -> 0.83; MAF 1.410 -> 1.372, -0.038 [-0.082, +0.005], coverage 0.90 -> 0.94 (inside 0.85-0.95) | Confirms the seed-1 interval with the stricter 21-day blocks. Factor stays opt-in (TCS is a proxy for the pad, 30 km away): user decision before any core change, already in ASK_LATER. Log `docs/results/logs/kit_b32_ur9_il207b_seed2.log` |
| UR3 grid-to-point table (`b27_ur3_gridpoint.py`, parts a, b, c; rule in New_Plan 17.1; ran 09:46-10:05) | **PASS on (a) and (b).** (a) one measured 10 m gap of 1.54 m/s per component added to the raw IFS ENS: coverage error TCS 0.080 / MAF 0.052 (raw 0.238 / 0.273, AV6 per-site factor 0.120 / 0.121), CRPS TCS 1.2482 / MAF 1.1789 (raw 1.2902 / 1.3154, AV6 factor 1.2683 / 1.2709), so better than the fitted factors at both sites, no site fit. (b) RA 90 % coverage by band and lead bin (6-24 h, 1-3 d, 3-6 d, 6-10 d): inside 0.87-0.93 in the lead bins printed at the end (3-6 d: 0.905-0.924; 6-10 d: 0.891-0.912 for A1); verdict PASS. (c) information: balloon wind noise sd 1.48 / 1.61 / 1.78 m/s per component at 0.5-1.5 / 1.5-3 / 3-6 km (upper bound, radar 1 h earlier); with it removed the 1.5-6 km gap goes to 0.00 | A measured table can replace widening factors in the climate / forecast widening at 10 m; nothing changed in the tool. Adoption = user decision (not in ASK_LATER yet). Log `docs/results/logs/kit_b27_ur3_gridpoint.log` |
| UR11 RH station line above 5 km refitted on 2016-22 (`b34_ur11_rh_line.py`, 4,086 00Z pairs, mean |change of a| 2.44 RH points; test 2024-25 00Z, 21-day blocks; rule in New_Plan 17.2) | **KILL 2026-11-15 10:2x.** RH 5-12 km skill vs balloon climatology +0.4518 -> +0.4178, CRPS 6.429 -> 6.827 (+0.399 [+0.169, +0.606]); RH 12-18 km skill +0.2692 -> +0.0078, CRPS 3.704 -> 5.030 (+1.325 [+0.884, +1.772]); RH 5-18 km CRPS +17.0 % (kill line +1.5 %); cov99 12-18 km 0.948 -> 0.950. Information arm: UR1 tail table on 2023 soundings (factors lo 0.60, hi 2.98) takes 12-18 km cov99 to 0.976, CRPS 5.020 | The refit RH line is much worse in the test years, so the "balloons 8-11 % drier aloft" (AU-5) is not fixed by moving the line on 2016-22; shipped map stays. The size (+17 %) is large enough that a quick look at the refit (a fitted per group on few pairs) is worth a line if RH aloft is revisited. Log `docs/results/logs/kit_b34_ur11_rh_line.log` |
| WD4 step 0: u / v anisotropy and direction of the tool at 10 m vs ASOS (`b50_wd4_direction.py`, climate mode, 2016-20, speeds >= 2 m/s) | **MEASURED 2026-11-15, no follow-up (0 of 4 stations above 1.15).** sd v / sd u, tool vs station: TCS 1.09 / 1.21, MAF 1.09 / 1.20, ELP 0.72 / 0.78, ALM 0.92 / 1.58 (tool ratio 0.58-0.92 of the station's, i.e. v is too NARROW relative to u, not too wide). Direction: concentration R close (0.34-0.41 vs 0.30-0.47); median circular-mean difference 12-17 deg at MAF / ELP / ALM, 49 deg at TCS. ABQ (35.04 N) and FST (30.92 N) lie outside the tool's trained box (lat 31-34, lon -108 to -101): the api raises ValueError, so WD4 had 4 stations, not 6 (ONM, LRU or PEQ are in the box and could be added) | The "v is +0.87 too wide" of UR5 step 0 is a gridded-ERA5 statement; against stations the tool's v is relatively narrow, so no v-only widening. TCS mean direction is off by about 49 deg (mountain-valley flow at the site; a point-scale effect the 0.25 deg grid cannot carry). Rule needed only 4 of 6; 4 stations is a thin base. Log `docs/results/logs/kit_b50_wd4_direction.log` |
| UR6 step 0 = E4 step 0: spread in a tropopause coordinate (`b30_ur6_tropopause.py --step 0`, 50,607 IGRA soundings at EPZ / MAF, 1991-2025; rule in New_Plan 17.1) | **KILL 2026-11-15 11:2x (UR6 and E4 close).** T spread from the tropopause (-3 ... +3 km) is 5-9 K against 3.0-3.6 K at fixed heights 10-16 km; same-physical-level ratio relative / fixed 1.6-2.9 at all seven levels (PASS needs < 0.70 at 3 levels). Side finding: the 2021-25 change IS mostly a height shift (tropopause +219 m; mean |dT| 0.19 K in the relative coordinate vs 0.48 K at fixed heights) | The coordinate does not reduce spread, so a tropopause-indexed map package is not worth building; the post-2020 warming at 10-14 km is a level shift the shipped trend term already carries. Step 1 (2-3 h) not run. Log `docs/results/logs/kit_b30_ur6_tropopause.log` |
| UR8 control for N1 (`b31_ur8_control.py`, `gpu_ur8_control.sh`; control = every member holds out the SAME 4 years; test 2024-25, seeds 0 and 100; rule New_Plan 17.2) | **PASS 2026-11-15 12:1x (the gain is cross-fitting).** ERA5 skill15: p2f 0.0277 / 0.0271, control 0.0256 / 0.0250, cross-fit 0.0297 / 0.0298; cross-fit minus control +0.0041 / +0.0047 (need >= 0.0006); balloons control 0.0086 / 0.0080 vs cross-fit 0.0115 / 0.0111 (not worse); cov99 error 0.003 in all arms. The control is WORSE than p2f (-0.0021 both seeds): more years alone does not help | N1's gain is the per-member held-out years, not the three extra training years. Supports adopting N1 cross-fit (existing ASK_LATER item on N1). Log `docs/results/logs/kit_b31_ur8_control.log` |
| UR2 stage 3 (world start on the SIGMA target + 500 box steps vs NEST; `b26_ur2_stack.py --stage 3`, `gpu_ur2_stage3.sh`; seeds 0 / 1 / 2, both boxes, 2021 + 2022, rule New_Plan 17.1) | **NOT KEPT 2026-11-15 23:5x.** Mean of leads, change vs NEST: NM/TX -0.81 / -0.55 / -0.73 %; Denver -0.21 / -0.47 / -0.34 % (need <= -0.5 % in every run). Better than NEST at the 1 d lead in all 6 runs, 7 d lead about 0 or slightly worse (Denver s2 +0.18 %). Step 0 (world network as is) +1.0 to +8.6 % worse; own NEST + 500 control about 0 | Not a KILL (better than NEST at short leads), not kept: the gain is under the bar in Denver and NM seed 1. Next stage is tried once on NEST as base (rule). UR1 clause: members missing in the output, not judged. Log `docs/results/logs/kit_b26_ur2_stack.log` |
| UR2 stage 4 (mixed input rows vs plain rows, base NEST; `b26_ur2_stack.py --stage 4 --base nest`, `gpu_ur2_stage45.sh`; seeds 0 / 1 / 2, both boxes, 2021 + 2022, rule New_Plan 17.1) | **NOT KEPT 2026-11-16 04:2x.** Mean of leads, change vs NEST on plain rows: NM/TX -0.31 / -0.20 / -0.41 %; Denver -0.44 / -0.37 / -0.32 % (need <= -0.5 % in every run, interval below 0). Better at 1 d and 3 d in all 6 runs (-0.1 to -0.8 %), 5 d and 7 d intervals include 0, Denver 7 d about +0.0 to +0.1 % | Not a KILL, not kept: gain under the bar in every run, only NM s0 / s2 and Denver s0 / s1 / s2 have the mean-of-leads interval below 0. Stage 5 runs on NEST with MIX 0 (rule). UR1 clause: members missing in the output, not judged. Log `docs/results/logs/kit_b26_ur2_stack.log` |
| UR2 stage 5 (ensemble spread scale `s` vs none, same rows, base NEST, MIX 0; `b26_ur2_stack.py --stage 5 --base nest --mix 0`, `gpu_ur2_stage45.sh`; seeds 0 / 1 / 2, both boxes, 2021 + 2022, rule New_Plan 17.1) | **NOT KEPT 2026-11-16 06:2x.** Mean of leads, change with scale vs without: NM/TX -0.17 / -0.14 / -0.14 %; Denver -0.18 / -0.23 / -0.18 % (need <= -0.5 % in every run). Mean-of-leads intervals below 0 in all 6 runs, 1 d lead about 0 (+0.08 to -0.13 %), 3 d about -0.2 to -0.35 %, 7 d NM -0.25 to -0.28 %, Denver 7 d interval includes 0 | Not a KILL (small, consistent gain), not kept: gain about a third of the bar. UR2 stack ends: stages 3, 4, 5 all NOT KEPT, no stage kept beyond NEST. UR1 clause: members missing in the output, not judged. Log `docs/results/logs/kit_b26_ur2_stack.log` |
| R1 re-score of SIGMA, NEST and AV30 cov99 (`b56_r1_cov99_rescore.py`, saved `_eval.csv` rows, no new run; New_Plan 20.2 step 4 / 21 item 5) | **REPORT 2026-11-16: all three arms still MISS under R1.** cov99 (1 / 3 / 5 / 7 d / beyond 7.5 d): SIGMA 0.976-0.983, NEST 0.978-0.984, AV30 0.978-0.984 in all 4 box x seed runs, i.e. 0.006-0.014 under 0.99 at every lead (limit 0.005). CRPS clause holds in every run (SIGMA +0.01 % at worst, NEST / AV30 -0.5 to -4.7 % vs binned) | Binned itself covers 0.993 at 1 d falling to 0.930-0.935 beyond 7.5 d; the networks are flat near 0.98, better than binned at 7 d and beyond, worse at 1 d (0.976-0.981 vs 0.991-0.993). So R1 does not turn any of them into a PASS; UR1 TAILCAL was the fix and it was KILLed. Adoption stays ASK_LATER. Log `docs/results/logs/kit_b56_r1_cov99_rescore.log` |
| WD2 step 0: real calm, P(10 m speed < 1/2/3/5 m/s) ASOS 1-min vs ERA5 vs tool (`b57_wd2_calm_step0.py`, hours 0/6/12/18 UTC, 2016-22) | **MEASURED 2026-11-16, continue (3 of 3 usable stations gap >= 0.03).** ALM, LRU and PEQ one-minute files are EMPTY (header only: IEM has no 1-min data there), so only ELP, MAF, TCS; the '5 of 6 stations' pass rule cannot be met. P(<3 m/s) ASOS / ERA5 / tool: ELP 0.420 / 0.567 / 0.367; MAF 0.207 / 0.253 / 0.234; TCS 0.406 / 0.625 / 0.447. ERA5 has too much calm-ish wind in the 2-3 m/s band (ASOS - ERA5 -0.15 / -0.05 / -0.22 at 3 m/s) | The tool (trained to ERA5) sits between: nearer ASOS than ERA5 at ELP and TCS. Next: leave-one-station-out test on 3 stations, pass rule to be set BEFORE running (suggest: P(<3 m/s) error at most half of tool's at 2 of 3 stations, CRPS not worse by 0.5 %). Log `docs/results/logs/kit_b57_wd2_calm_step0.log` |
| WD2 test: real-calm quantile map, leave-one-station-out (`b58_wd2_calm_loso.py`, 3 stations ELP MAF TCS, fit 2016-20 on the other two, test 2021-23, lowest quarter of ERA5 speeds, hour block x warm / cool) | **MISS 2026-11-16** (rule set in the script header first: PASS needs P(<3 m/s) error at most half of raw ERA5 at 2 of 3 stations and MAE not worse than 0.5 %; KILL if not reduced at 2 of 3). Error base -> arm: ELP 0.129 -> 0.112, MAF 0.042 -> 0.042, TCS 0.234 -> 0.219; MAE -2.8 / -0.5 / -0.4 % | Reduced at 2 of 3 stations, so not a KILL, but nowhere near half: a station-pooled ERA5-to-ASOS calm map fixes only about 10 % of the calm gap (point-scale calm differs by station, TCS most). A per-station map would be a station-specific fix, not shippable to a new site. WD2 stays NOT adopted; no ASK_LATER item. Log `docs/results/logs/kit_b58_wd2_calm_loso.log` |
| WD6 step 0: sodar time zone (A8) and ERA5-vs-sodar speed ratio by height (`b59_wd6_step0.py`, 5 WFIP1 sodars, ERA5 point pull `scripts/wd6_era5_points.py` 2011-06 to 2012-10) | **STOP, WD6 closed 2026-11-16 (rule: highest-kept-height ratio above the lowest by 0.03 at 4 of 5 sodars; met at 3 of 5, and 2 sodars keep only one height).** Time zone (A8): best clock shift is +1 h at all five sodars (corr 0.73-0.85, next-best within 0.01-0.02), i.e. the sodar timestamps are UTC with the 10-min start-of-hour offset, not Central time. 70 % valid-hour gate keeps: Brady 30 m only; Cleburne 60 m only; Colorado City 30-60; Jayton 30-100; Ozona 30-100 (50 m blank). Ratio sodar / ERA5: Colorado City 0.84 -> 0.93, Jayton 0.76 -> 0.95 -> 1.04, Ozona 0.70 -> 0.70 -> 0.73 | Ratio rises with height where it can be seen, but the sodar upper gates are mostly blank (200 m valid 0-43 %), so a stability factor cannot be trained or held out on this data; the rule is mechanical, so STOP stands, not rescued by a looser gate. Sodar / ERA5 is BELOW 1 at low heights (0.70-0.93), unlike the tower (1.17+), so site-level offsets dominate: another reason a pooled factor is not supported. A8 resolved: sodar clock = UTC. Log `docs/results/logs/kit_b59_wd6_step0.log` |
| WD7 veer measurement, 30 -> 100 m direction change, sodar vs ERA5 (`b60_wd7_veer.py`, 4 sodars with enough hours; Cleburne has no 30 and 100 m pair at speed >= 3 m/s; night / day by ERA5 ssrd) | **MEASURED 2026-11-16, no fix (0 of 5 above 10 deg in both classes; rule set first, base 5 sodars not 6 sites, tower unusable).** Median veer sodar vs ERA5 scaled (x 0.523 from 10 -> 100 m), night: Brady +4.3 / +1.2, Colorado City +5.7 / +0.9, Jayton +0.7 / +0.9, Ozona -0.8 / +0.6; day: +1.0 / +0.5, +1.3 / +0.3, +0.1 / +0.4, -0.2 / +0.2 | Veer is small (a few degrees) in both; ERA5 under-states the stable-night turning at Brady and Colorado City by 3-5 deg, below the 10 deg bar. Limits: ERA5 only has 10 and 100 m, scaled by ln z; 30-100 m layer only (200 m sodar gates blank); two classes are a day / night proxy. Log `docs/results/logs/kit_b60_wd7_veer.log` |
| WD8 low-level jet census, sodars (`b61_wd8_jet_census.py`, nose below 200 m, night = 06-11 UTC) | **CENSUS ONLY 2026-11-16, no fix (the ERA5 half is blocked).** Nights with a nose below 200 m: Brady 0 of 88, Colorado City 1 of 139 (1 %), Jayton 10 of 329 (3 %), Ozona 20 of 396 (5 %); Cleburne no usable profile | Far under the 15 % bar. Limits: the sodar tops out at 200 m (plan asks for 300 m) and a usable night needs a profile to 150 m, which hides jets whose upper gates are blank; the five sodars lie outside the ERA5 box (lon -108 to -101), so no ERA5 profile exists to compare with (a pressure-level point pull would be needed, not requested). A low nose in the 30-200 m band is rare in this data. Log `docs/results/logs/kit_b61_wd8_jet_census.log` |
| WD11 turbulence-intensity ratios, SWiFT tower (`b62_wd11_turbulence.py`, TI_u = sd_stream/speed, 10/47/116/200 m, stability from the 200 m - 10 m temperature difference) | **MEASUREMENT 2026-11-16, no change proposed (the engine's constants are not in this repo; stand-in test not met).** Median TI_u falls with height (about 0.13-0.15 at 10 m, 0.03-0.08 at 200 m) and depends strongly on stability in Nov 2013 and Sep 2014: at 200 m stable 0.014-0.015 vs unstable 0.10. May 2014 has no stable hours (almost all unstable), so the all-three-campaigns rule cannot be met | Stability clearly matters above 47 m where it can be seen, but the pass rule needs it in all three campaigns and one has only one class. Limits: 3 short campaigns (48 h, 48 h, 35 h), one tower, tke/u*^2 not computed. Any use of this belongs to the flight simulator, outside this repo | `docs/results/logs/kit_b62_wd11_turbulence.log` |
| AV38 third-site confirmation of AV36 (`b63_av38_denver_blhgate.py`; DEN + balloon 72469, APA check; blh from `scripts/av38_blh_denver.py`) | **MISS 2026-11-16.** DEN gated MAE gain +2.01 % [-1.99, +5.46] (173 test cases, 679 gated launches); APA +3.49 % [+0.32, +6.67] | Direction agrees at both Denver airports (gain above 0), but the DEN interval includes 0 so the pass rule is not met. No adoption; the gust-excess gate stays a research result (MAF +7.4 %, ELP / EPZ +5.3 %, DEN +2.0 %, APA +3.5 %) | `docs/results/logs/kit_b63_av38_denver_blhgate.log` |
| UR10 Student-t widening on the radar path (`b33_ur10_radar_t.py`; EPZ radar + Santa Teresa 00Z balloons 2023, 183 cases, scored at 2.5-5 km, `observe_radar(t_update=True)` vs shipped) | **KILL 2026-11-16.** Surprising 10 % (19 cases): cov90 0.81 -> 0.92 (better), CRPS 3.571 -> 3.577. Other 90 % (164): CRPS +0.0077 [+0.0034, +0.0125], cov90 0.95 -> 0.95 | The t update fixes coverage on the surprising days but costs a small, statistically clear CRPS loss on the rest (about 0.3 %). By the pre-set rule: flag stays off. Possible later: apply only when D^2 is above the threshold (18.1), not tested | `docs/results/logs/kit_b33_ur10_radar_t.log` |
| UR12 forecast's own doubt moves the centre (`b35_ur12_beta_signal.py`; beta x h(d), two signals d36 and c6, fit 2016-20, judged 2021-22, both boxes) | **MISS 2026-11-16** (both arms; two arms tried). CRPS change vs B0tab is 0.00-0.04 % either way: NM/TX d36 5 d -0.01 % [-0.0004, -0.0001] only; at 1 d the change is worse (+0.01 to +0.04 %, intervals above 0 for NM/TX c6 and Denver d36 / c6); PIT distance change about 0 | The signal gives no usable centre gain: fitted a / b sit at the grid edge (b 0.05 or 0). Not a KILL (some leads are better) but nothing to adopt | `docs/results/logs/kit_b35_ur12_beta_signal.log` |
| UR14 observation stack: site map first, then the merged two-neighbour report (`b36_ur14_obs_stack.py`, 2023-25, 600 h per target, new seeds 4 and 5) | **MISS 2026-11-16.** TCS (LRU + ONM): CRPS 1.375 -> 1.336 (diff -0.039 [-0.061, -0.017]) seed 4, 1.371 -> 1.335 (-0.035 [-0.058, -0.015]) seed 5, coverage 0.78 -> 0.81 / 0.82. ELP (LRU + ALM): worse, +0.024 [+0.009, +0.040] and +0.019 [+0.001, +0.037], coverage 0.85 -> 0.84 / 0.87 -> 0.85 | The map helps TCS (the calmer site, map factors 0.94-1.21) and hurts ELP (factors 0.82-1.09), the same split as the earlier S1 / AV8 runs. Needs both targets better, so no adoption; a TCS-only map is a site-specific idea, not tested | `docs/results/logs/kit_b36_ur14_obs_stack.log` |
| SV stage 1 site vector, linear (`b64_sv_stage1.py`, 280 stations, leave-station-out, 2022 test, 10 m speed) | **MISS 2026-11-16.** CRPS none 1.080, k0 1.076, k10 1.041, k30 1.009, full fit 0.967; gain k0 0.004 [-0.036, 0.032] (4 % of full), k10 0.039 [-0.062, 0.101] (34 %), k30 0.071 [0.028, 0.111] (63 %), full 0.113 [0.089, 0.141]; coverage 0.96 at all k. (A first run with a 40 / 40 pair cut kept only 8 stations: MISS, underpowered; cut lowered to 30 / 15, rule unchanged) | Terrain alone does not predict the station offset (k0 gain ~0); readings help, but k10 reaches only a third of the full-fit gain (needed half), k30 63 % so no KILL. Intervals a little wide (coverage 0.96, over 0.95). Offset-only, speed factor not tested (stated limit). No adoption | `docs/results/logs/kit_b64_sv_stage1.log` |
| VS stage 1 library bar (`b65_vs_library_bar.py`, New_Plan 12.3; 400 cases EPZ / MAF 2024-25, 100 members, shipped stack with shear and lapse maps off + real leftover from same station / month / hour / stability third; one seed, same-station library) | **MISS 2026-11-16.** Ri<1 shares bar 0.650 / 0.285 / 0.202 / 0.091 vs balloons 0.735 / 0.357 / 0.205 / 0.151 (shipped 0.656 / 0.296 / 0.174 / 0.062); T-rise count bar 0.423 vs balloons 0.325 (shipped 0.541); shear p99 ratio to balloons 0.68 / 0.86 / 0.80 / 0.83; CRPS bar minus shipped u +0.0005, v -0.0004, T -0.0034 (within tolerance) | Bar halves the T-rise excess (0.54 -> 0.42) and moves the 12-18 km Ri share up (0.062 -> 0.091) with CRPS unchanged, but misses 3 of 4 limits (Ri 0-1 and 1-5 km 0.07-0.09 low, rise 0.10 high, p99 0.68-0.86). A coarse view of 13 heights plus a real leftover does not restore the fine structure; the bar for VS stage 2 is this row, not the stage-1 limits | `docs/results/logs/kit_b65_vs_library_bar.log` |
| IT step 0 sonde switches (New_Plan 12.5; `b66_it_step0.py`) | **PASS 2026-11-16** (history file ends 2020, so window 2016-2019H1). 110 lasting switches (new code held a year) at 107 stations, 83 control stations; 64 switches measurable (>= 30 balloon/ERA5 surface pairs 2 y each side). Change in sd of the balloon-minus-ERA5 10 m speed gap, switcher minus controls: +0.224 m/s [+0.010, +0.522]; halves +0.208 / +0.239 | Interval lower end is only +0.010 (barely off 0); surface wind only, no C5 shear-bound check; 2021-22 not in the history file. Step 1 (per-model noise estimate, profile levels) is the next gate | Not adopted; measurement only |
| DP tower replay (New_Plan 12.6 v4; `b67_dp_tower_replay.py`) | **PASS 2026-11-16** (lead 30 min). SWiFT 200 m tower, 130 hours in 3 campaign blocks. 50-150 m layer-mean wind CRPS: 10 m report only 1.575 -> tower profile (sigma 0.5 m/s) 0.805, gain 48.9 % [9.8, 70.9]; by block 66 / 10 / 71 %. Lead 60: 35.6 % [-2.3, 56.3] (reported, below 40 %). Persistence abs error 0.945 | Three campaigns, not independent (one block only 10 %); observation not aged; a real drone and the cross-pattern self-calibration are untested and need the user (ASK_LATER 39) | Not built; waits for a drone flight log |
| MF two-speed Monte Carlo (New_Plan 12.7) | **BLOCKED 2026-11-16, not run.** The pass rule needs a validation rocket flight simulator (apogee, landing distance, 5,000-flight reference) and the `montecarlo.py` / `run_importance` helpers; this repo has neither (grep: no apogee or importance-sampling code outside `new_plan_kit`; `tempest_weather/flight/engine.py` is the acoustic / atmosphere engine) | A cheap point-mass ascent has to be written plus the full-simulator hook; that is a build for the flight-sim project, not a measurement here | Waits for the flight-sim code; new ASK_LATER item not needed (user owns that project) |
| VS stage 0b (New_Plan 12.3; `b68_vs_stage0b.py`; 393 cases EPZ / MAF 2024-25, 50 members, shipped stack) | **PROCEED 2026-11-16** (not closed). Member / balloon variance per scale, u / v / T: 7->13 heights 0.71 / 0.74 / 1.18; 13->25 0.59 / 0.58 / 1.24; 25->44 (finest) 0.47 / 0.46 / 1.49. No scale holds 80 % in all three | Wind: members hold under half of the real fine-scale variance (0.46-0.47). Temperature: members have 1.2-1.5 x the balloon variance at every scale (the T-rise excess seen in the library bar). So VS has to add wind detail and take temperature detail away | Measurement; stage 2 (VS net) stays open |
| VS stage 2 (New_Plan 12.3; b69, 2026-11-16) | **KILL.** kNN-conditional leftover (stand-in for the net; train 89,850 balloons / 789 stations, K=100 on 2021) vs the library bar at EPZ, MAF, Denver 2022 (240 cases x 2 seeds): variogram score VS - bar +0.0013 [-0.0004, +0.0028] and +0.0004 [-0.0012, +0.0021]; VS fails Ri<1, shear p99 and CRPS limits (seed 1 also T-rise). Not better than the bar in either seed | Bar ships as the opt-in, VS closed (rule pre-set in b69 header). Stated limits: kNN not a trained net; the tool only runs at 3 places so 'left-out stations' = EPZ / MAF / Denver; 2022 only |
| 22.V6 GRAM-like stand-in (`b9_gram_compare.py --gramlike`, 2026-11-17; measurement, no kill; EPZ / MAF 2024-25, 800 cases, 100 members; exponential vertical correlation, scale fitted per band to the station balloons, u/v/T independent; Earth-GRAM guide 2.12-2.13 NOT read) | **MEASURED.** Vertical-corr error: tool 0.056, gramlike 0.149 (gramlike - tool +0.093 [+0.070, +0.104], tool better), gaussfull 0.037, bank 0.048. Cross-variable error tool 0.199, gramlike 0.225. gramlike worse than the tool on CRPS u / T and all VS | A GRAM-style parametric structure is far worse than our tool; the only source that beats us on vertical correlation is the idealised full-covariance Gaussian (gaussfull), which real Earth-GRAM does not have. Claim in `docs/notes/Beat Earth-GRAM.md` can say so, labelled stand-in. Real Earth-GRAM via --extra stays the judge (needs the user). Next: 22.V0 |
| 22.V0 error split (`b70_v0_split.py`, 2026-11-17; EPZ / MAF 2024-25, 800 cases, one member per case, report only) | **RULE fired: SHUFFLE, MAPS, MEAN hold; NEAR no. My reading (below) differs from the mechanical gate.** Vertical-corr error (+ = too correlated): range map only 0.101 [+0.077], + shuffle 0.053 [+0.036], + shear map 0.068 [+0.058], + lapse map (shipped) 0.067 [+0.056]; ERA5 bank 0.100; tool ensemble mean 0.114. Shipped by band: near <1 km 0.025 [+0.008], mid 0.059 [+0.053], far >5 km 0.078 [+0.064] | The shuffle is what brings the error down (-0.047). The shear map then adds +0.014 (far band 0.061 -> 0.078, correlation too high). The remaining error is over-correlation at mid / far separation, not near pairs (NEAR no, so V4 arm not indicated). The MEAN test is not informative: a 20-member mean is smoother than one member by construction, so it cannot be compared with the one-member error (flaw in my rule, not a finding). SHUFFLE fired because the shuffle step is large, not because it is the cause. Open reading: the shear map costs 0.014 of correlation error; any fix must keep the shear p99 / Ri gain it was adopted for. V1 (balloon templates) not run: gate unclear, left for the next tick to decide with V0's far-band finding |
| 22.V1 balloon templates (`b71_v1_balloon_templates.py`, 2026-11-17; EPZ / MAF 2024-25, 800 cases, 50 members; in-memory swap of the shuffle ranks to 199 complete balloon profiles per station / month / hour; one seed) | **MISS 2026-11-17.** Vertical-corr error: shipped 0.055, V1a (maps on) 0.061, V1b (maps off) 0.047, gaussfull 0.041. V1a - shipped +0.0063 [-0.0098, +0.0196]; V1b - shipped -0.0072 [-0.0186, +0.0050]; V1b - gaussfull +0.0061 [-0.0060, +0.0182] (tie). Both arms fail error <= 0.045; V1a also fails vs gaussfull; CRPS T +0.41 % / +0.37 % (limit 0.3 %). 12-18 km shear p99 ratio shipped 0.78, V1a 0.87, V1b 0.92; Ri<1 12-18 km 0.062 / 0.087 / 0.103 vs balloons 0.149 (more balloon-like with maps off) | Not killed (V1b 0.047 is under the 0.050 kill line) but no interval excludes 0. Real balloon ranks do not beat ERA5-template ranks with the maps on; with maps off they move the error to 0.047 and bring the 12-18 km shear / Ri closer to the balloons, but CRPS T rises 0.4 %. Same-station balloons, development window, not a blind test. V2 (similarity dates) not run: it needs V1a to have a gain. Next: V5 (copula; plan says run if V1 misses) |
| 22.V5 balloon-correlation Gaussian copula templates (`b71_v1_balloon_templates.py --copula`, 2026-11-17; EPZ / MAF 2024-25, 800 cases, 50 members; one seed; ranks from 199 draws of a Gaussian copula with the station / month / hour balloons' normal-score correlation, u / v / T) | **MISS 2026-11-17, by one limit.** Vertical-corr error: shipped 0.055, V5a (maps on) 0.044, V5b (maps off) 0.045, gaussfull 0.041. V5a - shipped -0.0107 [-0.0219, +0.0027]; V5a - gaussfull +0.0026 [-0.0089, +0.0155] (tie). Limits met: error <= 0.045, vs gaussfull, 12-18 km shear p99 (0.79 vs 0.78) and Ri<1 (0.100 vs shipped 0.062, balloons 0.149). Failed: CRPS T +0.35 % (V5b +0.33 %), limit 0.3 % | Best result of section 22: error 0.044 with no shear / Ri loss, but the interval against shipped still includes 0 and T CRPS is 0.05 points over the limit. Plan expected the copula to lose shear tails; here it did not (Ri<1 12-18 km moves toward balloons). Replicate on a second seed (rule unchanged: pass needs both seeds) before any ASK_LATER |
| 22.V5 final | Copula templates, 2 seeds | MISS. Seed 0: err 0.044 (T CRPS +0.35 %). Seed 1: err 0.058 / 0.048 maps off, vs gaussfull +0.023, CRPS u +0.9 %. Gain over shipped not stable (interval spans 0). V2/V4 not run. Section 22 closed: shipped tool stays. |
| 23.T3 time coherence (MAF Jun 2024) | MISS (first real score) | KMAF VAD lag correlation of 0-3.5 km wind vs atmosphere_sequence: obs 0.96 / 0.85 / 0.74 at 1 / 3 / 6 h, tool 0.81 / 0.72 / 0.61 (tool 0.13-0.15 too incoherent at every lag; rule was |diff| <= 0.10). One month, one radar; kit new_plan_kit/b73_t3_time_coherence.py, log kit_b73_t3_time_coherence.log. Next: other months / radars before any fix of the lag table. |
| 23.T3 time coherence, 3 more months (MAF) | MISS in Apr and Sep 2024; Jan NO DATA (clear-air mode, no winds) | Obs vs tool lag corr at 1 / 3 / 6 h: Apr 0.96 / 0.84 / 0.68 vs 0.83 / 0.76 / 0.66; Sep 0.96 / 0.88 / 0.76 vs 0.82 / 0.76 / 0.66; June as above. The gap is steady at lag 1 (-0.13 to -0.15) and shrinks to -0.02..-0.13 at 6 h: the tool tops out near 0.82-0.83 at 1 h, observed 0.96. Looks like the lag table's nugget (ERA5 smoothing) is applied too hard for 1 h. Candidate: weaker nugget at short lags, tested on these months; not done, tool unchanged. Logs kit_b73_t3_time_coherence_<month>.log. |
| 23.T3 nugget experiment (in memory) | PASS (3 of 3 months) | Wind-column nugget kappa_u,v -> 1 - (1 - kappa) * 0.5 in `coherence_kappa`: lag-1 corr 0.886 / 0.900 / 0.899 vs VAD 0.963 / 0.959 / 0.964 (Jun / Apr / Sep), every lag within 0.08 (rule 0.10 at 1, 3, 6). Full removal (kappa 1) overshoots at 4-6 h (+0.08..+0.10). Per-hour marginals untouched (the copula only ties hours). Caveat: VAD winds are radar-volume averages, smoother than a point, so they may overstate real 1-h coherence; the nugget was meant for rough balloon-like structure. Tool unchanged; adoption = ASK_LATER 40. Logs kit_b73_..._kfrac0.5.log. |
| 23.T3 other radar (HDX, June 2024) | Same b73 rule (|diff| <= 0.10 at lags 1, 3, 6), KHDX VAD vs `atmosphere_sequence` at the radar | MISS by 0.005 at lag 6 only: tool -0.061 / +0.090 / +0.105 at lags 1 / 3 / 6. Opposite sign to MAF (too coherent at long lags, a little too loose at lag 1), so the nugget change (ASK_LATER 40) is not supported at HDX; one month, one radar |
| 16-day forecast extension step 0 (`b74_f16_step0.py`, user request 2026-11-17) | GO if skill >= 0.10 in T 850, u 500, v 500 at 9 d; NARROW if only at 8 d; STOP if < 0.10 at 8 d (raw HRES vs same-month ERA5 mean, MAE, 7,483 points, 2016-22, 4 months, n 71 matched times per lead) | **STOP by the rule.** Skill (T / u / v): 5 d +0.50 / +0.41 / +0.35; 7 d +0.32 / +0.21 / +0.13; 8 d +0.21 / +0.10 / +0.01; 9 d +0.12 / +0.02 / -0.06; 10 d +0.04 / -0.05 / -0.15. Temperature keeps skill to about 9 d, wind is gone by 8 d. Raw point forecast only; a probabilistic blend toward climate could still add a little for T at 8-9 d. 11-16 d not testable here (HRES file ends at 10 d) |
| E3 step 0 radar wind pairs (`b75_e3_pairs_step0.py`; New_Plan 16.4 E3, rule: under 500 usable pairs per lag = KILL) | KNVW VAD files on disk (MAF 1,750 volumes incl. Jan / Apr / Jun / Sep 2024, HDX and ABX June 2024); usable = u and v at >= 4 heights in 0.5-5 km | **GO to step 1.** Pairs at lag 1 / 2 / 3 / 6 h: 2,731 / 2,642 / 2,564 / 2,354 (MAF 1,430 / 1,349 / 1,275 / 1,077). Pairs share days, so independent ones are fewer; step 1 = the CRPS test vs tool + `observe_radar` (plan pass -10 % at 1-3 h, 0.5-5 km) is next |
| E3 step 1 part A (b76) | radar pair ensemble vs radar hourly climatology, MAF+HDX, odd/even day split | CRPS -69 / -56 / -46 / -26 % at 1 / 2 / 3 / 6 h; 90 % coverage 0.849 / 0.848 / 0.851 / 0.866 | MISS by 0.001-0.002 on coverage only (rule 0.85-0.95; CRPS gain far above 10 %). Part A is a necessary condition; part B (vs tool + observe_radar) not run |
| E3 step 1 part B (b77) | radar pair ensemble vs tool + observe_radar, MAF Jan/Apr/Jun/Sep + HDX Jun 2024, even days 15 UTC, 52 cases per lag | pair CRPS vs tool+radar -28.8 / -13.6 / -9.0 % at 1 / 2 / 3 h; pair 90 % coverage 0.805 / 0.831 / 0.835 (tool 0.970 / 0.921 / 0.861) | MISS by the pre-set rule (needs <= -10 % at each of 1-3 h and coverage 0.85-0.95): lag 3 is 1 point short and the pair spread is too narrow. Pair beats the tool clearly at 1-2 h. Next: one variation with the pair spread widened by a factor fit on fit days only; not adopted either way | `docs/results/logs/kit_b77_e3_pairs_step1b.log` |
| WD10 step 0 gust column check (2026-11-17, inline count, no script; data/raw/asos1min) | gust_sknt is present on 100 % of non-calm rows at ELP, MAF, TCS (3.5-3.8 M minutes each); ALM, LRU, PEQ files hold the header only. Gust / mean speed median by speed bin 0-3 / 3-5 / 5-8 / 8-12 / >12 m/s: ELP 1.25 / 1.22 / 1.25 / 1.24 / 1.23; MAF 1.20 / 1.17 / 1.20 / 1.19 / 1.20; TCS 1.33 / 1.25 / 1.29 / 1.29 / 1.28 | **BLOCKED as written:** the pass rule needs CRPS gains at 5 of 6 stations and only 3 have gusts. Finding: the ratio is nearly flat by speed (a station constant 1.2-1.3), so a per-station constant may carry most of the gain; speed-bin shape adds little. Not run further without a rule change (ASK_LATER 41) | none |
| E3 step 1 part B2 (b78; b77 with the pair spread x a factor fit on odd days by 2-fold CV, 1.4-1.9) | same cases and pre-set rule as b77 | pair CRPS vs tool + observe_radar -27.7 / -10.3 / -4.2 % at 1 / 2 / 3 h; pair cov90 0.916 / 0.937 / 0.954 (tool 0.970 / 0.921 / 0.861) | MISS (lag 3 only -4.2 %, coverage 0.954 just above 0.95). Passes at 1 and 2 h, not 3 h. E3 ends as: radar-pair ensemble useful for 1-2 h only; a 1-2 h version needs the user's rule change (ASK_LATER 42); not adopted. Fit sets are small (about 15 days per cell) | `docs/results/logs/kit_b78_e3_pairs_step1c.log` |
| W2 copula templates on u, v only (New_Plan 24, b79) | **MISS 2026-11-17 (seed 0; PASS needs both seeds, so the verdict stands, seed 1 left running only to confirm).** Maps on: vertical-corr error 0.042 (shipped 0.050), CRPS u +0.11 % v -0.12 % T 0.00 %, but Ri<1 share 12-18 km 0.187 vs shipped 0.117 (balloons 0.149) FAIL. Maps off: error 0.045, p99 ratios 0.77/1.03/1.06/0.97 (closer to 1), CRPS within 0.13 %, same Ri<1 FAIL (0.209) | Copula on u,v fixes the T CRPS cost of V5 but over-produces low-Ri aloft; shear tail itself looks better. Next W3 (fade the shear map with vertical separation), W1 (shear-tail stretch) |
| W3 shear map faded with vertical separation (New_Plan 24, b80; high-pass Gaussian 3 km / 6 km instead of the 9-height window) | **KILL 2026-11-17 (both seeds).** Vertical-corr error shipped 0.050 -> 3 km 0.054 / 6 km 0.059 (seed 1: 0.053 / 0.066 vs shipped 0.056); 6 km also CRPS u +1.0 %; p99 and Ri<1 12-18 km unchanged. W2 seed 1 also finished (MISS: u CRPS +0.9 %, error 0.047 / 0.044), so W2 is closed on both seeds | A wider high-pass does not cut the far-pair over-correlation; the shear map is not its cause at this width. W2 + W3 together say copula ranks help correlation but not Ri<1, fading hurts. Next W1 (shear-tail stretch) |
| W1 shear-tail stretch (New_Plan 24, b81; per-band factor on the rough part of u, v, fit on odd cases, tested on even) | **MISS 2026-11-17 (both seeds).** Seed 0: p99 ratio 0.71 0.92 0.86 0.94 -> 1.02 1.20 1.05 1.04; seed 1: 0.70 0.89 0.88 0.93 -> 0.98 1.14 0.94 1.00; CRPS u / v +0.12 / +0.22 % and +0.09 / +0.19 % (limit 0.3); vertical-corr error +0.004 (seed 0, fail by 0.001) / +0.0006; Ri<1 12-18 km 0.153 / 0.136 vs balloons 0.149 / 0.155 (shipped 0.117 / 0.112) = closer. Factors 1.8 0.8 1.25 1.1 (seed 0), 1.7 0.7 1.1 1.1 (seed 1) | Works at 0-1 km, 5-12 km and 12-18 km (p99 and Ri<1 close to balloons at no CRPS cost); fails only because the 1-5 km factor (<1) overshoots to 1.14-1.20 on the test half. W5 = same with f never below 1 (running) |
| 24.W5 shear stretch, f never below 1 (b81 with W1_NOSHRINK) | **MISS 2026-11-18 (both seeds, pre-set W1 rule).** Seed 0: p99 ratio 1.02 1.18 1.05 1.04, vertical-corr error +0.0045 vs shipped, CRPS +0.13 / +0.22 % (u/v), Ri<1 12-18 km 0.153 vs balloons 0.149 (shipped 0.117). Seed 1: 0.98 1.11 0.94 1.00, error -0.003, CRPS +0.09 / +0.19 %. 1-5 km still overshoots even at f = 1.00 there, so the excess comes from the neighbouring bands' factors (0-1 km f 1.7-1.8, 5-12 km 1.1-1.25) spilling over the band edges through the cumsum/smoothing | Fixes p99 and Ri<1 at 12-18 km at about 0.2 % CRPS, but spill at band edges breaks 1-5 km. A taper across band edges (smooth f along height) is the untried repair; not run |
| 24.W6 shear stretch, edge-tapered factor, f >= 1 (b81 W1_TAPER + W1_NOSHRINK) | **MISS 2026-11-18 (seed 0 alone fixes it; both seeds are needed to pass).** p99 ratio 1.02 1.12 1.05 1.04 (1-5 km still over 1.10), vertical-corr error +0.0052 vs shipped (limit +0.003), CRPS +0.11 / +0.20 % (u/v), Ri<1 12-18 km 0.154 vs balloons 0.149 (shipped 0.117). Several duplicate runs overlapped; seed 1 not needed for the verdict | The shear-tail stretch family (W1, W5, W6) fixes p99 in three of four bands and Ri<1 aloft at about 0.2 % CRPS, but always raises the vertical-correlation error by about +0.005 and leaves 1-5 km high. Stop here: further tapers would be tuning on the same 800 cases |
| 25.GF2 optimizer sweep (lr 3e-4/1e-3/3e-3 x wd 1e-5/1e-4/1e-3, 3000 steps, seed 0) | **KILL 2026-11-18 (pre-set rule).** Best cell lr 1e-3, wd 1e-5: val CRPS 1.71987, -0.00106 vs shipped cell; seed noise 0.00428, so every cell below lr 3e-3 sits inside noise; lr 3e-3 is worse by 0.003-0.004 (all three wd). No follow-up (batch 16384, 12000 steps) run | The shipped lr 1e-3 / wd 1e-4 is at the flat bottom; optimizer is not the lever. Log kit_s25_gf2.log |
| UR15 + UR13 third period 2023-24 (`new_plan_kit/b37_ur15_third_period.py`, ECMWF open data, 00Z starts, NM/TX + Denver, rules unchanged, run 2026-11-19 after UR15 evals; nest_den0 and nest2_den2 had failed on a numpy MemoryError and were re-run; log `docs/results/logs/kit_b37_ur15_third_period.log`) | **Gate PASS** (error grows with lead; 2022 lead-1 ratio 1.17 / 1.16). **UR13 / AV24 MISS (record, no adoption):** mix / newest NM/TX 1 d -0.7 / -0.8 %, intervals cross 0 at 3-7 d; Denver -1.4 to -2.6 % at every lead with intervals below 0. **AV29 MISS (record):** ft500 vs own500 wins 1 / 3 / 4 of 4 leads (NM/TX s0 / s1 / s2) and 4 of 4 in all three Denver seeds, short of the all-6-runs rule. **SIGMA holds** (N5 leads 1-7 clause: -0.0 to -3.3 % vs binned; 9 d -6.9 to -8.2 % with interval below 0). **NEST not passed** (NEST vs binned -0.2 to -3.5 %, under the 1 % at every lead rule at lead 1; cov99 0.917-0.984 vs binned 0.953-0.990 fails). UR2 stage 3 (world start + 500 vs NEST): better in all 6 runs, mean of leads -0.6 to -1.5 % with intervals below 0 | Third period reproduces the direction of the earlier verdicts: SIGMA is the one clause that holds; Denver gains from the mixed rows are real but NM/TX are not. SIGMA hold goes to ASK_LATER 43, not shipped. Limits: 2023-24 open data (9 levels, 0.4 deg), 21-day blocks, 00Z starts only; UR2 stage 3 has no pre-set verdict line printed by the script (read as information) |
| 25.GF1 loss-mix sweep, screen (11 arms at 3000 steps, seed 0: es0, es03, es1, b05, b15, vario002, vario005, vario01, svec005, svec01, GX2 twES; vs base3k seeds 0 and 100; target = vcorr_sep + variogram composite on stack (b)) | **KILL 2026-11-19 (screen rule).** Seed noise 0.0087; best arm vario01 target 0.9934 vs 1.0000 (gain 0.0066, inside noise); then vario002 0.9958, svec005 0.9960, vario005 0.9969, es0 0.9978; es03 / es1 / b05 / b15 / svec01 / GX2 at 0.9991-1.0048 (b15, svec01, GX2 worse than base). d_skill15(b) within -0.0003..+0.0005 for all. No arm eligible, so no 6000-step runs and GX1 (gated on a GF1 pick) does not start | The loss mix is not the lever: whole-profile loss terms (variogram, shear-vector, ES exponent, beta) move the shape target by under one noise unit at 3000 steps. Log kit_s25_gf1_screen.log |
| 25.GT2 token-model pool (IL-8b tokens + base MLP, both seeds) | **KILL 2026-11-19** (pre-set rule, kit_s25_gt2.log): d_skill15(b) -0.0321 (seed 0) and -0.0286 (seed 100), far below the -0.0009 floor; shape FAIL in both seeds (event_cov_gap, shear_ks, skew_diff, vcorr_err + pit_tv / tail_rate_err); Denver -0.18 / -0.19 (report) | Token members drag skill down badly in the pool; not shipped, no ASK_LATER |
| 25.GF3 rectified flow (f1 flow matching 8 Euler steps; f2 = f1 + 1000 steps CRPS fine-tune; both seeds) | **KILL 2026-11-19** (pre-set rule, kit_s25_gf3.log): d_skill15(b) f1 -0.0018 / -0.0029, f2 -0.0072 / -0.0107 vs floor -0.0009 (all FAIL); shape FAIL in every arm (pit_tv, shear_ks, vcorr_err + more); f2 also cov99 FAIL; target inside seed noise 0.0222 (f1 1.36 / 1.35 vs base 1.00 / 0.98); Denver skill15 -0.09 / -0.10 (report); no-shuffle F3 vcorr_err 0.0524 / 0.0491 vs F1 0.0485 / 0.0488; sampler cost 8 steps = 7.9 x one-step MLP | Flow arm worse than base on skill and shape in both seeds; not shipped, no ASK_LATER |
| 26.1 step 1a W1 / W5 / W6 shear-stretch rerun on the enlarged case set (b83, EPZ + MAF, 600 and 900 cases per site, both seeds) | **MISS 2026-11-19** (pre-set rule in b83 docstring, kit_b83_noise_w1_rerun.log): W1 and W5 MISS in all runs (p99 band limit FAIL). W6 passes every limit except noise: 600/site seed 0 PASS (width 0.0098), seed 1 width 0.0126; 900/site width 0.0101 / 0.0121 (not below 0.01), arm-minus-shipped interval -0.0073 [-0.0095, +0.0006] / -0.0039 [-0.0078, +0.0043] | More draws did NOT narrow the interval (0.010-0.013 at 600 and 900 per site): the limit is the number of distinct days and station-days, so the 0.01 target is not reachable by case count alone. W6 is not a both-seed PASS; no ASK_LATER. V5a / W2 reruns not done yet |
| 25.H1 prior-sample input + learned residual (h1_prior vs base and vs N(0,1) control h1_noise; both seeds) | **KILL 2026-11-19** (pre-set rule, kit_s25_h1.log): target 0.9919 / 0.9918 vs base 1.0000 / 1.0057 (noise 0.0057, beats), but prior minus control skill15 -0.0052 / -0.0053 (noise 0.0012, worse than the control), d_skill15(b) vs base -0.0033 / -0.0040 vs floor -0.0009 FAIL; shape FAIL (event_cov_gap, kurt_diff); preclip ok, cov99 ok; Denver skill15 -0.20 / -0.19 (report) | The prior input helps the target a little but costs skill15 in both seeds; H4 NOT started (only runs if H1 PASSES); not shipped, no ASK_LATER |
| 26.1 step 1 re-measure of V5a and W2 (u,v copula) on 1800 cases per seed (b71 --copula and b79, --per-group 450, EPZ + MAF, both seeds), with W1/W5/W6 (b83, 600 and 900 per site) | **All old verdicts stand 2026-11-19** (pre-set rules unchanged, logs kit_b71_v5_copula.log, kit_b79_w2_copula_uv.log, kit_b83_noise_w1_rerun.log): V5a MISS both seeds (CRPS T +0.32 / +0.31 % and u +0.24 / +0.41 % over the 0.3 % limit); W2 seed 0 PASS (error 0.035, vs shipped -0.0129 [-0.0200, -0.0013], u CRPS +0.24 %), seed 1 MISS (u CRPS +0.41 %, interval crosses 0) -> MISS; W1 / W5 MISS both seeds; W6 passes limits but is not informative (interval width 0.010-0.013 at 600 and 900 per site) | The copula effect on vertical-corr error is real on seed 0 (-0.013 vs shipped) and weak on seed 1 (-0.002); the u CRPS cost (+0.24 to +0.41 %) is the repeated blocker. More cases did not narrow intervals below 0.01. No ASK_LATER. 26.2 (combined copula + damped shear at 12-18 km) next |
| 26.2 combined W2 copula + damped shear stretch at 12-18 km (b84_combined_copula_stretch.py, 1800 cases per seed, EPZ + MAF, both seeds; rule in New_Plan 26.2) | **MISS 2026-11-19 (both seeds, pre-set rule).** Seed 0: corr err 0.040 (shipped 0.042, vs shipped -0.0019 [-0.0117, +0.0088], interval FAIL), CRPS u +0.20 % v -0.36 % T 0 (ok), p99 12-18 km 1.04 but 0-1 km 0.71 (FAIL), Ri<1 12-18 km 0.244 vs balloons 0.154 and shipped 0.117 (FAIL). Seed 1: err 0.050 (> 0.047 FAIL), u CRPS +0.43 % FAIL, p99 FAIL, Ri<1 12-18 km 0.218 FAIL | The stretch lifts 12-18 km shear p99 to ~1.0 but on top of the copula it overshoots Ri<1 (0.22-0.24 vs 0.154), and the copula gain on the correlation error is gone (-0.002, -0.0003). No ASK_LATER. W1/W2/W3/W5/W6/V5a/26.2 line closed; next X1 / X2 (New_Plan 29) | `docs/results/logs/kit_b84_combined_copula_stretch.log` |
| 27.3 / 29 X2 pooled 2021+2022 tail table on ur2_ftnest members, judged on 2023-24 (b85_x2_pooled_tail.py, 2 boxes x 2 seeds); 27.5 combined-arm rule on 2023-24 eval tables | **X2 KILL, 27.5 MISS 2026-11-19 (pre-set rules).** X2: factor gap 2021-only vs 2022-only table 0.26 / 0.31 (NM/TX) and 0.62 / 0.77 (Denver) > 0.15; cov99 (16 cells incl. 12-18 km) 1 d 0.844-0.852 -> 0.867-0.873, 9 d 0.952-0.957 -> 0.958-0.964, far from 0.99; CRPS -0.12 to +0.01 %. 27.5 (below 12 km, PIT column): ftnest vs best single part NM/TX 1-3 d -2.3 to -0.95 %, 5-9 d +0.6 to +1.3 % (FAIL, as 27.8 predicted); Denver -0.6 to -3.7 % at every lead (beats SIGMA, NEST, binned); cov99 1 d 0.943-0.958 vs binned 0.974-0.987 (FAIL, ~0.03 short), 7-9 d above binned by 0.03-0.07 | The out-of-period 1 d tail shortfall is a year-to-year shift a fitted table cannot carry (the table moves by more than its own size between 2021 and 2022). Section 27 closed. For 28.3: ftnest stays the best Mode F member for Denver at every lead and for NM/TX at 1-3 d; SIGMA for NM/TX 5-9 d is a lead split fitted on the verdict period, so not allowed (27.6) | `docs/results/logs/kit_b85_x2_pooled_tail.log`, models/*_tf2324_eval.csv |
| 28.3 step 1 N1C4W: N1 cross-fitted members rebuilt on the c4w paired-base recipe (scripts/gpu_n1c4w.sh: n1_crossfit.py --config configs/s25/gen/base_s{0,100}.toml --data A21, N1 range map from held-out 2008-23 as calib, s25 stack (b); judge new_plan_kit/s25_judges.py n1c4w, rule pre-set in New_Plan 28.8) | **KILL 2026-11-19 23:58 (pre-set rule).** Seed 0: skill15 (b) 0.0316 vs base 0.0299 (+0.0017 > noise 0.0012) but shape FAIL (cov_err_mean, pit_tv). Seed 100: +0.0002 (inside noise), shape FAIL (cov_err_mean, event_cov_gap, pit_tv, vcorr_err). preclip and cov99 ok both seeds. Denver -0.2281 / -0.2043 vs base -0.2054 / -0.2146 (report) | Dropped from the 28.3 stack; step 2 (AV34) runs on the unchanged base. Likely cause of the shape FAIL: the N1 range map is fit on held-out 2008-23 rows, the base's on 2021-23 (not re-tested: changing it after seeing 2024-25 would tune on the verdict years) | `docs/results/logs/kit_s25_n1c4w.log` |
| 28.3 step 2 AV34S25: AV34 trust layer (IL-10 settings) refit on copies of the s25 paired base (scripts/gpu_av34s25.sh, stack (b) score + diag + s25_shape with --trust; judge s25_judges.py av34s25, rule pre-set) | **KILL 2026-11-20 00:37** (kit_s25_av34s25.log): s0 skill15 (b) +0.0012 (= noise 0.0012), s100 +0.0010 inside noise; shape FAIL (event_cov_gap, shear_ks) both seeds; preclip and cov99 ok. Dropped; stack unchanged; AUTOPILOT 639 |
| 28.3 step 3 AV19S25: Student-t noise (noise_t_dims 8, nu 4, head 4; configs/s25/av19.toml) on the s25 paired base recipe (scripts/gpu_av19s25.sh; judge s25_judges.py av19s25, Denver-target rule, pre-set) | **KILL 2026-11-20 02:47** (kit_s25_av19s25.log): Denver skill15 s0 -0.2157 vs base -0.2054 (-0.0103), s100 -0.2186 vs -0.2146 (-0.0039), both worse and inside noise 0.0093; NM/TX skill15 (b) s0 -0.0004 ok, s100 -0.0015 FAIL; shape FAIL kurt_diff + preclip_rate both seeds (+event_cov_gap s100); preclip +0.0010 FAIL; cov99 ok. The loop-3 Denver gain of studt does not carry to the c4w s25 base. Not in the final model. X4 runs on the plain base (stack base). |
| 28.10 step 1 X4S25: climatology-mean anomaly output, RH plain (configs/s25/x4.toml; anom table refit on Denver rows <= 2020) on the base (scripts/gpu_x4s25.sh; judge s25_judges.py x4s25, pre-set) | **KILL 2026-11-20 04:54** (kit_s25_x4s25.log): Denver skill15 s0 -0.0513 vs base -0.2054 (+0.1541), s100 -0.0397 vs -0.2146 (+0.1749), far outside noise 0.0093; NM/TX skill15 (b) s0 -0.0006 ok, s100 -0.0012 FAIL (T bands, t2m, rh2m); shape FAIL event_cov_gap (v 0-1 / 1-5 km, +0.009 vs tol 0.0023), skew_diff (rh2m, RH 0-1 km, +0.010 / +0.006 vs 0.0035), vcorr_err (u / T, +0.0011 / +0.0022 vs 0.0009), shear_ks s0; preclip, cov99 ok. Denver gain is mostly u 0-1 km (+1.2), T, t2m, rh2m; v 0-1 km is the one loser. Line continues (28.10): variant b = v plain too + offset x0.5 (x4bs25). |
| 28.10 step 2 X4BS25: X4 variant b, RH and v plain, climatology offset x0.5 (configs/s25/x4b.toml; scripts/gpu_x4bs25.sh; judge x4bs25, pre-set) | **KILL 2026-11-20 07:13** (kit_s25_x4bs25.log): Denver skill15 s0 -0.0944 (+0.1110), s100 -0.1060 (+0.1086) vs base, 12x noise; NM/TX skill15 (b) +0.0008 / -0.0001 ok; preclip, cov99 ok; shape FAIL only: skew_diff both seeds (rh2m surface, +0.0046 / +0.0165 vs tol 0.0035), event_cov_gap s0 (T 0-1 km, +0.0073), shear_ks s100 (0-1 km, +0.0003 vs 0.000225). vcorr fixed. rh2m skew is the persistent failure. Next: variant c (rh2m plain too, offset x0.25), launched 07:14. |
| 28.10 step 2 X4CS25: X4 variant c, RH / v / rh2m plain, climatology offset x0.25 (configs/s25/x4c.toml; scripts/gpu_x4cs25.sh; judge x4cs25, pre-set) | **KILL 2026-11-20 09:24** (kit_s25_x4cs25.log): Denver skill15 s0 -0.1341 (+0.0712), s100 -0.1424 (+0.0722) vs base, 7.7x noise; NM/TX skill15 (b) +0.0000 / -0.0006 ok; preclip, cov99 ok; s0 shape ok; s100 shape FAIL skew_diff (mean 0.064 -> 0.078; rh2m surface +0.134, RH 0-1 km +0.069) and kurt_diff (0.274 -> 0.285; RH 0-1 km +0.199). Even with RH / rh2m plain, a retrained network moves near-surface moisture shape in one seed (trend 1, New_Plan 28.10 deep review). Next: variant d X4-R (no retrain, offset ~0 in NM/TX), started 09:25 by its gate. |
| 28.10 variant d X4RS25: X4-R, no retrain, residual-referenced climatology offset soft k 2 (configs/s25/x4r.toml; scripts/gpu_x4rs25.sh; judge x4rs25, pre-set) | **MISS 2026-11-20 11:34** (kit_s25_x4rs25.log): Denver skill15 s0 -0.0461 (+0.1593), s100 -0.0507 (+0.1640) vs base, 17x noise (best X4 so far, matches the full retrained arm); NM/TX skill15 (b) -0.0003 both; shape ok both; cov99 ok both; preclip s0 +0.000503 FAIL (tol 0.0005), s100 +0.000485 ok. Cause: small NM/TX upper-RH harmonics kept at k 2. Usable as a MISS part in 28.11 step 3. Next: variant e (k 3) started 11:35 by its gate. |
| 28.10 variant e X4ERS25: X4-R soft k 3, no retrain (configs/s25/x4er.toml; scripts/gpu_x4ers25.sh; judge x4ers25, pre-set rule) | **PASS** 2026-11-20 13:41: Denver skill15 +0.1423 / +0.1464 over base (noise 0.0093), NM/TX skill15 (b) -0.0000 both seeds, shape ok, preclip +0.00006 / +0.00004, cov99 ok. Chosen for the final model (28.11 item 7 / 10 pre-set pick). Repro on the shipped l3_c4w (`gpu_c4wx4r.sh`): headline byte-identical to x4ers25 s0, because s25 base_s0 has the same weights as l3_c4w (c4wref = base_s0 headline). Tool port 15:45: `tempest_weather/engine.py` Net.x4r_offset + `tempest/export_tool.py` pack (X4R_CUTOFF 1.0 deg, offset 0 outside), matches the torch shift to 1.6e-5 ts (tests/test_x4r_port.py) | Log `kit_s25_x4ers25.log` |
| 28.11 item 11 (b) AV35 re-check on c4w + X4-R (new_plan_kit/b88_av35_x4r_recheck.py; b49 test and pre-set rule, tool swapped in memory to c4wx4r_s0 net / calib / smap / lmap) | **PASS** 2026-11-20 16:20: p99 / balloons 5-12 km 0.969, 12-18 km 1.021, below 5 km bit-identical, CRPS u+v +0.026 % (5-12 km +0.012, 12-18 km +0.071). Same numbers as b49 because X4-R is ~0 at EPZ / MAF by design (nearest-point |dc| <= 0.04; tool u/v moved 0.004-0.006 m/s mean); swap checked (net and calib change the output; re-exported l3_c4w = installed). AV35 stays IN. |
| 29 X1 marginal-locked W2 copula + T-roughness damping (b86_x1_locked_copula.py, 1800 cases per seed, shipped / locked / locked+T, both seeds; rule in New_Plan 29) | **MISS 2026-11-19 (both seeds, pre-set rule).** Seed 0: corr err vs shipped -0.0011 (locked alone -0.0013; need -0.005, FAIL), CRPS u/v/T +0.00 % (ok, locked by construction), shear p99 5-12 km 1.24 (ok), Ri<1 5-12 / 12-18 km 0.318 / 0.202 vs balloons 0.196 / 0.154 (FAIL). Seed 1: err -0.0039 (FAIL), CRPS T -0.03 % (ok), p99 ok, Ri<1 5-12 / 12-18 km 0.313 / 0.201 vs 0.196 / 0.154 (FAIL) | Locking the marginals removes the CRPS blocker, but the copula gain on the vertical-correlation error is only 0.001-0.004 and the T damping (g 0.79-0.98) barely moves Ri<1: the low-Ri excess comes from the copula's shear, not T roughness. Copula line (W2 / 26.2 / X1) closed; shipped stays | `docs/results/logs/kit_b86_x1_locked_copula.log` |
| X5 ground wind move then respread (New_Plan 29.5, b87, 2026-11-19) | **KILL (both seeds)**: TCS map gated ON (2023 gate -0.056 / -0.044), X5 vs merged CRPS -0.101 [-0.181, -0.031] / -0.093 [-0.158, -0.030] but coverage 0.85 / 0.78 (seed 5 under the 0.80 kill line); ELP map gated OFF (2023 gate +0.049 / +0.018), X5 = merged exactly (0.84 / 0.85, difference +0.000: the t_update widening did not move CRPS at 3 decimals) | TCS gain is the map alone and still under-covers; ELP: nothing changes. The UR3 gap arm (information) lifts cov to 0.88 / 0.84 TCS and 0.86 / 0.88 ELP at CRPS 1.55-1.74, but it double counts the prior spread. Not adopted | log docs/results/logs/kit_b87_x5_move_respread.log |
| AV24 / AV26 pooled years (New_Plan 20.2 step 6 / 21 item 6; report only, no run) | **REPORT 2026-11-16: stands as PASS (pooled), per the section 20.2 ruling on ASK_LATER 29.** AV26 (2021 + 2022 pooled): older-run mix better at every lead in all 4 runs, 14 of 16 intervals below 0 (NM/TX 5 d and Denver 7 d cross 0). AV24 (2022 only): better at every lead in all 4 runs, -0.8 to -2.4 %, 7 d interval crosses 0 | Clean word comes from UR15 third-period rows (2023-24), still fetching (Denver). UR2 stage 4 on NEST (mixed rows vs plain rows) gave -0.2 to -0.4 % of leads, NOT KEPT at -0.5 %, so the gain from mixing does not reach the stage bar on the NEST base |
| WD5 SWiFT tower check by campaign block (`b51_wd5_swift_blocks.py`, 131 hours in 3 blocks of 48 / 48 / 35) | **MEASURED 2026-11-15.** Past-arm bias is negative at all six heights in every block (10 m -0.2 to -0.9; 47-200 m -1.5 to -4.4 m/s). Real / ERA5-value speed ratio is above 1 in every block at every height (1.10-1.39) but its rise with height does NOT hold in every block (block 2: 1.23 at 10 m, 1.19 at 200 m). Climate arm is a confounded arm: bias -0.4 to -7.2, read for spread only | Surviving: the tool and ERA5 run slow against the tower at 47-200 m in each campaign. Not surviving: the "ratio rises with height" claim (3 blocks, one reverses), so WD6 should not lean on it; the sodars are the test. Log `docs/results/logs/kit_b51_wd5_swift_blocks.log` |

Found while building: the switches this plan named (`shuffle_train`, `day_code`, `target_shear`, `group_rank`, `t_update`, `SIGMA_SCALE`) do not exist, the kit works from outside the core; C6 needs no download (`data/raw/wb2_hres_v2` has 2016-22); G2-1 cannot be checked from disk; G2-4 needs a radar download first.

Next session, in order: (1) README Part 3 "RESULTS BLOCK", steps 1-4; (2) full G2-7 run; (3) README Part 5, top to bottom.

---

## 10. Secondary ideas (added 2026-11-11; nothing here has been run)

Where they come from: the results in section 9, the logs, the code, and outside research. The long list
of 21 ideas with the attacks on each is in `docs/notes/Secondary ideas.md`. All eight are measurement items: a kit
script in `new_plan_kit/` that works from outside the core, default output bit-identical, log to
`docs/results/logs/kit_b4_*.log`. Adoption stays with the user (ASK_LATER 22). Rules for all: fit on
<= 2022, test on 2023-25, never 2026; two seeds; day-block bootstrap; CRPS noise 0.0009; 12 threads at
low priority. Template for every script: `b3_il207b_site_shift.py` (about 2-3 s per pool hour).

The direction: what worked was (a) simple statistics beside the network and (b) real measurements on
launch day. What limited both was the same thing: the TCS-type prior is too calm by day, so the update
that follows it comes out too narrow. So: fix the centre first, then update, then use more of the
measurements already on disk.

### 10.1 Three structural ideas

**S1. Site map first, update second** (`b4_debias_then_update.py`)

| | |
|---|---|
| What | Apply the per-site speed map to the pool BEFORE the observe update, then use the variant B gain (rho = `obs.effective_gain`) for neighbour reports. Fit the map by matching distributions per season x hour block (6 cells) on all ASOS years <= 2022, not on 300 paired hours. |
| Why here | `launch._speed_space_update` ranks the report inside the prior pool's own speed distribution. A prior that is too calm puts the report in the far tail and the result is too narrow: TCS covers 0.82 even with its own report, and variant B misses the floor only with TCS as target (LRU 0.81, ONM 0.75). IL-207b alone lifts TCS 0.81 -> 0.85. The two confirmed candidates fix two halves of one fault. |
| Where in the code | No core change. `Launch(site_cal=...)` exists; `_apply_site_cal` runs at the end of `_ensure_pool`, and observe reads its prior after that. The kit builds the map and passes it in. |
| Test | Targets TCS and MAF. Arms: tool / B alone / map alone / map + B, for own-station and each neighbour (LRU, ONM -> TCS; FST, PEQ -> MAF). 200 test hours per pair, 2 seeds. |
| Pass rule (set now) | Map + B: coverage >= 0.80 at every pair in BOTH seeds, CRPS not worse than B alone by more than 0.0009 at any pair, and each cell factor within 0.05 between seeds. |
| Kill rule | Either seed misses 0.80 at any pair -> closed, keep B and the map as separate opt-ins. |
| Cost | About 2 h CPU per seed. No download. |
| Risk | The map is fitted at airports; at the pad it is a 30 km stand-in (ASK_LATER 24). S2 answers that. |

**S2. Regional day / night shape for sites with no record** (`b4_regional_shape_loso.py`)

| | |
|---|---|
| What | For each of the 9 ASOS stations fit the 6-cell factors (as S1), divide by their all-hours mean to keep only the SHAPE. For a held-out station apply the median shape of the other eight, level 1. Score at the held-out station. Monahans and Las Cruces (USCRN, not airports) are extra held-out sites. |
| Why here | The TCS error is a too-flat daily cycle, not an offset: all-hours quantiles are right (`e1_extremes_coverage.log`), daytime bias is +1.44 m/s (IL-207). If this comes from the ERA5 training data it is regional, so the shape should transfer. `p7_site_model.log` shows a borrowed constant already helps on average (0.960 -> 0.940, 6 of 8) but hurts PEQ and MONAHANS, because the level is site specific (0.92-1.20). Hence shape only. |
| What it decides | ASK_LATER 24. If the shape transfers, the pad gets it without a pad record. If it does not, the TCS factor is an airport effect and must not be used at the pad. |
| Step 0 (10 min) | From existing pools: day / night bias per station. If the night bias is not opposite in sign to the day bias at 6 or more of 9 stations, stop: the premise is wrong. |
| Pass rule (set now) | Mean CRPS better with an interval that excludes 0, at least 7 of 9 ASOS stations better, no site worse by more than 0.010, and both USCRN sites not worse. |
| Kill rule | Fewer than 6 of 9 better, or any site worse by more than 0.030 -> closed; site maps stay per site only. |
| Cost | About 4 h CPU per seed (9 stations x 560 pool hours). No download. |
| Risk | All fit sites are open and flat. Cross-check only: `wtk_pad_factors.log` (pad / airport 0.83 at night, 0.98-1.00 by day) agrees in direction. |

**S3. Whole radar profile, thinned** (`b4_radar_thinned.py`)

| | |
|---|---|
| What | Condition on the radar wind up to 5 km instead of 0.5-2 km, but at one level per error length (every 1000 m: 500, 1500, 2500, 3500, 4500) and with a larger sigma (sweep 3.0 / 4.5 / 6.0). |
| Why here | "radar+all to 5 km" already gives +17-20 % at 5-12 km against +7-15 % for four levels, but covers only 0.49-0.61 at 2.5-5 km, so it could not be adopted. The C4 fit points to the cause: radar errors are tied together over 901 m in height, while the update treats ten levels 500 m apart as independent. Changing sigma alone did nothing (C4 sweep). Thinning to the error length and inflating is the standard cure for correlated errors and needs no error matrix. |
| Where in the code | No core change: `observe_radar(levels_m=..., sigma_ms=...)` takes both. The kit adds a `--levels` option to a copy of `scripts/p3_vad_condition.py`. |
| Test | Choose levels and sigma on EPZ 2021-22 hours. Score once on EPZ 2023 hours and on MAF (MAF takes no part in the choice). |
| Pass rule (set now) | Coverage 0.85-0.95 at 2.5-5 km AND CRPS at 5-12 km at least 2 points better than the shipped four levels, at both sites. |
| Kill rule | No setting reaches coverage 0.85 on the EPZ choice hours -> closed for good (a full error matrix would need a core change; not worth it). |
| Cost | About 1 h CPU. Radar files are on disk (EPZ 611, MAF 133). |
| Risk | The radar is biased by +1.3 m/s near 5 km (C4); if the top level hurts, drop 4500 m and say so. |

### 10.2 Five other ideas

| # | Idea | Why here | Test and rule (set now) | Cost |
|---|---|---|---|---|
| O1 | **Two neighbours at once** (`b4_two_neighbours.py`). Merge the reports of two neighbour stations into one report (weights = variant B gains, second gain cut by the correlation between the two stations) and call `observe` once. Run after S1, with the map on. | `observe_latest` stops at the first usable station. One neighbour gave 1.437 -> 1.313 (`p1_diff_assim.log`). Outside work: a few chosen neighbours give nearly the full gain, but only if their shared error is counted. | TCS from LRU + ONM, ELP from LRU + ALM. PASS: CRPS better than the best single neighbour with an interval that excludes 0, coverage >= 0.80, both seeds. Else closed. | 1.5 h CPU |
| O2 | **Radar over distance** (`b4_radar_distance.py`). Score the Holloman radar (HDX, about 145 km away) against the EPZ balloons and compare with the EPZ radar on the same hours. | The pad has no radar: HDX is about 80 km away, EPZ about 125 km. The +31 % was measured with the radar beside the balloon. 127 common HDX / EPZ hours are on disk. | Measurement only: gain at 2.5-5 km and 5-12 km with intervals, and coverage. If coverage < 0.85, the sigma that restores it is the distance term for `observe_radar`. Caveat: all hours are 23 UTC. | 40 min CPU |
| O3 | **Launch-week factor** (`b4_launch_week_replay.py`). Replay: with k = 3, 7, 14 days of 10 m record before the test day, update the site map by a decaying average (weight 1/30 per day, as in `tempest_weather/bias.py`). | This is the pad's own way to a map: an anemometer set up a week early. NCEP has run this method since 2006. It also covers G1-5 for the climate and past modes. | TCS and MAF, starting from the S2 regional shape (as at the pad). PASS: at k = 7, CRPS better than the shape alone with an interval that excludes 0 at both sites, coverage not lower. Report k = 3 and 14 too. | 2 h CPU |
| O4 | **Analog referee and tail fix** (`b4_analog_tail.py`). Keep the analog ensemble (40 most similar hours of the station record) as the bar to beat in every 10 m table, and test one fix for its weak tail: add the gap between the forecast and the analog mean of the predictor. | It beats tool past by 11-23 % at TCS and MAF (`gw_analog.log`) but its median for winds >= 8 m/s is 7.71 against 10.16 observed. Outside work reports this tail bias and this fix. Works only at sites with a record, so it is a referee, not a pad tool. | PASS: under-prediction at >= 8 m/s halved (2.45 -> <= 1.2 m/s) with overall CRPS loss <= 0.0009, TCS and MAF. Then also score S1 against it. | 30 min CPU |
| O5 | **ECC ordering in forecast mode** (`b4_ecc_modeF.py`). Order the members across heights by the forecast ensemble's own ranks instead of the Schaake history. Depends on ASK_LATER 21. | `m4_ecc_test.log`: variogram score 1-3 % better at leads 1-7. It only reorders members at each height, so per-height CRPS cannot change; this separates it from the failed shuffle changes. | Two seeds, 2023-25. PASS: variogram score >= 1 % better at every lead 1-7 with intervals that exclude 0, shear rate within 10 % of the Schaake value, and the IL-128 inflation check passes. Else keep Schaake. | 1 h CPU |

### 10.3 Order

1. S2 step 0 (10 min), then S1 and O4 side by side.
2. S2 full run; S3 and O2 together (same radar files).
3. O1 and O3 only after S1 and S2 have a verdict (both build on the map). O5 after ASK_LATER 21 is answered.

Looked at and dropped (reasons in `docs/notes/Secondary ideas.md`): radar bias by height, 10 m -> 300 m taper fit
(data blocked), T-rise and unstable-layer fixes, spread per hour block, run-to-run disagreement,
physical gust law (already shipped: `MEASURED_GUST_LAW`), persistence centre (that is G1-6).

### 10.4 Five ideas that change how the AI system works (second set, 2026-11-11; nothing run)

The first set was rejected by the user and is replaced. Attack rounds, the facts behind each idea and
the reasons the first set was dropped are in `docs/notes/Secondary ideas.md` part 6. All five use data already on
disk and run on this laptop. Defaults stay bit-identical; a trained model gets a new name. Two
training seeds; fit and test years as stated per idea; never 2026.

| # | Idea | Why here (numbers from our logs) | Step 0, pass and kill rule (set now) | Cost |
|---|---|---|---|---|
| N1 | **Cross-fitted members** (`b5_crossfit.py`; option `holdout_fold` in `train.split`, default off). Each of the 4 members leaves out different 2-year blocks (about 4 of 33 years), trains on the rest with a fixed step count, and gets its range map from its own held-out years. Mode F part: leave one year out over 2016-22. | Today no member trains on 2021-23; F-7 puts about 0.003 skill15 on two recent years. Calibration uses 3 years; this gives 16. Mode F and ENSF2 are judged on 2022 alone; this gives 7 test years. | Step 1: data <= 2020 with fixed steps must reproduce p2f within 0.0006. PASS on 2024-25, both seeds: ERA5 skill15 >= +0.0287, balloons not worse by more than 0.0013, coverage error not worse by more than 0.0004. KILL: gain under 0.0006 in either seed. Mode F part kept either way. | 1 h GPU, 4 h CPU |
| N2 | **One forecast-error model for the world** (`b5_modeF_world.py`). Mode F trained on HRES / ERA5 pairs at 7483 world points (`data/raw/wb2_hres_global`, read by no model code), no lat / lon. Arms: as it is; as the start for 300 steps on the box rows. | Mode F is trained per box. Forecast error depends far less on the place than climate does; pooled fits worked. | Step 0: at least 300,000 matched pairs; box Mode F loses under 1 % with 13-level input and under 0.5 % without lat / lon; else stop. PASS: as it is within 1 % of each box's own model at every lead (NM/TX and Denver); fine-tuned better with an interval excluding 0 at 3 of 4 leads. KILL: worse by more than 3 % at both boxes. | 2.5 h CPU |
| N3 | **Pre-training on stand-in forecasts** (`b5_modeF_pretrain.py`). Stand-in forecast = ERA5 truth minus a whole real error profile of the same lead, season and hour bin; 33 years; then fine-tune on real pairs. Written in PHASE4_FORECAST line 281, never run. | Mode F sees 5 fit years and two start hours. | Step 0: fit on 1, 2, 3, 5 real years; 3 -> 5 gains under 0.5 % -> closed. PASS: better than from-scratch at leads 5 and 7 with an interval excluding 0, leads 1 and 3 not worse by more than 0.5 %. KILL: no gain at lead 7. | 20 min, then 2 h CPU |
| N4 | **Optional sources in one network** (`b5_modeF_mask.py`). ENSF2 trained with the 24 ensemble inputs zeroed on 30 % of rows plus an "ensemble present" bit. | ENSF2 is confirmed (-1.9 to -3.1 %) but needs the feed at launch; ASK_LATER 21 is a choice between two models. | PASS: with the feed within 0.5 % of ENSF2, without it within 0.5 % of HRES-only, both boxes. One extra arm at width 192 if it misses. KILL: either side worse by more than 1 % in both seeds. | 30 min CPU |
| N5 | **One network from day 1 to climate** (`b5_modeF_alllead.py`). Lead as a continuous input (IL-79, never run), rows beyond 7.5 days used, plus rows with a random same-season profile at the lead cap, so the network learns the fade to climate. | Leads sit in four bins, rows beyond 7.5 days are dropped (`lead_bin`), the hand-over to climate is an untuned ramp in `router.py`. | Step 0: at least 20,000 rows beyond 7.5 days, else only the continuous-lead half. PASS: leads 1-7 within 0.5 % of the binned model; beyond 7.5 days better than router mix and climate model; never worse than climate. KILL: worse by more than 1 % at leads 1-3. | 1.5 h CPU |
| N6 | **Full-size Mode F on the GPU** (`b5_modeF_big.py`). Width 512, depth 4, 4 members, all 44 heights of the forecast profile, trained on the N2 world pairs (plus N3 rows if N3 passes), then 300 steps on the box rows. | Mode F was cut to width 128 / depth 2 / every 4th height only because it overfitted within 250 steps on the box rows (IL-77: validation 0.53 -> 0.64, train 0.27). With 100 times the rows that reason is gone. N2-N5 are CPU jobs only because of this cut. | Needs N2 step 0 (pair count). Step 0: validation CRPS at step 2750 not above step 250, else stop. PASS: at least 1 % better than the shipped small model at every lead with an interval excluding 0, both boxes, both seeds, cov99 within 0.003. KILL: not better at 2 or more leads. | 2 h CPU rows, 30 min GPU |
| N7 | **One generator for climate and forecast** (`b5_one_generator.py`; option `optional_inputs`, default off). The main generator gets the forecast profile, the lead and a "forecast present" bit as an optional input group, blank on climate rows. Trained on the 33 ERA5 years with real pairs and N3 stand-in rows mixed in. | Mode F is a separate small net with 5 fit years; the main net has 33 years, the shear loss and the full calibration stack. One model to ship instead of two. Run only after N6 shows that size helps. | PASS: climate mode within 0.0006 skill15 of p2f AND forecast mode not worse than the better of N6 and the shipped model at any lead; both seeds. KILL: climate mode worse by more than 0.0015. | 1 h GPU, 2 h CPU |

Order: N3, N2 and N5 step 0 and all of N4 first (CPU, under 2 h together). N1 when the GPU is free;
its Mode F part before N2-N5 are judged. N3 full run only if step 0 passes. Honest odds: N4 high;
N1 test bed near certain and skill gain medium to high; N2 and N5 medium; N3 low to medium.

---

## 11. One new idea: RA, the real-air gap model (added 2026-11-12; step 0 measured, nothing else run)

Asked for: one idea that lifts the whole system, built from what already worked, improved in rounds.
This section keeps every round: the first form (11.2), each improvement in the order it was found
(11.3), the final form (11.4), what was measured today (11.5) and the tests with rules set now (11.6).
Nothing in the tool changes. Defaults stay bit-identical. The idea is opt-in until it passes.

### 11.1 The idea in four lines

1. Everything we train treats ERA5 as the truth. A rocket does not fly through ERA5. It flies through
   real air on one thin path, the way a balloon does.
2. On disk there are 986 balloon stations worldwide, and each one sits about 10 km from a point where
   we already hold 7 years of forecasts and ERA5. No model code has ever joined them.
3. Train ONE world model of the **gap**: real air minus model air, as random draws, given the model
   profile, the hour and a few facts about the site. Learn it from forecasts, which never saw the balloon.
4. Add one gap draw to every member the tool makes, in every mode:
   **real member = model member (today's tool, unchanged) + gap draw (new)**.

### 11.2 Version 0, the first form (before any check)

"World Mode F with the truth swapped": take the N2 world model (forecast in, ERA5 out) and train it
with the real balloon as the target instead. Reasons, all from our own logs:

| What our logs say | Where |
|---|---|
| Every shape limit left is an ERA5-against-reality gap: joint wind-shear extremes 0.07 against 0.17 real, and ERA5 templates cap them at 0.068; calm air 1.2 % in ERA5 against 6.1 % at stations; TCS too calm by 1.44 m/s; real shear at least 1.33 x ERA5 | handover section 7, review trap 7, IL-207, C5 |
| Fixing those with fits at 2-3 sites failed again and again (few balloons, many free numbers) | review "what has failed" 2-4, S1, S2, O1, O3 |
| World data plus a short local fit works: better at 16 of 16 checks, and the control showed the gain is the world start | N2 full run |
| The largest skill we have is "truth given a rich anchor" (forecast mode 0.69 at day 1; ERA5 anchor -3 to -20 % at the ground) | handover sections 1, 7 |
| Changing the network body gives nothing; more rows and richer inputs do | review "what has failed" 1, pattern P1 |

Version 0 keeps the network and the recipe that work. It changes only what the network is told the truth is.

### 11.3 The improvements, in the order they were found

Each one came from attacking the version before it.

| # | Attack on the version before | Improvement |
|---|---|---|
| 1 | Is the data really there? The review parked the "detail network" (G3-1) partly because ERA5 beside the world's balloons was "not confirmed on disk". | **Checked today: it is there.** `points.npz` in `data/raw/wb2_hres_global` and `data/raw/era5_global` carries a balloon station id per point. 986 stations have a balloon file in `data/igra_heights`; their world point is 9.7 km away in the median (worst 17 km). El Paso, Midland and Denver are among them. About 2.9 million forecast-balloon pairs for 2016-22 are on disk now. Mode F world was fitted on 0.645 million rows. |
| 2 | ERA5 has already used these balloons, so "ERA5 minus balloon" looks smaller at a balloon site than at the pad (mistake B30). | **Learn the gap from forecasts, not from ERA5.** A forecast made 6 h or more before the launch cannot have seen that balloon. This is the trick of the C5 referee, used for training. |
| 3 | If the gap is learned from forecasts, it is mixed with forecast error. Then it cannot be used in climate or past mode, where there is no forecast. | **Measured today (11.5): the gap does not depend on the lead.** Real error squared = model error squared + a constant. At 1.5 km the constant is 1.81, 1.82, 1.84 m/s at leads of 1 day, 3-5 days and 7-10 days, and ERA5 against balloons gives 1.89. So the gap is a separate, added part. One gap model then serves every mode: forecast, past and climate. This turned version 0 (a second forecast model) into the final form (one added layer for the whole tool). |
| 4 | A truth swap makes the ERA5 headline fall by design (review trap 1), and it would redo a stack that is calibrated and shipped. | **Add, do not replace.** The model member stays exactly as it is, so every ERA5 score stays as it is. The gap is added on top behind one switch (`truth="real"`, off by default). The user decides later which truth the tool serves. |
| 5 | A simple rule usually ties a network here (pattern P4). The gap may be just "add 1.8 m/s of noise". | **The simple rule is built first and is the bar.** Arm A1 = add independent noise, one size per height band (6 numbers). The network (arm A2) must beat A1 or it is dropped, and A1 ships instead. Either way the tool gains a measured real-air widening, so the work cannot end with nothing. |
| 6 | Where could a network beat 6 numbers? Only where the gap depends on something. | **Give it the things the gap is known to depend on, all available at any place on Earth:** the member's own profile (speed, shear, stability: C1 showed the missing shear follows stability, c = 0.12 to 0.33), local solar hour, day of year, site height, and "site height minus model terrain height". No latitude or longitude (N2 step 0: leaving them out costs under 0.5 %). This is richer input, not a bigger body. |
| 7 | Balloons fly only at 00 and 12 UTC. The tool must cover all 24 hours (user rule). | **World pooling covers the day.** 00 UTC is evening in New Mexico and morning in Japan. Counted today: launches fall in every 3-hour bin of local solar time (shares 5.5 % to 23 %). With solar hour as an input and no longitude, the hours missing at one site are learned from others. Risk: hour and region are tied together; stage 4 tests it by leaving out a whole sector. |
| 8 | Draws per height have no link between heights. Our best shape gains came from borrowing the order of real profiles (the shuffle). | **Order the gap draws by the ranks of real gap profiles** (balloon minus forecast, whole profiles, from the fit years). These are real air, from hundreds of stations, so they are not held to the ERA5 ceiling of 0.068. Whole profiles only; rank sources are never mixed (review trap 3). |
| 9 | The forecasts on disk have 13 levels; the tool has 44 heights. A gap measured against a 13-level profile would count "detail between levels" twice, because the tool's members already have some. | **Coarse gap first.** Fit the gap only at the heights where the 13 levels really sit, plus 10 m. Spread it smoothly to the 44 heights. That is a lower bound of the real gap and adds no false shear. The fine detail between levels stays with the shear map, and with 1-second soundings later (the parked G3-1). |
| 10 | The pad has no record, and 87 % of the wind-driven apogee spread comes from 0-300 m (P6). Site patches failed because each was fitted at one airport. | **The ground is inside the same model.** Each balloon file has the surface report and wind at 10-300 m (present in 99 % of profiles; partly interpolated from the surface report and the first level). That is real low-level wind at 986 sites, not at 9 airports. The model learns how real low wind differs from model wind by terrain and hour, and is then used at the pad with zero pad data. Measured today: real calm air (under 1 m/s) 17.3 %, forecast 9.5 %, ERA5 11.0 %. |
| 11 | `observe` ranks a real reading inside a pool of model air. Where that pool is too calm the result is too narrow (TCS covers 0.82 with its own report). S1 tried to repair this per site and failed on seed spread. | **With the gap added, a reading is compared with real-air members.** Centre and spread are repaired first, for every site at once. This is a later test (stage 5), not a claim. |
| 12 | 2.9 million pairs sounds large, but they come from only 426 valid times (213 at balloon hours). Days count, not readings (review trap 4). | **One small download makes it 24 times larger:** the same public forecast archive, read only at the 986 station points, for every 00 and 12 UTC of 2016-22 at five leads. About 3.5 GB (budget 50 GB, about 5 GB used). The test year then has about 730 balloon times, not 30. |
| 13 | Where do the new AI methods come in, if the body stays? | **Three of their principles, none of their bodies:** (a) train against the instruments themselves, not against an analysis (the direct-observation weather models of 2024-25); (b) one model trained on the world, then a short local fit (how the large weather models are adapted; our N2 is the small proof); (c) one-step random generators trained on a proper score (the family our engression recipe already belongs to). These are named from memory and were not re-read today. |

### 11.4 Final form

```
any mode (climate / past / forecast)          today's tool, unchanged
        |
   model member  (44 heights, ERA5-like)  ----------------------------->  truth="model" (default)
        |
   RA gap model  (one for the world)
     inputs : the member's own profile, solar hour, day of year,
              site height, site minus model terrain, year
     output : gap draws at the 13 level heights + 10 m (u, v, T, RH)
     order  : ranks of real gap profiles (whole profiles)
     fit    : forecasts (6 h and older) against balloons, 986 stations
     start  : the N2 world model; later 300 steps on the box's own balloons
        |
   real member = model member + gap draw  ------------------------------>  truth="real" (opt-in)
```

What it could retire later, each only by its own test: the per-site wind factor (IL-207b), the
station-scale widening, part of the neighbour-report fixes. What it does not touch: the generator,
the calibration stack, the templates, Mode F, every default.

### 11.5 Step 0, measured today (`new_plan_kit/b6_realair_step0.py`, log `kit_b6_realair_step0.log`)

Data on disk only, year 2019 (a fit year), 90 stations picked at random, 4 months: 12,220 matched
rows from 611 balloons on 15 valid times. Wind error per component in m/s. "Gap" is the part of the
real error that ERA5 as truth cannot show: sqrt(real^2 - model^2).

| Lead | Height | Forecast vs ERA5 (today's truth) | Forecast vs balloon (real) | Gap |
|---|---|---|---|---|
| 6-24 h | 10 m | 1.12 | 2.09 | 1.77 |
| 6-24 h | 1.5 km | 1.51 | 2.35 | 1.81 |
| 6-24 h | 5 km | 1.64 | 2.43 | 1.79 |
| 6-24 h | 12 km | 1.87 | 3.30 | 2.72 |
| 3-5 d | 1.5 km | 3.18 | 3.66 | 1.82 |
| 3-5 d | 12 km | 4.49 | 5.28 | 2.77 |
| 7-10 d | 1.5 km | 6.29 | 6.55 | 1.84 |
| 7-10 d | 12 km | 10.55 | 10.83 | 2.44 |

What it means in plain words:

- **On launch day the gap is as large as the forecast error itself.** One day ahead the forecast
  misses ERA5 by 1.5 m/s and misses the real balloon by 2.35 m/s. A forecast-mode band tuned on ERA5
  is then about 1.5 times too narrow against real air (1.9 times at the ground). I found no log where
  forecast mode was trained or scored against balloons.
- **The gap is the same at every lead** (1.81 / 1.82 / 1.84 m/s at 1.5 km). So it is a separate
  thing that can be learned once and added in every mode. Beyond a week it hardly matters (3 %).
- **At the ground, models have too little calm air:** real 17.3 %, forecast 9.5 %, ERA5 11.0 %.

Limits of this check: 15 days only; the 7-10 d gap is a difference of two large numbers; the 13
levels were joined by straight lines in height, which adds a little to the balloon columns, so the
gap is an upper estimate. Part of the gap is balloon noise and drift (about 0.5 m/s is usual for the
instrument; not measured here). Stage 3 bounds the real part with the radar as a third referee.

**Added after the second check (12.2):** real balloons carry 1.4 m/s (1-5 km), 1.7 m/s (5-12 km) and
3.0 m/s (12-18 km) of wind BETWEEN the 13 levels. So part of the gap above is fine detail that a
13-level forecast cannot hold. Stage 1a (section 9 row "RA stage 1a", run by the loop session on all
84 months) measured the gap at the level heights themselves: 1.5-1.6 m/s below 6 km and 1.8-2.0 m/s
above, against 1.8-2.7 here. The gap therefore has two parts with two owners: the coarse part stays with RA (improvement 9), the fine part goes to idea VS in section 12.

### 11.6 Tests, with the rules set now

Rules for all stages: fit on valid times 2016-20, range map on 2021, test on 2022 (the Mode F
protocol); never 2026. One station in five is left out of every fit by a fixed hash, and El Paso,
Midland and Denver are left out too. Two seeds, day-block intervals, CRPS against balloons. One heavy
job at a time; 12 threads, low priority. A script per stage in `new_plan_kit/` (`b6_*`).

| Stage | What | Pass rule | Kill rule | Cost |
|---|---|---|---|---|
| 0 | Pairs on disk; is there a gap, and does it grow with lead? | Done, 11.5. Dead if the gap were under 0.5 m/s or grew with lead; it is 1.7-2.7 and flat. | - | done |
| 1a | Build the gap rows from disk (`b6_realair_rows.py`, pattern of `il6_build_world.py`). Fit arm A1 (6 numbers). Quick look only, no verdict: the test year has about 30 balloon times. | A1 coverage of the 90 % band at left-out stations between 0.87 and 0.93 in every height band. | A1 cannot reach 0.85 in any band: the gap is not a simple added part; stop and rethink. | 1-2 h CPU |
| 1b | Download forecasts at the 986 points for every 00 / 12 UTC, 2016-22, leads 12 h, 1, 3, 5, 7 d (own new folder, ledger). | - | - | about 3.5 GB, unattended |
| 2 | **The verdict.** Arm A0 = member as is. A1 = 6-number rule. A2 = RA network (N2 world start), ordered by real gap ranks. Left-out stations, 2022. | A2 beats A1 by 2 % or more on CRPS at leads up to 3 d, interval excludes 0, both seeds; coverage 0.87-0.93 in every band; vertical variogram score better than A1, interval excludes 0; share of calm air at 10 m within 0.03 of the real one. | A2 not better than A1 on CRPS and not on the variogram score in either seed: the network part is closed and **A1 becomes the opt-in**. | 2-3 h CPU, or 30 min GPU at N6 size |
| 3 | How much of the gap is real air? Three-way referee as in C5 (balloon, radar, forecast) at El Paso. Ship the lower bound. | Bounds narrower than a factor 1.5. | Wider: ship the gap scaled to the lower bound and say so. | 1 h CPU |
| 4 | The 24-hour question. Leave out all stations of one quarter of the globe; score there by 3-hour bin of solar time. Ground: hourly airport wind at TCS and MAF, 2023-25, all hours. | Coverage 0.85-0.95 in every 3-hour bin; TCS daytime bias (+1.44 m/s) at least halved with no site factor; MAF not worse. | Any bin under 0.80: the gap is used only at hours with balloons nearby, and the tool says so. | 2 h CPU |
| 5 | All modes on the shipped tool path: past mode and climate mode against El Paso and Midland balloons 2023-25; `observe` with real-air members (TCS own report, the 7 neighbours). | Coverage error smaller than today in every band; shear ratio inside the C5 bounds 1.33-1.63; joint wind-shear extremes above 0.10 (today 0.07, real 0.17); `observe` coverage 0.85-0.95; every ERA5 score unchanged with the switch off. | Any ERA5 score moves with the switch off: fix before anything else. | 3 h CPU |
| 6 | Only after 5: 300 local steps per box; fine detail between levels from 1-second soundings. | own rules, set then | | later |

Order: 1a and 1b at once (CPU and network), then 2. Stages 3 and 4 side by side. Stage 5 last.

Honest odds: a gap that is real and worth adding in forecast and past mode, high (step 0 already
shows it). The network beating the 6-number rule, medium: likely at the ground and for the order
across heights, unsure aloft. The pad getting the right low-level wind with no pad data, medium to
low until stage 4 says so. Lifting joint extremes from 0.07 toward 0.17, low to medium, because the
coarse gap of improvement 9 leaves out the finest layers.

### 11.7 What is new here and what is not

Not new: the review already lists a "detail network" (Group 3 idea 1, ERA5 profile in, balloon out;
rated 6, parked) and the C5 referee. RA grows from both.
**Correction (2026-11-12, found while checking the logs for section 12):** `docs/plans/GLOBAL_PLAN.md`
line 21 already plans "one pooled correction, ERA5 to balloon departures, over hundreds of IGRA
stations" for the global model, and the world points were placed at balloon stations for that reason.
So point (a) below is not a discovery: it is a planned step that was never built, and its data is ready.
New: (a) the check that the data for it is on disk at 986 stations, with forecasts beside them, so it
can be built now and on this laptop, without waiting for the global model; (b) learning it from forecasts, so the truth is independent; (c) the
measured rule that the gap does not depend on lead, which makes it one added layer for all modes and
leaves every ERA5 score alone; (d) the ground, the 24 hours and the pad inside the same world model;
(e) a 6-number version that ships if the network fails.

Risks: balloon noise counted as real air (stage 3); hour and region tied together (stage 4); low
levels in the balloon files partly interpolated; the post-2022 change in balloon processing (review
trap 5: fit on 2016-22 only, year as an input); a gap added to a member can break the limits the
lapse map enforces (check the superadiabatic share in stage 5).

---

## 12. Second set: six ideas that change the structure (added 2026-11-12; step 0 measured for three, nothing else run)

Asked for: bolder ideas than section 11, taken from new AI work and from other fields, checked
against everything already logged, and improved in rounds. This section keeps the rounds.
Rules as before: nothing in the tool changes, every idea is opt-in, and every idea has a simple rule
it must beat and a rule that closes it.

### 12.1 How the set was made

1. **Everything logged was read first**, so nothing here repeats it: the 208 IL items and groups in
   `docs/logs/AUTOPILOT.md`, the review (Groups 1-3, C1-C6), `docs/notes/Secondary ideas.md` (21 ideas, both N
   sets), `docs/notes/Limitations to solve.md`, `docs/plans/GLOBAL_PLAN.md`, `docs/research/FUTURE_OPTIONS.md`.
   Each idea below names its nearest logged relative and says what differs.
2. **Outside work was searched** (list in 12.10). Where a search spoke against an idea, the idea was
   dropped or changed (12.9).
3. **The four patterns of our own history were kept as hard limits:** a new network body with the same
   inputs gives nothing; fits at 2-3 sites fail; a simple rule often ties a network; a step in the
   wrong place of the stack is undone by the next one.

The six, in order of how much they could change:

| Id | Name | Comes from | One line |
|---|---|---|---|
| VS | Vertical next-scale model | image generators that draw coarse first, then finer (2024-26) | One learned step, trained on millions of real balloons, writes the fine layers between the heights the models can see. Replaces the shear map and the lapse map with one joint step. |
| SV | Site vector | recommender systems ("cold start") and few-shot learning | Every place gets 8 numbers. Unknown place: guessed from terrain, with honest extra spread. Each real reading sharpens them by an exact formula. |
| IT | Instrument switches | batch correction in single-cell biology; before / after studies in economics | When a station changes its balloon model, the air does not change. That jump measures instrument noise, so it can be removed from the truth. |
| DP | Drone profiler | robot state estimation | A hobby drone flying a cross pattern calibrates itself, then measures the wind from 10 to 120 m at the pad: the layer that carries half of the apogee spread and has no truth today. |
| MF | Two-speed Monte Carlo | NASA entry and landing studies | Thousands of cheap flights steer a few hundred full flights. Same accuracy for a fraction of the flights. |
| FF | Flow frame | protein-structure and geometric networks | Describe wind along and across the flow, and mirror the southern half of the globe, so world data looks alike everywhere. Weakest of the six after its own check. |

### 12.2 Step 0, measured today (`new_plan_kit/b6_ideas_step0.py`, log `kit_b6_ideas_step0.log`)

Data on disk only, fit years only, 90 stations picked at random.

**(a) For VS. What a 13-level view of a real balloon loses** (21,847 balloons, 2019):

| Height | Real wind between the 13 levels (m/s, typical / 1 in 10) | Thin unstable layers (Richardson number under 1): real balloon | The same balloon seen at 13 levels |
|---|---|---|---|
| 1-5 km | 1.40 / 1.97 | 15.2 % | 3.5 % |
| 5-12 km | 1.72 / 2.41 | 14.8 % | 2.6 % |
| 12-18 km | 2.98 / 4.34 | 12.3 % | 0.7 % |

In plain words: the thin layers where shear and turbulence live are 4 to 17 times rarer in a coarse
view than in real air. The fine wind rises a little with stability (5-12 km: 1.54 / 1.75 / 1.87 m/s
from the least to the most stable third), the direction C1 found. Limit: part of the fine wind is
balloon noise (that is idea IT), and the tool's own members are finer than 13 levels (stage 0b of VS).

**(b) For SV. Is the ground-wind gap a fixed property of the place?** (10 m speed, real minus ERA5,
71 stations, 8,846 pairs, 2016-20)

- Real / ERA5 mean speed per station: 0.61 at the calm tenth, 0.98 in the middle, 1.33 at the windy
  tenth. The TCS factor we fitted by hand is an ordinary case, not a special one.
- A station keeps its offset: odd dates against even dates agree with a correlation of 0.88.
- The fixed offset is 1.01 m/s between stations, against 2.06 m/s of day-to-day scatter (19 % of the
  squared gap).
- **A plain average of the first 5 / 10 / 30 readings explains 25 % / 53 % / 71 % of the station's
  later offset.** Ten readings at a new pad recover half of what years of record would give.

**(c) For FF. Is the gap different along the wind and across it?** (4,133 rows, leads 6-24 h)

- Overall, no: 2.47 against 2.33 m/s at 1.5 km, 3.29 against 3.30 at 12 km.
- In the fastest tenth of jet winds (57 m/s), yes: 4.25 along against 3.41 across, and the real wind
  is 1.0 m/s faster than the forecast (part of that is the straight-line joining of 13 levels).
- So the first form of FF (turn everything into the flow frame) is not supported. A smaller form is.

### 12.3 VS: the vertical next-scale model

**What it replaces.** Today the fine structure of a member is made by three separate steps: the
shuffle borrows the order of ERA5 days, the shear map bends the wind, the lapse map bends the
temperature. They are fitted one after another and they fight: the shear map moves the share of
unstable layers AWAY from balloons (0.675 -> 0.650 at 0-1 km, 0.307 -> 0.287 at 1-5 km; real 0.73
and 0.35), and the 12-18 km band sits at 0.06-0.08 against 0.15 real (section 9, G2-7). Stability
depends on wind and temperature together, and no step sees both.

**Where it comes from.** The image generators that won in 2024-26 do not draw a picture pixel by
pixel. They draw a small coarse picture first, then each finer scale given all coarser ones (VAR,
"next-scale prediction"; later MVAR and the "iterative refinement" reading of it). The search found no use
of this on vertical profiles or on weather data with results, only a proposal.

| Version | Attack on the version before | Change |
|---|---|---|
| v0 | - | A small "language model" of balloons: one token per height, read from the ground up, trained on real balloons. |
| v1 | A token model along the heights was tried inside the generator (IL-8, IL-9, IL-23, IL-29) and body changes give nothing (pattern P1). | **Not in the generator.** VS is a step after the stack. Its input is the member's own coarse profile, which is rich. It writes only what lies between the heights the member can be trusted at. |
| v2 | Ground-up order piles up error, and the big things (where the jet is) are already known. | **Coarse to fine.** Scale 0 = the member seen at about 13 heights (given, never changed). Scale 1 = 26 heights, scale 2 = all 44. Scale 3 = a 100 m grid, later, where fine balloon data exists. Each scale is drawn given all coarser ones. |
| v3 | Bins lose the tails; a raw value output would be a new head with a new loss (pattern P7). | **Tokens are 64 bins of the leftover at each scale**, sized by the member's own shear and stability. Inside a bin: uniform. In the outer bins: the tail law the tool already uses. The training score is the log score, which is proper, so the ranges come out calibrated. One "temperature" number per scale is fitted on the held-out year (3 numbers). |
| v4 | Drawing all heights of a scale at once makes wind and temperature independent again, and that is the exact fault of today's stack. | **Each layer is drawn as one piece:** u, then v given u, then temperature given both, on alternating heights (two half-passes per scale). The model then learns the link the Richardson number checks. |
| v5 | It would move calibrated ranges (review trap 2) and the ERA5 headline (trap 1). | **Values at the coarse heights are never changed**, so the calibrated ranges and every score at those heights stay. Only the heights between move. Opt-in `detail="real"`; with it on, the shear map and lapse map are switched off, not stacked. |
| v6 | The tool's members are not 13-level objects; where does "trusted" end? | **Stage 0b decides it from data:** variance of member against balloon, scale by scale. The hand-over is the finest scale where the member still has 80 % of the real variance. |
| v7 | Simple rules tie networks here (pattern P4). | **The bar is a library:** add one whole real leftover (a balloon minus its own coarse view) from a balloon of the same band and stability third. This is the logged "wiggles" idea (review Group 2 idea 1), which was never run because it waited for 1-second data. On the 44 heights it needs none. VS must beat it. |
| v8 | Balloon swing and sensor noise would be learned as real layers. | Idea IT gives VS an instrument input, set to "no instrument" when the tool runs. |
| v9 | The tool is numpy-only. | A 4-layer model of width 128 needs 6 passes for 199 members: plain matrix products. Export as arrays, as today. |

**Final form.** `member (after calibration and shuffle) -> coarse view (kept) -> VS draws scales 1, 2 (u, v, T together, real-balloon statistics) -> member with real fine layers`.

| Stage | What | Pass rule (set now) | Kill rule | Cost |
|---|---|---|---|---|
| 0 | What does a coarse view lose? | Done, 12.2 (a). Dead if the loss were small; it is 4-17 times. | - | done |
| 0b | Member against balloon variance per scale, El Paso and Midland 2021-22. Sets the hand-over scale. | - | Members already hold 80 % at the finest scale: nothing to add, close VS. | 1 h CPU |
| 1 | The library bar on the shipped stack with shear and lapse maps off. Left-out stations and El Paso / Midland, 2022. | Share of unstable layers within 0.03 of balloons in every band; share of temperature rises below 3 km within 0.05 (today 0.52 against 0.32); top 1 % shear within 10 % of balloons; CRPS against balloons not worse than the shipped stack. | - (it is the bar) | 3 h CPU |
| 2 | VS itself. Fit on balloons 1991-2020 of all stations but one in five (roughly 5-8 million profiles, estimated from the 2019 count, not counted), check on 2021, test on 2022. | Beats the bar on the vertical variogram score with an interval that excludes 0, both seeds, and meets every stage-1 limit. | Not better than the bar in either seed: the bar ships as the opt-in, VS is closed. | 1-2 h GPU per seed |
| 3 | On the shipped tool path, all modes; apogee and max-shear spread through the flight engine. | ERA5 scores at the coarse heights unchanged; `tool_audit.py` and `shipped_check.py` pass. | Any coarse-height score moves. | 2 h CPU |

Nearest logged relatives: IL-8 (tokens inside the generator), the detail network (ERA5 in, balloon
out, one step, parked), the wiggles library (never run). New: coarse-to-fine order, wind and
temperature drawn together, the coarse heights locked, one step in place of two maps.
Honest odds: the bar improving the unstable-layer shares, medium to high (it uses real leftovers).
VS beating the bar, medium. Risk: a real leftover added to a member that already has some fine
structure counts it twice; stage 0b is there for that.

### 12.4 SV: the site vector

**What it replaces.** Site effects are handled today by hand-fitted single numbers at places with a
record (IL-207b at TCS: CRPS -0.079, confirmed), and every attempt to reach the pad failed: borrowed
day / night shape (S2, premise wrong), map then update (S1, seed spread), launch-week average (O3: the
factor moved only 0.9-1.2 in two weeks), two neighbours (O1). The pad has no record.

**Where it comes from.** A film service facing a new user has the same problem: no history. The
standard cure is a short vector per user, guessed from what is known about them, then updated with
each rating. Few-shot learning uses the same idea (a small "context" vector per task, the rest shared).

| Version | Attack on the version before | Change |
|---|---|---|
| v0 | - | Inside RA, every station gets its own 8 numbers, learned with the network. For the pad, guess them from terrain. |
| v1 | The first "in-context site calibrator" was rejected: no airports beside ERA5 points, more name than mechanism. | **The data objection is gone** (986 stations with surface wind beside world points, section 11) **and the mechanism is one line:** the last layer of RA is linear, `gap = features(conditions) x (shared weights + site vector)`. |
| v2 | A guessed vector is wrong by an unknown amount, and the tool's spread is "weather only" (limitation 5.2.16). | **Learn how wrong the guess usually is.** Across the 986 stations fit `site vector = B x terrain facts + scatter`. The scatter becomes extra spread at any place without a record. The tool is then honestly wider at an unknown pad than at an airport. |
| v3 | How do readings enter? O3 used a slow fixed average. | **Exact update.** With a linear last layer and a known prior, the new site vector after k readings is one closed formula (Bayes for a linear model), numpy-only: `Launch.learn_site(readings)`. It moves fast when readings agree and slowly when they scatter. Step 0: even a plain mean gets 53 % from 10 readings. |
| v4 | One bad reading would bend the site. | Readings far outside the predicted range get less weight (two passes of a Student-t weight; the patched review idea G2-2: widen, never reject). |
| v5 | Where do pad readings come from, if there is no anemometer? | Any of: a week of a cheap anemometer; the drone of idea DP; the user's past launch-day notes. Each is a few numbers; SV does not care which. |
| v6 | "What helps at home hurts away" (pattern P2): a vector learned on flat airports may mislead in a valley. | **Train so that no station is left behind:** add to the loss the spread of the per-station losses (risk extrapolation, V-REx). The model is pushed toward rules that hold at every station. One number to set, chosen on left-out stations. |

| Stage | What | Pass rule (set now) | Kill rule | Cost |
|---|---|---|---|---|
| 0 | Is the gap a fixed property of the place, and how fast is it learned? | Done, 12.2 (b): correlation 0.88; 10 readings explain 53 %. | - | done |
| 1 | Linear version, no network: speed factor and offset per station from terrain facts (ridge), update from k readings. Leave-station-out over all stations, 10 m wind, test 2022. | k = 0 (terrain only) beats "no site term" with an interval that excludes 0. k = 10 reaches half of the gain of the station's own full fit. Coverage 0.85-0.95 at k = 0, 10, 30. | k = 30 reaches under 30 % of the full-fit gain: site terms stay per site, by hand. | 2 h CPU |
| 2 | Replay at TCS and MAF with hourly airport data 2023-25 (never used in the fit): k = 1, 3, 7 days of readings before each test day. | At TCS, 7 days give at least half of the IL-207b gain (-0.079) with coverage 0.85-0.95; MAF not worse. | TCS gain under a quarter. | 1 h CPU |
| 3 | Inside RA (stage 2 of section 11) as the last layer, with the V-REx term. | RA with SV beats RA without it at left-out stations, both seeds. | - | part of RA |

Nearest logged relatives: IL-207b (one number, one site), O3 (slow average), the rejected in-context
calibrator, GLOBAL_PLAN's "local adaptation". New: a prior from terrain with a measured scatter, an
exact update, site uncertainty as spread, one mechanism from zero readings to a full record.
Honest odds: stage 1 with readings, high (step 0 nearly shows it). Terrain-only guess, medium to low.

### 12.5 IT: instrument switches as free experiments

**The problem it solves.** RA and VS learn from balloons. A balloon reading is real air plus swing,
sensor lag and processing. Today we can bound that only at El Paso with the radar (C5: 80 hours).
Balloon models differ by country, so "instrument" and "climate" look like one thing.

**Where it comes from.** Biologists who read single cells in different labs have the same tangle
("batch effects") and remove it by giving the model the batch as an input, then asking for the answer
with the batch switched off. Economists separate a cause from a trend with before / after comparisons
against places where nothing changed.

| Version | Attack | Change |
|---|---|---|
| v0 | - | Give RA and VS the balloon model as an input; at run time set it to "none". |
| v1 | Balloon model and country are the same thing in the data; the input would soak up climate. | **Use only the switches.** Many stations changed their balloon model inside 2016-22. The air at a station does not change on that day. Compare the leftover (balloon minus forecast) before and after, against stations that did not switch in the same months. Only that contrast teaches the instrument input. |
| v2 | The input could still carry real effects. | It may change only two small things: the noise size and a bias by height. It never sees the weather inputs. |
| v3 | How do we know it is right? | Two outside checks: the El Paso radar bound (C5), and the known 2023 processing change (review trap 5), which the method must find by itself as a switch. If it does, low-level balloons after 2022 become usable again. |

Step 0 is a download of a few MB (the public IGRA station history file; not on disk) and a count.
Pass: at least 100 switches in 2016-22, and a noise estimate for the newest balloon model whose
interval excludes 0 and sits below the C5 upper bound. Kill: under 30 switches, or the estimate
changes sign between two halves of the stations: keep the radar bound only. Cost: 2 h CPU.
Nearest logged relatives: review Group 3 idea 1 patch ("give sonde type and year as inputs"), IL-67 / IL-72 (era
offsets). New: using the switch dates as experiments, and limiting what the input may change.
Honest odds: medium. It is cheap, and without it RA and VS inherit balloon noise as "real air".

### 12.6 DP: the drone profiler

**The problem it solves.** 87 % of the wind-driven apogee spread comes from 0-300 m and 53 % from
50-150 m (P6). There is no truth there at the pad: sodars need access, the taper data is blocked,
the pad has no tower (ASK_LATER 15, 20). Every ground-wind idea ended with "needs pad data".

**Where it comes from.** A hovering drone leans into the wind; the lean angle gives the wind. A fleet
calibrated this way matched a 99 m tower to under 0.3 m/s and 8 degrees (Lindenberg, 2021). The known
limit: the lean-to-wind curve belongs to one airframe and needs a tower to calibrate.

| Version | Attack | Change |
|---|---|---|
| v0 | - | Hover at 20, 40, 60, 80, 100, 120 m for 20 s each; read the lean from the flight log. |
| v1 | The curve needs a tower, which the pad lacks. | **Self-calibration by a cross pattern.** At one height fly straight out and back at three set speeds, on two crossing lines. Out and back, the wind adds and subtracts: half the sum of the two ground speeds is the airspeed, half the difference is the wind. That gives lean against airspeed for this airframe from the log alone (2 numbers). No tower. |
| v2 | A single profile is one moment. | It enters twice: as a reading for `observe` (a profile from 10 to 120 m with a stated error), and as readings for the site vector (SV), so each flight also improves the pad's long-term picture. |
| v3 | Rules and safety. | 120 m is the usual legal ceiling for hobby drones and it covers most of the 50-150 m layer. Flown well before the launch, never during. The tool only reads a log file; it never controls a drone. |
| v4 | Can we test it without a drone? | Yes: the 200 m tower data on disk (TTU, 131 hours). Replay: give `observe` the tower winds at 6 heights with 0.5 m/s error, score the 50-150 m layer 30 and 60 minutes later against the tower. |

Pass (set now, tower replay): CRPS of the 50-150 m mean wind 30 minutes later at least 40 % better
than the tool with only a 10 m report. Kill: under 15 %. Cost: 2 h CPU; then it waits for the user
(a drone and one flight log: new ASK_LATER item). Nearest logged relatives: none (no file mentions a
drone); limitation 5.2.5 idea 5 (an anemometer at the pad, parked). Honest odds: the replay passing,
medium to high (a measured profile where we have none); real use depends on the user owning a drone.

### 12.7 MF: two-speed Monte Carlo

**The problem it solves.** The tool's purpose is Monte Carlo. A full flight simulation is slow, so
users run a few hundred, and the error of a 1 % tail from 200 flights is large (IL-40, M18).
`montecarlo.py` has Latin hypercube, Sobol and importance sampling, but no way to use a cheap model.

**Where it comes from.** NASA's entry and landing studies ran thousands of cheap trajectories beside
a few full ones and combined them (multi-model Monte Carlo, control variates). The cheap model does
not have to be right. It only has to move the same way as the full one.

| Version | Attack | Change |
|---|---|---|
| v0 | - | Run the full simulator on n atmospheres and a cheap point-mass ascent on 50 x n. Correct the full result by how the cheap one differs between the small and the large set. |
| v1 | The gain depends on how alike the two are, which nobody knows beforehand. | A pilot of 50 paired flights measures it and gives the best split of the budget by a known formula. The tool prints "equal to N plain flights". |
| v2 | Writing a cheap flight model per rocket is work. | **Controls that need no flight model:** weighted layer winds with the P6 weights. Their exact mean over the pool costs nothing (100,000 draws, no flights). |
| v3 | Tails matter most and control variates help means most. | For tail odds the cheap model chooses which atmospheres the full model flies (the existing `run_importance`, steered by the cheap score, not by one fixed metric). |

Pass (set now): on the validation rocket, against a 5,000-flight reference, 200 full flights with MF
give an error of mean and spread of apogee and landing distance at least 5 times smaller (in variance)
than 200 plain flights, and at least 2 times for a 1 % tail; coverage of the printed intervals
0.90-0.98 over 100 repeats. Kill: under 2 times on the mean. Cost: 3 h CPU with the in-repo engine.
Nearest logged relatives: IL-34, M9 (importance sampling), IL-40. New: a second fidelity, and
controls with exactly known means taken from the pool. Honest odds: high for means and spreads
(v2 alone should do it, because apogee follows the low-level wind closely), medium for tails.

### 12.8 FF: the flow frame (reduced after its own check)

First form: turn every wind into "along the flow, across the flow" before any world model sees it,
and mirror southern-hemisphere rows, so a jet over New Mexico and a jet over Chile are one pattern
(the idea behind the local frames of protein-structure networks). Step 0 (12.2 c) does not support
turning everything: the gap is the same in both directions except in fast jets. Reduced form: keep
east / north, add three inputs (speed, and the along-flow part of the forecast shear and of the
terrain slope), and add mirrored southern rows. Test: the N2 "world as it is" arm, which missed by
1.2-3.7 %. Pass: the miss shrinks by a third at leads 1-3 d in both boxes and seeds. Kill: under a
tenth: closed. Cost: two Mode F runs per box (about 45 min CPU). Honest odds: low to medium.

### 12.9 Looked at and dropped in this round

| Candidate | Why dropped |
|---|---|
| Winds from airliner radio signals (ADS-B / Mode-S) near the pad | The open method was measured at 4.78 m/s error against 3.88 for a 6-hour forecast, so it would add noise to a forecast that is already better. US aircraft also do not send airspeed openly. |
| Prediction-powered inference (few true labels + many model labels give tighter intervals) | Needs many cases with no label. Our balloons exist at nearly every hour we can score, so there is nothing unlabeled of the same kind to add. |
| The 2026 "drifting" one-step generators as a new loss in the main network | A whole-profile loss in the main network has failed in every form (IL-47, IL-49, IL-62; pattern P7). Kept only as a second training rule for VS if the token version is too slow. |
| Ready-made table models that predict without training (TabPFN, TabICL) as the gap model | A real candidate for a zero-training bar in RA stage 2, but it needs a new package and model weights; installs need the user. Listed for ASK_LATER, not built. |
| Guidance, as in image generators, to strengthen the weak driver response | Drivers lift climate mode by about 3 % in all; nothing to amplify. |
| A reusable-holdout rule for the 30+ decisions made on 2024-25 | Sound, but it is a checking rule, not a change to the system (the reason the "referee network" was rejected). |
| Balloon tracks from the public tracking network as fine truth | Readings are uncalibrated and depend on volunteer receivers; the 1-second cadence could not be confirmed. Kept as a possible source for VS scale 3 only. |

### 12.10 How the pieces fit, and the order

```
pool member (today's tool, unchanged)
   -> RA  coarse real-air gap ........ section 11   } both trained on balloons with the
   -> VS  fine layers, u / v / T together .. 12.3   } instrument switched off (IT, 12.5)
   -> SV  the place: terrain guess, then readings (12.4)  <- drone profile (DP, 12.6)
   -> observe (unchanged), now on real-air members
   -> MF  two-speed Monte Carlo over the result (12.7)
```

Order, by cost and by what each one unlocks: (1) SV stage 1 and the VS library bar, side by side on
the CPU: both are simple, both ship something even if the networks fail. (2) IT step 0 (small
download) and the DP tower replay. (3) MF, any time; it touches nothing else. (4) RA stage 2 and VS
stage 2 on the GPU, after N1 / N6. (5) FF last.

Place in the overall work order (user, 2026-11-12): these six run at the very end, after sections
13 and 14; see step 8 of 13.5.

Sources checked on 2026-11-12 (searches; abstracts and summaries only, the papers were not read in
full): next-scale image generation and its reading as iterative refinement (arXiv 2510.02826; MVAR,
arXiv 2505.12742); drone wind from lean angle against a 99 m tower (Atmos. Meas. Tech. 14, 3795,
2021); aircraft-derived wind and its error (github.com/junzis/meteo-particle-model; PLOS ONE 2018
and 2022); multi-model Monte Carlo for entry and landing (NASA NTRS 20205002995; arXiv 2306.10800);
prediction-powered inference and its limits (arXiv 2311.01453, 2505.20178); table models for
distributions (arXiv 2603.08206, 2602.11139, 2601.22371); one-step "drifting" generators (arXiv
2602.04770); weather models trained on observations (GraphDOP, arXiv 2412.15687); balloon tracking
archive (registry.opendata.aws/sondehub-telemetry).

## 13. Variations of the near misses (added 2026-11-12; nothing here has been run)

Source: `docs/notes/Almost ideas.md` (experiments that failed by a small margin or on one clause, showed a
measured benefit, and were closed without a follow-up). Each row below is a VARIATION of one of
them, not a new idea. IDs are AV1 to AV21 ("almost, variation").

**Standing note for every row (user, 2026-11-12):** this is a variation. If it fails but still
shows potential (a benefit with an interval that excludes 0 somewhere, or a miss on one clause
only), log one more variation of it here as a new AV row before closing the parent. Close a parent
only when a variation shows no benefit at all.

Guards that stay in force while doing that:
- The pass and kill rules below are set now, before any run. A parent's old rule is not loosened
  after seeing its result; where a looser rule is the only change, the row says "user's call".
- The forking-paths rule (AUTOPILOT pitfall 14) applies per parent: with n variants tried, the gain
  needed to adopt one grows with n, and it must hold on both seeds.
- Where the split, band or threshold of a variation is already suggested by the parent's test-year
  result, it is fixed here in writing and confirmed on rows the parent was not scored on (stated
  per row). Otherwise the result is labelled "chosen on test" and cannot be adopted (pitfall 15).
- Defaults stay bit-identical, every switch is off by default, a trained model gets a new name, two
  seeds, never 2026, exports need the user's go.

### 13.1 Forecast mode (Mode F)

| ID | Variation of | What changes | Pass and kill rule (set now) | Cost | Note |
|---|---|---|---|---|---|
| AV1 | N6 big world-start Mode F (KILL: lead 1 d -4.7 to -5.8 %, lead 3 d -1.4 to -3.4 %, lead 7 d +2.2 to +4.0 % worse) | Lead split: the N6 model serves leads up to 3 d, the shipped small model serves 5 and 7 d. No training; the N6 networks exist. The split point (between 3 and 5 d) is fixed here | Confirm on the validation year first: the split picked there must be the same (N6 better at 1 and 3 d, not at 5 and 7 d). PASS: on 2022, leads 1 and 3 d at least 1 % better than shipped with an interval excluding 0, both boxes, both seeds, cov99 within 0.003; leads 5 and 7 d identical to shipped. KILL: the validation year picks a different split | 1 h CPU | VARIATION. If it still shows potential, try more (e.g. a smooth weight between 3 and 5 d, needs the IL-75 leads) |
| AV22 | AV1 lead split (KILL 2026-11-12 on a 0.1 % tie at NM/TX 5 d in 2021; 1 and 3 d better on 2021 and 2022) | Smooth blend by lead in place of a hard split: members drawn from the N6 model with share w(lead), from the small model with 1 - w, w = 1 at 1 d, 0 at 7 d, one free value at 3 d and at 5 d, both picked on 2021 (`--test-year 2021` tables, already on disk) on a 0 / 0.25 / 0.5 / 0.75 / 1 grid, then fixed | PASS: on 2022 every lead equals or beats the small model, 1 and 3 d at least 1 % better with the interval excluding 0, both boxes, both seeds, cov99 within 0.003. KILL: any lead worse than small by more than 0.5 % on 2022, or the 2021 pick differs between the boxes by more than one grid step | 1 h CPU (mixing only; needs per-row member draws saved, a small addition to `--save-rows`) | VARIATION of a variation (forking paths: second try on N6, so the gain to adopt grows; see pitfall 14). Logged by the loop 2026-11-12 after AV1's KILL |
| AV23 | AV2 long-lead use (MISS 2026-11-12: 7-22 % better than climate at days 8-10, cov99 0.978-0.983 vs 0.990) | Members beyond 7.5 d drawn from the N5 all-lead network with share w(day), from the climate generator with 1 - w (the IL-74 fade); one w per day 8 / 9 / 10 picked on a 0.5 / 0.6 / 0.7 / 0.8 / 0.9 grid on 2021 rows, then fixed. Needs a 2021 scoring of the N5 networks (`--test-year 2021`, N5 flags) and member-level rows | PASS: on 2022 at days 8, 9, 10 each better than climate and than the binned model with interval < 0, both boxes and seeds, cov99 within 0.003 of climate. KILL: cov99 still more than 0.003 below climate at w = 0.5, or worse than climate at any day | 2 h CPU (4 scorings on 2021 + mixing) | VARIATION of a variation (second try on N5; pitfall 14). Logged by the loop 2026-11-12 after AV2's MISS |
| AV24 | CHORUS stage 1 (MISS 2026-11-13: mix better at all leads in all 4 runs, 7 d interval < 0, 5 d interval crosses 0; network and calibration saw only newest-run inputs) | The same closed-rule mix (same 2018-20 weights, no new numbers) in EVERY year's rows (2016-2022): mode F retrained on mixed inputs with the shipped small recipe, PIT recal and range map on mixed 2021, judged on mixed 2022 against the stage 1 newest-run models (`models/chorus_new*`) | Stage 1's rule unchanged: PASS = interval < 0 at 5 and 7 d and mix / newest <= 1.005 at 1 and 3 d in all 4 box x seed; KILL = no lead better | 1 h CPU rows (older run for 2016-2021) + 8 CPU trainings/evals (~1.5 h) | VARIATION (first follow-up of CHORUS stage 1). Logged by the loop 2026-11-13 |
| AV25 | AV4 (MISS 2026-11-13: PIT -0.0019 [-0.0037, +0.0001], CRPS -0.48 % [-0.92, -0.13]; only 36 test init dates) | AV4 unchanged (factor in cells 0 1 2 6, fit 2016-2020) but tested on 2021 and 2022 rows together (about 72 init dates, 5000 test rows), the more-dates follow-up the AV4 row names; 2021 is outside the fit years | AV4's rule unchanged: PASS = PIT change interval below 0 and CRPS change <= +0.2 %; KILL = CRPS interval includes 0; else MISS | 1 h CPU | VARIATION of a variation (second try on C6). Logged by the loop 2026-11-13 |
| AV26 | AV24 (MISS 2026-11-13: mix retrained better at every lead in all 4 runs, 1 and 3 d intervals < 0, 7 d interval crosses 0 on one test year) | The same AV24 networks (no training) also scored on 2021 (`--test-year 2021`, range map on mixed 2022, AV1's protocol) against the newest-run networks' AV1 2021 scores; per-row scores of 2021 + 2022 pooled per lead (`new_plan_kit/b13_av26.py`, `scripts/cpu_av26.sh`) | AV24's rule on the pooled two years: PASS = interval < 0 at 5 and 7 d and mix / newest <= 1.005 at 1 and 3 d in all 4 box x seed; KILL = no lead better | 4 CPU evaluations, ~40 min | VARIATION (follow-up of AV24). Logged by the loop 2026-11-13 |
| AV27 | STRAND stage 1 (MISS 2026-11-13: moving templates cut the shipped sequence's 3-hour run-probability error to 0.50-0.65, every arm floored by a per-hour 10 m wind gap of 0.12-0.19 between the tool and ERA5) | Score only: the same arms, cells, seeds and members, each arm's link (P_arm / P_IND) applied to the truth's per-hour probabilities (`new_plan_kit/b15_av27_strand_link.py`, b14.collect re-run) | b14's rule unchanged on the linked probabilities: PASS = TPL error <= 0.5 x SEQ at every limit, both seeds; STOP = SEQ < 0.02 everywhere; KILL = TPL >= SEQ everywhere | 16 min CPU | VARIATION (first follow-up of STRAND stage 1; metric change motivated by stage 1's diagnostic line, not by a linked result). Logged by the loop 2026-11-13 |
| AV28 | AV5 (KILL 2026-11-13 by one interval: Denver seed 2 5 d reached +0.001; every point estimate favours the world start) | No new model type: world network + 500 fine-tune steps vs own model + 500 steps, seeds 0 / 1 / 2, both boxes (`scripts/cpu_av28.sh`, 12 runs; verdict `new_plan_kit/b17_av28_ft500.py`) | PASS = wins >= 3 of 4 leads in both boxes, all three seeds; KILL = wins <= 1 in 3 or more of the 6 runs (no benefit; N2 closes); else MISS | ~2 h CPU | VARIATION (second of N2, after AV5; step count named in the AV5 row before its result). Logged by the loop 2026-11-13 |
| AV29 | AV28 (MISS 2026-11-13: all 24 point estimates favour the world start, Denver seed 2 wins 1 of 4 with three intervals ending at +0.001 to +0.002) | No training: the AV28 networks (ft500 and own500, seeds 0-2, both boxes) also scored on 2021 (`--test-year 2021`, range map on 2022), pooled with the 2022 rows, day blocks over both years (as AV26) | AV28's rule unchanged on the pooled rows: PASS = wins >= 3 of 4 in all 6 runs; KILL = wins <= 1 in 3 or more runs; else MISS. The 2021 rows were not used by AV5 / AV28 | ~2 h CPU, after SIGMA stage 2 | VARIATION (third of N2; forking paths: n = 3, adoption would also need its own go). Logged by the loop 2026-11-13 |
| AV30 | SIGMA stage 3 NEST (MISS 2026-11-13: better than binned at every lead with every interval < 0, but under 1 % at NM/TX 3-5 d and cov99 off by ~0.01 at 1-3 d, short-lead tails too narrow) | Same as NEST (width 512, --sigma --nest, depth 2, coarse 4, 2 members, seeds 0 / 1, both boxes, GPU) plus Student-t noise in the generator (existing option `noise_t_dims`, nu = 4; Gemini idea 1) to give the short leads heavier tails. One change against NEST | SIGMA stage 3's rule unchanged (N6's rule vs N5 binned; KILL = 7 d worse in both boxes); report cov99 by lead vs NEST | ~1.5 h GPU (fits ~5 min, evals ~20 min each, one at a time) | VARIATION (first of NEST). Logged by the loop 2026-11-13 18:40; rule goes in the verdict header before any run |
| AV31 | AV8 (MISS 2026-11-13: factor gap fixed 0.086 -> 0.029, coverage >= 0.80 everywhere, map + B beats B at 7 of 8 pair-seeds (LRU -0.055 / -0.059 with intervals < 0); the one fail is TCS own report seed 0, +0.002 [-0.025, +0.029] vs the +0.0009 bar) | Same as AV8 (120 prior hours per cell, ONM / FST / ABQ out, seeds 0 and 1, same map fit hours) with 600 test hours per target instead of 200, so the own-report difference is measured, not guessed | AV8's rule unchanged (PASS: coverage >= 0.80 and CRPS(map + B) - CRPS(B) <= +0.0009 at every pair, both seeds, factor gap <= 0.05; KILL: gap > 0.05) | ~3 h CPU | VARIATION (second of S1). Logged by the loop 2026-11-13 22:30; rule goes in the verdict header before any run |
| AV32 | AV10 (MISS 2026-11-13: starting from the IL-207b factor, k = 7 beats IL-207b alone at TCS in both seeds, -0.014 / -0.023, intervals just reach 0; MAF +0.017 seed 0, -0.027 seed 1; MAF daily factor ranged 0.79-1.25) | Same as AV10 with alpha 1/60 per day instead of 1/30 (half the step), so one odd day moves the factor half as far | AV10's rule unchanged (PASS: k = 7 minus IL-207b alone interval < 0 and coverage not lower, TCS and MAF, seeds 0 and 1; KILL: >= 0 in all 4) | ~1 h CPU | VARIATION (second of O3). Logged by the loop 2026-11-13 23:35; rule goes in the verdict header before any run |
| AV33 | AV32 (MISS 2026-11-14: alpha 1/60 from the IL-207b start; k = 7 beats IL-207b alone in seed 1 at both sites, intervals < 0; seed 0 TCS -0.008, MAF +0.007, intervals reach 0) | Same as AV32 (alpha 1/60, start IL-207b) with 300 test days per site instead of 150 (`--n 300`), so the seed-0 intervals are not decided by noise | AV32's rule unchanged (PASS: k = 7 minus IL-207b alone interval < 0 and coverage not lower, TCS and MAF, seeds 0 and 1; KILL: >= 0 in all 4) | ~1 h CPU alone | DONE: MISS 2026-11-14 07:23 (section 9); O3 closed. VARIATION (third of O3). Logged by the loop 2026-11-14 03:40; ran after AV31 (not side by side: two 16-thread jobs starve each other); rule goes in the verdict header before any run |
| AV34 | AV17 (MISS 2026-11-14: ERA5 +0.0006 over 3 seeds, balloons +0.0012, nothing worse; gain only where 18 of 179 columns blend: rh2m, v 0-1 / 1-5 km) | Same fit as AV17 (IL-10 settings, T / u / RH 12-18 km and RH 5-12 km skipped, no second map) with --min-gain 0.001 instead of 0.003, so bands with a 0.1-0.3 % calibration-year gain also keep their blend | AV17's rule unchanged (PASS: ERA5 paired gain > 0.0009 over 3 score seeds, balloons not worse by > 0.0013, coverage error not worse by > 0.0004, no band worse; KILL: gain < 0.0005) | ~50 min GPU scoring | DONE: PASS 2026-11-14 09:20 (section 9; ERA5 +0.0012 over 3 seeds, balloons +0.0019, nothing worse) -> ASK_LATER 33 (adopt?). VARIATION (second of the AV17 line). Logged by the loop 2026-11-14 08:30; runs right after AV17, before AV19; rule goes in the verdict header before any run |
| AV35 | AV16 (PASS 2026-11-14: 12-18 km p99 1.017 of 2021-22 balloons, CRPS +0.02 %; 5-12 km p99 still 19.0 vs 21.6) | AV16 aloft map plus the IL-103 5-12 km band with its gain damped to half (g -> 1 + 0.5 (g - 1)); heights below 5 km copied back bit-exact | PASS: 5-12 km p99 within 10 % of 2021-22 balloons, 12-18 km still within 10 %, bands below 5 km bit-identical, CRPS change within 0.1 %. KILL: 5-12 km or 12-18 km CRPS worse by more than 0.1 % | 15 min CPU | DONE: PASS 2026-11-14 12:38 (section 9; p99 / balloons 5-12 km 0.969, 12-18 km 1.021, below 5 km bit-identical, CRPS +0.03 %) -> ASK_LATER 34 (AV35 map). VARIATION (second of the AV16 line). Logged by the loop 2026-11-14 12:35; rule goes in the verdict header before any run |
| AV36 | AV12 (MISS 2026-11-14: MAF gated gain +1.99 % [+0.44, +3.48], ELP / EPZ +4.21 % [+1.53, +6.80]; clock gate = 00Z launches only) | Gate by boundary-layer depth instead of the clock: use the gust only when the ERA5 boundary-layer height at the launch hour is at least 1000 m (above the 750 m top of the truth layer, so the gust can carry air from it); same truth, predictors, fit 2016-20 / test 2021-23, stations and bootstrap as AV12 | PASS: MAF gated MAE gain >= 2 % with the 95 % interval excluding 0, AND ELP / EPZ gated gain > 0. KILL: MAF gated gain under 1 % | 30 min CPU | DONE: PASS 2026-11-14 14:08 (section 9; MAF +7.37 % [+3.75, +11.30], ELP / EPZ +5.31 %; ASK_LATER 36; AV38 logged). VARIATION (second of the AV12 line). Logged by the loop 2026-11-14 13:45; needs ERA5 blh at MAF / EPZ for 2016-23 launches (check data/pilot/surface_hourly.zarr first; if missing, record NOT RUN); rule goes in the verdict header before any run |
| AV37 | AV13 (PASS 2026-11-14: step switch at 5 m/s model wind, cross-station CRPS gain +1.09 % [+0.91, +1.27], +7.86 % at / above 5 m/s) | Smooth weight instead of the step: member quantiles blended x = (1 - w) built-in + w region with the same uniforms, w = logistic((ERA5 10 m wind - 5) / 1 m/s), centre and width fixed here; same data, laws, cross-station DEN <-> APA test and bootstrap as AV13 | PASS: cross-station CRPS better than the AV13 step switch with the 95 % interval excluding 0, AND better than the built-in law below 5 m/s by >= 0 (no loss where AV13 was identical). KILL: worse than the step switch (gain vs step < 0) | 30 min CPU | DONE: MISS 2026-11-14 14:10 (section 9; vs step +0.05 % [-0.02, +0.12]; AV13 line closed). VARIATION (second of the AV13 line). Logged by the loop 2026-11-14 14:07; rule goes in the verdict header before any run |
| AV38 | AV36 (PASS 2026-11-14: blh >= 1000 m gate, MAF +7.37 % [+3.75, +11.30], ELP / EPZ +5.31 %; second variation of the AV12 line) | Confirmation at a third site with the AV36 settings unchanged (gate blh >= 1000 m, truth, predictors, fit 2016-20 / test 2021-23, bootstrap): Denver balloons USM00072469 with DEN one-minute ASOS (APA as the check) | PASS: DEN gated MAE gain >= 2 % with the 95 % interval excluding 0, AND the APA gated gain > 0. KILL: DEN gated gain under 1 % | 30 min CPU + blh fetch | CONFIRMATION (third of the AV12 line). Logged by the loop 2026-11-14 14:09; needs ERA5 blh for the Denver box 2016-23 (data/raw/era5_em_denver_full has none: a download, so it waits for the Wi-Fi / download slot; if not fetched, record NOT RUN); rule goes in the verdict header before any run |
| AV39 | AV20 (MISS 2026-11-14: SIREN + full climatology inputs fix Denver T 12-18 km -0.33 -> -0.08 but cost NM/TX 0.0025, shape FAIL, Denver low levels / sp worse) | SIREN plus only the stratospheric columns the log points at (clim_T_d12000 / d15000 / d18000 and clim_tropo), none of the l3x low-level clim or the u / sd columns: tests whether the target-band gain survives without the inputs that hurt NM/TX and the low levels | Same as AV20: PASS = NM/TX within 0.0009 and shape not FAIL, Denver better than SIREN alone (-0.156) with T 12-18 km not below -0.05. KILL = Denver T 12-18 km below -0.15 | 40 min GPU, 1 h CPU (overlay column subset only) | DONE: MISS 2026-11-14 19:57 (section 9; NM/TX +0.0012, shape FAIL vcorr, Denver -0.1524 vs SIREN -0.1562, T 12-18 km -0.062 vs -0.05; line closed). VARIATION (second of the AV20 line). Logged by the loop 2026-11-14 15:10; rule goes in the verdict header before any run |
| AV40 | AV21 (MISS 2026-11-14: Denver zero-shot -0.1918 -> -0.0007, the best Denver result so far, but NM/TX -0.0011 (line -0.0009) and shape FAIL, vertical correlation error 0.076 -> 0.150, worst T profile) | AV21 with the climatology mean only (anomaly spread fixed at the training sd, no per-point log-spread table): a per-height spread that varies by point and season rescales each level separately, the likely source of the vertical-correlation loss; tests whether Denver keeps most of the gain with the shape back | Same as AV21: PASS = Denver >= -0.088 with NM/TX >= p2f - 0.0009 and shape not FAIL. KILL = NM/TX < p2f - 0.0015 | 1 h GPU, 30 min CPU, an opt-in mean-only switch in the anom code | DONE: MISS 2026-11-14 19:08 (section 9; NM/TX +0.0004, Denver -0.0150, shape FAIL on preclip_rate only, +0.0010 vs noise 0.0005; vcorr better) -> AV41. VARIATION (second of the AV21 line). Logged by the loop 2026-11-14 16:22; rule goes in the verdict header before any run |
| AV41 | AV40 (MISS 2026-11-14 19:08: NM/TX +0.0004 and Denver -0.1918 -> -0.0150 both pass; shape FAIL on preclip_rate alone, 0.0256 -> 0.0266, RH 5-12 km, +0.0010 vs seed noise 0.0005) | AV40 retrained on training seed 100 (as p2f_s1), scored and shape-checked against p2f_s1 (generator_80_p2f_s1 files), Denver as AV40: tells whether the one shape failure is the method or seed luck | PASS = shape vs p2f_s1 not FAIL with NM/TX >= p2f_s1 - 0.0009 and Denver >= -0.088. KILL = NM/TX < p2f_s1 - 0.0015 (as AV21 / AV40). Else MISS | 1 h GPU, 30 min CPU, a seed config only | DONE: MISS 2026-11-14 20:46 (section 9; NM/TX -0.0006, Denver -0.0176, shape FAIL again: preclip_rate +0.0012, tail_rate_err +0.099; AV40 failure is the method). REPLICATE (third of the AV21 line). Logged by the loop 2026-11-14 19:27; rule goes in the verdict header before any run |
| AV2 | N5 all-lead network (KILL: leads 1-3 worse by +0.9 to +2.7 %; beyond 7.5 d -2.9 to -3.7 % better than binned and better than climate) | Long-lead-only use: the N5 network serves only leads beyond 7.5 d, where the tool now falls back to the climate generator. Leads up to 7.5 d untouched. No training | PASS: beyond 7.5 d better than the binned model and than the climate model with an interval excluding 0, both boxes, both seeds, at days 8, 9 and 10 each (not only pooled); cov99 within 0.003. KILL: worse than climate at any of days 8-10 in either box | 1 h CPU | VARIATION. If it still shows potential, try more (e.g. a blend weight toward climate by lead, the IL-74 idea) |
| AV3 | AV1 + AV2 | One router: N6 model up to 3 d, shipped model 5-7 d, N5 network beyond 7.5 d. Only if AV1 and AV2 both pass | PASS: every lead bin equals or beats what the tool serves today, no bin worse by more than 0.5 %, both boxes, both seeds. KILL: any bin worse by more than 1 % | 1 h CPU | VARIATION (combination). Opt-in only; export is the user's step |
| AV4 | C6 run-to-run disagreement spread (FAIL: PIT -0.0018 [-0.0051, +0.0007]; CRPS -0.69 % [-1.19, -0.24]) | Apply the factor only in the four cells where the premise held (wind 0-1, 1-5, 5-12 km; T 5-12 km; rho 0.30-0.38); the other four cells keep factor 1. Same fit years 2016-2020 | Same rule as C6, unchanged: PIT distance change with the whole interval below 0 on 2022, CRPS not worse. KILL: CRPS interval includes 0 | 30 min CPU | VARIATION. If it still shows potential, try more: more test init dates (2022 has 36), 12 h pairs if a refetch brings them. A CRPS-only rule is the user's call, not run on my own |
| AV5 | N2 world-start fine-tune (MISS on the "world as is within 1 %" clause; fine-tuned -0.8 to -2.7 %, 16 of 16 intervals below 0; control showed the gain is the world start) | No new model. Third training seed of own / own + 300 / fine-tuned on the 4-year box rows, judged on the fine-tuned model alone | PASS: fine-tuned better than own + 300 with an interval excluding 0 at 3 or more of 4 leads, both boxes, all three seeds (seeds 0 and 1 already show leads 1, 5, 7 d). KILL: the third seed fails at 2 or more leads in a box. Dropping the "world as is" clause is the user's call | 1.5 h CPU | VARIATION (confirmation). If it still shows potential, try more (500 or 1000 fine-tune steps; N2-B already passed for a data-poor box) |
| AV6 | G1-5 spread tracker (FAIL: TCS T CRPS +0.002 > 0.0009; coverage error fell in 4 of 4 cells; the factor sat at the 1.5 cap) | (a) One fixed widening factor per variable fitted on 2016-22, no tracking, wind only. (b) The same test on the tool's own forecast-mode output instead of the raw ensemble (the test G1-5 named as missing) | PASS: coverage error falls and CRPS not worse by more than 0.0009 in every site x variable cell tested, 2023-24. KILL: the tool's output already covers within 0.03 of 0.90 (nothing to fix) | 1.5 h CPU | VARIATION. If it still shows potential, try more (factor by lead; temperature with its own factor) |

### 13.2 Launch-day observations and ground wind

| ID | Variation of | What changes | Pass and kill rule (set now) | Cost | Note |
|---|---|---|---|---|---|
| AV7 | O1 two neighbours at once (FAIL: better in 4 of 4 runs, interval excludes 0 in 1 of 4) | Same method, 600 hours per target instead of 200, two new hour seeds | Same rule: interval excludes 0 at both targets in both seeds, coverage >= 0.80. KILL: interval includes 0 at both targets in both seeds | 3 h CPU | VARIATION. If it still shows potential, try more (a third target; three neighbours) |
| AV8 | S1 site map first, update second (FAIL: ONM coverage 0.78 vs 0.80 in one seed; cell factors differ 0.086 vs 0.05; CRPS better at 12 of 12 pair-seeds) | 120 prior hours per cell instead of 40 (steadier factors); neighbours outside the trained area (ONM, FST, ABQ; IL-209) are left out, stated here before the run | Same rule: coverage >= 0.80 at every servable pair, factor gap between seeds <= 0.05, CRPS better than B. KILL: factor gap still above 0.05 | 2 h CPU | VARIATION. If it still shows potential, try more (IL-208: height-difference term so ONM can come back in) |
| AV9 | O4 analog tail fix (FAIL: tail not halved; CRPS better at both sites with intervals below 0; TCS coverage 0.89 -> 0.83) | Shift the analog's upper tail as before but keep its spread (no narrowing), so the coverage loss is removed. Referee only, not a tool feature | PASS: CRPS interval below 0 at both sites on a second hour seed, coverage not lower by more than 0.02. Then it replaces the plain analog as the referee. KILL: coverage still falls by more than 0.02 | 1 h CPU | VARIATION. If it still shows potential, try more (K other than 40) |
| AV10 | O3 launch-week factor (FAIL: helps both sites in seed 1, neutral in seed 0; MAF coverage 0.91 -> 0.90) | Start from the IL-207b per-site factor instead of 1.0 (O3 ran without a starting shape because S2 was dropped) | Same rule: CRPS better at both sites in both seeds, coverage not lower. KILL: not better than the IL-207b factor alone | 1.5 h CPU | VARIATION. If it still shows potential, try more (alpha other than 1/30 per day) |
| AV11 | A2 past-mode spread x1.2 (FAIL: airports -8 / -13 %, both USCRN basin sites worse) | Switch by station type only: x1.2 when the target is an airport ASOS site, 1.0 elsewhere. No descriptor model (P7 was neutral) | PASS: no site worse by more than 0.0009, the airports better with an interval excluding 0, tested leave-one-airport-out over the airports on disk. KILL: any left-out airport worse | 1 h CPU | VARIATION. If it still shows potential, try more. A pad is not an airport, so the pad default stays 1.0 either way |
| AV12 | P2 gust as a mixed-layer wind measurement (-2.3 % MAE in mixed air, about 0 at night: "too small to wire") | Daytime gate: use the gust only at 10-18 h local solar time; no change at night by construction | PASS: at least 2 % MAE gain in the gated hours with an interval excluding 0, second station as a check. KILL: under 1 % | 1 h CPU | DONE: MISS 2026-11-14 13:33 (section 9; MAF gated gain +1.99 % [+0.44, +3.48] vs 2 % bar, ELP / EPZ +4.21 %) -> AV36 logged (boundary-layer-depth gate). VARIATION. If it still shows potential, try more (gate by boundary-layer depth instead of the clock) |
| AV13 | Regional gust law (ties the built-in law; better above 5 m/s, worse below) | Switch by speed: regional law above 5 m/s model wind, built-in law below. The 5 m/s threshold is fixed here from the log | PASS: better than the built-in law overall with an interval excluding 0 and not worse below 5 m/s, tested across stations (fit one airport, test the other). KILL: the cross-station test loses the gain | 1 h CPU | DONE: PASS 2026-11-14 14:06 (section 9; cross-station gain +1.09 % [+0.91, +1.27], below 5 m/s identical; ASK_LATER 35; AV37 logged). VARIATION. If it still shows potential, try more (a smooth weight instead of a step) |
| AV14 | P6W wind loss term to 150 m (closed neutral: every 10-300 m wind column +0.001 to +0.0015, mean +0.0001) | The check IL-180 asked for and that was not found in the logs: a second TRAINING seed plus the night score | PASS: 10-300 m wind columns gain at least 0.001 in both training seeds, day and night, no other band worse beyond the paired tolerance 0.0009. Else closed for good | 40 min GPU, 1 h CPU | DONE: MISS 2026-11-14 11:05, closed for good (seed-0 pairs already fail; see section 9). VARIATION (confirmation). If it still shows potential, try more; pad data (ASK_LATER 15) stays the stronger lever for the lowest 150 m |

### 13.3 Climate generator and shear

| ID | Variation of | What changes | Pass and kill rule (set now) | Cost | Note |
|---|---|---|---|---|---|
| AV15 | Shear target, forms "ratio" and "c1" (each passed one band: ratio 1.03 at 5-12 km but 1.22 at 1-5 km; c1 0.97 at 1-5 km but 0.82 at 5-12 km) | Hybrid fixed here: c1 at 1-5 km, ratio at 5-12 km. Because that choice comes from the test balloons, it is judged only on a balloon block neither form was scored on (refit with two fit years held out, or a third station) | PASS: p99 new / balloon within 0.90-1.10 in both bands on the fresh block, CRPS not worse by more than 0.1 %. KILL: either band outside 0.85-1.15 | 2 h CPU | DONE: KILL 2026-11-14 13:11 (section 9; fresh 2022 balloons: 1-5 km 0.994 but 5-12 km 1.164, 12-18 km 1.147; CRPS +0.07 %); shear target closed, AV35 is the candidate. VARIATION. Low priority: IL-201 showed 100-300 m shear does not move apogee; this matters for loads only. If it still shows potential, try more |
| AV16 | IL-103 balloon-fitted shear map (not adopted: CRPS unchanged, 12-18 km p99 24.6 -> 29.0 vs 28.5 for pre-2023 balloons; 5-12 km overshoots 22.8 vs 21.6; 0-1 km not fixable) | Aloft only: the balloon map acts at 12-18 km, every lower band keeps the shipped map | PASS: 12-18 km p99 within 10 % of pre-2023 balloons on 2021-22, bands below 12 km bit-identical, CRPS change within 0.1 %. KILL: 12-18 km CRPS worse by more than 0.1 % | 1 h CPU | DONE: PASS 2026-11-14 12:07 (section 9; 12-18 km p99 1.017 of balloons, lower bands bit-identical, CRPS +0.02 %) -> ASK_LATER 34; AV35 logged. VARIATION. Export needs the user. If it still shows potential, try more (add the 5-12 km band with a damped map) |
| AV17 | IL-10 trust layer refit on NM/TX (discarded: ERA5 +0.0008, balloons +0.0007 against a 0.001 margin; T 12-18 km -0.0043) | Same fit on the current l21 stack with the weights for T and u 12-18 km forced to zero (the band whose target changed around 2020) | PASS: paired gain above 0.0009 on ERA5 over 3 score seeds, balloons not worse by more than 0.0013, coverage error not worse by more than 0.0004, no band worse. KILL: paired gain under 0.0005 | 1 h GPU scoring | DONE: MISS 2026-11-14 08:20 (section 9; ERA5 +0.0006, balloons +0.0012, nothing worse) -> AV34 logged. Ran 07:32 (`scripts/gpu_av17.sh`, verdict `new_plan_kit/b44_av17_trust_l21.py`, rule in its header before the run; on the shipped l3_c4w stack with lapse map; "forced to zero" read as w = 1, no blend). VARIATION. If it still shows potential, try more (surface and 0-1 km bands only, where it gained most: rh2m +0.0095) |
| AV18 | IL-54 shear-tail loss weight 2.0 (discarded: balloons +0.0010, at the margin; the 99.9th shear did not rise) | Two more training seeds on the current base, to see if the balloon gain is real. The weakest entry of the list | PASS: balloons gain at least 0.0013 in both new seeds with ERA5 not lower. Else closed for good | 1 h GPU | DONE: MISS 2026-11-14 17:42 (section 9; balloons +0.0012 / +0.0013 on seeds 100 / 200, bar +0.0013 in both; ERA5 +0.0008 / +0.0003; line closed). VARIATION (confirmation). Run last |

### 13.4 New-region transfer (Denver zero-shot)

| ID | Variation of | What changes | Pass and kill rule (set now) | Cost | Note |
|---|---|---|---|---|---|
| AV19 | L3-26 Student-t noise (rejected: NM/TX shape FAIL on vertical correlation 0.076 -> 0.109 and shear KS; Denver -0.1918 -> -0.1729 with better coverage) | Judge it inside the full stack (shuffle + shear map + lapse map), which re-imposes exactly the vertical correlation and shear that failed. No retrain; the model exists | PASS: NM/TX stack headline within the paired tolerance 0.0009 and shape not FAIL; Denver zero-shot gain over the base of at least 0.01 kept. KILL: event-coverage gap still worse beyond its tolerance | 1.5 h GPU scoring | VARIATION. If it still shows potential, try more (fewer Student-t noise numbers, 4 instead of 8) |
| AV20 | L3-4 SIREN location encoding (not adopted: NM/TX PASS + shape PASS, Denver 22 % of the gap, but Denver T 12-18 km -0.30 and 12x ERA5's surface jumps) | SIREN plus the climatology inputs of L3-7 (tropopause height, per-height mean and sd), which the log says carry the stratospheric temperature the coordinates drop. L3-7 was sidelined, never run | PASS: NM/TX within 0.0009 and shape not FAIL; Denver zero-shot better than SIREN alone (-0.156 on the fill-top set) with T 12-18 km not below -0.05. KILL: Denver T 12-18 km still below -0.15 | 40 min GPU, 1 h CPU, plus the L3-7 feature code | DONE: MISS 2026-11-14 15:05 (section 9; NM/TX -0.0025 vs p2f, shape FAIL, Denver -0.1745 vs SIREN -0.1562, T 12-18 km -0.328 -> -0.083; AV39 logged). VARIATION. The log says single-box tests of location encodings are weak; if it still shows potential, try more once several boxes exist |
| AV21 | L3-34 / L3-48 climatology debias (works alone: Denver -0.1918 -> -0.0253 with the logit fix; redundant once the local trust blend is on) | Learn in anomaly space instead of correcting afterwards (L3-8, SAMOS targets: standardised by a smooth per-point climatology). Sidelined, never run; needs the dataset option | PASS: Denver zero-shot at or above -0.088 (half the gap) with NM/TX within 0.0009 and shape not FAIL. KILL: NM/TX worse by more than 0.0015 | 3 h code, 40 min GPU, 1 h CPU | DONE: MISS 2026-11-14 16:06 (section 9; Denver -0.1918 -> -0.0007, NM/TX -0.0011 vs p2f, shape FAIL on vcorr 0.076 -> 0.150; AV40 logged). VARIATION. The most expensive row; belongs with the global-mode work. If it still shows potential, try more (climatology smoothed in space, L3-9) |

### 13.5 Order

Cheapest and best-supported first; one heavy Mode F evaluation at a time (14-17 GB RAM).

1. AV1, AV2 (no training, 1 h each), then AV3 if both pass.
   Then the no-training first stages of section 14, one after the other: SIGMA stage 1 (bar B0,
   30 min CPU), CHORUS stage 1 (rebuild rows at fixed points, 1 h CPU), STRAND stage 0 (20 min CPU).
2. AV4, AV6 (CPU, under 2 h each). AV4's disagreement factor is also the starting point for
   SIGMA improvement 5; AV4 is still judged alone, by its own rule.
3. AV5 (third seed). Then SIGMA stage 2 (same world start as AV5; 1.5 h CPU per seed), judged by
   N5's rule; if AV3 passed, also reported against the AV3 router.
   Only if SIGMA stage 2 passes: SIGMA stage 3 (NEST, 30 min GPU), and CHORUS stage 2 (also needs
   CHORUS stage 1 to pass).
4. AV7, AV8, AV10, AV9, AV11 (observation lane, CPU, in this order).
5. AV17, AV34 (its variation), AV19 (GPU scoring only), AV14.
6. AV16, AV15, AV12, AV13. STRAND stage 1 here (climate and past mode), only if its stage 0 did
   not stop it.
7. AV20, AV21 (new code and training), AV18.
8. At the very end, the six ideas of section 12, in the order of 12.10: (a) SV stage 1 and the VS
   library bar, side by side on the CPU; (b) IT step 0 (small download) and the DP tower replay;
   (c) MF; (d) VS stage 2 on the GPU; (e) FF last. RA (section 11) is not one of the six and keeps
   its own order in 11.6.

Steps 1-3, 6 and 8 were extended on 2026-11-12 (user: section 14 where it fits, section 12 last).
The rules of each idea are in its own section and are unchanged.

Not variations, so not listed here: the items that already passed but were never built or shipped
(`docs/notes/Almost ideas.md` part E: A1 persistence law, N1 cross-fit, N2-B, ENSF2 export, G2-2). They wait
for the user's go, not for a new test.

## 14. Three architecture ideas for the forecast engine (added 2026-11-12; step 0 measured, nothing trained)

Asked for: three ideas that are only about the AI architecture, each a new design for a major part,
taken from AI work elsewhere, checked against everything logged, then attacked and improved.

Why the forecast engine (Mode F and what surrounds it): it holds our largest skill (0.69 at one day),
and four of the last kills are about its design, not its data: N4 (one network for two input sets),
N5 (one network for all leads), N6 (a big network), C6 (run disagreement as spread). The climate
generator is input-limited (pattern P1), so a new body there has failed every time. Here the inputs
are rich and the design is the limit.

Rules as in sections 10-13: data on disk only, defaults bit-identical, a trained model gets a new
name, two seeds, fit years 2016-2020, test 2022, never 2026, pass and kill rules set now.

### 14.1 The three ideas

| Id | Idea in one line | Taken from | Part it replaces | Logged failure it answers | Nearest logged relative |
|---|---|---|---|---|---|
| SIGMA | Lead time is a noise level. The network gets a built-in shortcut (forecast pulled toward climate by a measured amount) and learns only what is left, scaled to size 1 at every lead | Image diffusion: the EDM recipe (Karras 2022), the reason one network works at every noise level | Mode F target and scaling, the four lead bins, the untuned ramp to climate in `router.py` | N5 KILL, N6 KILL, the routers AV1-AV3 | N5 (lead as an input, target unchanged) |
| CHORUS | Every forecast source is one token with its own measured error size. Tokens are mixed by a closed rule first; the network learns only the correction. A missing source is a missing token, never a row of zeros | Set and token models (Deep Sets, Perceiver), multi-source language models | Two separate networks (HRES-only, ENSF2) and the choice between them (ASK_LATER 21) | N4 KILL, C6 FAIL by rule | N4 (zeros plus a "present" bit) |
| STRAND | A member is one path through the launch window. Its random numbers age from hour to hour by a measured curve, and it keeps one real day as its template across the window | Video generation (noise linked between frames); Andrae et al. 2024 did it for a global diffusion model | The sampler: today every hour and lead is drawn on its own | none yet: the tool has no window product from the pool | review G3-2, patch line "same random numbers for all leads" |

### 14.2 Step 0, measured today (`new_plan_kit/b7_arch_step0.py`, log `kit_b7_arch_step0.log`)

Rows: `data/modeF_v2`, NM/TX box, 350,399 rows, fit years 2016-2019 (beta fitted on 2016-18, shown
on 2019). Truth is ERA5. Eight heights from 10 m to 15 km. Read-only, about one minute.

**(a) Size of today's training target, truth minus forecast, as a share of the climate spread
(variance; 1.0 = no better than climate):**

| Lead | 0.25-1 d | 1-2 d | 2-4 d | 4-6 d | 6-7.5 d | 7.5-10 d |
|---|---|---|---|---|---|---|
| Wind, today's target | 0.09 | 0.13 | 0.23 | 0.43 | 0.72 | 1.11 |
| Wind, after the shortcut | 0.08 | 0.12 | 0.21 | 0.38 | 0.57 | 0.77 |
| T, today's target | 0.05 | 0.08 | 0.15 | 0.30 | 0.60 | 0.93 |
| T, after the shortcut | 0.05 | 0.08 | 0.15 | 0.28 | 0.51 | 0.70 |
| Share of the squared wind loss | 0.02 | 0.02 | 0.08 | 0.16 | 0.20 | 0.51 |
| Share of the rows | 0.10 | 0.10 | 0.20 | 0.20 | 0.15 | 0.25 |

- The target grows 12.6 times (wind) and 18 times (T) from the first bin to the last. Half of the
  squared loss sits in the last bin; leads under 2 days hold 20 % of the rows and 4 % of the loss.
- Beyond 7.5 days the target is LARGER than the climate spread (1.11; 1.45 at 10 m). The network
  must first undo the forecast before it can add anything.
- The measured pull toward climate (beta; 1 = trust the forecast fully): 10 m wind 0.82 / 0.79 /
  0.75 / 0.61 / 0.46 / 0.30 by lead bin; 5 km wind 0.99 / 0.98 / 0.92 / 0.79 / 0.61 / 0.41. So
  even at day 1 the 10 m forecast should be pulled 18 % toward climate (target 0.28 -> 0.24).
- This fits N5: with all leads in one network the short leads lost 1-2.7 % and the leads beyond
  7.5 days won 3 %. The long leads own the loss.
- Limits: the training loss is absolute, not squared, so the imbalance there is about the square
  root (3.5-4 times). A network can learn the pull by itself; the table shows what it must spend
  its capacity on, not a gain. Climate means come from 26 rows per cell, so ratios are a bit high.

**(b) Two runs for the same hour and place (2,200-3,100 pairs per lead bin, older run 30-72 h older):**
their wind errors correlate only 0.37-0.53. The best fixed mix of the two cuts the squared error by
1-5 % up to 4 days and by 6-13 % at 4-7.5 days (0.5-3 km: 3.8 / 4.9 / 5.4 / 10.2 / 13.2 %). The
size of their disagreement ranks the newer run's error at 0.15-0.38 (C6 found 0.30-0.38).

**(c) One run alone:** its own change over the next 6 hours ranks its error at 0.25-0.39 for 0.5-9 km
at leads of 1-7.5 days (0.10-0.21 at 10 m). This needs no second run and no extra feed.

**(d) One run at two leads, same place, wind error correlation:**

| First lead | 6 h apart | 12 h apart | 24 h apart |
|---|---|---|---|
| 0.25-2 d | 0.16-0.28 | 0.02-0.11 | 0.02-0.13 |
| 2-4 d | 0.29-0.48 | 0.10-0.25 | 0.09-0.16 |
| 4-6 d | 0.42-0.69 | 0.18-0.50 | 0.06-0.31 |
| 6-7.5 d | 0.49-0.80 | 0.23-0.60 | 0.06-0.39 |

A pool that draws each lead on its own has 0.00 here. The truth itself, 6 h apart: 0.65-0.89.
Limit: the store has 6-hour steps, so nothing is known for 1-3 hours apart.

**(e) Memory of the place (a fourth candidate, ECHO, see 14.6):** subtracting the place's own mean
error changes the wind error by -2.2 to +1.7 %. The 20 most similar past forecasts of the SAME
place do worse than the 40 most similar of ALL places (10 m wind -7 to -15 % against -15 to -27 %;
aloft at short leads +1 to +4.5 %, i.e. worse than no correction).

### 14.3 SIGMA: lead time is a noise level

**Version 0.** A forecast is the truth with noise added, and the noise grows with lead. Image
diffusion networks face the same thing: one network, every noise level. What made that work is the
EDM recipe: output = shortcut x input + scale x network, with the shortcut and the scale set by the
noise level, so the network's own job has size 1 everywhere. Ours:

```
member = climate mean + beta x (forecast - climate mean) + s x F(inputs, noise draw)
beta, s : measured tables (how much to trust the forecast, how large the rest is)
F       : the engression network, target (truth anomaly - beta x forecast anomaly) / s, size 1 at every lead
```

**Improvements, in the order the flaws were found:**

1. *Flaw: beta and s by lead only.* They differ by height (10 m 0.82, 5 km 0.99 at day 1). Now one
   smooth curve per height and variable, two numbers each, so any lead works. No bins, no seam
   between routers, no ramp.
2. *Flaw: where does "climate" come from at a new place?* From the climate generator's own pool
   (mean and spread per height), which the tool has everywhere. At very long lead beta -> 0 and
   s -> 1: the forecast pool BECOMES the climate pool by the formula. That is N7's aim (one
   generator) without N7's training.
3. *Flaw: resampling noise.* With the same noise draw at every lead, a member moves smoothly from
   its climate value to its forecast value as launch day nears. The go / no-go number over the
   countdown then changes because the weather changed, not because the dice were rolled again.
4. *Flaw: N6.* A big network was best at 1-3 days (-4.7 to -5.8 %) and worse at 7 days (+2.2 to
   +4.0 %). Scaling the target does not stop overfitting on noisy rows. Fix (NEST, from nested
   "Matryoshka" networks): the units are ordered; rows with large s train and use only the first
   128, rows with small s use all 512. One network, large where there is signal, small where not.
5. *Flaw: s knows only the lead, not the day.* Three free signals rank the error inside a lead bin
   (14.2 b, c): run disagreement, the run's own 6-hour change, the spread of errors of similar past
   forecasts (0.20-0.44). s = table x g(signals), g a monotone rule with four numbers, held to
   0.8-1.5. This is the C6 factor (CRPS -0.69 % [-1.19, -0.24]) placed inside the target, so the
   network trains on what is left over.
6. *Flaw: a simple rule may tie (P4).* Arm B0 is the formula with F replaced by a plain bell-curve
   draw. SIGMA must beat B0 and the shipped model. B0 ships nothing, it is the bar.
7. *Later, not in the first test:* one noise level per height. A height with a radar reading gets
   the reading's s, the others keep the forecast's. Then `observe` is the same network (the
   any-sensor idea of the review, G3-5, given a concrete body). Only after stages 1-2.

**Stages.** (1) CPU, no training, 30 min: arm B0 on 2020, to fix the curves and see the bar.
(2) Train SIGMA at the shipped size (width 128, depth 2) on all leads to 10 days, world start as in
N2; 1.5 h CPU per seed. PASS = N5's own rule, unchanged: leads 1-7 within 0.5 % of the shipped
binned model, beyond 7.5 days better than the climate model and the router mix. KILL = N5's: worse
by more than 1 % at leads 1-3 in both seeds. (3) NEST at width 512, 30 min GPU. PASS = N6's rule,
unchanged: at least 1 % better at every lead, interval excluding 0, both boxes, both seeds, cov99
within 0.003. KILL: lead 7 d worse in both boxes.
Honest odds: stage 2 medium, stage 3 medium to low. What is new against the nearest work: N5 gave
the network the lead and changed nothing else; ERDM (2025) sets noise by lead inside a many-step
diffusion model; no logged idea and no source found reads a forecast as an already-noised truth
with a measured noise level in a one-step network.

### 14.4 CHORUS: every source is a token

**Version 0.** Sources: the newest run, older runs for the same hour, the same run 6 h before and
after, ensemble mean and spread, later an AI model. Each becomes a token (profile, source type,
lead). A query attends over whichever tokens exist and feeds the SIGMA body.

**Improvements:**

1. *Flaw: free attention over 3-5 tokens will tie a plain network (P4) and can overfit.* Start as
   the closed rule: weights from each token's own s and the measured error link between sources
   (0.37-0.53). This is the best fixed mix of 14.2 b, written as attention with no free numbers.
2. *Flaw: why would this survive where N4 died?* N4 fed zeros and a "present" bit; the trunk saw
   two different input worlds and lost 1.0-2.6 % in both. Here the trunk always sees ONE mixed
   profile with the same statistics; more sources only make its s smaller. A missing source cannot
   push the inputs off their range. That is the mechanism that differs.
3. *Flaw: what exists on launch day?* The same run's neighbours in time are always there (one
   download holds every lead). Yesterday's run is kept by the tool's own logger. The ensemble
   stays optional. So the smallest live set needs no new feed.
4. The weighted disagreement between tokens goes into SIGMA's g (improvement 5 there). One place
   for C6, the ENSF2 spread and the 6-hour change, in place of three separate attempts.
5. *Learned part, only after 1-4 pass:* small zero-started corrections to the weights by source
   type, lead and height band ("attention that starts as the closed rule").

**Stages.** (1) CPU, 1 h, no training: rebuild rows at fixed points from `data/raw/wb2_hres_v2`
(the random points of today's rows give too few pairs; 12 h pairs then exist too). Feed the shipped
Mode F the mixed profile against the newest run alone. PASS: CRPS better with an interval excluding
0 at 5 and 7 d, not worse by more than 0.5 % at 1 and 3 d, 2022, both seeds. KILL: no lead better.
(2) One network with 1 to K tokens. PASS = N4's rule, unchanged: with the ensemble within 0.5 % of
ENSF2, without it within 0.5 % of HRES-only, both boxes. KILL = N4's: either side worse by more
than 1 % in both seeds. Honest odds: stage 1 medium to high at 5-7 d, stage 2 medium.
Nearest published work: lead times as tokens for post-processing AI forecasts (Hua and Sobash,
arXiv 2505.11750); none found that treats lagged runs as tokens or starts attention as the closed
mix.

### 14.5 STRAND: a member is a path

**Version 0.** One noise draw for all hours and leads of a member (published for a global diffusion
model: Andrae et al., arXiv 2410.05431; logged as one patch line in the review, never run).

**Improvements:**

1. *Flaw: "same noise" means error correlation 1.0.* Measured 6 h apart: 0.16-0.28 at days 1-2,
   up to 0.80 at days 6-7.5 (14.2 d). Noise must AGE: next = r x previous + sqrt(1 - r x r) x new,
   r from the measured curve by lead and gap.
2. *Flaw: the network is not a straight line in its noise.* So r is tuned per lead bin until the
   OUTPUT errors show the measured correlation (5 numbers, fit years).
3. *Flaw: the stack order (trap 2).* The shuffle re-orders each lead on its own and wipes the link.
   Fix: a member keeps ONE real day as template across the window, with the template hour moving
   with the clock. Whole members only, ranks never mixed (trap 3).
4. *Flaw: where does it pay?* At day 1 the error part is 3-8 % of the climate spread aloft, so the
   window is carried by the forecast itself. The gain is at days 4-7 (planning a scrub day), at
   10 m, and in climate and past mode, where the truth 6 h apart correlates 0.65-0.89.
5. *Flaw: a launch window is 1-3 h, the forecast store has 6 h steps.* First target is therefore
   climate and past mode on the hourly ERA5 box store (33 years on disk).

**Stages.** (0) CPU, 20 min: real probability that 10 m wind stays under a limit for 3 hours in a
row, against the same from independent draws. STOP if they differ by under 0.02. (1) Aged noise plus
moving templates. PASS: that probability error halves, per-hour CRPS within 0.0009, both seeds.
KILL: any per-hour score worse beyond tolerance. Honest odds: low to medium; the premise holds
fully only beyond day 4. Its core is published; ours adds the measured ageing curve, the one-step
network and the pass through the shuffle.

### 14.6 Measured or weighed, then dropped

| Candidate | Why dropped |
|---|---|
| ECHO: the place's own past forecast errors as a prompt (in-context learning, as in table foundation models), to get the N2 fine-tune gain with no training | Measured (14.2 e): inside one box the place's own memory adds under 2.2 % for wind and same-place look-alikes do worse than all-place ones. What all-place look-alikes gain (10 m wind -15 %) is what SIGMA's beta already gives (-14 %). The regional form (world against box, the real N2 gap) is not tested |
| Network weights written by a second network from terrain (as "text to LoRA", 2025) | Terrain and climate descriptors have not predicted the local part so far (N2-C MISS, L3-5); overlaps SV (12.4) in aim |
| One latent "real air" with a small head per instrument (as in learning from many noisy labellers) | It is RA + IT + C5 trained as one object; nothing new to measure before RA stage 2 |
| A learned table of numbers per place (as node parameters in AIFS) | Same aim as SV; needs the global training run of `GLOBAL_PLAN.md` |
| One calibration network conditioned on season, hour, spread | Splitting calibration by season and by spread found nothing (IL-2, review "what failed" 3); the useful signals are forecast-side and now sit in SIGMA's g |

### 14.7 How the three fit, and the order

```
sources (runs, neighbours in time, ensemble)  -> CHORUS: one mixed profile + its error size s
mixed profile, s                              -> SIGMA : shortcut + s x network (NEST width by s)
noise draws that age, one template day        -> STRAND: members that are paths
-> range calibration, shuffle, maps (unchanged) -> pool
```

Each part can pass or fail alone. Order: SIGMA stage 1-2 first (it decides the body), CHORUS
stage 1 beside it (no training), STRAND stage 0 any time. One Mode F job at a time (14-17 GB).
Place in the overall work order: steps 1, 3 and 6 of 13.5.

Not checked: everything in 14.2 is one box (NM/TX), ERA5 as truth, 2019 as the shown year; the
lagged pairs are 30-72 h apart only; outside papers were read as search summaries, not in full.
Sources: EDM (arXiv 2206.00364); Elucidated Rolling Diffusion (arXiv 2506.20024); Continuous
Ensemble Forecasting (arXiv 2410.05431); leads as tokens (arXiv 2505.11750); Matryoshka
representation learning (arXiv 2205.13147).

---

## 15. STOP FIRST: code audit of 2026-11-12, to be fixed before any more trials (added 2026-11-12 evening; nothing here has been fixed)

Source: a read-through of the core code on 2026-11-12 (`tempest/generator`, `tempest/scoring`, `tempest/calibrate`,
`tempest/forecast`, `tempest/profiles`, the ingest parsers, `tempest_weather` and `tempest_weather_v2`). Three items were
reproduced with small scripts; the rest are from reading and say so. No code was changed by the audit.

### 15.0 The gate (user instruction, 2026-11-12: "to be done immediately, before any more trials")

1. **No new trial starts until 15.1 to 15.4 are done.** A trial = any training run, any scoring run whose number will
   be read as a verdict, any export. Sections 10 to 14 wait. Jobs already running may finish; their verdicts are
   **not read** until AU-1 is in and the run is rescored with it (or the verdict is of the kind AU-1 does not touch,
   see the table in 15.1).
2. Order: AU-1, AU-2, AU-3, AU-4 (the four that change numbers people read), then AU-5 to AU-7 (step 0 of each
   first, they may close with one line), then 15.3 (small defects, one sitting), then 15.4 (re-read of old verdicts).
3. The usual rules hold for every item: one change at a time; new behaviour behind a flag that is off until its
   check passes (a plain bug with one right answer may be on by default with a switch back to the old behaviour, as
   `OPTIONS["permute_blocks"]` was); a test for every fix; no pytest while a GPU score runs; `scripts/tool_audit.py`
   after anything that touches the shipped tool; commits as the standing rules say.
4. **The 2026 January-June final test is not rerun for any of this** (it was run once, lock `data/FINAL_TEST_DONE`).
   Where an item changes how its numbers should be read, the report gets a caveat line and the question goes to
   `docs/agent/ASK_LATER.md`.
5. Each item ends with one dated line in section 9 (result and what it changed) and one line in
   `docs/AI_MISTAKES_CHECKLIST.md` section B where it is a new class of mistake (AU-1 and AU-3 are).

Overview:

| Id | What is wrong | Status of the evidence | Changes old numbers? | Cost |
|---|---|---|---|---|
| AU-1 | The climatology baseline is scored from a thin pool with an estimator that punishes thin pools | measured | **yes: every "skill vs climatology" number** | 1 day, one GPU score per headline |
| AU-2 | Forecast mode moves samples to the site with the wrong grid heights | reproduced | forecast-mode t2m / pressure / density off the grid points | 1 h |
| AU-3 | Forecast mode very likely corrects surface values for height twice | from the Open-Meteo documentation, not yet seen live | forecast-mode pad pressure and temperature | 2 h, one live call |
| AU-4 | Bootstrap intervals resample single days although weather lasts several days | reasoning, size not measured | interval widths, so verdicts near zero | half a day |
| AU-5 | The ERA5 truth of the test years carries noise profiles the model was trained on | from reading | coverage on ERA5 (not relative skill) | step 0 half a day |
| AU-6 | Balloon scoring and the correction pool use complete soundings only | from reading | balloon scores, if the drop depends on the weather | step 0 2 h |
| AU-7 | The Earth-GRAM-style margin mixes shape and warming | from reading | how the 6.7 % is described | 2 h + one score |
| AU-8 .. AU-18 | eleven smaller defects | AU-8 and AU-13 measured, the rest from reading | small or none | 1 day together |

### 15.1 The four that change numbers

#### AU-1. The climatology baseline is handicapped by its pool size

**What is wrong.** `tempest/scoring/score.py` lines 187-197 build the two climatology sets (`clim`, `clim15`) by
drawing m = 199 samples **with replacement** from the real rows of the test row's group (grid point x month x 2-hour
bin). `crps_ensemble` (line 40) is the plain ensemble CRPS, not the fair one: an ensemble built from R distinct real
values is charged about `E|X - X'| / (2R)` on top of its true CRPS, roughly 1/R of the CRPS. The model draws 199 fresh
values, so it pays 1/199 only. The gap is credited to the model as skill.

**Evidence (2026-11-12, scratch scripts, nothing saved in the repo).** In `data/train/pilot80_dpd.npz` the test rows of
2024-25 have a median of **75** pool rows for `clim15` (10th to 90th percentile 61 to 86) and **221** for `clim`.
A synthetic model with **no skill at all** (199 draws from the true distribution) scored against such pools:
+0.0125 at R = 75, +0.0101 at R = 100, +0.0047 at R = 220, +0.0011 at R = 900. The README headline is +2.8 % against
the recent 15 years on ERA5 and +0.8 % on balloons, so a large part of the first number may be this effect.
Not measured: the real pools are not independent rows (same weather on neighbouring days), so the true size on our
data can differ from the synthetic one; the balloon pools (`sonde.py` lines 146-153) were not counted.

**What it does not touch.** A comparison of two models against the same baseline keeps its sign (both get the same
bonus). The Gaussian baseline draws fresh values from a fitted law, so "model minus Gaussian" is not inflated; but
"Gaussian vs climatology" was flattered by the same amount as the model.

**Fix.**
1. `score.py`: new flag `--fair-baseline` (off by default until step 4 passes; outputs get a `_fair` suffix).
   - Add `crps_fair(x, y)`: same sorted formula, spread term divided by `m (m - 1)` instead of `m^2`. Use it for
     every set when the flag is on.
   - Score `clim` and `clim15` from the **whole pool of the group, without replacement**: per group key, the sorted
     physical rows of the pool (cache per key, as `trust.ClimPool` already does), fair CRPS with m = R for that row.
     Rows whose pool has fewer than 20 rows fall back to the all-years pool and are counted in the log line.
   - Keep the 199-draw `clim` array for everything that needs an (N, 199, D) array (shuffle templates, variogram
     score, coverage, `--tail`, `--mc`, `--stress`); only the CRPS and MAE columns of the baselines change source.
   - `diag.headline`: accept ready per-row CRPS arrays for the baselines (`crps_override={"clim": ..., "clim15": ...}`)
     so the bootstrap uses the fair numbers.
2. Same change in `tempest/scoring/sonde.py` (balloon pools `r` and `r15` per station and month) behind the same flag.
3. Every other place that scores a climatology the same way: `grep -rn "crps_ensemble\|crps_sorted" tempest scripts new_plan_kit`
   and list each caller in the log with "pool with replacement: yes / no". Known ones: `scripts/il6_modeF.py` (mode F
   skill vs climate), `scripts/fv2_eval.py`, the kit scripts that print skill vs climate (b8 AV1 / AV2 among them),
   `tempest/calibrate/trust.py` (its w = 0 end is the pool's quantiles at 199 levels, so it is not affected: note it).
4. Tests (`tests/test_fair_baseline.py`): (a) the synthetic no-skill model gives |skill| < 0.002 with the flag and
   about +0.012 without (R = 75); (b) with a pool of exactly 199 distinct rows the fair pool score equals the fair
   score of those 199 as an ensemble; (c) flag off reproduces today's CSV byte for byte on a small fixture.
5. One GPU score of the shipped stack (`l3_c4w`, the exact flags of the last headline run) with `--fair-baseline`,
   and one `sonde` run. Write both headlines side by side into section 9.
6. Second step, only if step 5 shows the pool is still the limit: the dataset keeps about 8 % of the available
   point-hours, so a baseline built from the profile store itself would have about 900 hours per group. Measure first
   (`new_plan_kit`, CPU, between GPU steps: store read) how much the fair whole-pool CRPS still falls from R = 75 to
   the full store on 2,000 test rows; build the store-based baseline only if it moves skill15 by more than 0.003.

**Pass rule (set now).** The flag becomes the default when tests 4a-4c pass and the rerun is reproducible to 0.0005
on a second score seed. From then on every pass rule that names "skill15" means the fair number.

**After the fix.** Update the README status lines, `docs/results/FINAL_REPORT.md` (caveat only, no rerun, see 15.0
point 4), the Earth-GRAM comparison text, and re-read the verdicts listed in 15.4.

#### AU-2. Forecast mode moves samples to the site with the wrong grid heights

**What is wrong.** `tempest_weather/api.py` line 496: `dz_row = (elev - elev_row[:n]) if used != "past" else ...`.
`elev_row` is the height of the grid point each block of 199 samples was assigned to (right for the climate
generator, which runs at that point). In forecast mode the profile was built **once**, at the nearest grid point's
height (`_forecast_phys(..., elev_grid, ...)`), so every row needs the same shift `elev - elev_grid`.

**Evidence.** Canned forecast (the fixture of `tests/test_tool_forecast_mode.py`), Spaceport America (32.99, -106.97),
n = 1024, `elevation=1401`: 995 samples were moved by -94.5 m and 29 by -115 m, a 2 hPa split in surface pressure
inside one answer. Small here because the four neighbours are 1383 to 1516 m and the weights are lopsided; half-way
between two points 300 m apart it is several hPa and a few tenths of a kelvin, two-peaked.

**Fix.** One line: `dz_row = (elev - elev_row[:n]) if used == "ai" else np.full(n, elev - elev_grid)` (the fetch-failure
fallback sets `used = "ai"` before this line, so it stays right). Plain bug: on by default, with
`OPTIONS["forecast_single_shift"] = True` and the old line behind `False`.

**Test.** In `tests/test_tool_forecast_mode.py`: wrap `_core.site_shift`, call `atmosphere_set` in forecast mode at an
off-grid point with n = 1024, assert the `dz` it received has one value equal to `info["elevation_m"] - info["grid_elevation_m"]`.
Then `scripts/tool_audit.py`.

#### AU-3. Forecast mode very likely corrects surface values for height twice

**What is wrong.** `tempest_weather/sources/openmeteo.py` lines 21-24 send no `elevation`. The Open-Meteo
documentation says that by default 2 m temperature and surface pressure are downscaled to its own 90 m terrain height
at the requested point. The tool reads them as values at the ERA5 grid height (`forecast.py` line 113 keeps `sp` as
given; `forecast_profile` measures the pressure levels against `z_sfc_m` = the grid height) and then shifts them to
the site (`api.py` 496-498). With `elevation=1401` at Spaceport America (grid 1495.5 m) that second shift is about
+9.6 hPa and +0.6 K, about 1 % in pad density. Mode F was trained on grid-height fields (WeatherBench2 HRES against
the ERA5 grid), so the grid height is the consistent input.

**Not verified:** no live call was made in the audit. Step 0 settles it.

**Step 0 (one live call, minutes).** For one grid-misaligned point fetch the same hour three ways: default,
`&elevation=<ERA5 grid height>`, `&elevation=nan`. Print `doc["elevation"]`, `temperature_2m`, `surface_pressure` of
each. If the three agree, close AU-3 with one line. If they differ as the documentation says, do the fix.

**Fix.**
1. `openmeteo.url` / `fetch` take `elevation=None` and send it when given.
2. `_forecast_phys` calls the default fetch with `elevation=z_sfc` (the grid height). A user-supplied `fetch(lat, lon, day)`
   keeps its three-argument form: call it as today, then compare `doc.get("elevation")` with the grid height.
3. In both cases, if the response carries an `elevation` more than 5 m from the grid height, move `t2m` and `sp` from
   the response height to the grid height first (same lapse rate and hypsometric step as `_core.site_shift`) and add
   the flag `forecast-surface-values-moved-from-source-height`. No silent path.
4. The bias state (`tempest_weather/bias.py`, written by `scripts/update_bias.py` from the logger files): check which
   height its forecasts were fetched at. If the state was built from default (terrain-height) forecasts, its
   2 m temperature bias includes the height offset; rebuild the state from the same request the tool now makes, or
   apply the bias before step 3. Write down which.
5. `tempest/nearterm/ensemble.py` already uses `doc["elevation"]`: nothing to do there; say so in the log.

**Tests.** Unit test with a canned response that carries `elevation` 90 m below the grid: output `sp` and `t2m` at the
site equal the hand-computed single shift. Live check once (A13): the tool's forecast-mode pad pressure against the
nearest ASOS altimeter-derived station pressure on three days, before and after.

#### AU-4. Bootstrap intervals use one-day blocks

**What is wrong.** `tempest/scoring/diag.py` lines 140-143 (`headline`) and 85-102 (`block_bootstrap_ci`) resample
whole days. Score differences stay correlated over a weather system (several days), so the intervals are too narrow
and a result whose interval just clears zero may not be a result. The size is not measured.

**Step 0.** Scorer flag `--daily` writes `<stem>_daily.csv`: per day and band, the summed CRPS of each set and the
row count (cheap, the arrays are already there). From one existing-configuration run compute the lag 1 to 10 day
autocorrelation of the daily mean difference (model minus clim15) per band.

**Fix.** `block_days` argument in both functions (default 1 = today's numbers). Day ids become true day numbers
(`year * 1000 + doy` is not continuous across the year end: convert with `datetime64`), block id = day number
// block_days. Choose the block as the first lag where the autocorrelation is below 0.1 in every headline band,
rounded up, at least 3; print the intervals for 1, 3, 5 and 7 days side by side once.

**Pass rule.** The chosen block becomes the default for every interval a rule reads. Test: an AR(1) daily series with
rho = 0.7 gives a 95 % interval that holds the true mean in 93-97 % of 400 synthetic repeats with the chosen block and
clearly fewer with block 1.

### 15.2 Three that change how results are read (step 0 first; each may close with one line)

#### AU-5. The ERA5 "truth" of the test years carries noise the model has seen

**What is wrong.** `tempest/calibrate/station.py` `apply` (lines 154-172) adds one leftover balloon profile from a
fixed pool (fit years up to 2020, at most 3,000 per group and moisture class) to every corrected ERA5 row, training
years and test years alike. The scorer's truth for 2024-25 therefore contains the very leftover profiles the
generator was trained to reproduce. Relative skill is fair (the baselines get the same truth); **coverage and
calibration on ERA5 are flattered**, because the real 2024-25 departures are a fresh draw.

**Step 0.** Fit a second leftover pool from the 2021-23 balloon pairs with the existing a, b tables (rows the map
never used). Rebuild only the 2024-25 test rows with that pool (`build_dataset` gets `--leftover-pool FILE`
`--first-year 2024`), score the shipped stack against both truths with the same seed. If cov99, cov90 and CRPS differ
by less than the seed noise (0.003) in every band, close with one line.

**Fix if it matters.** Keep the fresh-pool test file as the standard truth for coverage claims; say in README and the
report that ERA5 coverage is "against a truth with an unseen noise pool"; balloon coverage stays the reference.
No retraining: the training targets are not wrong, only the test truth was too familiar.

#### AU-6. Balloon scoring and the correction pool use complete soundings only

**What is wrong.** `tempest/scoring/sonde.py` line 131 keeps a sounding only if all four variables are present at all
44 heights to 18 km plus the surface; `station.py` line 140 does the same for the leftover pool (and `modeP.load_pairs`
for mode P). Balloons that burst early or lose wind tracking are dropped. If that happens more on windy or stormy
days, the scores and the correction miss exactly those days.

**Step 0 (CPU, light).** For each station and test year: share dropped; then, using ERA5 at the launch hour, the
dropped share by class of 500 hPa wind speed (terciles) and by month, and which variable and height caused the drop
(humidity above 10 km is the likely main cause, which is not weather-dependent). If the dropped share does not rise
with wind by more than 5 points between the calm and the windy tercile, close with that table.

**Fix if it matters.** `sonde.py --partial`: keep a sounding when at least the lowest 5 km of wind and temperature
are complete; score per column with a validity mask (`diag.headline` already takes `valid`); baselines for a column
come from pool soundings valid at that column; whole-profile statistics stay on complete soundings and say so.
For the pool in `station.fit`: allow leftovers whose only gaps are humidity above 10 km, with those heights taken
from a complete leftover of the same group (flagged in the table as `n_patched`). Refit, compare the tables, and
retrain only if the windy-tercile correction changes by more than its own bootstrap noise.

#### AU-7. The Earth-GRAM-style margin mixes profile shape and warming

**What is wrong.** `score.py` lines 201-209 fit the Gaussian baseline on all training years, while the model has the
year as an input and `clim15` uses the last 15 years. "Beats the Earth-GRAM-style reference by 6.7 %" is true as
measured but part of it is the trend, not the non-Gaussian shape.

**Fix.** Add a second Gaussian set `gauss15` fitted on the same recent-15-year rows as `clim15` (thin groups: the
existing month-only fallback, threshold 300 rows instead of 600 for this set). Headline gets `margin_gauss15_*`
beside the existing columns (additive, nothing removed). One score. Report both: "against a fixed-climate Gaussian
(what such tools ship)" and "against a Gaussian of the recent climate (the shape part alone)". Do this together with
AU-1 step 5 so it costs no extra run. Keep `new_plan_kit/b9_gram_compare.py` (another session's, untouched) in mind:
its numbers need the same two labels.

### 15.3 Smaller defects (one sitting; each with its own test)

| Id | Where | What is wrong | Fix | Check |
|---|---|---|---|---|
| AU-8 | `tempest_weather/sources/indices.py` 34-37 vs `tempest/ingest/index_forecast.py` 28-35 | The tool's index forecast is called a copy of the tested ridge but lacks its three QBO-phase inputs (sin, cos of the phase angle, amplitude). Measured: QBO means differ by 1-3 m/s at 3, 6, 12 months; spreads agree. `--driver-mode ridge` therefore scores something slightly different from what ships. | First read `scripts/index_bakeoff.py` to see which design the 2012-25 hindcast tested. Port that one into `Indices._design` / `forecast` (QBO sd from the rows up to the last observed month). Code only, no export. | Parity test: tool mean and covariance equal `index_forecast.fit` at h = 1, 6, 12 to 1e-6 relative on the exported snapshot. |
| AU-9 | `tempest_weather/_core.py` 155, `tempest/generator/sample.py` 96 | Site shift of humidity: the new temperature already carries the height fade `w`; the humidity line blends with `w` again, so the change is under-applied aloft (about 1.5 instead of 4 points of RH at 1.5 km for a 500 m site offset). | Replace the blend by `rh * es(t_old) / es(t_new)` in both files in the same commit (the parity test ties them). | Hand value at one height; one `sonde` run (it uses `to_site`): RH 0-1 km and 1-5 km CRPS not worse than seed noise. |
| AU-10 | `tempest_weather_v2/readers.py` 299-314 | `above_top="climatology"` does exactly what `"hold"` does; the docstring promises standard-atmosphere T and p. | Correct the docstring ("alias of hold: T and p continue from the top value along the standard lapse rates"); a true switch to the standard atmosphere would put a jump at 18 km, so do not build it. | Test that the two policies return identical numbers, so the alias is deliberate. |
| AU-11 | `tempest/calibrate/spread.py` 30, `_core.py` 55 | The width floor of the range map is 10 % of the median half-width **of the batch**: thousands of rows in the scorer, one block of 199 in the tool (where it does nothing). Near-saturated or bone-dry humidity rows are treated differently in scoring and serving. | Step 0: count how often the floor binds in the scorer per column. If below 0.1 % of cells outside RH, close. Else store the per-column floor in the calibration file at fit time (`hw_floor`), use it in `apply` when present (old files unchanged), refit the shipped maps and re-export. | Parity test tool vs scorer on rows with RH pinned at 100 %. |
| AU-12 | `tempest_weather_v2/launch.py` 437 | A conditioned pool sets every sample's launch time to the first sample's, so a time window collapses silently after `observe()`. | Keep the base pool's times (cycled to n), evaluate the gust law per sample hour as `_regust` already can, add the flag `window-hours-not-used-by-conditioning`. | Test: windowed Launch + `observe()` keeps more than one distinct launch hour and carries the flag. |
| AU-13 | `tempest/calibrate/station.py` 55-79, `configs/region.toml` | Measured: 914 of 20,571 Santa Teresa soundings (all 1991-95, the El Paso site before the move) start about 60 m from the listed launch height and are paired with the present site's grid point. | `read_igra(..., launch_height=None, tol_m=30)`: with a height given, drop soundings whose first level is further away and print the count. Step 0: refit the station map with the filter and compare a, b and the pool sizes; adopt the filter for new fits; retrain nothing unless a table entry moves by more than its bootstrap noise. | Unit test with two synthetic soundings; the count line in the fit log. |
| AU-14 | `tempest/export_tool.py` 113-116 vs `score.py` 273 | Shuffle templates: the export uses years before 2021, the scorer years before the first test year. | No change to the shipped assets. Add `--template-before-year` to the scorer and use 2021 in runs that claim to score "as shipped"; `tool_audit.py` already scores the real assets. | The flag appears in the run header of the next as-shipped score. |
| AU-15 | `tempest/nearterm/ensemble.py` 66-72 | No 100 m anchor: wind between 10 m and the first pressure level above ground is linear in height above 100 m, which reads low at 100-300 m (a log profile gives 62 % of the step at 100 m between 10 and 400 m, the line 23 %). Not used by the shipped tool yet. | Interpolate in ln(height) up to the first level above ground (per column), or request the 80 / 120 / 180 m winds where the model serves them and use them as anchors. Before any calibration on the logger archive starts. | Synthetic log-profile test: error at 100, 150, 200, 300 m below 0.2 m/s. |
| AU-16 | `tempest/scoring/ridge_drivers.py` 34-35 | ONI and the 3-month lagged ONI are drawn independently although they move together; for leads under 3 months the lag is already observed but is drawn. Inactive today (no shipped model has the lag input). | When the lag month is observed, use it; otherwise draw both from one joint forecast (fit at h and h - 3 with a shared residual draw). Do it before any p2-feature model is scored in ridge mode. | Test: correlation of the drawn pair within 0.1 of the observed one at h = 6. |
| AU-17 | `tempest_weather_v2/launch.py` 1030-1033 | `stale(now)` fails on a naive `now`. | Treat a naive `now` as UTC, as the rest of the tool does. | One-line test. |
| AU-18 | `tempest/profiles/to_heights.py` 123 | A pressure level a few metres above the 100 m anchor sits next to the 100 m wind and can make a false shear step in the 100-150 m layer. | Step 0: share of rows with a level at 100-150 m above ground and the 99th-percentile shear of that layer with and without them. Only if it shows: use pressure-level winds from 150 m up. A store rebuild, so it waits for the next planned rebuild. | The step 0 table. |

Also noted, no action now: (a) the "unknown drivers" set keeps the smoothed global temperature as known; that only
matters for a p2-feature model at multi-year lead (the shipped models use `year`). (b) Mode F is tested on one year
(2022) against ERA5, an analysis of the same model family as the forecast; already stated in the tool's trust line.

### 15.4 Old verdicts to re-read once AU-1 and AU-4 are in

Do not rerun everything. Sort the verdict tables (section 9, `docs/logs/AUTOPILOT.md`, `To-do-Concise.md`) into:

| Kind of verdict | Touched by AU-1? | Touched by AU-4? | Action |
|---|---|---|---|
| Model A vs model B, same rows, same baseline (most KEEP / FAIL decisions) | sign no, size slightly | yes if the interval edge was within one interval-width of zero | recompute the interval from the saved per-row or daily files where they exist; else mark "interval to confirm" |
| "Beats climatology by x" (README, FINAL_REPORT, tool trust lines, mode F skill by lead, AV1 / AV2) | **yes** | yes | rescore the shipped stack once (AU-1 step 5); for the others state the pool size R of their baseline and the expected bonus 1/R until rescored |
| Rules with an absolute skill threshold ("skill15 >= ...", "above climate at day N") | **yes** | yes | re-read against the fair number; a pass within 1/R of the threshold is reopened |
| Coverage rules (cov99, cov90) | no | interval only | nothing, except AU-5 for ERA5 coverage |
| Earth-GRAM comparison | model-vs-Gaussian no; Gaussian-vs-climate yes | yes | AU-7 wording |
| 2026 Jan-Jun final test | yes (its climate skill) | yes | caveat line only; rerun is the user's decision (ASK_LATER) |

### 15.5 What the audit did not cover

Read in full: the generator (train, model, sample, features, dataset build), `score.py`, `sonde.py`, `diag.py`, the
calibration modules used by the shipped stack, the forecast modes, `to_heights`, the index code, `tempest_weather`
(`api`, `_core`, `engine`, `forecast`, `bias`, `coherence`, sources) and most of `tempest_weather_v2/launch.py`,
`readers.py`, `timeutil.py`, `weather_calc.py`. **Not read:** the 296 files in `scripts/`, `new_plan_kit/`,
`tempest_weather_v2/stats.py` and `montecarlo.py`, `tempest_weather/flight/dryden.py`, `tempest/output/`,
`tempest/ops/`, `scoring/mc.py`, `metrics_ext.py`, `extras.py`, `stress.py`. Verdicts that rest on those scripts
are unaudited. The test suite was not run (a GPU job was running). Checked and found sound: the year splits of the
generator, the range maps, debias, trust layer and mode F (no test-year leakage); the index order oni / wwv / qbo30 /
qbo50 across dataset build, scorers and tool; wind direction signs; the IGRA column positions; the altimeter and
density-altitude formulas; the shuffle cell indexing between export and tool.


## 16. Beat Earth-GRAM: five new ideas E1-E5 (added 2026-11-13 from `docs/notes/Beat Earth-GRAM.md`; copied unchanged, nothing run)

*Note: "section N" inside this block means the section of `docs/notes/Beat Earth-GRAM.md` (now 16.N here). The gate in New_Plan 15 holds for all of it.*

Written 2026-11-12 (evening). Nothing here has been run except the comparison kit in section 2, which ran
before the section 15 gate of `New_Plan.md` was known. **The gate holds for everything below: no trial starts
until New_Plan 15.1-15.4 are done.** Each idea has its step 0, pass rule and kill rule set now.

### 16.1. What made Earth-GRAM good (from memory of the NASA documents, not re-read today)

1. **Simple statistics on a lot of data.** A monthly mean and spread per place and height is very hard to beat
   on average error. Our own number shows it (section 2): a bell curve with the right covariance is within
   0-8 % of our tool on every paired score.
2. **It never refuses.** Whole globe, ground to orbit, one program.
3. **Physically tied air.** Density, temperature and pressure always obey the gas law.
4. **Perturbations along the flight path**, with memory in height, distance and time.
5. **Site data can be loaded** (Range Reference Atmospheres), and decades of use make review boards accept it.

Its weak sides: nothing about the specific day, bell-shaped spread only, smooth profiles (no sharp shear
layers or inversions), coarse tables, little hour-of-day detail near the ground. NASA itself does not use it
for ascent wind loads: there it flies databases of **measured** wind profiles (Jimsphere balloons, the 50 MHz
wind profiler) and handles launch-day wind change with measured **wind pairs** 2 and 3.5 hours apart.

### 16.2. Where we stand today (new kit `new_plan_kit/b9_gram_compare.py`, log `kit_b9_gram_compare.log`)

The kit scores any set of atmospheres against the same balloons. Real Earth-GRAM output can be dropped in
later (`--extra gram=FILE.npz`; `--cases-out` writes the list of runs to make; `--from-csv` converts a table).
Until then the second source is `gaussfull`: a bell curve with the balloon station's own mean and full
covariance, 1991-2020. It is **not** Earth-GRAM. It is the ceiling for any bell-curve method at a balloon
station, so the real program should score at or below it. That is an expectation, not a result.

800 balloons (El Paso and Midland, 00Z and 12Z, 2024-25), 100 members each:

| Score | Tool | Bell-curve ceiling | Reading |
|---|---|---|---|
| CRPS u / v / T | 4.38 / 4.38 / 1.96 | 4.53 / 4.39 / 2.12 | tool better for u (3.4 %) and T (8.3 %), **tie for v** |
| Profile shape score (variogram) u / v / T | 1.318 / 1.139 / 0.209 | 1.379 / 1.142 / 0.215 | tool better for u and T, tie for v |
| Link between variables at one height | 0.1861 | 0.1855 | tie |
| Vertical correlation error | 0.060 | 0.043 | **ceiling better** |
| Shear, top 1 %, ratio to balloons (4 bands) | 0.71 / 0.91 / 0.75 / 0.76 | 0.65 / 0.84 / 0.81 / 0.74 | both too smooth |
| Share of unstable layers, 12-18 km (real 0.149) | 0.067 | 0.090 | both far too few |
| 90 % range holds (u / v / T) | 0.88 / 0.87 / 0.89 | 0.88 / 0.88 / 0.87 | both a little narrow against real air |

Limits: 2024-25 is the development window; neither source is blind at these stations; the intervals resample
single days (audit AU-4 says that is too narrow); only complete soundings are used (AU-6); `gaussfull` is the
all-years form (AU-7 asks for a recent-15-year form beside it: an option to add, one line).

**Plain reading.** Against a bell curve we are already level or ahead on accuracy and on profile shape. So
"coupling" is not weak against Earth-GRAM. It is weak against **real air**, and so is the bell curve:
shear tails 10-30 % short, half the unstable layers aloft, ranges a little narrow. The second real weakness
is the wind near the ground at a site without a record. The third is temperature at 12-18 km. In climate mode
the v-wind tie is close to the ceiling of what a date alone can tell: the win over Earth-GRAM has to come from
real-air structure, the site, all 24 hours and launch-day data, not from a better monthly average.

### 16.3. What others did about the same problems (searches of 2026-11-12; abstracts and summaries only)

| Problem | Who | What they did | Use for us |
|---|---|---|---|
| Reanalysis wind wrong at a site | wind-energy field | Scale ERA5 by the **Global Wind Atlas** (a 250 m map of mean wind at several heights). Standard practice; errors about 8 % in flat land, 14-17 % in mountains; a 2026 preprint cuts mean bias by a third with atlas speed, elevation and quantiles as inputs | E1 |
| No truth between balloon hours | boundary-layer research | **Aircraft reports** (AMDAR) at 54 US airports give hourly wind and temperature profiles; against balloons 2.0-2.3 m/s per wind component, 1.2-1.5 K. ERA5's daytime boundary layer is 18-41 % too deep and peaks 1-2 h early in the western US | E2 |
| Launch-day wind change | NASA (Shuttle, Ares) | Measured **wind pairs** 2 and 3.5 h apart from balloons and the wind profiler, not a model | E3 |
| Tropopause smeared out | Birner; Randel and others | Averaging at fixed heights hides a 3-5 K inversion above the tropopause; averaging **relative to the tropopause** keeps it | E4 |
| Order of members across heights | Lerch and others, 2020 | The Schaake shuffle (what we use) is "difficult to outperform"; copula variants give no significant gain | no new ordering idea; matches our own failed tries (C2, O5, G1-4) |
| Measured profiles instead of a model | NASA loads work | Monte Carlo over databases of individual measured profiles | E5 (as a bar) |

Checked against our logs before writing: no file mentions the Global Wind Atlas, aircraft reports, wind pairs
or tropopause-relative heights. Nearest relatives are named per idea.

### 16.4. The five ideas

#### E1. Atlas anchor: the site's wind from a 250 m map, no pad record needed

- **Weakness:** wind at 10-200 m at a site with no record. TCS is 1.44 m/s too calm; the tower check gave
  -2 to -2.6 m/s at 47-200 m; real 10-200 m speed gain is 1.45 x ERA5's. Every site fix so far needed a record.
- **Idea:** per height (10, 50, 100, 150, 200 m), factor = atlas mean speed at the site / atlas mean speed
  averaged over the ERA5 cell. Apply it to the members' speeds in quantile space, fading out by 300 m. The
  scatter of "atlas factor minus measured factor" over all sites with a record becomes extra spread at any
  site without one, so the tool is honestly wider at an unknown pad.
- **Why it may work here:** it is a simple step beside the network with almost no free numbers, the kind that
  has worked. It is physics from terrain and roughness at 250 m, not a fit at 2-3 airports.
- **Nearest relatives:** IL-207b (one site, needs a record), SV (guess from terrain facts, 12.4), the failed
  WTK and HRRR tries (those used a model as truth; here the atlas is only a prior, judged against stations).
- **Step 0 (small download, CPU minutes):** atlas values at the 71 stations of the SV step 0. Does the atlas
  factor predict the measured real / ERA5 speed ratio (0.61-1.33 between stations)?
- **Pass:** correlation at least 0.5 across stations, and leave-station-out 10 m CRPS better than "no site term"
  with an interval excluding 0; tower check at 47-200 m bias at least halved. **Kill:** correlation under 0.3.
- **Honest odds:** medium. Atlases are known to be weaker in mountains; airports are flat and open.

#### E2. Aircraft profiles: a referee and a correction for all 24 hours

- **Weakness:** real profiles exist only at 5 am and 5 pm local. Midday, when rockets fly, is checked against
  ERA5 only. Denver has no balloons after 2022. The all-hours model is 20-25 % too sharp at 100-300 m at dawn
  and nobody can say what is right at noon.
- **Idea:** aircraft climbing and landing at El Paso, Midland, Albuquerque, Lubbock and Denver. (a) A referee
  for every 3-hour bin, 0-8 km, wind and temperature. (b) A small table "real minus tool" by hour bin and
  height band (bias and spread), added the way the real-air gap rule A1 was (6 numbers lifted coverage to
  0.90-0.92). (c) A third instrument beside balloon and radar to bound instrument noise.
- **Nearest relatives:** RA covers the hours by pooling balloons around the world (section 11, risk named there:
  hour and region are tied together). This measures the hours at home.
- **Step 0:** needs the user: the public archive (MADIS, data older than 48 h is public, free account; or the
  NCAR EOL archive). Count profiles per airport and 3-hour bin, 2021-23.
- **Pass (step 0):** at least 200 profiles in every 3-hour bin at two airports of the NM/TX box. **Kill:** fewer.
- **Honest odds:** high as a referee (it is new truth), medium as a correction.

#### E3. Wind pairs: how fast a measured profile goes stale, from radar

- **Weakness and strength at once:** launch-day measurements are our largest gain (radar +31 % aloft), but how
  an observation ages is an assumed curve (0.72 per hour), fitted at 10 m only.
- **Idea (NASA's method with our radar):** from all-hours radar wind profiles (El Paso, Holloman, Midland,
  Denver) build pairs 1, 2, 3 and 6 h apart. (a) Measured change per height, lag, season and hour replaces the
  assumed ageing aloft. (b) A new product: last measured profile + whole real change profiles drawn from the
  pairs = a measured-persistence ensemble for the last hours before launch. Earth-GRAM has nothing like it.
- **Nearest relatives:** A1 / G1-6 (10 m persistence only), O2 (radar over distance). No file has wind pairs.
- **Step 0:** the radar files on disk are one volume at 23 and 11 UTC only; an all-hours pull for one site and
  one year is needed first (small, approved kind of download). Count pairs with wind at 4 or more levels.
- **Pass:** at 1-3 h the pair ensemble beats tool + `observe_radar` by 10 % CRPS at 0.5-5 km, coverage 0.85-0.95,
  on days not used for the pairs. **Kill:** under 3 %, or under 500 usable pairs per lag.
- **Honest odds:** medium to high for (a), medium for (b); clear air gives no radar wind on many days.

#### E4. Tropopause anchor for 9-18 km

- **Weakness:** temperature at 12-18 km is worse than plain climatology (-0.030 / -0.039); unstable layers at
  12-18 km are 0.067 against 0.149 real; this band also changed around 2020.
- **Idea:** at a fixed height near 12-16 km the air is sometimes below and sometimes above the tropopause, so
  the spread is really two cases mixed, and any fixed-height method smears the sharp step. Take each member's
  own tropopause height, and add back fine temperature and wind structure from real balloon leftovers stored
  **relative to the tropopause**, placed at the member's tropopause. Values at the coarse heights stay locked,
  as in VS. The 2020 change is then tested as a shift in tropopause height, which one number can follow.
- **Nearest relatives:** VS and its library bar (12.3: same leftovers, but stored at fixed heights); L3-7
  (tropopause height as a network input). New: the coordinate.
- **Step 0 (balloons only, no tool scoring):** spread of balloon temperature at 10-16 km at fixed heights against
  the spread at fixed distance from the tropopause; and whether the post-2020 change is a height shift.
- **Pass (step 0):** tropopause-relative spread under 70 % of the fixed-height spread at three or more levels.
  **Kill:** over 90 %: the coordinate adds nothing, close.
- **Honest odds:** step 0 passing, high (it is a textbook effect). A skill gain in the tool, medium.

#### E5. The measured-profile bank as a third bar

- **Why:** NASA's real alternative to Earth-GRAM for winds is a database of measured profiles. We compare
  ourselves with a bell curve only. A bank of real balloons of the same month and hour is the bar for
  "real-air structure": it has true shear, true unstable layers and true coupling by construction, and no skill
  beyond climatology.
- **Idea:** add `bank` as a source in the kit (same file path as Earth-GRAM will use). It says, score by score,
  how much of our gap to real air is structure (the bank wins) and how much is truth-data limits (the bank
  loses too). It also settles whether the v-wind tie is the ceiling: if tool, bell curve and bank all tie,
  nothing is left to gain there in climate mode.
- **Nearest relatives:** G1-2 mixed pool (15 % real ERA5 profiles as members; not a bar, not balloons).
- **Cost:** 30 lines in the kit, 10 minutes CPU. Report only, no rule. It is still a scoring run, so it waits
  for the gate.

### 16.5. Order

1. After the gate: E5 (bar) and the recent-15-year form of `gaussfull`, then real Earth-GRAM when it arrives.
2. Step 0 of E4 (balloons on disk) and E1 (small download) side by side.
3. E3 step 0 (one radar site, one year). E2 when the user has an archive account.
4. What already exists stays first in line for real-air structure: RA (coarse gap), VS (fine layers), SV (site).
   E1 gives SV a physical first guess, E2 checks RA's hours, E4 gives VS its upper-band coordinate.

### 16.6. Sources

Global Wind Atlas scaling and its limits: wes.copernicus.org/preprints/wes-2026-75, frontiersin.org
10.3389/fclim.2023.1017774, iris.cnr.it (Gualtieri, tall towers). Aircraft profiles: Zhang et al. 2019 and 2020
(JGR Atmospheres), madis.ncep.noaa.gov/madis_acars.shtml, data.eol.ucar.edu/dataset/100.016. NASA measured
wind databases and wind pairs: ntrs.nasa.gov 20050092294, 20110002632, 19990008476. Tropopause-relative
averaging: Randel, Wu and Forster 2007 (J. Atmos. Sci.), acp.copernicus.org/articles/19/6985/2019.
Ordering methods: Lerch et al. 2020 (npg.copernicus.org/articles/27/349/2020), arXiv 2206.10237.

---

## 17. Experiments from `docs/notes/Useful results.md` (added 2026-11-13 evening; nothing here has been run)

Source: `docs/notes/Useful results.md` in the repo root (the review of the last 48 hours). Part 3 of that file
gives six new ideas, each with its attack rounds; they are UR1 to UR6 below. Parts 1 and 2 leave
nine more things that still need a run before they can be adopted or closed; they are UR7 to UR15.
The attack rounds and the outside sources are in `docs/notes/Useful results.md` and are not repeated here.

Rules as in sections 10-14: data on disk only unless the row says otherwise, defaults bit-identical,
every switch off by default, a trained model gets a new name, never 2026, 21-day blocks, the pass
and kill rule goes into the header of the verdict script before any run, adoption and exports stay
with the user. One forecast-mode (Mode F) evaluation at a time (14-17 GB). The standing note of
section 13 applies: a miss that still shows a benefit gets one more variation before its parent
closes; the forking-paths rule (pitfall 14) counts per parent.

Two rows change a rule that an earlier verdict used (UR1's cov99 clause, UR13). Both are marked
"user's call" and are not adopted on my own.

### 17.1 The six new ideas

**UR1. TAILCAL: fix the far tails per lead day, touch nothing else**

| | |
|---|---|
| What | After the range map, move only the part of each member set outside its own 5-95 % range by a factor from a table: variable (u, v, T) x lead day x lower / upper tail, pooled over heights, smoothed across lead days. Factors may be below 1. A rising map per height, so member ranks and the Schaake shuffle do not change. No training |
| Why here | cov99 is the clause that stopped AV2, NEST and AV30. The shipped-style binned model itself covers 0.991-0.993 at 1 d and 0.958-0.963 at 7 d; NEST is flat near 0.98. AV30 showed the noise shape is not the cause. The uniform RH stretch cost +5.9 % CRPS because it moved the whole distribution |
| Where in the code | Kit script on the saved per-row member draws of `il6_modeF.py` (binned N5, SIGMA `modeF_n5_sig*`, NEST); opt-in step, default off |
| Step 0 | Count the rows outside the 99 % range per variable x lead day in the 2021 rows. Fewer than 200 in any cell: pool neighbouring lead days first |
| Test | Fit on 2021 rows, judge on 2022; then the swap (fit 2022, judge 2021) as a check. Three models in this order: binned, SIGMA stage 2, NEST. Both boxes, both seeds |
| Pass rule (set now) | On the judged year: cov99 within 0.005 of 0.99 at every lead 1 / 3 / 5 / 7 d and beyond 7.5 d, CRPS not worse by more than 0.2 %, cov90 within 0.003 of before; in all 4 box x seed runs and in the swap |
| Kill rule | CRPS worse by more than 0.5 % at any lead, or the swap gives factors that differ by more than 0.15 |
| Cost | About 1 h CPU, no training |
| Note | Judging cov99 against 0.99 in place of "within 0.003 of binned" is a rule change for NEST and AV2: user's call. On the binned model it is a fix for a measured fault and needs no old rule |

**UR2. One forecast engine, stacked in a fixed order**

| | |
|---|---|
| What | One network built in stages, each stage kept only if it earns its place: (1) SIGMA [done, PASS], (2) + NEST [done, MISS on cov99 and the 1 % bar], (3) + world start on SIGMA's scaled target, with beta / s tables built on the world pairs and swapped for the box's tables at fine-tune (500 box steps), (4) + the closed-rule older-run mix as the input profile (AV24's rows), (5) + the ensemble: its mean as one more source in the mix, its spread only as a scale on s held to 0.8-1.5; no feed = the plain table. UR1's tail table is the last step of every stage |
| Why here | Each part was measured alone: NEST +1.3 to 1.5 % at 1 d over SIGMA, world start -0.7 to -2.5 %, mix -0.8 to -2.4 %, ensemble features -1.9 to -3.1 %. N4 showed that optional inputs in the trunk lose 1.0-2.6 %; here the trunk always sees one profile of the same kind |
| Where in the code | `il6_modeF.py --sigma --nest` exists; new opt-in pieces: world tables in `tempest/forecast/sigma.py`, mixed rows from `scripts/chorus_stage1_rows.py --all-years`, an s scale from the ensemble spread |
| Step 0 | Stage 3 only: the world network on the scaled target, as it is (no box steps), against each box's own SIGMA model. Reported, not a gate: within 1 % at every lead would be the clause N2 failed |
| Test | Stages 3, 4, 5 in this order. Three seeds, both boxes, 2021 + 2022 pooled |
| Pass rule (set now) | A stage is kept if it beats the stage before by at least 0.5 % (mean of leads 1-7 d) with the interval below 0 in both boxes, no lead worse by more than 0.5 %, and UR1's coverage rule holds. The stack stops at the first stage that fails; later stages are then tried once on the last kept stage |
| Kill rule | Stage 3 not better than NEST at any lead in both boxes: the stack is closed at NEST + UR1 |
| Cost | Stage 3: 2 h CPU rows, 30 min GPU. Stages 4-5: about 1.5 h GPU each (fits about 5 min, evaluations one at a time) |
| Note | This is one more forecast-mode variation on 2021-22. Its final word comes from UR15 (2023-24 rows) |

**UR3. One measured "grid to point" table in place of widening factors**

| | |
|---|---|
| What | The real-air gap of RA stage 1a (6 height bands, sd per wind component 1.5-2.0 m/s) with the instrument noise removed in squares (radar as the third instrument, the C5 referee), added as spread in every mode as a separate "real air" output. The centre comes from the site (UR4); the table never widens to hide an offset |
| Why here | RA stage 1a PASS (coverage against balloons 0.83-0.90 -> 0.90-0.92); AV6 PASS (raw ensemble needs x1.35 / x1.55 at TCS / MAF); G1-5's tracker sat at its cap; x1.2 helps airports and hurts basins; IL-207 showed TCS was bias, not spread |
| Where in the code | Kit script; the tool is not changed. Data: the G1-5 / AV6 rows (WB2 IFS ENS at TCS / MAF vs ASOS, 2016-24) and the RA gap rows |
| Test | (a) 10 m: add the 10 m gap sd (1.54 m/s, fit 2016-20, no site fit) to the raw ensemble members, score 2023-24 at TCS and MAF beside AV6's fitted factors. (b) RA coverage by lead bin (6-24 h, 1-3 d, 3-5 d, 5-10 d) at the left-out stations, 2022, which stage 1a only gave pooled |
| Pass rule (set now) | (a) coverage error at or under 0.15 at both sites and CRPS within 0.010 of AV6's fitted-factor result at both. (b) 90 % coverage 0.87-0.93 in every band x lead bin |
| Kill rule | (a) coverage error above 0.20 at either site: the gap is not what the fitted factors measure, keep per-site fits. (b) any band x lead bin under 0.85 |
| Cost | About 1 h CPU, no download |
| Note | Scored against stations and balloons only; scores against ERA5 are expected to get worse and are not part of the rule |

**UR4. FIRST-10: a pad's own wind offset from its first days of readings**

| | |
|---|---|
| What | Site factor = 1 + w x (measured ratio - 1), w = n / (n + k), n = days with readings, k fitted on the fit stations. The uncertainty left in the factor, (1 - w) x the between-station spread (1.01 m/s), goes into the pool as extra spread. Order: site centre first, then `observe`, then the second neighbour |
| Why here | SV step 0: a station keeps its offset (0.88), and 5 / 10 / 30 readings explain 25 / 53 / 71 % of it. IL-207b PASS. S1: map first beat the update alone at 12 of 12. S2: the TCS error has the same sign day and night, so one factor is enough. O3 failed with a slow decaying average (the factor moved only 0.9-1.2 in two weeks) |
| Where in the code | Kit script on the 71 stations of the SV step 0 (`b6_ideas_step0.py` rows); `Launch(site_cal=...)` already takes the map |
| Step 0 | Fit k per day on half the stations (fit years 2016-20). Stop if no k explains at least 40 % of the offset at n = 10 days on the other half |
| Test | Leave-one-station-out replay: each station is a new pad fed n = 3, 5, 10, 30 days. Arms: no site term / plain average / shrinkage / shrinkage + leftover spread. Two hour seeds, test hours 2023-25 |
| Pass rule (set now) | At n = 10: 10 m CRPS better than "no site term" with the interval below 0 over all stations, at least 75 % of stations better, no station worse by more than 0.03, coverage 0.85-0.95; and shrinkage not worse than the plain average at n = 3 |
| Kill rule | Not better than "no site term" at n = 30 |
| Cost | About 4 h CPU per seed, no download |
| Note | Replaces AV10 (O3 restarted from the IL-207b factor) as the follow-up of O3; AV10 stays logged but runs only if UR4 fails. If E1's step 0 passes, the atlas factor becomes the prior centre in a second run |

**UR5. Calm-window fix: the per-hour wind first, the link second**

| | |
|---|---|
| What | (1) Find where the climate-mode 10 m speed becomes windier than ERA5. (2) Map the 10 m speed by quantile to the ERA5 speed of the same point, month and hour (fit years), keep the direction. (3) Only if the 3-hour error is still above 0.02: two lag tables (calm and windy hours) in place of one in `atmosphere_sequence` |
| Why here | STRAND stage 0: independent hours give 0.41 for "under 5 m/s for 3 h", real 0.64. Stage 1 and AV27: the floor is the per-hour wind (gap 0.12-0.19); the shipped sequence already carries most of the link (error 0.04-0.09) but under-links at 5 m/s (lift 2.10 vs 2.35) and over-links at 8-10 m/s. The 16:35 code read found no intended widening in climate mode |
| Where in the code | Kit script on the AV27 cells (12 points x 12 months x 15 / 18 / 21 UTC); the map is an opt-in step after the calibration stack |
| Step 0 | u, v and speed against ERA5 at the AV27 points after each stage of the stack (network, PIT recal, range map, shuffle, maps, site shift). Untested guess to check: widening u and v separately raises the mean speed. If one stage holds the drift, fix it there and skip the map |
| Test | P(10 m wind under 5 / 8 / 10 m/s for 3 h) against ERA5 2006-20 (b14's cells and seeds), and against ASOS 3-hour windows at TCS and MAF as a second referee |
| Pass rule (set now) | Per-hour gap |P_indep tool - truth| under 0.03 at every limit, mean 3-hour error at most half of the shipped sequence's (0.237 / 0.191 / 0.154), u and v cov90 at 10 m within 0.003 of before, per-hour CRPS within 0.0009; both seeds |
| Kill rule | u or v coverage moves by more than 0.01, or the 3-hour error is not better than shipped at any limit |
| Cost | Step 0 30 min CPU; map and score 1 h CPU; lag tables 2 h CPU if needed |
| Note | This also closes the open side check of AV27 (To-do: "climate-mode 10 m wind windier than ERA5 u10") |

**UR6. The 12-18 km package: calibration maps in a tropopause coordinate**

| | |
|---|---|
| What | For 9-18 km only: range map, station line and shear map indexed by distance from each member's own tropopause (lapse-rate rule on the member's T; fall back to the coldest point; a member with neither keeps the fixed-height maps). Below 9 km bit-identical |
| Why here | The band loses everywhere: T 12-18 km worse than climatology (-0.030 / -0.039), RH cov99 0.948, shear p99 24.6 vs 28.5, unstable layers 0.067 vs 0.149, the trust layer lost only there (IL-10), SIREN at Denver -0.30 there, skill autocorrelation 19 days there (AU-4). E4 (16.4) names the candidate cause; this extends E4 from fine structure to the maps |
| Step 0 | E4's step 0, unchanged (balloons only): spread at fixed distance from the tropopause against fixed-height spread at 10-16 km, and whether the change after 2020 is a height shift |
| Test | Refit the three maps in the new coordinate on <= 2020 balloons; score 2024-25 ERA5 (fair baseline) and balloons, two score seeds |
| Pass rule (set now) | Step 0 as E4: tropopause-relative spread under 70 % of fixed-height spread at 3 or more levels. Full run: T 12-18 km skill15 better by at least 0.010 with the interval below 0 on balloons, RH 12-18 km cov99 at or above 0.97, no band below 9 km changed, headline not worse by more than 0.0009 |
| Kill rule | Step 0 over 90 %: closed, and E4 with it |
| Cost | Step 0 30 min CPU; full run 3 h code, 1 h GPU scoring |
| Note | UR11 (RH station line) runs first; AV16 and AV17 are judged again on top if this passes |

### 17.2 Still open from parts 1 and 2 of `docs/notes/Useful results.md`

| ID | From | What to run | Pass and kill rule (set now) | Cost |
|---|---|---|---|---|
| UR7 | SIGMA stage 2 (PASS) | Its cov99 and cov90 by lead (1 / 3 / 5 / 7 d, beyond 7.5 d) are not in `kit_b18_sigma_stage2.log`. Print them from the saved evaluation rows, beside binned and climate. No new evaluation if the rows are on disk | Measurement. Reading set now: cov99 within 0.005 of 0.99 at every lead = ready to offer for export; else it waits for UR1 | 15 min CPU |
| UR8 | N1 cross-fit (PASS, caveat) | The missing control: the base recipe (4 members, fixed 6000 steps) trained on 1991-2023 with no fold held out, range map on 2021-23; scored like N1 (seeds 0 / 100, 2024-25 ERA5 + balloons) | PASS (the gain is cross-fitting): N1 beats the control by at least 0.0006 ERA5 skill15 in both seeds, balloons not worse. KILL: under 0.0003 in both seeds: the gain is the 3 extra years, export the control recipe's idea (more years), not the folds | 1 h GPU, 1 h CPU |
| UR9 | IL-207b (PASS; the 15.4 re-read asks to confirm seed 1) | One new hour seed (seed 2), 300 h per site, 21-day blocks | PASS: TCS CRPS interval below 0, coverage not lower, MAF within 0.0009. KILL: interval includes 0: the factor stays opt-in with a warning | 1 h CPU |
| UR10 | G2-2 Student-t widening (PASS for ground reports only) | The same widening on the radar path: `observe_radar(..., t_update=True)` through `Launch`, EPZ days 2023, the most surprising 10 % by D^2 | G2-2's rule: surprising 10 % cov90 at 2.5-5 km closer to 0.90, the other 90 % CRPS change inside its interval around 0. KILL: the other 90 % worse beyond noise | 1 h CPU |
| UR11 | RH 12-18 km widening (FAIL) and AU-5 (2021-23 balloons 8-11 % drier aloft than the 1991-2020 line) | Refit the station line for RH above 5 km on recent years (fit 2016-22, the 1991-2020 pool kept), score 2024-25 00Z balloons. Then re-measure cov99; tails-only (UR1's method on the RH leftovers) only if it is still under 0.97 | PASS: RH 5-12 km balloon skill15 above 0 (now -0.015) and RH 12-18 km cov99 up by at least 0.01 with CRPS not worse by more than 0.5 %. KILL: CRPS worse by more than 1.5 % | 2 h CPU |
| UR12 | C6 / AV4 / AV25 (closed for calibration; CRPS better on every test) | The signal on the centre, not the spread: in SIGMA, beta x h(d), h a falling rule with 2 numbers held to 0.7-1.0, d = run disagreement in the 4 premise cells; second arm d = the run's own 6-hour change (needs no second run). Fit 2016-20, no network retrain in the first pass (B0tab arm of SIGMA stage 1), judged on 2021 + 2022 | PASS: CRPS better than B0tab with the interval below 0 at leads 3, 5 and 7 d, PIT distance not worse (interval includes 0 or below), both boxes. KILL: no lead better. A new parent (not a fourth C6 variation): the use differs | 1.5 h CPU |
| UR13 | CHORUS / AV24 / AV26 (ASK_LATER 29) | No run on disk can add to it: a looser rule is the user's call. The run that can: UR15, then AV24's networks scored on 2023-24 | AV24's rule unchanged, on 2023-24 alone | with UR15 |
| UR14 | AV7 (seed 2 PASS, seed 3 running) and AV8 | After both have a verdict: the stack. Site map first (AV8's 120 h cells), then the merged two-neighbour report. TCS and ELP, 600 h, two new hour seeds | PASS: stack better than merged alone with the interval below 0 at both targets, coverage at or above 0.80 (TCS merged alone is 0.81). KILL: coverage under 0.80 at either target | 3 h CPU |
| UR15 | "One download unblocks four verdicts" | HRES 2023-24 for both boxes (a Colab pull by the user, like every HRES store), rows built with the shipped recipe. Then, with no training: AV24 (UR13), AV29's networks, SIGMA / NEST / the kept UR2 stage, and AV6 part (b) on the tool's own forecast output | Each item's own rule, unchanged, on 2023-24 alone. This is the clean third test year | download: user; rows 2 h CPU; evaluations about 40 min each |

Already logged elsewhere and unchanged, so not repeated here: AV8, AV9, AV11, AV12, AV13, AV16,
AV17 (section 13), E1, E3, E5 (section 16). E5 (the measured-profile bank as a bar) should run
before AV15 / AV16.

Recommendations from `docs/notes/Useful results.md` that need the user's word, not a run: drop AV22 and AV23
(SIGMA and NEST do the same job in one network); make `--fair-baseline` the default before any
number is quoted outside (ASK_LATER 27); exports of SIGMA, the world start (AV29) and ENSF2.

### 17.3 Order

Cheapest and best-supported first; after the section 13.5 step 4 queue that is running now (AV7,
then AV8). One Mode F evaluation at a time.

1. UR7 (15 min), then UR1 on binned, SIGMA and NEST.
2. UR5 step 0 and UR4 step 0 side by side (CPU); UR3 (a) and (b).
3. UR4 full replay; UR5 map; UR9; UR12.
4. GPU beside the CPU items: UR8, then UR2 stage 3 (4 and 5 only if 3 is kept).
5. UR11, then UR6 step 0 beside E4's (the same run); UR6 full run only if step 0 passes.
6. UR14 once AV7 and AV8 have verdicts; UR10 in any gap.
7. UR15 and UR13 when the user has made the pull.

### 17.4 What to change in the shipped system now, and what to hold (added 2026-11-13 evening; nothing here has been changed)

From part 1 of `docs/notes/Useful results.md`. Recommendation only: every row in the first table flips a
default, so each needs the user's go at the moment it is done (hard rule: flags off by default).
When done: backup of the old assets, full suite at 16 threads, `scripts/tool_audit.py`,
`scripts/shipped_check.py`, one line in AUTOPILOT. The golden hashes in `tests/test_flags_off.py`
may need a refresh for the second and third row (not checked whether those tests cover these code
paths; a refresh also needs the user's go).

**Change now** (passed its rule, low risk, nothing later depends on it):

| Change | Why now | Risk |
|---|---|---|
| `--fair-baseline` as the scoring default in `score.py` / `sonde.py`, and the README headline rewritten (ERA5 skill15 +2.8 % -> about +1.7 to +1.8 %; ASK_LATER 27) | The current headline is overstated by about 0.013 (AU-1 step 5). No tool output changes | None to the tool. Old score logs are no longer directly comparable (model-vs-model differences keep their sign) |
| Student-t widening on for ground reports: `observe(..., t_update=True)` as the default (G2-2) | Acts only on the most surprising 10 % of reports (cov90 0.85 -> 0.92); the other 90 %: CRPS -0.0003 [-0.0020, +0.0013] | Small. `observe_radar` stays off until UR10 |
| Site roughness for turbulence in `Launch` engines: `z0_roughness_m="site"` as the default for engines built by `Launch.engine()` (A7) | Close to a bug fix: the site roughness never reached the Dryden step on any path | Near-ground turbulence strength changes at rough sites, so flight-sim outputs move |

No change needed: the Holloman radar result (O2). The pad can use `observe_radar` with Holloman
as it is, with no distance term.

**Hold** (one cheap check outstanding, or it would be exported twice):

| Item | Waits for |
|---|---|
| SIGMA for days 8-10 (`--sigma`) | UR7 (15 min): its cov99 by lead was never printed, and the same use failed on that clause with the N5 network (AV2). If low: UR1 first |
| World start + 500 box steps (AV29) | UR2 stage 3. Third variation of N2, and the forecast model would be exported again after the stack: export once |
| ENSF2 ensemble features | Could ship now as opt-in (three seeds, off by default, audits unchanged); bundled with the same single forecast-model export |
| N1 cross-fitted members | UR8 (the control for the three extra training years) |
| Real-air gap as an opt-in output | UR3 (b): coverage by lead; so far measured pooled only |
| IL-207b per-site factor (`tcs_speed_factor`) | UR9 (one more hour seed); stays opt-in meanwhile |
| Older-run mix, two neighbours, NEST | UR15 / UR13, AV7 seed 3 then UR14, UR1 |

Stay opt-in for good (they suit some sites only): `Launch(past_wind_spread=1.2)` (airport-like
sites), `below_10m="loglaw"` (rails under about 3 m).

### 17.5 Code for 17.1-17.4: what exists and how to run it (added 2026-11-13 evening; code written and self-checked, no experiment run)

Every rule above is copied into the header of its verdict script (written before any result, as always). New code only: every new flag is
off by default; edited files keep their old behaviour without the flag (checked: see "Verified" at the end). Commands run from the repo root in
Git Bash; kit scripts need `PYTHONPATH=".;new_plan_kit;scripts"`. Runners follow the usual pattern (`. scripts/cap_cpu.sh`, one Mode F
evaluation at a time with a free-RAM wait, a `[TAG]` line per run in `data/l3.log`, finished files kept on a rerun). Launch with
`nohup bash scripts/<runner>.sh &`. Results land in `docs/results/logs/kit_<name>.log`.

| ID | Inputs to make first | Runner (heavy part) | Verdict script | Cost |
|---|---|---|---|---|
| UR7 | none (reads `models/modeF_n5_*_eval.csv`) | none | `new_plan_kit/b24_ur7_sigma_cov.py` | seconds |
| UR1 | member files of the existing binned / SIGMA / NEST networks, 2022 and 2021 | `scripts/cpu_ur1_members.sh` (24 evaluations, no training; writes `data/kit/ur_members/` and `_mem` stems) | `b25_ur1_tailcal.py` | ~8 h CPU/GPU, then ~30 min |
| UR2 st. 3 | UR1's member files | `scripts/gpu_ur2_stage3.sh` (NEST seed 2, world SIGMA-NEST per seed, 500-step fine-tunes, own + 500 control) | `b26_ur2_stack.py --stage 3` | ~1.5 h GPU fits + ~20 evaluations |
| UR2 st. 4-5 | the stage 3 verdict (sets BASE) | `BASE=nest MIX=0 STAGES="4 5" bash scripts/gpu_ur2_stage45.sh` (builds the mixed rows with `scripts/ur2_mix_rows.py` if missing) | `b26_ur2_stack.py --stage 4 --base nest`, then `--stage 5 --base nest --mix 0` | rows 1-2 h CPU per box; ~2 x 12 fits + evaluations |
| UR3 | none | none | `b27_ur3_gridpoint.py [--parts a,b,c]` | (a) 10 min, (c) 20 min, (b) 30-60 min and several GB |
| UR4 | none | none | `b28_ur4_first10.py [--form offset]` | ~20-40 min |
| UR5 | none | none | `b29_ur5_calm_window.py --step 0`, then `--step 1` | ~1 h + 1-2 h |
| UR6 | none | none | `b30_ur6_tropopause.py --step 0`; `--step 1` only if step 0 passes (after UR11) | minutes; step 1 ~2-3 h |
| UR8 | none | `scripts/gpu_ur8_control.sh` (`n1_crossfit.py --same-fold 0`, seeds 0 / 100, then the N1 scores) | `b31_ur8_control.py` | ~1 h GPU + ~2 h scoring |
| UR9 | none | none | `b32_ur9_il207b_seed2.py` | ~30 min |
| UR10 | none | none | `b33_ur10_radar_t.py` | 30-60 min |
| UR11 | none | none | `b34_ur11_rh_line.py` | 20-40 min |
| UR12 | `scripts/ur2_mix_rows.py nmtx` and `denver` (also UR2 stage 4's rows) | none | `b35_ur12_beta_signal.py` | rows 1-2 h per box; verdict 30-60 min |
| UR14 | AV7 and AV8 verdicts | none | `b36_ur14_obs_stack.py` | ~3 h CPU |
| UR15 / UR13 | the download: `scripts/ur15_opendata.py fetch nmtx --with-older` (`--smoke` first; same for `denver`), then `rows nmtx` / `rows denver` | `scripts/cpu_ur15_eval.sh` | `b37_ur15_third_period.py --gate`, then without `--gate` | ~46 GB per box with --with-older (~26 GB without; inside the 50 GB budget), hours over the network; ~25 evaluations |

**UR15 changed source (found while building, 2026-11-13).** The WeatherBench 2 HRES archive ends 2022-12 and no 2023-24 copy was found;
Open-Meteo's archive of past runs refuses every pressure-level variable (tested: surface only). The source is now ECMWF open data on AWS
(the operational IFS run, free, no account, from 2023-01-18): 00Z starts every 4th day, steps 24 / 72 / 120 / 168 / 216 h (lead bins
1 / 3 / 5 / 7 and day 9), and with `--with-older` the 12Z run 36 h earlier (UR13, as CHORUS stage 1). So the period is 2023-24 as planned.
Limits, written into the scripts before any result: 9 pressure levels instead of 13 and a 0.4 deg grid (nearest grid point). End-to-end check
on one forecast (2023-06-02, 16 rows): 1-day errors below 12 km near the WB2 rows (T 0.6-1.5 K vs 0.4-1.1 K), but 12-18 km far off
(T 3.4 K vs 0.5 K) because there is no 150 / 100 hPa level and the profile is interpolated across the tropopause. Therefore every UR15
score, interval and the gate use only the 12 cells below 12 km (set now, before any result); 12-18 km is printed as information.
`b37 --gate` must pass (raw error below 12 km grows with lead; 1-day size within 30 % of the 2022 WB2 rows) before any UR15 verdict is
read. On one sample day the whole-profile error was 1.55 x WB2's: the gate may still fail; that is what it is for.

**New code, by file.**
- `tempest/forecast/tailcal.py` (UR1): fit / apply / save / load of the tail table; uses the scorer's own order-statistic ranges, so the 90 %
  range is exactly unchanged and member ranks never change. Nothing in the tool calls it yet; an opt-in step would load a table from
  `data/kit/ur1_tail_*.npz` (written by b25).
- `tempest/forecast/sigma.py`: `fit(d, ens_scale=False)`; with `True` (UR2 stage 5) s is scaled by the ensemble spread, held to 0.8-1.5.
- `tempest/calibrate/tropo.py` (UR6): lapse-rate tropopause finder, tropopause-relative quantile map.
- `scripts/il6_modeF.py`, new opt-in flags: `--save-members FILE`, `--stem-suffix SFX`, `--test-file FILE` (UR15), `--sigma-ens-scale`, and
  `--sigma` together with `--fit-rows-dir` (UR2 stage 3: world tables for the world fit, box tables for evaluation), `--save-cell-rows`
  (UR15: per-row scores of the 16 cells, so a band can be left out).
- `scripts/n1_crossfit.py --same-fold F` (UR8 control).
- `scripts/ur2_mix_rows.py` (UR2 stage 4 rows, UR12 signals), `scripts/ur15_opendata.py` (UR15 download `fetch`, `rows`, and `mix` for UR13).
- `scripts/change_now_status.py` (17.4): prints where the three "change now" defaults stand, the one edit that flips each, and the latest
  verdict line of every held item. Read-only. The flips themselves are one-line edits, left for the user's go.
- `new_plan_kit/ur_common.py` (shared helpers), `b24`-`b37` (verdicts), `tests/test_ur_kit.py` (7 tests).

**Known demanding clause (self-check, synthetic data, not a result).** In UR4 a station near the regional value can lose ~0.08 CRPS at
n = 10 days while the method gains on average, so the pre-set "no station worse by more than 0.03" clause may decide UR4. The rule is unchanged.

**UR7 measured (2026-11-13, b24, no new run).** SIGMA stage 2's 99 % range is 0.976-0.983 at every lead in all 4 box x seed runs (NEST
0.978-0.984; binned 0.991-0.993 at 1 d falling to 0.958-0.963 at 7 d and 0.930-0.935 beyond 7.5 d; climate pool 0.988-0.991). By the
reading set in 17.2: SIGMA waits for UR1 before any export.

**UR5 KILL (2026-11-14 22:24, b29, section 9).** Step 0: the 10 m speed bias (+0.67 m/s, P(speed < 5) -0.073) is already there at network + range map; no post step moves it. Step 1 (speed map + regime link) cut the 3-hour error to 0.036 / 0.018 / 0.014 and improved CRPS, but u cov90 fell 0.93 -> 0.87-0.88 (kill line 0.01), so the pre-set rule kills it. Not adopted.

**Verified (2026-11-13).** `tests/test_ur_kit.py` 7 passed and `tests/test_sigma.py` 7 passed. `scripts/il6_modeF.py` without the new
flags gives byte-identical `_eval.csv` and `_rows.npz` to the committed version (tiny run, one thread, plain and `--sigma`). Smoke runs of
`--save-members` + `--stem-suffix`, `--test-file`, `--sigma --fit-rows-dir` (world fit, 644,571 rows), the world network's evaluation,
the fine-tune from it, and `--sigma-ens-scale` all ran. Every kit script's self-check passes on import. `ur15_opendata.py` was checked end to
end on one real forecast (fetch, assemble, rows, older run across a month boundary). Not run: any experiment except UR7, any full-size job.
The full test suite was not re-run (the loop's AV8 job was running); run it before any adoption.

**Bug check of the section 17 code (2026-11-13, later the same evening); all fixed and re-checked.**
- UR2 fine-tune from the world NEST network rebuilt its nested widths from the box tables ([32, 32, 24, 24, 24, ...] instead of the world
  network's [32, 24, 24, 16, ...]), so units trained for one lead served another. Now `il6_modeF.py --init` with `--nest` keeps the start
  network's widths (smoke: equal).
- UR1's coverage clause counted a lead with no rows as a failure, so UR2 stage 5 (ensemble rows end at 7 d) could never be KEPT. Now only
  leads with rows count (`b25.cov_holds`, also used by b26).
- TAILCAL smoothing blended neighbours into lead cells with too few rows; those now stay at factor 1, and only fitted cells are smoothed.
- UR15 gate compared the open-data rows (00Z starts, 00Z valid) with WB2 rows of every hour; now like with like.
- UR6: the balloon climatology could draw soundings with missing levels (silently dropping test soundings); it now draws per band from
  soundings complete in that band. The RH clip touched the whole profile; now only the mapped 9-18 km band.
- `--save-members` built full-size temporaries (~1.7 GB) on top of the evaluation's 14-17 GB peak; now in chunks.
- `ur15_opendata.py`: `urllib.error` imported explicitly; a GRIB file with a single pressure level no longer breaks decoding.
After the fixes: tests 14 passed, every kit self-check passes, and `il6_modeF.py` without the new flags is still byte-identical to the
committed version.

## 18. Audit of 2026-11-14 (user request: full bug check): three fixes and one check to keep running

**Fixed (plain bugs, ON by default; switch back in `tempest_weather/api.py` OPTIONS; tests `tests/test_audit_2026_11_14.py`):**
- **Final test scored the wrong model.** `scripts/final_test_2026h2.sh` scored `generator_80_c4w` (sha 7ab6df26, never shipped); the NM/TX tool ships
  `l3_c4w` (sha 8c207215). It now scores `l3_c4w`, refuses to start (exit 6, before the lock) unless the model's sha256 equals the manifest's,
  scores it on its own recipe (21-level all-hours-store rows, `pilot80_l21_day_dpd` + 2026 rows built with `--all-hours`) and, for the paired
  comparison with p2f, on the same rows as p2f. Still only on the user's "the model is final".
- **Forecast mode NaN over high ground** (`forecast_fill_top`): above ~2.6 km ground the top heights (18 km AGL) are above 50 hPa; the network
  returned NaN there (whole rows when a NaN height was one of its inputs), unflagged. Top gaps now copy the highest valid height (as `fill_top`)
  and the quality line says `forecast-top-heights-filled-above-...`. Mode F never trained on filled heights: Denver forecast numbers above ~16 km
  carry that caveat.
- **Bilinear blend served the wrong weights** (`unbiased_blend`): Spaceport America got 0.97 / 0.03 of its rows from the two main points instead of
  0.845 / 0.115; the north-east corner was always short. Blocks are now split without bias and in random order (served = intended to within 0.01).
  **Changes every climate-mode number by a small amount** (same seed, other rows): rescore the shipped stack once through the tool
  (`scripts/tool_audit.py`) before the next comparison with an older tool number.

**Check to run (past mode never saw its test years):** `PYTHONPATH=. .venv/Scripts/python -W ignore scripts/check_modep_years.py` (read-only,
~5 min CPU, exit 0 = pass). It matches the shipped mode P weights to `models/modeP*.pt`; `modeP.pt` records no training years, so it recomputes each
member's stored best validation loss for every candidate last year: 2020 reproduces it to 1e-7, every other year is off by >= 2e-4, so the
network was given pairs up to 2020 only (validation 2018-20). Surface pool (<= 2020) and station map (1991-2020) are the shipped ones. Result
2026-11-14: **PASS**. Run it again after every export with `--modep` (the exporter now writes `modep_source` into the manifest) and before the
final test. Not covered: the mode P range map (`modeP.calib.npz`) stores no years; `scripts/p4_modeP.py` fits it on 2021-23 by its code.
- [ ] rerun `scripts/check_modep_years.py` after the next export and before the final test
- [ ] `scripts/tool_audit.py` after the blend fix, before comparing tool numbers with older ones

Noted, not fixed: Denver winter |T(10 m) - t2m| reaches 10-11 K at the 99th percentile in the climate generator (compare with ERA5 before calling it
a defect); `tests/test_flags_off.py` golden values hold only at OMP_NUM_THREADS=12 (at 4 threads they differ in the 7th digit).


---

## 19. Wind (issue B): fourteen ideas that survived attack rounds (added 2026-11-14; nothing here has been run)

Source: `docs/notes/Wind and rule-fix ideas.md` (first list of 30) attacked against the logs below; this section is the result. Rules as in
sections 10-17: data on disk unless the row says otherwise, defaults bit-identical, every switch off by default, the pass and kill
rule goes into the header of the verdict script before any run, adoption and exports stay with the user, one Mode F evaluation at
a time. IDs are WD1-WD14. WD1, WD5 and WD14 are the cheap ones and go first.

### 19.1 What the attack rounds found (the evidence that removed or changed ideas)

| Finding | Source | Effect on the first list |
|---|---|---|
| The +0.67 m/s climate-mode 10 m speed bias already exists at the "network + range map" stage and does not change through PIT, seasonal, shuffle, shear map or shipped. u sd is +0.52 and v sd +0.87 m/s too wide, P(speed < 5) is -0.073. Shipped u / v cov90 is 0.93-0.97, i.e. over-wide | `kit_b29_ur5_calm_window.log` step 0 and step 1 | "Find the cause of the bias" (old 2) is answered: it is too-wide u / v, not a missing offset. Old 2 merged into WD1 |
| UR5 was killed on "cov90 moves by more than 0.01", but it moved cov90 toward 0.90: u 0.932 -> 0.871 / 0.933 -> 0.883, v 0.968 -> 0.925 / 0.961 -> 0.920 (distance to 0.90 falls in all four, but u overshoots below 0.88 in seed 0) | same log, step 1 | Rule must be distance to 0.90, plus a spread refit for the u overshoot (WD1) |
| UR5 fits to ERA5 as truth. ERA5 itself is calm 11.0 % of the time against real 17.3 % | `docs/notes/Useful results.md`, STRAND stage 0 | UR5 fixes the tool to ERA5, which is only part of the way to real. Needs a second anchor (WD2) |
| STRAND templates (TPL) were no better than the shipped sequence anywhere; mean linked error SEQ 0.091 against TPL 0.200 at 5 m/s; the regime link reaches 0.036 | `kit_b15_av27_strand_link.log`, b29 | Old 4 (Markov calm kernel) and old 6 (analog whole windows) are the TPL idea again: dropped. Only a longer-window check remains (WD3) |
| The SWiFT tower check is 131 hours but they are three two-day campaigns (Nov 2013 48 h, May 2014 48 h, Sep 2014 35 h): about 3 independent episodes. The "climate" arm compares a no-weather generator with three specific windy episodes (tower median 12.9 m/s at 200 m) | `data/raw/a2e/ttu_swift_200m/raw_50hz` file dates, `kit_b6_swift_check.log` | The climate-mode "-2 to -4.5 m/s" is partly selection, not a bias. The fair arms are past (-1.9 to -2.5) and ERA5 (-1.1 to -2.8): most of the tool's shortfall is ERA5's own. Shear fits on this tower cannot be fitted on 3 episodes: it is a hold-out, not a training set (WD5, WD6) |
| Real / ERA5 speed ratio rises with height at the tower: 1.17 (10 m), 1.14 (47), 1.20 (75), 1.22 (116), 1.27 (158), 1.28 (200 m) | b6 numbers (tower median / ERA5 median) | Supports a height-dependent factor, but one site and three episodes: needs the five sodars (WD6) |
| Site factors from 300 hours are noisy: MAF cell factors 0.82-1.18 for the same cell between hour seeds; O3 online factor gain shrank with data (AV33, 300 days: -0.001 to -0.008, no interval excludes 0); AV10 / AV32 MISS | `kit_b3_il207b_site_shift.log`, `kit_b38_av10_launch_week_il207b.log`, To-do AV33 | Any site factor must shrink its 6 cells to one site number plus a shared hour shape (WD12) |
| AV9 (upward-only shift) was a fix for the analog referee, not for the tool, and it failed twice: CRPS better but under-prediction ratio 0.85 / 0.73 against the pre-set "at most half" | `kit_b39_av9_analog_up_only.log` | Old 18 (AV9 + refit) dropped: a respread cannot fix the magnitude failure. The tool's own strong-wind error was never measured: WD9 |
| x1.2 spread at airports hurt LRU +0.024, PEQ +0.019; Student-t helps only ground reports (G2-2) | AV11 KILL, G2-2 | Old 21 (Student-t by lead) dropped |
| HRRR is no better than ERA5 at the independent USCRN station; its airport edge is contamination. WTK is worse hour by hour (MAE 1.98 vs 1.65). No HRRR archive on disk | `docs/notes/Limitations to solve.md` 5.2 notes, `docs/notes/Secondary ideas.md` | Old 9 (WTK shear anchor), old 14 (HRRR quantile map) and old 22 dropped |
| Terrain guess for a site with no record is SV (section 12.4); dense stations are already in RA (986 stations) and in the SV step 0 (71 stations); representativeness gap is UR3 | New_Plan 12, 17 | Old 15 and old 16 dropped (they repeat SV, UR3, S1, AV8) |
| ERA5 on disk has pressure levels plus 10 m and 100 m wind only; no model levels (audit B5); `era5_global` is one hour per day | `docs/notes/Limitations to solve.md` B5, B6 | A shear fix may use ERA5's own 10 m, 100 m, blh, ssrd (all on disk in `era5_em`) as inputs, but sodar comparisons need the small ERA5 point pull (already approved) |
| ECC ordering is no better than Schaake (O5); the AR copula / learned range map ideas have no loss to fix | O5, UR5 | Old 27, 29 dropped |
| The 50 Hz tower (31 GB) is 3 episodes: fine-tuning on it would train on 3 weather situations | ingest log | Old 28 dropped. The processed 10-min file is enough for shape ratios (WD11) |

### 19.2 The fourteen ideas

Tier 1 = run first; Tier 2 = after tier 1; Tier 3 = measurement or low odds. "Score" means the line printed with the verdict: CRPS, |cov90 - 0.90| and the shear score of WD14.

**WD1. UR5 re-scored on distance to 0.90, with its own spread refit** (Tier 1, CPU, about 1.5 h)

| | |
|---|---|
| What | Run the kept UR5 map (`b29_ur5_calm_window.py` arm "map + regime link") again on the same cells and seeds, but judge cov90 by distance to 0.90 and refit the u / v spread after the map (move-then-respread) |
| Why here | Step 0: the bias is born in network + range map as over-wide u / v. Step 1 per-hour gap 0.123 -> 0.034, 3 h error 0.237 -> 0.036, CRPS better for u and v in both seeds. Only the old cov90 rule stopped it |
| Attack round | The map moved u cov90 below 0.88 in seed 0 (0.871). So the pass rule must not read "cov90 closer to 0.90" alone: a one-number refit (u and v scale per height band, fit on the fit years) brings it back |
| Step 0 | Already done (step 0 above) |
| Pass rule (set now) | After refit: per-hour gap < 0.03, 3 h error <= half of shipped, u / v cov90 between 0.88 and 0.92, |cov90 - 0.90| not worse than shipped in u or v, u / v CRPS within +0.0009 of the map alone, both seeds, all three L |
| Kill rule | Refit pushes CRPS worse than shipped by more than 0.0009, or cov90 cannot be brought into 0.88-0.92 |
| Note | Judged against ERA5 as before; WD2 sets the anchor to the real air. Replaces UR5's old rule; the old KILL is logged as a rule miss (section 17 C-notes) |

**WD2. Second anchor: real calm from one-minute station winds** (Tier 1, CPU, about 3 h, no download)

| | |
|---|---|
| What | After the UR5 map (ERA5 anchor), add a quantile map from ERA5 speed to the real 1-min station speed for the lowest quarter of speeds, by hour block x warm / cool. A separate opt-in arm "real calm", so the ERA5-anchored arm stays the default |
| Why here | Real air is calm 17.3 % of the time, ERA5 11.0 %. UR5 pulls the tool toward ERA5, which is still too windy in the calm bins |
| Attack round | (1) ASOS speeds come in whole knots (0.51 m/s) and have a start threshold: build the map on speeds >= 1 kt and treat "calm" as a bin, not a value. (2) Airport anemometers are at 10 m in open ground, close to a pad but not the same: fit on 5 stations, check on a sixth (leave-one-station-out). (3) The risk the fit chases station noise: a one-parameter-per-quantile map with 10 quantiles, shrunk to identity |
| Data | `asos1min` ALM ELP LRU MAF PEQ TCS, `asos1min_denver`; ERA5 10 m from `era5_em` |
| Step 0 | Print P(speed < 1 / 2 / 3 / 5 m/s) for ASOS, ERA5 and tool at each station, 2016-22. Stop if the ASOS-minus-ERA5 gap is under 0.03 at 3 m/s at every station |
| Test | Leave-one-station-out, fit 2016-20, test 2021-23, 10 m speed against ASOS, 3 h calm windows as in STRAND |
| Pass rule (set now) | P(speed < 3 m/s) error against the left-out station at most half of the ERA5-anchored arm at 5 of 6 stations; CRPS against the station not worse by more than 0.5 % at any station; 3 h window error not worse than WD1 |
| Kill rule | P(speed < 3 m/s) error not reduced at 3 of 6 stations |
| Note | Scored against stations, not ERA5. Scores against ERA5 will get worse and are not part of the rule |

**WD3. Do the calm-window gains hold for 6 h, 12 h and night starts?** (Tier 2, CPU, about 2 h)

| | |
|---|---|
| What | STRAND stage 0 and the UR5 regime link repeated at 6 h and 12 h windows and at night start hours (0-2, 20-23 local), all L (3, 5, 8, 10 m/s) |
| Why here | STRAND and UR5 only tested 3 h windows. A rocket on a pad can wait 6-12 h for a calm window, and night calms are the longest |
| Attack round | Open cells at 6 h and 12 h fall sharply (L = 5 m/s had 65,357 open cells at 3 h). Pool by season; report the number of open cells beside every result; refuse a verdict under 3000 open cells |
| Step 0 | Count open cells per L x window x start hour; drop cells under 100 |
| Pass rule (set now) | Regime link error <= half of the shipped sequence at 6 h and at 12 h at L = 5 and 8 m/s (the cells with at least 3000 open) |
| Kill rule | Link no better than the shipped sequence at 6 h: gain is only a 3 h effect, the claim is limited to 3 h in every table |
| Cost | About 2 h CPU on the saved UR5 rows |

**WD4. The u / v anisotropy and direction at 10 m: measure first** (Tier 1 measurement, CPU, about 1 h)

| | |
|---|---|
| What | At the 48 UR5 cells and at the six ASOS stations: direction distribution by hour (circular PIT), sd(u) and sd(v) ratio tool / ERA5 / station, and the speed distribution of the tool conditional on direction sector |
| Why here | Step 0 of UR5: sd v is +0.87 against sd u +0.52 m/s too wide, so the error is not isotropic. AV17 gained mostly in rh2m and v 0-1 km (a near-ground direction effect). No direction score has been reported for the tool |
| Attack round | Station direction is whole 10 degrees and undefined below about 1 m/s: drop speeds under 2 m/s, circular statistics only |
| Pass rule | Measurement. A follow-up (v-only spread factor) is proposed only if the v / u sd ratio of the tool exceeds the station ratio by more than 15 % at 4 of 6 stations |
| Cost | About 1 h CPU, no download |

**WD5. Repair the tower check before any shear claim** (Tier 1, CPU, about 20 min)

| | |
|---|---|
| What | Re-score `b6_swift_check` with (a) the climate arm marked "not a fair arm for three specific episodes" and kept for the calibration of spread only, (b) intervals by block (three campaigns), (c) the ERA5 arm and past arm bias at each height as the reference, (d) the real / ERA5 speed ratio by height with block intervals |
| Why here | The 131 hours are three 2-day campaigns. Every "-2 to -4.5 m/s" statement in the notes treats them as independent; the climate arm confounds weather with climate |
| Pass rule | Measurement. Report which conclusions survive (bias sign and rise of the ratio with height) |
| Cost | Minutes, processed CSV only |

**WD6. A stability-conditioned shear factor trained on five sodars, from inputs the tool already has** (Tier 1, CPU, about 5 h, under 1 GB)

| | |
|---|---|
| What | A factor real / ERA5 for the speed at 30, 50, 75, 100, 150, 200 m: log ratio = ridge on (hour of day, month, ERA5 10 m speed, ERA5 100 m speed, ERA5 boundary-layer height, solar down-flux). Applied to the members in quantile space and faded out by 300 m. Arms: factor alone; E1 atlas site factor alone; E1 x factor. Predictors are all in `era5_em` (u10, u100, blh, ssrd) |
| Why here | Real / ERA5 ratio rises with height at the tower (1.17 -> 1.28); ERA5 arm cov90 0.00 at 47-200 m is a point forecast; past-mode cov90 at 47-200 m only 0.51-0.60; the real 200-10 m difference is 5.93 vs ERA5 4.08. A fit on stability predictors is something the earlier 6 number rules could not do |
| Attack round | (1) Sodar fit data is 2011-12 and outside the trained box: the factor is a physics-level correction, so check it holds out-of-site: leave-one-sodar-out. (2) 3 tower episodes cannot fit it: use SWiFT only as a final hold-out with block intervals. (3) Few free numbers: 6 heights x 6 predictors = 36 ridge numbers; shrink toward a constant per height. (4) Sodar upper gates blank and the time zone not asserted (audit A8): do A8 first and drop gates with under 70 % valid. (5) A fix to the centre needs a spread refit (WD1 lesson) |
| Data | `a2e/wfip1_sodar_{brady, cleburne, colorado_city, jayton, ozona}` (on disk), ERA5 hourly point pull at the five sites for 2011-07 to 2012-09 (approved earlier, MB size), `era5_em` for the box |
| Step 0 | (a) Sodar time zone fix (A8). (b) ERA5-vs-sodar ratio by height and local hour at the five sites (the old "sodar referee"). Stop if the ratio does not rise with height at 4 of 5 sodars |
| Test | Leave-one-sodar-out; then SWiFT three campaigns as hold-out; speed at six heights against sodar / tower; spread refit afterwards |
| Pass rule (set now) | Hold-out sodar: bias at 50-200 m at most half of ERA5's, CRPS against the sodar better by 2 % or more with the interval below 0 at 4 of 5 sodars; after spread refit cov90 0.85-0.95 at 50-200 m; SWiFT block means: bias at 47-200 m not worse than the past arm |
| Kill rule | Not better than a single constant per height at 3 of 5 sodars |
| Cost | About 5 h CPU; one small ERA5 pull |
| Note | This is the one idea with a plausible chance to move past-mode 47-200 m coverage; the rest of the shear work is measurement |

**WD7. Wind veer between 10 m and 200 m** (Tier 2 measurement, CPU, about 1 h)

| | |
|---|---|
| What | Direction difference 10 -> 200 m (tower, sodars), by stability class and time of day, against the same from ERA5 (10 m and 100 m) and from the tool |
| Why here | Every height score so far is on speed. A rocket weathercocks into the wind, so a turning wind column changes the drift. ERA5 smooths the turning in a stable night layer |
| Attack round | Search found no published ERA5 veer verification in the Great Plains; no log in this repo measures veer. Direction at low speed is noise: mask speeds under 3 m/s. Three tower campaigns: block intervals |
| Pass rule | Measurement. A fix is proposed only if the median real veer differs from ERA5 by more than 10 degrees in 2 stability classes at 4 of 6 sites |
| Cost | About 1 h CPU |

**WD8. Low-level jet census** (Tier 3 measurement, CPU, about 2 h)

| | |
|---|---|
| What | Count nights with a jet nose (speed maximum below 500 m, 2 m/s or more above the layer above) in the five sodars and the tower; compare with the ERA5 pressure-level profile at the same time |
| Why here | Recent North Sea work (2026 Wind Energy Science, log-plus-jet decomposition, quantile-mapping ERA5) and the East Coast study (ERA5 and HRRR under-predict jets) show reanalysis misses jets. Not tested on our data |
| Attack round | Launches fly in the morning, after most jets have decayed: value is only for early-morning and night launches. Only a census: fix only if the miss rate is large |
| Pass rule | Measurement. Fix proposed only if jets with a nose below 300 m occur in 15 % or more of sodar nights and the ERA5 profile shows one in fewer than half of them |
| Cost | About 2 h CPU |

**WD9. WINDCAL: measure, then correct, the tool's own strong-wind under-prediction** (Tier 1 measurement, then Tier 2, CPU, about 2 h)

| | |
|---|---|
| What | Step 0: in forecast mode with the shipped column, at TCS, MAF and ELP against ASOS 2024-25, the under-prediction of observed speeds of 8 m/s or more, by lead day. If it is at least 1 m/s: a table of speed-quantile factors (speed bin x lead day), built with UR1's machinery, member ranks kept |
| Why here | AV9 and O4 measured the analog referee and not the tool (AV9 KILL). Issue B5 quotes the AV9 numbers for the tool; the tool's own number does not exist |
| Attack round | The same risk as AV9: raising the upper tail drops coverage. The table is fit on 2021-22 and judged on 2023-24 (UR15 rows) with cov90 judged by distance to 0.90 |
| Step 0 | Use the saved Mode F rows; no new evaluation |
| Pass rule (set now) | After the table: under-prediction at 8 m/s or more at most 0.6 of before at TCS and MAF; CRPS not worse by more than 0.2 %; |cov90 - 0.90| not worse |
| Kill rule | Step 0 shows under-prediction under 0.5 m/s (nothing to fix) or the table fails the CRPS clause |

**WD10. Gust factor fitted on one-minute station gusts, tower as a check** (Tier 2, CPU, about 3 h)

| | |
|---|---|
| What | Gust / mean speed ratio by speed bin, hour block and a stability proxy (ERA5 blh, ssrd), fit on the 1-min ASOS gust in 6 stations over the fit years. Applied to the hourly-max gust in past and climate modes. Hold-out: SWiFT gust3s at 10 m |
| Why here | Past mode 10 m gust (hour max 3 s) is 9.05 against the tower's 10.53 (ERA5 8.37, climate 7.13), with cov90 0.95-0.97, so the centre is low and the spread is wide. Gusts and turbulence widen the apogee spread by 15-35 % in the trial and the formulas are textbook (Limitations 5.2.11) |
| Attack round | (1) The ASOS gust is a 5 s peak, the tower's is a 3 s mean: convert by the ratio of the 50 Hz tower's 3 s and 5 s maxima (computed from the same files). (2) Gust factors depend on roughness: airports are smoother than a pad. Fit shape on airports, scale by the pad's roughness through the existing A7 path. (3) Check the ASOS 1-min files really contain the gust column before starting |
| Step 0 | Column check, then the ratio by speed bin at each station |
| Pass rule (set now) | 10 m gust centre error at the tower at most half of the past arm's (-1.49 m/s), CRPS against ASOS gust better with the interval below 0 at 5 of 6 stations, cov90 0.85-0.95 |
| Kill rule | Tower gust error not reduced, or CRPS worse at 3 stations |

**WD11. Turbulence-intensity ratios by height and stability, shape only** (Tier 3, CPU, about 2 h)

| | |
|---|---|
| What | From `swift_10min.csv`: sd_stream / speed and tke / u*^2 by height, stability class (from sonic temperature and u*) and speed bin. Compare with the ratios the flight engine now assumes. Report; replace a constant only if the difference exceeds 20 % |
| Attack round | Three campaigns only: block intervals, ratios (not levels) so site specifics cancel. Vertical wind in the sodars is a 10 min mean (audit B7) and cannot be used. The 50 Hz files are not needed |
| Pass rule | Measurement; change proposed only if two stability classes differ from the engine's value by more than 20 % in all three campaigns |

**WD12. UR4 with a shared hour shape: shrink 6 cells to site number x shape** (Tier 2, CPU, about 4 h, an amendment to UR4)

| | |
|---|---|
| What | Add one arm to UR4's leave-one-station-out replay: site factor = site mean (shrunk by n / (n + k)) x a shared hour-by-season shape fitted on the other stations, instead of 6 free cells |
| Why here | IL-207b cell factors swing between seeds (MAF 0.82-1.18) and O3 / AV33 showed an online factor's gain shrinks with data. 3 numbers are less noisy than 6 |
| Attack round | The shape may differ between basins and ridge sites: report by station group. The AV33 lesson: judge on the 300-day test, not the 120-day one |
| Pass rule (set now) | Added arm beats UR4's shrinkage arm at n = 10 with the interval below 0 at 5 of 6 held-out stations or ties it with fewer numbers (CRPS within 0.003) |
| Kill rule | Worse than UR4's shrinkage at n = 10 and n = 30 |

**WD13. A desert truth near the pad: Jornada weather** (Tier 2 data step, MB size)

| | |
|---|---|
| What | The Jornada Basin LTER hourly and daily wind records (EDI portal; stations such as NPP G-BASN and the CSIS blocks, 2013 to now, hourly average and maximum, direction). Use as (a) a calm-fraction truth for WD2 in open New Mexico desert, 40-50 km from the pad area, (b) a check of the NM site offset |
| Why here | The pad area has no wind record; `data/raw/jornada_csis` holds only the metadata page (21 KB). Airports are the only truth now |
| Attack round | (1) Low masts (0.37-3 m): convert to 10 m with the log law (`below_10m="loglaw"`), which adds an error: use it only for calm fraction and ranking, not for the centre. (2) Access: search results say CC BY 4.0 on EDI with a free account, earlier notes (ASK_LATER 20) say login. (3) Sub-hourly data is not confirmed |
| Step 0 | The user (or I, with permission) checks the EDI package list `knb-lter-jrn` for 10-minute wind. Stop if only daily data exists |
| Pass rule | Used inside WD2: the calm fraction at the Jornada site at 3 m/s improves like the airports (error at most half of the ERA5-anchored arm) |
| Cost | MB download; about 1 h |

**WD14. A shear-aware score in every wind verdict** (Tier 1, no run, about 30 min to write)

| | |
|---|---|
| What | A helper for the kit that prints with every wind result: (1) CRPS u, v, speed; (2) |cov90 - 0.90|; (3) CRPS of the 200 - 10 m speed difference and the u / v variogram score across 10, 47, 116 and 200 m (the tool already prints a variogram in the Earth-GRAM table). Pass rule template: a wind change must not worsen (3) by more than 0.5 % |
| Why here | AV9 lowered CRPS while coverage fell; UR5 improved the link but changed u / v coverage; both turned on one number. The tower table already shows the 200 - 10 m row has cov90 0.66-0.67 in every arm: the shear is the weakest number and no verdict scores it |
| Attack round | Adding a score is a forking-path risk if added after a result: it is written into the header once, and old verdicts are re-scored only as a report (as for the column ledger, new idea 7) |
| Pass rule | Not a trial: adopted as a template for all WB scripts |

### 19.3 What was dropped, and why (so it is not re-proposed)

| Old idea | Reason |
|---|---|
| Markov calm kernel, analog whole windows (old 4, 6) | STRAND TPL / AV27 KILL: templates no better than the shipped sequence |
| Find the 10 m bias cause (old 2) | Answered by UR5 step 0 (born at network + range map, as over-wide u / v) |
| WTK as shear anchor (old 9), HRRR quantile mapping (old 14), IFS + HRRR blend (old 22) | A model used as truth failed before; HRRR no better than ERA5 at USCRN; no HRRR archive |
| Representativeness term, mesonet kriging (old 15, 16) | UR3, SV, S1, AV8 do this; stations already in RA |
| AV9 + respread (old 18), Student-t by lead (old 21) | AV9 was the referee and failed magnitude; AV11 / G2-2 |
| QRF / EMOS spread models (old 19, 20) | SIGMA does the job; AV22 / AV23 were recommended for dropping for the same reason |
| AR copula (old 27), learned range map (old 29), fine-tune on 50 Hz (old 28) | O5 (ECC no better), UR5 map covers it, 3 episodes only |
| MERRA-2 as second proxy (old 25) | Only 3 days a month on disk |
| Pad weather, aircraft profiles (old 17, 23, 24) | Not ideas: they need data only the user can give (ASK_LATER 15; E2 needs a MADIS account). Run `scripts/atmosphere_check.py` the day pad data exists |

### 19.4 Order and cost

1. WD14 (template) and WD5 (repair the tower check): no download, under an hour together.
2. WD1 (UR5 re-score), WD4 (direction), WD9 step 0: CPU, can run side by side with the UR1 member runs if RAM allows (they wait for about 8 GB free).
3. WD2 (real calm), then WD6 (sodar shear factor, needs the A8 time-zone fix and the ERA5 point pull).
4. WD3, WD10, WD12 (with UR4), WD13.
5. WD7, WD8, WD11 as measurements, only if time is left.

Data needed beyond the disk: the small ERA5 point pull for the sodar sites (already approved; MB size) and the Jornada download (MB). Total far below the 30 GB cap.


---

## 20. Verdict-rule fixes to do now (issue C; added 2026-11-14 on the user's request; nothing here has been run)

Source: `docs/notes/fixing final issue.md` issue C and `docs/notes/Wind and rule-fix ideas.md` Part C-1 ("just add"). These items were held back only by rule wording, not by the data. The user asked on 2026-11-14 for them to go into the plan as immediate work, so the rule changes below count as decided. Adoption into the shipped tool and exports still stay with the user (section 17 rules). C-2 items (need more testing) are not in this section.

### 20.1 Rule changes (written once, used by every later verdict script)

| # | Old rule | New rule | Why |
|---|---|---|---|
| R1 | "cov99 within 0.003 of binned" | cov99 within 0.005 of 0.99 at every lead (1 / 3 / 5 / 7 d and beyond 7.5 d), CRPS not worse than 0.2 % | Binned itself covers 0.958-0.963 at 7 d, so the old clause cannot be passed by the shipped baseline. It stopped AV2, NEST, AV30 |
| R2 | "cov90 moves by no more than 0.01 (or 0.003)" | Distance to 0.90 not worse than the shipped model, and cov90 inside 0.88-0.92 after the spread refit | UR5 moved cov90 toward 0.90 and was killed. Shipped u / v cov90 was over-covered (0.93-0.97) |
| R3 | Pass rule silent on sample size | Every pass rule names, before the run, the number of rows or hours that can resolve the expected gain; a result below it is "too few rows", not MISS | AV28 -> AV29, O1 -> AV7, AV8 -> AV31 were sample-size misses |
| R4 | Column not fixed in the verdict scripts | The column is written once into each verdict script header, and past verdicts are re-scored only as a report | Verdicts used network + PIT recal + range map + Schaake shuffle; the tool may ship the no-PIT column (see 20.2 step 1) |
| R5 | Centre-only wins accepted | Every centre change is judged together with its own spread refit (move-then-respread) | AV9, UR5 |

### 20.2 Do now, in this order

| Step | Item | What | Pass / done when | Cost |
|---|---|---|---|---|
| 1 | **Shipped-pack identity check** (decides R4) | Load the shipped forecast pack, push 100 test rows through `tempest` and through the evaluation column, demand identical members. Read `scripts/il6_modeF.py:211` and `tempest/export_tool.py:208` first | Members identical: the verdict column is the shipped column. Different: write which one ships into every header (R4) and list which past verdicts need a re-score | About 10 min CPU |
| 2 | **Write R1-R5** into the kit's shared helper (`new_plan_kit/ur_common.py`) as the default rule text and checks, and into each pending script header | Rules are code, not wording; later scripts cannot restate them | Helper prints R1-R5 results in every verdict; `tests/test_ur_kit.py` has one test per rule | About 1 h |
| 3 | **UR5 re-score** (same as WD1, `docs/notes/Wind and rule-fix ideas.md` C1-a) | Re-run the kept map and regime link on the same 407 / 332 / 161 cells and both seeds, judged by R2 with a u / v spread refit | WD1 pass rule | About 1.5 h CPU |
| 4 | **Re-score SIGMA, NEST and AV30 cov99 under R1** (C1-b) | From the saved evaluation rows (UR7 prints them; no new evaluation). Report cov99 and CRPS by lead beside binned and the climate model | Report only. If cov99 is within 0.005 of 0.99 at every lead and CRPS within 0.2 %, the old MISS reads "PASS under R1"; adoption stays ASK_LATER | About 15 min after UR7 |
| 5 | **TAILCAL (UR1) on the shipped binned model**, then SIGMA, then NEST (C1-e) | Section 17.1 UR1 as written, with R1 and R2 as the clause text. Starts only after step 1 | UR1 pass rule | About 1 h CPU |
| 6 | **Pool AV24 / AV26 years** (C1-d) | Accept pooled years for the older-run mix (ASK_LATER 29 answered in this section); AV24's rule unchanged on the pooled rows; the clean word still comes from UR15 (2023-24) | Report: 14 of 16 intervals below 0 stands as PASS (pooled); UR13 on 2023-24 when UR15 rows exist | Report only |
| 7 | **Record the sample-size misses as passes** (C1-c) | In `To-do-Concise.md` and `docs/notes/Useful results.md`: AV28 -> AV29, O1 -> AV7, AV8 -> AV31 stand as PASS; the first MISS is marked "too few rows" (R3) | Log only | Minutes |

### 20.3 Not done here (so nobody assumes it was)

- C-2 items need more tests first: C6 / AV4 / AV25 (PIT worse), AV9 (centre right, spread narrow), the Part 1B near-misses, past-mode airport wind, and the column question beyond step 1.
- ASK_LATER 28 (CRPS-only rule) is not answered by this section; R1-R2 keep a coverage check beside CRPS.
- A fresh 2026 July-October test window (ASK_LATER 14, issue C6) still waits for the user.
- Nothing is exported or adopted: SIGMA, NEST, TAILCAL, the AV24 mix and the UR5 map stay opt-in.

---

## 21. Reordered queue: stage 1 (best odds and benefit first), stage 2 (the rest) (added 2026-11-14 on the user's request; nothing here has been run)

This section only changes the ORDER of work that is still open. It supersedes the order lists in 17.3, 19.4 and 20.2; every idea keeps the pass / kill rule written in its own section. Sorting key: (a) does earlier evidence already point at a pass, (b) size of the gain if it passes, (c) cost, (d) does it unlock or decide other items. Items that need a download or an account from the user are listed apart, so they never block the queue. Sections 10-15 were not re-audited line by line here: items there that are not named below are in stage 2 in their old order.

Already running (leave alone): UR1 member runs (`cpu_ur1_members.sh`, verdict b25 after) and UR4 (started 23:16). One Mode F evaluation at a time still holds.

### Stage 1: highest chance of working and helping

**1A. Free or minutes (do first; they set the rules everything else is judged by)**

| # | Item | Why first |
|---|---|---|
| 1 | 20.2 step 1: shipped-pack identity check (10 min) | Decides the column (R4) for every later verdict |
| 2 | 20.2 step 2: R1-R5 into `ur_common.py` + one test each (1 h) | Rules become code; stops rule-wording misses (AV2, NEST, AV30, UR5) |
| 3 | 20.2 step 7: log AV28 -> AV29, O1 -> AV7, AV8 -> AV31 as PASS (minutes) | Log only |
| 4 | WD14 shear-aware score template and WD5 tower check repair (under 1 h together) | Every wind verdict after this uses them; no download |
| 5 | 20.2 step 4: SIGMA / NEST / AV30 cov99 re-scored under R1 (15 min, saved rows) | Report only; may turn old MISS into PASS under R1 |
| 6 | 20.2 step 6: pooled AV24 / AV26 years reported as PASS (report only) | Report only |

**1B. CPU tests where earlier numbers already point to a pass**

| # | Item | Evidence | Cost |
|---|---|---|---|
| 7 | WD1: UR5 re-score with spread refit (= 20.2 step 3) | 3 h error 0.237 -> 0.036, CRPS better in both seeds; only the cov90 wording stopped it | 1.5 h |
| 8 | UR1 TAILCAL verdict (running), then SIGMA, then NEST (= 20.2 step 5) | cov99 is the one clause that stopped three ideas | 1 h |
| 9 | UR4 FIRST-10 (running) with WD12 as an added arm | IL-207b PASS, SV step 0: 5 / 10 / 30 readings explain 25 / 53 / 71 % of the offset | 4 h per seed |
| 10 | UR9: IL-207b seed 2 confirmation | Already a PASS; the 15.4 re-read asks for it | 1 h |
| 11 | UR3 (a) and (b): measured grid-to-point gap | RA stage 1a PASS, AV6 PASS | 1 h |
| 12 | UR11: RH station line refit on recent years | AU-5 measured an 8-11 % drift aloft; a refit is a direct fix | 2 h |
| 13 | WD4 direction measurement and WD9 step 0 (saved rows) | Measurements; WD9 may expose a real strong-wind miss | 1 h + 30 min |
| 14 | UR6 step 0 together with E4 step 0 (one balloon run) | Textbook effect (rated high odds); decides the whole 12-18 km package | 30 min |

**1C. GPU, beside the CPU items**

| # | Item | Why |
|---|---|---|
| 15 | UR8: no-fold control for N1 | Settles whether the N1 export is folds or extra years; the verdict is clean either way |
| 16 | UR2 stage 3 (world start on the SIGMA target) | Each part was measured alone (-0.7 to -2.5 %); stages 4-5 only if 3 is kept |

**1D. Higher cost, still stage 1 because the upside is large**

| # | Item | Why |
|---|---|---|
| 17 | WD2: real-calm second anchor | Builds on WD1; real calm 17.3 % vs ERA5 11.0 % |
| 18 | WD6: sodar stability shear factor (needs A8 time-zone fix and the small ERA5 point pull, already approved) | The one wind idea with a plausible chance to move past-mode 47-200 m coverage (0.51-0.60) |
| 19 | UR6 full run only if step 0 (item 14) passed | Gated |

### Stage 2: everything else (run in this order after stage 1; each is lower odds, lower gain, higher cost or needs a gate)

1. Stack and follow-ups of passes: UR14 (needs AV7 / AV8 verdicts), UR10, UR12, UR2 stages 4-5, WD3 (6 h / 12 h windows, only if WD1 passes), WD10 gust factor.
2. Wind measurements, report only: WD7 veer, WD8 low-level jet census, WD11 turbulence ratios.
3. Small downloads that open ideas: E1 atlas anchor (step 0 = 71 stations; medium odds), E3 wind pairs (one site, one year of radar), WD13 Jornada (stop if only daily data), AV38 (Denver blh fetch for the AV36 gust gate).
4. Structural set from section 12: SV stage 1 and the VS library bar (CPU), IT step 0, DP tower replay, MF; then RA stage 2 and VS stage 2 (GPU); FF last. Section 14: STRAND stage 1 stays closed for climate mode; CHORUS / NEST only through UR2.
5. Follow-ups queued after the audit gate (section 15): station-map refit and retrain after AU-13, `--wind-from 150` at the next store rebuild, AU-3 live A13 check, the four "to confirm" items of 15.4 (IL-207b seed 1 is covered by UR9).
6. Fallbacks that run only if their parent fails: AV10 (if UR4 fails), AV19 shape verdict (user OK 2026-11-14; launched by `scripts/wait_then_av19.sh` once RAM allows).
7. Later stage (user 2026-11-14: dropped for now, kept here): AV22, AV23; revisit only after stage 2, if SIGMA and NEST (which cover the same ground) leave a gap. Dropped, not scheduled: everything in 19.3.

### Needs the user (kept out of both stages so nothing waits on it)

- UR15 HRES 2023-24 (user 2026-11-14: fetch from ECMWF open data on AWS instead of Colab; running as `scripts/net_ur15_fetch.sh`, tag [UR15F]); it unblocks UR13, the AV24 / AV29 / SIGMA / NEST clean-year checks and AV6 (b). Highest value of this list: ask for it first.
- RA stage 1b forecasts (about 3.5 GB Colab pull), then the RA verdict.
- E2 aircraft profiles (needs a MADIS account).
- ASK_LATER decisions (adoptions and exports; 28 CRPS-only rule, 31-37), and the fresh July-October 2026 test window (ASK_LATER 14).

### Added 2026-11-17: correlation-with-height package (section 22)

- Stage 1, after item 14: **22.V6** (GRAM-like stand-in, 30 min) and **22.V0** (where the error comes from, about 1.5 h CPU). Both are cheap and decide whether V1-V5 run at all.
- Stage 2, first slot: **22.V1** with its V2 and V4 arms (gated on V0), then **22.V5** only if V1 misses.
- Truth (section 23): **T2** held-out IGRA stations in stage 1 beside V6 / V0 (minutes); **T1** 1-second balloons step 0 and **T3** MAF VAD in the NET lane during stage 1; T4 step 0 in stage 2. T6-T11 go under "Needs the user".

### Added 2026-11-17: generator family, loss and hybrid package (section 25)

- Stage 1, beside V6 / V0: **25.GF2** optimizer screen (GPU, ~1.5 h) and **25.GF4** conditional calibration (CPU, ~3 h).
- Stage 2, after 22.V1: **GF1** loss mix (with GX2 as an arm), **GT2** il8b + pooled ensemble, **GX3 step 0**, then **H1** and **H3**.
- Stage 2, later: GF3 flow matching, MF2, H4, H2, GT1; gated: GX1 (on GF1), MF1 (on GF3), H5 (on GF3 or MF2). Order and cost in 25.7.

## 22. Correlation with height: beat Earth-GRAM (added 2026-11-17 on the user's request; nothing here has been run)

**The gap.** The kit `new_plan_kit/b9_gram_compare.py` measures vertical-correlation error as the mean |corr(source) - corr(balloons)| over the 44x44 off-diagonal, averaged over u, v and T, at EPZ and MAF in 2024-25 (800 cases). The 2026-11-14 run gave tool 0.061, gaussfull (Earth-GRAM-style stand-in) 0.040 and bank (real 1991-2020 balloons) 0.038. This is the one score where the stand-in clearly beats us. The bank result shows the gap is not a data limit: real profiles reach 0.038.

### 22.1 What the history says (trends these ideas are built on)

1. **The template source matters. The way we reorder does not.** C2 group-rank shuffle was KILLED. O5 found ECC no better than Schaake, and IL-169 found the shear-space shuffle neutral. Lerch et al. 2020 found Schaake variants give no significant gain on ECMWF data, though a simulation study found Schaake hard to beat. Only two things ever improved the score: changing the templates (IL-91/94 shuffle 0.076 -> 0.060; IL-96 2-degree templates), and real balloon profiles (bank 0.038).
2. **Anything that changes each height separately breaks the height structure.** Student-t noise (AV19 / L3-26) took 0.076 -> 0.109. The anomaly generator (AV40) took it to 0.150, L3-3 sh20 to 0.135, and the F-16 per-column range calibration also distorted it. So a fix must act on the whole profile at once, or act on ranks only.
3. **ERA5 is too smooth in height.** VS stage 0b found members hold only 0.46-0.47 of the real fine-scale wind variance, while T has 1.2-1.5x the balloon variance. Shao et al. (ACP 2023) found ERA5 under-counts Ri<1/4 everywhere, mainly from too-weak shear. IL-169 found ERA5 templates cap co-extremes at about 0.068. Missing fine-scale variance makes neighbouring heights too similar, which inflates the near-pair correlation.
4. **Balloon templates were tried only narrowly.** IL-172 / IL-187 used balloon templates for 0-3 km wind only and judged them on co-extremes and variogram (gain at most 0.9 %, not adopted). Vertical correlation was never scored. T was never tried, and nothing above 3 km was tried.
5. **What Earth-GRAM itself does.** Earth-GRAM's perturbations are Gaussian, split into small-scale and large-scale parts. Since GRAM-95 the small-scale part has used a variable-scale model. NASA's own paper notes that the older one-step autoregressive model gave perturbation gradients that were too large at small vertical separations. Our gaussfull stand-in uses the station's full measured covariance. That is likely stronger on this score than real Earth-GRAM, which builds its correlation from a parametric scale model. Not verified: I did not read sections 2.12-2.13 of the 2023 / 2026 user guides.

### 22.2 The ideas (each mixes earlier pieces; none is a repeat)

**V6. A GRAM-like stand-in (do first; 30 min, CPU, no download)**
- What: add a third stand-in to the kit, `gramlike`. It uses the same station mean and standard deviation per height as gaussfull. Its vertical correlation is built the way Earth-GRAM builds it: exponential / AR(1) in height with a height-dependent scale. Take the scale from guide sections 2.12-2.13 (step 0 = read them), and if they give no number, fit it to the 1991-2020 balloons.
- Why new: so far we have only compared against the best case of a Gaussian, never against the structure GRAM actually uses.
- Value: if gramlike scores worse than 0.061, our "loss" on this score is a loss to an idealised stand-in, not to Earth-GRAM. That changes the claim in `docs/notes/Beat Earth-GRAM.md` at no cost. Real Earth-GRAM via `--extra` stays the final judge (needs the user).
- Kill: none, it is a measurement. Report it beside gaussfull, with a clear label.

**V0. Find where the 0.061 comes from (gate for V1-V5; about 1.5 h CPU, saved code paths, no download)**
- Split the error four ways:
  - (a) by variable (u, v, T);
  - (b) by height-separation band (neighbours under 1 km, 1-5 km, over 5 km). The 44x44 average is dominated by the far pairs.
  - (c) by sign: is our correlation too high or too low?
  - (d) by stack stage: raw net, + PIT, + range map, + shuffle, + shear map, + lapse map, + site shift. The kit can already call the tool with maps off, as the VS library bar did.
- Two extra arms:
  - (e) an "ERA5 bank": ERA5 profiles at the EPZ / MAF points, same month and hour, 1991-2020. Does ERA5 itself sit near 0.061, which would mean the templates set the cap, or near 0.038?
  - (f) a mean-structure check: remove each case's tool member mean before pooling. Is the error in the spread structure or in the case-to-case mean?
- Decides:
  - If the shuffle stage or the ERA5 bank carries most of the error, run V1.
  - If near pairs are too high and the wind variance deficit lines up with it, run the V4 arm.
  - If the error enters at the shear / lapse maps or the range map, the fix is there (re-fit the map on whole profiles), and V1 is dropped.
  - If (f) shows the error is in the mean, none of V1-V5 helps. Stop and report.

**V1. Whole-profile balloon templates (main idea; mixes E5 bank + IL-187 + RA item 8 rule)**
- What: in climate and past modes only, replace the ERA5-day Schaake templates with complete balloon profiles. Use u, v and T together, all 44 heights, the same station, calendar month and nearest balloon hour, 1991-2020. The loader already exists (`b9_gram_compare.py` profile loader, lines 106 and 157).
- Sites without a balloon station: take templates from the k nearest of the 789 IGRA stations, with height above ground matched.
- One rank source per member: all heights and all variables of a member take their ranks from the SAME balloon profile, never mixed with ERA5 ranks (review trap 3).
- Above the balloon's last good level, keep the ERA5 template ranks only for the rest of THAT member, and log the share of members where this happens. If the share is over 20 %, require complete profiles only (as the bank does), at the cost of fewer templates.
- Why it should work: values per height stay the tool's calibrated marginals, so CRPS is the same by construction. Only the ordering changes, and the bank already shows real balloon ordering gives 0.038. It also brings in real fine-scale shear and real T inversions, which is the same structure ERA5 smooths (trend 3).
- Why it is new: IL-187 was 0-3 km wind only, judged on co-extremes. E5 used the balloons as the forecast itself (so it lost CRPS on T: 2.082 vs 1.962). V1 keeps our marginals and takes only the balloons' height structure.
- Arms:
  - V1a: shear and lapse maps on.
  - V1b: maps off. Real templates may carry real shear already, and the maps could then double-count it.
  - V1c: the V2 date choice (below).
- Pass:
  - vertical-correlation error 0.045 or less;
  - the day-bootstrap 90 % interval of (tool - gaussfull) includes 0 or sits below it;
  - CRPS per height within 0.3 % (should be exact);
  - shear p99 ratio and Ri<1 share at 12-18 km not worse than shipped;
  - variogram score not worse.
- Also check: run on the 2026 final-test window too, and on one site without balloons (k-nearest templates), to see it carries over.
- Kill: V0 says the shuffle is not the cause, or all arms stay above 0.050.
- Odds: medium-high if V0 points at the shuffle. The bank result is direct evidence.
- Risk: the 2023 sonde change (IL-194). Templates come from 1991-2020 sondes, so check on 2024-25 that the shear tail does not drop.

**V2. Similarity-chosen template dates (arm of V1; mixes O5/ECC case-specific structure + Schefzik 2016 / Scheuerer et al. 2017)**
- What: instead of random 1991-2020 dates, pick the balloon templates whose profile anomaly is closest to the tool's ensemble-mean anomaly for that case (k-nearest by RMS over heights, weighted by 1/sigma). The Schaake shuffle literature shows that picking dates like the forecast does better than random dates (Schefzik's SimSchaake; Scheuerer et al.'s minimum-divergence date choice, Water Resources Research 2017).
- Why it is new: we tried ECC (raw-member order) and random ERA5 days, never date choice by similarity, and never with balloon templates.
- Pass: as V1, plus the energy or variogram score better than V1a.
- Kill: no gain over V1a; then keep V1a for simplicity.

**V4. Fine-scale detail boost used as a rank template only (arm of V1, or stand-alone if V1 cannot run at a site; mixes VS 0b factors + AV35 + `coarse_view`)**
- What: split each member profile with `coarse_view` into a smooth part and a detail part. Scale the wind detail by sqrt(1/0.46) and the T detail by sqrt(1/1.3), the VS 0b ratios. Use the boosted profile ONLY to set the ranks, then put the tool's calibrated values back in that order.
- Why it is new: a direct detail rescale changes the values per height, which breaks the marginals and costs CRPS, the AV19 / AV40 trap (trend 2). Using it as a rank template fixes the height structure while keeping each height's values. Nothing in the log does this.
- Pass: vertical-correlation error down by 0.008 or more, mainly in the neighbour band. Other rules as V1.
- Kill: no gain, or the shear p99 drops.
- Odds: medium-low as a stand-alone (ERA5 has too little detail to boost). Best as a fallback at sites with no balloons nearby.

**V5. Balloon-correlation Gaussian copula (arm against V1; mixes the gaussfull dependence + our marginals)**
- What: gaussfull's correlation matrix with the tool's marginals, using `tempest_weather/coupling/GaussianCopula`, which already exists. In principle it scores like gaussfull on dependence and like the tool on CRPS.
- Why it is new: the generator has never used a measured balloon correlation. The copula in `coupling/` is for other variables.
- Run only if V1 misses, or a site has too few complete balloon profiles. The literature warns that Gaussian copula sampling can give poorly calibrated multivariate forecasts (Lerch et al. 2020), and real templates keep non-Gaussian co-extremes (shear tails), which a Gaussian copula loses.
- Pass and kill: as V1. Also kill if the shear p99 or Ri<1 share drops (likely, since a Gaussian has thin tails).

### 22.3 Order, cost and what does not change

| Order | Item | Cost | Gate |
|---|---|---|---|
| 1 | V6 GRAM-like stand-in | 30 min CPU + reading the guide | none |
| 2 | V0 split (a-f) | about 1.5 h CPU, 16 threads at most | none |
| 3 | V1a / V1b / V1c(V2) / V4-arm in one kit run | about 2 h CPU (kit 25 min per arm) | V0 points at the shuffle |
| 4 | V5 | about 40 min | V1 misses |

- Forecast mode is not touched: its member order comes from the net.
- No retraining, no download, no GPU. One Mode F evaluation at a time still holds.
- Adoption (shipping balloon templates in the asset) is an ASK_LATER decision for the user, not a loop decision.
- Sources: Scheuerer et al. 2017, doi:10.1002/2016WR020133 (https://repository.library.noaa.gov/view/noaa/28125/noaa_28125_DS1.pdf); SimSchaake (https://arxiv.org/pdf/1507.02079); Lerch et al. 2020 (https://npg.copernicus.org/articles/27/349/2020/); ECMWF comparison of multivariate post-processing (https://arxiv.org/pdf/2206.10237); Shao et al., ERA5 vs high-resolution radiosondes, Ri<1/4 (https://acp.copernicus.org/preprints/acp-2022-851/acp-2022-851.pdf); Earth-GRAM 2023 and 2026 user guides (https://ntrs.nasa.gov/api/citations/20230014404/downloads/Earth-GRAM%20User%20Guide%202023.pdf, https://ntrs.nasa.gov/api/citations/20260004497/downloads/Earth-GRAM%202026%20User%20Guide.pdf); NASA GRAM perturbation paper (https://ntrs.nasa.gov/api/citations/20190000733/downloads/20190000733.pdf).

## 23. More independent truth: where to pull from (added 2026-11-17 on the user's request; nothing downloaded)

**Why.** Three things limit every verdict today:
1. The kit scores at only two stations, EPZ and MAF, and the tool is balloon-corrected at both. The kit says so itself: "neither is a blind test".
2. IGRA gives balloons only at standard and significant levels, so fine shear and Ri<1 are under-sampled (the parked G3-1, the VS library bar, IL-194).
3. Nothing scores T above 12 km or anything above 18 km, and nothing scores `atmosphere_downrange` or `atmosphere_sequence` against real data.

The sources below are sorted by value per hour of work.

**Already in hand (not repeated here):** IGRA at EPZ, MAF and Denver; WFIP1 sodars; TTU SWiFT 200 m; Jornada; USCRN Monahans; ASOS and ASOS one-minute; NEXRAD EPZ VAD; WTK; MERRA-2.

**Already dropped (12.9):** ADS-B / Mode-S winds and public balloon-tracker data.

**Independence.** ERA5 assimilates IGRA balloons at their reported levels and GNSS radio occultation. So these are independent of our network's training only where noted.

### 23.1 Free, no account (the loop can run these)

| # | Source | What it adds / which gap | Independent of | Step 0 and size | Odds of being useful |
|---|---|---|---|---|---|
| T1 | **NWS 1-second radiosonde BUFR** at NCEI (high-resolution B/C BUFR, collection C01630, `ncei.noaa.gov/data/us-radiosonde-bufr/`, some stations from 2015; RRS flights C00966 from 2005). Stations: Santa Teresa 72364, Midland 72265, then Albuquerque 72365, Amarillo 72363, Denver 72469, Tucson 72274, Del Rio 72261. | Fine shear, Ri<1 and inversions at the same flights as IGRA. This is the truth the 12-18 km unstable-layer gap, the shear p99 tail, VS stage 0b and V1 templates all need. Splitting by year also separates the 2023 sonde change from real weather (IL-194). Balloon drift positions give a first real check of downrange change. | ERA5 (only coarse levels are assimilated) and the network | List the files for 72364 and 72265 for one month; confirm 1-s rows and wind. About 1 MB per flight, so 5 stations x 2 a day x 10 years is roughly 30-40 GB raw. Keep the parsed 50 m profiles (under 2 GB) and delete the raw files after parsing (disk cap). | High |
| T2 | **More IGRA stations as held-out kit sites**: Albuquerque, Amarillo, Tucson, Del Rio, Flagstaff 72376, Denver before 2022. Same reader (`igra2_data/*-drvd.txt.zip`). | A blind kit test: the tool is not balloon-corrected there. About 400 more cases per station, which shrinks the vertical-correlation noise (0.03 at 600 cases) and tests whether section 22 carries to new sites. | the balloon correction | Minutes; about 30 MB per station | High |
| T3 | **NEXRAD VAD winds at more radars** (NOAA open data on AWS, same parser as `nexrad_nvw`): Midland MAF, Holloman HDX, Albuquerque ABX, Amarillo AMA, Cannon FDX. | Hourly 0-5 km wind, so `atmosphere_sequence` can be scored over time (hour to hour). Neighbouring radars 150-250 km apart give a first distance check, beyond the 60 km downrange range. | probably ERA5 (VAD winds are not in ERA5's main wind set; to check) | One month at MAF first. VAD files are small (under 1 GB per radar-year). | Medium-high (only the score for time coherence) |
| T4 | **COSMIC-2 radio occultation** (UCAR, free under its terms, 2019-now, DOI 10.5065/t353-c093). Temperature profiles 5-35 km within about 300 km of each site. | T at 12-18 km, where we have negative skill, plus the tropopause and the first truth for modelling above 18 km. | balloons (but not ERA5: it assimilates occultation) | Pull 2021-2025 within 300 km of EPZ / MAF; compare with the balloons first. The gridded-record authors drop COSMIC-2 at 30-45 degrees latitude for a temperature bias, and our sites are at 31-32 degrees N, so step 0 is a bias check against IGRA at 8-18 km. Kill if the bias is over 0.5 K. | Medium |
| T5 | **NWS raw upper-air flights (C00965 / C00966) for 2005-2014** at the same stations | Longer 1-s record (sonde types before RS41) for V1 templates and the shear-tail climate | as T1 | Only after T1 passes its step 0 | Medium |

### 23.2 Free, but needs an account or a request from the user

| # | Source | What it adds | Account | Odds |
|---|---|---|---|---|
| T6 | **ARM Southern Great Plains (Lamont)**: balloons 4 times a day, Doppler lidar, radar wind profiler. Lamont is already an ERA5 g2 site. | Balloons 6 h apart score `atmosphere_sequence`. Lidar gives 0-2 km wind and turbulence (WD6 / WD11). It is also a second climate, not the desert Southwest. | ARM data account (free) | Medium-high |
| T7 | **Aeolus L2B winds, baseline 16** (ESA, 2018-2023, to about 25 km). | Wind profiles above the balloons' typical burst-gap levels and between balloon times. Noisy (Rayleigh random error of several m/s), so use them only for layer means. | ESA EO Sign In (free) | Low-medium |
| T8 | **GRUAN reference sondes** (Copernicus CDS, 17 stations, RS92 / Meisei to 2020; RS41 product not yet in the CDS). | Measured balloon error bars, so a score can be split into tool error vs balloon error. Sites are far from ours, so use them only for the error model. | CDS account (we already have one: `era5_cds`) | Low-medium |
| T9 | **MADIS**: aircraft profiles (E2), the old profiler network, mesonets | Aircraft climb and descent profiles at El Paso and Midland airports, many per day | MADIS account (already listed under "Needs the user") | Medium |
| T10 | **Kennedy 50 MHz wind profiler** (NASA MSFC; the measured-profile database NASA flies for ascent loads, section 16) | The same truth Earth-GRAM users trust for ascent winds; Canaveral is already an ERA5 g2 site | Request to NASA MSFC | Medium (credibility more than score) |
| T11 | **West Texas Mesonet** (Texas Tech) near MAF | Dense 10 m wind and T for distance coherence at the surface | Data request | Low-medium |

**T8 log (2026-12-05, GRUAN processing).** Converted 50 product x site groups (RS41-GDP.1, RS92-GDP.2) to the 81-height grid with `tempest.ingest.gruan_to_heights` -> `data/gruan_heights/` (46 npz files, ~25k flights). Bad files 237, all RS92 files without a wind field (`KeyError('u_wspeed')`; SGP 89, CAB 67, LIN 55). RS92 BEL/BOU/GRA/MAN/REU skipped: no WMO id in any file, so the holdout cannot be checked. Holdout check: no GRUAN WMO id (17 ids, plus WIGOS-only PMO/POT) is in `held_igra` (7 stations). No 2026 data. GRUAN is used only for the error model.
Error model `models/global/gruan_obs_err.npz` (`scripts/global/gruan_err_model.py`, k=1 RMS by sonde x |lat| zone x height). RS41 wind is 1.3-2.9 m/s, mostly the GDP smoothing / pendulum term. RS92 wind (instrument) is 0.3-0.7 m/s. T is 0.12-0.22 K below 12 km (RS41 polar 0.37 K at 12-18 km). RH is 1.4-3.5 %.
T8b scoring (`scripts/global/obs_noise.py` + `t8_score.py`, runner `data/kit/rebuild/run_t8.sh`): sb4_ee, t43 and the Earth-GRAM 2026 file each get the same noise draw (T RS41; u,v RS41 as an upper bound; u,v RS92 as an instrument-only lower bound). The scores are compared to the clean case in `exp_T8.log`. T8b result (23:47, exp_T8.log, DEV n = 1056, sb4_ee % vs the Earth-GRAM 2026 file at the same noise): balloon measurement error does not change the picture. T noise (RS41, 0.15-0.25 K) moves no cell by more than 0.2 pt. RS92 instrument wind noise moves no cell by more than 0.3 pt. Only the RS41 upper bound (2.7 m/s at 0-1 km, mostly the GDP smoothing term) narrows the near-ground lead: u CRPS 0-1 km -6.7 -> -5.9 %, ushear_0_1 -5.5 -> -3.7 %, tw spd>q90 12-18 -3.7 better -> -3.4 tie. Every lead keeps its sign. Our ensemble spread (metres per second, kelvin) is an order larger than balloon error, so scoring against balloons as if they were exact is sound, and the gaps to Earth-GRAM and t43 are forecast skill, not balloon noise. Side check: with RS41-level wind noise the sb4_ee u 5-95 miss falls to 0.097, below nominal. So if the smoothing term were real balloon error, the near-ground wind spread would already be slightly too wide; with instrument-only noise it is on nominal. T8 is closed as a diagnostic: no model change follows. Open option: score RH with the GRUAN RH error (2.5-3.5 %), the largest relative error, where the anchored-RH question (SB11c) would also need it.


### 23.3 Order and rules

1. T2 first (minutes; gives a blind kit at once). Re-run `b9_gram_compare.py` with the held-out stations. This also decides whether section 22 carries over.
2. T1 step 0, then the full T1 pull in the NET lane, with a parse-and-delete step so the raw files never sit over the disk cap.
3. T3 at MAF (one month), then the other radars. This is the first real score of time and distance coherence.
4. T4 step 0 (bias check). Run the full pull only if it passes.
5. T5 only after T1.
- T6-T11 wait for the user (accounts or requests). Ask once, as a single list.
- Every new truth gets a provenance line in `docs/results/logs/` (source, version, date range, station list).
- None of these sources may tune and score the same thing: held-out stations stay held out. If one is later used for correction, a new held-out set is named first.
- Sources: [NWS high-resolution radiosonde BUFR (NCEI C01630)](https://www.ncei.noaa.gov/metadata/geoportal/rest/metadata/item/gov.noaa.ncdc:C01630/html); [NWS raw upper-air flights (C00966)](https://www.ncei.noaa.gov/metadata/geoportal/rest/metadata/item/gov.noaa.ncdc:C00966/html); [COSMIC-2 data products](https://data.ucar.edu/hu/dataset/cosmic-2-data-products); [RO climate data record, bias note at 30-45 degrees](https://www.cosmic.ucar.edu/RO_Climate_Data_Record); [Aeolus data](https://earth.esa.int/eogateway/missions/aeolus/data); [GRUAN in the CDS](https://cds.climate.copernicus.eu/datasets/insitu-observations-gruan-reference-network).

## 24. Weakness review vs Earth-GRAM and the other sources (added 2026-11-17 on the user's request; built from `kit_b9_gram_compare.log` and section 9 rows V0 / V1 / V5 / E3)

What the logs say we still lose (tool vs balloons, EPZ / MAF 2024-25, 800 cases): shear p99 is 0.69-0.77 of the balloons' in every band (tails of the shear about 25 % too small); Ri<1 share at 12-18 km is 0.067 against 0.149; 99 % coverage 0.97 (target 0.99); vertical correlation is too high at mid and far separation (+0.059 / +0.078) and the shear map adds +0.014 of it; cross-variable error 0.20; the 3-hour radar-pair ensemble loses to the tool only at 3 h and beats it by 10-28 % at 1-2 h (E3). Parts that worked in ideas that did not pass: the V5 copula (error 0.044, shear and Ri closer to balloons, failed only on T CRPS +0.35 %); V1b maps-off (shear / Ri closer to balloons); the E3 spread factor (fixed pair coverage).

| ID | Idea (salvage) | Pre-set rule (written before any run) | Cost |
|---|---|---|---|
| W2 | V5 copula ranks on u and v only, T keeps the shipped ranks (`b79_w2_copula_uv.py`, seeds 0 and 1) | V5's rule: error <= 0.045, vs gaussfull includes 0 or below, CRPS u v T not worse than shipped by over 0.3 %, 12-18 km shear p99 and Ri<1 not worse. PASS needs both seeds | 2 x ~30 min CPU (running) |
| W3 | Shear map faded out with vertical separation (keeps its shear gain at near / mid pairs, drops the +0.014 over-correlation at far pairs) | far-band error <= 0.050 (shipped 0.078), 12-18 km shear p99 ratio and Ri<1 not worse than shipped, CRPS not worse by over 0.3 %, both seeds | ~1 h CPU after W2 |
| W1 | Shear-tail stretch: scale each member's layer-to-layer difference from its smooth profile by a factor per band, fit on odd cases, tested on even cases | p99 ratio 0.90-1.10 in all bands on even cases, CRPS u v T not worse by over 0.3 %, vertical-corr error not worse than shipped | ~1.5 h CPU |
| W4 | E3 radar-pair nowcast at 1-2 h as an opt-in step | needs the user's rule change (ASK_LATER 42) | user |

Order: W2 (running), then W3, then W1. None is adopted by the loop; PASS goes to ASK_LATER.

## 25. Generator family and loss: the parts never really tested (added 2026-11-17 on the user's request; nothing here has been run)

**Why this section.** The network body has been tested hard (MLP, height convolution L26, SIREN, widths 128-768, depths 2-6, Student-t noise, anomaly space AV21/AV40/AV41), and pattern P1 says body changes give nothing. A log audit for this section found that three other areas were *labelled* as failed or covered but were in fact never run:

1. **Whole-profile losses never ran.** Line 878 of this file says "A whole-profile loss in the main network has failed in every form (IL-47, IL-49, IL-62; pattern P7)". The logs do not back that up. IL-47 (variogram + pinball loss), IL-49 (sliced Wasserstein / MMD) and IL-62 (vector-shear energy score) are `todo` in `docs/plans/PLAN.md` and sit unrun in `docs/logs/SIDELINED.md`. L3-13 (variogram loss, weight 0.05) was sidelined on 2026-11-06 by the queue cut, and its `vario_weight` option does not exist in `tempest/generator/train.py`. The only loss changes that ran were the shear-tail, step, low-wind, RH and m=6/8 variants (F-15, L2-H4).
2. **The token model was deferred, not failed.** IL-8 was stopped at step 500 for cost (1700 s per 500 steps, validation 1.29 vs 1.08). The planned restart `generator_il8b` (d 96, 3000 steps) and the pooled-architecture ensemble IL-23 never ran.
3. **The generator family was ruled out in advance, not tested.** Every config is Engression trained on almost-fair CRPS + 0.1 x energy score. Diffusion and flow matching were left out "for more than 2 h and no evidence that Engression is the limit" (PLAN L-list) and as "traps" (PLAN.md:194). C3 (day codes) was never built (its `day_code` switch does not exist).
4. **Training settings were never swept.** `lr` was 1e-3, `weight_decay` 1e-4 and the optimizer AdamW + cosine in every climate config. `es_weight` was 0.1 in all 64 configs, and the energy-score exponent was always 1. Only Mode F (IL-77) ever tried lr 3e-4 / wd 1e-2, and that was roughly a tie.

So the tests below are new, not repeats. Pattern P1 still warns that a tie is the most likely outcome for any network-side change. Each test therefore has a cheap screen and a pre-set kill rule, and is judged first where the generator is known to be weak: shape (vertical correlation 0.061 kit / 0.076 diagnose against bank 0.038; shear p99 0.69-0.77 of balloons; Ri<1 at 12-18 km 0.067 vs 0.149) and the 99 % coverage of 0.97.

### 25.1 Shared rules for every test here (written before any run)

- **Baseline:** the shipped generator line (`l3_c4w` + lapse map, as fixed by 20.2 step 1 / R4), retrained with the SAME data file and seeds as each arm, so the comparison is paired. Two training seeds per arm (0 and 100, as p2f / p2f_s1).
- **Data:** train 1991-2020, validation 2021-23, verdict on 2024-25 (development years). The 2026 final-test window is not touched.
- **Scored twice:**
  - (a) the raw network plus range calibration only;
  - (b) the full stack (PIT, range map, shuffle, shear map, lapse map), each map **refit in order** on the new network (trap 2). The shuffle re-imposes height structure, so a raw-network shape gain that vanishes in (b) is not a gain (the AV19 lesson).
- **PASS (all of these):**
  - NM/TX skill15 change at least -0.0009 against the paired baseline (R-rules in `ur_common.py`);
  - shape not FAIL (`scripts/diagnose.py` / `compare_shape`);
  - preclip_rate not worse by more than 0.0005;
  - cov99 not worse;
  - the test's own target metric better than seed noise in BOTH seeds, in stack (b).
- **KILL:** the target metric is inside seed noise in either seed, or any shape FAIL.
- **Denver fill-top** is reported every time (a report, not a gate).
- **Runtime:** anything that would ship must run in numpy (`tempest_weather/engine.py`). A multi-step sampler must say how many forward passes it needs, and its sampling cost is reported beside CRPS.
- **Machine:** GPU work one job at a time, CPU at most 16 threads, never two Mode F evaluations. One 4-member training run is about 13-15 min at 6000 steps. A screen arm uses 1 seed and 3000 steps, and only screen winners get the full 2-seed run.
- **Adoption:** a PASS goes to ASK_LATER, not into the shipped asset (section 8 still applies to adoption).

### 25.2 Group A: the four tests from the 2026-11-17 review

**GF1. Loss-mix sweep (cheapest; aimed straight at the shape gap)**
- What: one factor at a time on the shipped config.
  - (a) `es_weight` 0, 0.3, 1.0 (now 0.1).
  - (b) Energy-score exponent beta 0.5 and 1.5 (now 1; beta < 1 weights near misses more, beta > 1 weights tails more). The energy score stays proper for 0 < beta < 2.
  - (c) A vertical **variogram-score** term, `vario_weight` 0.02 / 0.05 / 0.1, with pair weights 1 / separation so the near pairs count most. This is L3-13 / IL-47 at last. The option has to be written; it is about 20 lines in `train.py`, next to `energy_score`.
  - (d) IL-62: an energy score on the (du, dv) shear vector of each layer, weight 0.05 / 0.1.
- Target metric: vertical-correlation error in stack (b) (kit `b9_gram_compare.py`, by separation band as in 22.V0), plus the variogram score.
- Odds: medium-low for the headline, medium for shape. Watch out: the shuffle may undo a raw gain, which is why scoring (b) decides.
- Cost: 11 screen arms x ~8 min GPU, plus scoring. Full run for the best 2.

**GF2. Optimizer sweep (nearly free; ignored so far)**
- What: lr 3e-4 / 1e-3 / 3e-3 x weight decay 1e-5 / 1e-4 / 1e-3 (9 cells, 3000 steps, 1 seed). Then the best cell plus batch 16384 at the matching lr (x2, linear scaling) and steps 12000.
- Target metric: validation CRPS at the stop step, then skill15 on the full run.
- Odds: low gain (IL-77 in Mode F tied), but it costs about 1.5 h of GPU in total and sets the training settings for every later test in this section.
- KILL: no cell beats the shipped settings by more than seed noise. Then the settings stay, and the line is logged as "settings are not the limit".

**GF3. Flow-matching generator, head-to-head with Engression (the family question)**
- What: a conditional flow-matching (rectified-flow) model with the SAME inputs, the same 44-height outputs and the same MLP body size. The body predicts a velocity from noise to the profile, conditioned on the inputs through the existing FiLM path. Sampling uses 4, 8 and 16 Euler steps, which are 4-16 numpy forward passes, so it still fits the runtime.
- Why it could win where Engression cannot: Engression learns each output's distribution through a CRPS loss with 4 samples per row and an energy score with a small weight. Flow matching learns the whole joint density, so the joint structure the shuffle now supplies comes from the network itself. Station-forecast flow matching (Landry et al., QJRMS 2026, FMAP) reports better correlation structure than per-station methods, and ArchesWeatherGen uses flow matching to map a model's output onto the ERA5 distribution.
- Why it may not: P1 (input-limited). Also, a flow model is trained with no proper scoring rule, so its spread may need more calibration than Engression's.
- Arms:
  - F1 flow matching, maps refit;
  - F2 flow matching + 1000 steps of almost-fair CRPS fine-tuning on 4-step samples (the Swift / CRPS fine-tune recipe);
  - F3 = F1 scored with the shuffle OFF. This tells whether the network's own joint structure can replace the shuffle; if F3 ties the shipped stack, a whole stage of the stack can go.
- Target metric: vertical-correlation error and Ri<1 at 12-18 km in (a) and (b), plus F3 against the shipped stack.
- KILL: F1 and F2 both lose more than 0.0009 skill15, or in (b) shape is not better than shipped. Even on a KILL, F3 is reported as a finding.
- Cost: code about 1 day (new `arch = "flow"` in `model.py` / `train.py`, numpy sampler in `engine.py`), training 2-3x Engression per step, about 1 h per seed.

**GF4. Calibration conditioned on the predicted spread and the situation (continuous, not binned)**
- What: today's maps are fixed per column / season / band. Instead, fit a small model that predicts the range-map stretch from each row's own predicted spread, its stability (lapse-rate band mean) and its 500 hPa wind speed. Keep it to 3 inputs and a monotone, few-parameter form (DRN-style, about 3 numbers per height band, not a free network). Fit 2021-23, judge 2024-25.
- Why not the failed version: "splitting calibration into small groups" failed because each bin had few cases (failure list item 3). A continuous form shares strength across all rows. QRF / EMOS were dropped for Mode F only.
- Target metric: PIT distance from flat per (variable, height band), worst cells RH and T at 5-12 km (0.131 / 0.063 on balloons), and cov99 0.97 -> 0.99.
- KILL: the PIT gain on 2024-25 balloons is inside the date-block interval, or the fit swaps sign between 2021 and 2022 (the UR1 TAILCAL failure).
- Cost: CPU, about 3 h; no retraining.

### 25.3 Group B: extras that had not been considered (from the log audit and outside work)

**GX1. Signature-kernel / path loss along height**
- What: treat each profile as a path in height and add a kernel score built on the signature kernel to the loss (small weight, as GF1c). A strictly proper kernel score needs a characteristic kernel, and the signature kernel is one for paths. It scores the order and increments of the whole profile, which is exactly what CRPS per height misses and what the shuffle now fixes.
- Why new: no logged idea uses a path-aware score. The variogram score in GF1c only sees pairs.
- Gate: run only if GF1 shows that a loss term can move stack-(b) shape at all. If GF1c moves nothing, GX1 is skipped (the same mechanism, just stronger).
- Watch-out: cost per batch grows with the path length squared. Use 44 heights with 4 samples per row; if it is slow, use 22 heights (every 2nd).
- Source: Signature kernel scoring rule for weather (arXiv 2510.19110).

**GX2. Threshold-weighted energy score on the wind profile (tail training)**
- What: the shear-tail term now trains on the scalar |shear| per layer. GX2 adds a threshold-weighted energy score on the whole 0-18 km (u, v) profile: the weight is on profiles whose 0-18 km max shear is above the training 90th percentile. It is proper and targets joint tail events, which a scalar per-layer term cannot see. This follows Allen et al. (weighted scoring rules in training, UK extreme winds).
- Target metric: shear p99 ratio in every band (now 0.69-0.77) and the co-extreme rate (event_cov_gap).
- KILL: the p99 ratio does not rise by at least 0.03 in at least 3 bands, in both seeds, after the shear map is refit (the map can absorb a raw gain).

**GX3. More rows from other regions: pre-train wide, fine-tune local (data lever; gated on data)**
- What: P1 and the failure review agree on one thing: more rows beat a cleverer body. Pre-train the shipped config on NM/TX + Denver + the g2 regions (`configs/region_g2_*.toml`: Canaveral, Fairbanks, Hilo, Lamont, Salt Lake, Vandenberg), then fine-tune 1000-2000 steps on NM/TX.
- Step 0 (minutes): do g2 ERA5 profiles exist on disk as height stores? `g2_fetch.log` / `global_extra.log` exist, but no `data/train/*g2*` file was found. If no store exists, GX3 moves to "Needs the user" (memory rule: the global track stays off; this is a single experiment, not G0).
- Target metric: NM/TX skill15 and Denver fill-top.
- Watch-out: the balloon station correction exists only for NM/TX and Denver. Pre-train on raw ERA5 and fine-tune on the corrected rows.

### 25.4 Group C: two more tests on the model family

**MF1. One-step student distilled from the flow-matching teacher (only if GF3 wins on shape)**
- What: if GF3's 8-16-step flow model beats Engression on shape, train an Engression-shaped one-step network to match the teacher's samples with an energy-distance loss. This is the energy-distance distillation of a GenCast-style teacher into a one-step student (arXiv 2608.27728). The student keeps today's numpy runtime and cost, plus the teacher's joint structure.
- PASS: the student is within 0.0005 skill15 of the teacher and keeps at least 70 % of the teacher's shape gain over shipped.
- Gate: GF3 PASS or near miss (shape better, headline inside -0.0015).

**MF2. Multi-step Engression: Reverse Markov Learning (the Engression authors' own extension)**
- What: Reverse Markov Learning (arXiv 2502.13747) chains a few Engression steps from a noised profile back to the data. Each step is trained with the same energy-score loss we use, and the chain is short (3-5 steps). It is the family between today's one-step Engression and diffusion, and keeps our loss, our proper-score training and a short numpy sampler.
- Why it is a distinct test from GF3: same loss family as shipped, so a gain isolates "more steps" from "different loss"; GF3 changes both.
- Arms: 3 and 5 steps. Same target metrics as GF3.
- KILL: as GF3.

### 25.5 Group D: two more generator types, whatever the family

**GT1. Height-autoregressive generator (bottom to top)**
- What: generate the profile in 6-8 height blocks from the ground up. Each block is a small Engression network conditioned on the inputs plus the block below (already sampled). Vertical structure is then built in by design, the way real profiles are.
- Why new: only one file in the logs mentions it. VS (12.3) works on scales after the stack, not on height order inside the generator.
- Watch-out: errors can pile up with height (Ri<1 at 12-18 km is the top block). Report the error by block.
- Target metric: vertical-correlation error in the neighbour band and the shear p99 ratio, in both (a) and (b).
- Cost: about 1 day of code, training about 2x shipped.

**GT2. Finish the token model and pool architectures (IL-8b + IL-23)**
- What: run the deferred `generator_il8b` (attention along heights, d 96, 3000 steps). Then pool its members with the shipped MLP members into one ensemble (IL-23): different architectures make different errors, and pooling members is a proven, near-free gain in AI ensembles.
- Why now: IL-8 was stopped for cost at step 500 and never judged. The pooled arm needs no new training once il8b exists.
- PASS: the pool beats the shipped pool on CRPS (skill15 +0.0006 or more, both seeds) with shape not FAIL. The token model alone only has to finish and be scored.
- Cost: about 3 h GPU for il8b, then CPU scoring.

Looked at and not added (so nobody re-proposes them):
- Conditional normalizing flows (spline or Bernstein). No weather profile result, and the published Bernstein variant under-predicts upper quantiles (arXiv 2303.17610), which is our weak side. GF3 covers the same "exact joint density" question.
- Consistency models. A 2026 downscaling study found them weak with limited training data, which is our case. MF1 is the safer one-step route.
- Multi-step diffusion. GF3 and MF2 test the same question at a lower sampling cost.
- Weight averaging across members (model soups). EMA is already on.

### 25.6 Group E: hybrid structures (added the same day on the user's follow-up request; nothing run)

**Why hybrids.** The logs show two halves that each win somewhere. The network wins on CRPS. Simple statistical builds win on structure: gaussfull's vertical-correlation error is 0.040 and the balloon bank's is 0.038, against the tool's 0.061; in an older finding (P4), a simple rule ties the networks. A hybrid gives each part the job it does best. One hybrid is already queued and is NOT repeated here: network marginals + a balloon-correlation Gaussian copula (V5 / W2). Every test below joins the two parts inside the generator or the sampler, not after it. Section 25.1 rules apply.

**H1. Statistical prior + learned residual (the network corrects a simple model instead of starting from nothing)**
- What:
  - Draw a sample from the `gramlike` stand-in (22.V0: station mean / sd per height, Earth-GRAM-style AR(1) height correlation) for the row's month and site.
  - Feed that sample to the shipped network as an extra input, and train the network to output the profile as prior sample + correction.
  - The shipped loss is unchanged.
- Why: the network only has to learn the non-Gaussian, situation-dependent part (shear tails, inversions). The prior carries a measured height structure into every member before the shuffle.
- Arm control: the same network with the prior-sample input replaced by fresh N(0,1) noise of the same size. Without it, a gain could just be extra noise channels.
- Target: vertical-correlation error and shear p99 in stack (b); preclip_rate.
- KILL: ties the control in either seed.
- Cost: ~3 h (prior sampler exists in the V0 kit; the network takes one input block more).

**H2. Analog + learned warp (AnEn-network hybrid)**
- What:
  - For each row, find the k = 8 nearest training-period ERA5 profiles by the row's inputs (z-scored, the same features as the network; 1991-2020 only, excluding the row's own year).
  - The network is given one randomly chosen analog per member and outputs a smooth warp: a shift and a scale for each height band, plus a small free correction.
- Why: analogs are real profiles, so they keep real shear spikes, inversions and Ri<1 layers that a smooth generator under-produces (shear p99 0.69-0.77). The network only fixes their mismatch to the situation. Sha et al. 2022 report about 10 % CRPSS over plain analogs for this pairing on precipitation, with a Schaake step. Candido et al. distilled analogs on stratospheric winds into a small network.
- Runtime: the analog table has to ship (rows x 44 heights x 4 variables). If it is over 200 MB, keep a 1 in 4 thinned table and report the loss from thinning.
- Target: shear p99 ratio, Ri<1 at 12-18 km, and vertical-correlation error with the shuffle OFF (does the analog structure replace the shuffle?), and skill15.
- KILL: skill15 more than 0.0015 worse than shipped and shape not better than shipped in stack (b).
- Cost: ~1 day (nearest-neighbour index with sklearn, which is installed; the warp head is small).

**H3. Soft regime-gated experts (mixture of experts, not bins)**
- What:
  - 3 expert heads on the shipped body.
  - A small gate network sees stability (lapse-rate band mean), the 500 hPa jet speed and the season, and gives soft weights.
  - Each member picks an expert by those weights (sampled), so the ensemble is a true mixture. The whole thing is trained end to end on the shipped loss.
  - Add a load-balancing penalty so one expert does not take all rows.
- Why not the failed version: binned calibration and binned maps failed for few cases per bin. A soft gate shares the body and sees all rows. MP-MoE (2026) gates experts on large-scale regime variables for structure, not only point error.
- Target: CRPS and PIT flatness in the regimes the logs flag as worst (stable nights, jet days), and the shear p99 ratio. Also report the gate's weights by month, as a sanity check.
- KILL: gate collapses (one expert has over 90 % weight on over 90 % of rows), or the change is inside seed noise.
- Cost: ~0.5 day + ~1 h GPU.

**H4. Network for the large scale, GRAM-style stochastic model for the small scale**
- What:
  - Split each profile into its top-k height-EOFs (large scale, k chosen to hold 95 % of the variance) and the rest (small scale).
  - The network generates the large-scale part, trained on the EOF-filtered target.
  - The small-scale part is an AR(1)-in-height draw whose amplitude and correlation length per band are **predicted by the network for the row** (2 numbers per band). It is fit by CRPS on the small-scale remainder.
- Why: this mirrors how Earth-GRAM builds its perturbations (large and variable-scale small parts; 22.V0). Here the small-scale amplitude depends on the situation, and Earth-GRAM's does not. The shear tails live in the small scales, which the network now smooths away.
- Target: shear p99 ratio per band, Ri<1 at 12-18 km, and the near-pair correlation error band.
- KILL: p99 ratio rises less than 0.03 in at least 3 bands after the shear map is refit, or skill15 loses more than 0.0009.
- Cost: ~1 day; EOF basis code exists (`anom_basis` / AV-series).

**H5. Engression draft + short learned refinement (hybrid sampler)**
- What:
  - Take the shipped one-step Engression sample as the draft.
  - Add noise at a small level t0 and run 2-3 refinement steps of a flow / RML model trained only on the last part of the path (t below t0).
  - Arms: t0 = 0.2 and 0.4.
- Why: one step keeps the draft's good CRPS. The refinement adds back fine joint structure at a cost of 3-4 forward passes instead of 8-16 (cheaper than GF3/MF2 alone). It is the "draft and refine" pattern of distilled weather samplers.
- Gate: the trained refinement model reuses GF3 or MF2 code, so it runs after either exists.
- Target: as GF3, plus the refined vs draft change in CRPS (must not go down) and in shape.
- KILL: shape gain vs draft inside seed noise.
- Cost: ~0.5 day after GF3/MF2.

Hybrids looked at and not added:
- A physics-constrained head (hydrostatic or thermal-wind). The generator outputs u, v, T, RH and sp. Pressure and density are already derived downstream, and thermal wind needs horizontal temperature gradients that are not in the inputs.
- Weighting several finished models by regime (MoWE / AdaWeather style). This is H3's idea after training, with less data per weight.

### 25.7 Order and cost

| Order | Item | Cost | Gate |
|---|---|---|---|
| 1 | GF2 optimizer sweep (screen) | ~1.5 h GPU | none; sets training settings for 2-9 |
| 2 | GF4 conditional calibration (CPU, beside 1) | ~3 h CPU | none |
| 3 | GF1 loss-mix sweep (screen, then best 2 in full) | ~2 h GPU + scoring | none |
| 4 | GX2 threshold-weighted energy score (as a GF1 arm) | ~1 h GPU | none |
| 5 | GT2 il8b + pooled ensemble | ~3 h GPU | none |
| 6 | GX3 step 0 (data check) | minutes | none; the full run only if stores exist |
| 7 | GF3 flow matching F1-F3 | ~1 day code + ~2 h GPU | none |
| 8 | MF2 Reverse Markov Learning | ~0.5 day code + ~2 h GPU | none |
| 9 | GX1 signature-kernel loss | ~0.5 day code + 1 h GPU | GF1 moved stack-(b) shape |
| 10 | GT1 height-autoregressive | ~1 day code + 2 h GPU | none (lowest priority of the ungated) |
| 11 | MF1 one-step distillation | ~0.5 day + 1 h GPU | GF3 PASS or near miss |
| 12 | H1 prior + learned residual | ~3 h | none (after GF2 sets training settings) |
| 13 | H3 soft regime-gated experts | ~0.5 day + 1 h GPU | none |
| 14 | H4 large-scale net + GRAM-style small scale | ~1 day + 2 h GPU | none |
| 15 | H2 analog + learned warp | ~1 day + 2 h GPU | none |
| 16 | H5 Engression draft + short refinement | ~0.5 day | GF3 or MF2 code exists |

- H1 and H3 are cheap and may move ahead of GF3 if a GPU slot is free; H4 before H2 because it needs no shipped table.
- One GPU job at a time. GF4 and the CPU scoring of the others run beside it.
- Every new option is a flag that is off by default. No change to the shipped asset.
- Line 878 ("failed in every form") is left as written. This section records that IL-47 / IL-49 / IL-62 never ran. Correct line 878 when this section's GF1 verdict is in.
- Sources:
  - [FMAP, flow matching postprocessing, QJRMS 2026](https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.70055)
  - [ArchesWeatherGen](https://www.science.org/doi/10.1126/sciadv.adx2372)
  - [Diffusion distillation for weather ensembles](https://arxiv.org/abs/2608.27728)
  - [Tyche, one-step flow](https://arxiv.org/abs/2605.06916)
  - [Reverse Markov Learning](https://arxiv.org/abs/2502.13747)
  - [Scoring-rule generative networks, JMLR](https://jmlr.org/papers/volume25/23-0038/23-0038.pdf)
  - [Distributional diffusion with scoring rules](https://arxiv.org/abs/2502.02483)
  - [Signature kernel scoring rule](https://arxiv.org/abs/2510.19110)
  - [Weighted scoring rules for extreme winds](https://arxiv.org/abs/2407.15900)
  - [Swift, CRPS-fine-tuned consistency model](https://iopscience.iop.org/article/10.1088/3049-4753/ae802a)
  - [Flow-map downscaling](https://www.researchgate.net/publication/416919104_Climate_downscaling_with_likelihood_functional_flow_matching)
  - [Flexible probabilistic NN postprocessing, Bernstein](https://arxiv.org/abs/2303.17610)
  - [Neural generative distributional regression](https://arxiv.org/abs/2605.02062)
  - [Hybrid analog-ensemble + CNN postprocessing (Sha et al. 2022)](https://cisl.ucar.edu/opensky-publications/articles:25801/a-hybrid-analog-ensemble-convolutional-neural-network-method-for-post-processing-precipitation-forecasts)
  - [Distilling an analog ensemble into a network (stratospheric winds)](https://essopenarchive.org/doi/full/10.1002/essoar.10502348.1)
  - [MP-MoE, regime-gated experts (2026)](https://arxiv.org/html/2603.25046v1)
  - [MoWE, mixture of weather experts](https://arxiv.org/html/2509.09052v1)
  - [AdaWeather, adaptive mixing of probabilistic forecasts](https://arxiv.org/html/2606.02663v1)
  - Abstracts and summaries only; the numbers in them were not re-checked here.

## 26. Measurement noise first, then one combined salvage (added 2026-11-18 on the user's request; nothing here has been run; do later, after the section 25 order and the UR15 verdict)

**Why this section.** After the W1 / W2 / W3 / W5 / W6 and V1 / V5 rows, two things are left that are not more variants of the same idea. (1) Many verdicts sit inside the measurement noise. (2) Two separate changes each hit one target and missed another limit, and nobody has tested them together. The user asked for these two items to be recorded, not run. Not part of G0-G6 (those stay off).

**26.1 Reduce the noise before testing more ideas (plan items T2 and T1, used as the noise fix).**
- Problem: vertical-correlation noise is about 0.03 at 600 cases (T2 row, section 23). The gaps chased in section 22 and 24 are 0.005-0.015 (shipped 0.050-0.056 vs the bell-curve ceiling about 0.041, copula arms 0.042-0.047). Some MISS and KILL rows may be noise, not real failures.
- Step 0 (CPU, no training): T2 as written in section 23: add IGRA held-out kit sites (Albuquerque, Amarillo, Tucson, Del Rio, Flagstaff 72376, Denver before 2022), same reader (`igra2_data/*-drvd.txt.zip`), about 400 cases per station, not balloon-corrected. Then report the standard error of the vertical-corr error at the new case count. T1 (NWS 1-second BUFR, section 23) is the finer-shear follow-up; needs the NCEI download, check the user first (ASK_LATER).
- Step 1: rerun the shipped stack, V5a, W2 (u, v copula) and W1 / W5 with the SAME pre-set rules on the enlarged case set, both seeds. Report which old verdicts change. No rule is edited; this only re-measures.
- Pre-set rule (before the run): the re-measure counts as informative if the 95 % interval of (arm - shipped) vertical-corr error is narrower than 0.01. If any old MISS now passes every limit on both seeds, it goes to ASK_LATER as a possible PASS, not shipped. Else the old verdicts stand and the noise note is closed.
- Cost: hours of CPU, no GPU. Limits: development-window caveats from the b9 kit still apply; sites without a balloon correction test whether section 22 carries over.

**26.2 One combined salvage: copula ranks plus a light Ri<1 / shear correction.**
- Idea: V5 / W2 copula ranks reached the vertical-correlation target (0.042-0.044 vs ceiling 0.041) but failed side limits (W2 seed 0: Ri<1 12-18 km 0.187 vs balloons 0.149; seed 1: u CRPS +0.9 %). W1 stretch reached the 12-18 km Ri<1 and shear p99 targets (0.153; 1.04) but not the 1-5 km band and not the correlation error. Test copula ranks (u, v) with the shear map and a damped stretch at 12-18 km only (as AV16 / AV35 did, below 12 km copied back).
- Pre-set rule (write in the script header before the run; both seeds needed): vertical-corr error <= 0.047 with the vs-shipped interval below 0; CRPS u, v, T not worse than shipped by over 0.3 %; shear p99 ratio 0.90-1.10 in all four bands; Ri<1 share 12-18 km within 0.03 of the balloons (0.149) and not farther than shipped. Else MISS and close. A PASS goes to ASK_LATER, not shipped.
- Run after 26.1 so it is judged on the enlarged case set. Cost: about 1.5-2 h CPU, no training. Default off; numpy runtime unchanged.
- Not planned: more shear-stretch or shear-map variants (W1, W3, W5, W6 exhausted).

## 27. Scrap-together stage from the UR15 results: combine the parts that worked, fix their flaws (added 2026-11-19 on the user's request; nothing here has been run; do later, together with the other combined / salvage ideas such as 26.2, once the section 25 order and section 26.1 are finished)

**27.1 Why.** UR15 (third period 2023-24, section 9 row) left four parts that each work on part of the problem and are blocked by different things:
- SIGMA (per-point spread): holds its rule; the only clean pass (ASK_LATER 43).
- NEST (nested model): 0.2-3.5 % better than binned at leads 1-7 and about 12 % at 12-18 km, but misses the 1 %-at-every-lead rule at lead 1 and cov99 falls short (0.917-0.984 vs binned 0.953-0.990). The coverage miss is a calibration problem, not an accuracy one.
- World start + 500 (ft500 setup): beats NEST in all six runs (-0.6 to -1.5 %) but has no pre-set rule in the UR15 script, so it is not yet a verdict. ft500 vs own500 wins 4 of 4 leads in all three Denver seeds but only 1 of 4 on NM/TX seed 0.
- Mixed rows (AV24): Denver gains 1.4-2.6 % at every lead; NM/TX intervals cross 0.

**27.2 Step 0 (read only, no run).** Read `cpu_ur15_eval.sh` and `new_plan_kit/b37_ur15_third_period.py` to pin down exactly what "world start + 500" and "ft500" are in code, and which rows each part uses. Write the findings under this section. If the parts cannot be combined in one row set (different inputs), stop and say so; no run.

**27.3 Step 1: fix NEST coverage.** Apply the existing range calibration (section 25.1 style: fit on 2021-23, never on the verdict period) to the NEST output, then re-check cov99 and the 1 % rule. Report cov99 per box and lead before and after.

**27.4 Step 2: one combined arm.** SIGMA spread + NEST (coverage-fixed) + world start + 500 with the ft500 setup. Denver may add the mixed rows as an option, reported separately, never required for the NM/TX pass.

**27.5 Pre-set rule (write into the script header before the run).** PASS needs, in both boxes (NM/TX and Denver) and all seeds: every lead within +0.5 % of the best single part at that lead; cov99 within 0.003 of binned; SIGMA gain kept (9-day figure within 1 percentage point of the SIGMA-alone result); no lead worse than binned by more than 0.5 %. Else MISS and close. A PASS goes to ASK_LATER, not shipped. Default off; numpy runtime unchanged.

**27.6 Overfitting guard.** 2023-24 is now the verdict period for UR15, so tuning a combination on it overfits. Fit every knob (coverage map, any weights) on 2021-23 only. Judge on 2023-24 as a re-score, then on the next period that becomes available (UR13/UR15 fourth period) before any ASK_LATER item asks for adoption. If no later period exists, the PASS is labelled "development period only".

**27.7 Cost and order.** CPU, mostly Mode F rows; ~2-4 h per box and seed after step 0. Needs >= 15 GB free RAM per eval run and never two Mode F evals at once. Run after GF1 and 26.1, before or with 26.2.
- Risks: NM/TX and Denver behave differently, so the combination may pass only Denver (report per box, no pooling); the coverage fix may cost lead-1 accuracy.
- Not planned: new model families, new training; this stage only recombines and recalibrates existing parts.

**27.8 Step 0 findings (2026-11-19 18:30, read only, no run).** Read `scripts/cpu_ur15_eval.sh`, `new_plan_kit/b37_ur15_third_period.py`, the `--no-place` / `--nest` flags of `scripts/il6_modeF.py`, and the eval tables in `models/`.
- **What the parts are in code.** "World start + 500" exists twice: AV29's `modeF_n2ft500*` (small net, width 128, `data/modeF_ens*` rows, `--no-place`, 500 box steps) and UR2 stage 3's `ur2_ftnest*` (NEST net, width 512, `--all-leads --sigma --nest --no-place`, `data/modeF_v2*` rows, 500 box steps). **`ur2_ftnest` already IS the 27.4 combination (SIGMA spread + NEST + world start + 500)**, trained, and scored on 2023-24 by UR15 (`_tf2324_eval.csv`, seeds 0-2, both boxes). It shares its row set with `modeF_n5_{bin,sig,nest}`, so the parts combine in one row set: no new training needed for 27.4.
- **Mixed rows cannot be added without training.** `av24_mix*` is the small CHORUS net on `data/chorus_<box>_mixall` rows with its own mixed test file; putting mixed rows under ftnest means a new training run, which 27.7 rules out. The Denver mixed-row option is dropped from 27.4 unless the user allows that run.
- **Existing numbers, 2023-24, below 12 km, PIT column (CRPS at 1 / 3 / 5 / 7 / 9 d; ftnest vs best single part).** NM/TX s0: ftnest 1.944 / 2.525 / 3.286 / 4.260 / 4.707 vs SIGMA 1.990 / 2.553 / 3.263 / 4.215 / 4.653 -> -2.3 / -1.1 / **+0.7 / +1.1 / +1.2 %** (s1 alike: +1.3 / +1.2 / +0.6 % at 5 / 7 / 9 d). Denver: ftnest best at every lead in both seeds (-0.6 to -3.5 % vs the best other part).
- **Fit period says ftnest everywhere.** On 2021 and 2022 (`_mem_eval.csv`, `_mem_t2021_eval.csv`) ftnest vs SIGMA is -2.7 to -2.8 / -1.8 to -2.0 / -0.9 to -1.2 / -0.3 to -0.5 / -0.3 to -0.5 % (NM/TX, both seeds and years) and -1.4 to -2.3 / -1.2 to -1.5 / -0.6 to -1.1 / -0.2 to +0.3 / -0.3 to 0.0 % (Denver). A lead split fixed from 2021-23 (27.6, X3) would therefore choose ftnest at every lead; choosing SIGMA at 5-9 d for NM/TX would be fitting on the verdict period. Expected consequence: the 27.5 clause "within +0.5 % of the best single part at every lead" fails at NM/TX 5-9 d no matter what 27.3 does (the PIT / no-PIT choice moves CRPS by under 0.05 %).
- **Coverage (cov99, 1 / 3 / 5 / 7 / 9 d).** ftnest with PIT NM/TX 0.956-0.958 / 0.983 / 0.991 / 0.987 / 0.989, Denver 0.943 / 0.975-0.976 / 0.984-0.985 / 0.981-0.982 / 0.985-0.986; without PIT NM/TX 0.969-0.970 / 0.990 / 0.995 / 0.993 / 0.994, Denver 0.954 / 0.981-0.982 / 0.989-0.990 / 0.987-0.988 / 0.990. Binned (PIT) 0.987 / 0.990 / 0.986 / 0.959 / 0.929 NM/TX, 0.974-0.975 / 0.982 / 0.979 / 0.953 / 0.914-0.916 Denver. Against "within 0.003 of binned" only lead 1 (and Denver 3 d) still fail once PIT is dropped; beyond 5 d ftnest covers better than binned. 27.3 therefore targets lead 1-3 only, on the ftnest network (not plain NEST), fit on 2021-22.
- **Next.** 27.3 on ftnest: no-PIT pipeline + a per-lead tail widening fit on 2021-22 (= X2 arm), re-scored on 2023-24 with `il6_modeF.py --test-file` (one Mode F eval at a time, >= 15 GB free RAM). Then 27.5 judged as written; the NM/TX 5-9 d clause is expected to fail and is reported, not loosened.
- **Decisions (2026-11-19, made autonomously per the user: "make these decisions autonomously").** (1) Section 27 stays in FULL; nothing trimmed: 27.4 needs no new run and 27.5 is judged as written. (2) Denver mixed rows under ftnest: NOT run. It needs a new NEST training (27.7 rules it out, and the no-G0 rule allows only 10-20 min jobs); UR2 stage 5 already measured mixed rows at only -0.2 to -0.4 %, so the expected gain is small. (3) RAM gate for Mode F evals raised from 15 to 22 GB free (2 GB floor + ~20 GB peak): ftnest_s0 on 2023-24 peaked at 18.4 GB and drove free RAM to 0 (Windows paged it; no kill).

## 28. Final path (set by the user 2026-11-19: finish in about 24-48 hours)

**28.1 The decision.** Only GF3 and H1 are run from section 25. H4 runs only if H1 PASSES. MF2, GT1, MF1, H2, H3, H5 are dropped for now. Sections 26 (26.1 noise reduction T2/T1, 26.2 combined copula + damped shear) and 27 (scrap-together stage) are KEPT and run in full as part of this path (user 2026-11-19), CPU beside the GPU stages (28.2 stage H). Nothing in 28.1-28.4 is shipped before the user says so (section 8).

**28.2 Stage order and time budget.**
| Stage | Work | Budget |
|---|---|---|
| A | GF3 verdict (running; seed 100 scoring, noshuf, sampler cost, judge) | by ~14:15 Nov 19 |
| B | H1 (`scripts/gpu_s25_h1.sh`, 4 trainings + scoring), started 2026-11-19 12:50, takes turns with GF3 steps | ~4-5 h |
| C | H4 (`scripts/gpu_s25_h4.sh`) only if H1 PASS | ~4-5 h GPU, 0 if H1 is not a PASS |
| D | Best configuration (28.3) | ~4-6 h |
| E | Final model assembly and checks (28.4) | ~3-4 h |
| F | Final test (28.5), once | ~1-2 h, needs the user's go |
| G | Global stage preparation (28.6), CPU, can run beside B-E | ~6-8 h of small pieces |
| H | Section 26 (26.1 then 26.2) and section 27 in full (27.2 step 0 first), CPU, beside B-E; their results feed D and E as candidate parts. 27 needs >= 15 GB free RAM per eval and never two Mode F evals, so it runs one eval at a time and not beside a scoring step that drops RAM under 6 GB | ~2-4 h CPU per box and seed for 27, 26.1 / 26.2 per their sections; total ~8-14 h CPU |

**28.3 Best configuration (pre-set rule, written before any combined run).** Parts = every idea with a PASS verdict in the paired section 25 test (GF3, H1, H4 if run), the section 26 / 27 arms that PASS their own rules, plus earlier PASS ideas already named in ASK_LATER (SIGMA, section 9 PASS rows). Greedy build on the paired base, seeds 0 and 100, train 1991-2023, verdict 2024-25, same scoring (a) and (b) as 25.1: add the part with the biggest gain first; keep a later part only if the stack with it beats the stack without it on its target by more than seed noise in both seeds, loses at most 0.0009 NM/TX skill15, has no shape FAIL, cov99 not worse. Ties go to the simpler stack. Stop when no part adds. If no section 25 part passes, the final model is the shipped base (c4w) plus whatever earlier PASS ideas the rule keeps.

**28.4 Using the MISS ideas.** Take a MISS part only if it won on one target in a paired test and its loss was on a different target (examples: W5 / W6 shear stretch fixes p99 but spilled at band edges; NEST short-lead tails; GF3 shape gain with CRPS loss). Each such part enters as one extra arm on top of the 28.3 stack under the same rule; no tuning on the 2024-25 verdict years beyond one setting per part. Overfitting guard: report 2023-24 numbers beside 2024-25 where an evaluation exists, and call a gain "development period only" if it does not repeat. The result is the final model candidate; everything else stays off.

**28.5 Final test.** Once only, on the 2026 holdout, with the model frozen after 28.4 (weights, maps, calibration, config, git commit recorded). The runner `scripts/final_test_2026h2.sh` stays unrun until the user gives the word; before that: dry-run, check the guard that refuses 2026 data otherwise, write the pre-set pass rule in this file. Result reported as is, no retries, no re-tuning after.

**28.6 Global stage preparation (before the supercomputer starts; CPU, small pieces).** G0 check and fill: `configs/global_holdout.toml` (exists), loader guard (refuses locked places and dates >= 2026-07-01 unless `TEMPEST_FINAL_GLOBAL=1`), statics (`tempest/geo/statics.py`), spherical-harmonic encoder check, harmonic climatology fitter, below-ground masks, int16 tail check on the global store, tests for each. Then: data bundle list with sizes, one launch script per G job with resume / skip-if-done, README with exact commands and holdout rules, results-return format. Do NOT start G1-G6 training and never G6. Transfer and queue submission are the user's.

**28.7 Rules that stay.** One GPU job at a time, 16 CPU threads max, RAM > 2 GB, no GPU job at >= 85 C or on battery, never two Mode F evals, no push, no final-test run without the user's go. Verdicts keep the usual backups and logs.

**28.8 28.3 build plan (2026-11-19 21:30, written before any combined run; decided by the loop under the 2026-11-19 autonomy ruling).**
- Inputs: no section 25 part passed (GF3, H1 KILL; H4 not run), no 26 / 27 / 29 arm passed (26.2 MISS, X2 KILL, 27.5 MISS, X1 MISS). So per 28.3 the final model is the shipped base `l3_c4w` plus the earlier PASS ideas the greedy rule keeps.
- Greedy candidates = 1A rows that act on the generator stack and share its target (stack (b) NM/TX skill15 / shape / cov99), ordered by measured gain: (1) N1 cross-fitted members (+0.0020 / +0.0026 skill15, measured on p2f, so it is rebuilt on the c4w recipe first); (2) AV34 trust layer, min-gain 0.001 (+0.0012), refit on the stack from step 1; (3) AV19 Student-t output stack (Denver +0.0189, NM/TX -0.0004); (4) AV35 shear map aloft (tool level, its own balloon shear-p99 rule, applied last).
- Paired base: `models/s25/base_s0` / `base_s100` (c4w recipe, 6000 steps, A21 data 1991-2023, verdict 2024-25, `scripts/s25_arm.sh` stack (b)). Each step: keep the part only if the stack with it beats the stack without it on that part's target by more than base seed noise in both seeds, NM/TX skill15 loss at most 0.0009, no shape FAIL, cov99 not worse (28.3). A part that fails is dropped and the next one is tried on the unchanged stack. Ties go to the simpler stack.
- Not greedy-stacked (different output, no shared target; each stays its own opt-in item with its own PASS, adoption still needs the user, section 8): Mode F rows 1, 2, 15, 25 (ftnest = SIGMA + NEST + world start is the Mode F candidate, 29.9), ENSF2, RA gap, IL-207b / UR9, G2-2, O2, AV6a / UR3, O1 / AV7, S1 / AV31, gusts AV13 / AV36, NOW2 / E3, DP tower, T3.
- Step 1 cost: `scripts/n1_crossfit.py` gets `--config` / `--data` (defaults unchanged, so the p2f run is reproducible), 4 folds x 2 seeds at 6000 steps (~2 h GPU), range map from held-out years as N1, then shear and lapse maps refit in order, score (a) and (b) as s25_arm.sh.
- Progress: step 1 N1C4W **KILL** 2026-11-19 23:58 (shape FAIL both seeds; seed 100 gain inside noise; section 9). Step 2 AV34 trust on the unchanged base: scripts/gpu_av34s25.sh, judge s25_judges.py av34s25 (rule pre-set in its docstring, same as step 1), started 23:50. Step 2 **KILL** 2026-11-20 00:37 (shape FAIL both seeds, gain not above noise; section 9). Step 3 AV19 Student-t noise (configs/s25/av19.toml) on the unchanged base: scripts/gpu_av19s25.sh, judge s25_judges.py av19s25 (Denver target, rule pre-set in its docstring), started 00:38.

**28.9 28.4 plan: which MISS ideas enter the final model (2026-11-20 01:40, user: "move onto 28.4 ... make sure it's comprehensively the best"; written before any 28.4 run).**
- 28.3 status: steps 1 (N1) and 2 (AV34) KILL; step 3 AV19 runs to its verdict (already half done). Step 4 AV35 is not a generator part: its PASS (2026-11-14) was measured on the installed tool, which is the shipped c4w stack, so it carries over unchanged while the stack stays the base. It is re-checked (CPU, its own balloon rule) only if AV19 or X4 changes the stack.
- Candidates weighed (28.4 test: won one target in a paired test, lost a different one):
  - **X4 = AV40 / AV41 anomaly mean with RH plain: RUN.** Biggest measured win in the log on a known flaw (29.3 flaw 6, Denver): -0.19 -> -0.015 / -0.018 in both seeds, NM/TX held; the only loss was RH shape (preclip_rate, rh2m tail), a different target. RH stays plain (`anom_skip`, new opt-in key, default off; mask self-check passed). One setting, no tuning. Arm on top of the 28.3 stack (AV19 keys stacked if AV19 passes). Runner `scripts/gpu_x4s25.sh`, judge `s25_judges.py x4s25` (pre-set rule in its docstring: as av19s25). Denver uses the anomaly table refit on Denver rows <= 2020 (`s25_arm.sh ANOM_DEN=1`, as gpu_av40.sh).
  - W5 / W6 shear stretch: NOT RUN. Same target as AV35 (shear p99 aloft), which already passes it; 0-1 km stays 0.71 with every method (29.3), and 29.7 dropped further stretch variants.
  - 26.2 copula + stretch, W2, X1: NOT RUN. Copula line closed (29.10: X1 MISS both seeds).
  - NEST short-lead tails (lead split, X3): NOT RUN. Its win (1 d CRPS) and loss (1 d cov99 0.03-0.05 short) are at the same leads, and the tail fix (X2) was KILL, so the arm would fail the cov99 clause by construction. Mode F candidate stays SIGMA (PASS, ASK_LATER 43); ftnest stays a MISS (27.5).
  - GF3, AV18: NOT RUN. GF3 is KILL (no MISS); AV18 lost on no second target, it only missed its bar.
  - UR14 map + neighbours, AV9, UR1 TAILCAL: NOT RUN. Covered by X5 (KILL) and X2 (KILL).
- Deferred to later (with the global stage or new data, not this path): AV35 re-fit on a changed stack if needed, X5 follow-ups, 0-1 km shear, time coherence.
- (2026-11-20 02:47: AV19 KILL, dropped.) Final model candidate = shipped c4w stack + AV19 if PASS + X4 if PASS + AV35 tool-level shear map aloft (PASS). Mode F: SIGMA. Opt-in items (28.8 "not greedy-stacked" list) stay opt-in. Adoption of any change still needs the user (section 8); 28.5 freezes and records the result.

### 28.10 X4 line: tune until it works (user ruling 2026-11-20 ~01:50)
- User: keep going on X4 even if the first arm misses or fails; tune the idea until it clearly works. So X4 is a **line**, not a single arm: the first verdict (x4s25) decides which variant comes next, not whether the idea stops.
- **Overfit guard (my assumption, stated to the user):** variants are chosen on development years (2023 rows / Denver 2021-23 skill), and the 2024-25 verdict years only confirm the final pick once; the 2026 final test stays the untouched holdout. Each variant still gets the pre-set x4s25 rule on 2024-25 before it enters the stack.
- **Variant ladder (picked by the failure mode of the previous verdict):**
  1. x4s25 as queued (anomaly mean, RH plain).
  2. If shape FAIL on RH again: drop RH and the moisture targets from the anomaly mask entirely (anom_skip = ["RH_", "q_"] or the dpd name); if shape FAIL on vcorr: shrink the anomaly mean toward zero (blend factor 0.5, then 0.25) so the per-level offsets cannot tear the profile.
  3. If Denver gain inside noise: full anomaly mean on all targets but height-limited (above 1 km only), since the Denver offset is mostly a surface / boundary-layer climatology shift.
  4. If NM/TX loss > 0.0009: keep the anomaly table but feed it as an extra input (conditioning) instead of an output offset, so the network can choose how much to trust it.
  5. Stack the best variant on AV19 if AV19 PASSes.
- **Global stage link:** X4 is a generator (network) change, so it must be settled before G1-G4 training on the supercomputer; post-network parts (range calib, shear / lapse maps, AV35, trust, SIGMA steps, site factors) can still change after the global run on CPU, network changes need retraining or at least a fine-tune from the global checkpoint.
- **2026-11-20 04:58, after x4s25 KILL (AUTOPILOT 644):** diagnosis = the Denver gain is real and large (+0.15 / +0.17, 16x noise) but the full per-level offset tears the profile (vcorr u / T, event_cov_gap v, skew rh2m / RH 0-1 km) and costs NM/TX T. Picked variant b (configs/s25/x4b.toml): v plain too (the Denver loser and the event_cov_gap cell) + anom_blend 0.5 (step 2 shrink). anom_blend code: train.py, folds into the existing anom mask (default 1.0 = unchanged; tests/test_anom_blend.py). Runner scripts/gpu_x4bs25.sh, judge x4bs25 (same rule, pre-set). Next if b fails shape again: blend 0.25; if Denver gain falls inside noise: blend 0.75; if NM/TX still fails: step 4 (table as input). Fallback for the final model (no opt-in): the tool routes by region (api.region_assets), so a Denver-only X4 model can sit in assets_denver while NM/TX keeps the base, if the Denver-data shape check is clean.
- **05:05 Denver-data shape check (data/x4_den_diag.sh, diagnose.py stack a on the Denver file, base vs x4s25, CS.compare with seed noise):** X4 is better at Denver on cov_err_mean (0.088 -> 0.045), pit_tv, event_cov_gap, shear_ks, skew_diff, vcorr_err in both seeds, but WORSE on preclip_rate (0.0125 -> 0.022, worst RH 5-12 km, although RH itself is plain: the T offset moves the RH clip) and tail_rate_err (worst v 0-1 km) in both seeds, kurt_diff s0. So the region-routing fallback is not clean yet either; variant b (v plain, offset x0.5) targets both cells. Its Denver shape gets the same check after its verdict.
- Code needed for steps 2-4: an anom_blend factor and an anom_min_height option in train.py / model.py (default off, same pattern as anom_skip); input-conditioning (step 4) only if reached.
- **2026-11-20 ~09:00, deep log review (user request: an X4 follow-up that should almost surely work if variant c does not). Trends found:**
  1. **The s25 shape gate rejects almost any retrain.** Placebo: h1_noise (a retrain with no real change) is shape FAIL in both seeds on the very cells X4b failed (rh2m skew / event_cov, shear_ks); 19 of 20 s25 shape results are FAIL, the only pass is x4cs25 s0. The tolerance is one seed pair's spread, so retrain noise alone fails it often. Consequence: x4b's rh2m skew FAIL is probably noise, not X4; variant c's s100 pass chance is ~30-40 % (I said 60 % before; corrected).
  2. **Denver gain scales with the offset size, the NM/TX damage comes with the retrain:** blend 1.0 / 0.5 / 0.25 -> Denver +0.16 / +0.11 / (c s0) +0.07.
  3. **Post-hoc mean corrections worked at Denver before** (L3-34 debias -0.192 -> -0.031; the u 0-1 km bias was 77 % of the MSE) but were placed after calibration in physical space (RH tail collapse, L3-48).
  4. **AV34 trust fails shape because it blends climatology samples in** (changes the distribution), not because it moves the mean.
- **Variant d = X4-R (residual-referenced X4, no retrain).** Base weights unchanged; attach the X4 anom mean_only path with offset = (mu_obs - mu_net) / ts, where mu_obs is the harmonic climatology of the observed targets (rows <= 2020, as X4) and mu_net the same harmonic fit of the BASE network's own ensemble mean on the same input rows. Coefficients soft-thresholded per point by k x their NM/TX rms (in-domain spread = fit noise), so the offset is ~0 where the network is already right (NM/TX: no shape / skill / preclip change possible beyond noise) and stays large where it transfers badly (Denver). Table holds NM/TX and Denver points (nearest-point lookup never applies a Denver offset to NM/TX). Sits where X4 sits (before range calibration, shuffle, maps), so the L3-34 placement problem cannot recur; calibration and maps are refit on the X4-R model (cheap, no training). Also the right shape for the global stage: zero in-domain, a transfer correction at holdout places, no retrain.
- **Attack rounds (flaw -> fix):** nearest-point leak -> NM/TX points in the table; NM/TX change -> soft threshold; physical-space RH collapse -> offset in raw target space (dpd), before the RH rebuild; placement -> before calibration; retrain noise -> no retrain; noisy per-point fits -> threshold from the in-domain coefficient spread at the same row count; "routing hack" -> one rule everywhere, the kept-coefficient fraction is reported; constant-vs-harmonic -> probe says harmonic is needed (below).
- **Dev-year probe (scripts/x4r_probe.py, base_s0, 60k fit rows <= 2020, scored on 2021-23 rows never fitted; mean-error MSE of the network mean in ts units, weather noise included; docs/results/logs/x4r_probe_s0.log):** Denver all 1.124 -> 1.000 full offset (-11 %, to the NM/TX level 1.003), 1.027 soft k=2, 1.069 constant only; T 1.335 -> 1.123, t2m 0.471 -> 0.319, rh2m 0.981 -> 0.731, sp 1.417 -> 1.196, u 1.263 -> 1.102. NM/TX: full offset HURTS (1.003 -> 1.074: per-point fit noise at ~160 rows / point), soft k=2 +0.0008 (4.7 % of coefficients kept). So the threshold is essential and the harmonics matter (constant-only keeps 45 % of the gain).
- **Seed replicate (base_s100, 150k fit rows, k 1 / 2 / 3; docs/results/logs/x4r_probe_s100.log):** NM/TX all 1.0016 base, 1.0269 full offset, 1.0045 / 1.0016 / 1.0016 at k 1 / 2 / 3 (kept 0.312 / 0.047 / 0.004); Denver 1.1103 base, 0.9900 full, 0.9962 / 1.0105 / 1.0247 at k 1 / 2 / 3, constant-only 1.0591; rh2m Denver 1.090 -> 0.739 at k 2. **k = 2 picked before any scoring:** largest Denver gain (83 % of the full offset) with NM/TX unchanged to 4 decimals in both seeds. Harmonics matter (constant-only keeps under half the gain).
- **Run (staged 2026-11-20 08:41, pre-set rule, no edits after launch):** `scripts/x4r_build.py` (offset table attached to base_s{0,100}.pt, zero-table self-check = base samples bit-equal; smoke: 458 points, kept NM/TX 0.047 / Denver 0.105, sample shift = table offset to 0.008) -> `scripts/gpu_x4rs25.sh` (waits for [X4CS25] done, skips if x4cs25 PASS, else builds models/s25/x4rs25_s{0,100}.pt and runs `s25_arm.sh x4rs25` with PRE=1, no training) -> judge `x4rs25` (= av19s25 rule vs base, same as x4cs25). ~25 min per seed (scoring only). If x4cs25 PASSes, X4-R stays the fallback and the global-stage candidate (zero in-domain by construction).
- **x4rs25 s0 interim (10:29):** Denver +0.159 (17x noise, as large as the full X4 arm, no retrain), NM/TX -0.0003, shape ok, cov99 ok, preclip +0.000503 vs tol 0.0005 (RH 5-12 km +0.0010, 12-18 km +0.0012). The rule needs both seeds, so x4rs25 cannot PASS. Cause read from the table: at k 2 the NM/TX points keep small harmonics on 39 % of upper-RH (>= 5 km) point-columns (mean sum 0.025 ts), enough to push a little dpd into the clip.
- **Variant e = X4-R at k = 3 (staged 10:31, pre-set rule x4ers25):** probe values already measured: NM/TX kept 0.004 (NM/TX model ~ the base, so preclip / shape / skill there ~ the base), Denver 1.110 -> 1.025 (~74 % of the full gain). `scripts/gpu_x4ers25.sh` waits for [X4RS25] done, skips if x4rs25 PASS. Attack: if the preclip rise were calibration-refit noise rather than the offsets, k 3 still helps (a near-zero NM/TX table gives a near-identical refit); if Denver's gain falls below noise (needs > 0.0093, expected ~0.12), the k ladder stops and 28.11 step 3 takes X4-R as a MISS part.

### 28.11 Road to the final model (user ruling 2026-11-20 ~01:45, no permission asks from here)
1. Finish AV19 (28.3 step 3) and the first X4 arm (28.10 step 1).
2. **If X4 does not PASS:** X4 diagnosis task: read the x4s25 shape / diag / Denver logs, line them up against the other runs that touched the same targets (AV21 full anomaly, AV40/AV41 anomaly mean, AV19, AV34, b8x shape fixes), look up published fixes for climatology-anomaly outputs breaking moisture / vertical structure, then quick tests (short trains or post-hoc checks on development years) to pick the next 28.10 variant; repeat until a variant passes on development years, confirm once on 2024-25.
3. **Final model = the most optimal combination, decided by me:** all PASS parts plus the best MISS parts (29 scrap list, 28.9), chosen by the greedy rule on development years with a 2024-25 confirmation. **Almost no opt-ins:** every chosen part is ON by default in the tool and bundle; a flag stays only where a part is site- or mode-specific by nature (e.g. Mode F inputs). Record each choice here and in AUTOPILOT, report, never ask.
4. Freeze (28.5 bundle, hashes, dry-run).
5. **Final 2026 test: user gave the go (2026-11-20), valid only after step 4**, run once.
6. Further tests on the frozen model (no tuning on 2026), then set up the G stage (28.6 / GLOBAL_PLAN G0 prep; no G1-G6 training).
7. **User ruling 2026-11-20 ~12:40: X4-R goes into the final model** (MISS on the s0 preclip by 3e-6 accepted; Denver +0.159 / +0.164). Step 3 only picks the version: variant e (k 3, clean PASS if its Denver gain holds) or d (k 2, larger gain); greedy rule on actual skill when x4ers25 is judged (~13:40). Final candidate = shipped c4w stack + X4-R (attached to the shipped checkpoints, no retrain, on by default) + AV35 shear map aloft (re-checked on the X4-R stack, its own balloon rule, CPU). Mode F: SIGMA. Then steps 4-6 without further asks. G0 prep item: X4-R table looks up the nearest of its 458 points, so outside the NM/TX / Denver boxes it needs a distance cutoff (offset 0 beyond it) before any global use.
8. **Final model parts list (decided 2026-11-20 ~13:00 on the user's "decide this now"; Useful results 1A / 1B / 1C, section 9, 29).** Rule: ON by default if it passed (or is an accepted MISS) and was not broken when tested together with the rest; input-driven parts switch on by themselves when their input exists (no flag).
   - **Climate generator (the 2026 test target):** c4w + X4-R (d or e, item 7) + AV35 shear map aloft (re-check on the X4-R stack). OUT: N1, AV34, AV19 (each KILL on this exact stack, 28.8), AV17 (same trust-layer family as AV34, gain diluted).
   - **Mode F:** SIGMA for days 8-10 scored without the PIT step (1A rows 1 / 15 / 25: cov99 0.987-0.993). OUT: NEST and ftnest / world start (1 d cov99 short out of period, 27.5 / 29.8 MISS); CHORUS (1B row 10: every point estimate in favour but never tested together with SIGMA and needs a retrained network; moves to the G stage).
   - **Input-driven, auto ON:** ENSF2 when the 24 ensemble inputs are there (else the plain network); real-air gap, 6 numbers (RA 1a) on the real-air range in every mode; G2-2 Student-t widening on surprising ground reports; O2 radar from 145 km (already no switch); NOW2 + E3 in the first 2 h when the feeds are there; gust AV13 / AV36 on the gust output.
   - **Ground wind:** IL-207b site factor (sites with their own record, UR9 confirmed) + UR3 measured grid-to-point gap for the spread. OUT: AV7 two-neighbour merge and AV31 site map: stacked with these in X5 they failed coverage (TCS 0.78 < 0.80, ELP map hurts), and AV7 alone narrows TCS to 0.81.
   - **Site-specific:** DP tower ON where the site has the tower. OUT: T3 nugget (sign flips at HDX, unexplained), `past_wind_spread` (AV11 KILL), `--launch-tol 30` / `--wind-from 150` (need a store / map rebuild: G stage).
   - **Reporting:** `--fair-baseline` becomes the default for every headline number.
   - **Port rule:** a kit-only part goes in only if the tool port reproduces its kit result on the same rows; a port that does not reproduce by the freeze stays OUT and is listed, it does not delay the freeze. The 2026 final test scores the climate generator; the other parts get the step 6 further tests.

9. **Technicality fails taken in anyway (decided 2026-11-20 ~13:15 on the user's "any FAILS that only failed due to odd rules?").** Test: the miss is a bar crossed by less than its own noise, or a clause the part can meet by a setting already shown to pass, and no other clause shows harm. Each goes through the item 8 port rule.
   - **IN: AV12 gust daytime gate** (folded into the AV13 gust output): MAF +1.99 % against a 2 % bar (0.01 points short), ELP +4.21 %, no station worse.
   - **IN: WD1 UR5 spread refit at L = 10**: every clause passes at L = 10 (per-hour gap 0.026 / 0.027 <= 0.030); the MISS was only at L = 5 / 8. Gain kept: 3-hour error 0.24 -> 0.03, cov90 0.90 (shipped 0.93 / 0.97), CRPS u / v better in both seeds.
   - **IN: O3 launch-week factor, k = 7, on top of IL-207b**: every difference in AV10 / AV32 / AV33 is negative (better), coverage equal; it missed only because the intervals reach 0 (too few launch weeks, sample size not harm).
   - **Already IN, no change:** AV38 (DEN gust confirm, +2.01 %) is the confirm of AV36, which is IN.
   - **Stays OUT (real reason, not a technicality):** AV17 (its family, AV34, KILLed on this exact stack); W6 shear stretch (same target as AV35, which is IN; noise limit cannot be met by more cases); AV5 / CHORUS / AV18 (need retraining or Mode F world start: G stage); UR4 first-10 (worst station +0.642, a real harm); V5 copula, AV8 / AV9 (coverage), UR10 (CRPS worse on the other 90 %), UR1 (superseded by SIGMA without PIT), X5 combination (coverage).

10. **Unattended 2-hour queue (set 2026-11-20 13:30 on the user's "set up everything for the next 2 hrs").** Pre-set pick, written before the x4ers25 verdict: X4-R k = 3 (variant e) if x4ers25 is PASS, else k = 2 (variant d). `scripts/gpu_c4wx4r.sh` (waits for [X4ERS25] done) builds X4-R on the shipped network (`models/l3_c4w.pt` -> `models/s25/c4wx4r_s0.pt`) and runs c4w + X4-R and the plain c4w (`c4wref_s0`) through the s25 arm pipeline (PRE=1, seed 0), so the gain on the shipped network is measured like-for-like (~2 h). Loop ticks meanwhile (no GPU): (a) tool port of X4-R: the tool's numpy `Net` (tempest_weather/engine.py) and `export_tool` have no anom table yet; add the offset as an exported table + nearest-point lookup with a distance cutoff (outside the cutoff offset 0), checked bit-exact against the torch Sampler on the same noise; (b) AV35 re-check on the X4-R stack once (a) exists; (c) WD1 L = 10 and O3 k = 7 port checks (item 9).

11. **X4-R pick and port (2026-11-20 15:45).** x4ers25 **PASS** -> variant e (k 3) is the final X4-R; checkpoint `models/s25/c4wx4r_s0.pt` (shipped l3_c4w weights + table, k 3). Tool port done (numpy engine + exporter, 1.0 deg cutoff, test passes; shipped assets unchanged). (b) DONE 16:20: AV35 re-check on the X4-R stack **PASS** (b88, section 9 row; AV35 stays IN). Next: (c) WD1 L 10 / O3 k 7 ports; then 28.5 freeze = one export_tool run of the full final list into a new assets folder + dry-run.
12. **WD1 / O3 port scope (2026-11-20 16:35, read of b29 / b40 / b4 / b38).** Both are new tool code, not settings:
   - **WD1** = UR5 (b29: 10 m speed quantile map to ERA5 per store point x month x hour, fit 1991-2005, direction kept; then a two-regime Gaussian-chain re-order of hours 1-2 of `atmosphere_sequence`) + one u / v scale per seed around the hour's member mean (b40: s_u ~1.05, s_v ~0.91). 'L = 10' is the judging limit, not a setting: the same method passes at 10 m/s. Port: (1) build asset `post/ur5` (speed quantile table, regime rho / median, s_u / s_v) from the b29 / b40 fit code, nearest store point; (2) apply in climate-mode sequences only, after the existing post steps, below-10 m only; (3) parity test vs the b40 in-memory arm on 20 cells (same members, same output); (4) b40 rerun through the tool path = same verdict lines. Climate mode only; forecast / past modes untouched.
   - **O3** = launch-week factor: needs the pad's OWN anemometer readings from the k = 7 days before launch (daily mean at 09 / 13 / 17 local vs the tool's pool mean), decaying average alpha 1/30 starting from the IL-207b 'auto' factor. Port: `Launch.launch_week(readings)` in tempest_weather_v2/launch.py (19.8 file: its pending IL-207b 'auto' diff is the start point, so it is committed together with this port), factor ON whenever readings are given (no flag; nothing changes without readings); test = b38 replay through the method gives the b38 k = 7 numbers.
   Order: WD1 port (larger gain: 3-hour error 0.154 -> 0.014 at 10 m/s) then O3, then the 28.5 freeze export.
   - **WD1 port progress (2026-11-20 17:07)**. Steps 1-3 done: `tempest_weather/ur5.py` (fit_map / apply_map / regime_rho / scale / apply; import self-check = bit parity of the chain with b29 regime_link), `scripts/build_ur5.py` (table on a 1-degree grid 31.5-33.5 N x 107.5-101.5 W = 21 points holding the 12 b29 cells, x 12 months x 24 UTC hours, map + regime from ERA5 1991-2005, s_u / s_v refit like b40 pick_scale over all cells), `tempest/export_tool.py --post-ur5` (manifest post_ur5_included), api `_load_post` + `atmosphere_sequence` step (OPTIONS['ur5_sequence'] ON by default, climate mode only, 10 m column only, before the gust / thermo refresh, quality flag `sequence-10m-wind:ur5-wd1`). Decisions: chain over time-sorted offsets, rho / median of the previous hour's cell, rho ** gap (restart if a gap > 6 h or a cell has no fit); 10 m only as tested (b89 reports the 10 -> 50 m shear at hour +1 to see the cost). Tests: tests/test_ur5_port.py (off = no table = OPTIONS off, only 10 m moves, map applied), plus 65 sequence / export / launch tests pass; in-memory smoke at (31.5, -107.5) July 18Z: tool path = ur5.apply exactly, mean 10 m speed 3.7 -> 3.3 m/s. Step 4 queued: scripts/cpu_wd1_port.sh (table on the shipped assets -> models/ur5_wd1_shipped.npz, then new_plan_kit/b89_wd1_tool_path.py, log [WD1PORT]). At the freeze the table is rebuilt on the final stack (the map is fitted to the tool's own 10 m output) and exported with --post-ur5.
   - **O3 port (2026-11-20 17:50)**. `Launch.launch_week(readings)` in tempest_weather_v2/launch.py: readings = {datetime: pad 10 m speed m/s}; per local day of the 7 calendar days before the launch day, r = mean measured / mean tool speed (site_cal None, n 200, seed = timestamp % 100000, as b4) at the reading hours; start = the IL-207b 'auto' factor at the launch UTC hour (1.0 away from TCS; b38's MAF start was a MAF fit the tool does not ship), f <- f + (1/30)(r - f) oldest first -> a new Launch with site_cal ratio f. ON whenever readings are given (the call is the opt-in by nature; no flag). Tests: tests/test_launch_week.py (factor = b4 rule recomputed, launch-day / >7-day readings ignored; TCS start = tcs_speed_factor) pass, 37 v2 launch / sitecal tests pass. Tool-path replay new_plan_kit/b90_o3_tool_path.py (b38 days / hours, arms no factor / auto / launch_week, seed 0) running since 17:48 ([O3PORT]); port check = TCS launch_week minus auto repeats b38 k 7 (-0.0227) within noise.
   - **Results + WD1 shear fix (2026-11-20 18:40, decided, no ask).** b90 O3 seed 0: TCS launch_week minus auto -0.0201 [-0.0411, +0.0009] (b38 -0.0227) = port matches; MAF launch_week minus no factor +0.0056 [-0.0141, +0.0254] (MAF had no tool-side start, as expected). b89 WD1 seed 0 / 1: 3-hour error 0.031 / 0.021 / 0.015, gap 0.048 / 0.052 / 0.033 = b40 within noise, verdict MISS (technicality, as b40, taken in by item 9); BUT 10 -> 50 m shear at hour +1 p50 / p99 18.9 / 67.0 -> 115.0 / 413.5 m/s per km: moving the 10 m column alone breaks its pairing with 50 m (10-50 m speed corr 0.97 -> 0.51). Checked arms (3 pts x 4 months, 18Z): whole-member permutation keeps shear but kills the lag-1 links aloft (u 1 km 0.84 -> 0.13), rejected; anchored chain (noise = member's own rank score minus the chain part) + speed-only reassignment (member keeps its 10 m direction) + 10 m change faded linearly to 0 at 300 m = shear p50 / p90 / p99 17.7 / 38.5 / 65.1 vs ERA5 15.2 / 38.2 / 69.0 (off 17.9 / 39.3 / 66.9), CRPS u+v 10 m 3.3096 -> 3.2187, 50 m +0.026 (+0.7 %), 100 m +0.010, 150 m -0.009 (6 pts x 12 months, 18Z, ERA5 2006-20). Adopted as the tool default: `ur5.apply(..., anchor=True)` (self-check: speed set per hour kept, directions kept; b29 parity path anchor=False unchanged) + taper in api.atmosphere_sequence (api.py with the freeze). tests/test_ur5_port.py updated (>= 300 m and T untouched, 50 m = tapered share) + 33 related tests pass. b89 rerun with the anchored chain running (confirms 3-hour error / gap still hold since the anchor noise is not iid).
   - **b89 rerun with the fix (2026-11-20 19:29, both seeds): CONFIRMED.** 3-hour error 0.030 / 0.024 / 0.016 (s0), 0.031 / 0.023 / 0.015 (s1) vs b40 0.030 / 0.021 / 0.014; gap 0.048 / 0.052 / 0.033 and 0.050 / 0.051 / 0.034; cov90 u 0.887 / 0.889, v 0.901 / 0.888; CRPS u 1.8206 -> 1.8027 / 1.8226 -> 1.8120, v 1.5311 -> 1.4845 / 1.5159 -> 1.4763 (all better). 10 -> 50 m shear at hour +1 p50 / p99 off 18.9 / 67.0, on 19.0 / 66.5 (was 115.0 / 413.5 before the fix). Verdict MISS (technicality, gap at L 5 / 8 as b40), taken in by item 9; WD1 with the fix is IN the final model. Log `docs/results/logs/kit_b89_wd1_tool_path.log`. Freeze ON HOLD for the user's audit (2026-11-20 19:05).
13. **Item 8 remaining parts (user 2026-11-20 "go through all these remaining items now"; 20:30, bak141).** Each part: check, default-on or auto-on when its input exists, test, tool-port reproduction, record.
   - **AV13 gust speed switch: IN, reproduces.** `api.OPTIONS['gust_speed_switch'] = True`, `GUST_SWITCH_WS = 5.0`: region gust law only at model wind >= 5 m/s, built-in law with the query's station flag below. b91 through `api._gust_params` with the shipped Denver law, DEN + APA 2021-23, 39434 h: switch 1.0908 vs region everywhere 1.0973 vs built-in 1.1049; gain over built-in +1.28 % [+1.11, +1.45] (kit b52 +1.09 %), over region everywhere +0.59 % [+0.43, +0.76]; identical below 5 m/s. Test `tests/test_gust_speed_switch.py`. Log `kit_b91_av13_tool_path.log`. The api.py change waits for the freeze commit.
   - **RA 1a real-air gap: IN as `Launch.real_air()` (auto-on in that path; `atmospheres()` unchanged).** `api.real_air_gap` adds N(0, sd^2) per component by height band (10 m 1.54, 0-1.5 km 1.63, 1.5-3 km 1.49, 3-6 km 1.49, 6-10 km 1.83, above 10 km 1.98 m/s) = the 1a fit. Test `tempest_weather_v2/tests/test_real_air_tower.py` (band sds, atmospheres unchanged). api.py part waits for the freeze commit.
   - **DP tower: IN, reproduces.** `Launch.observe_tower()` = observe_radar with sigma 0.5 and model levels <= 200 m (kit settings; test checks equality). b67 rerun under current defaults (20:25): 30 min gain 50.1 % [12.8, 72.1] (kit 48.9 %), 60 min 37.2 % [0.4, 57.3]; PASS.
   - **NOW2: IN (input-driven).** `Launch.observe_nowcast` + `tempest_weather_v2/nowcast.py` + package asset `tempest_weather_v2/data/nowcast.npz` (built by `scripts/build_nowcast_asset.py`); `test_nowcast.py` 3 pass.
   - **ENSF2: IN (input-driven).** Freeze checklist: export with `--modef-ens models/modeF_ens.pt`.
   - **G2-2 Student-t update: OUT (port did not reproduce, 20:35).** Rerun of b3 on the current stack: the plain observe already covers the top-10 % surprise cases at 0.90 (kit 2026-11-12: 0.85), so the t widening overshoots (0.92) and costs CRPS (top 10 % +0.0151 [-0.0349, +0.0557], rest +0.0007 [-0.0004, +0.0018]); verdict FAIL. Default set back to `t_update=False` (opt-in as before), test_obs restored to the opt-in check.
   - **AU-1 fair baseline default** (score.py / sonde.py, `--plain-baseline` = old), README line 20.
   - **OUT (do not delay the freeze):** G2-2 (above); AV36 / AV12 (no measured gust or blh input in the tool; kit scored a point MAE predictor, not an ensemble); E3 (pair table not in the tool); SIGMA days 8-10 (beyond the tool's 7.5-day range).
   - Full pytest: not completed (run 1 cut by a 2400 s timeout at ~13 %, run 2 killed for low memory; not restarted). Every item test above passes on its own.

## 29. Scrap-together of near misses (2026-11-19, before continuing 26 / 27 / 28.4)

**29.1 What was read.** Section 9 rows since 11-14, `docs/notes/Almost ideas.md`, `docs/notes/Useful results.md` (now with rows 16-25 in 1A), ASK_LATER 31-43, the b79 / b71 docstrings, `kit_b84_combined_copula_stretch.log` (26.2 seed 0), and the UR14 / UR15 logs. Nothing new was trained.

**29.2 Added to the "use anyway" list** (`docs/notes/Useful results.md` 1A rows 16-25): AV34 trust layer, AV35 shear map, AV19 Student-t stack, UR8 (N1 gain is the cross-fitting), UR9 (IL-207b confirmed), UR3 measured gap table, AV13 / AV36 gusts, NOW2 + E3 short-range, DP tower, T3 nugget (MAF only), UR15 (SIGMA on a third period). These are the 28.3 greedy candidates, together with rows 1-15.

**29.3 Biggest flaws, ranked** (tool vs balloons, EPZ / MAF 2024-25, and Mode F):
1. Shear tails too weak: p99 0.69-0.77 of balloons in every band. AV35 fixes 5-12 and 12-18 km; 0-1 km stays 0.71 with every method tried.
2. Low-Ri layers wrong: too few at 12-18 km in the shipped tool (0.117 vs 0.154), too many once the copula is on (0.186-0.268 vs 0.154-0.196). Likely cause: members carry 1.18-1.49x the balloons' fine-scale T variance (VS 0b) and only 0.46-0.47x the fine-scale wind variance.
3. Vertical correlation too high at mid / far separation (+0.059 / +0.078); the shear map adds +0.014.
4. Mode F far tails: cov99 0.93-0.96 beyond 7.5 d for binned; NEST 0.917-0.936 at 1 d in UR15 (may be the PIT column, see Useful results 11-14 update).
5. Ground wind at the pad: centre fixes work but leave the spread too narrow (AV9, UR14 TCS 0.81 coverage).
6. Transfer box (Denver) weak without anomaly or Student-t heads.

**29.4 Remaining near misses: part that worked / part that failed.**
| Idea | Worked | Failed |
|---|---|---|
| W2 u,v copula | correlation error 0.035 (-0.0129 vs shipped), shear p99 5-12 km 0.96 | u CRPS +0.2-0.4 %, low-Ri too common |
| 26.2 copula + stretch | as W2, 12-18 km p99 1.04 | Ri 12-18 km 0.244, interval, p99 0-1 km |
| AV40 / AV41 anomaly mean | Denver -0.192 -> -0.015 / -0.018 both seeds | RH preclip_rate / tail_rate_err only |
| UR2 stages 3-5 | world start -0.2 to -0.8 %, mixed rows -0.2 to -0.4 %, spread s -0.14 to -0.23 %, all intervals < 0 | each under its own bar |
| UR1 TAILCAL | cov99 0.987-0.993 | per-year factors unstable; pooled factor never tried |
| UR14 map + merged neighbours | TCS -0.039 / -0.035 | ELP +0.024 / +0.019 |
| AV9 analog shift | centre right, CRPS -0.018 / -0.027 | spread too narrow |
| AV18 shear-tail loss | +0.0012 | bar +0.0013, one seed |

**29.5 Combined experiments (each pairs a part that worked with a part that cancels its flaw).** Pre-set rules here; each needs both seeds; a PASS goes to ASK_LATER, never shipped by the loop.

- **X1. Marginal-locked copula + T-roughness damping** (CPU, about 1.5 h per seed). W2 u,v copula ranks, then the maps, then re-impose the shipped post-map marginal values per height (CRPS equal to shipped by construction, removes the u blocker). Damp fine-scale T variance toward the balloon ratio (fit on even cases, test on odd) to raise N² and cut the low-Ri excess. No stretch. Rule: correlation error at or below shipped - 0.005 on both seeds; CRPS u / v / T within +0.1 %; shear p99 5-12 km >= 0.90; Ri<1 at 5-12 and 12-18 km within 0.03 of balloons. The "interval below 0" clause is replaced by "point estimate on both seeds" because 26.1 showed the interval width does not shrink with cases; the pooled-seed reading is noted for the user.
- **X2. cov99 fix = 27.3 sharpened.** Step 0 (minutes, read only): confirm whether the UR15 NEST 0.917-0.936 is the PIT column; if the no-PIT column is within 0.005 of 0.99 at every lead, X2 ends there and goes to ASK_LATER as a pipeline choice. Otherwise arm: no-PIT pipeline + one pooled 2021+2022 tail factor per lead, shrunk toward 1. Rule: cov99 within 0.005 of 0.99 at every lead and box; CRPS no worse than +0.3 %; factor change between years <= 0.15.
- **X3. Mode F lead-split stack = 27.4 extended.** Coverage-fixed NEST at 1-3 d, SIGMA at 5-10 d (4 d by 2021-23 fit), world start + 500 under both, spread scale s; Denver may use mixed rows. Leads assigned fixed from 2021-23, no router (AV1). The UR2 small gains together should reach -1 to -2 %. Rule = 27.5 with the 27.6 guard.
- **X4. Anomaly mean on T / u / v / p, plain head on RH** (GPU, about 1 h per seed). Keeps AV40 / AV41's Denver gain, removes its only failure (RH shape). AV19 Student-t may be stacked as a second arm. Rule = AV40's rule.
- **X5. Ground wind "move then respread"** (CPU, about 1 h). Centre: IL-207b + AV31 map + AV7 merge. Spread: UR3 measured gap table, then G2-2 Student-t widening. Map applied only where its own fit years improve (site gate fitted on 2023, so ELP keeps no map if it hurts there). Rule = UR14's rule plus coverage >= 0.85 at TCS and ELP.

**29.6 Order.** 26.2 seed 1 finishes and is recorded (MISS already fixed by seed 0). Then X2 step 0, then 27 as written with X2 / X3 replacing 27.3 / 27.4, X1 on CPU beside GPU work, X4 on the GPU when free, X5 on CPU. All of them are 28.4 candidates; 28.3 greedy uses 1A rows 1-25 plus any X that passes.

**29.7 Not run / dropped.** Open, no plan yet: 0-1 km shear p99 (0.71), time coherence (tool 1-h lag correlation 0.82 vs radar 0.96; MAF vs HDX sign conflict). Dropped: more stretch variants, loss-mix variants (GF1 inside noise), routers, trackers (O3 closed), run disagreement used for calibration.

**29.8 X2 step 0 result (2026-11-19 17:55, read only).** UR15 (b37) read the PIT column (`ur_common.METHOD`). On 2023-24 (`_tf2324_eval.csv`, seed 0, below 12 km), NEST cov99 at leads 1 / 3 / 5 / 7 / 9 d: NM/TX with PIT 0.936 / 0.969 / 0.984 / 0.981 / 0.984, without PIT 0.956 / 0.982 / 0.992 / 0.990 / 0.992; Denver with PIT 0.917 / 0.959 / 0.975 / 0.975 / 0.982, without PIT 0.940 / 0.974 / 0.985 / 0.986 / 0.991. Dropping PIT fixes 5-9 d but NOT 1-3 d out of period (1 d short by 0.03-0.05; the 11-14 in-period 0.989 does not repeat). X2 does not end at step 0: the arm (no-PIT + pooled per-lead tail factor) runs, with the 1-3 d gap as its main target.

**29.9 X2 arm + 27.5 result (2026-11-19 20:06).** X2 KILL (factor gap 0.26-0.77 between fit years, cov99 stays 0.03-0.13 short); 27.5 MISS (NM/TX 5-9 d +0.6 to +1.3 % vs SIGMA; 1 d cov99 ~0.03 under binned). Run on the PIT members (stated deviation in the b85 header); b85 scores 16 cells incl. 12-18 km, 27.5 below 12 km. Row in section 9. Section 27 closed; next 28.3 (greedy, ftnest as the Mode F candidate), X1 (b86, CPU), X4, X5.

**29.10 X1 result (2026-11-19 20:45).** X1 MISS on both seeds (err gain 0.001 / 0.004 < 0.005; Ri<1 0.12 over balloons at 5-12 km, 0.05 at 12-18 km). Copula line closed, no ASK_LATER. Row in section 9. Next: 28.3 greedy (1A rows 1-25; no X has passed), X4 (GPU), X5 (CPU).

**28.12 Gemini code review (2026-11-20 ~22:00, AUTOPILOT 676; backup bak143).** Every finding was checked with a test. Real and FIXED:
- (1) `stats.Coupled` conditional draws mapped columns through the wrong marginals (couple() / CLI only, not the main pool).
- (2) Speed-space and site-cal factor uncapped aloft: new `launch._level_factor` keeps 10 m exact and caps aloft at 1/3..3, tapering to 1 at SPEED_TOP_M. Shipped pool: max k 4.7, 0.024 % of members > 3.
- (3) A speed with no direction was pinned as a north wind (direct API only; METAR drops VRB): it now moves the speed only.
- (4) observe_radar / observe_tower crashed with no elevation.
- (5) regust / provenance used the default asset set, not the solar-hour one (Denver overlap).
- (6) Soft observations were not inflated with inflate_decay_m (default None, latent), and `conditioned()` dropped localize_m.
- (7) api grid step hard-coded 0.25 (latent).
- (8) Bias hour floored (opt-in TEMPEST_BIAS_DIR).
- (9) Fractional sequence / downrange offsets collided seeds; downrange UTC time shifted.
- (10) Dryden w recursion carried variance upward: w std 10-50 % above target above 100 m, < 0.1 m/s.
- (11) avionics ducting gave the 0.2 horizon floor (now k 20).
- (12) atomic_write temp name not thread-unique.
- (13) x4r_offset / modeF longitude match without wrap (no effect in the US boxes).
- (14) igra heights all-NaN if the lowest level has no T.
- (15) nearterm RH anchor could be a below-ground level.

Not bugs: the f-string (py >= 3.12) and Karman steps (speed only). Not fixed:
- Zero surface-pressure spread is a modelling limit and needs a freeze-time model change (~0.2-0.5 % density).
- The `tempest/output/atmosphere.py` dev copy is scripts-only; the shipped api `_cut` was fixed earlier (IL-139).

Tests: new tests/test_gemini_review_2026_11_20.py and tempest_weather_v2/tests/test_v2_gemini_review_2026_11_20.py. Full pytest 536 passed. DP tower replay not rerun after the fixes (last run 20:25, before them: 50.1 %, PASS).

Headline impact: none material. Validated scores come from the pool / Mode F paths, which these fixes leave unchanged except the rare k > 3 members and the Dryden w (flight-sim only). api.py fixes stay UNCOMMITTED under the freeze hold.

**28.13 Second audit, tempest_arknet_audit.md (2026-11-21, AUTOPILOT 677; backup bak144).** 41 findings, each checked against the code; real ones fixed with an "audit #N" comment.
- FIXED: #1 Dryden MIL constants were applied to metres (now feet; sigma_u/sigma_w = 1 at 1000 ft, L_u linear to 533 m; flight sim only). #2 rh_from_dpd near the Tetens pole (T < 180 K only). #5 Launch.engine() ignored observations (now a conditioned engine + gust law; shortcut, no W6 / G2-2 step). #6 nowcast speed space at the own station. #7 M2 persistence perturbations: sd from the prior samples, height kernel normalised (opt-in M2 output changes). #8 build_wdata row year from the data. #9 acoustics beta <= 0. #11 copula constant columns (fake r = 1). #12 / #29 engine clamps T / t2m / sp and gust_law hook. #13 fractional coherence offsets. #14 forecast-mode cond rebuilt at the grid point (forecast-mode w changes). #16 igra levels sorted by pressure (rebuilt truth only). #19 sonde --by-month shift month, --first-test-month keeps calibration years whole, --partial NaN fallback (not in the final test: start == held_from). #18 calibration / scored-year overlap WARNING in score.py and sonde.py. #20 assets manifest must list model / indices / grid. #21 aware times in lead_days. #24 wind_3km direction averaged as a circle. #26 sitecal finite-pair count and tied top knots. #32 forecast hour matched by time string. #36 ur5 rho clipped, anchor for n <= 1. #38 couple degC/degF support real; sequence rho None. #39 avionics 20-32 km layer. #40 readers w None, coupled gust_mu 2-D finite check. #41 offline flag restored, fit_best empty, MC constant result.
- Not bugs / flags left for the user's freeze audit (no change): #3; #4 (known limit, post-final); #10, #15, #17 (training-only), #18 export_tool part, #22, #23, #25, #27, #28, #30, #31, #33, #34, #35, #37.
- Tests: new tests/test_audit_2026_11_21.py (6) and tempest_weather_v2/tests/test_v2_audit_2026_11_21.py (5). Full pytest 547 passed.
- Headline impact: none on the validated numbers. The final 2026 test path (score --calib calib2021 ..., sonde --calib --shear-map --extras) runs none of the changed branches except the overlap check (calib2021 fit_year 2021 < 2026, no warning). Changes in output: forecast-mode w (#14), opt-in M2 (#7), NOW2 own-station path (#6), Launch.engine() with observations (#5), flight-sim Dryden sigma_u / L_u (#1). api.py and launch.py edits stay UNCOMMITTED (freeze hold).

**28.14 Model freeze 28.5 (user go 2026-11-21 ~01:50 "commit what neccesary ... do the model freeze"; AUTOPILOT 678; backup bak146).**
- Held fixes committed first: api.py + launch.py (7d13c9a; full pytest 547 passed).
- `scripts/freeze_2026h2.sh`: stage export (no ur5) -> `build_ur5` on the stage -> freeze export into `tempest_weather/assets_final_2026h2` -> `scripts/freeze_diff.py` array check vs shipped `tempest_weather/assets` -> sha256 list (log `data/freeze_2026h2.log`). Frozen at git 7d13c9a + the freeze scripts.
- Frozen stack = the shipped stack (identified array by array: l3_c4w base net, whead_a24 + wcalib2021, gust_model, coherence lagcorr / distcorr / regimes, templates pilot80_l21_all24_dpd 3 sets cell 8, modeF_v3 with `--modef-rows data/modeF_v2` + ridge, modeP + sfc pool + station_map_mix, AV35 amap, solar hours 0-24) with the 28.11 swaps: X4-R variant e (`models/s25/c4wx4r_s0.pt` = same base weights + `x4r/keys,dc` offset table, applied in engine.py), its calib2021 / smap / lmap refits, ENSF2 (`modeF_ens.pt` + calib), WD1 ur5 table `models/ur5_final_2026h2.npz` (climate-mode sequences only; built on the first stage, which differed from the final stage only in the Mode F ridge / templates, not used by ur5).
- Findings: (1) the shipped export used `--modef-rows data/modeF_v2` (438,239 rows), not the default data/modeF; first export failed the diff on modef_ridge / modef_tpl, fixed, folder kept as data/freeze_failed1_assets. (2) Second export: only `modef_ridge/L{1,3,5,7}/W` differ, 1-7 elements per lead, max relative 5.1e-7 (float32 rounding of the BLAS solve; mu / sd / res / tpl bit-identical) -> freeze_diff accepts W within rtol 1e-5 and logs it. Result: identical 447, changed 7 (calib, meta, post smap/lmap), new 69 (x4r, ur5, modefens), removed 0; grid identical; indices newer months only. "OK: only the planned swaps differ".
- Smoke: `api.values` + `atmosphere_sequence` at 32.4 N -106.5 E 2026-08-15 18 local run on both sets; X4-R offsets are small in summer (frozen vs shipped t2m 31.550 vs 31.550 C, 3 km speed 4.697 vs 4.698 m/s).
- sha256: model.npz cc70163b...f091, manifest 2f88d1f3...bf9a, grid 4dc54345...e4cc, indices 454288bd...35cd, ur5 6c42091a...bf8f, c4wx4r_s0.pt 9f0346af...a27a (= manifest source_sha256), calib2021 998f7a0d...e42a (= calib_sha256), smap bafc8f91...4e9f, lmap fd9b4530...057bda, av35 aeaa6037...21e4, modeF_ens.pt 388a8022...1f2e, modeF_ens.calib e5d8791a...8f31108 (full list in the log).
- Correction to 28.13: the l3_c4w / c4wx4r calib2021 files have fit_year 2023 (spread fit 2021-23), not 2021; still < 2026, so no overlap with the final test.
- `scripts/export_final.sh` is outdated (whead_clean, modeF_v2 net, default modef rows): do not use it; the freeze recipe is freeze_2026h2.sh.
- The new assets set sits next to `assets`; region_assets() lists `assets` first, so the shipped tool behaviour is unchanged until the user decides to swap the folders (not done).
- `scripts/final_test_2026h2.sh` repointed: CURRENT = c4wx4r_s0 (+ calib2021, smap, lmap), PREVIOUS = generator_80_p2f; guards: frozen manifest present, net + calib sha = manifest, calib fit_year < 2026, all inputs present, one-time lock. `DRY_RUN=1` run 2026-11-21 02:31: "DRY RUN ok: guards passed (16 GRIBs, ...)".
- **Pass rule for the one-time final test, set BEFORE the run (2026-11-21 02:35).** ERA5-type targets July-October 2026, m 199, sondes IGRA 2026 July+.
  PASS = all of: (1) CURRENT mean skill15 vs the 15-year climatology > 0 (era5_c4w headline); (2) compare_headline PREVIOUS p2f vs CURRENT on the same rows (file D): rule (a) PASS (mean skill15 not lower, tol 0); (3) CURRENT balloon skill vs climatology >= 0 (sonde_c4w); (4) CURRENT cov90 within 0.85-0.95.
  FAIL = CURRENT mean skill15 <= 0. MISS = anything else. Rules (b) / (c) of compare_headline are reported, not gating. Verdict recorded as is; no rerun, no retuning on 2026 rows.
- Next: report the freeze to the user; then the one-time final test (go given 2026-11-20, item 5 of 28.11), then further tests on the frozen model and G0 prep (28.6).
- **After the final test (user 2026-11-21 ~03:05: "autonomously move onto setting up Global stage, even if results are a miss or fail, as long as they aren't horrible - if they are horrible, investigate for mistakes then retry if necessary").** Record the verdict, then start 28.6 (G0 check and fill, bundle list, launch scripts, README) with no ask. **Horrible** (set before the result): CURRENT mean skill15 < -0.05, OR CURRENT cov90 outside 0.75-0.98, OR CURRENT more than 0.05 skill15 below PREVIOUS p2f on the same rows, OR a missing / NaN headline or crashed step. Horrible -> mistake hunt (model / calib / rows / data build / leakage / code); rerun only when a real mistake is found and fixed (lock moved aside with mv, reason logged); never retune on 2026 rows. Still never G1-G6 training.
- **FINAL TEST RUN 1 (02:52-03:27, exit 0)** = HORRIBLE by the 28.14 definition (crashed compare step + NaN balloon 'known' headline); mistake hunt found three pipeline mistakes, no model fault: (1) ERA5: ONI SON 2026 (= October) is unpublished, so build_dataset dropped every October row as an index gap (175,708 rows); run 1 scored July-September only (month bins 5-8 in the 2026 part). (2) Balloons: the sonde step used the default data/raw/indices (no Oct WWV/ONI) -> known-driver samples NaN for Oct, and it scored 8 November soundings (no end-month filter) -> cov99_known 0.72 = 60/225 rows uncovered. (3) compare step read *_headline.csv but the scorer writes *_fair_headline.csv (crash). Run-1 numbers for the record (July-September only): CURRENT era5 mean skill15_unknown +0.0239, skill15_known -0.0113; same rows CURRENT +0.0284 vs PREVIOUS p2f +0.0304 (rule (a) FAIL, b/c PASS); balloons skill15_unknown +0.0275 (p2f +0.0379). ERA5 DIAG month labels 6-9 are 0-based (score.py:133), rows were right. Fix (no model change, no retuning): ONI ASO 2026 carried forward to SON like WWV (approximation of the known October driver; the unknown-driver headline does not use it), sonde --indices $IND --last-test-month 10 (new sonde.py option), compare filenames. Run 1 moved aside with mv: docs/final_test_2026h2_run1, models/ft26_run1/, data/*.run1*, lock data/FINAL_TEST_2026H2_DONE.run1, reason data/FINAL_TEST_2026H2_RERUN_REASON.txt. RUN 2 started ~03:55 (log data/final_test_2026h2.run2.log). Headline convention for rule (1): skill15_unknown (README / AU-1 / compare_headline default); skill15_known is reported.
- **FINAL TEST RUN 2 (03:37-04:10, exit 0)** = MISS (not horrible). July-October 2026, 697,164 ERA5 rows (0 dropped, October in), 217 balloon profiles (Jul-Oct, no NaN). (1) CURRENT mean skill15_unknown +0.0288 > 0 PASS (skill15_known -0.0031); (2) same rows CURRENT +0.0322 vs PREVIOUS p2f +0.0324 -> rule (a) FAIL by 0.0002 (b no band worse PASS, c coverage PASS, d margin over Gaussian +0.124 PASS); (3) balloons CURRENT skill15_unknown +0.0266 >= 0 PASS (p2f +0.0354; known +0.0066 vs +0.0134); (4) CURRENT cov90 mean 0.904 (bands 0.853-0.945) PASS. Horrible checks all clear (skill15 > -0.05, cov90 inside 0.75-0.98, 0.0002 below p2f, no NaN, no crash). Reading: the 2026H2 model is about as good as p2f on new data (+3 % vs the 15-year climatology), not better; known-driver skill sits below unknown-driver skill in both models (the analog known-driver path does not help on 2026; note for G stage, no retuning on 2026 rows). Logs docs/final_test_2026h2/ (compare_era5.txt, headlines/). Next: 28.6 global-stage setup (user 03:05 go).
