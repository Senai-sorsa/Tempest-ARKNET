cd /c/Users/Senai/Tempest-ARKNET
# DP10-b (2026-12-09 02:2x): seed check of DP10's near-miss (RH 12-18 km 0-2 d +0.8 %): arm G and G + clim prior at seed 1, CPU (GPU has RV1m-e).
L=data/kit/rebuild/chain_DP10b.log; S=/c/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad
P="CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. .venv/Scripts/python -u -W ignore"
echo "start $(date +%H:%M)" >> $L
eval $P scripts/global/dp6_gefs.py train --arm G --seed 1 --tag _s1 > data/kit/rebuild/train_dp6_G_s1.log 2>&1 || { echo "failed G_s1" >> $L; exit 1; }
eval $P scripts/global/dp6_gefs.py train --arm G --seed 1 --tag _clim_s1 --clim results/MF_global/clim_1deg_le2015.npz > data/kit/rebuild/train_dp6_G_clim_s1.log 2>&1 || { echo "failed G_clim_s1" >> $L; exit 1; }
echo "trained $(date +%H:%M)" >> $L
eval $P $(cygpath -w $S/dp10_judge.py) results/MF_global/clim_1deg_le2015.npz _s1 > data/kit/rebuild/dp10b_judge.log 2>&1 || { echo "failed judge" >> $L; exit 1; }
echo "DP10b judged $(date +%H:%M)" >> $L
