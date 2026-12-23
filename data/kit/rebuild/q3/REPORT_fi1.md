# Q3 report (latest status of each check)

| id | when | status | summary | what to do |
|---|---|---|---|---|
| K1 | 2026-12-12T11:04:49 | PASS | 648 passed, 4 skipped, 71 warnings in 784.99s (0:13:04) | none: suite green. |
| K2 | 2026-12-12T11:03:30 | PASS | (a) modeF_global train+predict default vs HEAD: identical; (b) dp6 preds arm A current vs HEAD on 2019 rows: max /diff/ = 0; (b) dp6 preds arm G current vs HEAD on 2019 rows: max /diff/ = 0 | none: default paths unchanged since the last commit. |
| K3 | 2026-12-12T11:03:22 | PASS | 0 bad var x arm: none | none: candidate ensembles are well formed. |
| K4 | 2026-12-12T11:02:51 | PASS | 116 changed files, 0 breach-candidate lines, 1 guard lines | none: no added line touches a locked path or year. |
| K5 | 2026-12-12T11:02:50 | PASS | 72 0[mno]* ids, 0 incomplete:  | none: logging complete. |
| K6 | 2026-12-12T11:04:03 | FAIL | s100: X6 FAIL: 0/0 full-DEV wins replicate in all 4 halves / s200: X6 FAIL: 0/0 full-DEV wins replicate in all 4 halves | gx22tp2 has no cell better than gx22k on full DEV: AUD-105 retrain adds nothing -> keep v1 (gx22k_tfade3) unless the GX22tp2 ADOPT rule in exp_GX22tp2_s*_devvs.log says otherwise. |
| K7 | - | NOT RUN |  | run it |
| K8 | 2026-12-12T11:02:44 | PASS | 80 files, 0 changed defaults, 2 new non-off defaults to review | none (read the REVIEW list in K8.log: each must be inert unless its opt-in switch is set). |
| K9 | 2026-12-12T11:02:48 | PASS | 18 artefacts, 0 differ/missing:  | none: shipped bundles are the recorded bytes. |
| K10 | 2026-12-12T11:03:21 | PASS | 156 files, 0 hits | none: no personal data or secret in the uncommitted work. |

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
00:25 CUT on user request (fewer parallel jobs): run_fc_H3.sh + card fc_h3b_s0 (rerun as fc_h3b_s0r), BUFR extract gx21_raw_refit (resumable, existing months skipped). Kept: mfr retrain queue, mf_stage2 queue (waiting), I12b4r.
00:50 fc start fc_h3b_s0r
00:56 fc done fc_h3b_s0r: inside band (all): 63/160
00:57 fc start fc_h3c_s0
00:59 mfr trained results/MF_global/mfr_conv64_s0.pt: wrote results/MF_global/mfr_conv64_s0.pt: best validation CRPS (standardised) 0.4043
01:01 fc done fc_h3c_s0: inside band (all): 59/160
01:03 mfr judge mfr_judge_conv64_s0_vs_plain_s0.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 10/16; > 0.5 % worse (CI > 0): 3; RH12-18 0-2 d +1.45 %  RULE FAIL
01:06 mfr judge mfr_info_plain_s0_vs_ref_p100.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 0/12; > 0.5 % worse (CI > 0): 11; RH12-18 0-2 d +0.00 % (RH not compared)  RULE FAIL
01:10 mfr judge mfr_info_conv64_s0_vs_shipped.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 1/12; > 0.5 % worse (CI > 0): 39; RH12-18 0-2 d +0.00 % (RH not compared)  RULE FAIL
01:10 mfr HRES stage: conv64 s0 FAIL vs plain; next variant = conv 64 + init from mfr_plain_s0 at lr 3e-4 (MS1 fine-tune form)
01:13 mfr train results/MF_global/mfr_conv64i_s0.pt: --seed 0 --conv 64 --init results/MF_global/mfr_plain_s0.pt --lr 3e-4
01:26 mf2 CPU stage-2 queue stopped before any step (user: use the GPU); replaced by run_mf_stage2_gpu.sh (tags mf2g_*)
01:26 mf2g stage 2 (GPU) start; rows + plain nets now, recipe nets after stage 1
01:27 mf2g rows p300 fix_rh -> data/train/mfg_rows_p300_fixrh.npz
01:29 mfrt train (GPU) results/MF_global/mfr_plain_s1g.pt: --seed 1
01:32 mfrg train (GPU) results/MF_global/mfr_conv64i_s0g.pt
01:32 mfrt trained results/MF_global/mfr_plain_s1g.pt: wrote results/MF_global/mfr_plain_s1g.pt: best validation CRPS (standardised) 0.4057
01:33 mfrt train (GPU) results/MF_global/mfr_conv64i_s1g.pt: --seed 1 --conv 64 --init results/MF_global/mfr_plain_s1g.pt --lr 3e-4
01:34 mfrt2 train (GPU) results/MF_global/mfr_plain_s2g.pt: --seed 2
01:34 mfrt2 seed-2 stage-1 run stopped by me on user request (keep GPU/CPU in a safe range); restartable: bash data/kit/rebuild/run_mfr_s2_gpu.sh
01:35 BUFR extract (gx21_raw_extract4) stopped by me to keep CPU/RAM in a safe range (user); resumable: same command, new log tag
01:39 mfrg trained: wrote results/MF_global/mfr_conv64i_s0g.pt: best validation CRPS (standardised) 0.4035
01:39 mfrt trained results/MF_global/mfr_conv64i_s1g.pt: wrote results/MF_global/mfr_conv64i_s1g.pt: best validation CRPS (standardised) 0.4037
01:39 mfrg judge mfr_judge_conv64i_s0g_vs_plain_s0.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 12/16; > 0.5 % worse (CI > 0): 0; RH12-18 0-2 d +0.45 %  RULE FAIL
01:40 mfrt judge mfr_judge_conv64i_s1g_vs_plain_s1g.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 10/16; > 0.5 % worse (CI > 0): 4; RH12-18 0-2 d -0.87 %  RULE FAIL
01:40 mfrt queue done
01:44 mfrc train (GPU) results/MF_global/mfr_conv64i_cw2_s0g.pt
01:46 mf2g train (GPU) results/MF_global/mf2g_plain_s0.pt: --seed 0
01:49 mfrc trained: wrote results/MF_global/mfr_conv64i_cw2_s0g.pt: best validation CRPS (standardised) 0.4034
01:49 mfrc judge mfr_judge_conv64i_cw2_s0g_vs_plain_s0.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 13/16; > 0.5 % worse (CI > 0): 1; RH12-18 0-2 d +0.77 %  RULE FAIL
01:50 mfrd rung cwT2rb queued (data/kit/rebuild/run_mfr_cwrb_gpu.sh; waits for mfrc queue done)
01:52 mf2g trained results/MF_global/mf2g_plain_s0.pt: wrote results/MF_global/mf2g_plain_s0.pt: best validation CRPS (standardised) 0.4037
01:52 mfrd train (GPU) results/MF_global/mfr_conv64i_cwT2rb_s0g.pt
01:52 note: mfrd started early (its wait matched the text of my 01:50 queue line, not a real queue-done); harmless: both queues keep the < 2 trainings / GPU < 78 C guard; mfrc s1g still pending
01:57 mfrd trained: wrote results/MF_global/mfr_conv64i_cwT2rb_s0g.pt: best validation CRPS (standardised) 0.4033
01:58 mfrc train (GPU) results/MF_global/mfr_conv64i_cw2_s1g.pt
01:58 mfrd judge mfr_judge_conv64i_cwT2rb_s0g_vs_plain_s0.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 11/16; > 0.5 % worse (CI > 0): 0; RH12-18 0-2 d +0.32 %  RULE FAIL
02:01 mfrc trained: wrote results/MF_global/mfr_conv64i_cw2_s1g.pt: best validation CRPS (standardised) 0.4037
02:02 mfrd train (GPU) results/MF_global/mfr_conv64i_cwT2rb_s1g.pt
02:02 mfrc judge mfr_judge_conv64i_cw2_s1g_vs_plain_s1.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 10/16; > 0.5 % worse (CI > 0): 1; RH12-18 0-2 d -0.93 %  RULE FAIL
02:03 mfrc queue done
02:08 mfrd trained: wrote results/MF_global/mfr_conv64i_cwT2rb_s1g.pt: best validation CRPS (standardised) 0.4036
02:08 mfrd judge mfr_judge_conv64i_cwT2rb_s1g_vs_plain_s1.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 8/16; > 0.5 % worse (CI > 0): 1; RH12-18 0-2 d -1.05 %  RULE FAIL
02:08 mfre train (GPU) results/MF_global/mfr_conv64i_cwT3rb_s0g.pt
02:09 mfrd queue done
02:13 mfr trained results/MF_global/mfr_conv64i_s0.pt: wrote results/MF_global/mfr_conv64i_s0.pt: best validation CRPS (standardised) 0.4034
02:14 mfre trained: wrote results/MF_global/mfr_conv64i_cwT3rb_s0g.pt: best validation CRPS (standardised) 0.4033
02:14 mfre judge mfr_judge_conv64i_cwT3rb_s0g_vs_plain_s0.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 11/16; > 0.5 % worse (CI > 0): 0; RH12-18 0-2 d +0.24 %  RULE PASS
02:15 mfre train (GPU) results/MF_global/mfr_conv64i_cwT3rb_s1g.pt
02:16 mfr judge mfr_judge_conv64i_s0_vs_plain_s0.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 15/16; > 0.5 % worse (CI > 0): 0; RH12-18 0-2 d +0.46 %  RULE FAIL
02:16 mfr queue done
02:18 mf2g stage 1 not confirmed: recipe nets not trained (shipped net stays); plain net kept for block C info
02:20 mfre trained: wrote results/MF_global/mfr_conv64i_cwT3rb_s1g.pt: best validation CRPS (standardised) 0.4036
02:20 mf2g fc_C_mf2g_plain_s0: == net swap: full vs ref_full: % fair CRPS [95 % CI]; better CI<0 2/36, worse CI>0 0: none | cells worse CI > 0: none; 240 h u/T 0-1 km CI < 0: True; REV spd bias not further from 0: True; LOO keeps all: True  RULE PASS
02:20 mf2g queue done
02:20 mfre judge mfr_judge_conv64i_cwT3rb_s1g_vs_plain_s1.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 8/16; > 0.5 % worse (CI > 0): 1; RH12-18 0-2 d -1.22 %  RULE FAIL
02:21 mfr-cwT3rbswa train (GPU) results/MF_global/mfr_conv64i_cwT3rbswa_s1g.pt: --col-weight T:12000-18000:3 --rh-bounded --swa 5
02:21 mfr-cwT3rblr15 train (GPU) results/MF_global/mfr_conv64i_cwT3rblr15_s1g.pt: --col-weight T:12000-18000:3 --rh-bounded --lr 1.5e-4
02:21 mfre queue done
02:28 mfr-cwT3rbswa trained: wrote results/MF_global/mfr_conv64i_cwT3rbswa_s1g.pt: best validation CRPS (standardised) 0.4036
02:28 mfr-cwT3rbswa judge mfr_judge_conv64i_cwT3rbswa_s1g_vs_plain_s1.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 8/16; > 0.5 % worse (CI > 0): 1; RH12-18 0-2 d -1.22 %  RULE FAIL
02:28 mfr-cwT3rbswa seed 1 FAIL: rung ends
02:28 mfr-cwT3rbswa queue end
02:28 mfr-cwT3rblr15 trained: wrote results/MF_global/mfr_conv64i_cwT3rblr15_s1g.pt: best validation CRPS (standardised) 0.4031
02:29 mfr-cwT3rblr15 judge mfr_judge_conv64i_cwT3rblr15_s1g_vs_plain_s1.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 13/16; > 0.5 % worse (CI > 0): 0; RH12-18 0-2 d -1.14 %  RULE PASS
02:29 mfr-cwT3rblr15 train (GPU) results/MF_global/mfr_conv64i_cwT3rblr15_s0g.pt: --col-weight T:12000-18000:3 --rh-bounded --lr 1.5e-4
02:33 mfr-cwT3rblr15 trained: wrote results/MF_global/mfr_conv64i_cwT3rblr15_s0g.pt: best validation CRPS (standardised) 0.4030
02:33 mfr-cwT3rblr15 judge mfr_judge_conv64i_cwT3rblr15_s0g_vs_plain_s0.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 16/16; > 0.5 % worse (CI > 0): 0; RH12-18 0-2 d +0.36 %  RULE FAIL
02:33 mfr-cwT3rblr15 seed 0 FAIL: rung ends
02:33 mfr-cwT3rblr15 queue end
03:11 resume (new session, other account): nothing was running; launching 0nh twin run_mf2g_plain_s1.sh + ladder rungs 8/9 cwT3rblr2, cwT3RH15rblr15
03:11 mf2g train (GPU) results/MF_global/mf2g_plain_s1.pt: --seed 1
03:11 mfr-cwT3rblr2 train (GPU) results/MF_global/mfr_conv64i_cwT3rblr2_s1g.pt: --col-weight T:12000-18000:3 --rh-bounded --lr 2e-4
03:14 fc_I pytest (full tests/, CPU) started -> final_combo/fc_I_pytest2.log (fc_I_pytest.log = bad --timeout flag)
03:17 mf2g trained results/MF_global/mf2g_plain_s1.pt: wrote results/MF_global/mf2g_plain_s1.pt: best validation CRPS (standardised) 0.4038
03:18 mf2g fc_C_mf2g_plain_s1: == net swap: full vs ref_full: % fair CRPS [95 % CI]; better CI<0 3/36, worse CI>0 1: [(120, 'u', '1-5')] | cells worse CI > 0: none; 240 h u/T 0-1 km CI < 0: True; REV spd bias not further from 0: True; LOO keeps all: True  RULE PASS
03:18 mf2g plain-s1 twin done
03:18 mfr-cwT3RH15rblr15 train (GPU) results/MF_global/mfr_conv64i_cwT3RH15rblr15_s1g.pt: --col-weight T:12000-18000:3,RH:12000-18000:1.5 --rh-bounded --lr 1.5e-4
03:18 mfr-cwT3rblr2 trained: wrote results/MF_global/mfr_conv64i_cwT3rblr2_s1g.pt: best validation CRPS (standardised) 0.4032
03:19 mfr-cwT3rblr2 judge mfr_judge_conv64i_cwT3rblr2_s1g_vs_plain_s1.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 11/16; > 0.5 % worse (CI > 0): 0; RH12-18 0-2 d -1.34 %  RULE PASS
03:19 mfr-cwT3rblr2 train (GPU) results/MF_global/mfr_conv64i_cwT3rblr2_s0g.pt: --col-weight T:12000-18000:3 --rh-bounded --lr 2e-4
03:25 mfr-cwT3RH15rblr15 trained: wrote results/MF_global/mfr_conv64i_cwT3RH15rblr15_s1g.pt: best validation CRPS (standardised) 0.4030
03:25 mfr-cwT3RH15rblr15 judge mfr_judge_conv64i_cwT3RH15rblr15_s1g_vs_plain_s1.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 13/16; > 0.5 % worse (CI > 0): 0; RH12-18 0-2 d -1.53 %  RULE PASS
03:25 mfr-cwT3RH15rblr15 train (GPU) results/MF_global/mfr_conv64i_cwT3RH15rblr15_s0g.pt: --col-weight T:12000-18000:3,RH:12000-18000:1.5 --rh-bounded --lr 1.5e-4
03:25 mfr-cwT3rblr2 trained: wrote results/MF_global/mfr_conv64i_cwT3rblr2_s0g.pt: best validation CRPS (standardised) 0.4030
03:26 mfr-cwT3rblr2 judge mfr_judge_conv64i_cwT3rblr2_s0g_vs_plain_s0.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 15/16; > 0.5 % worse (CI > 0): 0; RH12-18 0-2 d +0.10 %  RULE PASS
03:26 mfr-cwT3rblr2 queue end
03:27 cwT3rblr2 CONFIRMED (both seeds PASS, 0nl); launching stage 2b run_mf2r_rec.sh (ship-form recipe nets, tags mf2r_*)
03:27 mf2r stage 2b start: ship-form net, recipe --conv 64 --lr 2e-4 --col-weight T:12000-18000:3 --rh-bounded
03:27 mf2r train (GPU) results/MF_global/mf2r_rec_s0.pt: --seed 0 --conv 64 --lr 2e-4 --col-weight T:12000-18000:3 --rh-bounded --init results/MF_global/mf2g_plain_s0.pt
03:31 mfr-cwT3RH15rblr15 trained: wrote results/MF_global/mfr_conv64i_cwT3RH15rblr15_s0g.pt: best validation CRPS (standardised) 0.4030
03:32 mfr-cwT3RH15rblr15 judge mfr_judge_conv64i_cwT3RH15rblr15_s0g_vs_plain_s0.log: n rows 112,770 (DEV 2022); 8-10 d better (CI < 0): 16/16; > 0.5 % worse (CI > 0): 0; RH12-18 0-2 d +0.25 %  RULE PASS
03:32 mfr-cwT3RH15rblr15 queue end
03:32 BUFR wind extract restarted (approved; resumes per tar, 7/10 done) -> gx21_raw_extract5.log
03:42 mf2r trained results/MF_global/mf2r_rec_s0.pt: wrote results/MF_global/mf2r_rec_s0.pt: best validation CRPS (standardised) 0.4030
03:43 mf2r judge mf2r_judge_rec_s0_vs_plain_s0.log: n rows 338,651 (DEV 2022); 8-10 d better (CI < 0): 2/16; > 0.5 % worse (CI > 0): 0; RH12-18 0-2 d -0.79 %  RULE FAIL
03:44 mf2r-rh15 start: ship-form net, recipe --conv 64 --lr 1.5e-4 --col-weight T:12000-18000:3,RH:12000-18000:1.5 --rh-bounded (init)
03:44 mf2r-scr start: ship-form net, recipe --conv 64 --col-weight T:12000-18000:3 --rh-bounded (scratch)
03:44 mf2r train (GPU) results/MF_global/mf2r_rh15_s0.pt: --seed 0 --conv 64 --lr 1.5e-4 --col-weight T:12000-18000:3,RH:12000-18000:1.5 --rh-bounded --init results/MF_global/mf2g_plain_s0.pt
03:44 mf2r train (GPU) results/MF_global/mf2r_scr_s0.pt: --seed 0 --conv 64 --col-weight T:12000-18000:3 --rh-bounded
03:45 mf2r-scr stopped by me at load (free RAM 3.0 GB with 2 p300 trains + info judge + extract); restart after mf2r-rh15 s0 trains
03:45 mf2r judge mf2r_info_rec_s0_vs_shipped.log: 
03:45 mf2r info judge (v4p300_do01 legacy rows vs mf2r_rec_s0) stopped by me: 18.5 GB private, free RAM hit 0; info-only, rerun later alone under a new log name
03:46 mf2r fc_C_mf2r_rec_s0: data/kit/rebuild/final_combo/fc_C_mf2r_rec_s0.log: better 4/36, worse none, headline CI<0 [(240, 'u', '0-1')]  SWAP PASS | stack: cells worse CI > 0: none; 240 h u/T 0-1 km CI < 0: True; REV spd bias not further from 0: True; LOO keeps all: True  RUL
03:46 mf2r seed 0 gate FAIL: twin skipped
03:46 mf2r ship-net stage not confirmed
03:46 mf2r queue done
03:46 mf2r-scr relaunched via run_mf2r_var2.sh (RAM gates 22/8 GB), waits for the rh15 s0 info judge line
03:46 mf2r-rec s1 swap twin queued (run_mf2r_var3.sh, SEEDS=1), waits for the rh15 s0 info judge line
03:59 mf2r trained results/MF_global/mf2r_rh15_s0.pt: wrote results/MF_global/mf2r_rh15_s0.pt: best validation CRPS (standardised) 0.4029
04:00 mf2r judge mf2r_judge_rh15_s0_vs_plain_s0.log: n rows 338,651 (DEV 2022); 8-10 d better (CI < 0): 6/16; > 0.5 % worse (CI > 0): 0; RH12-18 0-2 d -0.85 %  RULE FAIL
04:01 mf2r judge mf2r_info_rh15_s0_vs_shipped.log: n rows 338,651 (DEV 2022); 8-10 d better (CI < 0): 0/12; > 0.5 % worse (CI > 0): 17; RH12-18 0-2 d +0.00 % (RH not compared)  RULE FAIL
04:02 mf2r fc_C_mf2r_rh15_s0: data/kit/rebuild/final_combo/fc_C_mf2r_rh15_s0.log: better 4/36, worse none, headline CI<0 [(240, 'u', '0-1')]  SWAP PASS | stack: cells worse CI > 0: none; 240 h u/T 0-1 km CI < 0: True; REV spd bias not further from 0: True; LOO keeps all: True  RUL
04:02 mf2r-rh15 seed 0 gate FAIL: twin skipped
04:02 mf2r-rh15 ship-net stage not confirmed
04:02 mf2r-rh15 queue end
04:02 mf2r-scr start: ship-form net, recipe --conv 64 --col-weight T:12000-18000:3 --rh-bounded (scratch)
04:02 mf2r train (GPU) results/MF_global/mf2r_scr_s0.pt: --seed 0 --conv 64 --col-weight T:12000-18000:3 --rh-bounded
04:02 mf2r-rec start: ship-form net, recipe --conv 64 --lr 2e-4 --col-weight T:12000-18000:3 --rh-bounded (init)
04:02 mf2r train (GPU) results/MF_global/mf2r_rec_s1.pt: --seed 1 --conv 64 --lr 2e-4 --col-weight T:12000-18000:3 --rh-bounded --init results/MF_global/mf2g_plain_s1.pt
04:03 mf2r-rh15 s1 swap twin queued (run_mf2r_var3.sh SEEDS=1), waits for mf2r-rec queue end; rh15 s0 SWAP PASS 4/36 (0np)
04:03 mf2r-rh15 start: ship-form net, recipe --conv 64 --lr 1.5e-4 --col-weight T:12000-18000:3,RH:12000-18000:1.5 --rh-bounded (init)
04:55 gx21 BUFR extract (extract5) stopped by me at free RAM 2.2 GB beside two p300 trainings; resumes per tar, restart after the trainings
04:59 mf2r trained results/MF_global/mf2r_scr_s0.pt: wrote results/MF_global/mf2r_scr_s0.pt: best validation CRPS (standardised) 0.4029
04:59 mf2r trained results/MF_global/mf2r_rec_s1.pt: wrote results/MF_global/mf2r_rec_s1.pt: best validation CRPS (standardised) 0.4017
04:59 mf2r train (GPU) results/MF_global/mf2r_rh15_s1.pt: --seed 1 --conv 64 --lr 1.5e-4 --col-weight T:12000-18000:3,RH:12000-18000:1.5 --rh-bounded --init results/MF_global/mf2g_plain_s1.pt
05:01 mf2r train results/MF_global/mf2r_rh15_s1.pt FAILED
05:02 mf2r-rh15 s1 training stopped by me: free RAM hit 0.1 GB with two gate judges (14.5 + 18.1 GB private) beside it; rerun alone after the scr and rec queues end (no partial .pt)
05:02 mf2r judge mf2r_judge_scr_s0_vs_plain_s0.log: n rows 338,651 (DEV 2022); 8-10 d better (CI < 0): 12/16; > 0.5 % worse (CI > 0): 15; RH12-18 0-2 d -0.38 %  RULE FAIL
05:02 mf2r judge mf2r_judge_rec_s1_vs_plain_s1.log: n rows 338,651 (DEV 2022); 8-10 d better (CI < 0): 14/16; > 0.5 % worse (CI > 0): 0; RH12-18 0-2 d -1.34 %  RULE PASS
05:03 mf2r judge mf2r_info_scr_s0_vs_shipped.log: 
05:03 mf2r-scr queue stopped by me at its info judge (it and the rec s1 info judge, ~18.5 GB each, started together); scr s0 gate FAIL (12/16, 15 worse), its swap stack not run; chain4 relaunched as chain5 (waits for the rec queue only)
05:04 mf2r judge mf2r_info_rec_s1_vs_shipped.log: n rows 338,651 (DEV 2022); 8-10 d better (CI < 0): 0/12; > 0.5 % worse (CI > 0): 1; RH12-18 0-2 d +0.00 % (RH not compared)  RULE FAIL
05:04 mf2r fc_C_mf2r_rec_s1: data/kit/rebuild/final_combo/fc_C_mf2r_rec_s1.log: better 6/36, worse none, headline CI<0 none  SWAP FAIL | stack: cells worse CI > 0: none; 240 h u/T 0-1 km CI < 0: True; REV spd bias not further from 0: True; LOO keeps all: True  RUL
05:04 mf2r-rec ship-net stage CONFIRMED (both seeds)
05:04 mf2r-rec queue end
05:05 CORRECTION to the 05:04 'mf2r-rec ship-net stage CONFIRMED (both seeds)' line: run_mf2r_var3.sh ran SEEDS=1 only and counts only the seeds it ran; rec s0 gate FAILED (0no), so the rec recipe is NOT confirmed (0nr). Swap: s0 PASS, s1 FAIL.
05:05 mf2r-chain5 start: rh15 s1 twin alone, scr s0 swap stack, then rec s0 info judge
05:05 mf2r-rh15 start: ship-form net, recipe --conv 64 --lr 1.5e-4 --col-weight T:12000-18000:3,RH:12000-18000:1.5 --rh-bounded (init)
05:05 mf2r train (GPU) results/MF_global/mf2r_rh15_s1.pt: --seed 1 --conv 64 --lr 1.5e-4 --col-weight T:12000-18000:3,RH:12000-18000:1.5 --rh-bounded --init results/MF_global/mf2g_plain_s1.pt
05:19 mf2r trained results/MF_global/mf2r_rh15_s1.pt: wrote results/MF_global/mf2r_rh15_s1.pt: best validation CRPS (standardised) 0.4016
05:20 mf2r judge mf2r_judge_rh15_s1_vs_plain_s1.log: n rows 338,651 (DEV 2022); 8-10 d better (CI < 0): 14/16; > 0.5 % worse (CI > 0): 0; RH12-18 0-2 d -1.42 %  RULE PASS
05:21 mf2r judge mf2r_info_rh15_s1_vs_shipped.log: n rows 338,651 (DEV 2022); 8-10 d better (CI < 0): 0/12; > 0.5 % worse (CI > 0): 1; RH12-18 0-2 d +0.00 % (RH not compared)  RULE FAIL
05:21 mf2r fc_C_mf2r_rh15_s1: data/kit/rebuild/final_combo/fc_C_mf2r_rh15_s1.log: better 5/36, worse none, headline CI<0 none  SWAP FAIL | stack: cells worse CI > 0: none; 240 h u/T 0-1 km CI < 0: True; REV spd bias not further from 0: True; LOO keeps all: True  RUL
05:21 mf2r-rh15 ship-net stage not confirmed
05:21 mf2r-rh15 queue end
05:21 mf2r-scr start: ship-form net, recipe --conv 64 --col-weight T:12000-18000:3 --rh-bounded (scratch)
05:21 mf2r results/MF_global/mf2r_scr_s0.pt exists, kept
05:21 mf2r fc_C_mf2r_scr_s0: data/kit/rebuild/final_combo/fc_C_mf2r_scr_s0.log: better 3/36, worse none, headline CI<0 [(240, 'u', '0-1')]  SWAP PASS | stack: cells worse CI > 0: none; 240 h u/T 0-1 km CI < 0: True; REV spd bias not further from 0: True; LOO keeps all: True  RUL
05:21 mf2r-scr seed 0 gate FAIL: twin skipped
05:21 mf2r-scr ship-net stage not confirmed
05:21 mf2r-scr queue end
05:22 mf2r judge mf2r_info_rec_s0_vs_shipped_r2.log: n rows 338,651 (DEV 2022); 8-10 d better (CI < 0): 0/12; > 0.5 % worse (CI > 0): 16; RH12-18 0-2 d +0.00 % (RH not compared)  RULE FAIL
05:22 mf2r-chain5 end
05:23 mf-ens chain6 start: seed-ensemble stacks rec, rh15, plain (control)
05:23 mf-ens fc_C_mf2r_rec_ens2: data/kit/rebuild/final_combo/fc_C_mf2r_rec_ens2.log: better 7/36, worse none, headline CI<0 [(240, 'u', '0-1')]  SWAP PASS
05:23 mf-ens fc_C_mf2r_rh15_ens2: data/kit/rebuild/final_combo/fc_C_mf2r_rh15_ens2.log: better 6/36, worse none, headline CI<0 [(240, 'u', '0-1')]  SWAP PASS
05:24 mf-ens fc_C_mf2g_plain_ens2: data/kit/rebuild/final_combo/fc_C_mf2g_plain_ens2.log: better 2/36, worse none, headline CI<0 none  SWAP FAIL
05:24 mf-ens chain6 end
05:40 gx21 BUFR extract restarted (extract6, resumes per tar) after the stage 2b / 0nt RAM-heavy jobs
05:45 mf2q-chain7 train (GPU) results/MF_global/mf2q_clim_s0.pt
05:46 0nv self-check: stack_modef default env reproduces fc_C_mf2r_rec_ens2.log bit-for-bit
05:46 0nv -rep_sd: == net swap: full vs ref_full: % fair CRPS [95 % CI]; better CI<0 0/36, worse CI>0 25: [(24, 'u', '0-1'), (24, 'u', '1-5'), (24, 'u', '5-12'), (24, 'u', '12-18'), (24, 'v', '0-1'), (24, 'v', '1-5'), (
05:46 0nv -rep_bias: == net swap: full vs ref_full: % fair CRPS [95 % CI]; better CI<0 0/36, worse CI>0 8: [(24, 'T', '0-1'), (24, 'T', '1-5'), (24, 'T', '12-18'), (120, 'u', '1-5'), (120, 'T', '0-1'), (120, 'T', '1-5'), 
05:47 mf2q trained results/MF_global/mf2q_clim_s0.pt: wrote results/MF_global/mf2q_clim_s0.pt: best validation CRPS (standardised) 0.4009
05:54 mf2q mix3: 
05:54 mf2q-chain7 end
```

How to act on each queue verdict: see README_Q3.md section 3.
