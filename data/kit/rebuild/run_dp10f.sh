cd /c/Users/Senai/Tempest-ARKNET
# DP10f: arm G + clim prior PLACEBO: every u,v,T,RH prior column constant (dead inputs; tests judge noise between two arm-G fits) (--clim-drop u,v,T,RH:0), seed 0, vs arm G seed 0; CPU. nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_DP10f.log
J='C:/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/dp10_judge.py'
echo "start $(date +%H:%M)" >> $L
CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -u -W ignore scripts/global/dp6_gefs.py train --arm G --seed 0 --tag _climn0 --clim results/MF_global/clim_1deg_le2015.npz --clim-drop u,v,T,RH:0 > data/kit/rebuild/train_dp6_G_climn0.log 2>&1 || { echo "failed train" >> $L; exit 1; }
echo "trained $(date +%H:%M)" >> $L
CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore $J results/MF_global/clim_1deg_le2015.npz "" _climn0 u,v,T,RH:0 > data/kit/rebuild/dp10f_judge.log 2>&1 || { echo "failed judge" >> $L; exit 1; }
echo "DP10f judged $(date +%H:%M)" >> $L
