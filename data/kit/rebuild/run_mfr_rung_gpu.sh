# Generic GPU rung for the Mode F retrain 12-18 km ladder (2026-12-12, after 0ng): bash run_mfr_rung_gpu.sh TAG "EXTRA FLAGS".
# Net = --conv 64 --init <same-seed plain> --lr 3e-4 (unless EXTRA sets --lr; the later flag wins in argparse) + EXTRA, on the p100
# fix_rh rows. Seed 1 runs first (the seed that kept failing T12-18 0-2 d); seed 0 runs only if seed 1 PASSes.
# Rule (set before, mfr_judge.py header): >= 8/16 cells at 8-10 d CI < 0, 0 cells > 0.5 % worse CI > 0, RH 12-18 km 0-2 d <= +0.3 %,
# vs the same-seed plain; CONFIRMED needs both seeds PASS. Safety: starts a training only with < 2 modeF_global trains running,
# GPU < 78 C, free RAM >= 4 GB. New files only (net results/MF_global/mfr_conv64i_${TAG}_s{s}g.pt).
cd /c/Users/Senai/Tempest-ARKNET
T=$1; X=$2; [ -n "$T" ] || exit 2
Q=data/kit/rebuild/queue_bag_2026-12-11.log; R=data/kit/rebuild; PY=".venv/Scripts/python.exe"; RW=data/train/mfg_rows_p100_fixrh.npz; M=results/MF_global
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONIOENCODING=utf-8
log() { echo "$(date +%H:%M) $*" >> $Q; }
freeram() { $PY -E -P -c "
import ctypes
class M(ctypes.Structure): _fields_=[('l',ctypes.c_ulong),('m',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in 'tp ap tf af tv av ae'.split()]
s=M(); s.l=ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); print(int(s.ap/2**30*10))"; }
wait_safe() { while :; do n=$(ps -ef | grep "modeF_global train" | grep -vc grep); t=$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)
  [ "$n" -lt 2 ] && [ "${t:-99}" -lt 78 ] && [ "$(freeram)" -ge 40 ] && return; sleep 60; done; }
for s in 1 0; do P=$M/mfr_plain_s0.pt; [ $s = 1 ] && P=$M/mfr_plain_s1g.pt; N=$M/mfr_conv64i_${T}_s${s}g.pt
  [ -e $N ] || { wait_safe; log "mfr-$T train (GPU) $N: $X"
    $PY -E -u -m tempest.forecast.modeF_global train --rows $RW --out $N --seed $s --conv 64 --init $P --lr 3e-4 $X > $R/mfr_train_${T}_s${s}g.log 2>&1 \
      && log "mfr-$T trained: $(tail -1 $R/mfr_train_${T}_s${s}g.log)" || { log "mfr-$T train s$s FAILED"; exit 1; }; }
  JL=mfr_judge_conv64i_${T}_s${s}g_vs_plain_s${s}.log
  CUDA_VISIBLE_DEVICES=-1 $PY -E -u $R/mfr_judge.py $P $RW $N $RW > $R/$JL 2>&1; log "mfr-$T judge $JL: $(tail -1 $R/$JL)"
  grep -q "RULE PASS" $R/$JL || { log "mfr-$T seed $s FAIL: rung ends"; break; }
done
log "mfr-$T queue end"
