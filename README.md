# Tempest-ARKNET (gemini-research branch)

Tempest-ARKNET generates weather for Monte Carlo flight simulation, with amateur and research rocketry first. Give it a place anywhere on Earth and a time. It returns an ensemble of vertically coherent profiles: wind u and v, temperature and humidity at 44 heights from 10 m to 18 km above ground. It does the job NASA's Earth-GRAM does, but its spread follows the weather and is calibrated against real balloon soundings.

This branch is the external-review copy: the current code plus the full research record. On it you can find:
- the current code, in sync with the working tree on 2026-12-17;
- the full research record, so reviewers can check every decision.

## Where things stand (2026-12-17)

- **Stopping point before a replan and restructure.** Full pytest 1060 passed.
- **F1a (18-80 km):** MLS-era training confirmed on 2 seeds (T 66-76 km -22.6 % vs no era split), spread calibrated, judged on lidar and MLS; served through an opt-in API extension with F1a winds (u half-weight blend).
- **Earth-GRAM output mirror:** boundary-layer depth now has an opt-in ERA5 FIT climatology table plus heat-flux anomaly (passes end to end); blueprint physics fixes (hydrostatic re-integration, exact Dryden Nyquist, height-tapered observation update) are defaults, extra derived outputs opt-in.
- **Next:** replan, then stage 2 (big data pulls finishing, F1a retrain on full MLS-era data, independent BL and upper-wind truth).

See [docs/TESTING_AND_RESULTS_2026-12-17.md](docs/TESTING_AND_RESULTS_2026-12-17.md) for rows 0qg-0sab.

### As of 2026-12-16

- **V2 is frozen** (2026-12-12) and the Mode F layer port is served; V2 cleanup is done with numbers bit-for-bit.
- **V3 stage 1** (data under 2 GB) is mostly done: spread calibration, variogram score, gust law, the Earth-GRAM 180-column output mirror, the 19-80 km upper extension refit against lidar, MLS, TIDI and COSMIC-2, and generator experiments on a small net (E3 smooth low-rank noise + fair variogram loss PASS).
- **Main finding:** MERRA-2 upper T has a regime break at 2004-08 (MLS assimilation), so the 18-80 km network (F1a) must train in the MLS era (2005-2019).
- **Next (stage 2):** finish the big data pulls, train F1a in the MLS era, judge it on independent truth, calibrate its spread and score 36-80 km against Earth-GRAM by ratio.

See [docs/TESTING_AND_RESULTS_2026-12-16.md](docs/TESTING_AND_RESULTS_2026-12-16.md) for rows 0o1-0qf, and [docs/V3_WORKPLAN.md](docs/V3_WORKPLAN.md) / [docs/V3_FINAL_PLAN.md](docs/V3_FINAL_PLAN.md) for the V3 plans.

### As of 2026-12-12

- **Mode F retrain done:** a two-seed ensemble of the new recipe (`mf2r_rec_ens2`) passes; the D5 mix stays with lead-banded weights (0nt, 0ny, 0o0).
- **Final combination blocks** A/B, D, F/G and I pass; the block H card pair is closed.
- **Next:** transfer tests by region (TR1-TR4), because every score so far is pooled over the worldwide stations, then the freeze.

See [docs/TESTING_AND_RESULTS_2026-12-12.md](docs/TESTING_AND_RESULTS_2026-12-12.md) for rows 0l1-0o0.

### As of 2026-12-10

- **Final combination (draft for the freeze, all opt-in):**
  - generator GX22k, seed 100;
  - RV1 V3, a mean shrink of the u 0-1 km wind;
  - CM1c, which mixes in whole-profile station-climate members.

  It runs through the opt-in runtime `tempest.output.stack_atmosphere.StackAtmosphere`. The shipped defaults are unchanged and bit-for-bit.
- **Each layer earns its place** in a leave-one-out test (0kr). Against the earlier recipe:
  - u 0-1 km is 2.0 % better;
  - T 0-1 km is 1.4 % better;
  - v 0-1 km is 0.9 % better, just short of the 1-pt bar (decision D2).
- **Against Earth-GRAM 2026, as ratios (0kp):** better in 12 of 15 cells, tied in 3, worse in none.
- **Checked beyond the sonde bench:**
  - independent lidar truth (ARM and Cloudnet; 0kn);
  - other years, 2019-21 (0kq);
  - ONNX export (0kj);
  - speed: 7.2x faster than GRAM per profile on a flight path (0ku).
- **Tests:** 653 passed, 4 skipped. The skips need local data that is not on this branch.
- **Next:** the freeze decisions (D1, D2, D5/D6, C4), packaging, the retrain on the latitude-aware IGRA store, then the single final test.

See [docs/TESTING_AND_RESULTS_2026-12-10.md](docs/TESTING_AND_RESULTS_2026-12-10.md) for every trial and check since 2026-12-07.

## Reading guide

| Document | What it gives |
|---|---|
| [docs/WHY_THIS_STRUCTURE.md](docs/WHY_THIS_STRUCTURE.md) | **Start here.** Each part of the system, why it was chosen, the experiments that decided it, and the alternatives rejected |
| [RESEARCH_BRIEF.md](RESEARCH_BRIEF.md) | The measured scoreboard against Earth-GRAM, the weaknesses ranked, and the constraints |
| [TRIED.md](TRIED.md) | Every idea already tried, condensed, so reviewers do not propose it again |
| [docs/TESTING_AND_RESULTS_2026-12-17.md](docs/TESTING_AND_RESULTS_2026-12-17.md) | **Latest.** F1a MLS-era confirm and API extension, boundary-layer climatology table, blueprint physics fixes, rows 0qg-0sab, 2026-12-16 to 12-17 |
| [docs/TESTING_AND_RESULTS_2026-12-16.md](docs/TESTING_AND_RESULTS_2026-12-16.md) | V2 freeze and layer port, V3 stage 1 experiments, stage 2 data, the F1a upper network and the MLS regime break, 2026-12-13 to 12-16 |
| [docs/V3_WORKPLAN.md](docs/V3_WORKPLAN.md) | V3 operating plan: stage 1 items, stage 2 (big data / retrain) items, and the run log |
| [docs/V3_FINAL_PLAN.md](docs/V3_FINAL_PLAN.md) | V3 design: the final model structure up to 80 km and the stage 2 plan |
| [docs/TESTING_AND_RESULTS_2026-12-12.md](docs/TESTING_AND_RESULTS_2026-12-12.md) | Mode F retrain, final combination blocks, flight realism, audits and the transfer-test plan, 2026-12-10 to 12-12 |
| [docs/TESTING_AND_RESULTS_2026-12-10.md](docs/TESTING_AND_RESULTS_2026-12-10.md) | Trials, independent-truth checks, software tests and engineering checks from 2026-12-07 to 12-10 |
| [docs/FINAL_COMBINATION.md](docs/FINAL_COMBINATION.md) | The draft freeze configuration, layer by layer, with evidence rows and known limits |
| [docs/FINISHING_PLAN.md](docs/FINISHING_PLAN.md) / [docs/FREEZE_CHECKLIST_DRAFT.md](docs/FREEZE_CHECKLIST_DRAFT.md) | What was finished before the freeze, and what the freeze itself must do |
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
