# 4-round deep audit (Gemini, 2026-12-06): verdict log

Scope: the main line only (branch earthgram-comparison + working tree); damage to training, adoption scoring or served predictions first.
Gemini-only files skipped: tempest/scoring/coupled.py, tempest/calibrate/thermals.py (S2-007, R2S5-004, R3S2-004, R3S2-005).
Tests for the fixes: tests/test_audit4_2026_12_06.py. Plan rows: MASTER_PLAN section 7 row 0ah.

| Finding | Verdict | Action |
|---|---|---|
| S6-001 oni_lag | Real (served input) | Fixed: Indices.oni_lag + api.py oni_lag3 |
| S6-002 subset 0-D flags | Real | Fixed |
| S1-001 low_to_target | Real (height space vs level space) | Fixed; I7g/I7h conclusions void, re-check row |
| S1-003 NaN keep | Real | Fixed |
| S1-004 oracle inputs | Real (scores used observed drivers) | Fixed + warnings; drivers-unknown re-score row |
| S2-004 lon wrap | Real | Fixed |
| S2-009 sonde map order | Real for stacked maps only | Fixed (seasonal, shear_map, shift, shear_tail); single-map runs identical |
| S2-012 diag band mask | Latent (valid is boolean) | Fixed, numbers identical |
| S3-002 gust medians | Real (under-dispersed gust tails) | Fixed: GUST_DRAWS = True |
| S3-004 sequence ignores obs | Real | Warning added |
| S3-007 norm_cdf empty | Real | Fixed |
| S3-008 ground sos | Real | Fixed |
| S3-009 std_temperature < 0 m | Real | Fixed |
| R3S1-002 export dtype | Real | Fixed (float32) |
| R3S1-001 seed noise | Confirmed: seed-100 FTs start from the seed-0 base | Plan: i5e_base_s100; calls < ~1.5 pt are ties |
| S2-003 clim_blend shift step | Real (global tool) | Plan: G5 refit with a tapered shift |
| S2-006 Mode F RH phase | Real but train/inference consistent | Plan: opt-in fix at the next Mode F retrain |
| S1-005 low_weight | Real formula | No config uses it: no damage |
| S1-006 flow noise_t | Latent | No config sets it: no damage |
| S2-008 end slope | Latent | Max end slope 4.2 in shipped assets: no change |
| R2S5-002 99 % coverage, small m | Real | Diagnostics only; note: unreliable for m < 199 |
| S3-003 elevation-0 fallback | Conservative, rare | Note only |
| S3-006 | Matches the tested kit setup | No change |
| S3-005, S2-011 | Low / diagnostic | Not touched |
| S5-005, S5-006 | Planning notes | Folded into row 0ah |
| S2-001, S2-005, S2-010, R2S5-005, R2S5-006, R3S3-003, S6-003, S6-004 | Not checked (low priority) | Open |
