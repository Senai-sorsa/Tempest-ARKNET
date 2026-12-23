# Gemini prompts, 2026-12-23, set 2

One new Task Mode chat per prompt. Add the repo by the URL of its `gemini-research` branch. Attach two files: `STATE.md` (in this folder) and the problem file named over the prompt. Paste the block.

End each chat with: `/giveclaude continue - keep the JSON idea list complete, list dead ends with reasons`. Save the answer, then follow `../USING_GEMINI.md` section 5.

## 1. Attach 1_ground_layer.md

```text
/AI-innovate deep Make the lowest 200 m of a global ensemble atmosphere generator far more accurate and far more useful for Monte Carlo flight simulation than it is today, at any place on Earth, including places with no weather record.

The attached 1_ground_layer.md is the problem, with numbers. STATE.md gives the tool and its limits. Both win over older documents in the repo.

HOW TO WORK
1. First read only the two attached files and the code (tempest/generator/, tempest_arknet/api.py, tempest/output/). Before reading any of our notes on solutions, write your own account of why this layer fails, and list the assumptions built into the present design. For each assumption, say what becomes possible without it.
2. Then search widely: other sciences, engineering, statistics, machine learning, and fields that have nothing to do with weather but share the mathematical shape of the problem. Nothing in the present design is fixed, including what the model takes in, what it puts out, how height is represented, how chance enters and what it learns from.
3. Only then read TRIED.md, docs/ideas/ and docs/results/, to drop repeats and to build further where our attempts stopped short.

THE BAR: we want a large step, not a few percent. Prefer an idea that changes what the tool can do over one that tunes what it does. An obvious first answer of a specialist in this field is welcome as a baseline, but it is not the deliverable.

GIVE ME 4-6 blueprints that differ in kind from each other, at least one of them high-risk and high-gain. For each: the insight in two sentences, mechanism, equations, files and functions touched, what a flight simulation user gains, which numbers in the problem file move and by how much, what gets worse, what data it needs (link, licence, size), and a first test under 1 hour on one laptop that could kill it, with its pass rule set in advance. Test the mechanism on a toy case in your sandbox where you can and report the numbers. Attack your own best idea as hard as you can. Mark every claim as sourced (link), derived, tested in sandbox, or guess. Then repeat the ideas as one JSON list with the fields title, issues (ids from docs/ideas/issues.jsonl or the problem file codes), evidence, kind, mechanism, targets, levers, change, cost, pass_rule, overlap, risk.

HARD LIMITS: STATE.md section C. A source under a non-commercial licence may judge but never be fitted on or shipped. Base claims on the attached files, the repo and sources you link; if something is missing, say so.
```

## 2. Attach 2_full_profile.md

```text
/AI-innovate deep Turn separately built parts into one continuous 0-80 km atmosphere: every member a single physically consistent random column of wind, temperature, humidity, pressure and density, with honest spread and limits at every height, and no accuracy lost in any part.

The attached 2_full_profile.md is the problem, with numbers. STATE.md gives the tool and its limits. Both win over older documents in the repo.

HOW TO WORK
1. First read only the two attached files and the code (tempest_arknet/api.py, tempest/generator/, tempest/output/). Write your own account of what a single 0-80 km draw would have to be, mathematically and physically, then where the present chain departs from it, and which assumptions of the design cause that.
2. Search widely, inside and outside atmospheric science: any field that has to join models, data sources or scales of different quality into one consistent random object. Nothing in the present design is fixed; the chain may be kept, changed or replaced.
3. Only then read TRIED.md, docs/ideas/ (including docs/ideas/upper_levels_2026-12-22/) and docs/results/, to drop repeats and to build further.

THE BAR: we want the finished product, not one more repair. A good answer is an architecture plus the order to build it in, where each step can be tested alone and is kept only if nothing below gets worse.

GIVE ME:
A. 2-4 architectures that differ in kind. For each: the insight, how chance is shared over height, how physics between T, pressure, density and wind is kept, how it handles the data running out with height, equations, files and functions touched, expected change in the numbers of the problem file, what gets worse, one-GPU cost.
B. For your recommended one: a build plan in steps, each with a test under 1 hour that could kill it and its pass rule set in advance, plus the one whole-profile scorecard (0-80 km, scored as one product) that decides the whole thing.
C. A table of every item A-E of the problem file: solved by which step, partly solved, or not solved and why.
Test the key mechanism on a toy column with known correlations in your sandbox and report the numbers. Attack your recommendation as hard as you can. Mark every claim as sourced (link), derived, tested in sandbox, or guess. Then repeat the ideas as one JSON list with the fields title, issues, evidence, kind, mechanism, targets, levers, change, cost, pass_rule, overlap, risk.

HARD LIMITS: STATE.md section C. Base claims on the attached files, the repo and sources you link; if something is missing, say so.
```

