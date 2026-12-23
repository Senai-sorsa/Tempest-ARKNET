# Final investigation (FINAL_VARIANT_TEST_PLAN §7), 2026-12-12

Rows 0o1-0o5 in MASTER_PLAN §7. Scripts and logs: `data/kit/rebuild/fi/` and `data/kit/rebuild/q3/*_fi1.*`.
All scores are on DEV 2022-23 (Mode F: DEV 2022 rows), every fit is on years up to 2021, and no holdout station was used.

## 1. Direction: what the plans and logs say we actually need

The local work (profile stack, flight stack, Mode F retrain, D5 mix) is decided: combination blocks A-I are closed, and FINAL_COMBINATION §5 lists the defaults. What is left before the freeze:

1. Show that the picked pieces hold **in every region**, not only pooled on a bench that is polar-heavy (14 of 44 DEV stations polar, 2 above 1000 m). This was the user's request, and it is the gap an engineer would raise first. TR1-TR5 below.
2. Close the items the freeze is waiting on (§3), each with its owner (user OK or freeze step).
3. Then the freeze (needs the user's go), the final test, and the G setup (GLOBAL_PLAN). The transfer results below set the G-setup fit rule: **the fit station set must cover every latitude band** (TR2).

## 2. Results

### 0o1: K-check rerun (tag fi1, `scripts/q3_kinks.py`, new opt-in Q3_TAG / Q3_IDS; new checks K8-K10)

| check | result |
|---|---|
| K1 full pytest, default thread env | PASS: 648 passed, 4 skipped (asset-dependent: Denver Mode F assets, HRES archive, station map, one-template-set bundle), 13 min |
| K2 default paths vs HEAD | PASS: Mode F train+predict identical, dp6 preds max diff 0 |
| K3 candidate ensembles well formed | PASS |
| K4 locked path / year guard | PASS: 116 changed files, 0 breach lines |
| K5 logging complete (0m/0n/0o ids) | PASS: 72 ids |
| K6 AUD-105 X6 split-half | FAIL as before: gx22tp2 has no full-DEV win, so v1 (gx22k_tfade3) stays. Not a bug, a closed variant. |
| K7 queue verdict lines | not run: it reads the old queue log, which has no new lines since 2026-12-11 |
| K8 (new) changed library defaults vs HEAD | PASS: 80 files, 0 changed defaults; 2 new non-off defaults, both inert (`rh_spread=1.0` runs only if != 1.0; `subgrid.add(kind='gx21')` uses unchanged PARAMS) |
| K9 (new) FREEZE_CHECKLIST §1 artefact hashes | PASS: 18 of 18 match |
| K10 (new) personal data / secrets / attribution trailers in uncommitted text files | PASS: 156 files, 0 hits (the first run flagged 2 rule-text quotes; the pattern now matches trailers only) |

### 0o2: TR1 / TR2, profile stack per region (`fi/tr1_region.py`, seeds s100 and s200)

Full stack (G + V3 + CM1c) vs base, per latitude band, station-block bootstrap.

- **TR1: FAIL on one cell, both seeds.** Tropics v 5-12 km +0.59 % [+0.12, +0.98] (s100) and +0.41 % [+0.07, +0.75] (s200). Removing CM1c fixes that cell (-0.5 % on both seeds), but costs tropics T 0-1 km +3.3 %, so CM1c stays. Every other region x metric is better or not significant. Area-weighted vs pooled: the near-surface wind gains are larger area-weighted (u 0-1 km -2.7 % vs -2.1 %). Tropics T 5-12 km (+1.3 %, CI crosses 0) and v aloft sit near zero area-weighted.
- **Seed-robust 'local-cost' layers** (removing them helps a region by >= 0.2 pt with CI < 0, on both seeds):
  - tropics: CM1c on v 5-12 km, T 5-12 km and bwind v low; V3 on T 0-1 km and vario T;
  - Smid: S2 on v 1-5 km, T 1-5 km and vshear 0-1;
  - polar: V3 on vario u and vario v; CM1c on T 12-18 km.

  They are small next to each layer's pooled gain. They go in as known limits, not as removals: removing a layer region by region would be a DEV-picked switch.
- **TR2 (leave one region out of the fit): FAIL, both seeds.** If a region has no stations in the 2021 fit, its near-surface gain shrinks:
  - Nmid: u 0-1 km +0.75 pt; u/v shear 0-1 km +0.75 to +0.93 pt;
  - Smid: v 0-1 km, v 1-5 km and shear about +0.5 to +0.9 pt;
  - polar: T 12-18 km +0.7 to +0.8 pt; minT 5-18 +1.1 pt.

  The full stack still beats base everywhere (for example Nmid shear -3.6 % -> about -2.7 %). **Lesson for G:** V3 k and CM1c w must be fit on stations from every band, and a region with no fit stations should expect about 25 % less of the near-surface gain. Caveat: several tropics LORO rows are exactly 0.00 %, meaning the tropics stations barely move the fitted terms for those metrics.

### 0o3: TR4, Mode F block C pick per region (`fi/tr4_modef_region.py`, DEV 2022 ERA5 rows, 338,651 rows)

Memory-light: the rows are memory-mapped (uncompressed npz members), scored in chunks, with 2-seed moment-matched ensembles. The self-check (mmap equals np.load; chunked band CRPS equals the judge CRPS; an ensemble of one net with itself equals the net) passed.

- **B: REC (mf2r_rec_ens2, the pick) vs SHIP (v4p300_do01), u/v/T: TRANSFER PASS in every region.** Mean change: tropics -0.44 %, Nmid -0.28 %, Smid -0.21 %, polar -0.20 %, high ground (> 1000 m) -0.30 %. There are 0 cells > 0.5 % worse with CI > 0 in any region. The ship decision holds on 338 k ERA5 rows, not only on the 78 balloon cases it was picked on.
- **A: REC vs the retrained plain net (PLN ensemble): FAIL in the tropics only.** Tropics T 1-5 km is +1.0 / +0.8 / +0.5 % at 2-5, 5-8 and 8-10 d, and T 12-18 km is +0.7 % at 8-10 d (3 cells > 0.5 % with CI > 0). The mean over tropics cells is still -0.25 %, and every other region passes (polar -0.40 %). This is not the ship comparison: PLN is not shipped. It is a known limit of the rec recipe (the T 12-18 km column weight trades tropics T 1-5 km).

### 0o4: TR5, region-resolved fit (`fi/tr5_region_fit.py`)

Rule (set before): region-resolved fit (V3 k and CM1c w fit on region R's 2021 stations only) PASSES if 0 cells are worse than the pooled fit by > 0.3 pt with CI > 0 and >= 3 are better, on both seeds.

**FAIL, both seeds.** s100: 13 worse, 14 better; s200: 15 worse, 14 better. The in-region fit fixes the tropics v 5-12 km cell (-0.5 %), Smid T 0-1 km (-1.8 to -2.4 %) and Nmid shear (-0.9 to -1.3 %). It loses polar winds aloft and variograms (+0.5 to +1.0 %), tropics vario u (+0.9 %) and T 0-1 km (+0.6 %). With 8-14 stations per band the fit is too noisy. **The pooled fit stays.** For G: fit on all bands pooled (TR2); partial pooling (region terms shrunk toward the pooled fit) with the much larger IGRA station set is the candidate to test in the G setup, not before the freeze.

## 3. Gap list (what an engineer will point at), with owner and status

| # | gap | status / owner |
|---|---|---|
| 1 | Scores were pooled; regional transfer was untested. The bench is polar-heavy. | Done now: TR1/TR2/TR4/TR5 (above). Known limits added. |
| 2 | Mode F stack decisions (blocks C/D, swap rule) rest on 78 balloon cases (RK2 2023), and the block C pick came after about 15 recipe variants on the same DEV: winner's curse risk. | Partly answered: TR4 B shows the pick beats the shipped net in every region on 338 k ERA5 rows (2022). The balloon-level gain size stays uncertain; the final test (2026H2) is the fresh-data check. |
| 3 | D5 mix weights are fit on HRES/IFS 2021, but the runtime source is GEFS (D9). | Open: a GEFS-source refit needs the GEFS rows for <= 2021 (2016-19 exist). Ask the user (Questionstoasklater). Until then: limit. **Update 2026-12-12 cycles:** partly covered. Block C/D was judged on RK2 2023 balloon cases with GFS inputs (`fc_mf_net.py`, `rk2/modef_v1_gfs.npz`), and the D5 form passed on the GEFS-trained arms (0l1 / 0l4 16/16). A GEFS-source refit of the shipped arms needs the MF-src retrain, which comes after the freeze. |
| 4 | GEFS covers 2016-19, leads to 240 h only; days 11-16 were promised. | Limit: days 11-16 fall back to the clim ramp (0l5: near-clim by day 16). Write up in the README limits. |
| 5 | Shipped `tropo_clim.npz` was fit on 1991-2023, which includes DEV 2022-23. | Open question (Questionstoasklater line 140). p99 diff 100 m vs the <= 2021 fit. Fix at the freeze: rebuild on <= 2021 (needs the user's OK, it changes a shipped artefact). **Update 2026-12-12 cycles:** row 0o6 runs the GX22le retrain on the <= 2021 table plus arm R (runtime-only swap), with the rule set in `configs/rebuild/gx22le_s*.toml`. The bundle swap is still a freeze step. **Done (0o6): PASS** (worst seed-mean cell +0.20 pt, worst seed +0.4 pt; arm R +-0.0 %), so the freeze build takes the <= 2021 table + the GX22le retrain. |
| 6 | Golden hashes depend on the thread count. | K1 in the default thread env now PASSES. The freeze regenerates the goldens (C6) and must record the thread env. |
| 7 | 4 tests skip when assets are missing (Denver Mode F, HRES archive, station map, template set). | Limit: document it in the test README; a clean clone runs 648 of 652. |
| 8 | StackAtmosphere puts scripts/global on sys.path at import. | Code smell, not a bug; mention, do not change before the freeze. |
| 9 | To-do-Concise status line stale (2026-12-06) and contradicts newer rows (0l8/0l9 say no lead split, 0ny uses lead-resolved weights). | Fixed now: status refreshed; 0l8/0l9 marked superseded by 0ny for the full stack. |
| 10 | Block I must be rerun on the final bundle; bundles for mf2r_rec_ens2 + the D5 mix are not built. | Freeze step (needs the user's go). |
| 11 | rh_spread factor fit on <= 2021 not done. | Freeze step. **Update 2026-12-12 cycles:** the fit is running: `rebuild_rh.py model --tag b5` on the shipped bundle (0o7 fixed the ztrop crash), then the f scan on b5 2019-21 and a DEV check. **Done (0oa):** f* = 1.30, DEV 0-5 km -1.57 % [-1.90, -1.25]; default flipped. |
| 12 | C8 lat-aware retrain not done. | Open; after the freeze or as G work. TR2 supports a lat-covering fit set. |
| 13 | More than 100 uncommitted files since 24cd7c2: a power loss or disk failure could lose them. | Needs the user's OK to commit (K10 PASS: nothing private in them). |
| 14 | BUFR wind-only extract (`gx21_raw_extract6.log`) died after tar 201910 (last write 07:19), so the FR judges are blocked. | Recorded; not restarted (hard lock: do not restart killed jobs). User decides. **Update 2026-12-12 cycles:** not dead. The extract finished: all 10 tars are in `data/kit/rebuild/gx21_raw/` (201910 was the last, written 07:19). The FR-3 final 2019 judge is running (`gx21_raw_final2019_s{0,1}.log`). |
| 15 | final_combo REPORT block C row said "pending". | Fixed now: points to the 0nt pick + TR4. |
| 16 | K7 reads a stale queue log. | Noted; K7 is a reporting helper, not a gate. |
| 17 | (new) Tropics v 5-12 km +0.4-0.6 % from CM1c; tropics T 1-5 km cost of the rec recipe vs plain. | Known limits (FINISHING_PLAN). |

