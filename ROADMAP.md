# Tempest roadmap (external-review copy, 2026-12-23)

This is the plan in outline, for reviewers of the code on this branch. The live plan, with one row per experiment, is [docs/plans/V3_SPRINT_PLAN.md](docs/plans/V3_SPRINT_PLAN.md). [RESEARCH_BRIEF.md](RESEARCH_BRIEF.md) gives the current state, and [TRIED.md](TRIED.md) lists ideas already tried. Review the **code** against this plan: correctness, leakage between training and test data, numerical problems, and anything that would make the stages below fail or mislead.

## Goal

One continuous 0-80 km profile from one call and one setting, with no visible join, keeping all accuracy reached so far. Against Earth-GRAM: at least 5 % better on most flight measures and worse on none. Very accurate from 0 to 30 m.

## Versions

- **What users get now:** `tempest_arknet.MODEL_VERSION` 1.001, a model label kept separate from the pip version. The api loads an older 0-18 km model, with the 18-80 km chain on top. The default top is 30 km.
- **V3, in work:** a better 0-18 km recipe and a set of repairs from the ground to 80 km. The recipe is ported to runtime code but not wired into the api. Every repair is a switch that is off by default.
- The earlier plan for a "Tempest 2" with one net for 0-80 km was replaced by a chain of parts. In a test a single net was no better, and worse right at 18 km.

## How the work is done

1. Every idea is tried first on a small local bench, with a reduced training set and a short training run. Its settings are fixed there before any cluster time is spent.
2. A short, capped cluster trial confirms each fixed recipe. Only then does a full run follow.
3. Pass/fail gates are written before scoring. Results are never overwritten. Failures are reported, not dropped.
4. Locked data:
   - a final test window that nothing is tuned on;
   - held-out places;
   - training years that end before the test years.

   The code enforces these locks (`tempest/geo/holdout.py`, the year guards in the builders and fitters).

## Stages

| Stage | State |
|---|---|
| Locks, baselines, data checks | done |
| 0-18 km recipe (GX25b with the base blends aloft) | tested on three seeds, not served |
| 18-34 km and 34-80 km chain | built and served; many repairs pass as switches |
| Lowest 100 ft | in work: s1.208 and s1.209 queued, s1.210 and s1.217 not started |
| Member realism (shear, turbulent layers, steep layers) | in work: s1.196 passed, s1.206, s1.207 and s1.214 queued |
| One 0-80 km call with one setting (s1.211) | rules set, not built |
| Larger final training run (s1.86) | waits for the owner |
| Whole-profile check, then one final comparison on locked data | not done; only after the owner says so |

## What we want from a review

- Bugs: a concrete input that gives a wrong output or a crash.
- Leakage: any path by which test years, held-out places or future data reach training, fitting or selection.
- Statistical errors in scoring: CRPS, variogram score, coverage, bootstrap.
- Physical inconsistencies in the outputs (units, height references, hydrostatic and gas-law consistency).

Read `GEMINI.md` first: it lists choices that have already been checked and are deliberate.
