cd /c/Users/Senai/Tempest-ARKNET
# SB10 (20:4x): I7i showed the QBO-E 12-18 km wind tail and the polar cold tail grow with fine-tune length. No-training check: sb4_ee with u,v (a) and u,v,T (b) above 12 km from the 1000-step i7i_sb4short (same init, so a smaller seam than SB1's base splice). Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
echo "SB10 start $(date +%H:%M)" >> $L
test -e data/kit/rebuild/sb10_uv12.npz || eval $P scripts/global/strat_blend.py sb4_ee i7i_sb4short 12000 sb10_uv12 u,v >> data/kit/rebuild/sb10.log 2>&1
test -e data/kit/rebuild/sb10_uvT12.npz || eval $P scripts/global/strat_blend.py sb4_ee i7i_sb4short 12000 sb10_uvT12 u,v,T >> data/kit/rebuild/sb10.log 2>&1
test -e data/kit/rebuild/sb10_uvT12.npz || { echo "SB10 failed: splice $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_SB10.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee sb4_ee_s100 i7i_sb4short sb10_uv12 sb10_uvT12 > data/kit/rebuild/exp_SB10.log 2>&1
test -e data/kit/rebuild/exp_zone_SB10.log || eval $P scripts/global/rebuild_zone_score.py sb4_ee i7i_sb4short sb10_uv12 sb10_uvT12 > data/kit/rebuild/exp_zone_SB10.log 2>&1
test -e data/kit/rebuild/exp_qbo_SB10.log || eval $P scripts/global/rebuild_qbo_score.py sb4_ee i7i_sb4short sb10_uv12 sb10_uvT12 > data/kit/rebuild/exp_qbo_SB10.log 2>&1
echo "SB10 scored $(date +%H:%M)" >> $L
