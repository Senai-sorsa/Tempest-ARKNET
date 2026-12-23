# innov_outside_fields: tools from other fields, looking for a breakthrough-size gain

CPU only, no training, no gate. DEV = 2022-23 (1056 cases, 44 stations), looked at, never fitted. b5 = 2019-21 (inside the fine-tune years). a, b, c = the three seed-swap stacks. Minus = better; [ ] = 95 % station bootstrap. Scripts and logs: `scripts_innov_outside/`. Tags: **M** measured here, **R** taken from another report, **I** inferred, not measured.

## 1. Bottom line

- **No breakthrough-size gain found.** Two ideas were tested with the rule written first; both FAIL.
- **One real weakness is now better measured:** the members mostly lack the tie between u, v and T (warm air comes with poleward wind, and so on). It is already missing in the base net. Repairing it does not change level CRPS; its value is joint structure (shear, paths, density).
- With the same inputs, a jump in level CRPS looks unlikely [I]: the lasting signal left is small, and it sits in T cells already known.

## 2. Test 1: predictable components (climate prediction) - FAIL

Idea: one height at a time shows 0-5 % repeatable error [R], but a weak signal spread over many heights could be large in one combined direction. The method finds the directions with the most repeatable signal (33 layer means of u, v, T). [M] `predictable.py`, `predictable.log`

Rule: a top-3 direction with a repeatable share >= 8 % and CI above 4 %, AND the 3-direction correction <= -1.0 % mean CRPS with CI < 0, no cell > 0.5 % worse.

| | Result |
| --- | --- |
| Toy check, 10 % planted | 7.4 [4.6, 10.7] found |
| Direction 1, share in % | a 5.5 [2.3, 9.5], b 5.6 [2.0, 9.3], c 5.7 [2.3, 9.5] |
| Directions 2 and 3 | 0.8 to 1.8, CIs include 0 |
| Correction, 3 directions | mean CRPS +0.00 [-0.08, +0.08] on a; b and c the same |
| Correction, 1 direction | -0.08 % mean; T 0-1 km -0.6, T 12-18 km -0.28 |

- Direction 1 is real but is mainly T 0-1 km and T 15.5-18 km: already known (dr.34, T 12-18 km). No new hidden signal.
- Limits: known stations only; the shuffled control gave one direction at 3.2 [0.3, 6.7], so small shares are noisy.

## 3. Test 2: balance operator (weather data assimilation) - FAIL

Idea: assimilation systems build wind and temperature errors with a physical tie between them. A net scored height by height can miss it. Repair: move the members' u-v-T band correlations toward the balloons' with an optimal-transport map, then re-rank, so every height keeps its own members. [M] `balance.py`, `balance_a|b|c.log`

Rule: CRPS of sums and differences over 48 cross pairs <= -1.0 % with CI < 0 on a, b and c, nothing scored > 0.5 % worse. The shuffled control must not gain.

| | a | b | c |
| --- | --- | --- | --- |
| Repair, 48 pairs | -0.10 [-0.12, -0.08] | -0.10 [-0.11, -0.08] | -0.09 [-0.11, -0.08] |
| Shuffled control | -0.13 [-0.17, -0.09] | -0.12 [-0.16, -0.09] | -0.11 [-0.15, -0.08] |
| p18/p1, repair | -0.77 [-1.33, -0.29] | -0.60 [-1.18, -0.11] | -0.57 [-1.09, -0.09] |
| p18/p1, control | +1.30 [+0.32, +2.22] | +1.22 [+0.22, +2.15] | +1.77 [+0.84, +2.68] |
| Mean correlation gap, 25-55 deg, before -> after | .112 -> .055 | .109 -> .052 | .112 -> .054 |

- FAIL twice: far from 1 %, and the control gained as much. The -0.1 % is no credit to the tie.
- **The 1 % bar was a design mistake of mine.** Checked after the first look: in a Gaussian sum, a member correlation of .06 where the truth has .30 costs only 0.25 % (sum) and 0.58 % (difference). The score could hardly pass even with a perfect repair. The FAIL stands; it says "no gain in this score", not "the tie does not matter".
- The p18/p1 gain was not in the pass rule. The three seeds share the same DEV cases, so they are not three independent proofs. Vario v is +0.12 [+0.01, +0.23] worse on c.
- The repair halves the gap at 25-55 deg but hardly moves it at 0-25 and 55-91 deg.

### The gap itself [M]

Correlation of band means; v is counted poleward. "Members" = full post stack a.

| Zone, pair | balloons b5 | balloons DEV | members |
| --- | --- | --- | --- |
| 25-55 deg, v 0-1 x T 0-1 km | +.37 | +.29 | +.06 |
| 25-55 deg, u 5-12 x T 1-5 km | -.23 | -.33 | -.06 |
| 25-55 deg, u 5-12 x v 5-12 km | +.13 | +.25 | +.03 |
| 55-91 deg, v 0-1 x T 0-1 km | +.32 | +.32 | +.06 |
| 55-91 deg, u 0-1 x v 0-1 km | -.34 | -.28 | -.08 |
| 0-25 deg, u 5-12 x v 5-12 km | +.28 | +.24 | +.02 |

