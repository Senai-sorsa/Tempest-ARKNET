# 0o0 (2026-12-12): seed agreement for the 0ny v3 mix (FINAL_VARIANT_TEST_PLAN §5 "a decision stands only if both seeds agree").
# v3 used a seed-0 clim arm only. Here Q = mf2q_clim_s1 (the chain7 recipe with --seed 1: ship w1024 d3 cosine dropout 0.1, --clim
# clim_1deg_le2020, nll 0.3, p100 fix_rh rows, GPU), lead-resolved mix refit on 2021 (mf2q_mix3L.py), 0-2 d band = its wC (v3 form).
# Rule (set before): full stack vs rec_ens2 with 0 cells worse CI > 0 on full vs ref_full -> seeds agree, v3 stands.
# Worse cell(s) -> seeds disagree -> by §5 the default (no mix in the stack) wins; the mix stays for raw-sample use only.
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
O=$M/mf2q_clim_s1.pt
[ -e $O ] || $PY -E -u -m tempest.forecast.modeF_global train --rows data/train/mfg_rows_p100_fixrh.npz --out $O --width 1024 --depth 3 --cosine --dropout 0.1 \
  --clim models/global/clim_1deg_le2020.npz --nll-weight 0.3 --seed 1 > $R/mf2q_train_clim_s1.log 2>&1 || { echo "train FAILED"; exit 1; }
tail -1 $R/mf2q_train_clim_s1.log
until [ "$(ram)" -ge 80 ]; do sleep 60; done
W=$F/mf2q_mix3L_qs1_w.npz
[ -e $W ] || CUDA_VISIBLE_DEVICES=-1 $PY -E -u -W ignore $R/mf2q_mix3L.py $M/mf2r_rec_s0.pt $M/mf2r_rec_s1.pt $O data/train/mfg_rows_p300_fixrh.npz $W > $R/mf2q_mix3L_qs1.log 2>&1
tail -1 $R/mf2q_mix3L_qs1.log | cut -c1-250
$PY -E - <<PYEOF
import numpy as np, os
z = dict(np.load("$W")); w = z["w"].copy(); assert z["lead_hi"][0] == 48; w[0] = z["wC"][0]; z["w"] = w
z["note"] = np.array("0o0: mf2q_mix3L_qs1_w with the 0-2 d band = its wC (v3 form, Q seed 1)")
o = "$F/mf2q_mix3L_qs1_noQ02_w.npz"
if not os.path.exists(o): np.savez(o + ".tmp.npz", **z); os.replace(o + ".tmp.npz", o)
PYEOF
N=$F/mf_mf2q_mix3L_qs1_noQ02_mm.npz; L=$F/fc_D_mixmmL_qs1_noQ02_vs_ens2.log
[ -e $N ] || CUDA_VISIBLE_DEVICES=-1 $PY -E -u -W ignore $R/mf_mix_mm.py . $F/mf2q_mix3L_qs1_noQ02_w.npz $N 2>&1 | tail -2
[ -e $L ] || env CUDA_VISIBLE_DEVICES=-1 GX_TOP=750 MF_NPZ=$N MF_NPZ_REF=$F/mf_mf2r_rec_ens2.npz $PY -E -u -W ignore $R/stack_modef.py . > $L 2>&1
echo "qs1_noQ02: $(grep 'net swap: full vs ref_full' $L | cut -c1-200)"
echo "0o0 end"
