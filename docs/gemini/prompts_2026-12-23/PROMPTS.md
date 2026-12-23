# Gemini prompts, 2026-12-23

How to use: Task Mode, a new chat per prompt. Add the repo by its branch URL (`.../tree/gemini-research`) and attach [`STATE.md`](STATE.md) from this folder. Paste one block. No other file is needed; the rest is on the branch. Order: 0, 1, 2, 3; prompt 4 when the 0-80 km setting is built.

At the end of each chat: `/giveclaude continue - keep the JSON idea list complete, list dead ends with reasons`. Save the answer and the handoff file, then follow `docs/gemini/USING_GEMINI.md` §5.

## 0. The wind near the ground does not know the time of day

```text
/goal deep Give a small ensemble atmosphere generator a correct daily cycle of wind in the lowest 1 km, at sites with and without any weather record.

READ FIRST: the attached STATE.md, sections A, C, E, G, H, J. It and RESEARCH_BRIEF.md win over older documents where they disagree. Then: docs/results/report-2026-12-23.md sections G0, G1, G6, G8 and T9; docs/plans/V3_SPRINT_PLAN.md row s1.217; tempest_arknet/api.py (_columns, _site_columns, profile, monte_carlo); tempest/output/global_atmosphere.py.

THE WALL: real 10 m wind is weak at night and strong in the afternoon; the served model is flat (.02 of the real cycle at airports) and the better, not yet served, recipe has a quarter. Higher up the cycle changes sign (night jet), so one factor on the whole column is wrong.

PRESENT PLAN (s1.217, not built), please try to beat or refute it: a wind-speed offset table over solar hour x height 10-500 m x month group x latitude belt, with a free sign.

QUESTIONS
1. Why would a generator trained on ERA5 and then balloons, both given the hour, lose the 10 m cycle? Name a test under 1 hour that separates the causes (training data mostly 00 and 12 UTC, the loss, the inputs, the post steps).
2. How large is the cycle of 10 m and 100 m wind in ERA5 against real observations, by climate and season? Sourced numbers.
3. What sets the amplitude, the peak hour and the height where the sign turns (roughness, stability, season, latitude, terrain, coast), so it can be predicted where there is no record? All of these must come from data we can ship.
4. How should members carry it: a shift of the mean only, or also a spread and calm share that change with the hour, and ties to T and to the night inversion?
5. Which open data with hourly wind at heights in 10-1000 m up to 2021 (masts, lidar, profilers) could fit or judge the height shape? For each: link, sites, heights, years, licence, size. Open every link.

GIVE ME: a recommended method with equations, fallback for sites without data, 3-5 testable ideas each with a pass rule set in advance, the expected change at 10, 100 and 300 m, what gets worse and a test under 1 hour, and the dataset table. Try to refute your own recommendation with the best counter-evidence. Mark every claim as sourced (link), derived, tested in sandbox, or guess. Then repeat the ideas as one JSON list with the fields title, issues (ids from docs/ideas/issues.jsonl and STATE.md section I), evidence, kind, mechanism, targets, levers, change, cost, pass_rule, overlap, risk.

HARD LIMITS: STATE.md section C. A source under a non-commercial licence may judge but never enter a shipped table. Based only on the attached file, the repo and sources you link; if something is missing, say so.
```

## 1. One continuous 0-80 km atmosphere

