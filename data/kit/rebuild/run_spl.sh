cd /c/Users/Senai/Tempest-ARKNET
# SPL1 (2026-12-05 23:2x): SB11b / QBO1c fixed the upper tails but lost all of sb4_ee's 0-1 km gain. Post-hoc member splice: sb4_ee below 12 km, anchor arm at >= 12 km (u, v, T). Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
until grep -q "PR1 scored\|PR1 failed" $L; do sleep 60; done
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
for s in sb11b qbo1c; do test -e data/kit/rebuild/spl_$s.npz || eval $P scripts/global/strat_blend.py sb4_ee ${s}_anchor12k 11999 spl_$s u,v,T >> data/kit/rebuild/spl_build.log 2>&1; done
test -e data/kit/rebuild/spl_qbo1c.npz || { echo "SPL1 failed: build $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_SPL1.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee sb11b_anchor12k qbo1c_anchor12k spl_sb11b spl_qbo1c > data/kit/rebuild/exp_SPL1.log 2>&1
test -e data/kit/rebuild/exp_zone_SPL1.log || eval $P scripts/global/rebuild_zone_score.py sb4_ee sb11b_anchor12k qbo1c_anchor12k spl_sb11b spl_qbo1c > data/kit/rebuild/exp_zone_SPL1.log 2>&1
test -e data/kit/rebuild/exp_qbo_SPL1.log || eval $P scripts/global/rebuild_qbo_score.py sb4_ee sb11b_anchor12k qbo1c_anchor12k spl_sb11b spl_qbo1c > data/kit/rebuild/exp_qbo_SPL1.log 2>&1
echo "SPL1 scored $(date +%H:%M)" >> $L
