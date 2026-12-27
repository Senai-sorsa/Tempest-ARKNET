# task_051: Crucible: joint gap-fill + wind-draw arm, gap-fill side effects, airport boost code

created 2026-12-26 01:00

## Question
Attack these new rows before they train (rules are in the plan, rows s1.145 (0xb3) and mr.44 (0xb2)); you are the critic, Main is the author.

A. `gapwd4_ftI_s100`: gap-filled fine-tune file plus wind draw .4 (`configs/rebuild/gapwd4_ftI_s100.toml`). Main hopes the shear lost by the smaller draw (100-500 m, -6.5 %) is partly returned by the gap fill (10-100 m step up). The layers differ. From the saved b5 and `ll_` files of `gapf_ftI_s100`, `ft_wd4_s100` and `mr33_ftI_noix_lr1_s100`, compute mean shear at 100-500 m for each and an additive forecast for the joint arm. If the forecast misses the -3 % line clearly, name the draw size (.5, .6, .8?) or a height-limited draw that meets both the variance lines and the shear line, with a ready config.
B. The gap fill raises peak shear 0-3 km from .0348 to .0370 (obs .032) and forest 30 m wind error by 2 %. Which rows and layers cause this? Is there a fill that keeps the 10-100 m step without it?
C. `mr44_swap_aw10`: read the diff of `tempest/generator/train.py` (option `airport_low_boost`) and `tests/test_ground_swap.py` against your specification in task_045. Wrong rows, wrong columns, wrong scale, or a validation loss that now picks a different epoch?
D. Why is the airport swap so much weaker when it is made in the level loss (`mr44_swap_v2`, day swing .36) than in `w10_v2` (.48)?

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.

E. Added 2026-12-26: `ft_wd4_s100` also makes mast wind CRPS worse (open masts 30 m +2.69 %, 100 m +1.87 %; coast masts 100 m +3.02 %) while forest 30 m (-4.26 %) and land 10 m (-1.84 %) gain (`data/kit/v3/q7/ft_wd4_s100_low_score.json`). Is this spread or mean, and would a draw left at its old size below about 300 m avoid it?
