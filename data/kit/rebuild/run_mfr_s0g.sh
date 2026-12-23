# GPU copy of the stage 1 rung conv64i seed 0 (2026-12-12 01:3x): mfr_conv64i_s0g = --conv 64 --init mfr_plain_s0 --lr 3e-4 on the
# fix_rh p100 rows, trained on the GPU (~20x the CPU speed). The CPU queue's mfr_conv64i_s0 keeps running and stays the gate the
# stage 2 queue reads; this copy gives the verdict early and shows CPU/GPU agreement. Rule: as mfr_judge.py header (>= 8/16 cells at
# 8-10 d CI < 0, 0 cells > 0.5 % worse CI > 0, RH 12-18 km 0-2 d <= +0.3 %). New files only.
cd /c/Users/Senai/Tempest-ARKNET
Q=data/kit/rebuild/queue_bag_2026-12-11.log; R=data/kit/rebuild; PY=".venv/Scripts/python.exe"; RW=data/train/mfg_rows_p100_fixrh.npz; M=results/MF_global
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONIOENCODING=utf-8
log() { echo "$(date +%H:%M) $*" >> $Q; }
[ -e $M/mfr_conv64i_s0g.pt ] || { log "mfrg train (GPU) $M/mfr_conv64i_s0g.pt"
  $PY -E -u -m tempest.forecast.modeF_global train --rows $RW --out $M/mfr_conv64i_s0g.pt --seed 0 --conv 64 --init $M/mfr_plain_s0.pt --lr 3e-4 > $R/mfrg_train_conv64i_s0g.log 2>&1 \
  && log "mfrg trained: $(tail -1 $R/mfrg_train_conv64i_s0g.log)" || { log "mfrg train FAILED"; exit 1; }; }
JL=mfr_judge_conv64i_s0g_vs_plain_s0.log
CUDA_VISIBLE_DEVICES=-1 $PY -E -u $R/mfr_judge.py $M/mfr_plain_s0.pt $RW $M/mfr_conv64i_s0g.pt $RW > $R/$JL 2>&1; log "mfrg judge $JL: $(tail -1 $R/$JL)"
