# V3 pre-Grace review: what changed and what is left (for Gemini)

Written 2026-12-18, branch `earthgram-comparison`. This is a review of the V3 work on top of the "V3 Claude Handoff Kit",
which was written on the `gemini-research` branch. It covers four things:

- what was run;
- what each result was;
- what changed in the training recipe and in the plan;
- what was still planned before the supercomputer (TAMU HPRC Grace) stage.

The operating file is `docs/plans/V3_SPRINT_PLAN.md`; its §1.2 log records each change. Row results are logged in
`docs/plans/MASTER_PLAN.md` §7 (ids 0sx-0ti) and in `docs/results/REBUILD_LOCAL_EXPERIMENTS.md`.

Status at writing: all experiments are **paused** by the user. No process is running and nothing is scheduled.

---

## 1. Summary

1. **The training recipe changed.** The new recipe of record is **GX23**:
   - GX22le + `steps 6000` (was 3000) + `step_weight 1.0` (was 0.5) + `depart_var_scale T 1.4` (was 1.7).
   - It passes on both seeds against GX22le and against "steps 6000 alone", with no cell worse.
   - Gains are 0.4-0.9 % CRPS, mostly at 0-1 km and 1-5 km, plus vario T about -0.4 %.
   - Configs: `configs/rebuild/gx23_s{100,200}.toml`. Models (already trained): `models/rebuild/gxs_stkC_s{100,200}.pt`.
2. **The fine-tune is under-trained below 12 km and over-trains T at 12-18 km.** Every "more training" knob helps the
   troposphere: steps, learning rate and batch size. Push any of them past about 2x and crps T 12-18 km gets worse by
   1-2 %. The best guess for the cause: the T anchor to the base model fades out between 11 and 14 km, so nothing holds
   stratospheric T once training gets stronger. That test (s1.82 / s1.83) was queued when the pause came.
3. **Most single knobs are ties or fails.** Of the 17 recipe knobs tried, these did not change the recipe:
   - ties: es_weight, depart_stab_n2, cross_corr_weight, ssr_weight;
   - fails: lr 5e-5, ema 0.9995, depart_prob 0.85, depart T 2.0;
   - not confirmed on seed 200: m 8.

   The existing recipe was already near a local optimum on everything except training length.
4. **The Grace plan changed.** Grace was going to run GX22le on 2 seeds. GX22le / GX23 train on the same table as
   locally, in about 28 min on an RTX 5070, so Grace adds no capacity for this job. Grace row g.04 is now "GX23,
   parity / reproducibility run, skip if SU is short". The kit has to be re-frozen first (s1.86), and that is the user's
   gate:
   - point DATA at the `_tle` table (no DEV leak);
   - point CFG at gx23.
5. **Some items are still open before Grace:**
   - the anchor tests (s1.82 / s1.83);
   - a second sweep round on GX23 (s1.84);
   - re-checking the post-hoc lapse map on GX23 (s1.87);
   - a third seed (s1.88);
   - the re-freeze (s1.86);
   - terrain (s1.45);
   - IAGOS truth (s1.35, blocked on a portal account);
   - Mode F vs GRAM (s2.12, needs RAM).

---

## 2. Ground rules every result here follows

- **Data years:**
  - fit on 1991-2021 only;
  - develop and score on DEV 2022-2023 only;
  - nothing from 2024-2026 is ever read or scored;
  - holdout stations and the s6 evaluation stay locked.
- **Pass rules are set before a run starts.** They are not edited after it starts.
- **Defaults stay bit-for-bit.** Every new option is opt-in.
- **Nothing is overwritten.** Every arm has a new name, a new model file and a new log.
- **Earth-GRAM numbers are stored only as ratios.** No absolute GRAM numbers go into repo files.
- **The user owns these gates:** re-freezing the Grace kit, the final bundle manifest (s2.13), any final or locked test,
  and any spending or account action.

---

## 3. Sprint 1 rows before the sweep (s1.01-s1.66)

These were done earlier and are listed for context. Details are in V3_SPRINT_PLAN.md §2.1-§2.5.

### 3.1 Lock fixes (s1.01-s1.08) and infrastructure (s1.10-s1.20): all done

- **2024-26 references:** every script default that touched 2024-26 now refuses those years or moves to DEV.
- **Allocation numbers:** scrubbed from the slurm files.
- **Training:** `train.py --resume auto --ckpt-every` and a SIGUSR1 checkpoint handler.
- **Physics constants:** one gas constant and one cp everywhere.
- **Bug fixes:**
  - polar-night solar feature;
  - cloud overlay chaining;
  - the train_only + init_widen bug;
  - fp16-safe vario_eps.

