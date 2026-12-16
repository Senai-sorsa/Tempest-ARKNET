# V3 workplan (started 2026-12-15)

Sources: `tempest_arknet_v3_master_plan.md` (Phase 0 + Pillars 1-5) and "Tempest-ARKNET V3 Atmospheric Methods"
(7 tracks, 26 paper dossiers). This file splits them into **Stage 1** (data <= 2 GB, done now, local) and **Stage 2**
(needs > 2 GB new data or a big retrain / restructure; parked).

Rules for every item (same locks as V2): new options opt-in, defaults bit-for-bit unless a DEV result supports a flip,
each new piece of logic gets a test, DEV 2022-23 only, fit <= 2021, never read 2026 / locked_2024_26 / nexrad_nvw_t3,
pass rule written here **before** the run, new tags only (no overwrite), one row id per item in MASTER_PLAN §7.

## Phase 0 (V2 cleanup) status

| Item | Status |
|---|---|
| s150 / T10e / GX1 port, FORECAST_BUNDLE flip | done (0os, 0ot) |
| S2-04, S2-05, S1-01, S1-02, S1-04, S1-07 fail-closed fixes | already in (0ob, tests/test_audit_frr_2026_12_12.py) |
| CON-02 / CON-03 AOA inside StackAtmosphere | done 0ou (aoa="flag" warns, "raise" refuses; numbers unchanged) |
| EESC expiry warning | done 0ou (RuntimeWarning when extrapolating past the ODGI table; values unchanged) |
| Repo hygiene | done 0ou (.gitignore: raw GRAM dirs, G4_v3 blend / H9 diff arrays, MF_global *.pt / *.npz, temp dirs) |
| C6 golden regen | not needed: trained default unchanged (freeze checklist rule) |
| GEFS q 100 -> 50 hPa copy | decision 0ou: not a bug. Deliberate, commented shortcut; lower-strat q is near-uniform (~3e-6). No change |
| stack_modef br10_rev import | recorded: data/kit/rebuild/stack_modef.py imports a scratch module that no longer exists (REV events only); check scripts stub it |

## Stage 1 (now, data <= 2 GB)

Order = cheapest safe first, then DEV experiments.

| Id | Item (plan ref) | Pass rule (set before) |
|---|---|---|
| V3-01 | Gravity + geodesy + frames + solar (1.2): WGS84 Somigliana + J2 / free-air height term, geopotential H, geodetic <-> ECEF <-> ENU / NED, solar zenith / azimuth, local solar time | tests against closed-form values (g at equator / pole, H(z) inverse, ECEF round trip < 1 mm, solar noon zenith = abs(lat - decl) +- 0.5 deg) -> **0ov PASS** |
| V3-02 | Derived thermo / gas / transport suite (1.3): Tv, theta, theta_e, scale height, gamma, a, Mw, cp, cv, R, mu (Sutherland), nu, k, Re/L, refractivity N, q, Td, e, r, LCL | tests vs US76 sea-level values (mu 1.789e-5, a 340.3 m/s, k 0.02533) and textbook moist values; pure function, no default change -> **0ov PASS** |
| V3-03 | Trace-gas table (1.3): well-mixed VMRs (N2, O2, Ar, CO2, CH4, N2O) + MSIS species if available | number densities sum to n = p / kT within 0.1 % -> **0ov PASS** |
| V3-04 | > 80 km splice (1.1): C1 cosine fairing 70-85 km into NRLMSIS 2.1 (pymsis, if the wheel is small), fixed or user F10.7 / Ap | continuity: value and slope jump at both fairing ends < 1 %; opt-in only -> **0ov PASS** |
| V3-05 | Auxiliary-profile fairing (1.4): 5 km cosine `fair_auxiliary_profile()` + GRAM-style CSV writer | exact data below the obs top, exact model above top + 5 km, monotone weight -> **0ov PASS** |
| V3-06 | Dalcher-Kalnay damping for Mode F leads (Track 5) vs the GX1 cosine ramp | DEV 2022-23 CRPS: no cell worse with CI > 0 and >= 1 cell better -> serve as opt-in; flip only if all 240 h cells >= GX1 -> **0ow FAIL: GX1 stays** |
| V3-07 | tau-DACI delayed online conformal sd scale (Track 5, BP-5) | DEV 2023 cov90 closer to 0.90 in >= 3 of 4 variables, CRPS not worse > 0.5 % -> **0ox PASS: opt-in daci=** |
| V3-08 | Variogram score (Track 4) in the eval toolkit | test: proper (true model scores lower than shifted-correlation model on simulated data) -> **0oy PASS** |
| V3-09 | VP-Kriging between columns (Track 3) | test: midpoint variance = 1.000 +- 0.01 on unit-variance fields (linear gives < 1) -> **0oy PASS** |
| V3-10 | Low-level wind clim blend < 2 km (Pillar 2) + RA28 turning check | DEV: u / v 0-1 km CRPS better with CI > 0, no cell worse -> **0oz LW FAIL (closed, 4 variants + ceiling); RA28 PASS neutral, opt-in turning=** |
| V3-11 | 18 km seam bias (+1.86 K) diagnostic + opt-in correction | DEV T 15-18 km bias halved, cov90 >= 0.80 -> **0p0 FAIL / not needed** (V2 DEV bias +0.14 K, cov90 0.87; the +1.86 K was the old model) |
| V3-12 | Bundle SHA-256 in info (S3-13, Pillar 5) | test: hash stable, flag present; numbers unchanged -> **0oy PASS** |
| V3-13 | iCE-vMFN rare-event sampler (Track 7) as a utility | test: analytical tail prob (Gaussian, 3 sigma) within 10 % at <= 1000 samples -> **0oy PASS** |
| V3-14 | EnGMF day-of-launch update (Track 6) vs Launch.observe | DEV: inversion-case T 0-1 km CRPS better, others not worse -> **0p1 PASS** (localised EnGMF <= 500 m, -5.5 %, CI -8.3 .. -3.2; served opt-in observe=) |

## Stage 2 (parked: > 2 GB data or a big retrain / restructure)

- V3-14 follow-up: wire observe= into api / Launch paths and a real pad-sensor error model (needs launch-site sensor data).
- V3-06 follow-up: Dalcher-Kalnay vs GX1 at 264-384 h on GEFS (DEV has only 240 h; needs the 16-day GEFS pull).
- F1 18-80 km neural core (ERA5 upper levels, tens of GB) and the > 3.2 km MSL grid unification.
- GEFS 31-member inputs (BN-3) and the 16-day Mode F retrain (D9); HRES2GEFS-LoRA; LowRankMVT / PW-DynRes heads.
- Global gusts T14 (ISD / ASOS global) and sigma_w via ERA5 sshf (D22).
- JB2008 / HWM14 (need space-weather archives); live space-weather feeds.
- C4 station holdout (locked) and the 38-flight FlightSIM benchmark (needs the flight data drop).
- libtempest_ort C++20 API, CON-01 package consolidation, INT8 ONNX export (restructure, not data, but large and risky).
- DFTO-NP terrain operator, RDT-Curl-GMC 3D turbulence, continuous z(t) holds with NEXRAD (nexrad data locked),
  trajectory-in-the-loop training, Tempest-OAT, RA78g + I8b retrain.

## Log

Results go to MASTER_PLAN §7 rows (0ov on), REBUILD_LOCAL_EXPERIMENTS and To-do-Concise.
