# cross_domain: outsider report (cut short on request, 2026-12-21)

Scripts: `scripts_cross_domain/`. CPU only, nothing trained or changed in the repo. DEV 2022-23 was used as a diagnostic, never fitted.
Labels: [M] measured here, [C] read in code, [I] inferred, [G] guess.

## 1. Bottom line

1. The wind fine-tune pool mixes sharp and vertically smoothed soundings; how sharp depends mostly on era and reporting density. The bench truth is almost all sharp. No input tells the net which kind it is learning [M + C].
2. Proposed fix, from speech synthesis and image diffusion: give each training row a "report density" input and set it to "dense" at inference. One column, retrain needed, untested.
3. A place's own sounding history gives no clear wind gain and is worse for T: retrieval and local-history inputs are killed [M].
4. Classifier reweighting of members (particle physics) is killed in the form tried [M].

## 2. Findings

**F1. Smoothed soundings in the wind training pool [M]** (`t4_era.py`, `t5_same_sounding.py`, `t6_population.py`). "Straight" = share of level triplets on a line within 0.05 m/s (interpolated levels). Layer 15.5-18 km, v:

| pool | median step, m/s | step rms | straight |
|---|---|---|---|
| DEV truth 2022-23 (not filtered for completeness) | 2.10 | 3.71 | 0.03 |
| training, all | 1.09 | 2.83 | 0.25 |
| training, DEV stations, 1991-2004 | 0.90 | 2.30 | 0.28 |
| training, DEV stations, 2015-21 | 1.70 | 3.52 | 0.12 |
| training, least straight quarter of rows | 2.00 | 3.70 | 0.02 |
| training, most straight quarter of rows | 0.53 | 1.24 | 0.58 |

- Lower down it is weaker but present: v 5-11 km step rms 1.80 (most straight quarter) against 2.66 (least straight); truth 2.49.
- The processing itself is not at fault for wind: 76 complete soundings present in both files match (level rms difference 0.00). The difference is which soundings are in the pool.
- `year` is a straight-line input only (`model.py:139-140`), so it can shift the mean but not the roughness [C]. That the net therefore blends the two kinds is [I].
- Straightness is a proxy; the number of reported levels per sounding was not read.

