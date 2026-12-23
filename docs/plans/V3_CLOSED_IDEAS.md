# V3 closed ideas: closed with a reason, reopenable with evidence (2026-12-17)

The kit had a "permanent anti-waste firewall, never revisit" list. Here it becomes a closed list instead:
- An idea on this list costs nothing to skip.
- Anyone may reopen it with new evidence (new data, a new signal or a changed model) and a pre-set pass rule.
- A reopened idea gets a variant ladder of 5-10 variants before it is closed again.

Source of each closure:
- **repo**: a MASTER_PLAN / V3_WORKPLAN row on this branch shows it failed. This is strong evidence.
- **kit**: only the kit's synthetic scripts say so. This is weak evidence; treat it as a prior, not a result.
- **rule**: closed by a lock or a project rule, not by a result.

## Closed on repo evidence

| idea | evidence | reopen if |
| --- | --- | --- |
| Gaspari-Cohn localisation of `observe_pad` | 0sa FAIL (1-5 km worse, up to +12 %) | a different localisation length per band with a new pass rule |
| Climate blend variants | 0r9 / 0r9b FAIL | a new climatology source |
| Heat-flux anomaly variant 0r8b | 0r8b FAIL (0r8 PASSed and is kept) | |
| Pure width / depth / LR / epoch sweeps without new signal | many earlier rows (see archive plans) | a new input or geometry changes the picture |
| Loss-only fixes without new signal (wind-tail, shear ES, lapse hinges, inversion loss on ERA5 targets) | earlier rows and V3_WORKPLAN notes | a target the loss can actually see (e.g. IGRA-BLH truth) |

Check the exact row before quoting: `grep -n "<id>" docs/plans/MASTER_PLAN.md`.

## Closed by rule

| idea | rule |
| --- | --- |
| Any test, calibration or export on 2024, 2025 or 2026 data (kit C4 test, `g5.sh --first-year 2024`) | locks |
| A final-test script for 2024-25 (`final_test_global.sh`) | locks; the final test is 2026 H2 only, with the user's OK |
| Persisting raw ERA5 L137 GRIBs | disk rule; stream and delete |
| Absolute Earth-GRAM numbers, or a raw CRPS printed next to a GRAM ratio on the same subset | GRAM rule |
| `station_id` or raw (lat, lon) as model inputs for off-network use | holdout and generalisation rule |
| Random k-fold CV for off-network claims | use kNNDM spatial folds |

## Kit-only closures (weak; reopen freely with a repo row)

Grouped as in the kit. Each one is a hypothesis about what fails, from synthetic tests.

- **Boundary layer**: deterministic soft regime mixture (valley smearing); unsupervised split trunk with
  straight-through Gumbel; auxiliary BCE on an unconstrained base head; linear-space BLH SVD; 2D diurnal harmonics for
  BLH; raw absmax INT8; quantizing the regime gate.
- **Tropopause**: warping T alone (moist stratosphere leaks); unmasked bell warps; clamping at 18 km; warping in
  difference space; a raw-T warp (makes superadiabatic layers; see the physics review); an 18 km seam smoother (AD-136).
- **Shear / CAT**: empirical-mean stability scaling (breaks M=1 vs M=100 fairness); uncapped upper tail; non-detached
  T_m; unseeded low-rank `torch.randn`; a hard Ri clamp; a hard N^2 step gate (use the smoothstep).
- **Upper air**: a large unconstrained bilinear tidal head; a cross-member transformer (breaks fairness and is slow);
  `F1A_WIND_W = (0.5, 0.0)` (spread collapse); AK-only scoring; an absolute-T INT8 head (use a T anomaly).
- **Off-network**: raw coordinates, station shape with zero fallback, unregularised SO(2), unbounded linear DI-Cal,
  symmetric DI, scoring RH from IAGOS in the dry stratosphere.
- **Day of launch / Mode F**: raw `inv()`, SIR particle filter (ESS collapse), PIT-based QC filter, global adaptive RTPS,
  splitting tau, raw-T cross-time conditioning, a hard-coded regional METAR taper.
- **Rocketry**: Gaussian tolerance bounds, asymptotic GPD bounds as certificates, fixed-M sequential peeking,
  ensemble-mean or white-noise flight profiles, claiming 99 % / 90 % at M=100, shipping uncompacted `d22_clim_v1` or
  `clim_2deg.npz` past the cap.
- **Stats / process**: i.i.d. bootstrap on station data, in-sample DEV calibration checks, unpruned checkpoints.
- **Runtime**: fp16 ONNX, multi-step diffusion or flow matching at runtime, GEFS 16-day / global mode (parked until the
  core and the rocketry bundle ship).

## Not closed (the kit had these on its firewall; here they stay open or live)

| item | why it stays open |
| --- | --- |
| `observe_pad` height taper | 0sab PASSED and is the default; DoL v2 builds on it |
| Climate-mode 1-5 km strong-wind tail | the kit calls it an input ceiling. That is plausible, but there is no repo row proving it. Mode F plus DoL is the planned route; a climate-mode row may still be tried if a new input appears |
| `quantize_dynamic` | the existing export path stays; static INT8 is added as an option and compared (s2.03) |
| `asinh` in ONNX | ONNX has `Asinh` from opset 9; test it instead of banning it |
| `CHAIN_STEP_SEED` | opt-in today by design; a default flip needs a DEV row, not a firewall entry |
