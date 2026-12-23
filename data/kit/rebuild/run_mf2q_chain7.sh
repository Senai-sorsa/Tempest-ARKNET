# 0nu chain7 (2026-12-12): clim arm Q for the retrained Mode F (block C pick mf2r_rec_ens2), then the D5 mix refit on 2021.
# Q = t58 form (ship w1024 d3 cosine dropout 0.1, --clim clim_1deg_le2020, nll 0.3) on the p100 fix_rh rows (p300 clim train ~20 GB).
# Rule lives in mf2q_mix3.py (set before). Guards as var3: < 2 trains, GPU < 78 C, RAM >= 4 GB for the train (here >= 8 GB), mix >= 8 GB.
cd /c/Users/Senai/Tempest-ARKNET
Q=data/kit/rebuild/queue_bag_2026-12-11.log
R=data/kit/rebuild
PY=".venv/Scripts/python.exe"
M=results/MF_global
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 PYTHONIOENCODING=utf-8
log() { echo "$(date +%H:%M) $*" >> $Q; }
ram() { $PY -E -P -c "
import ctypes
class M(ctypes.Structure): _fields_=[('l',ctypes.c_ulong),('m',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in 'tp ap tf af tv av ae'.split()]
s=M(); s.l=ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); print(int(s.ap/2**30*10))"; }
gpu() { nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1; }
until [ "$(ps -ef | grep 'modeF_global train' | grep -vc grep)" -lt 2 ] && [ "$(gpu)" -lt 78 ] && [ "$(ram)" -ge 80 ]; do sleep 60; done
O=$M/mf2q_clim_s0.pt
if [ ! -e $O ]; then
  log "mf2q-chain7 train (GPU) $O"
  $PY -E -u -m tempest.forecast.modeF_global train --rows data/train/mfg_rows_p100_fixrh.npz --out $O --width 1024 --depth 3 --cosine --dropout 0.1 \
    --clim models/global/clim_1deg_le2020.npz --nll-weight 0.3 --seed 0 > $R/mf2q_train_clim_s0.log 2>&1 \
    && log "mf2q trained $O: $(tail -1 $R/mf2q_train_clim_s0.log)" || { log "mf2q train $O FAILED"; exit 1; }
fi
until [ "$(ram)" -ge 80 ]; do sleep 60; done
L=$R/mf2q_mix3_rec.log
[ -e $L ] || { CUDA_VISIBLE_DEVICES=-1 $PY -E -u -W ignore $R/mf2q_mix3.py $M/mf2r_rec_s0.pt $M/mf2r_rec_s1.pt $O data/train/mfg_rows_p300_fixrh.npz $R/final_combo/mf2q_mix3_rec_w.npz > $L 2>&1; log "mf2q mix3: $(tail -1 $L | cut -c1-200)"; }
log "mf2q-chain7 end"