```text
/AI-innovate deep Make separately built parts of a 0-80 km atmosphere generator behave as one continuous random draw, without losing accuracy in any part.

READ FIRST: the attached STATE.md, sections A, C, D, G, H. It and RESEARCH_BRIEF.md win over older documents where they disagree. Then: docs/ideas/upper_levels_2026-12-22/one_model.md; tempest/output/strat_ext.py (links, sample); tempest/output/upper_f1a.py (corr_eps, draws_TUV); tempest/output/global_atmosphere.py (noise, sample, chain_mix_step); tempest_arknet/api.py (_extend_top, _strat_ext, monte_carlo); tempest/generator/model.py (Generator); TRIED.md; docs/ideas/issues.jsonl.

THE WALL: joins are free of visible steps, yet members are far too smooth at 13-20 km in every belt, the upper part of a member hardly depends on its lower part (-.07 against -.44), and errors at the 18 km top travel up to 34 km. A single 0-80 km net in emulation was level overall and worse exactly at 18 km.

OUR GUESS, please try to refute it: the random numbers of the generator describe one smooth column pattern, and each part above adds its own independent noise, so the vertical correlation is set by the design instead of by data.

QUESTIONS
1. What sets the correlation of levels 3 km apart in this chain? Derive it from the noise path and say which term makes it too high at 14-17 km in the tropics, where balloons show about zero.
2. Which form of shared randomness across parts (one random state for the whole column, a process in height, a state passed upward, residual columns, something from another field) gives the right correlation at all distances AND leaves each level's distribution as it is?
3. How can training the 0-18 km generator with levels to 34 km avoid the loss at 18 km that the emulation showed?
4. How should polar warmings and the QBO, errors shared for weeks by many stations, enter the random state?

These are changes inside the model or its noise, not smoothing of finished output.

GIVE ME 2-4 blueprints. For each: mechanism, equations, file and function touched, which numbers of STATE.md section D move and by how much, what gets worse, a test under 1 hour on one laptop that could kill it, and the closest idea in TRIED.md or section H with the difference. Check each on a toy column in your sandbox with known correlations and report the numbers. Mark every claim as sourced (link), derived, tested in sandbox, or guess. Name the idea you trust least. Then repeat the ideas as one JSON list with the fields title, issues (ids from docs/ideas/issues.jsonl and STATE.md section I), evidence, kind, mechanism, targets, levers, change, cost, pass_rule, overlap, risk.

HARD LIMITS: STATE.md section C. An idea that needs years after 2021 for fitting, or anything after 2023, is out. Based only on the attached file, the repo and sources you link; if something is missing, say so.
```

## 2. The lowest 100 ft

```text
/goal deep Find the most accurate practical way to give wind speed, wind direction, temperature, humidity and pressure at 2, 10 and 30 m, with honest ranges, for any launch site, from a model that has levels at 10 m and 50 m.

READ FIRST: the attached STATE.md, sections A, B, C, E, G, H. It and RESEARCH_BRIEF.md win over older documents where they disagree. Then: tempest_arknet/api.py (_columns, _site_columns, profile, monte_carlo); docs/plans/V3_SPRINT_PLAN.md rows s1.205, s1.208, s1.209, s1.210; docs/ideas/upper_levels_2026-12-22/scripts_flight/z2_site_blend.py; docs/reviews/GEMINI_PROMPT_10M_WIND.md and docs/reviews/triage/GEMINI_10M_WIND_TRIAGE.md (already asked and answered; do not repeat).

CONTEXT: rockets leave the rail in this layer, so the wind there matters most. Climatology (no weather known) and day of launch (pad measurement and forecast known) are two separate problems; answer each apart. Repairs of finished members are allowed here.

QUESTIONS
1. Wind between 2 and 50 m: which form is best when only the values at 10 m and 50 m and a rough stability are known (log law, stability functions, power law, very stable and calm cases where similarity theory fails)? Give the published errors by stability class, and where each form breaks down.
2. Roughness and exposure: how to get a direction-dependent roughness or exposure for any site from free global data, without a mast there?
3. Calm wind and gusts: how to give the right share of calm hours and a gust range per member, consistent with the mean wind? Airport instruments report calm below a threshold; how is that handled as truth?
4. Instruments: balloon, airport and mast values at the same place differ. How should a model fitted on one be judged on another, with honest 90 % ranges?
5. Data: list open mast, tower and surface datasets with levels in 2-50 m, up to 2023. For each: link, sites, heights, variables, years, licence, size, how to get it. Open every link; leave out what you could not open. We hold two Tall Tower masts, ARM, Cloudnet and airport reports at 19 sites.
6. Surface inversions: how do T, humidity and wind change together in the lowest 30 m at night, and which simple relation holds across climates?
7. Ground ranges (report section G7): at 136 balloon sites the served 5-95 % range holds 79 % of T, 74 % of humidity and 81 % of density where 87 % would be honest, and each site has its own fixed offset (sd 1.8 K, 8.8 humidity points) that members do not know. How should the range be widened, or the offset predicted from free global data, where there is no record?

GIVE ME: a recommended method per mode with equations and fallback rules; the dataset table; 3-6 testable ideas, each with the expected gain at 2, 10 and 30 m, a pass rule set in advance, what gets worse, and a test under 1 hour. Try to refute your own recommendation with the best counter-evidence. Primary sources with links. Mark every claim as sourced, derived, tested in sandbox, or guess. Then repeat the ideas as one JSON list with the fields title, issues (ids from docs/ideas/issues.jsonl and STATE.md section I), evidence, kind, mechanism, targets, levers, change, cost, pass_rule, overlap, risk.

HARD LIMITS: STATE.md section C. Based only on the attached file, the repo and sources you link; if something is missing, say so.
```

