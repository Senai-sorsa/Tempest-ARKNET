#!/bin/bash
# 0oe MFO1 (2026-12-12, user: "ENSURE there is not overfitting" in the Mode F choice). Fresh-seed replication of the block C pick
# mf2r_rec_ens2 (0nt). Seeds 2-5 were never seen by any selection step. Same recipe and code as run_mf2r_rec.sh / chain6:
# plain sN (ship form) -> rec sN (--init plain sN) -> fc_mf_net -> mf_seed_ens pairs (2,3) and (4,5) -> stack_modef GX_TOP 750 vs
# mf_shipped.npz -> swap_verdict.py. Control: plain pairs (2,3), (4,5) in the same stack. Info: rec pair vs plain pair (MF_NPZ_REF).
# Rule (set before the run):
#   PASS  both fresh rec pairs SWAP PASS vs shipped, and in each pair rec has >= as many better cells as the plain control.
#   LEAN  exactly one fresh rec pair SWAP PASS (the pick holds as a lean, not confirmed; keep it opt-in until the final test).
#   FAIL  neither passes: the 0nt pick does not replicate (winner's curse); the default stays the shipped net.
# Usage: bash run_mfo1.sh A B   (one stream per seed pair; two streams may run side by side, guard below)
cd /c/Users/Senai/Tempest-ARKNET
Q=data/kit/rebuild/queue_mfo1.log; R=data/kit/rebuild; F=$R/final_combo; PY=".venv/Scripts/python.exe"
RW=data/train/mfg_rows_p300_fixrh.npz; M=results/MF_global
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONIOENCODING=utf-8
A=$1; B=$2
log() { echo "$(date +%H:%M) [$A$B] $*" >> $Q; }
ram() { $PY -E -P -c "
import ctypes
class M(ctypes.Structure): _fields_=[('l',ctypes.c_ulong),('m',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in 'tp ap tf af tv av ae'.split()]
s=M(); s.l=ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); print(int(s.ap/2**30*10))"; }
gpu() { nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1; }
SHIP="--width 1024 --depth 3 --cosine --dropout 0.1"
REC="--conv 64 --lr 2e-4 --col-weight T:12000-18000:3 --rh-bounded"
guard() { while :; do n=$(ps -ef | grep "modeF_global train" | grep -vc grep); [ "$n" -lt 2 ] && [ "$(gpu)" -lt 78 ] && [ "$(ram)" -ge 60 ] && return; sleep 60; done; }
tr_() { out=$M/$1.pt; shift; [ -e $out ] && { log "$out exists, kept"; return 0; }; guard; log "train (GPU) $out: $*"
  nice -n 5 $PY -E -u -m tempest.forecast.modeF_global train --rows $RW --out $out $SHIP "$@" > $R/mfo1_train_$(basename $out .pt).log 2>&1 \
    && log "trained $out: $(tail -1 $R/mfo1_train_$(basename $out .pt).log)" || { log "train $out FAILED"; return 1; }; }
net() { [ -e $F/$2 ] && return 0; CUDA_VISIBLE_DEVICES=-1 nice $PY -E -W ignore $R/fc_mf_net.py . $M/$1.pt $F/$2 > $F/${2%.npz}.log 2>&1 || log "fc_mf_net $1 FAILED"; }
stk() { L=$F/$1.log; [ -e $L ] && return 0; env CUDA_VISIBLE_DEVICES=-1 GX_TOP=750 MF_NPZ=$F/$2 MF_NPZ_REF=$F/$3 nice $PY -E -u -W ignore $R/stack_modef.py . > $L 2>&1
  log "$1: $(CUDA_VISIBLE_DEVICES=-1 $PY -E -P $R/swap_verdict.py $L | tail -1 | cut -c1-300)"; }
log "start: fresh seeds $A $B"
for s in $A $B; do
  tr_ mfo1_plain_s$s --seed $s || exit 1
  tr_ mfo1_rec_s$s --seed $s $REC --init $M/mfo1_plain_s$s.pt || exit 1
  net mfo1_plain_s$s mf_mfo1_plain_s$s.npz; net mfo1_rec_s$s mf_mfo1_rec_s$s.npz
done
for t in plain rec; do
  E=$F/mf_mfo1_${t}_ens$A$B.npz
  [ -e $E ] || CUDA_VISIBLE_DEVICES=-1 $PY -E -P $R/mf_seed_ens.py $E $F/mf_mfo1_${t}_s$A.npz $F/mf_mfo1_${t}_s$B.npz >> $Q 2>&1
  stk fc_C_mfo1_${t}_ens$A$B mf_mfo1_${t}_ens$A$B.npz mf_shipped.npz
done
stk fc_C_mfo1_rec_vs_plain_ens$A$B mf_mfo1_rec_ens$A$B.npz mf_mfo1_plain_ens$A$B.npz
log "end"