### 3.2 Physics rows (s1.40-s1.54)

| row | idea | result |
| --- | --- | --- |
| s1.40 | 0-1 km inversion / BLH overlay | **PASS**. It is a training-free post-hoc lapse quantile map (w 0.7, split 0.5). Inversion share 0.192 -> 0.265 (truth 0.264); BLH CRPS -5.3 %. |
| s1.42 | height-ramped depart smoothing | FAIL |
| s1.43 | tropopause warp | FAIL. Mean lapse at 5-9 km was already right (6.405 vs 6.410 K/km). |
| s1.44 | shear stability | closed, kept as an opt-in overlay |
| s1.46 | 18-80 km tidal head | neutral |
| s1.50 | training length | closed early. **Revisited by the sweep: longer training does help (s1.70).** |
| s1.51 | seed mixture | FAIL |
| s1.52 | DI-Cal v2 | closed. cov90 was already in band. |
| s1.53 | QBO / F10.7 | closed. The gap check found no headroom. |
| s1.45 | terrain | todo |
| s1.47 | 36-80 km vertical model | parked |
| s1.54 | Monin-Obukhov + Ekman prior | parked |

s1.48 combined the winners. Only s1.40 won. So the recipe headed for Grace was the GX22le training plus the s1.40
overlay at that point.

### 3.3 Grace kit (s1.60-s1.66): done, frozen at s1.64

The kit is frozen at commit e39d3c9. It contains:
- the slurm templates;
- the payload builder;
- the parity reference (a local smoke on the exact Grace command line);
- the freeze json;
- the handoff file;
- 15 cluster lessons from the 2026-11 run, which used about 10.4k SU.

**Kit finding, already logged:** the frozen DATA is the non-`_tle` table. Its `ztrop_clim` is fit on 1991-2023, which
overlaps DEV. It must be swapped as part of s1.86.

### 3.4 Shipping rows run early (Sprint 2 CPU rows)

| row | what | status |
| --- | --- | --- |
| s2.02 | zero-PyTorch runtime | PASS |
| s2.03 | static INT8 | PASS |
| s2.05 | size / latency CI gate | PASS |
| s2.06 | OpenRocket height axis | PASS |
| s2.07 | RASAero II exporter | PASS |
| s2.09 | DoL v2 | PASS (not wired) |
| s2.10 | hydrostatic re-integration | done |
| s2.11 | Max-Q bound | PASS |
| s2.14 | DoL-Surface | done |
| s2.15 | profile-coupled Dryden | done |

---

## 4. The pre-Grace recipe sweep (§2.6, rows s1.70-s1.84)

### 4.1 Why it was added

The handoff kit treated Grace as the place to make the model better. Measured locally, GX22le trains in about 18 min
(28 min at 6000 steps) and benches in a few minutes. Every knob of the Grace recipe can therefore be screened locally
first, so that Grace never runs an untested recipe. The user asked to "run everything that could change the recipe".

### 4.2 Design

| item | setting |
| --- | --- |
| Base | GX22le: fine-tune of `models/rebuild/i5e_base.pt`, width 512, depth 4, lr 1e-4 cosine, 3000 steps, m 4, members 4, batch 4096, ema 0.999, es 0.1, step_weight 0.5, cross_corr 0.3, ssr 0.1, depart_var_scale T 1.7, depart_prob 0.7, T anchor to the base model fading from 11 to 14 km |
| Training table | `rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz` (`ztrop_clim` fit <= 2021) |
| Bench | `rebuild_bench.py` with `--ztrop tropo_clim_v1_le2021.npz` |
| Arms | one change each, seed 100 |
| Scorer | `scripts/global/v3_e_score.py`: paired bootstrap CIs on 35 cells (CRPS by band, tail-weighted CRPS, vario, shear, extremes) |
| Targets | the 12 crps u/v/T band cells (0-1, 1-5, 5-12, 12-18 km) plus vario u/v/T |
| Rule (set before) | **FAIL** if any crps/tw cell is > 0.5 % worse with CI > 0. **PASS** if no FAIL and >= 1 target is better with CI < 0. A screen PASS is re-run on seed 200 vs gx22le_s200. A change enters the recipe only if it PASSes on **both** seeds. |
| Noise rule (added before any arm scored) | The seed change alone (gx22le s200 vs s100) moves tw T<q10 12-18 km by +0.7 %. So a screen whose only worse cells are tw cells <= +0.7 % counts as a "noise-FAIL". If it also has a better target, it gets the seed-200 confirm anyway. |
| Controls | gx22le_s100 re-benched with today's code, and the same config retrained today (gxs_ctl): **+0.0 % on all 35 cells**. No code drift, so every delta below comes from the arm. |
| Runner | `scripts/global/v3_gxs_chain.sh` trains, benches and scores, skips anything already done, and writes the seed-200 config automatically. Logs: `data/kit/v3/gxs/` |