**F2. T above 1 km is smooth by design [M + C].** Target T there is ERA5 (`T:1000` in the dataset's `correction` field). Same soundings, target/truth step variance: 0.56 (1-5 km), 0.80 (5-11), 0.66 (11-15.5), 0.43 (15.5-18); level rms difference 1.3-2.0 K; 63 soundings.

**F3. Members differ too much from each other in roughness [M]** (`t2d_trace.py`, complete DEV soundings only). Within-case sd of log mean-square step for `gxs_lr4nf4k_s100`: u 0.93 / 1.06, v 0.97 / 1.16 (1-11 / 11-18 km). The truth's residual sd is only 0.61-0.73, and that includes case-to-case prediction error.
- nu 3 and nu 8 give nearly the same numbers, so the Student-t setting is not the main cause.
- `i5e_base` is worse aloft (u 1.24, v 1.35). Above 11 km the fine-tune target is a draw from it, so the smooth ERA5 steps aloft probably come from the anchor [I].
- The stack of record (`lr4nf4k_msw3a_lqm70s50_sshigh_uv`) already repairs part: 11-18 km sd 0.78 for u and v; truth rank of roughness 0.505 for v (0.5 is ideal), but 0.611 for u and 0.632 for T.
- A blend of smooth and sharp training rows would produce this signature [I]; not proven.

**F4. A classifier separates truth from members easily [M]** (`t2_c2st.py`, on `lr4nf4k_msw3a`, i.e. before the lapse map and shuffle, not the full stack). Within-case AUC on DEV: levels u .715, v .739, T .778; vertical steps u .975, v .980, T .965. Complete soundings only, and T includes the 10-200 m steps, where members spread far too little. Read it as "roughness is identifiable", not as a skill gap: CRPS barely sees it.

**F5. Own-station history against the stack of record [M]** (`t1_station_history.py`, 758 cases, 40 stations, +-30 days, rows <= 2021). History vs model CRPS: u 0-1 km -0.5 % [-2.0, +1.2], u 12-18 +4.2 % [+2.0, +6.9], v -0.0 to +0.9 % (ties), T +10 to +14 % worse. A 50/50 pool ties on wind and is 2.3-3.5 % worse on T. Bias against history of about 1 % from resampling; RH not tested.

## 3. Ideas, ranked

### A. Report-density input, set to "dense" at inference (before Grace; top pick)
- **Design:** `q_row` = straight share over u and v above 1 km for each fine-tune row, in [0, 1]. Better if available: reported levels per km from the source file. Append as one column with `init_widen` (zero start). Inference and bench: `q = 0`.
  Validation loss: score at the row's own q; report q = 0 separately.
- **Leak check, essential:** q is computed from the target. Straight share may also carry weather (calm, smooth days). Use the reported-level count if possible; otherwise fit q on station, year and hour and use the fitted value, never the raw one.
- **Files:** one feature script modelled on `add_sonde_type_feature.py`, plus a constant column in the bench; about 40 lines [G].
- **Scope limit:** u, v and T above 11 km train on the anchor draw, so this can act on wind below 11 km only. The largest mismatch (15.5-18 km) needs idea B or the existing shuffle.
- **Evidence:** ours F1, F3. Karras et al. 2022 ([2206.00364](https://arxiv.org/abs/2206.00364), **read in part** via a page reader): augmentation parameters as input, zero at inference; FID e.g. 2.29 to 1.96 on AFHQv2, 2.60 to 2.39 on FFHQ. Speech: Hsu et al. 2018 and DenoiSpeech ([2012.09547](https://arxiv.org/abs/2012.09547)), **search summary only**: noise label in training, clean at inference.
- **Expected:** vario and shear cells, u/v 1-11 km, -0.3 to -1 %; CRPS about zero [G]. Confidence low to medium.
- **Cheapest killing test (minutes, not run):** on rows <= 2021, compare dense and sparse rows matched on station, month and hour. If step variance at 1-11 km differs by under 5 %, drop it.
- **Pass rule later:** standard gate vs `gxs_lr4nf4k_s100`, seeds 100 and 200; vario u or v better with CI < 0 on both, no FAIL cell. Dose control: the same model benched at q = 0 and at mean q.
- **Likely loser:** CRPS v 5-12 km, if q = 0 widens the spread.
- **Closest closed idea:** sonde-type (s1.104a FAIL). That gave the instrument type and used its real value at inference; this gives report quality and fixes it to "good".

### B. Conditional anchor splice (before Grace; test unfinished)
- **Cause [C]:** `anchor_splice` puts an independent random init draw above 11 km, so upper and lower parts of the target are unrelated apart from the tapered offset at the seam.
- **Design:** per row draw K = 16 init samples; pick with probability softmax(-d2 / tau), d2 = mean squared standardised u, v, T distance to the data over 5-11 km; splice that one. About 20 lines near `train.py:1403`.
- **Attack:** a frozen, too-smooth init still supplies the upper part, so this can restore coupling but not roughness. Picking the nearest draw can shrink or shift the marginals aloft.
- **Status:** `t3_splice.py` stopped before any result. The base file has 74 inputs and `i5e_base` needs 86. Use the first 86 columns of the 168-column file only after checking names and order.
- **Kill rule:** drop if the cross-seam correlation rises by < 0.05 or sd aloft changes by > 3 %.
- **Closest existing:** `cross_on_data` (part repair for u, v), SimSchaake high (post-processing). No conditional version found in my search of the docs.

### C. Local-scale loss (later; concept only)
- Divide each residual by a power (start at 0.5) of the local climatological sd, normalised to mean 1. The loss now uses one global sd per column [C].
- Bolin and Wallin ([1912.05642](https://arxiv.org/abs/1912.05642), **read in part**): CRPS gives more weight to high-uncertainty observations; their scaled score does not.
- **Attack:** the gate is raw CRPS, which rewards exactly those high-variance cases. Tail and polar cells probably get worse. Low priority.

### D. Slow drivers acting on spread (later; concept only)
- Year, ENSO, QBO etc. enter only through a mean slope [C]. Let the same slope net also give a zero-init log scale for the noise.
- **Attack:** few independent years, so easy to over-fit; leave to `theory_year_uncertainty`.

## 4. Killed

| idea | why |
|---|---|
| Retrieval, "voice cloning", local-history inputs | F5; an `analog` arch already exists |
| Classifier reweighting (DCTRGAN, [2009.03796](https://arxiv.org/abs/2009.03796), read via a page reader) | Fit on b5, read on DEV: CRPS u 5-12 +1.9 %, v 5-12 +2.1 %, v 12-18 +1.8 % (CI > 0), T ties; only 12 of 50 members effective. Its variogram loss (+6 to +10 %) is not corrected for the smaller effective ensemble, so ignore it. b5 is in-sample for the generator, which may also hurt |
| Sliced CRPS | Same as the energy score in expectation, up to a constant (argument, not tested) |
| Wind processing bug as the cause of F1 | 76 identical soundings match |

## 5. Search method and hidden assumptions

Method: list what the setup treats as fixed, ask what changes if it is false, then find a field that already met it. This came from reasoning; the planned reading on how breakthroughs happen was not done.

| hidden assumption | if false | status |
|---|---|---|
| All soundings observe the atmosphere equally sharply | net learns a blend | **false, F1** |
| ERA5 T has sounding-like structure above 1 km | smooth T steps | **false, F2** |
| Anchor draw may be independent of the data below | coupling lost | false by construction; effect size open |
| One global sd per column is the right loss unit | calm places under-trained | open, C |
| Slow drivers move only the mean | spread wrong by regime | open, D |
| Local history adds information | retrieval helps | not supported for wind, false for T, F5 |
| Integrating from the ground is neutral | error grows with height | left to `vertical_generator` |

## 6. Unfinished

- T3 splice test (no result), the matched dense/sparse test for idea A, and reported-level counts per sounding.
- Not studied: volatility surfaces, hydrology, turbulence inflow, actuarial tails, geostatistics. Single-cell and engression papers were seen as search snippets only.
- Question for `bugs_data_features`: does the source sounding file keep the number of reported levels?
