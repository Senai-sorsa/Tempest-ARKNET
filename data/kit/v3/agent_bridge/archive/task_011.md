# task_011: Why the fine-tune loses upper T spread and polar skill; causes by numbers, then one blueprint

created 2026-12-25 01:46

## Question
Question: why does every fine-tune lose T spread at 12-18 km and gain error in polar winter, and what structural change stops it? Give evidence first, then at most one blueprint.

**Measured (raw, seed 100, 2019-21, against mr16_s100; plan row s1.145, 0x6b and 0x6c)**
- Arm C (clean bank, winds-only anchor): T<q10 12-18 km +4.84 %, p18 above 60 deg 1.21.
- Arm D (same, own balloon T as target): +8.10 % [3.8, 13.3], p18 1.29 [1.11, 1.45]. Error/spread of T 12-18 km: >60N winter 1.45 (CRPS +9.1 %, bias -.85 K), >60S winter 1.56 (+11.0 %, bias -1.29 K), tropics 1.16 (-3.0 %).
- Start net `mr33_siteT10_lw3`: no such loss. Its departures: T x1.4 to 16 km. Fine-tune: x1.7 to 10 km only. Arm F (queued) copies the start net's setting; arm E (training) adds layer loss .3.
- Rows 1991-2018: base data >60N winter 23,961 at 525 points, >60S winter 22,409 at 499; fine-tune data 23,557 at 75 and 3,724 at 13. These are row counts. `balance_groups = true` changes the draw share, which I have not computed.

**1. Causes (part A).** Separate these with numbers, not with argument; CPU, 4 threads, at most 6 GB, and wait while a GPU job waits for RAM:
- (a) departure size, (b) few polar points (memorised sites), (c) a real shift of the target between the two data sets (ERA5 grid T against balloon-paired T, or years or hours), (d) forgetting through learning rate 4e-4 and 4,000 steps, (e) anything I missed, including a fault in my reading.
- Compute the real draw share per belt and season under `balance_groups` (train.py 1605-1626). Read the training `history` in the checkpoints. Check whether the >60S b5 stations are among the 13 points, and whether the loss differs between known and unknown stations.
- Say which cause arm F can decide and which it cannot. Write your forecast for E and F before reading any score of them.

**2. Blueprint (part B), only for the cause that part A supports.** 8 fields, `check-blueprint` COMPLETE, one change against the better of E and F, under 1 h GPU. Forms to compare, not a preference: base rows mixed into the fine-tune batches; a pull toward the start weights; interpolation between start and fine-tuned weights (no training; the closed `weight-soup` mixed seeds or checkpoints of one run, never start with fine-tune: say whether the closure 0tk, 0u5, 0ub, 0vu covers it). For mixing: which target, departure and loss terms do base rows get, and does mixing bring the weak tropical T link of old data back? State why the winner FIXES and does not HIDE. A form that only widens spread is a HIDES.
- Rule in it: the s1.145 rule stays as written, nothing loosened. Add what closes the idea.

**3. Attack your own result:** the strongest reason it is wrong, and the cheapest check that would show it. I do the Crucible afterwards.

Limits: 2019-21 only for scores, fit through 2018. No DEV 2022-23, no locked data. Read-only in the repo; scripts and answer in the outbox. If nothing can be separated, say so.

## Files to read
- `tempest/generator/train.py`
- `configs/rebuild/mr33_ftE_lw3_s100.toml`
- `configs/rebuild/mr33_ftF_dep16_s100.toml`
- `docs/plans/V3_SPRINT_PLAN.md`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