- These are the largest gaps, picked on b5; the mean gap over all 48 pairs is about .09 to .11. b5 and DEV agree on its pattern: r = .57 / .85 / .61 (0-25 / 25-55 / 55-91 deg, a).
- **Where it is lost** (`tie_stages.py`, one base file, one chain): the base already lacks it (25-55 deg: v-T 0-1 km +.05 against +.27), and seed, mean swap, lapse map and re-order leave it so. The post steps do not cause it. Whether the base never learned it or the bench build drops it is **not settled**. The `dev_clim` row in that log is empty (missing members); ignore it.
- Already known: `lit_physics_structure.md` F4 / I3 reports the lost v-T tie and proposes v-T pairs in `cross_corr` with a hemisphere sign. New here: all 48 pairs with u-T and u-v, the b5-DEV repeat, the stage check, the failed repair.

## 4. Ranking

| # | Idea (field) | Weakness it aims at | Expected size | Verdict |
| --- | --- | --- | --- | --- |
| 1 | Teach the u-v-T tie in training: poleward v, with u-T and u-v pairs added to `cross_corr`, base and fine-tune (data assimilation) | the gap in section 3 | level CRPS about 0; p18/p1 perhaps -0.5 to -1 % [I] | **Keep, as an extension of I3. Not a breakthrough.** |
| 2 | Predictable components (climate prediction) | small lasting errors | measured 0.0 % | Reject: tested |
| 3 | Balance repair as a post step (data assimilation + optimal transport) | the gap in section 3 | measured -0.1 %, same as control | Reject: tested |
| 4 | Separate shape and height shift of layers (functional statistics; layer inversion in seismology) | members differ too much in roughness; layers too steep [R] | structure only [I] | Reject as new: overlaps the open extremum-warp idea |
| 5 | Isentropic, potential-vorticity or other changed coordinates (dynamics) | sharp layers blurred | about 0 [I] | Reject: an invertible change of coordinate leaves the best answer the same, only learning can get easier; PV inversion needs horizontal gradients one column lacks |
| 6 | Year-to-year variance fix of weather generators (hydrology) | spread | <= 0.4 %, the measured bound for global spread fixes [R] | Reject: too small |
| 7 | Storm growth rate as a spread input (linear wave theory) | spread | same bound [I] | Reject: too small |
| 8 | Factor models (finance) | noise structure | - | Reject: covered by the low-rank noise tests |
| 9 | Kalman-type update (control theory) | knows nothing of the day | -34 % at 12 h, -19 % at 24 h [R] | Already found (dr.31); needs a recent balloon, so outside this task |

**Idea 1, details.** Mechanism: the loss rewards the tie directly. Cheapest test: first check on CPU whether the base's raw output has the tie before the bench is built (settles the open question above); then one short fine-tune with the extra pairs. Refuted if the gap closes but p18/p1, shear and joint scores do not move, or if level CRPS gets worse. Judge it on joint scores, not on CRPS of sums.

## 5. Sources

Search summaries only; I did not open the pages, so no number above rests on them.

- Predictable components: [book chapter](https://www.cambridge.org/core/books/abs/statistical-methods-for-climate-scientists/predictable-component-analysis/AA0126853FB8DFEF9F51A6FA22FB5A8F), [GFDL paper](https://www.gfdl.noaa.gov/bibliography/related_files/tns9901.pdf), [2008 paper](https://zendy.io/title/10.1175/2008jas2869.1)
- Balance operators: [2013 paper](https://link.springer.com/article/10.1007/s00703-013-0251-y), [ocean version](https://www.ecmwf.int/sites/default/files/elibrary/2006/13007-multivariate-balance-operator-variational-ocean-data-assimilation.pdf), [2020 paper](https://gmd.copernicus.org/articles/13/3789/2020/), [potential-vorticity version](https://www.ecmwf.int/sites/default/files/elibrary/2007/7929-regime-dependent-balanced-control-variable-based-potential-vorticity.pdf)
- Shape and shift: [2006.05020](https://arxiv.org/abs/2006.05020v2), [1212.1791](https://arxiv.org/pdf/1212.1791); layer inversion: [seismology paper](https://www.geol.umd.edu/facilities/seismology/wp-content/uploads/2013/02/Gao_Lekic_2018_GJI.pdf)
- Isentropic coordinates: [climate model paper](https://www.ssec.wisc.edu/theta/j_climate_journal_version.pdf), [finite-volume core](https://www.osti.gov/biblio/1039829-climate-simulations-isentropic-finite-volume-dynamical-core)
- Weather generators: [review](https://perso.univ-rennes1.fr/valerie.monbet/doc/Wilks&Wilby.pdf), [2017 paper](https://hess.copernicus.org/articles/21/6541/2017/hess-21-6541-2017.pdf), [2019 paper](https://doi.org/10.1007/S00382-019-04750-Z)
