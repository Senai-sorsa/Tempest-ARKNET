# Answer to task_049

answered 2026-12-26 02:11; check it before use

## 1. Answer

No row should run as written. Cancel all 17 trainings of the group (16 fine-tunes and 1 base, including the three s300 trainings in `9_INTEGRATE`): about 7 h GPU and 2 GB.
Add one new run instead (about .5 h GPU): the present fine-tune recipe with the balloon rows of 15 stations left out. It does not need to wait for `stack_base`.
**Do not cancel with dependents:** `pytest_end` hangs on `q7_lso_c1c2_pool` and would be cancelled too. Change its `depends_on` first.

## 2. Evidence

**All rows use the old recipe.** They build on `mr16_s100` (`gxs_lr4nf4k_s100` + `mr16_base.pt` + `depart_bank_le2018`). The present fine-tune, `configs/rebuild/mr33_ftI_noix_lr1_s100.toml` ("arm I"), differs in: init `mr33_siteT10_lw3.pt`, bank `_siteT10`, `layer_weight = 0.3`, `ft_anchor_vars = u, v`, no index inputs, `lr = 1e-4`. A pass on the old recipe would have to be run again.

**A. Mask (`q7_c1mask`, `q7_c1`, `q7_c1c2`)**
- It is not the refuted design. 0xaa refuted `fill_mask` (heights above the balloon top do not count). `op_mask` (`tempest/generator/train.py:199, 1725, 2090`) draws a line across filled gaps in members and target alike.
- Its own precondition is not met. 0x8e and 0x90 asked for tolerance .11 or raw gap flags first. `FILL_TOL` in `train.py` is still the constant .02 for wind.
- .11 is not a clean cure either. Flagged share on 60,000 fine-tune rows through 2018:

| height m | 50 | 100 | 200 | 300 | 500 | 1000 | 5000 | 8000 |
|---|---|---|---|---|---|---|---|---|
| u at .02, % | 36.6 | 38.3 | 37.7 | 34.8 | 17.7 | 4.0 | 12.2 | 15.7 |
| u at .11, % | 49.5 | 51.3 | 54.6 | 43.8 | 23.4 | 8.6 | 22.8 | 31.7 |

  The true gap share is 76-86 % at 50-200 m and 56 % at 300 m (0xa6), so .11 still misses gaps. It also flags real smooth air at 5-8 km, where the ensemble is already too rough. Raw gap flags exist since 0x9c and are the clean way.
- Its target is out of reach. "wind crps 0-1 km measured rows -2 %" is in code u and v on all balloon cases, with no filter for measured rows (`scripts/global/v3_screen_score.py:231`). The stronger cure, real shapes put into the targets (`gapf_ftI_s100`), moved those cells by u -.05 % [-.22, .09] and v +.01 % [-.12, .13].
- The registered order (0xa6) lets the mask follow only if gap fill fails. Gap fill passed its first seed (0xb3).

**B. Faded bank (`q7_c1bank`, and half of `q7_c1`, `q7_c1c2`)**
- The faded and plain banks are the same at 14 km and below (0 donors changed). Changed donors are 4-5 % at 16 km and 14-18 % at 18 km, sd ratio .95-.99. The 0-1 km wind target therefore cannot respond to it.
- The older test S5-006 changed nothing by more than .1 point at 12-18 km (`docs/results/REBUILD_LOCAL_EXPERIMENTS.md:3673-3684`).
- iss.28 stays open. If it is tried again, it belongs in the base stage, on the bank of whichever base wins. That is the one design that waits for the `stack_base` score.

**C. Site effect and stations left out (`q7_lso_*`)**
- "Site share of variance within 20 %" cannot be judged. At the 15 stations the measured share of 0-1 km error variance is about .010 (95 % over stations .001-.021). Two random halves of the flights agree within 20 % only 14 % of the time.
- "Total spread 0-1 km within 3 %" (`lso_c1`) is passed by an arm that does nothing.
- "Cover 0-1 km .88-.92": the seen recipes sit at .871-.874. Any widening passes.
- The T part of the site offset is already out of the present bank (`_siteT10`).

**D. What is still open: how much of the fine-tune gain is place recall?**
- RA38 (2026-12-06, `REBUILD_LOCAL_EXPERIMENTS.md:6119`) found nearly all of it was, on an old recipe: 0-1 km u -3.3 % seen, -.4 % unseen; v -1.8 / +1.0; T -2.4 / -.2.
- Arm I has not been tested. Its CRPS against its own base `mr33_siteT10_lw3`, 2019-21, my count:

