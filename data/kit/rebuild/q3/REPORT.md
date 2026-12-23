# Q3 report (latest status of each check)

| id | when | status | summary | what to do |
|---|---|---|---|---|
| K1 | 2026-12-11T17:52:49 | PASS | 643 passed, 4 skipped, 41 warnings in 838.11s (0:13:58) | none: suite green. |
| K2 | 2026-12-11T19:03:57 | PASS | (a) modeF_global train+predict default vs HEAD: identical; (b) dp6 preds arm A current vs HEAD on 2019 rows: max /diff/ = 0; (b) dp6 preds arm G current vs HEAD on 2019 rows: max /diff/ = 0 | none: default paths unchanged since the last commit. |
| K3 | 2026-12-11T19:04:36 | PASS | 0 bad var x arm: none | none: candidate ensembles are well formed. |
| K4 | 2026-12-11T19:04:48 | PASS | 113 changed files, 0 breach-candidate lines, 1 guard lines | none: no added line touches a locked path or year. |
| K5 | 2026-12-12T00:24:09 | PASS | 35 0m* ids, 0 incomplete:  | none: logging complete. |
| K6 | 2026-12-11T16:53:07 | FAIL | s100: X6 FAIL: 0/0 full-DEV wins replicate in all 4 halves / s200: X6 FAIL: 0/0 full-DEV wins replicate in all 4 halves | gx22tp2 has no cell better than gx22k on full DEV: AUD-105 retrain adds nothing -> keep v1 (gx22k_tfade3) unless the GX22tp2 ADOPT rule in exp_GX22tp2_s*_devvs.log says otherwise. |
| K7 | 2026-12-12T00:24:10 | FAIL | 102 lines, failed lines 4, guard waits 4, queue done: yes, queue2 done: yes, queue3 done: yes | FAIL: for each 'failed train/judge <tag>' open data/kit/rebuild/train_dp6_G<tag>.log or judge_G<tag>.log, fix the cause, rerun that tag ALONE with a new tag suffix (never overwrite). |

## Queue verdicts (data/kit/rebuild/queue_bag_2026-12-11.log)

