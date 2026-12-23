# 0nd ladder rung 3 (2026-12-12): cw2 s0g fixed T12-18 (-0.6..-1.1 %) but RH12-18 0-2 d got worse (+0.8 %). RH at 12-18 km sits near 0 %, so
# score RH by the 0-100 censored CRPS (--rh-bounded, B4) and keep the T 12-18 km x2 up-weight: --col-weight T:12000-18000:2.
# Arms: cwT2rb s0g (init mfr_plain_s0), cwT2rb s1g (init mfr_plain_s1g). Starts after "mfrc queue done". Rule:
# (>= 8/16 cells at 8-10 d CI < 0, 0 cells > 0.5 % worse CI > 0, RH 12-18 km 0-2 d <= +0.3 %) vs the same-seed plain; CONFIRMED needs
# both seeds PASS. Safety: one training at a time here; starts only with < 2 modeF_global trains running, GPU < 78 C, free RAM >= 4 GB.
cd /c/Users/Senai/Tempest-ARKNET
Q=data/kit/rebuild/queue_bag_2026-12-11.log; R=data/kit/rebuild; PY=".venv/Scripts/python.exe"; RW=data/train/mfg_rows_p100_fixrh.npz; M=results/MF_global
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONIOENCODING=utf-8
log() { echo "$(date +%H:%M) $*" >> $Q; }
freeram() { $PY -E -P -c "
import ctypes
class M(ctypes.Structure): _fields_=[('l',ctypes.c_ulong),('m',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in 'tp ap tf af tv av ae'.split()]
s=M(); s.l=ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); print(int(s.ap/2**30*10))"; }
wait_safe() { while :; do n=$(ps -ef | grep "modeF_global train" | grep -vc grep); t=$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)
  [ "$n" -lt 2 ] && [ "$t" -lt 78 ] && [ "$(freeram)" -ge 40 ] && return; sleep 60; done; }
until grep -q "mfrc queue done" $Q; do sleep 60; done
for s in 0 1; do P=$M/mfr_plain_s0.pt; [ $s = 1 ] && P=$M/mfr_plain_s1g.pt; N=$M/mfr_conv64i_cwT2rb_s${s}g.pt
  [ -e $N ] || { wait_safe; log "mfrd train (GPU) $N"
    $PY -E -u -m tempest.forecast.modeF_global train --rows $RW --out $N --seed $s --conv 64 --init $P --lr 3e-4 \
      --col-weight T:12000-18000:2 --rh-bounded > $R/mfrd_train_cwT2rb_s${s}g.log 2>&1 \
      && log "mfrd trained: $(tail -1 $R/mfrd_train_cwT2rb_s${s}g.log)" || { log "mfrd train s$s FAILED"; exit 1; }; }
  JL=mfr_judge_conv64i_cwT2rb_s${s}g_vs_plain_s${s}.log
  CUDA_VISIBLE_DEVICES=-1 $PY -E -u $R/mfr_judge.py $P $RW $N $RW > $R/$JL 2>&1; log "mfrd judge $JL: $(tail -1 $R/$JL)"
  sleep 60; done
log "mfrd queue done"
