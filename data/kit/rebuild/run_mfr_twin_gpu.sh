# Stage 1 seed-1 twin on the GPU (2026-12-12 01:4x; user: use the NVIDIA GPU now). The stage 1 CPU queue twins only the plain-start
# conv64; its fallback rung conv64i (conv 64 + init from the plain net, lr 3e-4) has no twin there. House rule: >= 2 seeds.
# Nets: mfr_plain_s1g (ref_p100 recipe, seed 1, fix_rh p100 rows), then mfr_conv64i_s1g (--conv 64 --init mfr_plain_s1g --lr 3e-4).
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
guard() { sleep 30; while [ "$(gpu)" -ge 83 ] || [ "$(ram)" -lt 40 ]; do log "mfrt guard wait: gpu $(gpu) C ram $(ram)/10 GB"; sleep 120; done; }
tr_() { out=$M/$1.pt; shift; [ -e $out ] && { log "mfrt $out exists, kept"; return 0; }; guard; log "mfrt train (GPU) $out: $*"
  $PY -E -u -m tempest.forecast.modeF_global train --rows $RW --out $out "$@" > $R/mfrt_train_$(basename $out .pt).log 2>&1 \
    && log "mfrt trained $out: $(tail -1 $R/mfrt_train_$(basename $out .pt).log)" || { log "mfrt train $out FAILED"; return 1; }; }
tr_ mfr_plain_s1g --seed 1 || exit 1
tr_ mfr_conv64i_s1g --seed 1 --conv 64 --init $M/mfr_plain_s1g.pt --lr 3e-4 || exit 1
JL=mfr_judge_conv64i_s1g_vs_plain_s1g.log; guard
CUDA_VISIBLE_DEVICES=-1 $PY -E -u $R/mfr_judge.py $M/mfr_plain_s1g.pt $RW $M/mfr_conv64i_s1g.pt $RW > $R/$JL 2>&1; log "mfrt judge $JL: $(tail -1 $R/$JL)"
log "mfrt queue done"
