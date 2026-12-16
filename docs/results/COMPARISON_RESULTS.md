# Comparison results: Earth-GRAM vs Tempest V1 vs V2 vs climatology (CMP, from 2026-12-12)

Plan: `docs/plans/COMPARISON_TEST_PLAN.md`. Its data issues log (D1-D6) applies to every table here.
Earth-GRAM numbers appear only as ratios or % to another source; absolute GRAM scores stay in `data/kit/cmp/*.log`.
**GRAM version: Earth-GRAM 2026 (suite 2.2.0) throughout** (user direction 2026-12-13). Other versions are a version check only.
Status: live. Each section names the log it comes from.

## 1. Forecast mode (Mode F), DEV 2023, 234 case-leads (78 each at 24 / 120 / 240 h)
Log: `data/kit/cmp/modef2023_net_nonUFn.log`. Scorer: `scripts/global/cmp_modef.py`. Fair CRPS % vs **UFm** (Earth-GRAM 2026 UseForecast = GFS mean, MERRA-2). * marks a 400-bootstrap CI that excludes 0. The UFn (NCEP UseForecast) arm was still running when this was scored.

Arms:
- **V2**, the evaluated stack: v2 net + rep_bias, sd ⊕ rep_sd, + s150 / T10e / GX1 layers.
- **V2base**: the same without the layers.
- **V1**: the v1 net, base only.
- **V1full**: v1 with the layers.
- **V2net / V1net**, **as served** by `api.py`: `fc + mu`, net sd only.
- **GFS**: fc + rep_bias with rep_sd spread.
- **clim**: the station's own balloons.
- **G26m**: Earth-GRAM 2026 climate mode.

| arm | u all | v all | T all | u 24 h | T 24 h | u 240 h | T 240 h |
|---|---|---|---|---|---|---|---|
| V2 | −18.2* | −22.1* | −9.5* | −31.9* | −22.2* | −16.9* | −5.6 |
| V2base | −17.4* | −20.8* | −7.7* | −32.2* | −21.9* | −15.1* | −1.9 |
| V1 | −16.1* | −19.6* | −5.9* | −31.9* | −21.3* | −13.3* | +0.9 |
| V1full | −17.3* | −21.3* | −8.0* | −31.7* | −21.5* | −16.0* | −3.4 |
| **V2net (served)** | −16.0* | −19.7* | −1.9 | −27.7* | −9.4 | −14.9* | +0.9 |
| **V1net (served)** | −14.6* | −18.4* | +0.4 | −27.6* | −8.3 | −12.9 | +4.2 |
| GFS + rep | +6.2 | +4.8 | +6.3 | −29.3* | −20.6* | +22.3 | +20.2 |
| clim | +29.6 | −0.9 | +55.4 | +95.3 | +116.4 | −13.6 | +13.2 |
| G26m (climate) | +32.1 | +20.9 | +55.9 | +99.0 | +117.1 | −12.0 | +13.6 |

Calibration, all heights. ss = spread/skill (ideal 1); miss = truth outside the 5-95 % band (ideal 0.10).

| arm | ss 24 h (u / T) | miss 24 h (u / T) | ss 240 h (u / T) |
|---|---|---|---|
| V2 | 0.84 / 0.82 | 0.16 / 0.16 | 0.87 / 0.94 |
| V2net (served) | **0.49 / 0.34** | **0.42 / 0.51** | 0.81 / 0.79 |
| GFS + rep | 0.68 / 0.72 | 0.25 / 0.20 | 0.19 / 0.30 |
| UFm (GRAM) | 2.81 / 2.57 | 0.01 / 0.02 | 0.82 / 0.95 |