```
15:59 queue start; waiting for MS1 done
16:22 queue3 start (Q3 kinks)
16:49 Q3 K1 FAIL: 13 failed, 630 passed, 4 skipped, 41 warnings in 1474.51s (0:24:34)
16:51 FAIL ms1 _st1a: win 15/16 bad 0 RH12-18@0-2d -0.70 | vs_b1a: win 3/16 bad 0 | vs_c1c: win 11/16 bad 0
16:51 PASS ms1 _st1b: win 14/16 bad 0 RH12-18@0-2d -0.70 | vs_b1a: win 9/16 bad 0 | vs_c1c: win 12/16 bad 0
16:51 queue2 (run_bag_queue2.sh) stopped while still waiting: helpers lacked $J; CON-24 moved into run_bag_spool.sh (idea FD)
16:53 Q3 K6 FAIL: s100: X6 FAIL: 0/0 full-DEV wins replicate in all 4 halves | s200: X6 FAIL: 0/0 full-DEV wins replicate in all 4 halves
16:54 start _st1b_s1 seed 1: --conv 64 --init results/MF_global/dp6_A_st1.pt --lr 3e-4
17:23 judged _st1b_s1: 8-10 d better (CI < 0): 14/16; > 0.5 % worse (CI > 0): 0; RH12-18 0-2 d -0.58 %  RULE PASS
17:23 FileNotFoundError: [Errno 2] No such file or directory: 'data/kit/rebuild/judge_G_st1b_s1_s1.log'
17:26 start _c2a seed 0: --fc-drop RH:12000
17:41 judged _c2a: 8-10 d better (CI < 0): 2/16; > 0.5 % worse (CI > 0): 3; RH12-18 0-2 d +5.14 %  RULE FAIL
17:41 FAIL c2 _c2a: win 0/16 bad 3 RH12-18@0-2d +5.10 | RH12-18 better in 0/4 leads
17:44 start _c2b seed 0: --fc-drop RH:15000
17:56 CONFIRMED ms1 _st1b (twin _st1b_s1: house 14/16 bad 0 RH -0.60 | vs_b1a 10/16 | vs_c1c 12/16; judged by hand at checkup)
17:59 judged _c2b: 8-10 d better (CI < 0): 1/16; > 0.5 % worse (CI > 0): 2; RH12-18 0-2 d +0.62 %  RULE FAIL
17:59 FAIL c2 _c2b: win 1/16 bad 2 RH12-18@0-2d +0.60 | RH12-18 better in 0/4 leads
17:59 C2 both arms FAIL -> next: clim-ratio row rebuild (not coded)
18:06 Q3 K1 PASS: 643 passed, 4 skipped, 41 warnings in 838.11s (0:13:58) (rerun: default thread env)
18:19 FAIL b4 _b4a: bad 0 RH cells better 0/16 RH12-18@0-2d +0.20
18:39 FAIL b4 _b4b: bad 2 RH cells better 4/16 RH12-18@0-2d -0.40
18:39 B4 both arms FAIL
18:42 start I12b3
18:59 I12b3 failed
18:59 queue done
19:01 queue2 done (replaced by run_bag_spool.sh; CON-24 runs inside the spool as idea FD)
19:01 spool start
19:01 spool add FD|_fd1|0|--fc-derived|house
19:01 spool add C2|_c2c|0|--fc-drop RH:12000 --init results/MF_global/dp6_G.pt --lr 3e-4|c2
19:01 spool add B4|_b4c|0|--epochs 25|b4
19:01 spool run FD _fd1 seed 0: --fc-derived (house)
19:04 Q3 K2 PASS: (a) modeF_global train+predict default vs HEAD: identical; (b) dp6 preds arm A current vs HEAD on 2019 rows: max |diff| = 0; (b) dp6 preds arm G current vs HEAD on 2019 rows: max |diff| = 0
19:04 start _fd1 seed 0: --fc-derived
19:04 Q3 K3 PASS: 0 bad var x arm: none
19:04 Q3 K4 PASS: 113 changed files, 0 breach-candidate lines, 1 guard lines
19:04 Q3 K5 PASS: 29 0m* ids, 0 incomplete: 
19:05 Q3 K7 FAIL: 36 lines, failed lines 2, guard waits 0, queue done: yes, queue2 done: yes, queue3 done: no
19:05 queue3 done (see data/kit/rebuild/q3/REPORT.md)
19:19 judged _fd1: 8-10 d better (CI < 0): 4/16; > 0.5 % worse (CI > 0): 3; RH12-18 0-2 d -0.07 %  RULE FAIL
19:19 FAIL house data/kit/rebuild/judge_G_fd1.log: win 3/16 bad 3 RH12-18@0-2d -0.10
19:19 spool NONE house data/kit/rebuild/judge_G_fd1.log: win 3/16 bad 3
19:19 spool add FD|_fd2|0|--fc-derived --epochs 25|house
19:19 spool run C2 _c2c seed 0: --fc-drop RH:12000 --init results/MF_global/dp6_G.pt --lr 3e-4 (c2)
19:22 start _c2c seed 0: --fc-drop RH:12000 --init results/MF_global/dp6_G.pt --lr 3e-4
19:37 judged _c2c: 8-10 d better (CI < 0): 1/16; > 0.5 % worse (CI > 0): 6; RH12-18 0-2 d +5.19 %  RULE FAIL
19:37 FAIL c2 _c2c: win 1/16 bad 5 RH12-18@0-2d +5.20 | RH12-18 better in 0/4 leads
19:37 spool NONE c2 _c2c: win 1/16 bad 5
19:37 spool add C2|_c2d|0|--fc-drop RH:12000 --epochs 25|c2
19:37 spool run B4 _b4c seed 0: --epochs 25 (b4)
20:07 FAIL b4 _b4c: bad 20 RH cells better 0/16 RH12-18@0-2d +1.60
20:07 spool NONE b4 _b4c: RH cells better 0/16 bad 20
20:07 spool add B4|_b4d|0|--init results/MF_global/dp6_G.pt --lr 1e-4|b4
20:07 spool run FD _fd2 seed 0: --fc-derived --epochs 25 (house)
20:08 SHUTDOWN: laptop powering off; _fd2 and I12b4 cut off; resume list in handover §4
20:10 start _fd2 seed 0: --fc-derived --epochs 25
20:13 still running at checkup (no power loss yet): spool _fd2 training, I12b4 running
22:41 RESUME after power-off (~22:3x): nothing ran on; _fd2 cut off without a verdict (line moved to done.txt, no judge log) -> rerun as _fd2r; I12b4 cut off -> rerun as i12b4r; BUFR extract dead, not restarted (user OK); new spool launched
22:41 queue2 done (replaced by run_bag_spool.sh; CON-24 runs inside the spool as idea FD)
22:41 spool start
22:41 spool add C2|_c2e|0|--fc-drop RH:10000|c2
22:41 spool add B4|_b4e|0|--conv 64 --init results/MF_global/dp6_G.pt --lr 3e-4|b4
22:41 spool run C2 _c2d seed 0: --fc-drop RH:12000 --epochs 25 (c2)
22:44 guard wait: gpu 73 C ram 103/10 GB
22:47 BUFR wind-only extract restarted with user OK (resumable: 6/10 tars done), log data/kit/rebuild/gx21_raw_extract3.log
22:49 guard wait: gpu 74 C ram 100/10 GB
22:53 spool stopped by the agent (user 2026-12-11: cut failed ideas, move to the final variant test). Closed: C2 (3 FAIL, no potential; _c2d/_c2e not run), FD/CON-24 (_fd1 FAIL no potential; _fd2r not run). B4 head: _b4d/_b4e not run; _b4e kept as an add-one arm for the combination test block E. Plan: docs/plans/FINAL_VARIANT_TEST_PLAN.md
22:54 MF retrain R0: rows p100 2016-22 --fix-rh -> data/train/mfg_rows_p100_fixrh.npz (log mfr_rows_fixrh.log)
22:57 R0 relaunched as mfr_rows_fixrh2.log (first launch: -m with -P, module not found)
22:58 mfr queue start; waiting for data/train/mfg_rows_p100_fixrh.npz
23:11 fc phase 1 start
23:12 mf2 stage 2 waiting for stage 1
23:13 fc start data/kit/rebuild/final_combo/fc_A_prof_s100.log
23:17 fc FG flight s0 done
23:18 fc FG flight s1 done
23:20 fc G2 flight small done
23:21 mfr guard wait: gpu 81 C ram 79/10 GB
23:22 mfr queue start; waiting for data/train/mfg_rows_p100_fixrh.npz
23:22 mfr queue relaunched as run_mf_retrain_g85.sh (guard GPU < 85 C; CPU-only training, GPU idles 80-81 C)
23:23 fc done data/kit/rebuild/final_combo/fc_A_prof_s100.log: full vs base: worse cells none; 0-1 km >= 1 pt better 2/3, CI < 0 3/3; max |d miss5-95| 0.004  RULE FAIL
23:24 fc I e2e flight: RULE PASS
23:25 fc start data/kit/rebuild/final_combo/fc_A_prof_s200.log
23:28 mfr judge mfr_selfcheck.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 0/16; > 0.5 % worse (CI > 0): 0; RH12-18 0-2 d +0.00 %  RULE FAIL
23:31 mfr train results/MF_global/mfr_plain_s0.pt: --seed 0
23:35 fc done data/kit/rebuild/final_combo/fc_A_prof_s200.log: full vs base: worse cells none; 0-1 km >= 1 pt better 2/3, CI < 0 3/3; max |d miss5-95| 0.003  RULE FAIL
23:37 fc start data/kit/rebuild/final_combo/fc_D_mf_shipped_top750.log
23:38 fc done data/kit/rebuild/final_combo/fc_D_mf_shipped_top750.log: cells worse CI > 0: none; 240 h u/T 0-1 km CI < 0: True; REV spd bias not further from 0: True; LOO keeps all: True  RULE PASS
23:40 fc start data/kit/rebuild/final_combo/fc_H_card_adjgd_s0.log
23:43 fc done data/kit/rebuild/final_combo/fc_H_card_adjgd_s0.log: 
23:44 mfr trained results/MF_global/mfr_plain_s0.pt: wrote results/MF_global/mfr_plain_s0.pt: best validation CRPS (standardised) 0.4060
23:45 fc start data/kit/rebuild/final_combo/fc_H_card_adjgd_s1.log
23:47 fc done data/kit/rebuild/final_combo/fc_H_card_adjgd_s1.log: 
23:47 fc phase 1 done
23:47 mfr train results/MF_global/mfr_conv64_s0.pt: --seed 0 --conv 64
23:49 fc start fc_H2_card_adjgd_w1_s0
23:58 fc done fc_H2_card_adjgd_w1_s0: inside band (all): 69/160
23:58 fc start fc_H2_card_adjgd_w1_s1
00:08 fc done fc_H2_card_adjgd_w1_s1: inside band (all): 66/160
00:09 fc start fc_h3a_s0
00:14 PAUSED by user: bash 1901 1242 1029 (STOP), python winpids 23632 42336 4756 12336 (NtSuspendProcess)
00:23 RESUMED by user (kept running)
00:23 fc done fc_h3a_s0: inside band (all): 51/160
00:23 fc start fc_h3b_s0
```

How to act on each queue verdict: see README_Q3.md section 3.
