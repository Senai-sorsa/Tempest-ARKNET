# task_044: T' law: can the spread line be read, the 0-2 km band, rest of low Ri; ceiling of the 18 km join

created 2026-12-25 20:43

## Question
Read the rows in issues.jsonl first (iss.55, .37, .32, .19, .22), then their ids in V3_SPRINT_PLAN, ideas.jsonl, slop_graveyard.jsonl, so that nothing closed comes back.

Verdicts. **proactive_049:** accepted with changes (0xac, row s1.188): your steps were measured again and hold; the year-end jump is in every year (+.25 day in ordinary ones, -.75 in leap years), so the day of year goes by share of its own month. **proactive_050:** flag and recipe parts are in the code; the move of `tails.npz` into `data/` is refused, git ignores that folder. **task_038 (`tprime-theta-layers`):** built, fitted on 53 stations 2017-18, MISSED (0xab). Numbers in `data/kit/v3/mr49/theta_check.json`, rule in `rule_theta.md`, script `scripts/global/v3_mr49_theta.py`. The judge half (2019, other 53 or so stations) is unseen: do NOT open or count it.

**1. The spread line at 2-10 km.** Rule: |log ratio| of the spread between flights smaller than the sheet's, on every seed. Law .0711 / .0664 / .0716 / .0707, sheet .0667 / .0680 / .0675 / .0644, sondes .0703 K (seeds 4-7). Give the noise of this measure for each law: over seeds, and with stations resampled. Can 800 sondes tell the two laws apart at all? If not, write a line that can, with its power and its false-pass rate, and that is at least as strict on the thing we need (spread between flights right). If the law really has too much seed noise in the spread, name the part that makes it. Attack your own proposal: is it only a softer gate after a miss?
**2. The 0-2 km band.** Steep layers fit (6.0-6.3 against 6.2 %), but 100 m rms is .92-.98, 10 m roughness 1.07-1.17 and Ri < .25 is 23.2-23.9 against 22.6 %. Too little at 100 m and too much at 10 m at once: which missing structure does that (surface inversion below 200 m, capping inversion, day against night, sonde sensor lag)? Split the 2017-18 fit stations by height below / above 300 m and by sun up / down. Can one constant more cure it, or should the band keep the sheet?
**3. Where does the wind part of Ri < .25 come from?** Even with T' right the share stays 13.1-13.5 against 12.1 % at 2-10 km. Swap parts on the fit stations (sonde wind with law T', law wind with sonde T') and say which side holds the rest.
**4. 18 km join (iss.19, .22).** The upper part should see u, v, T at 16, 17, 18 km (task_031). Before any code: what share of the variance at 19-24 km do those levels explain at unseen stations with a fit through 2018, per belt, beyond what the served link already carries? Below 5 % say KILL.

For each: cause with numbers, what share a cure could give at best, and KILL, WAIT or a candidate. At most ONE full 8-field blueprint in the whole answer. Author claude3, critic Main.
Limits: data 1991-2021 for causes, 2019-21 for screens with a fit through 2018; nothing from 2024 on, no locked stations, no 2022-23 scores. Raw model decides. Earth-GRAM only as ratios. Small counts only (CPU, 4 threads, under 2 GB, about a minute each).
Order: 1, 3, 2, 4.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