Findings:
1. **Every Tempest arm beats Earth-GRAM UseForecast at every lead in u and v**: −13 to −32 % CRPS.
2. At 24 h the gain is mostly **GRAM's spread**. GRAM-UF adds climate-sized perturbations to a forecast mean: spread/skill 2.6-3.1 and almost no misses. GFS + rep alone already gets −29 % u at 24 h. The gap closes by 120 h (ss 1.3-1.6) and GRAM-UF is slightly underdispersed by 240 h.
3. **V2 vs V1**: V2 is better at every lead. Most of the gain is at 240 h (u −16.9 vs −13.3, T −5.6 vs +0.9), and it comes from the layers: V1full almost closes the gap.
4. The s150 layer **hurts u 0-1 km at 24 h** (V2 −12.4 vs V2base −16.0). Tested post hoc as V2g24 and rejected: v 0-1 km offsets it (§1b).
5. At 240 h **clim beats V1 and V2net** for u 0-1 km (−35 vs −17 / −21). The forecast has no low-level skill left at 10 days.
6. **Served-path gap (key finding)**: `api._global_forecast_set` → `GlobalForecast(FORECAST_BUNDLE).sample` serves `fc + mu + sd·z`, with no rep_bias, no rep_sd and no layers. The v1 and v2 tables.npz files hold only xm, xs, ys, C. As served, V2 is badly **underdispersed at 24 h**: ss 0.34 in T, and half the observations fall outside 5-95 %. It loses 13 points of T CRPS against the evaluated stack, and its edge over served V1 shrinks to about 1.4 / 1.3 / 2.3 points (u / v / T). The FINAL_COMBINATION "stack on" numbers are therefore **not what the API serves**. Fixing it means shipping rep_bias / rep_sd (and the layers) with the bundle. That is a change to the frozen bundle, so it is not made here and waits for the user.

### 1b. Served-path cost and post-hoc candidates (DEV 2023, base = V2; log `data/kit/cmp/modef2023_baseV2_posthoc.log`, POST HOC)
% fair CRPS vs the evaluated V2 stack; ! means the CI is > 0 (worse than V2).

| arm | u all | v all | T all | T 24 h | T 240 h |
|---|---|---|---|---|---|
| V2net (as served) | +2.7! | +3.1! | +8.4! | +16.4! | +6.9! |
| V2rsd (served + rep_sd) | +1.1 | +1.7! | +4.8! | +5.8! | +5.7! |
| V2base (+ rep_sd + rep_bias, no layers) | +1.0 | +1.7! | +2.0! | +0.4 | +4.0! |
| V2g24 (layers off at 24 h) | −0.1 | +0.1 | +0.1 | +0.4 | 0 |

- The served path costs **2.7 / 3.1 / 8.4 %** (u / v / T) against what was evaluated. rep_sd alone recovers the wind loss. rep_bias carries the T loss (the 24 h T bias is −0.22 K served vs −0.11 K). The layers add a further 2-4 % at 240 h.
- **V2g24 is rejected**: the u 0-1 km gain at 24 h (−4.1 %) is cancelled by v 0-1 km (+4.7 %), and neither CI excludes 0. The s150 layer stays on at all leads.

### 1c. Is the served-path fix necessary? (evaluation, 2026-12-13)
**Yes, at least the representativeness part.** The reasons:
1. **Calibration.** The served ensemble claims far more certainty than it has. At 24 h, 42 % (u) and 51 % (T) of balloon values fall outside its 5-95 % band, where 10-12 % is right. A user who sizes margins from the spread is misled four- to five-fold at short lead. No other defect found in the comparison is this large.
2. **Score.** It is 2.7 / 3.1 / 8.4 % worse (u / v / T) than the configuration the freeze verdict reports. The T loss is 16 % at 24 h. All three CIs exclude 0.
3. **Against Earth-GRAM it still wins on wind** (−16 / −20 %). In T it does not: −1.9 %, CI includes 0. Served V1 is +0.4 %. So the "beats GRAM UseForecast in every variable" claim holds only for the evaluated stack.
4. **The fix is cheap and safe.** The net, copula and gates are unchanged. Only two (D,) tables already fitted on 2016-2021 balloons are added: `rep_sd` and `rep_bias` from `data/kit/rebuild/rk2/`. `GlobalForecast` already read `rep_sd` from tables (RK2c, opt-in). `rep_bias` is new, opt-in the same way, and absent tables leave behaviour bit-for-bit unchanged.

