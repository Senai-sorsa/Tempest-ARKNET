cd /c/Users/Senai/Tempest-ARKNET
# WT4: is the WT2 cells95t wind shrink real out of time? Apply it to b5_t59p_b5f (init + ft <= 2018) on 2019-21, score B5. CPU only. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
for f in 95 975; do
  test -e data/kit/rebuild/b5_wt4_$f.npz || eval $P scripts/global/spread_shrink.py b5_t59p_b5f b5_wt4_$f 0.$f 1000 5000 0 30 5000 12000 0 60 >> data/kit/rebuild/wt4.log 2>&1
  test -e data/kit/rebuild/b5_wt4_$f.npz || { echo "WT4 failed: shrink $f $(date +%H:%M)" >> $L; exit 1; }
done
test -e data/kit/rebuild/exp_b5_WT4.log || eval $P scripts/global/rebuild_b5_score.py t59p_b5f wt4_975 wt4_95 > data/kit/rebuild/exp_b5_WT4.log 2>&1
echo "WT4 scored $(date +%H:%M)" >> $L
