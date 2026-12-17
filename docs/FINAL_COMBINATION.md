# Final combination sheet (draft, 2026-12-10)

This is the configuration recommended for the freeze. It is a draft: nothing is frozen, and the shipped defaults are unchanged. Every layer listed here is **opt-in**. Each row points to its evidence row in docs/plans/MASTER_PLAN.md §7.

All scores come from DEV 2022-23, with fitting on data ≤ 2021 only. Earth-GRAM is compared by ratio only.

## Update 2026-12-12 (supersedes the rows below where they differ)

- **Generator: GX22le seed 100** replaces GX22k (row 0o6 PASS). It is gx22k_tfade3 retrained with ztrop_clim from the <= 2021 tropopause table (AUD-105 leak removal), so its runtime bundle is models/global/bundle_v3_gx22le/stack.json with the opt-in `"ztrop"` key (0oh). The bundle_v3_gx22k rows below stay valid as history.
- **C8** (latitude-aware IGRA store retrain, GX22c8p / GX22c8b): **TIE, not FAIL** (0ok corrected by the device re-audit 0on). The 0ok read compared CPU-benched arms against a GPU-benched base, so the paired members shared no noise; device-matched against gx22le_s{100,200}_cpu (0ol), C8b ties on every cell (better only s100 tw spd>q90 5-18 km -0.1 %) and C8p is a wash (-0.1 % CRPS gains vs +0.2 / +0.3 % T-tail costs at s200). GX22le stays the generator, no C8 bundle; the IGRA height frame is a documented limit for this freeze.
- **FR-4** state-conditional sub-grid amplitude: default with realism="flight" (0of).
- **rh_spread** factor 1.30, fit on <= 2021 (0oa).
- **Mode F:** mf2r_rec_ens2 kept. MFO2 random halves PASS; MFO3 blocked splits (0og) LEAN overall (station / month PASS, lat LEAN), with rec_ens2 improving in every block. The mf2q mix variants are not adopted (selection optimism across lat bands). MFO1 fresh seeds 2-5 (0oi): **PASS** (rec pairs 9/36 and 6/36 better vs shipped, none worse, >= the plain controls 6 and 3), so the pick replicates.

## 1. Sonde / global profile path

| Layer | What it is | How to switch it on today | Evidence | Status |
|---|---|---|---|---|
| Generator GX22k | GX22h + ft_anchor_fade (T = 3000), models/rebuild/gx22k_tfade3{_s100,_s200}.pt | opt-in runtime `StackAtmosphere()` (0ky; V3 + CM1c included at known stations), or bench `rebuild_bench.py model --pt models/rebuild/gx22k_tfade3_s100.pt --raw --model-out <name>` | 0kk raw, 0kl stack 2/3, 0km A2 tie kept, 0kn lidar 3/3, 0kp GRAM-2026 ratio PASS, 0kq b5 2019-21 2/3, 0kr LOO kept on both seeds | recommend **seed 100** (0kv: s100 = s200 in the stack, 33/35 cells tie; s100 by convention); seed 0 has a low-level T-tail cost |
| RV1 V3 | u / v ensemble mean shrunk toward the station's balloon climatology mean, k per height (fit on B5 2021) | bench post-step (`SC.with_cm1c(..., v3=True)`) | 0k5, 0kr LOO (-V3 +0.72 % ushear_0_1) | kept |
| CM1c | whole-profile station balloon-climatology member mix: the last round((1 - w) M) members replaced by station launches (1991-2020, same month, hour ±2 h; w = 0.85 on the model) | bench post-step (`SC.with_cm1c`) | 0k5, 0kr LOO (-CM1c +1.44 % crps T 0-1) | kept |
| ONNX export | `tempest/export_onnx.py --first-year 2021 --last-year 2021` (opt-in; default 2024-2025 as before) | CLI flag | 0kj | works for GX22h (0kj exported GX22h only); GX22k not exported yet, same code path |

Stack gate (0h2 rule) for GX22k + V3 + CM1c vs ra78h_tz1k: no worse cells and CI < 0 3/3, but only 2 of 3 0-1 km cells ≥ 1 pt better (v 0-1 km falls short). It is therefore a "RULE FAIL" on the strict rule, which is open decision D2. Every layer passes leave-one-out.

## 2. Mode F (forecast) path

| Layer | What it is | Evidence | Status |
|---|---|---|---|
| base | shipped arm: v1 + rep_bias, rep_sd | 0if | shipped default |
| s150 | BR10d spread scale | 0if LOO (-s150 v0-1 24 h +2.8 %) | kept |
| T10e | BR10e A, T-only refit on D28 2021 | 0if LOO (-T10e T0-1 24 h +1.2 %) | kept |
| GX1 r8-14 | router 8-14 d, top 750 m (opt-in GX_A / GX_TOP env) | 0if, 0ig | kept. The strict rule fails on one criterion (spd>q90 1-5 km prob bias); it passes under the 0-1 km-only REV reading (decision D6) |

Mode F global (modeF_global.pt) is a separate net. It does not use the generator, so the generator swap does not touch it.

## 3. Known costs and limits