**Done (opt-in, default unchanged):**
- `tempest/output/global_forecast.py` reads an optional `rep_bias` table and adds it to mu in `correct()` and `arms()`.
- New bundle tag `models/global/modeF_v2_rep` = modeF_v2 + rep_sd + rep_bias, built by copy, with modeF_v2 untouched. Models are not in git; it is local, as every bundle.
- Two tests in `tests/test_global_forecast.py`:
  - rep_bias shifts mu only;
  - the bundle tables equal the RK2 files.

  11/11 pass.
- What modeF_v2_rep serves = the **V2base** arm: +1.0 / +1.7 / +2.0 % vs the full stack, and +0.4 % at T 24 h (CI includes 0).

**Not done:**
- **The s150 / T10e / GX1 layers.** They need the station clim inputs at serve time, a bigger port. They are worth a further 1-2 % overall (4 % T at 240 h). That is a follow-up, not a blocker.
- **The default flip** (`api.FORECAST_BUNDLE` → modeF_v2_rep). It changes the frozen default and waits for the user's go. Recommendation: flip.

### 1d. Both Earth-GRAM 2026 modes in forecast mode (DEV 2023; logs `data/kit/cmp/modef2023_full_baseUFm.log`, `..._baseUFn.log`)
UFn = Earth-GRAM 2026 UseForecast with NCEP climate perturbations; UFm = the same with MERRA-2. Same GFS mean, same 234 case-leads.

| % fair CRPS | u all | v all | T all | u 24 h | T 24 h | u 240 h | T 240 h |
|---|---|---|---|---|---|---|---|
| UFn vs UFm | −0.4 | −0.7* | −0.4* | −2.3* | −1.7* | +0.7 | +0.4 |
| V2 vs UFn | −17.9* | −21.6* | −9.1* | −30.4* | −20.8* | −17.5* | −6.0 |
| V1 vs UFn | −15.8* | −19.0* | −5.5* | −30.4* | −19.9* | −14.0* | +0.5 |
| V2net (served) vs UFn | −15.6* | −19.1* | −1.5 | −26.0* | −7.9 | −15.5* | +0.4 |
| clim vs UFn | +30.1! | −0.2 | +56.0! | +99.8! | +120.1! | −14.3 | +12.8 |

- **The NCEP mode is the slightly better GRAM forecast**: 2-3 % at 24 h (u / v / T, CIs exclude 0), mostly 0-1 km (u −6.4 %, v −6.8 %). The two modes converge by 120 h. At 240 h MERRA-2 is better at u 0-1 km (UFn +4.5 %!). Both are overdispersed at 24 h (ss 2.7-3.1 NCEP, 2.8-3.1 MERRA-2). NCEP is a little less so, which is where its 24 h gain comes from.
- **Every conclusion of §1 holds against either GRAM mode.** The margins move by ≤ 1.5 points. V2 beats both modes at every lead in u and v; T at 120 / 240 h is a tie with either.
- UFn/UFm differ although NCEP climate mode is bit-identical across GRAM versions (D1): D1 is about the version, not the mode.

## 2. Climate mode, Earth-GRAM 2026, DEV 2022-23 (logs `data/kit/cmp/score_dev_all.log`, `score_dev_g26_deep.log`, `score_dev_droprep.log`; `--deep` POST HOC)
Base = V2 (`StackAtmosphere()`), 1043 scored cases, 44 stations, 100-member ensembles, standard ensemble CRPS, station-block bootstrap. Ratio = source CRPS / V2 CRPS (> 1 = worse than V2); * = CI excludes 1. G26m = Earth-GRAM 2026 MERRA-2 mode, G26n = NCEP mode.

| cell | V2raw | V1 | clim | G26m | G26n |
|---|---|---|---|---|---|
| u 0-1 km | 1.016* | 1.050* | 0.994 | 1.100* | 1.092* |
| u 1-5 km | 1.007* | 1.017* | 1.000 | 1.018* | 1.021* |
| u 5-12 km | 1.003 | 1.008 | 1.027* | 1.024* | 1.027* |
| u 12-18 km | 1.003 | 1.032* | 1.061* | 1.050* | 1.055* |
| v 0-1 km | 1.007 | 1.029* | 0.997 | 1.074* | 1.073* |
| v 1-5 km | 1.002 | 1.000 | 1.006 | 1.013* | 1.021* |
| v 5-12 km | 1.000 | 1.000 | 1.005 | 1.006 | 1.009 |
| v 12-18 km | 1.006* | 1.003 | 1.004 | 1.000 | 1.006 |
| T 0-1 km | 1.014* | 1.084* | 1.027* | 1.163* | 1.215* |
| T 1-5 km | 1.005* | 1.026* | 1.041* | 1.051* | 1.061* |
| T 5-12 km | 1.001 | 1.026* | 1.060* | 1.059* | 1.069* |
| T 12-18 km | 1.002 | 1.129* | 1.118* | 1.118* | 1.119* |

