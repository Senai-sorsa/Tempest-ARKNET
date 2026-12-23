cd /c/Users/Senai/Tempest-ARKNET
# DP10e: arm G + clim prior with the u, v, T, RH >= 12 km prior columns made constant (--clim-drop u,v,T,RH:12000), seed 0, vs arm G seed 0; CPU. nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_DP10e.log
J='C:/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/dp10_judge.py'
echo "start $(date +%H:%M)" >> $L
CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -u -W ignore scripts/global/dp6_gefs.py train --arm G --seed 0 --tag _climn12 --clim results/MF_global/clim_1deg_le2015.npz --clim-drop u,v,T,RH:12000 > data/kit/rebuild/train_dp6_G_climn12.log 2>&1 || { echo "failed train" >> $L; exit 1; }
echo "trained $(date +%H:%M)" >> $L
CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore $J results/MF_global/clim_1deg_le2015.npz "" _climn12 u,v,T,RH:12000 > data/kit/rebuild/dp10e_judge.log 2>&1 || { echo "failed judge" >> $L; exit 1; }
echo "DP10e judged $(date +%H:%M)" >> $L
