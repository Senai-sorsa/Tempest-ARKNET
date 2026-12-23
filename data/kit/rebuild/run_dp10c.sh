cd /c/Users/Senai/Tempest-ARKNET
# DP10c: arm G + clim prior + T57c lead gate (--lead-gate), seed 0, vs arm G seed 0; CPU. nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_DP10c.log
J='C:/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/dp10_judge.py'
echo "start $(date +%H:%M)" >> $L
CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore scripts/global/dp6_gefs.py train --arm G --seed 0 --tag _climlg --clim results/MF_global/clim_1deg_le2015.npz --lead-gate > data/kit/rebuild/train_dp6_G_climlg.log 2>&1 || { echo "failed train" >> $L; exit 1; }
echo "trained $(date +%H:%M)" >> $L
PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore $J results/MF_global/clim_1deg_le2015.npz "" _climlg > data/kit/rebuild/dp10c_judge.log 2>&1 || { echo "failed judge" >> $L; exit 1; }
echo "DP10c judged $(date +%H:%M)" >> $L
