cd /c/Users/Senai/Tempest-ARKNET
# WT2c: post-hoc cells95t shrink at half strength (0.975) on sb4_ee. CPU only, after WT3 scoring. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
until grep -q "WT3 scored\|WT3 failed" $L; do sleep 60; done
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
test -e data/kit/rebuild/wt2_sb4_cells975t.npz || eval $P scripts/global/spread_shrink.py sb4_ee wt2_sb4_cells975t 0.975 1000 5000 0 30 5000 12000 0 60 > data/kit/rebuild/wt2c.log 2>&1
test -e data/kit/rebuild/wt2_sb4_cells975t.npz || { echo "WT2c failed: shrink $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_WT2c.log || eval $P scripts/global/rebuild_t46_score.py dev_gram26m sb4_ee wt2_sb4_cells95t wt2_sb4_cells975t > data/kit/rebuild/exp_WT2c.log 2>&1
test -e data/kit/rebuild/exp_zone_WT2c.log || eval $P scripts/global/rebuild_zone_score.py sb4_ee wt2_sb4_cells95t wt2_sb4_cells975t > data/kit/rebuild/exp_zone_WT2c.log 2>&1
echo "WT2c scored $(date +%H:%M)" >> $L
