# GPU copy of run_mf_stage2.sh (2026-12-12 01:4x; user: bag mode over, full capacity, use the GPU). Replaces the waiting CPU
# queue (stopped before any step ran). Same recipe, rules and judges as run_mf_stage2.sh (header there, set before):
#  gate   mfr_judge.py recipe net vs plain ship-form net, same rows, DEV 2022: >= 8/16 cells at 8-10 d CI < 0, 0 cells > 0.5 %
#         worse CI > 0, RH 12-18 km 0-2 d <= +0.3 %; seed 0 then seed 1, both PASS = CONFIRMED.
#  info   recipe net vs shipped v4p300_do01 on legacy p300 rows (u/v/T).
#  block C stack_modef.py GX_TOP 750, net swap rule: no cell worse CI > 0 and >= 1 headline cell (240 h u/T 0-1 km) better CI < 0.
# Changes: training on the GPU (CUDA), judges/stack on CPU; rows build + plain nets start at once (recipe-independent), the
# recipe nets wait for the stage 1 verdict; new tags mf2g_* (GPU nets are not bit-equal to CPU ones). Guards: GPU < 83 C,
# free RAM >= 4 GB, 60 s cooldown. New files only.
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
guard() { sleep 60; while [ "$(gpu)" -ge 83 ] || [ "$(ram)" -lt 40 ]; do log "mf2g guard wait: gpu $(gpu) C ram $(ram)/10 GB"; sleep 120; done; }
SHIP="--width 1024 --depth 3 --cosine --dropout 0.1"
tr_() { out=$M/$1.pt; shift; [ -e $out ] && { log "mf2g $out exists, kept"; return 0; }; guard; log "mf2g train (GPU) $out: $*"
  $PY -E -u -m tempest.forecast.modeF_global train --rows $RW --out $out $SHIP "$@" > $R/mf2g_train_$(basename $out .pt).log 2>&1 \
    && log "mf2g trained $out: $(tail -1 $R/mf2g_train_$(basename $out .pt).log)" || { log "mf2g train $out FAILED"; return 1; }; }
jd() { [ -e $R/$JL ] && return 0; guard; CUDA_VISIBLE_DEVICES=-1 $PY -E -u $R/mfr_judge.py "$@" > $R/$JL 2>&1; log "mf2g judge $JL: $(tail -1 $R/$JL)"; }
net() { [ -e $F/$2 ] && return 0; guard; CUDA_VISIBLE_DEVICES=-1 $PY -E -W ignore $R/fc_mf_net.py . $M/$1.pt $F/$2 > $F/${2%.npz}.log 2>&1 || log "mf2g fc_mf_net $1 FAILED"; }
stk() { L=$F/$1.log; [ -e $L ] && return 0; guard; env CUDA_VISIBLE_DEVICES=-1 GX_TOP=750 MF_NPZ=$F/$2 MF_NPZ_REF=$F/mf_shipped.npz $PY -E -u -W ignore $R/stack_modef.py . > $L 2>&1
  log "mf2g $1: $(grep 'net swap: full' $L | cut -c1-160) | $(tail -1 $L | cut -c1-200)"; }

log "mf2g stage 2 (GPU) start; rows + plain nets now, recipe nets after stage 1"
if [ ! -e $RW ]; then guard; log "mf2g rows p300 fix_rh -> $RW"
  CUDA_VISIBLE_DEVICES=-1 $PY -E -u -m tempest.forecast.modeF_global rows --out $RW --points 300 --first-year 2016 --last-year 2022 --fix-rh > $R/mf2g_rows.log 2>&1
  grep -q "^wrote $RW" $R/mf2g_rows.log || { log "mf2g rows build failed; stops"; exit 1; }; fi
tr_ mf2g_plain_s0 --seed 0 || exit 1
until grep -q "mfr queue done" $Q; do sleep 120; done
if grep -q "mfr HRES stage CONFIRMED" $Q; then REC="--conv 64"; INIT=0
elif grep -q "RULE PASS" $R/mfr_judge_conv64i_s0_vs_plain_s0.log 2>/dev/null; then REC="--conv 64 --lr 3e-4"; INIT=1
else log "mf2g stage 1 not confirmed: recipe nets not trained (shipped net stays); plain net kept for block C info"
  net mf2g_plain_s0 mf_mf2g_plain_s0.npz; stk fc_C_mf2g_plain_s0 mf_mf2g_plain_s0.npz; log "mf2g queue done"; exit 0; fi
log "mf2g recipe: $REC (init from the plain net: $INIT)"
for s in 0 1; do
  tr_ mf2g_plain_s$s --seed $s || exit 1
  if [ $INIT = 1 ]; then tr_ mf2g_rec_s$s --seed $s $REC --init $M/mf2g_plain_s$s.pt || exit 1; else tr_ mf2g_rec_s$s --seed $s $REC || exit 1; fi
  JL=mf2g_judge_rec_s${s}_vs_plain_s$s.log jd $M/mf2g_plain_s$s.pt $RW $M/mf2g_rec_s$s.pt $RW
  JL=mf2g_info_rec_s${s}_vs_shipped.log jd $M/v4p300_do01.pt $LEG $M/mf2g_rec_s$s.pt $RW
  net mf2g_rec_s$s mf_mf2g_rec_s$s.npz; net mf2g_plain_s$s mf_mf2g_plain_s$s.npz
  stk fc_C_mf2g_rec_s$s mf_mf2g_rec_s$s.npz; stk fc_C_mf2g_plain_s$s mf_mf2g_plain_s$s.npz
  grep -q "RULE PASS" $R/mf2g_judge_rec_s0_vs_plain_s0.log || { log "mf2g seed 0 gate FAIL: twin skipped"; break; }
done
grep -q "RULE PASS" $R/mf2g_judge_rec_s1_vs_plain_s1.log 2>/dev/null && log "mf2g ship-net stage CONFIRMED (both seeds)" || log "mf2g ship-net stage not confirmed"
log "mf2g queue done"
