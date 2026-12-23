# 0nz (2026-12-12): clim arm Q trained with the confirmed rec recipe (--conv 64 --init mf2q_clim_s0 --lr 2e-4 --col-weight T:12000-18000:3
# --rh-bounded), p100 fix_rh rows, clim_1deg_le2020, seed 0, GPU. Why: in 0ny the clim arm cost 24 h u12-18 in the full stack (GFS
# domain shift), and v3 fixed it by switching Q off at 0-2 d (DEV-picked). A better Q could keep Q at all leads without that switch.
# Rules (set before):
#  fit    mf2q_mix3L.py (lead-resolved, fit 2021, judged 2022) with Q = mf2q_rec_s0: its own RULE line (>= 8/16 at 8-10 d, 0 worse).
#  stack  mf_mix_mm + stack_modef vs MF_NPZ_REF = rec_ens2, 0 cells worse CI > 0 on full vs ref_full -> PASS: v4 (Q at all leads)
#         replaces v3 as the recommended weights. FAIL -> v4b (same, Q off at 0-2 d) is judged against v3 with the same 0-worse rule
#         and kept only if it has more better cells (CI < 0) than v3 (4/36); else v3 stays.
# Guards: < 2 trains, GPU < 78 C, RAM >= 8 GB. New files only.
cd /c/Users/Senai/Tempest-ARKNET
R=data/kit/rebuild; F=$R/final_combo; M=results/MF_global; PY=".venv/Scripts/python.exe"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 PYTHONIOENCODING=utf-8
ram() { $PY -E -P -c "
import ctypes
class M(ctypes.Structure): _fields_=[('l',ctypes.c_ulong),('m',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in 'tp ap tf af tv av ae'.split()]
s=M(); s.l=ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); print(int(s.ap/2**30*10))"; }
gpu() { nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1; }
until [ "$(ps -ef | grep 'modeF_global train' | grep -vc grep)" -lt 2 ] && [ "$(gpu)" -lt 78 ] && [ "$(ram)" -ge 80 ]; do sleep 60; done
O=$M/mf2q_rec_s0.pt
[ -e $O ] || $PY -E -u -m tempest.forecast.modeF_global train --rows data/train/mfg_rows_p100_fixrh.npz --out $O --width 1024 --depth 3 --cosine --dropout 0.1 \
  --clim models/global/clim_1deg_le2020.npz --nll-weight 0.3 --seed 0 --conv 64 --init $M/mf2q_clim_s0.pt --lr 2e-4 --col-weight T:12000-18000:3 --rh-bounded \
  > $R/mf2q_train_rec_s0.log 2>&1 || { echo "train FAILED"; exit 1; }
tail -1 $R/mf2q_train_rec_s0.log
until [ "$(ram)" -ge 80 ]; do sleep 60; done
W=$F/mf2q_mix3L_qrec_w.npz
[ -e $W ] || CUDA_VISIBLE_DEVICES=-1 $PY -E -u -W ignore $R/mf2q_mix3L.py $M/mf2r_rec_s0.pt $M/mf2r_rec_s1.pt $O data/train/mfg_rows_p300_fixrh.npz $W > $R/mf2q_mix3L_qrec.log 2>&1
tail -1 $R/mf2q_mix3L_qrec.log | cut -c1-250
$PY -E - <<PYEOF
import numpy as np, os
z = dict(np.load("$W")); w = z["w"].copy(); assert z["lead_hi"][0] == 48; w[0] = z["wC"][0]; z["w"] = w
z["note"] = np.array("0nz v4b: mf2q_mix3L_qrec_w with the 0-2 d band = its wC (Q off at 0-2 d)")
o = "$F/mf2q_mix3L_qrec_noQ02_w.npz"
if not os.path.exists(o): np.savez(o + ".tmp.npz", **z); os.replace(o + ".tmp.npz", o)
PYEOF
for t in qrec qrec_noQ02; do
  N=$F/mf_mf2q_mix3L_${t}_mm.npz; L=$F/fc_D_mixmmL_${t}_vs_ens2.log
  [ -e $N ] || CUDA_VISIBLE_DEVICES=-1 $PY -E -u -W ignore $R/mf_mix_mm.py . $F/mf2q_mix3L_${t}_w.npz $N 2>&1 | tail -2
  [ -e $L ] || env CUDA_VISIBLE_DEVICES=-1 GX_TOP=750 MF_NPZ=$N MF_NPZ_REF=$F/mf_mf2r_rec_ens2.npz $PY -E -u -W ignore $R/stack_modef.py . > $L 2>&1
  echo "$t: $(grep 'net swap: full vs ref_full' $L | cut -c1-200)"
done
echo "0nz end"
