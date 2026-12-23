# Final combination test report (FINAL_VARIANT_TEST_PLAN §5)

Status: in progress (2026-12-11, started 23:11). DEV 2022-23 only; nothing fitted on DEV; seeds 0/1 (generator s100/s200).
Rules are in each script header, set before the runs. Ids in MASTER_PLAN §7.

| Block | What | Result | Id | Decision |
|---|---|---|---|---|
| A | Profile full vs base (gx22k s100 / s200) | both seeds: no worse cell; u -2.0/-2.1 %, T -1.4 %, v -0.9 % (rule wants 1 pt: known 0kr cost) | 0n2 | keep full stack |
| B | Profile leave-one-out | -CM1c +1.44/+1.39 %, -V3 +0.72/+0.75 %, -GX22k +0.86/+0.88 % | 0n2 | keep all |
| C | Mode F retrained net vs shipped | stage 1: conv64 s0 FAIL vs plain (12-18 km 0-2 d RH +1.5 %, T +0.6 %); conv64i FAIL on both GPU seeds, 12-18 km only (s0g RH +0.45 % at 0-2 d; s1g T +0.9..+3.4 %); cw2 FAIL both seeds on one 12-18 km 0-2 d cell each; cwT2rb FAIL by one margin per seed (s0 RH +0.32 %, s1 T +0.7 %); cwT3rb s0 PASS, s1 FAIL T12-18 0-2 d +0.6 %; swa5 FAIL (= cwT3rb s1); lr1.5e-4 s1 PASS, s0 FAIL RH12-18 0-2 d +0.36 %; rung lr2e-4 (cwT3rblr2) CONFIRMED both seeds (0nl: 11/16, 15/16, RH +0.10 % max); stage 2b ship form (0no): mf2r_rec s0 gate FAIL vs plain (2/16) but block C SWAP PASS vs shipped (4/36, 0 worse, 240 h u 0-1 km); 0np rh15 s0 gate FAIL 6/16, SWAP PASS 4/36 (raw net ~1 % behind shipped at 8-10 d, stack recovers); s1 twins (rec, rh15) + scr variant running. Info: retrained plain net vs shipped, swap rule FAIL on both seeds (0nk: s1 1 cell worse, no headline CI < 0 on either seed; the earlier 0nh PASS was the stack rule) | 0n9, 0nc-0nz, 0o0, 0o3 | **pick mf2r_rec_ens2** (0nt; 2-seed recipe ensemble, swap PASS; TR4 0o3: beats the shipped net in every latitude band on DEV 2022 ERA5 rows); ship needs the user's OK |
| D | Mode F stack LOO on the shipped net (GX_TOP 750) | 240 h u/v/T 0-1 km -7.5/-4.0/-6.7 %; LOO -s150 +2.8, -T10e +1.2, -GX1 +7.1 % | 0n3 | PASS, keep all |
| E | Mode F add-one: F9 Student-t, F10 coupled, F11 per-lead | F11 cut (0l9/0l8); F10 coupling needed (0lm, default-flip question); F9: t-mix CRPS worst RH12-18 +0.24 % -> 99 % envelope only | 0n6 | F9 out; F10 coupling to the user (default flip) |
| F | Flight full vs tables | full 35/35 in-band vs tables 7, both seeds | 0n0 | PASS |
| G | Flight LOO / add-one | keep sub-grid wind (-26) and T' (-5); Dryden-hp20 outside the metric (dz 20 m p99 1.09-1.14, in band), kept; l_blend pbl no cost, joins on 0lv | 0n0 | keep all |
| H | Card pair R5 adjust x R7 gauss | first runs lacked --reorder-w (adjust only); rerun: in band 69/66, superadiab + lags + ES/VS kept, Ri<0.25 returns (5-12 km x2.3 vs x0.9) | 0n4 | FAIL; H3a FAIL (0n5: Ri fixed, VS +1.35 %); H3b FAIL (0n7: only 12-18 km Ri fixed); H3c FAIL (0n8: Ri OUT in all bands). CLOSED: no pair, single cards opt-in |
| I | End-to-end | flight part PASS (6 sites x 3 seeds); pytest PASS (632 + golden 79/79 in default env) | 0n1, 0nm | — |

## Chosen so far

- Flight path: realism="flight" + subgrid_t=True; engine dryden_highpass_m=20, dryden_l_blend="pbl"; coherence_fine_retie on (0mf/0mn, sequence level).
