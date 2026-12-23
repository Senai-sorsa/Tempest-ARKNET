# 0nh twin (2026-12-12): block C info, seed 1 of the stage 2 plain net (mf2g_plain_s1: shipped hyper-parameters on the p300 fix_rh
# rows, GPU), through fc_mf_net + stack_modef (GX_TOP 750) vs the shipped net. Rule (block C net swap, set before in
# run_mf_stage2.sh): no cell worse CI > 0 and >= 1 headline cell (240 h u/T 0-1 km) better CI < 0. Both seeds PASS = the plain
# retrain is a CONFIRMED swap candidate (the swap itself waits for the final combination decision). Safety: train starts only with
# < 2 modeF_global trains running, GPU < 78 C, free RAM >= 4 GB. New files only.
cd /c/Users/Senai/Tempest-ARKNET
Q=data/kit/rebuild/queue_bag_2026-12-11.log
R=data/kit/rebuild
F=$R/final_combo
PY=".venv/Scripts/python.exe"
RW=data/train/mfg_rows_p300_fixrh.npz
LEG=data/train/mfg_rows_p300.npz
M=results/MF_global
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 PYTHONIOENCODING=utf-8
log() { echo "$(date +%H:%M) $*" >> $Q; }
ram() { $PY -E -P -c "
import ctypes
class M(ctypes.Structure): _fields_=[('l',ctypes.c_ulong),('m',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in 'tp ap tf af tv av ae'.split()]
s=M(); s.l=ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); print(int(s.ap/2**30*10))"; }
gpu() { nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1; }
SHIP="--width 1024 --depth 3 --cosine --dropout 0.1"
guard() { while :; do n=$(ps -ef | grep "modeF_global train" | grep -vc grep); [ "$n" -lt 2 ] && [ "$(gpu)" -lt 78 ] && [ "$(ram)" -ge 40 ] && return; sleep 60; done; }
tr_() { out=$M/$1.pt; shift; [ -e $out ] && { log "mf2g $out exists, kept"; return 0; }; guard; log "mf2g train (GPU) $out: $*"
  $PY -E -u -m tempest.forecast.modeF_global train --rows $RW --out $out $SHIP "$@" > $R/mf2g_train_$(basename $out .pt).log 2>&1 \
    && log "mf2g trained $out: $(tail -1 $R/mf2g_train_$(basename $out .pt).log)" || { log "mf2g train $out FAILED"; return 1; }; }
jd() { [ -e $R/$JL ] && return 0; guard; CUDA_VISIBLE_DEVICES=-1 $PY -E -u $R/mfr_judge.py "$@" > $R/$JL 2>&1; log "mf2g judge $JL: $(tail -1 $R/$JL)"; }
net() { [ -e $F/$2 ] && return 0; guard; CUDA_VISIBLE_DEVICES=-1 $PY -E -W ignore $R/fc_mf_net.py . $M/$1.pt $F/$2 > $F/${2%.npz}.log 2>&1 || log "mf2g fc_mf_net $1 FAILED"; }
stk() { L=$F/$1.log; [ -e $L ] && return 0; guard; env CUDA_VISIBLE_DEVICES=-1 GX_TOP=750 MF_NPZ=$F/$2 MF_NPZ_REF=$F/mf_shipped.npz $PY -E -u -W ignore $R/stack_modef.py . > $L 2>&1
  log "mf2g $1: $(grep 'net swap: full' $L | cut -c1-160) | $(tail -1 $L | cut -c1-200)"; }
tr_ mf2g_plain_s1 --seed 1 || exit 1
net mf2g_plain_s1 mf_mf2g_plain_s1.npz; stk fc_C_mf2g_plain_s1 mf_mf2g_plain_s1.npz
log "mf2g plain-s1 twin done"