### 4.3 Single-knob results (vs GX22le)

Negative % = better.

| row | arm | change | seed 100 | seed 200 | verdict |
| --- | --- | --- | --- | --- | --- |
| s1.70 | x2 | steps 3000 -> 6000 | crps T 0-1 -0.8, vario T -0.4; none worse | crps u 0-1 -0.6, v 0-1 -0.5, T 1-5 -0.6, vario T -0.4; none worse | **PASS** |
| s1.70b | x4 | steps 12000 | crps T 12-18 **+2.0**, tw T<q10 12-18 **+3.2**, minT 5-18 +2.1; crps v 0-1 -1.1 | not run | FAIL (over-trained aloft) |
| s1.71 | lr2 | lr 2e-4 | crps T 0-1 -0.9, T 1-5 -0.6, T 5-12 -0.5, vario T -0.4, tw T>q90 0-1 -1.7 | crps u 0-1 -0.4, v 0-1 -0.4, T 0-1 -0.7, vario T -0.2 | **PASS** |
| s1.71 | lr05 | lr 5e-5 | 14 cells worse, 5 past the rule (tw T>q90 0-1 +1.4) | not run | FAIL (lr is monotone, so the fine-tune is under-trained) |
| s1.71b | x2lr2 | steps 6000 + lr 2e-4 | crps T 12-18 **+1.4** (+1.2 vs x2); crps v 0-1 -1.0 | not run | FAIL (the two passes do not stack) |
| s1.71c | lr4 | lr 4e-4 | crps T 12-18 **+1.4**; but crps T 0-1 -1.4, T 1-5 -0.8, tw T>q90 5-12 -2.3, the largest tropospheric gains in the sweep | not run | FAIL on one cell |
| s1.72 | m8 | 8 loss samples | crps u 0-1 -0.3, T 0-1 -0.5 | TIE | not confirmed |
| s1.73 | ema | ema 0.9995 | tw T>q90 0-1 **+1.5** | not run | FAIL |
| s1.74 | b8k | batch 8192 | crps u 0-1 -0.3 | crps T 1-5 -0.4 | PASS (weak) |
| s1.75 | sw1 | step_weight 1.0 | vario u -0.1, crps T 0-1 -0.2 | vario T -0.1 | PASS (tiny) |
| s1.76 | es02 | es_weight 0.2 | no target moved | not run | TIE |
| s1.77 | dT20 | depart T 2.0 | noise-FAIL (tw T 5-12 +0.7 twice) | tw T>q90 5-12 +0.8, crps T 5-12 +0.2 | FAIL on both seeds |
| s1.77 | dT14 | depart T 1.4 | crps T 5-12 -0.1, tw T 5-12 -0.7 | cold tails -0.4 | PASS (negligible; stacking only) |
| s1.78 | stab | depart_stab_n2 2e-5 | no target moved | not run | TIE (closes the training-time stability term) |
| s1.79 | cc05 | cross_corr_weight 0.5 | nothing moved | not run | TIE |
| s1.79 | ssr02 | ssr_weight 0.2 | nothing moved | not run | TIE |
| s1.80 | dp85 | depart_prob 0.85 | warm tails +0.9..+1.4; crps T 12-18 -0.3 | not run | FAIL |

### 4.4 Stacks

| row | arm | contents | result |
| --- | --- | --- | --- |
| s1.81 | **stkC** | x2 + sw1 + dT14 (batch 4096, lr 1e-4) | **PASS on both seeds vs GX22le, nothing worse.** s100: crps T 0-1 -0.9, v 0-1 -0.5, vario T -0.4, vshear 0-1 -0.8, tw spd>q90 5-12 -1.2. s200: u 0-1 -0.5, v 0-1 -0.6, T 0-1 -0.9, T 1-5 -0.7, vario T -0.5. **Also PASS vs x2 on both seeds**, so the small knobs add on top of steps 6000. |
| s1.81 | stkA | stkC + batch 8192 | FAIL: crps T 12-18 +0.8 vs GX22le (+0.6 vs x2), even though it had the biggest low-level gains (v 0-1 -1.0, T 0-1 -1.2, vshear 0-1 -1.3). |
| s1.81 | stkB | x2 + lr 2e-4 + ... | dropped before running, because x2lr2 had already failed |

