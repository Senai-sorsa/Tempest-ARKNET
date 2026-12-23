# MF retrain stage 2 = ship net (FINAL_VARIANT_TEST_PLAN §4; MS1 recipe approved by the user 2026-12-11). Chains after run_mf_retrain.sh.
# Starts only if stage 1 says "mfr HRES stage CONFIRMED" (recipe: --conv 64) or its fallback judge mfr_judge_conv64i_s0 PASSED
# (recipe: --conv 64 --init <plain ship net> --lr 3e-4); else it logs and stops.
# Net = the shipped hyper-parameters (w1024 d3, cosine, dropout 0.1) on NEW p300 fix_rh rows 2016-22 (train 2016-20, val 2021).
# Rules (set before):
#  gate   mfr_judge.py recipe net vs plain ship-form net, same rows, DEV 2022: house rule (>= 8/16 cells at 8-10 d CI < 0,
#         0 cells > 0.5 % worse CI > 0, RH 12-18 km 0-2 d <= +0.3 %); seed 0 then seed 1, both must PASS = CONFIRMED.
#  info   recipe net vs the shipped v4p300_do01 on the legacy p300 rows, u/v/T only (RH truth differs).
#  block C/D (combination test): stack_modef.py with GX_TOP 750 (D6), recipe net vs shipped net, both with the full stack;
#         0if strict rule on the new net, LOO >= 0.2 pt keeps a layer; net swap: no cell worse with CI > 0 and >= 1 headline
#         cell (240 h u/T 0-1 km) better with CI < 0 = the new net replaces the shipped one (both seeds).
# Guards as stage 1 (GPU < 85 C for these CPU jobs, loosened per the user's OK; RAM >= 4 GB; 3 min cooldown). New files only.
cd /c/Users/Senai/Tempest-ARKNET
Q=data/kit/rebuild/queue_bag_2026-12-11.log
R=data/kit/rebuild
F=$R/final_combo
PY=".venv/Scripts/python.exe"
RW=data/train/mfg_rows_p300_fixrh.npz
LEG=data/train/mfg_rows_p300.npz
M=results/MF_global
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 CUDA_VISIBLE_DEVICES=-1 PYTHONIOENCODING=utf-8
log() { echo "$(date +%H:%M) $*" >> $Q; }
ram() { $PY -E -P -c "
import ctypes
class M(ctypes.Structure): _fields_=[('l',ctypes.c_ulong),('m',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in 'tp ap tf af tv av ae'.split()]
s=M(); s.l=ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); print(int(s.ap/2**30*10))"; }
gpu() { nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1; }
guard() { sleep 180; while [ "$(gpu)" -ge 85 ] || [ "$(ram)" -lt 40 ]; do log "mf2 guard wait: gpu $(gpu) C ram $(ram)/10 GB"; sleep 300; done; }
SHIP="--width 1024 --depth 3 --cosine --dropout 0.1"
tr_() { out=$M/$1.pt; shift; [ -e $out ] && { log "mf2 $out exists, kept"; return 0; }; guard; log "mf2 train $out: $*"
  $PY -E -u -m tempest.forecast.modeF_global train --rows $RW --out $out $SHIP "$@" > $R/mf2_train_$(basename $out .pt).log 2>&1 \
    && log "mf2 trained $out: $(tail -1 $R/mf2_train_$(basename $out .pt).log)" || { log "mf2 train $out FAILED"; return 1; }; }
jd() { [ -e $R/$JL ] && return 0; guard; $PY -E -u $R/mfr_judge.py "$@" > $R/$JL 2>&1; log "mf2 judge $JL: $(tail -1 $R/$JL)"; }
net() { [ -e $F/$2 ] && return 0; guard; $PY -E -W ignore $R/fc_mf_net.py . $M/$1.pt $F/$2 > $F/${2%.npz}.log 2>&1 || log "mf2 fc_mf_net $1 FAILED"; }
stk() { L=$F/$1.log; [ -e $L ] && return 0; guard; env GX_TOP=750 MF_NPZ=$F/$2 MF_NPZ_REF=$F/mf_shipped.npz $PY -E -u -W ignore $R/stack_modef.py . > $L 2>&1
  log "mf2 $1: $(grep 'net swap: full' $L | cut -c1-160) | $(tail -1 $L | cut -c1-200)"; }

log "mf2 stage 2 waiting for stage 1"
until grep -q "mfr queue done" $Q; do sleep 300; done
if grep -q "mfr HRES stage CONFIRMED" $Q; then REC="--conv 64"; INIT=0
elif grep -q "RULE PASS" $R/mfr_judge_conv64i_s0_vs_plain_s0.log 2>/dev/null; then REC="--conv 64 --lr 3e-4"; INIT=1
else log "mf2 stage 1 not confirmed: stage 2 not started (shipped net stays)"; exit 0; fi
log "mf2 stage 2 start, recipe: $REC (init from the plain net: $INIT)"
if [ ! -e $RW ]; then guard; log "mf2 rows p300 fix_rh -> $RW"
  $PY -E -u -m tempest.forecast.modeF_global rows --out $RW --points 300 --first-year 2016 --last-year 2022 --fix-rh > $R/mf2_rows.log 2>&1
  grep -q "^wrote $RW" $R/mf2_rows.log || { log "mf2 rows build failed; stops"; exit 1; }; fi
for s in 0 1; do
  tr_ mf2_plain_s$s --seed $s || exit 1
  if [ $INIT = 1 ]; then tr_ mf2_rec_s$s --seed $s $REC --init $M/mf2_plain_s$s.pt || exit 1; else tr_ mf2_rec_s$s --seed $s $REC || exit 1; fi
  JL=mf2_judge_rec_s${s}_vs_plain_s$s.log jd $M/mf2_plain_s$s.pt $RW $M/mf2_rec_s$s.pt $RW
  JL=mf2_info_rec_s${s}_vs_shipped.log jd $M/v4p300_do01.pt $LEG $M/mf2_rec_s$s.pt $RW
  net mf2_rec_s$s mf_mf2_rec_s$s.npz; net mf2_plain_s$s mf_mf2_plain_s$s.npz
  stk fc_C_mf2_rec_s$s mf_mf2_rec_s$s.npz; stk fc_C_mf2_plain_s$s mf_mf2_plain_s$s.npz
  grep -q "RULE PASS" $R/mf2_judge_rec_s0_vs_plain_s0.log || { log "mf2 seed 0 gate FAIL: twin skipped"; break; }
done
grep -q "RULE PASS" $R/mf2_judge_rec_s1_vs_plain_s1.log 2>/dev/null && log "mf2 ship-net stage CONFIRMED (both seeds)" || log "mf2 ship-net stage not confirmed"
log "mf2 queue done"
