# Testing and results summary, 2026-12-13 to 2026-12-16 (rows 0o1 to 0qf)

This summary is for reviewers. It covers MASTER_PLAN rows 0o1 to 0qa and the V3 work-plan log lines 0qb to 0qf. Full detail is in [MASTER_PLAN.md](MASTER_PLAN.md) §7, [V3_WORKPLAN.md](V3_WORKPLAN.md) (the V3 operating plan and log) and [V3_FINAL_PLAN.md](V3_FINAL_PLAN.md) (the V3 design and stage 2 plan).

Rules that held for every row:

- DEV years 2022-23 only; every fit uses data up to 2021 only.
- No 2024, 2025 or 2026 data was scored, except for the CMP comparison (0op/0or/0os), which the user asked for and which reports ratios only.
- No holdout station was used; the holdout split and the locked condition eval were not touched.
- No final test was run. The 2026-12-12 freeze (0oo) is the only freeze.
- Earth-GRAM numbers appear only as ratios or win counts, never as absolute values.
- CIs are 95 % block bootstrap over cases unless a row says otherwise.
- New options start opt-in and leave the default output bit-for-bit. A default flip needs a pass, a written rule set before the run, and a test.

## 1. Where things ended up

| Area | Result |
|---|---|
| V2 final checks (0o1-0on) | K-checks pass; Mode F pick replicates on fresh seeds (MFO1 PASS) and survives split checks (MFO2 PASS, MFO3 LEAN); region-resolved fit FAIL (pooled fit stays); GX22le leak removal PASS; C8 IGRA heights FAIL / TIE (not adopted). |
| V2 freeze and served path (0oo-0ot) | Freeze 2026-12-12; Mode F layer port (s150 + T10e tables) PASS and served; EESC extrapolation fix for 2025+ cases. |
| Comparison with Earth-GRAM (0op) | Climate mode: V2 beats both GRAM modes in 10 of 12 cells (CIs exclude 1); v 5-18 km ties. |
| V2 cleanup (0ou) | AoA flag and warnings; numbers bit-for-bit. |
| V3 stage 1 modules (0ov-0p4) | Frames / geopotential / MSIS helpers, tau-DACI conformal spread (PASS, cov90 up for u, v, T), variogram score (PASS), EnGMF pad update (FAIL aloft), Dalcher-Kalnay router (FAIL), 18 km seam (not needed), ERA5 L137 reader. |
| Gusts (0p3, 0p6-0pc) | Censored gust law PASS; FIT-only intercept recalibration PASS (Brier -46 %); latitude knots adopted (M1H). |
| Upper extension 19-80 km (0p5, 0q1-0q8) | strat_ext 19-34 km beats std76 by a wide margin vs ERA5 L137; balloon + MSIS is the default extension; upper T layer refit vs NDACC lidar and Aura MLS, upper wind layer vs MLS balance winds and TIDI; flips logged with tests. |
| Earth-GRAM output mirror (0p8) | All 180 OUTPUT.csv columns produced (tests/test_gram_output.py, 12 tests PASS). |
| Mainstream defaults (0p9) | One mainstream choice per feature instead of many opt-ins; each flip reviewed against its evidence. |
| Corridor / window / certification (0pd-0pj) | 4D corridor + GRAM trajectory mode; launch-window persistence; q-alpha 3-sigma certification FAIL at p99 (> 5 %); export determinism checked. |
| Generator experiments on a small net (0po-0qf) | E2: four independent members stay. E3 variogram loss: three arms FAIL, then the restart e3_lr8v03 (low-rank smooth noise + fair variogram) PASS with no cell worse. E5 cold-point FAIL (needs the 250 m store, stage 2). E7 stability input TIE (closed). E8 station random effect mixed. |
| Stage 2 data (0pv-0q0, 0q9) | Pulls started for NDACC lidar, MERRA-2 model levels (D6), ERA5 L137, ERA5 sshf + blh at all store points, COSMIC / COSMIC-2 RO, SABER, TIDI winds, MLS v5. |
| F1a upper network (0qb-0qe) | An MLP that reads the column up to 34 km and predicts mu / sd of the 36-76 km residual. Shape variants are inside seed noise; dropout 0.1 helps winds a little and is kept; winds improve strongly with more training years; a year input FAILs. |

## 2. Main finding of this period: MERRA-2 upper T has a regime break

MERRA-2 global-mean T at 70 km drops by about 12 K between 2004-07 and 2004-09, when Aura MLS temperatures began to be assimilated. 50 km has a smaller step near 1999. A network trained on pre-2004 years therefore learns a different upper atmosphere from the one that MLS measures. Consequences:

- The year-input fix cannot model a step, so it FAILs (0qe).
- The MLS-era judge (2004-05) shows the first F1a net only ties the shipped layer at 36-70 km.
- The stage 2 F1a train moves inside the MLS era: train 2005-2019, check 2020-21. An era test (pre-2004 years included vs not, checked on 2009-10) is running to confirm this.

## 3. Outlook vs Earth-GRAM (as of 2026-12-16)

- 0-35 km: V2 already beats Earth-GRAM in most cells (by ratio).
- 36-55 km: likely win once F1a is trained in the MLS era.
- 55-70 km: possible.
- 70-80 km: a tie at best with the present truth data.
- Open problems: the spread is overconfident (spread / skill about 0.3 at the top), wind truth above 55 km is thin, and the net has not yet been trained on the MLS era.

## 4. Next steps (stage 2)

1. Finish the D6 and ERA5 L137 pulls, then train F1a on 2005-2019 and check on 2020-21.
2. Judge it on independent truth: NDACC lidar, SABER, MLS, WIRA-C winds.
3. Calibrate its spread, then score 36-80 km against Earth-GRAM by ratio, with a per-band fallback to the shipped layer.
4. Build the R-model with the E3 design (smooth low-rank vertical noise + fair variogram loss).
