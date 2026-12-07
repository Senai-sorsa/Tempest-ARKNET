# Tempest-ARKNET (gemini-research branch)

Tempest-ARKNET generates weather for Monte Carlo flight simulation, with amateur and research rocketry first. Give it a place anywhere on Earth and a time. It returns an ensemble of vertically coherent profiles: wind u and v, temperature and humidity at 44 heights from 10 m to 18 km above ground. It does the job NASA's Earth-GRAM does, but its spread follows the weather and is calibrated against real balloon soundings.

This branch is the external-review copy: the current code plus the full research record. On it you can find:
- the current code, in sync with the working tree on 2026-12-06;
- the full research record, so reviewers can check every decision.

## Where things stand (2026-12-06)

- **Current recipe: `i5f_ft`.** It has five parts:
  - an engression generator;
  - a balloon departure bank;
  - a balloon fine-tune;
  - terrain-slope inputs;
  - a stratosphere anchor.
- **Against Earth-GRAM 2016, on real balloons, 2022-23:**
  - wind 0-1 km: 6.5 % better;
  - T 0-1 km: 15 % better;
  - strong-wind tail 0-1 km: 5 % better;
  - the only loss is the 1-5 km strong-wind tail, +2.6 %. It comes from false alarms, not misses.
- **Against Earth-GRAM 2026:** ahead or tied in every cell.
- **Next:**
  1. finish the remaining recipe experiments (RA24c, I5o, SB11s);
  2. three non-critical experiments, including a rocketry scorecard;
  3. forecast mode (Mode F against real Earth-GRAM runs with a GFS mean).

## Reading guide

| Document | What it gives |
|---|---|
| [docs/WHY_THIS_STRUCTURE.md](docs/WHY_THIS_STRUCTURE.md) | **Start here.** Each part of the system, why it was chosen, the experiments that decided it, and the alternatives rejected |
| [RESEARCH_BRIEF.md](RESEARCH_BRIEF.md) | The measured scoreboard against Earth-GRAM, the weaknesses ranked, and the constraints |
| [TRIED.md](TRIED.md) | Every idea already tried, condensed, so reviewers do not propose it again |
| [docs/WEAKNESSES.md](docs/WEAKNESSES.md) | The four main weaknesses (0-1 km, member realism, places with no station, 1-5 km wind tail): every experiment on each, what worked, and why some lines stopped |
| [docs/REBUILD_LOCAL_EXPERIMENTS.md](docs/REBUILD_LOCAL_EXPERIMENTS.md) | The full log of every experiment from 2026-12-01: set-up, gates, per-cell numbers, verdicts |
| [docs/EXPERIMENT_INDEX_2026-12-04_to_06.md](docs/EXPERIMENT_INDEX_2026-12-04_to_06.md) | Line index of the latest experiments in that log |
| [docs/ALL_EXPERIMENTS.md](docs/ALL_EXPERIMENTS.md) | All experiments from 2026-11-04 to 2026-12-04, summarised with results |
| [docs/MASTER_PLAN.md](docs/MASTER_PLAN.md) | The plan, the Earth-GRAM parity table, open items and the ordered next actions (section 7) |
| [ROADMAP.md](ROADMAP.md) | The version stages, in outline |
| [GEMINI.md](GEMINI.md) | Notes for code reviewers: behaviours that look like bugs but are intended |

**Publishing rules for these documents:**
- Earth-GRAM results are given only as relative differences. Its absolute values are withheld, shown as "[GRAM value withheld]".
- Local file paths are masked.
- Scores use only the development years, 2022-23. The 2025-26 test years are never scored.

## Run

```
uv sync
python -m pytest -q                                # the test suite (do not run during scoring)
python -m tempest.ingest.fetch_earthmover          # ERA5 13 levels + surface; add --only fg10 blh ssrd slhf ssr w for the Phase 3 fields
python -m tempest.ingest.fetch_indices             # ENSO / QBO / WWV / global temperature
python -m tempest.ingest.fetch_igra                # radiosondes (NCEI);  fetch_asos: airport gusts (Iowa Mesonet)
python -m tempest.profiles.to_heights              # pressure levels -> 44 heights above ground
python -m tempest.calibrate.station                # balloon correction map
python -m tempest.generator.build_dataset --profiles P.zarr --station-map M.npz --rh-target dpd   # training file
python -m tempest.generator.train --data D.npz --out models/X.pt --max-year 2023 --min-year 1991 --config configs/generator_p2f.toml
python -m tempest.calibrate.spread --model models/X.pt --data D.npz --year 2023 --from-year 2021 --rows 60000 --m 199
python -m tempest.scoring.score --model models/X.pt --data D.npz --m 199 --first-test-year 2024 --last-test-year 2025 --calib models/X.calib2021.npz [--extras --stress --joint J]
python -m tempest.scoring.sonde --model models/X.pt --data D.npz --profiles P.zarr --m 199 --first-test-year 2024 --last-test-year 2025 --calib models/X.calib2021.npz
python -m tempest.output.atmosphere --lat 32.99 --lon -106.97 --when "2027-06-16 15:00" --out out/demo     # one call -> coupled atmosphere files
python scripts/compare_headline.py OLD_headline.csv NEW_headline.csv           # the phase pass rule
```
Flight validation: record the pad weather of every launch in [docs/templates/pad_observations.csv](docs/templates/pad_observations.csv) and check the tool against it with `python scripts/atmosphere_check.py FILE.csv` (judges the air directly, without the rocket model's error).
Every new option is a flag that is off by default. Forecast logger: `python -m tempest.ops.logger --loop 12` and `python -m tempest.ops.logger_p4 --loop 24`.
Cap long jobs at 12 of the 20 CPU threads (`source scripts/cap_cpu.sh` first). CDS key: `%USERPROFILE%\.ecmwfdatastoresrc` (never commit it).

## License

MIT, see [LICENSE](LICENSE).
