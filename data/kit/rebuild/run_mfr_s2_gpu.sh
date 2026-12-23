# Stage 1 seed-2 (third seed, extra robustness; GPU had room, user: use more of it) on the GPU (2026-12-12 01:4x; user: use the NVIDIA GPU now). The stage 1 CPU queue twins only the plain-start
# Third seed is info for the decision: CONFIRMED still = s0 and s1 PASS; s2 shows whether the verdict holds.
# conv64; its fallback rung conv64i (conv 64 + init from the plain net, lr 3e-4) has no twin there. House rule: >= 2 seeds.
# Nets: mfr_plain_s2g (ref_p100 recipe, seed 1, fix_rh p100 rows), then mfr_conv64i_s2g (--conv 64 --init mfr_plain_s2g --lr 3e-4).
# Rule (same as mfr_judge.py header, set before): conv64i vs plain same seed, DEV 2022: >= 8/16 cells at 8-10 d CI < 0, 0 cells
# > 0.5 % worse CI > 0, RH 12-18 km 0-2 d <= +0.3 %. CONFIRMED = s0 (CPU queue, mfr_judge_conv64i_s0_vs_plain_s0.log) and s1 both PASS.
# Training on the GPU, judge on the CPU. Guards: GPU < 83 C, free RAM >= 4 GB. New files only.
cd /c/Users/Senai/Tempest-ARKNET
Q=data/kit/rebuild/queue_bag_2026-12-11.log; R=data/kit/rebuild; PY=".venv/Scripts/python.exe"
RW=data/train/mfg_rows_p100_fixrh.npz; M=results/MF_global
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONIOENCODING=utf-8
log() { echo "$(date +%H:%M) $*" >> $Q; }
ram() { $PY -E -P -c "
import ctypes
class M(ctypes.Structure): _fields_=[('l',ctypes.c_ulong),('m',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in 'tp ap tf af tv av ae'.split()]
s=M(); s.l=ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); print(int(s.ap/2**30*10))"; }
gpu() { nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1; }
guard() { sleep 30; while [ "$(gpu)" -ge 83 ] || [ "$(ram)" -lt 40 ]; do log "mfrt2 guard wait: gpu $(gpu) C ram $(ram)/10 GB"; sleep 120; done; }
tr_() { out=$M/$1.pt; shift; [ -e $out ] && { log "mfrt2 $out exists, kept"; return 0; }; guard; log "mfrt2 train (GPU) $out: $*"
  $PY -E -u -m tempest.forecast.modeF_global train --rows $RW --out $out "$@" > $R/mfrt_train_$(basename $out .pt).log 2>&1 \
    && log "mfrt2 trained $out: $(tail -1 $R/mfrt_train_$(basename $out .pt).log)" || { log "mfrt2 train $out FAILED"; return 1; }; }
tr_ mfr_plain_s2g --seed 2 || exit 1
tr_ mfr_conv64i_s2g --seed 2 --conv 64 --init $M/mfr_plain_s2g.pt --lr 3e-4 || exit 1
JL=mfr_judge_conv64i_s2g_vs_plain_s2g.log; guard
CUDA_VISIBLE_DEVICES=-1 $PY -E -u $R/mfr_judge.py $M/mfr_plain_s2g.pt $RW $M/mfr_conv64i_s2g.pt $RW > $R/$JL 2>&1; log "mfrt2 judge $JL: $(tail -1 $R/$JL)"
log "mfrt2 queue done"
