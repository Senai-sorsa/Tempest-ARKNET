# Comprehensive audit triage (Plan D4), 2026-12-11

Source: `tempest_arknet_audit_findings.json` (140 findings, user Downloads, read only). `gemini_audit_ignore_list.md` respected: none of the 140
is on it (audit slot-4 clearance, quoted in the `Ignore match` column). Each status was set by reading the code or doc line the finding names, in the
uncommitted tree of branch earthgram-comparison and the gemini-research worktree (commits wait for the user's OK).

Statuses: **fixed (tag)** = the code carries an `audit AUD-###` comment at the place shown; **fixed (untagged)** = fixed earlier without the tag,
checked by reading the code; **done (Plan A)**; **doc fixed** = doc line corrected (0mh, earlier, or this pass for the gemini-research copy).
Open code: **none**. Open experiment: **none** (AUD-105's retrain 0mg is the only running item). Blocked by a lock: none.

| Status | Count |
|---|---|
| fixed (tag) | 117 |
| doc fixed | 13 |
| fixed (untagged) | 7 |
| done (Plan A) | 3 |

| ID | Sev | Category | Ignore match | Status | Where | Finding |
|---|---|---|---|---|---|---|
| AUD-003 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE | fixed (untagged) | modeF_global_eval.export writes rep_sd to tables.npz | modeF_global_eval.export silently drops rep_sd (RK2c balloon representativeness sd) when writing tables.npz |
| AUD-012 | HIGH | CRASH_OR_WRONG_OUTPUT | GEMINI.md #22 / Ignore List Part 2 #22 ( | fixed (tag) | tempest_weather/flight/dryden.py:44 | dryden.envelopes / synthesize passes clamped z_s with duplicate 2.0 m coordinates to np.gradient, producing silent NaNs  |
| AUD-024 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/global/rebuild_rh.py:67 | rebuild_rh.py model subcommand crashes unconditionally with AttributeError in rebuild_bench.cmd_model |
| AUD-036 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/profiles/thermo.py:78 | thermo.freezing_levels treats NaN levels as <= 0 C, fabricating spurious crossings and corrupting lowest crossing to NaN |
| AUD-053 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/ops/health.py:74 | ops.health CLI reports 'HEALTH: OK' and exits 0 when manifest.json or the assets directory is completely missing |
| AUD-054 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/nearterm/ensemble.py:68 | nearterm.ensemble.to_profiles keeps pressure levels with 0 < agl < 10 m, defeating AU-15 log_first interpolation and cau |
| AUD-069 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather/sources/era5_local.py:46 | era5_local.profile picks wrong grid point on 0..360 longitude stores or across antimeridian |
| AUD-088 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather_v2/results.py:97 | Weather.to_openrocket outputs 100000000% turbulence intensity when wind_10m is 0.0 and wind_speed is nonzero |
| AUD-089 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather_v2/elevation.py:129 | elevation.offline bilinear interpolation blends NODATA (-9999) and NaN neighbor corners, corrupting elevation or crashin |
| AUD-090 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather_v2/sites.py:126 | sites.add_site writes unescaped TOML strings, permanently corrupting sites.toml on quotes or backslashes |
| AUD-092 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather_v2/stats.py:258 | Coupled.adjust().condition().draw() shifts and scales pinned conditioned observations away from their observed values |
| AUD-093 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather_v2/readers.py:226 | Atmosphere.anchor(on_mismatch='shift') leaves stale _Table._tail cache and stale _ctor, corrupting upper-air pressure an |
| AUD-094 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE (GEMINI.md #24 covers VRB dropping  | fixed (tag) | tempest_weather_v2/metar.py:65 | metar.parse does not strip ICAO trend groups (TEMPO/BECMG/NOSIG), parsing forecast trend winds as observed winds when ma |
| AUD-095 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather_v2/montecarlo.py:321 | montecarlo.run_importance sorts NaN metric scores to the highest rank, concentrating importance-sampling draws on NaN-me |
| AUD-104 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/ingest/gruan_to_heights.py:82 | gruan_to_heights.read_rs41 and read_rs92 never mask NetCDF _FillValue (-999.0), corrupting launch altitude and gridded p |
| AUD-105 | HIGH | CRASH_OR_WRONG_OUTPUT | GEMINI.md #8 (refuted with concrete 13-l | done (Plan A) | tropo clim <= 2021 (0mg) | tropo_clim.tropopause_rows requires a level within 2.0 km above level i (inwin.any(1)), unconditionally rejecting every  |
| AUD-115 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/global/modeF_balloons.py:105 | modeF_balloons.score masks only F finiteness, letting a single NaN in B3 poison an entire band's metrics to NaN |
| AUD-134 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/compare_headline.py:34 | compare_headline.py silently passes candidates with NaN in 75%+ of bands |
| AUD-135 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/update_bias.py:27 | update_bias.py truncates previous month at day 28 and emits inverted start>end range on the 1st of any month |
| AUD-139 | HIGH | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/ground_wind_bench.py:55 | ground_wind_bench.py load_asos() silently accepts reports 21-29 min after the hour due to broken AND condition |
| AUD-025 | HIGH | DATA_LEAKAGE_OR_LOCK_BYPASS | NONE (explicitly in-scope per Ignore Lis | fixed (tag) | scripts/global/rebuild_bench.py:28 | rebuild_bench.py check_not_holdout bypasses canonical great-circle holdout radius and held-IGRA proximity lock |
| AUD-026 | HIGH | DATA_LEAKAGE_OR_LOCK_BYPASS | NONE (explicitly in-scope per Ignore Lis | fixed (tag) | scripts/global/dp5_cloudnet_cases.py:30 | dp5_cloudnet_cases.py holdout() omits held-IGRA proximity check and uses unscaled dlon box near Esrange |
| AUD-050 | HIGH | DATA_LEAKAGE_OR_LOCK_BYPASS | NONE (distinct from blueprint #13 causal | fixed (tag) | tempest/ingest/indices.py:105 | indices.analog does not snap query times to month-start before subtracting lag_days, leaking the target month and compar |
| AUD-051 | HIGH | DATA_LEAKAGE_OR_LOCK_BYPASS | NONE (explicitly in-scope per Ignore Lis | fixed (tag) | tempest/ingest/vortex.py:17 | vortex.vx_table and vd_table lack the <= 2025 year lock enforced by am_table, ad_table, and ix_table, silently serving 2 |
| AUD-103 | HIGH | DATA_LEAKAGE_OR_LOCK_BYPASS | NONE (explicitly in-scope per Ignore Lis | fixed (tag) | tempest/ingest/gruan_to_heights.py:168 | gruan_to_heights.convert_group only checks held_igra WMO IDs and never calls holdout.check, allowing GRUAN flights at lo |
| AUD-112 | HIGH | DATA_LEAKAGE_OR_LOCK_BYPASS | NONE | done (Plan A) | Plan A (logged with 060/105) | build_obsop_mix.main has no year-lock or holdout check, allowing --max-year 2026 to leak locked rows into training datas |
| AUD-131 | HIGH | DATA_LEAKAGE_OR_LOCK_BYPASS | NONE | fixed (tag) | scripts/download_gfs_gram.py:65 | download_gfs_gram.py checks forecast init year instead of valid year, bypassing the 2026 final-test lock |
| AUD-132 | HIGH | DATA_LEAKAGE_OR_LOCK_BYPASS | NONE | fixed (tag) | scripts/download_gfs_gram.py:65 | download_hres_cases.py checks forecast start year instead of valid year, bypassing the 2026 final-test lock |
| AUD-133 | HIGH | DATA_LEAKAGE_OR_LOCK_BYPASS | NONE | fixed (tag) | scripts/pitfall_check.py:44 | pitfall_check.py check_windows never audits CALIB.npz fit_from/fit_to/fit_year for test-year or 2026 leakage |
| AUD-001 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE (Blueprint #35 covers coherence._sc | fixed (tag) | tempest/output/coupled.py:64 | coupled._corr(spearman=True) ranks constant columns before zero-std check, producing +1.0 spurious correlations |
| AUD-002 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (untagged) | modeF_global.score: 0-D flags pass through | modeF_global.score crashes with IndexError on 0-D scalar flags (fix_rh, ratio100) written by modeF_global rows |
| AUD-005 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/geo/global_store.py:90 | global_store.profiles crashes with broadcast ValueError when time selector t is an integer |
| AUD-008 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/generator/s25_models.py:306 | MoEGenerator.forward omits chi/obs/xs parameters inherited from Generator, crashing Sampler, train.py, and export_onnx |
| AUD-014 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_arknet/rocketry.py:125 | rocketry.landing_dispersion silently drops the top partial altitude layer whenever 0 < (apogee_agl_m % dz) <= dz/2 |
| AUD-015 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather_v2/timeutil.py:74 | timeutil.parse_moment crashes with AttributeError when `now` is passed as an ISO string and misinterprets naive UTC date |
| AUD-016 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather/forecast.py:113 | forecast.forecast_profile maps NaN lapse rate to stability bin 4 via np.digitize, silently fabricating 100 m wind when a |
| AUD-017 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_arknet/export.py:35 | export.summary_table silently drops ~50% of valid rows for non-dyadic float `every_m` (e.g. 30.48 m = 100 ft) due to IEE |
| AUD-019 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather_v2/radar.py:72 | radar.latest_profile hardcodes searching only 2 UTC hours (t and t-1h), silently missing valid NEXRAD NVW volumes when m |
| AUD-029 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/global/rebuild_user_score.py:43 | rebuild_user_score.py scal() outputs finite 10.0 m jet height for all-NaN profiles instead of NaN |
| AUD-030 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/global/rebuild_exp.py:97 | rebuild_exp.py coverage() counts all-NaN ensemble forecasts as 0% miss (100% coverage) |
| AUD-031 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/global/t35_open01.py:94 | t35_open01.py computes cov90 once across all 44 heights and prints it identically on every height-band row |
| AUD-038 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/output/global_atmosphere.py:273 | GlobalAtmosphere.sample passes unstepped rng to chi_step when CHAIN_STEP_SEED=True and CHAIN_CHI=True, repeating identic |
| AUD-039 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE (GEMINI.md #35-36 cover sys.path an | fixed (tag) | tempest/output/stack_atmosphere.py:27 | stack_atmosphere.mix omits C['v'] from validity mask, injecting all-NaN climatology members into out['v'] |
| AUD-045 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/calibrate/station.py:115 | station.smooth crashes with ValueError on 3-D arrays despite docstring promising smoothing along the last axis |
| AUD-048 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/profiles/to_heights.py:120 | to_heights.interp_columns emits silent NaN under log_below when lowest valid level height h0 == 0 |
| AUD-052 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/gust/model.py:31 | gust.model.utc_hour ignores timezone info on aware datetimes and returns local clock hour instead of UTC |
| AUD-057 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/ops/health.py:29 | ops.health.scan crashes with NotADirectoryError if any regular file exists under data/ops/raw/ or raw/<site>/ |
| AUD-058 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/ops/logger.py:96 | ops.logger.validate accepts completely empty payloads (zero weather variables) for any model not in MODELS |
| AUD-059 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/ops/logger.py:47 | ops.logger.slot formats aware non-UTC datetimes without converting to UTC, producing wrong UTC date/slot tags |
| AUD-060 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | done (Plan A) | 0mj (index gap handling) | index_forecast.fit crashes with LinAlgError when pos < LAGS + horizon and silently misaligns lags/horizons across NaN ga |
| AUD-061 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/ingest/openmeteo.py:55 | openmeteo._url crashes on numeric list parameters and openmeteo.get stale-cache fallback crashes on JSON list responses |
| AUD-068 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE (GEMINI.md #33 covers score.py grou | fixed (tag) | tempest_weather/api.py:74 | _post_process wraps leap-year Dec 31 (doy=366) to January (month=0) |
| AUD-077 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE (GEMINI.md #16 notes GaussianCopula | fixed (tag) | tempest_weather/coupling/gaussian_copula.py:36 | GaussianCopula.draw silently ignores stratified=True parameter |
| AUD-078 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather/registry.py:67 | registry.evaluate ignores caller's rng when evaluating flight_score |
| AUD-080 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather/sources/era5_local.py:52 | era5_local.profile fails to check surface variables (t2m, sp, rh2m) for NaN |
| AUD-082 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_arknet/api.py:522 | tempest_arknet.api.launch_window crashes with TypeError when date is tz-aware |
| AUD-083 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (untagged) | flight_sim_readers adds the pad node only when site < z[0] | flight_sim_readers._Sample duplicates z[0] when height_agl[0]==0, silently dropping pad_node values |
| AUD-091 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather_v2/obs.py:73 | obs.latest_report truncates start minute to 00 and never enforces lower time bound, accepting stale METARs older than ho |
| AUD-096 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather_v2/weather_calc.py:62 | weather_calc.cardinal crashes with ValueError on NaN wind direction |
| AUD-097 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather_v2/weather_calc.py:92 | weather_calc.upper_wind_max crashes with ValueError when profile top is below lo_m |
| AUD-098 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather_v2/names.py:71 | names.parse_quantity strips 'deg' as a non-capturing prefix, silently accepting 'deg' for temperature, length, and speed |
| AUD-099 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather_v2/sitecal.py:38 | sitecal.fit_site and apply_site map NaN hours to hour 16 via INT64_MIN % 24 |
| AUD-101 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather_v2/hrrr.py:33 | hrrr.fetch_wind crashes with raw KeyError('hourly') on Open-Meteo error JSON payloads |
| AUD-114 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/global/i17_index_analog.py:40 | i17_index_analog.crps uses fixed M weights with NaN members, producing inverted spread terms and negative CRPS (and NaN  |
| AUD-117 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/global/dp9_thermals_check.py:38 | dp9_thermals_check.parcel_zi fails to filter NaN theta_lv values, corrupting valid boundary-layer heights to NaN |
| AUD-119 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/global/vortex_index.py:31 | vortex_index.band_mean crashes on empty latitude range and lets one all-NaN 5-deg band poison the hemispheric mean to Na |
| AUD-120 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/global/add_ple_feature.py:25 | add_ple_feature.fit_edges uses np.quantile instead of np.nanquantile, poisoning all PLE bins to NaN on a single NaN inpu |
| AUD-121 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/global/rh_snap.py:28 | rh_snap.inflate uses .mean() instead of np.nanmean, so one NaN member poisons all valid members at that case/level |
| AUD-136 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/loop_heartbeat.py:42 | loop_heartbeat.py fabricates last_primary=now on backup/manual ticks when no heartbeat file exists yet |
| AUD-137 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/rangefile.py:25 | RangeFile.seek() accepts invalid whence and negative positions; readinto() infinite-loops on short block reads |
| AUD-138 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/a2e_swift_ingest.py:29 | a2e_swift_ingest.py nan_rolling_mean() returns length n-1 instead of len(x) when len(x) < n |
| AUD-140 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/freeze_diff.py:13 | freeze_diff.py uses np.array_equal without equal_nan=True, failing on identical frozen directories containing NaN |
| AUD-141 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/s25_cfg.py:23 | s25_cfg.py dumps() emits invalid TOML for strings with newlines/tabs and build() fails outside repo root |
| AUD-142 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/a2e_sodar_ingest.py:42 | a2e_sodar_ingest.py executes CLI on import and fails to blank '-999.00' missing-value sentinels |
| AUD-143 | MEDIUM | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/bias_backtest.py:46 | bias_backtest.py track() crashes on DataFrames without 24 columns and underestimates EWMA variance using post-update bia |
| AUD-006 | MEDIUM | DATA_LEAKAGE_OR_LOCK_BYPASS | NONE | fixed (tag) | tempest/generator/features.py:16 | features.DAILY_INPUTS / oracle_inputs() omits GX-I17c daily teleconnection indices and lagged vortex columns, bypassing  |
| AUD-027 | MEDIUM | DATA_LEAKAGE_OR_LOCK_BYPASS | NONE (explicitly in-scope per Ignore Lis | fixed (untagged) | gruan_pairs passes all row times to holdout.check | gruan_pairs.py passes only times[:1] to holdout.check, bypassing the 2026-07-01 cutoff on all subsequent rows |
| AUD-028 | MEDIUM | DATA_LEAKAGE_OR_LOCK_BYPASS | NONE (explicitly in-scope per Ignore Lis | fixed (tag) | scripts/global/strat_ext.py:69 | strat_ext.py test_station_mask omits cos(lat) in longitude exclusion, leaking nearby high-latitude stations into trainin |
| AUD-113 | MEDIUM | DATA_LEAKAGE_OR_LOCK_BYPASS | NONE | fixed (tag) | scripts/global/aud_e1_swap_vf50.py:31 | aud_e1_swap_vf50.main performs no year-lock check on row_time when writing training datasets |
| AUD-032 | MEDIUM | DOC_OR_CODE_CONTRADICTION | NONE (explicitly in-scope per Ignore Lis | doc fixed | main tree earlier; gemini-research worktree CM1c row ported 2026-12-11 | docs/FINAL_COMBINATION.md misdescribes CM1c as a low-level mean-and-spread correction instead of whole-profile station-c |
| AUD-033 | MEDIUM | DOC_OR_CODE_CONTRADICTION | NONE (explicitly in-scope per Ignore Lis | doc fixed | 0mh (gemini-research worktree) | Five summary docs claim RV1 V3 shrinks only u 0-1 km, contradicting stack_atmosphere.py and experiment logs where it shr |
| AUD-034 | MEDIUM | DOC_OR_CODE_CONTRADICTION | NONE (explicitly in-scope per Ignore Lis | doc fixed | main tree earlier; gemini-research worktree ONNX and bench CLI rows ported 2026-12-11 | docs/FINAL_COMBINATION.md documents broken CLI commands for export_onnx.py (empty 2024-2021 gate window) and rebuild_ben |
| AUD-144 | MEDIUM | DOC_OR_CODE_CONTRADICTION | NONE | doc fixed | main tree earlier; gemini-research worktree E5 / E6 rows ported 2026-12-11 | WEAKNESSES.md swaps E5 and E6, falsely claiming nearest-station climatology keeps 75-90% of gain at non-station sites |
| AUD-145 | MEDIUM | DOC_OR_CODE_CONTRADICTION | GEMINI.md #7 (partial: #7 waives statics | doc fixed | 0mh (gemini-research worktree) | RESEARCH_BRIEF.md and WHY_THIS_STRUCTURE.md claim Köppen class is a generator place-static input, but statics.py explici |
| AUD-146 | MEDIUM | DOC_OR_CODE_CONTRADICTION | NONE | fixed (tag) | tempest_weather/__main__.py:26 | tempest_weather/README.md documents --mode forecast, but the CLI rejects 'forecast' as an invalid choice |
| AUD-147 | MEDIUM | DOC_OR_CODE_CONTRADICTION | NONE | doc fixed | tempest_weather/README.md:64 says July-October | tempest_weather/README.md states the final test window is 2026 January-June, contradicting the live 2026 July-October (> |
| AUD-148 | MEDIUM | DOC_OR_CODE_CONTRADICTION | NONE | doc fixed | 0mh (gemini-research worktree) | README.md and TESTING_AND_RESULTS_2026-12-10.md imply ONNX export (0kj) verified GX22k, whereas 0kj only exported GX22h |
| AUD-067 | MEDIUM | OPTIN_MUTATES_DEFAULT | NONE | fixed (tag) | scripts/global/rebuild_bench.py:266 | rebuild_bench.cmd_model(--raw) permanently monkey-patches tempest.calibrate.spread.apply globally, disabling calibration |
| AUD-111 | MEDIUM | OPTIN_MUTATES_DEFAULT | GEMINI.md #37 (related: module globals e | fixed (tag) | scripts/global/dp6_gefs.py:141 | dp6_gefs.train_arm permanently mutates tempest.forecast.modeF_global.TRAIN and VAL module globals |
| AUD-004 | LOW | CRASH_OR_WRONG_OUTPUT | GEMINI.md #18 (driver interactions is an | fixed (tag) | tempest/generator/train.py:236 | train.widen_state inserts zero columns at wrong index in slope.0.weight when interactions=True, scrambling pretrained we |
| AUD-009 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (untagged) | fit_baselines: absent zone falls back to the lead-day mean / sd | modeF_global_eval.fit_baselines emits NaN in b3_mu and b3_sd when any latitude zone is absent |
| AUD-010 | LOW | CRASH_OR_WRONG_OUTPUT | GEMINI.md #20 / Ignore List Part 2 #19-2 | fixed (tag) | tempest/output/atmosphere.py:99 | output/atmosphere.py passes NaN oni_lag3 for future dates on P2 models, producing all-NaN profiles |
| AUD-011 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/generator/model.py:518 | model.set_pair_mask(2) mutates global _PAIR["mask"] to all-False, causing NaN in afcrps and ZeroDivisionError in energy_ |
| AUD-018 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_arknet/nearterm.py:88 | nearterm._at_time divides 0 / 0 and returns all-NaN profiles when the time array has length 1 or duplicate adjacent time |
| AUD-020 | LOW | CRASH_OR_WRONG_OUTPUT | NONE (distinct from GEMINI.md #30 and #3 | fixed (tag) | tempest/scoring/mc.py:82 | tempest.scoring.mc.energy crashes with ValueError when ensemble size m == 1 |
| AUD-023 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather/distributions/beta.py:27 | All 5 parametric distribution .fit() methods return NaN parameters on 1-element inputs because max(nan, eps) returns nan |
| AUD-037 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/output/global_atmosphere.py:224 | GlobalAtmosphere.chi_step omits upper clipping on norm.cdf(z), returning +inf into Student-t chi noise |
| AUD-040 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/output/blend.py:12 | blend.bilinear divides 0/0 on 1-D or single-coordinate grids, silently returning empty point and weight arrays |
| AUD-041 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/calibrate/balloon_cov.py:199 | balloon_cov.predict crashes with TypeError when di is passed without thr and IndexError on scalar di |
| AUD-042 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/calibrate/seasonal.py:27 | seasonal.apply crashes with IndexError on scalar month and silently wraps month=0 to December |
| AUD-043 | LOW | CRASH_OR_WRONG_OUTPUT | GEMINI.md #18 / Ignore List Part 2 (medi | fixed (tag) | tempest/calibrate/shift.py:25 | shift.apply crashes with IndexError on scalar month for 2-D --by-month tables and silently wraps month=0 to December |
| AUD-044 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/calibrate/member_widen.py:14 | member_widen.layer_widen divides by 0 and returns all-NaN when top < min(h) |
| AUD-046 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/calibrate/egpd.py:146 | egpd.check crashes with KeyError('ratio') when no rows fall in the 2024+ evaluation split |
| AUD-047 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/export_tool.py:39 | export_tool.pack validates architecture/feature support only on members[0], silently exporting incompatible ensemble mem |
| AUD-049 | LOW | CRASH_OR_WRONG_OUTPUT | GEMINI.md #18 / Ignore List Part 2 (trus | fixed (tag) | tempest/calibrate/trust.py:86 | trust.apply returns uncopied, unclipped input alias when all weights w == 1, diverging from documented copy+clip behavio |
| AUD-055 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/gust/model.py:64 | gust.model.fit initializes p0[k] = np.log(sd) without flooring sd, producing -inf parameters when gusts are constant |
| AUD-056 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/gust/model.py:38 | gust.model.design crashes with ValueError when doy, hour, or station is scalar alongside a 1D ws array |
| AUD-063 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/ingest/vortex.py:29 | vortex.vx50 and lookup use `table or ...` instead of `if table is None`, ignoring explicit empty dicts and crashing on m |
| AUD-070 | LOW | CRASH_OR_WRONG_OUTPUT | NONE (GEMINI.md #26 covers flat-Earth de | fixed (tag) | tempest_weather/flight/acoustics.py:49 | AcousticRayTracer.trace_ray_fan propagates rays backwards for depression_angles_deg > 90 |
| AUD-072 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (untagged) | observe_by_weights reads (var, height) keys first | TempestFlightSimEngine.observe_by_weights silently ignores (var, height) keys in sensor_sigma |
| AUD-073 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather/flight/engine.py:160 | condition_on_observations crashes on empty obs when opt-in inflate_decay_m is set |
| AUD-074 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather/flight/engine.py:83 | TempestFlightSimEngine._tail_slopes raises IndexError for pool size n <= 2 |
| AUD-075 | LOW | CRASH_OR_WRONG_OUTPUT | NONE (GEMINI.md #34 covers pit_recal NaN | fixed (tag) | tempest_weather/_core.py:253 | _core.pit_apply leaks uninitialized heap memory for out-of-range group IDs |
| AUD-076 | LOW | CRASH_OR_WRONG_OUTPUT | NONE (Blueprint #35 covers constant-colu | fixed (tag) | tempest_weather/coherence.py:77 | coherence.sequence leaves uninitialized memory when regime_of returns out-of-range IDs |
| AUD-079 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather/registry.py:39 | registry._at returns None for 1D profiles, silently producing NaN in evaluate() |
| AUD-081 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather/sources/indices.py:83 | Indices.forecast crashes with LinAlgError when any index residual has zero variance |
| AUD-085 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather/engine.py:118 | tempest_weather/engine.py tau_embed returns (N, dim-1) for odd dim |
| AUD-086 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather/_core.py:160 | _core.site_shift silently falls back to 'pbl' mode on invalid shift_mode strings |
| AUD-087 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather/ur5.py:34 | ur5.regime_rho returns NaN for rho_calm on constant initial-hour wind windows |
| AUD-100 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (untagged) | obs.nearest tests stations is None | obs.nearest ignores an explicitly passed empty stations={} dict and falls back to global STATIONS |
| AUD-102 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest_weather_v2/_net.py:54 | _net.fetch shares module-global _last_call across heterogeneous clock epochs, causing multi-thousand-second sleep when i |
| AUD-106 | LOW | CRASH_OR_WRONG_OUTPUT | GEMINI.md #33 / Ignore List Part 2 #33 ( | fixed (tag) | tempest/scoring/ridge_drivers.py:16 | Leap-year Dec 31 (doy=366) wraps modulo 2*pi to January in ridge_drivers.row_months |
| AUD-107 | LOW | CRASH_OR_WRONG_OUTPUT | GEMINI.md #34 / Ignore List Part 2 #34 ( | fixed (tag) | tempest/scoring/spatial.py:155 | spatial.di_error_fit returns empty arrays on constant DI inputs, crashing spatial.di_error with ValueError |
| AUD-108 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/scoring/spatial.py:130 | spatial.aoa_fit crashes with IndexError when folds contains only a single fold |
| AUD-109 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/scoring/clim_blend.py:133 | clim_blend._station prime-meridian rounding wrap maps lon=-0.0004 to 360.0 instead of 0.0, splitting co-located prime-me |
| AUD-110 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | tempest/scoring/spatial.py:180 | spatial.seam_check crashes with ValueError on single-bin transects (len(x) <= 1) |
| AUD-116 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/global/dp4_arm_map.py:38 | dp4_arm_map.fit_col returns NaN on constant ensemble mean and Inf spread scale on zero-spread ensembles |
| AUD-118 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/global/h3a_ceiling.py:28 | h3a_ceiling.knn crashes with ValueError when k == len(Zr) due to off-by-one argpartition kth argument |
| AUD-123 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/global/h7_epistemic.py:28 | h7_epistemic.seed_split returns all-NaN when M <= k and flag_ratio returns NaN on constant scores |
| AUD-127 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/global/dp2_paired.py:21 | dp2_paired.pct poisons all 4 bootstrap CI bounds to NaN when any resampled group set has zero baseline CRPS sum |
| AUD-128 | LOW | CRASH_OR_WRONG_OUTPUT | NONE | fixed (tag) | scripts/global/i17b_oot2021.py:27 | i17b_oot2021.block_ci poisons bootstrap CI to (NaN, NaN) if any single week block is all-NaN |
| AUD-007 | LOW | DATA_LEAKAGE_OR_LOCK_BYPASS | NONE | fixed (tag) | tempest/ingest/index_forecast.py:109 | index_forecast.draw_lag wraps negative indices to the end of the table, silently leaking future ONI values |
| AUD-062 | LOW | DATA_LEAKAGE_OR_LOCK_BYPASS | NONE | fixed (tag) | tempest/ingest/indices.py:87 | indices.gmst_at silently backfills future GMST onto timestamps earlier than the start of the GMST table |
| AUD-035 | LOW | DOC_OR_CODE_CONTRADICTION | NONE (explicitly in-scope per Ignore Lis | doc fixed | 0mh (gemini-research worktree) | docs/WHY_THIS_STRUCTURE.md attributes daily AO/AAO input to T38 instead of T43 |
| AUD-149 | LOW | DOC_OR_CODE_CONTRADICTION | NONE | doc fixed | FINISHING_PLAN row 2 names the suites run | FINISHING_PLAN.md marks 0ks regression sweep as covering tempest_weather, but 0ks only ran tests/ and tempest_arknet/tes |
| AUD-150 | LOW | DOC_OR_CODE_CONTRADICTION | NONE | doc fixed | tempest_weather_v2/README.md:28 says 1991-2025 | tempest_weather_v2/README.md claims past mode covers 1990-2025, contradicting the ERA5 store start year of 1991 (1991-20 |
| AUD-151 | LOW | DOC_OR_CODE_CONTRADICTION | NONE | doc fixed | 0mh (gemini-research worktree) | WHY_THIS_STRUCTURE.md and TRIED.md contradict each other on the range of the '14-rung' SB11 ladder (SB11b-SB11r vs SB11b |
| AUD-152 | LOW | DOC_OR_CODE_CONTRADICTION | NONE | doc fixed | 0mh (gemini-research worktree) | RESEARCH_BRIEF.md states the generator takes 'about 60' inputs, contradicting the actual 72 (bundle_v3) and 86 (rebuild/ |
| AUD-154 | LOW | DOC_OR_CODE_CONTRADICTION | NONE | doc fixed | 0mh (gemini-research worktree) | TESTING_AND_RESULTS_2026-12-10.md misquotes the observed 1-5/12-18 km T member correlation as -0.41 instead of -0.42 (an |
| AUD-122 | LOW | OPTIN_MUTATES_DEFAULT | NONE | fixed (tag) | scripts/global/add_cloud_clim_feature.py:101 | add_cloud_clim_feature._selftest mutates module global LAST=2003 without try/finally restoration |