| 0-1 km | the 15 stations | the other 29 | seed 200 against 100, the 15 |
|---|---|---|---|
| u | -3.39 % [-5.57, -1.31] | -5.25 % | -.18 % |
| v | -.91 % [-3.23, 1.00] | -1.78 % | -.13 % |
| T | -2.39 % [-5.70, .35] | -2.87 % | -.30 % |

  Mean about -2.2 %. That is the most that recall can explain, and it is well above seed noise.
- The base net need not leave the stations out. It learns from ERA5, which exists everywhere, so a place without a balloon still has it. Only balloon rows and bank donors must go. That saves the base training and allows a paired test against files on disk.
  Small leak: the init was trained with a bank that held these stations (about 2 % of donors, not tied to place).

**E. Files.** Every base file named in these score rows exists or is made by a queued job. `mr16_lso_base.pt` (order 520) and `b5_q7_lso_ref_s100/_s200/_s300` (540, 650, 1830) are the ones still to be made. If 520 is cancelled, every old `lso` row is blocked.

## 3. What could make it wrong

- Arm I uses a quarter of the learning rate and no index inputs, so it may recall places less than RA38's net. That is what the new run measures.
- The site share was measured at stations the net had trained on. At unseen ones it may be larger. The new run's cover shows it; if cover drops clearly, `site_effect` deserves a new row on arm I.
- Gap fill has passed one seed only. If it fails on three, the mask question opens again.
- "Doubt means run" was weighed: a cancelled row here closes a job, not the idea. c1mask has the most doubt left. I cancel it because its target and tolerance are wrong, not because masking is disproved.
- Not checked: whether 15 stations stand for the globe; the memory use of the new run. My CRPS table uses my own fair-CRPS code, not the scorer.

## 4. Next experiment

**New config `configs/rebuild/q7_lso_ftI_s100.toml`** (must exist before the rows are added; it is the only complaint `validate_queue.check` raised for these rows; I changed only the score target afterwards, to a clause the scorer knows):

```toml
# V3 mr.32 q7_lso_ftI_s100: mr33_ftI_noix_lr1_s100 without the balloon rows and bank donors of the 15 left-out stations (--exclude-points)
# Train with --min-year 1991 --max-year 2018; scored raw on 2019-21, those 15 stations only.
base = "configs/rebuild/gxs_lr4nf4k_s100.toml"
seed = 100
init = "models/rebuild/mr33_siteT10_lw3.pt"
depart_bank = "data/train/depart_bank_le2018_siteT10_lso.npz"
ft_anchor_vars = ["u", "v"]
layer_weight = 0.3
ignore_inputs = ["lat", "lon", "ixnao", "ixpna", "ixrmm1", "ixrmm2"]
lr = 1e-4
```

**Rows** (orders 531-535 are free; about .13 GB; seed 100 because the paired reference is seed 100):

```json
{"id": "siteT10_lso_bank", "idea_id": "baseline-through-2018", "plan_row": "mr.32", "priority": "3_SEC_C1C2", "order": 531, "lane": "cpu_light", "threads": 4, "ram_gb": 6, "max_hours": 0.5, "depends_on": [], "out": "data/kit/v3/q7/siteT10_lso_bank", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_site_banks.py --tropics-first-year 2010 --drop-points data/kit/v3/q7/lso_points.txt --banks-t data/train/depart_bank_le2018.npz=data/train/depart_bank_le2018_siteT10_lso.npz --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "q7_lso_ftI_s100_train", "idea_id": "baseline-through-2018", "plan_row": "mr.32", "priority": "3_SEC_C1C2", "order": 532, "lane": "gpu", "threads": 6, "ram_gb": 10, "max_hours": 2, "depends_on": ["siteT10_lso_bank"], "out": "data/kit/v3/q7/q7_lso_ftI_s100_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle2018.npz --out models/rebuild/q7_lso_ftI_s100.pt --min-year 1991 --max-year 2018 --config configs/rebuild/q7_lso_ftI_s100.toml --exclude-points data/kit/v3/q7/lso_points.txt", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/q7_lso_ftI_s100.pt"}
{"id": "q7_lso_ftI_s100_bench", "idea_id": "baseline-through-2018", "plan_row": "mr.32", "priority": "3_SEC_C1C2", "order": 533, "lane": "gpu", "threads": 6, "ram_gb": 8, "max_hours": 0.5, "depends_on": ["q7_lso_ftI_s100_train"], "out": "data/kit/v3/q7/q7_lso_ftI_s100_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/q7_lso_ftI_s100.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_q7_lso_ftI_s100", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_q7_lso_ftI_s100.npz"}
{"id": "q7_lso_ftI_s100_score", "idea_id": "baseline-through-2018", "plan_row": "mr.32", "priority": "3_SEC_C1C2", "order": 534, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["q7_lso_ftI_s100_bench"], "out": "data/kit/v3/q7/q7_lso_ftI_s100_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row mr.32 --base b5_mr33_ftI_noix_lr1_s100 --arm b5_q7_lso_ftI_s100 --target 'crps 0-1 km -.5 %; cover 0-1 km .88-.92' --stations data/kit/v3/q7/lso_stations.json --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "q7_lso_ftI_s100_vs_base_score", "idea_id": "baseline-through-2018", "plan_row": "mr.32", "priority": "3_SEC_C1C2", "order": 535, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["q7_lso_ftI_s100_bench"], "out": "data/kit/v3/q7/q7_lso_ftI_s100_vs_base_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row mr.32 --base b5_mr33_siteT10_lw3 --arm b5_q7_lso_ftI_s100 --target 'crps 0-1 km -.5 %; cover 0-1 km .88-.92' --stations data/kit/v3/q7/lso_stations.json --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```

