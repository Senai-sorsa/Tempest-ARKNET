# Final combination test report (FINAL_VARIANT_TEST_PLAN §5)

Status: in progress (2026-12-11, started 23:11). DEV 2022-23 only; nothing fitted on DEV; seeds 0/1 (generator s100/s200).
Rules are in each script header, set before the runs. Ids in MASTER_PLAN §7.

| Block | What | Result | Id | Decision |
|---|---|---|---|---|
| A | Profile full vs base (gx22k s100 / s200) | both seeds: no worse cell; u -2.0/-2.1 %, T -1.4 %, v -0.9 % (rule wants 1 pt: known 0kr cost) | 0n2 | keep full stack |
| B | Profile leave-one-out | -CM1c +1.44/+1.39 %, -V3 +0.72/+0.75 %, -GX22k +0.86/+0.88 % | 0n2 | keep all |
| C | Mode F retrained net vs shipped | waits for stage 1/2 | — | — |
| D | Mode F stack LOO on the shipped net (GX_TOP 750) | 240 h u/v/T 0-1 km -7.5/-4.0/-6.7 %; LOO -s150 +2.8, -T10e +1.2, -GX1 +7.1 % | 0n3 | PASS, keep all |
| E | Mode F add-one: F9 Student-t, F10 coupled, F11 per-lead | F11 cut (0l9/0l8); F10 coupling needed (0lm, default-flip question); F9 waits on I12b4r | — | — |
| F | Flight full vs tables | full 35/35 in-band vs tables 7, both seeds | 0n0 | PASS |
| G | Flight LOO / add-one | keep sub-grid wind (-26) and T' (-5); Dryden-hp20 outside the metric (dz 20 m p99 1.09-1.14, in band), kept; l_blend pbl no cost, joins on 0lv | 0n0 | keep all |
| H | Card pair R5 adjust x R7 gauss | first runs lacked --reorder-w (adjust only); rerun: in band 69/66, superadiab + lags + ES/VS kept, Ri<0.25 returns (5-12 km x2.3 vs x0.9) | 0n4 | FAIL; H3 variants |
| I | End-to-end | flight part PASS (6 sites x 3 seeds) | 0n1 | — |

## Chosen so far

- Flight path: realism="flight" + subgrid_t=True; engine dryden_highpass_m=20, dryden_l_blend="pbl"; coherence_fine_retie on (0mf/0mn, sequence level).
