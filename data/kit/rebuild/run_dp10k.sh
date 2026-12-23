cd /c/Users/Senai/Tempest-ARKNET
# DP10k: DP10g router transferred to HRES Mode F (ref vs T49 clim arm), w on 2021, judged 2022 DEV, two seed pairs (CPU, read-only). nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_DP10k.log
J='C:/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/dp10k_hres.py'
P="PYTHONPATH=. CUDA_VISIBLE_DEVICES=-1 .venv/Scripts/python -u -W ignore"
M=results/MF_global
until ! ps -ef | grep -q "[d]p10g_route"; do sleep 30; done
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
echo "start $(date +%H:%M)" >> $L
eval $P $J $M/ref_p100.pt $M/t49_clim_p100.pt > data/kit/rebuild/dp10k.log 2>&1 || { echo "failed s0" >> $L; exit 1; }
eval $P $J $M/ref_s1_p100.pt $M/t49_s1_p100.pt > data/kit/rebuild/dp10k_s1.log 2>&1 || { echo "failed s1" >> $L; exit 1; }
echo "DP10k judged $(date +%H:%M)" >> $L
