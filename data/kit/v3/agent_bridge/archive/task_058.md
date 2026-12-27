# task_058: Missing link between temperature steps and wind steps: design

created 2026-12-26 05:10

## Question
Law base may cut false stable-limit crossings but low Ri 3-6 km stays near 24-31 per 1,000, balloons 7.8. Cause named in task_054: T step and wind step of one layer are drawn without the right link. Give one structural design (shared noise source in the noise head, or wind step scaled by the drawn stability), not a post-hoc patch. Needed: measured link in balloons through 2018 by height and belt against arm I and mr33_siteT10_lw3; ceiling check (best low Ri this could reach with both margins kept); 8-field Blueprint; pass rule; code diff for tempest/generator, opt-in. I also owe a verdict on subgrid-wind-stability-gate (task_044): say whether this replaces it.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