## 3. Attach 3_body_realism.md

```text
/AI-innovate deep Make a small one-step ensemble generator produce real atmospheric columns from 0 to 18 km: right ties between variables and heights, right turbulence and extremes, and skill that carries to places it has never seen.

The attached 3_body_realism.md is the problem, with numbers. STATE.md gives the tool and its limits. Both win over older documents in the repo.

HOW TO WORK
1. First read only the two attached files and the code (tempest/generator/, tempest/output/, scripts/global/v3_post_stack_snap.py). Write your own account of why the training does not give these properties, and show it with numbers where you can.
2. Search widely, including fields outside weather that learn joint structure, rare events or transfer to unseen cases. Model, loss, noise, targets and data are all open.
3. Only then read TRIED.md, docs/ideas/ and docs/results/LEDGER_REPORT.md, to drop repeats and to build further.

THE BAR: an idea is strong if it removes several faults and several of our post steps at once.

GIVE ME 3-5 blueprints that differ in kind. For each: the insight, mechanism, equations, files and functions touched, which numbers move and by how much, which level scores may get worse, one-GPU cost, which post steps it retires, and a test under 1 hour that could kill it, with its pass rule set in advance. Test on a toy problem in your sandbox (two correlated variables, 32 random inputs, same loss) and report the numbers. Attack your own best idea. Mark every claim as sourced (link), derived, tested in sandbox, or guess. Then repeat the ideas as one JSON list with the fields title, issues (ids from docs/ideas/issues.jsonl), evidence, kind, mechanism, targets, levers, change, cost, pass_rule, overlap, risk.

HARD LIMITS: STATE.md section C. Changes are inside the model, loss, noise or data. "More width, depth or steps" and "raise a loss weight" are closed. Base claims on the attached files, the repo and sources you link; if something is missing, say so.
```

## 4. Attach 4_flight_use.md

```text
/goal deep Find the best ways to turn ensemble atmosphere members into trustworthy flight risk answers: landing areas, launch windows and campaigns, weather along a path, rare design loads and launch-day updates.

The attached 4_flight_use.md is the problem, with numbers. STATE.md gives the tool and its limits. Both win over older documents in the repo. Repairs of finished output are allowed.

HOW TO WORK
1. First read the two attached files and the code (tempest_arknet/, tempest_weather_v2/obs.py). Group the faults by shared cause and say which single change would remove the most of them.
2. Search widely: range safety, reliability engineering, finance and insurance, hydrology, data assimilation and any other field that samples rare or time-linked events. Primary sources with links.
3. Then read TRIED.md, docs/ideas/ and docs/reviews/ to drop repeats.

GIVE ME: a ranked list of 6-10 ideas, at least three of which would give users a capability they do not have now. For each: the insight, mechanism, equations, files and functions touched, the gain for a user, what gets worse, data needed (link, licence, size), and a test under 1 hour with its pass rule set in advance. Say how each can be judged when we hold no flight data. Try to refute your top three with the best counter-evidence. Mark every claim as sourced (link), derived, tested in sandbox, or guess. Then repeat the ideas as one JSON list with the fields title, issues, evidence, kind, mechanism, targets, levers, change, cost, pass_rule, overlap, risk.

HARD LIMITS: STATE.md section C. Base claims on the attached files, the repo and sources you link; if something is missing, say so.
```
