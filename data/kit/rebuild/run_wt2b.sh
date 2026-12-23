cd /c/Users/Senai/Tempest-ARKNET
# WT2b: shrink sweep rung 2 - f 0.9 in the two cells, and f 0.95 cells + tropics 5-12 km. CPU, waits for RAM. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
ram 7000000; echo "WT2b start $(date +%H:%M)" >> $L
test -e data/kit/rebuild/wt2_sb4_cells90.npz || eval $P scripts/global/spread_shrink.py sb4_ee wt2_sb4_cells90 0.9 1000 5000 0 30 5000 12000 30 60 >> data/kit/rebuild/wt2b.log 2>&1
test -e data/kit/rebuild/wt2_sb4_cells95t.npz || eval $P scripts/global/spread_shrink.py sb4_ee wt2_sb4_cells95t 0.95 1000 5000 0 30 5000 12000 0 60 >> data/kit/rebuild/wt2b.log 2>&1
ram 7000000
test -e data/kit/rebuild/exp_WT2b.log || eval $P scripts/global/rebuild_t46_score.py dev_gram26m sb4_ee wt2_sb4_cells95 wt2_sb4_cells90 wt2_sb4_cells95t > data/kit/rebuild/exp_WT2b.log 2>&1
ram 7000000
test -e data/kit/rebuild/exp_zone_WT2b.log || eval $P scripts/global/rebuild_zone_score.py dev_gram26m sb4_ee wt2_sb4_cells95 wt2_sb4_cells90 wt2_sb4_cells95t > data/kit/rebuild/exp_zone_WT2b.log 2>&1
echo "WT2b scored $(date +%H:%M)" >> $L