- **Ship path (0kt):** the shipped runtime (GlobalAtmosphere + bundle_v3, 72 cond inputs) cannot run GX22k, V3 or CM1c. Wiring them in is FINISHING_PLAN item 4b, which waits on decision D1b. Without that work, the freeze ships bundle_v3, and the gains in §1 stay research-only. **Update 0ky (2026-12-10):** item 4b is built. The opt-in runtime `tempest.output.stack_atmosphere.StackAtmosphere()` (bundle models/global/bundle_v3_gx22k/stack.json) runs GX22k s100 + V3 + CM1c and equals the bench output (max diff 0 on 20 DEV cases). The default bundle_v3 path is unchanged.
- **Seed 0 of GX22k:** low-level T-tail cost (0ko, 0kq), so it is not recommended.
- **A5:** 12-18 km speed-tail lean. GX22k is no worse than GX22h here (0ko).
- **A4 / D2:** v 0-1 km stays short of the 1-pt bar (coupling 0.58 vs observed 0.66).
- **A6:** the wind tie with GRAM at 1-12 km. B2: seed noise of about [GRAM value withheld] % on tail cells.

## 4. Decisions that change this sheet

D1 (generator swap), D1b (ship integration), D2 (v 0-1 km stack rule), D5 / D6 (Mode F mix and the REV reading), C4 (holdout split), and D12 (the freeze itself). All of them are in Questionstoasklater.md.

## Decisions taken 2026-12-10 (MASTER_PLAN 0l1-0l3)

- D1: GX22k seed 100, opt-in now; becomes the default at the freeze.
- D2: v 0-1 km accepted at -0.9 % (bar -1.0); documented as known limit A4.
- D5: Mode F 3-arm mix, opt-in (`modeF_global.mix_draw`); GEFS check PASS 16/16 (0l1). Weights refit per source on ≤ 2021 at the freeze.
- B4: `GlobalAtmosphere.sample(rh_spread=...)`, opt-in (0l2); factor fit on ≤ 2021 at the freeze.
- D6: REV reported as is. C6: golden file regenerated at the freeze. C4 / C7: stay locked.
- D9: real-time source = GEFS (16-day runs vs HRES 10 d). Mode F is trained to 240 h; days 11-16 need an MF-src retrain to 384 h.

## 5. Default settings proposal (FINISHING_PLAN §2b step 2; draft for your decision)

Recommendation per add-on or variant: what should be **on by default** at the freeze. Nothing changes until then. Mode F rows may change after the forecast-mode retrain (§2b step 1).

| Add-on / variant | Path | Evidence | Recommend default | Why / condition |
|---|---|---|---|---|
| GX22k seed 100 generator | profile | 0kk-0kv | **on** | D1 decided; seed 0 not used (T-tail cost) |
| RV1 V3 | profile | 0k5, 0kr | **on** | kept in leave-one-out on both seeds |
| CM1c | profile | 0k5, 0kr | **on** | kept in leave-one-out (-CM1c +1.44 % T 0-1) |
| StackAtmosphere runtime (bundle_v3_gx22le; default since the freeze, 0on) | profile | 0ky, 0oh | **on** | the only path that runs the three rows above; equals the bench exactly |
| rh_spread (B4) | profile | T59p, H5d (-2 % RH CRPS), 0l2 | **on**, factor fit on ≤ 2021 | needs the factor fit at the freeze; it applies to the GlobalAtmosphere path, and the StackAtmosphere path has no RH |
| lat-aware IGRA heights (C8) | data | 0l0, 0ok | **off** (0ok FAIL was a CPU-vs-GPU artefact; device-matched TIE, 0ol / 0on) | T change < 0.5 K, right signs; documented limit for this freeze |
| ONNX `--last-year 2021` | export | 0kj | flag only | the default stays 2025; the freeze export passes the flag |
| Mode F net = 2-seed recipe ensemble `mf2r_rec_ens2` (rec_s0 + rec_s1, conv 64, p300 fix_rh) | forecast | 0nt (swap 7/36 better, 0 worse), 0nv | **on** (freeze 2026-12-12: models/global/modeF_v2 = api.FORECAST_BUNDLE) | replaces the shipped single net; shipped via the 0nw bundle path (`export(members=...)`); the plain-net ensemble control fails, so the gain is the recipe |
| Mode F base + rep_bias + rep_sd | forecast | 0if | **on** (already the default) | - | 0nv: both kept on the new net (-rep_sd 25 cells worse, -rep_bias 8) |
| s150 spread scale | forecast | 0if LOO | **on** | -s150 costs v0-1 24 h +2.8 % |
| T10e (BR10e T refit) | forecast | 0if LOO | **on** | -T10e costs T0-1 24 h +1.2 % |
| GX1 router r8-14 | forecast | 0if, 0ig | **on** | D6: REV reported as is; strict rule misses one prob-bias cell |
| 3-arm mix with clim arm (D5) | forecast | DP10m, 0l1, 0nu, 0nx, 0og | **off** (freeze re-audit 2026-12-12: 0og keeps rec_ens2 over the mix picks, their edge is partly selection optimism across lat bands; exported for the record as models/global/modeF_v2_mix3L, not served; earlier verdict: on, 0nu PASS 16/16) | HRES/IFS weights fit on 2021 (`final_combo/mf2q_mix3_rec_b_w.npz`); a GEFS source still needs its own fit; ships via the 0nx bundle path (+153 MB clim table); the gain is mostly the clim arm, 0-1 km. In the full stack (0ny) the lead-shared weights fail at 24 h u12-18; ship the v3 lead-banded weights (`final_combo/mf2q_mix3L_noQ02_w.npz`, clim arm off at 0-2 d, `lead_hi`): 0 worse; seed 1 clim arm agrees (0o0) |
| learned lead gate (DP10c) | forecast | 0hb | off | FAIL (RH 12-18 0-2 d +1.0 %) |
| clim-drop (DP10d/e) | forecast | 0hd, 0hh | off | FAIL |
| engression sampler (FC5a) | forecast | FC5a-c-300 | off | RH gain only; needs the API / ONNX sampler |
