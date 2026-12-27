# task_032: Two short reviews: gap fill at 100-300 m only (iss.54), and the true-top mask for ftK

created 2026-12-25 14:52

## Question
Part 1. Crucible: `gap-fill-100-300m` (author Main, critic you).
Your `balloon-gap-report-fill` was screened by its own rule: 133 stations, fit 2017-18, judged on 2019 at left-out stations. FAIL: at 50 m clearly worse than the line, +.06 m/s [.01, .10]. Better at 100 / 150 / 200 m by -.08 [-.15, -.01] / -.11 [-.18, -.04] / -.09 [-.14, -.04]; 95 % of the missing 100-10 m step came back (line 1.22, fill 1.75, high-res 1.78). By day the error leaned the wrong way at 100 m: +.11 [-.04, +.27], 8 stations.
I closed it as written and wrote a separate rule for a version that never touches 50 m, to be judged once on 2020-21 flights, which nobody has read for this question. Do not read them.
A. Attack it: is this a fair new test or a gate moved after the fact? Is rule line 3 strong enough? Does a deterministic fill that restores mean speed lower the vector error by day at all, or only the bias?
B. Can the raw gap flag for 1991-2016 be trusted (reporting habits changed), and does the ERA5 weight hold there? Name a check that does not need high-resolution flights.
C. Verdict: build after a PASS, or go straight to the mask arm with raw gap flags.

Part 2. `ftK` trains every height on balloon rows. Its mask is almost inert: `build_balloon_ft.blend()` fades the departure to 0 over 2 km above the balloon top and then writes ERA5, so 99.8 % of 667,358 rows count as full to 18 km. True shares of finite balloon winds: 9 km .77, 12 km .82, 14 km .67, 15-16 km .63, 18 km .59; T .54-.57 at 15-18 km; RH .33.
D. Variant `ftKm`: the mask ends at each sounding's true top. Balloons are lost more often in strong wind, so the mask thins the strong-wind tail; ERA5 above the top thins the spread. Which error is larger at 12-18 km for u, v and for T? Numbers, with ranges.
E. Is there a cure for the selection (weight by the chance of reaching the height, for example) that stays stable at 15-18 km? Verdict: ftKm, ftKm with weights, or leave ftK as it is. ftK seed 1 is queued behind the V3 stack.

Limits: fit through 2018 unless said otherwise, look at 2019-21 only, no holdout stations, towers judge only (D-20), CPU, 4 threads, under 2 GB. No blend, inflation or after-the-fact patch as a cure (HIDES).

## Files to read
- `data/kit/v3/iss54/rule_gap_screen.md`
- `data/kit/v3/iss54/gap_screen.py`
- `data/kit/v3/iss54/gap_screen.json`
- `data/kit/v3/iss54/rule_gap_screen_100up.md`
- `scripts/global/build_balloon_ft.py`
- `configs/rebuild/v4_ftK_s100.toml`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
