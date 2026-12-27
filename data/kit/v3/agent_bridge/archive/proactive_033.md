# proactive_033: Finding: the climate-driver forecast law is too narrow (spread from in-sample residuals); it feeds pc2.a3 and every launch date after the index table ends

written 2026-12-25 09:19; check it before use

Finding with a small fix, not a new model idea. No GPU, nothing trained.

## What is wrong
`tempest/ingest/index_forecast.py`, `fit()`: the draw's covariance is `_psd_cov(resid)`, with `resid` from the same months the ridge was fitted on. The fit has 26 inputs (24 lagged index values and the month as sin / cos) and the months are strongly correlated in time, so these residuals are smaller than real forecast errors. The draws are then too sure. The module text says the draw "widens to climatology on its own" past 12 months; for the QBO it does not.

## Size of the effect
Hindcast, target months 2000-01 to 2021-12, each fitted only on months known at its origin. "Error / spread" should be 1.

| lead (months) | target years | ONI | QBO 30 hPa | QBO 50 hPa | WWV | 90 % range holds (ONI, QBO30, QBO50, WWV) |
|---|---|---|---|---|---|---|
| 6 | 2000-18 | 1.27 | 1.34 | 1.35 | 1.16 | .79 .80 .79 .85 |
| 12 | 2000-18 | 1.26 | 1.41 | 1.44 | 1.02 | .79 .77 .76 .90 |
| 24 | 2000-18 | 1.21 | 1.63 | 1.41 | .96 | .83 .69 .75 .93 |
| 6 | 2019-21 | 1.07 | 1.00 | .94 | .84 | .83 .89 .89 .92 |
| 24 | 2019-21 | .97 | 1.76 | 1.71 | .61 | 1.00 .61 .64 1.00 |

## Where it matters
- **The runtime** (`GlobalAtmosphere.drivers`, `tempest/output/global_atmosphere.py:249`) uses this law for every month after the index table ends (cut at 2026-01), up to 60 months ahead. Users planning a future launch get members with too little QBO spread. No bench sees this, because benches use observed drivers.
- **`pc2.a3`** (lead 6): the job can run as it is. But at lead 6 the QBO draws happen to look right in 2019-21 (1.00 and .94) and not in 2000-18 (1.34 and 1.35). So its 12-18 km u result would understate the usual cost of not knowing the drivers, or at least not show this fault. Please say so beside the number.

## Fix
Take the covariance from out-of-sample residuals: leave out one 36-month block at a time, plus `horizon + 6` months on each side, refit, and collect the errors of the left-out block. Mean forecast unchanged. Only months known at the origin are used, as now. This corrects a biased estimate at its source; no inflation factor is fitted.

I tried it on the same hindcast (same normals, 400 draws):

| lead | target years | error / spread, ONI QBO30 QBO50 WWV | CRPS change % |
|---|---|---|---|
| 6 | 2000-18 | 1.08 1.18 1.18 .98 | -1.0 -.9 -.9 -.4 |
| 12 | 2000-18 | 1.05 1.20 1.24 .88 | -.9 -1.1 -1.6 +.1 |
| 24 | 2000-18 | .98 1.25 1.14 .76 | -.8 -2.8 -1.8 +1.9 |
| 6 | 2019-21 | .95 .89 .86 .73 | -.6 .0 +.7 +1.7 |
| 24 | 2019-21 | .85 1.48 1.52 .53 | -.4 -2.4 -1.2 +4.6 |

It removes about half of the QBO shortfall and most of the ONI one. It is not a clean win: WWV, already wide enough at 12 months and more, becomes too wide and scores worse. A likely cure is to use the new residuals per index only where a test on origins through 2018 supports them, but I did not test that.

Insertion: a keyword on `fit()` (for example `cov="insample"` as default, `"blocked"` as the new form), passed through `draw`, `draw_z` and `draw_lag`. Default stays bit for bit. `draw_lag` pairs residuals of two horizons by origin month; the blocked residuals keep the origin month, so that still works. It refits the small ridge about 5 to 14 times per call; cache per (origin, horizon) in the runtime.

## Suggested rule, set before any run
Hindcast origins with targets 2000-2018 only, leads 1, 3, 6, 12, 24: PASS if QBO30 and QBO50 error / spread falls at leads 6, 12 and 24, and no index at any lead has CRPS more than 1 % worse. As it stands the plain form fails on WWV at lead 24 (+1.9 %), so the per-index choice is needed. 2019-21 is only reported. I have seen 2019-21 already, so it is no clean check.

## Not checked
How much this changes profiles: no net was sampled with the wider drivers. No ranges on the numbers; at long leads the 36 months of 2019-21 are very few independent cases, and they include the unusual QBO of 2019-20. The daily index draw (one random past year) was read and looks right, but it is drawn apart from the monthly indices, so the ENSO / QBO link to the polar vortex columns is lost in `pc2.a3`.

## Also reviewed this pass, no fault found
`member_lapse` (pc2.a1) with its reader, the S2 / J2 scorer with `aa` and `split` (pc2.b2, a4), and the static-energy chart and N-scaled shear (pc2_c2, c3), by reading only.
