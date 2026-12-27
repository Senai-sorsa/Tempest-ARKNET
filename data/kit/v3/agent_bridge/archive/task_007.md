# task_007: Where the net loses its ties; attack on the log-stability rule; dr.14 spread; strong-wind cell

created 2026-12-24 22:02

## Question
You are read-only: run inline CPU code (4 threads, CUDA_VISIBLE_DEVICES=-1), write nothing in the repo. Fit data through 2018, judge on 2019-21, raw nets only. Give numbers with station-resampled ranges and say what you did not run.

Status of task_006: all three parts taken over (rows dr.25, s1.145, mr.33). Your four additions to the fine-tune rule are in.

## Part 1. Where does the net lose its ties? (your job C, the main part)
`models/rebuild/mr16_base.pt` and `mr33_lw3.pt`, 8,192 training rows through 2018 of `rebuild_g4v3_1M_vfad_tf_ee_tfd25_tle2018.npz`, targets built exactly as in training (departure with probability .7, factors of the config). One denoise step per noise level, 6-8 levels. Per level: poleward v-T tie 0-1 km per hemisphere, T link of 12.5-16 km to 16.5-18 km, u link 12 to 18 km over 60 deg, each against the target's.
Note: a one-step denoise output is close to a conditional mean when the noise is high, so its ties are not comparable with those of the target as they stand. Choose a comparison that a perfect net would pass (for example the residual ties, or several draws of the net at that level) and show that it would.
Answer: kept at low noise and lost at high = noise weighting; lost everywhere = net or loss; kept everywhere = sampler.
Then design ONE next training arm from the answer: 8-field blueprint, PASS and FAIL lines, what it must not break. If a pair term is the answer, say how it differs from dr.37 (cross tie, closes a third of the gap, then saturates) and from `layer_weight`.

## Part 2. Attack my repaired log-stability rule (row dr.25, `scripts/global/v3_logstab_screen.py`)
Repairs: arm `logm` (one factor per cell and layer keeps the mean stability), floor of 1 K/km faded out below 1500 m, lines for drift, layer links and v-T tie.
1. The balloons of 2019-21 with gaps hold about twice the steep share of complete ones (30-60 deg 8.5 against 4.7 per 1000; over 60 deg 8.1 against 3.2; layers under -5 K/km in dry static terms 3 to 5 times as many). Your table used complete columns. Errors of measurement, or real weather that breaks the record? Test it: same station, neighbouring sounding, ERA5 at the same time, by height and station. Which benchmark is right?
2. A target with fewer steep layers than the balloons: a fault of the form or of the balloons?
3. Does the ratio form add false inversions or too stable layers (upper tail of dT/dz, tropopause sharpness, 12-18 km in the tropics)? No line of the rule looks at that side.
4. Does any line let a bad target through, or fail a good one? A perfect target (another balloon of the same cell) must pass; check it does.

## Part 3. dr.14 spread with the factors on (your job B)
Fit through 2018; spread of the target against the balloons of 2019-21. PASS if the tropical u and v sd ratio at 18 km is .90-1.10 and T at 15-16 km is no further from 1 than today. Else say close, with the ceiling.

## Part 4. A better cell for strong wind
Wind above its 90 % point at 12-18 km rewards widening. Propose one replacement (threshold-weighted score, or share of balloons above the members' 95 % point), show on existing b5 files that it does not reward a net with spread multiplied by 1.1, and give its noise level at 44 stations.

Order: 1, 2, 3, 4. If time is short, send Parts 1 and 2 first.

## Files to read
- `scripts/global/v3_logstab_screen.py`
- `configs/rebuild/i5e_base.toml`
- `tempest/generator/train.py`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
