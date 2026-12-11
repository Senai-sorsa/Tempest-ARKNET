# Final combination sheet (draft, 2026-12-10)

This is the configuration recommended for the freeze. It is a draft: nothing is frozen, and the shipped defaults are unchanged. Every layer listed here is **opt-in**. Each row points to its evidence row in docs/plans/MASTER_PLAN.md §7.

All scores come from DEV 2022-23, with fitting on data ≤ 2021 only. Earth-GRAM is compared by ratio only.

## 1. Sonde / global profile path

| Layer | What it is | How to switch it on today | Evidence | Status |
|---|---|---|---|---|
| Generator GX22k | GX22h + ft_anchor_fade (T = 3000), models/rebuild/gx22k_tfade3{_s100,_s200}.pt | opt-in runtime `StackAtmosphere()` (0ky; V3 + CM1c included at known stations), or bench `rebuild_bench.py model gx22k_tfade3_s100` | 0kk raw, 0kl stack 2/3, 0km A2 tie kept, 0kn lidar 3/3, 0kp GRAM-2026 ratio PASS, 0kq b5 2019-21 2/3, 0kr LOO kept on both seeds | recommend **seed 100** (0kv: s100 = s200 in the stack, 33/35 cells tie; s100 by convention); seed 0 has a low-level T-tail cost |
| RV1 V3 | u 0-1 km half of the RV1 recalibration | bench post-step (`SC.with_cm1c(..., v3=True)`) | 0k5, 0kr LOO (-V3 +0.72 % ushear_0_1) | kept |
| CM1c | low-level T/u/v mean-and-spread correction, fit ≤ 2021 | bench post-step (`SC.with_cm1c`) | 0k5, 0kr LOO (-CM1c +1.44 % crps T 0-1) | kept |
| ONNX export | `tempest/export_onnx.py --last-year 2021` (opt-in; default 2025 as before) | CLI flag | 0kj | works for GX22h; same code path for GX22k |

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
- **A6:** the wind tie with GRAM at 1-12 km. B2: seed noise of about 0.4 % on tail cells.

## 4. Decisions that change this sheet

D1 (generator swap), D1b (ship integration), D2 (v 0-1 km stack rule), D5 / D6 (Mode F mix and the REV reading), C4 (holdout split), and D12 (the freeze itself). All of them are in Questionstoasklater.md.
