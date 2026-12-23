#!/bin/bash
# Stage 2b follow-up chain 5 (2026-12-12 05:0x; chain4 stopped before it ran anything), serial, one heavy job at a time.
# Waits for the rec queue to end (whole-line match, so notes that quote the text do not trigger it), then:
#  1. rh15 s1 swap twin (run_mf2r_var3.sh, SEEDS=1); the 05:01 attempt was stopped at free RAM 0.1 GB.
#  2. rec s0 info judge vs shipped v4p300_do01 under a new log name (the 03:45 run was stopped; the stub stays).
# Pass rules: as in run_mf2r_var3.sh (gate rule 0nc, swap rule via swap_verdict.py); the info judge has no gate.
cd /c/Users/Senai/Tempest-ARKNET
Q=data/kit/rebuild/queue_bag_2026-12-11.log
until grep -qx "[0-9:]* mf2r-rec queue end" $Q; do sleep 60; done
echo "$(date +%H:%M) mf2r-chain5 start: rh15 s1 twin alone, scr s0 swap stack, then rec s0 info judge" >> $Q
SEEDS=1 bash data/kit/rebuild/run_mf2r_var3.sh rh15 "--conv 64 --lr 1.5e-4 --col-weight T:12000-18000:3,RH:12000-18000:1.5 --rh-bounded" init
# 3. scr s0 swap stack: train/gate/info logs exist and are skipped; runs fc_mf_net + stk only (seed-0 gate FAIL stops the twin).
bash data/kit/rebuild/run_mf2r_var2.sh scr "--conv 64 --col-weight T:12000-18000:3 --rh-bounded" scratch
R=data/kit/rebuild; PY=.venv/Scripts/python.exe; M=results/MF_global
ram() { $PY -E -P -c "
import ctypes
class M(ctypes.Structure): _fields_=[('l',ctypes.c_ulong),('m',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in 'tp ap tf af tv av ae'.split()]
s=M(); s.l=ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); print(int(s.ap/2**30*10))"; }
while [ "$(ram)" -lt 220 ]; do sleep 60; done
JL=mf2r_info_rec_s0_vs_shipped_r2.log
CUDA_VISIBLE_DEVICES=-1 $PY -E -u $R/mfr_judge.py $M/v4p300_do01.pt data/train/mfg_rows_p300.npz $M/mf2r_rec_s0.pt data/train/mfg_rows_p300_fixrh.npz > $R/$JL 2>&1
echo "$(date +%H:%M) mf2r judge $JL: $(tail -1 $R/$JL)" >> $Q
echo "$(date +%H:%M) mf2r-chain5 end" >> $Q
