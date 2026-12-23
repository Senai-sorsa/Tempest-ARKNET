cd /c/Users/Senai/Tempest-ARKNET
# Zone split of the cold-tail SB arms (2-hr analysis 16:5x: the cold tail is polar). CPU only, after I4c is scored. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
until grep -q "I4c scored\|I4c failed" $L; do sleep 60; done
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 7000000 ]; do sleep 60; done
test -e data/kit/rebuild/exp_zone_SB.log || PYTHONPATH=. .venv/Scripts/python -W ignore scripts/global/rebuild_zone_score.py t46c_wind_half t59d_balloon_uv sb2_tzmax10 sb4_ee sb4_ee_s100 sb5_tbank12 > data/kit/rebuild/exp_zone_SB.log 2>&1 && echo "zone_SB scored $(date +%H:%M)" >> $L || echo "zone_SB failed $(date +%H:%M)" >> $L
