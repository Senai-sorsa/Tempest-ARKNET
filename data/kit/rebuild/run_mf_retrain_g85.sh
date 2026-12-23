# MF retrain, HRES stage (FINAL_VARIANT_TEST_PLAN §4; user approved the MS1 recipe 2026-12-11). CPU only, one train at a time.
# Recipe: conv 64 branch (B1) on the ship source rows with fix_rh, ref_p100 settings (w512 d3 30 ep, AdamW 1e-3), train 2016-20,
# val 2021, judged DEV 2022 only. The plain fix_rh net (same rows, same seed) is the like-for-like base; it is also the HRES-init
# checkpoint for the later GEFS stage.
# Rule (set before, mfr_judge.py header = house rule): conv vs plain on the same rows: >= 8/16 cells at 8-10 d better with CI < 0,
# 0 cells > 0.5 % worse with CI > 0, RH 12-18 km 0-2 d <= +0.3 %. PASS on seed 0 -> twin seed 1 (both must pass = CONFIRMED).
# Info (no gate): plain fix_rh vs ref_p100 and conv vs the shipped v4p300_do01 on the legacy rows, u/v/T only (RH truth differs).
# Guards: GPU < 85 C (copy of run_mf_retrain.sh 2026-12-11 23:2x: CPU-only jobs, laptop GPU idles at 80-81 C so the 80 C guard never cleared; user allowed raising barriers slightly) and free RAM >= 4 GB before every step, 3 min cooldown. New files only (never overwrites).
cd /c/Users/Senai/Tempest-ARKNET
Q=data/kit/rebuild/queue_bag_2026-12-11.log
R=data/kit/rebuild
PY=".venv/Scripts/python.exe"
RW=data/train/mfg_rows_p100_fixrh.npz
LEG=data/train/mfg_rows_p100.npz
M=results/MF_global
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 CUDA_VISIBLE_DEVICES=-1 PYTHONIOENCODING=utf-8
log() { echo "$(date +%H:%M) $*" >> $Q; }
ram() { $PY -E -P -c "
import ctypes
class M(ctypes.Structure): _fields_=[('l',ctypes.c_ulong),('m',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in 'tp ap tf af tv av ae'.split()]
s=M(); s.l=ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); print(int(s.ap/2**30*10))"; }
gpu() { nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1; }
guard() { sleep 180; while [ "$(gpu)" -ge 85 ] || [ "$(ram)" -lt 40 ]; do log "mfr guard wait: gpu $(gpu) C ram $(ram)/10 GB"; sleep 300; done; }
tr_() { out=$M/$1.pt; shift; [ -e $out ] && { log "mfr $out exists, kept"; return 0; }; guard; log "mfr train $out: $*"
  $PY -E -u -m tempest.forecast.modeF_global train --rows $RW --out $out "$@" > $R/mfr_train_$(basename $out .pt).log 2>&1 \
    && log "mfr trained $out: $(tail -1 $R/mfr_train_$(basename $out .pt).log)" || { log "mfr train $out FAILED"; return 1; }; }
jd() { guard; $PY -E -u $R/mfr_judge.py "$@" > $R/$JL 2>&1; log "mfr judge $JL: $(tail -1 $R/$JL)"; }

log "mfr queue start; waiting for $RW"
until grep -q "^wrote $RW" $R/mfr_rows_fixrh2.log 2>/dev/null; do
  grep -qiE "Traceback|Error" $R/mfr_rows_fixrh2.log && { log "mfr rows build failed; queue stops"; exit 1; }; sleep 120; done
JL=mfr_selfcheck.log jd $M/ref_p100.pt $LEG $M/ref_p100.pt $LEG
tr_ mfr_plain_s0 --seed 0 || exit 1
tr_ mfr_conv64_s0 --seed 0 --conv 64 || exit 1
JL=mfr_judge_conv64_s0_vs_plain_s0.log jd $M/mfr_plain_s0.pt $RW $M/mfr_conv64_s0.pt $RW
JL=mfr_info_plain_s0_vs_ref_p100.log jd $M/ref_p100.pt $LEG $M/mfr_plain_s0.pt $RW
JL=mfr_info_conv64_s0_vs_shipped.log jd $M/v4p300_do01.pt $LEG $M/mfr_conv64_s0.pt $RW
if grep -q "RULE PASS" $R/mfr_judge_conv64_s0_vs_plain_s0.log; then
  tr_ mfr_plain_s1 --seed 1 && tr_ mfr_conv64_s1 --seed 1 --conv 64 && \
  JL=mfr_judge_conv64_s1_vs_plain_s1.log jd $M/mfr_plain_s1.pt $RW $M/mfr_conv64_s1.pt $RW
  grep -q "RULE PASS" $R/mfr_judge_conv64_s1_vs_plain_s1.log && log "mfr HRES stage CONFIRMED (both seeds)" || log "mfr HRES stage: seed 1 not PASS"
else
  log "mfr HRES stage: conv64 s0 FAIL vs plain; next variant = conv 64 + init from mfr_plain_s0 at lr 3e-4 (MS1 fine-tune form)"
  tr_ mfr_conv64i_s0 --seed 0 --conv 64 --init $M/mfr_plain_s0.pt --lr 3e-4 && \
  JL=mfr_judge_conv64i_s0_vs_plain_s0.log jd $M/mfr_plain_s0.pt $RW $M/mfr_conv64i_s0.pt $RW
fi
log "mfr queue done"
