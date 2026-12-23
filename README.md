# Tempest-ARKNET (gemini-research branch)

Tempest-ARKNET generates weather for Monte Carlo flight simulation, with amateur and research rocketry first. Give it a place anywhere on Earth and a time. It returns an ensemble of profiles of wind, temperature, humidity, pressure and density, from the ground to 80 km (the default top is 30 km). A generator covers 0-18 km at 44 heights; a chain of smaller models covers 18-80 km. It does the job NASA's Earth-GRAM does, but its spread follows the weather and is calibrated against real balloon soundings.

This branch is the external-review copy: the current code plus the full research record. On it you can find:
- the current code, in sync with the working tree on 2026-12-23;
- the research record, so reviewers can check the decisions.

## Where things stand (2026-12-23)

- **Goal:** one continuous 0-80 km prediction from one call and one setting, with no visible join (row s1.211: rules set, not built yet).
- **0-18 km recipe of record:** a generator with 32 random numbers per member, fine-tuned on balloons for 4000 steps; then the ensemble mean of 3 seeds, a lapse-rate map, member re-ordering aloft, and blends with two base nets aloft. The gains are small; a verdict needs all three seeds.
- **Users do not get this recipe yet.** The api still loads the older model, and every repair since then is a switch that is off by default.
- **Biggest open problems:** the 10 m wind has no daily cycle; profiles are too smooth across 13-20 km; too many turbulent layers; the parts above and below 18 km do not act as one draw; the whole 0-80 km profile has never been scored. All of them: [issue report](docs/results/report-2026-12-23.md).
- **Newest verdicts:** s1.196, s1.198 pass, s1.197 passes for 0-18 km only, s1.199 fails (near miss), s1.219 passes (landing drift).
- **Running or queued, no verdict yet:** s1.199v2, s1.200, s1.201, s1.206 to s1.209 and s1.212 to s1.216.

**Start here:** [RESEARCH_BRIEF.md](RESEARCH_BRIEF.md) (current state), [TRIED.md](TRIED.md) (do not propose these again) and [DATA_GUIDE.md](DATA_GUIDE.md) (which data is here and how to load it). Then [the plan](docs/plans/V3_SPRINT_PLAN.md) (goals and state in section 1.0), [the handover](docs/plans/V3_HANDOVER_2026-12-21.md) and [the rulebook](docs/plans/HANDOVER_RULES_AND_LOCKS.md). Newest research: `docs/ideas/deep_research_2026-12-21`, `docs/ideas/forecast_research_2026-12-22`, `docs/ideas/upper_levels_2026-12-22`.

Files sit at the same paths as in the working repo. Run logs and queue scripts are packed in `bundles/` (find any of them in `bundles/INDEX.csv`). The branch is kept under 100 MB and 5,000 files: large arrays are replaced by summaries in `data/condensed/`. Left out: raw data, training sets, model weights, locked years (2024 on), MERRA-2 data, and Earth-GRAM absolute values.

## Reading guide