### 4.5 Patterns

1. **There is one training budget, and 12-18 km T sets its limit.** The table below shows how each "more training"
   arm did at 12-18 km.

   | arm | crps T 12-18 |
   | --- | --- |
   | x2 | tied |
   | stkC | tied |
   | b8k | tied |
   | lr2 | tied |
   | x2lr2 | +1.4 |
   | lr4 | +1.4 |
   | stkA | +0.8 |
   | x4 | +2.0 |

   Below 12 km the same arms improve monotonically. So roughly "2x training" is the most that is free.
2. **The best guess for the mechanism.** The fine-tune holds T to the base model through `ft_anchor` above
   `ft_anchor_zmin = 11000`, with `ft_anchor_fade {T = 3000}`. That fade takes the T anchor to 0 by 14 km. Above 14 km,
   stronger training is free to drift. Keeping the anchor (s1.82 / s1.83) should allow lr4-style tropospheric gains
   without the stratospheric cost. **This has not been tested yet.**
3. **The loss-shape knobs are flat.** es, cross_corr, ssr, stability and m were all ties at the current recipe.
   Departure-sampling knobs (depart_prob, depart T scale) trade T tails against T means: 0.85 and 2.0 are too much;
   1.4 is slightly better.
4. **Width cannot change in a fine-tune.** The fine-tune loads the 512-wide base, and `init_widen` only appends input
   columns. A wider model means re-training the base, which belongs in Sprint 2 or on Grace if it is ever worth it.

---

## 5. Changes made

### 5.1 Recipe

| | GX22le (old) | **GX23 (new, s1.85)** |
| --- | --- | --- |
| steps | 3000 | **6000** |
| step_weight | 0.5 | **1.0** |
| depart_var_scale T | 1.7 | **1.4** |
| everything else | | unchanged |
| local train time | ~18 min | ~28 min |

The post-hoc s1.40 lapse map stays in the shipping recipe. Whether it still passes on GX23 is checked by s1.87
(bench-only).

### 5.2 Code (all opt-in, defaults unchanged)

`scripts/global/v3_gxs_chain.sh` gains `GXS_BASE` (default `gx22le`). It lets round 2 screen against GX23. No other
code changed during the sweep. The configs are new files only.

### 5.3 Plan

- **§1.1 "the plan is fluid".** The agent adds, reorders, parks and closes rows itself, and logs each change in §1.2.
- **New §2.6** with rows s1.70-s1.84. The section did not exist in the kit.
- **New s1.85:** recipe adopted (GX23).
- **New s1.86:** Grace kit re-freeze (user gate).
- **New s1.87:** lapse map re-check on GX23.
- **New s1.88:** third seed.
- **§3 g.04 changed:** from GX22le to GX23. It is now marked as a parity run, skipped if SU is short.

---

## 6. What was planned before the Grace stage

Rows are in the order I would run them once the user lifts the pause.

| # | row | what | cost | why |
| --- | --- | --- | --- | --- |
| 1 | s1.87 | GX23 seeds benched with and without the s1.40 lapse map, IGRA DEV 1056 cases | ~10 min, no training | The shipping layer was verified on GX22le, not GX23. |
| 2 | s1.82 | lr 4e-4 with the T anchor kept: fade 6000 (`gxs_lr4f6`), and no fade (`gxs_lr4nf`). Scored vs GX22le, x2 and lr4. | ~2 x 35 min | Tests the anchor hypothesis (§4.5). Success = lr4's tropospheric gains with crps T 12-18 not worse. It was mid-training at the pause; no model was written. |
| 3 | s1.83 | GX23 with the T anchor never fading (`gxs_stkCnf`), vs GX23 | ~35 min (+35 for seed 200) | The cheapest way to put the anchor into the recipe itself |
| 4 | s1.84 | Round 2 on GX23, one change each, screened vs GX23 with a seed-200 confirm on PASS. Arms: members 8, depart_prob 0.55, spec_weight 0.2, derived_weight 0.5, shear_tail_weight 2.0, weight_decay 0 and 1e-3, steps 8000. | 8 x 35 min + confirms | Knobs never screened on the real recipe. Steps 8000 tests whether the optimum moved with step_weight 1.0. |
| 5 | s1.88 | Third seed (300) of GX23 and GX22le | ~1 h | stkC's per-cell gains (0.4-0.9 %) sit near the seed-noise band (0.7 % on one tw cell). |
| 6 | s1.86 | **User gate:** re-freeze the Grace kit: DATA -> `_tle`, CFG -> gx23 (or a round-2 winner), payload dry-run, new freeze json under a new tag, walltime and SU caps doubled for 6000 steps | user plus ~1 h of agent work | The current freeze trains the old recipe on a table that leaks DEV. |
| 7 | s1.45 | P-07 off-network terrain head (0-2.5 km), judged on kNNDM leave-out IGRA (folds built in s1.36) and IAGOS | days | The only physics row still todo. The IAGOS half is blocked. Without it, g.06 (the kNNDM fold array on Grace) is skipped. |
| 8 | s1.35 | IAGOS 0-12 km off-network truth, 2022-23 | blocked | Needs the user to make an IAGOS portal account. |
| 9 | s2.12 | Mode F RK2 vs GRAM-with-GFS on 2023 (ratios only) | needs >= 22 GB free RAM | Run when the machine has the memory. It does not block Grace. |

