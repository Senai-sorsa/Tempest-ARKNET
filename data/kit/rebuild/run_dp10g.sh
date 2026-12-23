cd /c/Users/Senai/Tempest-ARKNET
# DP10g: cell router G / G_clim, w chosen on 2018, judged 2019, both seeds, mix + hard (CPU, read-only). nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_DP10g.log
J='C:/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/dp10g_route.py'
P="PYTHONPATH=. CUDA_VISIBLE_DEVICES=-1 .venv/Scripts/python -u -W ignore"
C=results/MF_global/clim_1deg_le2015.npz
echo "start $(date +%H:%M)" >> $L
for s in "" _s1; do for m in mix hard; do
eval $P $J $C "'$s'" $m > data/kit/rebuild/dp10g_${m}${s}.log 2>&1 || { echo "failed $m$s" >> $L; exit 1; }
done; done
echo "DP10g judged $(date +%H:%M)" >> $L
