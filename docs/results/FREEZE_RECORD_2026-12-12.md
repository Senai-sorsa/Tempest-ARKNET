# Freeze record, 2026-12-12

The user gave the go on 2026-12-12, after a re-audit of the adopt / reject verdicts. The checklist is docs/plans/FREEZE_CHECKLIST_DRAFT.md. The parent commit is 5856b91, and this file is committed with the freeze. Bundle files live outside git, so they are pinned below by sha256 (first 16 hex digits).

## Re-audit of the verdicts (0on, 0ol, 0oo)

- Device fingerprint over all 474 exp logs and 238 DEV benches (0on). Three verdicts compared a CPU bench with a GPU bench, and the .pt generator draws its noise on its device. They were: 0ok (C8), the first C8b read, and the 0k9 L1 leg vs ra78h_tz1k.
  - Re-run device-matched, C8 and C8b are a **TIE**, so the 0ok FAIL is withdrawn and C8 stays off (0ol).
  - 0k9 still passes on its device-matched legs.
- The D5 3-arm mix was marked "on" in FINAL_COMBINATION §4, but the later blocked-split check 0og keeps rec_ens2 over the mix picks. The mix's edge is partly selection optimism across latitude bands: on the RK2 cases it has a smaller out-of-half edge than rec_ens2. So D5 is **off** at the freeze (0oo).
  - The mix bundle was exported first as models/global/modeF_v2, then moved to models/global/modeF_v2_mix3L and kept for the record. It is not served.
- All other verdicts stand as listed in docs/results/FINAL_COMBINATION.md.

## Frozen configuration

| Path | What | Default |
|---|---|---|
| Public climate path `tempest_arknet.api` GLOBAL_BUNDLE | GlobalAtmosphere `models/global/bundle_v3` (unchanged) | yes |
| StackAtmosphere (opt-in) | `models/global/bundle_v3_gx22le` (0o6 / 0on) | DEFAULT of the class |
| Forecast `api.FORECAST_BUNDLE` | `models/global/modeF_v2` = mf2r_rec_ens2 (rec_s0 + rec_s1, moment-matched), fix_rh RH convention, no mix (0nt / 0og / 0oo) | yes |
| Earlier defaults | rh_spread 1.30 (0oa), FR-4 (0of), MIX_COUPLED (0o9; affects mix bundles only) | yes |

modeF_v1 and modeF_v2_mix3L can still be loaded by path.

## Hashes

Checklist artefacts (rehash at the freeze: 22 / 22 OK):

| File | sha256[:16] |
|---|---|
| `models/rebuild/gx22le_s100.pt` | 118f6ebb6b09ce65 |
| `models/rebuild/gx22le_s200.pt` | 6d95f004cdfa957c |
| `data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz` | d37e00b18e355ac8 |
| `models/global/bundle_v3_gx22le/stack.json` | c5b51aa9893c01ac |
| `models/global/bundle_v3/aoa_v3.npz` | 4a8572101f166888 |
| `models/global/bundle_v3/balloon_cov.npz` | 693deb950a9e96ec |
| `models/global/bundle_v3/clim_2deg.npz` | 816fe92a0e660d86 |
| `models/global/bundle_v3/curve.npz` | abbd052c2327f04f |
| `models/global/bundle_v3/egpd.npz` | e682f3a40889b167 |
| `models/global/bundle_v3/gates.json` | 38141b7c80d2fd34 |
| `models/global/bundle_v3/generator_int8.onnx` | 1193a096da1f5d78 |
| `models/global/bundle_v3/koppen.npz` | c211d2074d95eb86 |
| `models/global/bundle_v3/pool_generator_global_v3_s0.calib2021.npz` | a66c11fa1e2d1cde |
| `models/global/bundle_v3/tropo_clim.npz` | 79f93243227ff2e5 |
| `models/global/modeF_v1/corrector.onnx` | d7798d325aaa2595 |
| `models/global/modeF_v1/gates.json` | 0992bce7c892da06 |
| `models/global/modeF_v1/manifest.json` | fc0e55c2559105ea |
| `models/global/modeF_v1/tables.npz` | 19fce7b4596dbc69 |
| `models/rebuild/gx22k_tfade3_s100.pt` | 5abefcd1a35a18a3 |
| `models/rebuild/gx22k_tfade3_s200.pt` | 26153a136de4d8cb |
| `models/rebuild/gx22h_ssruv.pt` | 93ae9f69521e84a1 |
| `models/global/bundle_v3_gx22k/stack.json` | 23611b2c6860bc18 |

New Mode F bundle:

| File | sha256[:16] |
|---|---|
| `models/global/modeF_v2/corrector.onnx` | 53c28d6aeb7b3ef6 |
| `models/global/modeF_v2/corrector_m1.onnx` | 5f26f35a4b562b1b |
| `models/global/modeF_v2/tables.npz` | 99e038a48a04c1d2 |
| `models/global/modeF_v2/gates.json` | fdebec83b5b040cc |
| `models/global/modeF_v2/manifest.json` | df005500a283097a |
| `models/global/modeF_v2_mix3L/manifest.json` (not served) | 8abdfb61f254023c |

## Checks run at the freeze

- `data/kit/rebuild/freeze/export_modeF_v2.log`: ONNX vs torch 2.4e-06, gates pass.
- `data/kit/rebuild/freeze/check_modeF_v2.log`: served ens2 path vs torch moment-match, max rel 5.3e-07, PASS.
- `data/kit/rebuild/freeze/check_modeF_v2_mix3L.log`: PASS, for the record.
- `data/kit/rebuild/c4_default_bitcheck_freeze.log`: the default climate path is bit-identical to the 24cd reference, 4 / 4, PASS.
- The 0oh d1b ship-integration check: PASS.
- `tests/test_global_forecast.py` + `tests/test_tool_forecast_mode.py`: 19 passed.
- Full pytest: `data/kit/rebuild/fi/pytest_freeze.log` : 703 passed, 4 skipped, 1 failed. The failure is test_freeze_rh_convention_and_forecast_default: the run loaded the old mix assertion, then the bundle was re-exported ens2-only mid-run (KeyError mix). Rerun of the forecast / stack test files on the final state: 21 passed (`data/kit/rebuild/fi/pytest_freeze_rerun.log`).

## Documented limits

- IGRA frame: C8 is a lat-aware IGRA re-weighting and a TIE, so it is not shipped. The IGRA frame mismatch stays a known limit.
- Feature builders for StackAtmosphere still live in scripts, not in tempest/. StackAtmosphere is opt-in, has no RH, and the public path stays GlobalAtmosphere.
- Reproducibility depends on the device: the .pt generators draw noise on their device. ONNX bundles run on CPU and are deterministic per seed.
- The mix weights were fit for an HRES / IFS source. A GEFS source would need its own fit, which no longer matters while D5 is off.

- Served path (found after the freeze, 0op / 0or): the frozen modeF_v2 bundle has no rep_sd / rep_bias tables, so its served spread is far too narrow at 24 h (miss 5-95 T 0.51-0.58). Fix: models/global/modeF_v2_rep, made the default 2026-12-15 (0os, user go); modeF_v2 stays loadable by path.
- EESC table ended mid-2024 (0oq): 2025+ cases crashed the V2 runtime; fixed by a bounded slope extrapolation, values inside the table unchanged.

## Environment

Python 3.14.8, torch 2.11.0+cu128, onnxruntime 1.32.0, numpy 2.5.4, Windows 11.