The scorer's own PASS / FAIL word means nothing for these two. Read the u, v, T 0-1 km mean and its range.

**Rule, written first.** P = that mean against arm I (first score). G = that mean against the base (second score).
- **Mostly recall:** P at least +1.1 % with its range above 0. The balloon gain is then reported for seen and unseen places separately, and no station-fitted gain is called global.
- **Carries over:** P at most +.6 % and G at most -1.1 % with its range below 0.
- **Anything else:** undecided; one more seed (200) and pool.
- **Cover:** a drop of more than .02 from arm I's .872 opens a row for spread at unseen places.
- **My forecast:** P between +1.5 and +2.5 %, mostly recall.
- If `stack_base` wins and the fine-tune moves onto it, repeat once on the final recipe.

**Mask, only if gap fill fails its three seeds:** arm I + `op_mask` driven by raw gap flags from the gap-fill archive (new code), judged by the gap-fill mast rules, not by -2 % CRPS.

**Order of work for Main**
1. Change `depends_on` of `pytest_end` from `q7_lso_c1c2_pool` to the last job kept in the queue (today `q7_nd64_s200_score`, order 3030).
2. Cancel the rows below one by one, or with dependents only after step 1.
3. Write the config, then add the five rows.

**One line per training row** (its bench, score and pool rows go with it)

| order | row | verdict | reason | waits for `stack_base`? | GPU h |
|---|---|---|---|---|---|
| 370 | q7_c1mask_s100 | CANCEL | tolerance not fixed; target -2 % where the stronger cure gave -.05 / +.01 %; follows only a gap-fill failure | no, waits for gap fill | .42 |
| 400 | q7_c1bank_s100 | CANCEL | banks equal up to 14 km, target at 0-1 km | a base-stage redesign would | .42 |
| 430 | q7_c1_s100 | CANCEL | sum of the two above | no | .42 |
| 460 | q7_c1c2_s100 | CANCEL | same target; old recipe | no | .42 |
| 490 | q7_c1c2_s200 | CANCEL | second seed of 460 | no | .42 |
| 1580 | q7_c1c2_s300 | CANCEL | third seed of 460 | no | .42 |
| 520 | mr16_lso_base | CANCEL | base learns from ERA5, no need to leave stations out | no | .5 |
| 530 | q7_lso_ref_s100 | REDESIGN | becomes `q7_lso_ftI_s100` above | no; repeat once on the final recipe | .42 |
| 640 | q7_lso_ref_s200 | CANCEL | only if the new run is undecided, then on arm I | no | .42 |
| 1820 | q7_lso_ref_s300 | CANCEL | as 640 | no | .42 |
| 550 | q7_lso_c1_s100 | CANCEL | target passed by doing nothing | no | .42 |
| 660 | q7_lso_c1_s200 | CANCEL | second seed of 550 | no | .42 |
| 580 | q7_lso_c2_s100 | CANCEL | site share .010, halves agree 14 % of the time | no; new row only if cover drops > .02 | .42 |
| 690 | q7_lso_c2_s200 | CANCEL | second seed of 580 | no | .42 |
| 610 | q7_lso_c1c2_s100 | CANCEL | same target as 580 | no | .42 |
| 720 | q7_lso_c1c2_s200 | CANCEL | second seed of 610 | no | .42 |
| 1840 | q7_lso_c1c2_s300 | CANCEL | third seed of 610 | no | .42 |
