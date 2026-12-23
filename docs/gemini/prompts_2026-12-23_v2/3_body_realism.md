# Problem file 3: realism and skill of the body, 0-18 km

Attach with `STATE.md`. Date: 2026-12-23. Numbers: climatology mode, fits up to 2021, truth 2022-23 unless said. A * marks a number measured on an earlier net and not re-run. Codes are sections of `docs/results/report-2026-12-23.md`.

## The core fault

Each height on its own is mostly good. Columns are not real columns: variables and heights are paired wrongly, and we repair this afterwards by reordering members, where each repair disturbs another.

Model: 4 MLP blocks x 512, about 2.8 M weights, 32 random numbers through layer-norm scaling, fair CRPS plus energy, shear and variogram terms; ERA5 then balloon fine-tune; post steps. Code: `tempest/generator/{model,train}.py`, `tempest/output/{v3_post,rank_repair,soft_cap}.py`, `scripts/global/v3_post_stack_snap.py`.

## Members (B1, B5, B6, B9)

- Turbulent layers (Richardson number < .25): 8.1 % against 4.2 % in balloons at 1-5 km, 9.0 against 4.4 at 5-12 km. Cause: about ten times too many layers steeper than the dry limit, as T and wind departures are added level by level. Repaired strongly this turns losses to Earth-GRAM at 6-18 km into wins of 20-46 %.
- Correlation of v and T in the lowest km: balloons .29, training targets .32, members .10. The model does not learn a tie its targets contain.
- 14-17 km too smooth (tropical v likeness .61 against about 0); below 300 m too smooth; 300-1000 m unstable in 9 % of layers against .5 %.
- Southern members turn the wrong way with height in the lowest km. Tropical tropopause height varies too little (sd 2.3 against 3.2 km); strongest jets a little weak (53.8 against 56.1 m/s at the 90 % level).
- Balloon fine-tune makes T at 12-18 km slightly worse; old sparse soundings teach wind that is smooth in some layers, bursty in others.

## Skill (B2, B3, B8)

- v at 12-18 km only ties Earth-GRAM 2026 (1.006); wind members 10-20 % too narrow at 13-14.5 km, inside the splice of two training targets. No store level between 150-100 or 100-50 hPa.
- At 1-12 km u, v we tie a tuned station climatology; it explains only 0-12 % of case-to-case variation.
- Unseen places: balloon training improves u, v by 6.4 and 3.4 % at known stations in the rough quarter and by .1 % at stations left out. 73-100 % of a station's mean offset belongs to it alone; location explains 11-27 % for T, 0-9 % for wind. Tropics are 13 % of rows but 26 % of the Earth.
- CRPS against station climatology (1.00 = level), bands 0-1, 1-5, 5-12, 12-18 km: u 1.01, 1.00, .98, .95; v .99, 1.00, 1.00, 1.01; T .98, .95, .93, .92.

## Extremes (B7)

Share of balloons beyond the members' own limit (honest 5 and 1 %): highest wind 6.0 / .7, wind load 5.8 / .9, shear above 1 km 2.9 / .3, shear 0-1 km 6.2 / 2.0. Warm extremes at 5-12 km too cautious.

## Data, training and judging (D2, D3, D4, D7, T5, T6, T7)

- The random departure ignores the weather of its row: tropical wind 1.3-1.4 times too wide at 17-18 km, tropical T at .1-1 km too.
- All seeds share one base net, so seed averages hide the real uncertainty.
- Base climatology uses years to 2023; a few stations hold wrong T at 32-34 km.
- Some fitted post steps were fitted at the stations they are judged on: left out, a roughness gain drops from -.67 to -.51 % (v).
- 89 gate verdicts rest on a value near its limit; 2022-23 has been looked at many times; tail thresholds come from the scored truth, which favours narrow ensembles; scores look at averages, not at members.

## Already in work (do not hand these back to us)

Soft lapse-rate limit; wind-T re-pairing with a near-ground term; high part of the rank repair; peaks of fine detail; two-stage noise; one net on balloons and ERA5 with an instrument input; height axis from the tropopause.
Closed as clean failures: see `STATE.md` section G.

Related ids in `docs/ideas/issues.jsonl`: iss.01-.05, .09-.14, .16, .20.