V2raw is the generator without the served layers; it is 1.00-1.016 everywhere, so the layers add only 0-1.6 %.

Findings:
1. **V2 beats Earth-GRAM 2026 in climate mode in 10 of 12 cells for both modes** (CIs exclude 1); the other two (v 5-18 km) are ties. GRAM never beats V2 in any cell.
2. **Version**: G26m ≈ G24m within 0.1 % in every cell; G26n = G24n = G16n bit-for-bit (D1). The 2026 suite changes the MERRA-2 path only slightly and the NCEP path not at all.
3. **MERRA-2 vs NCEP**: NCEP is a little better for u at 0-1 km (1.092 vs 1.100), MERRA-2 clearly better for T at 0-1 km (1.163 vs 1.215) and slightly better elsewhere. NCEP has the smaller T 0-1 km bias, MERRA-2 the smaller surface-u bias (see the log), so the MERRA-2 T advantage is spread, not mean.
4. **Tails (threshold-weighted CRPS)**: strong wind at 0-1 km (speed > q90) is GRAM's worst tail: MERRA-2 +39.5 % worse, NCEP +8.2 %. Cold tails (T < q10) at 0-1 km are +15-17 % worse for both. Warm tails at 0-1 km: NCEP +21.7 %, MERRA-2 +6.9 % (tie). The v variogram score is +15.9 % / +12.7 % worse (GRAM's vertical structure is less realistic); min T 5-18 km about +10 %.
5. **Calibration (miss rate outside 5-95 %; a perfect 100-member ensemble scores 0.118)**: V2 0.118 / 0.125 / 0.112 (u / v / T) is on target. G26m 0.140 / 0.138 / 0.185, G26n 0.163 / 0.166 / 0.197: GRAM is under-dispersed, worst in T. Spread/skill in 0-1 km: GRAM-NCEP ≈ 0.80, GRAM-MERRA-2 0.95-1.0 for wind and 0.83 for T, V2 0.97-1.04. V2's rank histogram is near-flat.
6. **Strata** (mean ratio over the 12 cells, G26m / G26n): polar 1.083 / 1.096, tropics 1.077 / 1.056, mid-latitudes 1.034 / 1.042. GRAM is furthest behind in polar regions; NCEP is the better GRAM mode in the tropics only. At stations above 500 m G26m is 1.033 (its best stratum), and clim 1.005.
7. **Stations**: only 1 of 44 stations has GRAM better than V2 on average (both modes); V1 6/44, clim 7/44. Worst GRAM stations: USM00091285 (Hilo; 1.204 MERRA-2 / 1.099 NCEP), AYM00089664 (McMurdo; 1.178 / 1.296), AYM00089611, RSM00024688 (Oymyakon), CAM00071917 (Eureka), AYM00089002: islands, Antarctica, the Arctic and Siberian inversions.
8. **Heights**: GRAM's deficit is largest at the surface (u at 10 m 1.287 / 1.175; T at 10 m 1.232 / 1.247), falls to about 1.01-1.02 for wind at 2.5-9 km, then grows again for T above 13 km (1.09-1.15). v above 5 km is level with V2 (1.00-1.01). clim beats V2 slightly for u and v below 2 km (0.987-0.998): the one place where V2's generator still trails the raw station climatology. V1's worst is T at 17-18 km (1.23-1.25), which V2 fixed.
9. **Months**: the GRAM deficit is present in every month (1.037-1.088); worst in Feb, Jul, Nov and Dec. There is no season where GRAM catches up.
10. **Sensitivity to repaired GRAM cases (D5)**: dropping every case repaired in any GRAM run (109 cases, n = 934) leaves the ratios unchanged (G26m u 0-1 km 1.097*, T 0-1 km 1.162*). The repairs do not drive the result.
11. **Climatology**: clim (the station's own 2000-2021 balloons) ties V2 for wind below 5 km and is worse in T (12-18 km 1.118*). Note D6: clim ties within ±0.3 % are ties.

What it means: Earth-GRAM is a gridded reanalysis climatology. It does not know the local surface (inversions, coastal and island boundary layers, terrain) and its upper-T spread is too narrow. In the free troposphere, where reanalysis climatology is good, it is close to V2 (within 1-3 %). V2's advantage is a near-surface and tropopause advantage plus calibrated spread.

## 2b. Climate mode, locked years 2024 and 2025 (out of sample; logs `score_y2024.log`, `score_y2025.log`, `..._deep.log`)
Scored once after the DEV run (user go). Same 44 stations, same scorer. n = 526 cases (2024), 348 (2025).

| cell | 2024 V1 | 2024 clim | 2024 G26m | 2024 G26n | 2025 V1 | 2025 clim | 2025 G26m | 2025 G26n |
|---|---|---|---|---|---|---|---|---|
| u 0-1 km | 1.058* | 0.978* | 1.144* | 1.117* | 1.065* | 1.007 | 1.105* | 1.092* |
| u 1-5 km | 1.014 | 0.998 | 1.026* | 1.033* | 1.016 | 1.013* | 1.021 | 1.021* |
| u 5-12 km | 1.004 | 1.013 | 1.016 | 1.017 | 0.999 | 1.023* | 1.016 | 1.007 |
| u 12-18 km | 1.016 | 1.029* | 1.026 | 1.027* | 1.013 | 1.045* | 1.035* | 1.028* |
| v 0-1 km | 1.018 | 0.988 | 1.054* | 1.050* | 1.054* | 0.998 | 1.113* | 1.099* |
| v 1-5 km | 1.006 | 0.998 | 1.008 | 1.003 | 1.007 | 1.003 | 1.021* | 1.027* |
| v 5-12 km | 1.002 | 0.994 | 1.002 | 1.000 | 0.994 | 1.007 | 1.011 | 1.012 |
| v 12-18 km | 1.007 | 1.005 | 1.001 | 1.005 | 0.996 | 1.018* | 1.011 | 1.011 |
| T 0-1 km | 1.080* | 1.053* | 1.154* | 1.218* | 1.081* | 1.046 | 1.131* | 1.200* |
| T 1-5 km | 1.044* | 1.053* | 1.056* | 1.065* | 1.028* | 1.078* | 1.056* | 1.109* |
| T 5-12 km | 1.006 | 1.108* | 1.064* | 1.093* | 1.007 | 1.102* | 1.046* | 1.075* |
| T 12-18 km | 1.068* | 1.132* | 1.139* | 1.112* | 1.069* | 1.117* | 1.075* | 1.100* |

Findings:
1. **The DEV result replicates in both unseen years.** V2 beats both GRAM modes in the boundary layer and in T by about the same margins as in DEV (u 0-1 km +9-14 %, T 0-1 km +13-22 %). GRAM is never significantly better than V2 in any cell in either year. As in DEV, v above 1 km is mostly a tie (2024: 1.000-1.008). Mean ratio over the 12 cells by zone, 2024: polar 1.061 / 1.071, tropics 1.146 / 1.108; 2025: polar 1.075 / 1.085, tropics 1.056 / 1.043.
2. **MERRA-2 vs NCEP holds**: NCEP is the better GRAM mode for surface wind, MERRA-2 for T below 12 km, in both years (T 12-18 km flips: NCEP better in 2024, MERRA-2 in 2025).
3. **Calibration holds**: miss 5-95 for T: V2 0.116 (2024) / 0.113 (2025), G26m 0.201 / 0.174, G26n 0.208 / 0.195. V2 stays calibrated out of sample; GRAM stays under-dispersed.
4. **clim beats V2 for u 0-1 km in 2024 (0.978*)**, the only significant clim win anywhere. It is small and appears only in 2024; in DEV it is a tie (0.994). clim is worse than V2 in T 5-12 km in 2024 (1.108*). In 2025 V2raw is 1.023* worse than V2 in v 0-1 km (the layers help).
5. **Stations**: GRAM beats V2 at 2/44 (MERRA-2) and 3/44 (NCEP) stations in 2024, 4/44 and 1/44 in 2025. Hilo (USM00091285) is the worst GRAM station in both years (1.24 / 1.34 MERRA-2).
6. **Tails 2024**: speed > q90 at 0-1 km: G26m +47.4 %, G26n +11.1 % (the MERRA-2 strong-wind weakness replicates). T < q10: +31.6 % / +35.4 % at 0-1 km and +30.7 % / +16.0 % at 12-18 km.
7. **Months**: every month in both years has GRAM worse than V2 (1.025-1.095).
8. V1 stays between V2 and GRAM (2025 u 0-1 km 1.065*; 2024 T 0-1 km 1.080*).

## 2v. Climate mode, version check: Earth-GRAM 2024b, DEV 2022-23 (logs `data/kit/cmp/score_dev_g24m.log`, `score_dev_g24_deep.log`; `--deep` diagnostics are POST HOC)
Base = V2 (`StackAtmosphere()`), 1043 scored cases, 44 stations, station-block bootstrap. Ratios are source CRPS / V2 CRPS (> 1 = worse than V2). * = CI excludes 1. This is the 2024b version check; the primary Earth-GRAM 2026 table is §2.

- **Cells**: G24m is worse than V2 in every one of the 12 var × band cells. The biggest gaps are u 0-1 km 1.100*, T 0-1 km 1.164*, T 12-18 km 1.118*. V1 is also worse at T 12-18 km (1.129*). clim ties V2 for low-level wind.
- **Miss rate 5-95 (T)**: V2 0.112, V1 0.164, G24m 0.186 (nominal 0.10). GRAM T is under-dispersed against single balloons.
- **Stations** (mean ratio over the 12 cells): stations where the source beats V2 are V1 6/44, clim 7/44, G24m 1/44, G24n 1/44. The only GRAM win is SHM00068906 (0.977 MERRA-2 / 0.966 NCEP). The worst GRAM stations are AYM00089664 (1.169 / 1.296), then AYM00089002, CAM00071917 and RSM00024688 (about 1.12-1.14): Antarctic coast, the Canadian Arctic and Siberia.
- **Heights**: GRAM is worst at the surface (u at 10 m 1.284 MERRA-2 / 1.175 NCEP; T at 10 m 1.24 / 1.25), and again for T at 14-18 km (1.12-1.16). Above 5 km, GRAM v is level with V2 (1.00-1.01). V1's worst is T at 17-18 km (1.23-1.25). clim is slightly better than V2 for u / v below 2 km (0.987-0.998). That is the one place where V2's generator still trails the raw station climatology.
- **MERRA-2 vs NCEP (2024b)**: NCEP is better for surface u, MERRA-2 is better for T at 100-500 m (NCEP 1.26 vs 1.20).
- **Months**: GRAM is worst in Feb, Nov, Dec and Jul (about 1.07-1.09). V1 is worst in Feb and Nov.
- **What it means**: GRAM's deficit is a boundary-layer and tropopause / lower-stratosphere one. Its 0-1 km climatology is a gridded reanalysis mean that does not know the station's local surface. Its upper-T spread is too narrow. Free-troposphere wind is where GRAM is at its best and matches V2.

## 1e. Forecast mode, locked year 2024 (out of sample; log `data/kit/cmp/modef2024_baseUFm.log`, base UFm; `..._baseUFn.log`)
261 case-leads (87 each at 24 / 120 / 240 h), same arms and scorer as §1, nets from `mf_fc_2024.npz`. Scored once, after the DEV run (user go 2026-12-12). % fair CRPS vs **UFm**; * CI < 0, ! CI > 0.

| arm | u all | v all | T all | u 24 h | T 24 h | u 240 h | T 240 h |
|---|---|---|---|---|---|---|---|
| V2 (evaluated stack) | −21.6* | −24.4* | −8.0* | −29.6* | −10.8 | −22.0* | −11.1* |
| V2base (= modeF_v2_rep) | −20.5* | −22.6* | −5.6 | −29.3* | −10.5 | −20.1* | −6.0 |
| V1 | −19.6* | −21.6* | −5.4 | −30.1* | −10.3 | −17.8* | −6.2 |
| V1full | −21.0* | −23.6* | −7.8* | −30.5* | −10.7 | −20.4* | −11.2* |
| **V2net (served)** | −18.6* | −21.5* | **+2.7** | −23.9* | +6.4 | −19.5* | −2.1 |
| V1net (served) | −17.6* | −20.4* | +3.1 | −24.7* | +7.0 | −17.1* | −2.3 |
| GFS + rep | +3.3 | +5.8! | +11.2! | −27.1* | −7.6 | +19.0! | +21.6! |
| clim | −1.6 | −4.3 | +43.9! | +41.2! | +93.4! | −31.6* | +5.9 |
| V2rsd (served + rep_sd) | −20.2* | −22.6* | −1.8 | −28.7* | −4.7 | −19.8* | −3.4 |
| UFn | −0.6* | −0.7* | −0.5* | −2.3* | −1.9* | +0.5! | +0.3 |
| G26m (climate) | +28.9! | +9.0 | +44.2! | +84.9! | +93.9! | −10.5 | +6.2 |

Calibration at 24 h (all heights): miss 5-95 u / T: V2 0.19 / 0.21, **V2net 0.41 / 0.58**, UFm 0.01 / 0.03, UFn 0.02 / 0.03. Spread/skill T: V2 0.71, V2net 0.31, UFm 2.41.

Findings (2024 vs DEV 2023):
1. **The wind result replicates out of sample.** Every Tempest arm beats both GRAM UseForecast modes in u and v at every lead (−17 to −31 %), CIs exclude 0. The margins are, if anything, larger than in 2023 (V2 u all −21.6 vs −18.2).
2. **The served-path finding replicates and is worse in 2024.** As served, V2 is +2.7 % *worse* than GRAM-UF in T (2023: −1.9 %), +6.4 % at 24 h. 58 % of balloon T values fall outside the served 5-95 % band at 24 h. The evaluated stack is −8.0* in T. So the fix in §1c is confirmed necessary on unseen data.
3. **modeF_v2_rep (V2base) on 2024**: −20.5 / −22.6 / −5.6 % vs UFm. It recovers the T loss (served +2.7 → −5.6) but its T CI includes 0; the layers (V2 −8.0*, V1full −7.8*) are what make T significant, mostly at 240 h (−11 vs −6). The layer port therefore matters more than 2023 suggested. *(2026-12-15, 0ot: ported; the served default is now modeF_v2_full, with GX1 on via station=.)*
4. **V2 vs V1**: the gap is the same size as 2023 (≈ 1-3 points), again from the layers at 240 h; V1full ≈ V2.
5. **T at 24 h**: no Tempest arm beats GRAM-UF significantly in T at 24 h in 2024 (−10 to −11, CIs include 0). In 2023 they did (−21 to −22*). T at short lead is the weakest Tempest cell.
6. **clim at 240 h** again beats every forecast arm in wind (u −31.6*), as in 2023: by 10 days the station climatology is the best low-level wind forecast. Tempest's 240 h wind spread is right (ss ≈ 1.0) but its mean adds nothing over clim there.
7. **UFn vs UFm**: NCEP slightly better at 24 h (−2.3* u, −1.9* T), MERRA-2 slightly better at 240 h u (+0.5!). Same pattern as 2023.
8. GFS + rep is good at 24 h (−27 % u) and collapses by 240 h (ss 0.2, miss 0.68): a deterministic forecast with only representativeness spread is not an ensemble.

Against **UFn** (NCEP UseForecast, `modef2024_baseUFn.log`), all leads: V2 −21.1* / −23.8* / −7.5* (u / v / T), V1 −19.1* / −21.0* / −4.9, V2net −18.2* / −20.9* / **+3.3**, clim −1.0 / −3.7 / +44.7!. At 24 h V2 −28.0* / −28.3* / −9.1; at 240 h −22.4* / −25.6* / −11.3*. Every 2024 conclusion above holds against either GRAM mode; margins move ≤ 1 point.