| Document | What it gives |
|---|---|
| [RESEARCH_BRIEF.md](RESEARCH_BRIEF.md) | **Start here.** State on 2026-12-23: goal, recipe, strengths, open problems, what is queued, limits |
| [TRIED.md](TRIED.md) | Every idea with a verdict, and separately the ideas that never got a real test |
| [docs/results/report-2026-12-23.md](docs/results/report-2026-12-23.md) | **Newest results.** Every known issue with evidence, cause and possible fix. Scripts and logs: `docs/results/scripts_report_2026-12-23/` |
| [docs/plans/V3_SPRINT_PLAN.md](docs/plans/V3_SPRINT_PLAN.md) | The live plan: goals (section 1.0), change log (section 1.2), one row per experiment |
| [docs/plans/V3_CLOSED_IDEAS.md](docs/plans/V3_CLOSED_IDEAS.md) | Closed lines and why |
| [docs/results/LEDGER_REPORT.md](docs/results/LEDGER_REPORT.md) | Patterns over all paired runs: which levers move which scores, and gate noise |
| [docs/gemini/GEMINI_RESEARCH_BRANCH.md](docs/gemini/GEMINI_RESEARCH_BRANCH.md), [docs/gemini/USING_GEMINI.md](docs/gemini/USING_GEMINI.md) | How this branch is built, and how it is used with Gemini. Prompts and a short state file: `docs/gemini/prompts_2026-12-23/` |
| [docs/WHY_THIS_STRUCTURE.md](docs/WHY_THIS_STRUCTURE.md) | Each part of the system, why it was chosen, the experiments that decided it, and the alternatives rejected |
| [docs/results/RESEARCH_BRIEF_HISTORY_2026-12-17.md](docs/results/RESEARCH_BRIEF_HISTORY_2026-12-17.md) | History: the brief of 2026-12-03 to 12-17, with a list of what is out of date in it |
| [docs/TESTING_AND_RESULTS_2026-12-17.md](docs/TESTING_AND_RESULTS_2026-12-17.md) | History. F1a MLS-era confirm and API extension, boundary-layer climatology table, blueprint physics fixes, rows 0qg-0sab, 2026-12-16 to 12-17 |
| [docs/TESTING_AND_RESULTS_2026-12-16.md](docs/TESTING_AND_RESULTS_2026-12-16.md) | History. V2 freeze and layer port, V3 stage 1 experiments, stage 2 data, the F1a upper network and the MLS regime break, 2026-12-13 to 12-16 |
| [docs/V3_WORKPLAN.md](docs/V3_WORKPLAN.md) | History (replaced by the live plan). V3 operating plan: stage 1 items, stage 2 (big data / retrain) items, and the run log |
| [docs/V3_FINAL_PLAN.md](docs/V3_FINAL_PLAN.md) | History. V3 design: the final model structure up to 80 km and the stage 2 plan |
| [docs/TESTING_AND_RESULTS_2026-12-12.md](docs/TESTING_AND_RESULTS_2026-12-12.md) | History. Mode F retrain, final combination blocks, flight realism, audits and the transfer-test plan, 2026-12-10 to 12-12 |
| [docs/TESTING_AND_RESULTS_2026-12-10.md](docs/TESTING_AND_RESULTS_2026-12-10.md) | History. Trials, independent-truth checks, software tests and engineering checks from 2026-12-07 to 12-10 |
| [docs/results/FINAL_COMBINATION.md](docs/results/FINAL_COMBINATION.md) | History (V2). The draft freeze configuration, layer by layer, with evidence rows and known limits |
| [docs/FINISHING_PLAN.md](docs/FINISHING_PLAN.md) / [docs/plans/FREEZE_CHECKLIST_DRAFT.md](docs/plans/FREEZE_CHECKLIST_DRAFT.md) | History (V2). What was finished before the freeze, and what the freeze itself must do |
| [docs/results/WEAKNESSES.md](docs/results/WEAKNESSES.md) | The four main weaknesses (0-1 km, member realism, places with no station, 1-5 km wind tail): every experiment on each, what worked, and why some lines stopped |
| [docs/results/REBUILD_LOCAL_EXPERIMENTS.md](docs/results/REBUILD_LOCAL_EXPERIMENTS.md) | The full log of every experiment from 2026-12-01: set-up, gates, per-cell numbers, verdicts |
| [docs/EXPERIMENT_INDEX_2026-12-04_to_06.md](docs/EXPERIMENT_INDEX_2026-12-04_to_06.md) | Line index of the 2026-12-04 to 12-06 experiments in that log |
| [docs/results/ALL_EXPERIMENTS.md](docs/results/ALL_EXPERIMENTS.md) | All experiments from 2026-11-04 to 2026-12-04, summarised with results |
| [docs/plans/MASTER_PLAN.md](docs/plans/MASTER_PLAN.md) | The verdict record of every experiment id such as 0x16 (section 7) |
| [ROADMAP.md](ROADMAP.md) | The version stages, in outline |
| [GEMINI.md](GEMINI.md) | Notes for code reviewers: behaviours that look like bugs but are intended |

**Publishing rules for these documents:**
- Earth-GRAM results are given only as relative differences. Its absolute values are withheld, shown as "[GRAM value withheld]".
- Local file paths are masked.
- New work is scored on 2022-23 or earlier. 2024 and later, and the held-out places, are locked for one final test.

## Run

These need the data and weights that are not on this branch. `P`, `M`, `D`, `J` and `X` stand for your own files.

```
uv sync
python -m pytest -q                                # the test suite (do not run during scoring)
python -m tempest.ingest.fetch_earthmover          # ERA5 13 levels + surface; add --only fg10 blh ssrd slhf ssr w for the Phase 3 fields
python -m tempest.ingest.fetch_indices             # ENSO / QBO / WWV / global temperature
python -m tempest.ingest.fetch_igra                # radiosondes (NCEI);  fetch_asos: airport gusts (Iowa Mesonet)
python -m tempest.profiles.to_heights              # pressure levels -> 44 heights above ground
python -m tempest.calibrate.station                # balloon correction map
python -m tempest.generator.build_dataset --profiles P.zarr --station-map M.npz --rh-target dpd   # training file
python -m tempest.generator.train --data D.npz --out models/X.pt --max-year 2021 --min-year 1991 --config configs/generator_p2f.toml
python -m tempest.calibrate.spread --model models/X.pt --data D.npz --year 2021 --from-year 2019 --rows 60000 --m 199
python -m tempest.scoring.score --model models/X.pt --data D.npz --m 199 --first-test-year 2022 --last-test-year 2023 --calib models/X.calib2021.npz [--extras --stress --joint J]
python -m tempest.scoring.sonde --model models/X.pt --data D.npz --profiles P.zarr --m 199 --first-test-year 2022 --last-test-year 2023 --calib models/X.calib2021.npz
python -m tempest.output.atmosphere --lat 32.99 --lon -106.97 --when "2027-06-16 15:00" --out out/demo     # one call -> coupled atmosphere files
python scripts/compare_headline.py OLD_headline.csv NEW_headline.csv           # the phase pass rule
```
Flight validation: record the pad weather of every launch in [docs/templates/pad_observations.csv](docs/templates/pad_observations.csv) and check the tool against it with `python scripts/atmosphere_check.py FILE.csv` (judges the air directly, without the rocket model's error).
Every new option is a flag that is off by default. Forecast logger: `python -m tempest.ops.logger --loop 12` and `python -m tempest.ops.logger_p4 --loop 24`.
Cap long jobs at 16 of the 20 CPU threads (`source scripts/cap_cpu.sh` first). CDS key: `%USERPROFILE%\.ecmwfdatastoresrc` (never commit it).

## License

MIT, see [LICENSE](LICENSE).