**Resume command for 2-4:**
1. Rerun `data/kit/v3/gxs/anchor.sh`, `anchor2.sh` and `sweep3.sh`.
2. `sweep3.sh` should now call the committed `scripts/global/v3_gxs_chain.sh` with `GXS_BASE=gxs_stkC`.

The chain skips every finished model, bench and score.

**Decision rule after 2-5:**
- If s1.82 or s1.83 passes, the anchor setting joins the recipe as GX24, with a 2-seed confirm.
- Round-2 winners stack the same way the s1.81 stack did.
- The re-freeze (6) uses whatever the recipe of record is at that point.

### 6.1 The Grace run (§3, done by the user)

| id | what | status / note |
| --- | --- | --- |
| g.01 | upload the payload (years <= 2023) | waits for s1.86 |
| g.02 | venv build and `--help` dry-run on the login node | |
| g.03 | A100 smoke vs the s1.63 parity reference (`--no-amp`, 1e-3 relative) | |
| g.04 | GX23 on 2 seeds | now a parity / reproducibility run; optional if SU is short |
| g.05 | F1a (18-80 km, CPU) on the L137 cache | |
| g.06 | kNNDM fold array for P-07 | only if s1.45 passes |
| g.07 | copy-back, plus write the real SU into the handoff | |

**Open question for review:** Grace has no capacity job left that the local GPU cannot do. Should Grace be used for
something that needs scale instead? Candidates:
- (a) re-training the base model wider (768 / 1024), which the fine-tune cannot do;
- (b) a many-seed ensemble (5+ seeds) to put real CIs on the recipe;
- (c) F1a / 18-80 km work, which is CPU-bound locally.

The kit's rule "Grace buys scale, not ideas" points to (a) or (b), but the sweep has not shown that scale helps
(more training over-fits aloft). An arm worth adding locally first: re-train the base at 768 for a short run and check
that it does not over-fit the same way.

### 6.2 After Grace (Sprint 2)

| row | what | status |
| --- | --- | --- |
| s2.01 | score the Grace checkpoints on DEV; promote only on 2-seed agreement | todo |
| s2.12 | Mode F vs GRAM | todo |
| s2.13 | human gate: write the frozen V3 bundle manifest and stop. No 2026 test unless the user says so. | todo |
| s2.16 | moist lapse coupling | parked |
| s1.47 | split-context 36-80 km model | parked |

---

## 7. Decisions waiting for the user

1. **When to lift the pause** (rows 1-5 above).
2. **Re-freezing the Grace kit (s1.86):** DATA `_tle`, CFG gx23 (or a later winner).
3. **What Grace is for:**
   - a GX23 parity run only;
   - or a scale job (wider base or many seeds);
   - or F1a only.
4. **An IAGOS portal account** for s1.35 / s1.45.
5. **Review of `V3_GRACE_HANDOFF.md`**, then the s2.13 manifest go-ahead at the end.

## 8. Questions for Gemini

1. Is the "fading T anchor" explanation for the 12-18 km T over-fit plausible, or is there a better test? For example:
   - per-height lr;
   - early stopping on 12-18 km T validation CRPS;
   - a height-weighted loss.
2. Given 0.4-0.9 % gains near the seed noise, is 2 seeds plus a 3rd (s1.88) enough before re-freezing, or would you
   require more?
3. For the Grace slot: wider base re-train vs a many-seed ensemble vs F1a. Which would you pick, given that local
   evidence says more optimisation over-fits aloft?
4. Is there any knob missing from §4.3 and §6 row 4 that could plausibly change the recipe by > 0.5 %?