## 3. Realistic members: detail and ties between variables

```text
/AI-innovate deep Make a small one-step ensemble generator learn sharp vertical detail and the ties between wind and temperature that its training targets already contain.

READ FIRST: the attached STATE.md, sections A, C, F, G, H. It and RESEARCH_BRIEF.md win over older documents where they disagree. Then: tempest/generator/model.py (Block, Generator, energy_score, afcrps); tempest/generator/train.py; scripts/global/v3_post_stack_snap.py; docs/results/LEDGER_REPORT.md; TRIED.md; docs/ideas/issues.jsonl (iss.07, .12, .16, .17, .19, .20).

THE WALL: each level's distribution is good, but the columns are not real columns. The v-T tie is .32 in the training targets and .10 in the members. Turbulent layers are 9 times too common because wind and T are paired almost at random. The low-high T see-saw is missing. We repair this afterwards by reordering members, and each repair disturbs another one.

OUR GUESS, please try to refute it: a score per level plus weak whole-column terms, 32 random numbers and few samples per row give almost no gradient for cross-variable structure.

QUESTIONS
1. Why does this loss not learn a correlation of .3 between two variables? Show it with numbers: gradient size and variance of the energy, variogram and CRPS terms for this case, against the number of samples per row.
2. Which training signal makes a one-step generator learn joint structure without blurring or narrowing the single levels? Look at scoring rules on projections or patches, conditional or autoregressive factorisation in height, kernel scores on physical quantities (Richardson number, lapse rate, shear), flow or diffusion teachers distilled to one step, and methods from other fields.
3. Can the noise input or the output layer make the ties likely by construction, for example T and wind from shared physical modes, thermal-wind balance outside the tropics, or stability as an output variable?
4. Which of our post steps would become unnecessary, and how would we test that?

These are changes inside the model, loss or noise. The present post steps stay as the reference to beat.

GIVE ME 2-4 blueprints. For each: mechanism, equations, file and function touched, which numbers of STATE.md section F move and by how much, the level scores that may get worse, one-GPU cost, a test under 1 hour that could kill it, and the closest idea in TRIED.md or section H with the difference. Test each on a toy problem in your sandbox (two correlated variables, 32 random inputs, same loss) and report the numbers. Mark every claim as sourced (link), derived, tested in sandbox, or guess. Name the idea you trust least. Then repeat the ideas as one JSON list with the fields title, issues (ids from docs/ideas/issues.jsonl and STATE.md section I), evidence, kind, mechanism, targets, levers, change, cost, pass_rule, overlap, risk.

HARD LIMITS: STATE.md section C. "More width, depth or steps" and "raise a loss weight" are closed. Based only on the attached file, the repo and sources you link; if something is missing, say so.
```

## 4. Later: review of the 0-80 km path

Run this once s1.211 is built and on the branch; now it would mostly report what is already known to be missing.

```text
/codereview <branch URL> Audit the path of one profile call from 0 to 80 km: tempest_arknet/api.py (profile, monte_carlo, _extend_top, _strat_ext, _msis_columns, _columns), tempest/output/{strat_ext,upper_f1a,global_atmosphere}.py and the corridor. Look for: the same request giving different columns from different calls; repairs that one path applies and another skips; silent stand-ins when a part is missing; random streams that are reused or not shared across parts; pressure, density and temperature that disagree; units and height references at the joins. GEMINI.md lists known non-bugs; do not report them. For each finding give file:lines, a failing input and the smallest fix.
```
