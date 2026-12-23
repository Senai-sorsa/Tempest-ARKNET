# var3 (2026-12-12 03:4x): = run_mf2r_var2.sh without the seed-0-gate skip, seeds from SEEDS (default "0 1"). Used for the block C
# swap twin of mf2r_rec (s0 gate FAIL 2/16 vs plain, but SWAP PASS vs shipped): block C needs both seeds on the swap rule.
# var2 (2026-12-12 03:4x): = run_mf2r_var.sh plus RAM gates, after the 03:45 near-OOM (the info judge loads both p300 row sets,
# ~18.5 GB private): info judge only with free RAM >= 22 GB (Mode F eval gate), other CPU steps with >= 8 GB. Optional
# WAIT_FOR=<queue-log text> holds the start until a line written by another job's jd() appears.
# Generic stage 2b variant (2026-12-12 03:4x, after mf2r_rec s0 gate FAIL 2/16): bash run_mf2r_var.sh TAG "FLAGS" [init|scratch].
# Same rules, guards and steps as run_mf2r_rec.sh (header below, set before); nets mf2r_TAG_s*, init from mf2g_plain_s* unless 'scratch'.
# Stage 2b (2026-12-12 03:3x): ship-form Mode F net with the CONFIRMED retrain recipe of rung cwT3rblr2 (0nl: both seeds PASS on
# p100 rows): --conv 64 --init <same-seed ship-form plain mf2g_plain_s*> --lr 2e-4 --col-weight T:12000-18000:3 --rh-bounded,
# shipped hyper-parameters (w1024 d3 cosine dropout 0.1) on the p300 fix_rh rows, GPU. Rules (set before, = run_mf_stage2.sh):
#  gate   mfr_judge.py rec vs mf2g_plain same seed, same rows, DEV 2022: >= 8/16 cells at 8-10 d CI < 0, 0 cells > 0.5 % worse
#         CI > 0, RH 12-18 km 0-2 d <= +0.3 %; seed 0 then seed 1 (seed 1 only on a seed-0 PASS); both PASS = ship-net CONFIRMED.
#  info   rec vs shipped v4p300_do01 on the legacy p300 rows.
#  block C stack_modef.py GX_TOP 750 vs mf_shipped.npz, net swap rule read by swap_verdict.py (no cell worse CI > 0 and >= 1
#         headline cell 240 h u/T 0-1 km better CI < 0); both seeds SWAP PASS = swap candidate (the swap waits for the decision).
# Safety: train starts only with < 2 modeF_global trains running, GPU < 78 C, free RAM >= 4 GB. New files only (tags mf2r_*).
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
T=$1; REC="$2"; MODE=${3:-init}
guard() { while :; do n=$(ps -ef | grep "modeF_global train" | grep -vc grep); [ "$n" -lt 2 ] && [ "$(gpu)" -lt 78 ] && [ "$(ram)" -ge 40 ] && return; sleep 60; done; }
tr_() { out=$M/$1.pt; shift; [ -e $out ] && { log "mf2r $out exists, kept"; return 0; }; guard; log "mf2r train (GPU) $out: $*"
  $PY -E -u -m tempest.forecast.modeF_global train --rows $RW --out $out $SHIP "$@" > $R/mf2r_train_$(basename $out .pt).log 2>&1 \
    && log "mf2r trained $out: $(tail -1 $R/mf2r_train_$(basename $out .pt).log)" || { log "mf2r train $out FAILED"; return 1; }; }
rg() { while [ "$(ram)" -lt $1 ]; do sleep 60; done; }
jd() { [ -e $R/$JL ] && return 0; case $JL in *_info_*) rg 220;; *) rg 80;; esac; CUDA_VISIBLE_DEVICES=-1 $PY -E -u $R/mfr_judge.py "$@" > $R/$JL 2>&1; log "mf2r judge $JL: $(tail -1 $R/$JL)"; }
net() { [ -e $F/$2 ] && return 0; rg 80; CUDA_VISIBLE_DEVICES=-1 $PY -E -W ignore $R/fc_mf_net.py . $M/$1.pt $F/$2 > $F/${2%.npz}.log 2>&1 || log "mf2r fc_mf_net $1 FAILED"; }
stk() { L=$F/$1.log; [ -e $L ] && return 0; rg 80; env CUDA_VISIBLE_DEVICES=-1 GX_TOP=750 MF_NPZ=$F/$2 MF_NPZ_REF=$F/mf_shipped.npz $PY -E -u -W ignore $R/stack_modef.py . > $L 2>&1
  log "mf2r $1: $(CUDA_VISIBLE_DEVICES=-1 $PY -E -P $R/swap_verdict.py $L | cut -c1-260) | stack: $(tail -1 $L | cut -c1-120)"; }

[ -n "$WAIT_FOR" ] && until grep -qF "$WAIT_FOR" $Q; do sleep 60; done
log "mf2r-$T start: ship-form net, recipe $REC ($MODE)"
for s in ${SEEDS:-0 1}; do
  [ -e $M/mf2g_plain_s$s.pt ] || { log "mf2r missing $M/mf2g_plain_s$s.pt; stops"; exit 1; }
  if [ $MODE = scratch ]; then tr_ mf2r_${T}_s$s --seed $s $REC || exit 1; else tr_ mf2r_${T}_s$s --seed $s $REC --init $M/mf2g_plain_s$s.pt || exit 1; fi
  JL=mf2r_judge_${T}_s${s}_vs_plain_s$s.log jd $M/mf2g_plain_s$s.pt $RW $M/mf2r_${T}_s$s.pt $RW
  JL=mf2r_info_${T}_s${s}_vs_shipped.log jd $M/v4p300_do01.pt $LEG $M/mf2r_${T}_s$s.pt $RW
  net mf2r_${T}_s$s mf_mf2r_${T}_s$s.npz
  stk fc_C_mf2r_${T}_s$s mf_mf2r_${T}_s$s.npz
done
# fix 05:06: both seeds' gate logs must PASS (SEEDS=1 runs used to report CONFIRMED from s1 alone)
grep -q "RULE PASS" $R/mf2r_judge_${T}_s0_vs_plain_s0.log 2>/dev/null && grep -q "RULE PASS" $R/mf2r_judge_${T}_s1_vs_plain_s1.log 2>/dev/null && log "mf2r-$T ship-net stage CONFIRMED (both seeds)" || log "mf2r-$T ship-net stage not confirmed"
log "mf2r-$T queue end"
