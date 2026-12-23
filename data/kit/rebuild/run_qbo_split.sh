cd /c/Users/Senai/Tempest-ARKNET
# Tropical 12-18 km wind tail by QBO30 phase (CPU, scoring only). After SB7 scores, when RAM allows. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
until grep -q "SB7 scored\|SB7 failed" $L; do sleep 60; done
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 7000000 ]; do sleep 60; done
test -e data/kit/rebuild/exp_qbo_SB.log || PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore scripts/global/rebuild_qbo_score.py t46c_wind_half t59d_balloon_uv t59p_uvrh sb4_ee sb4_ee_s100 i7c_steps i7d_era100k > data/kit/rebuild/exp_qbo_SB.log 2>&1 && echo "qbo_SB scored $(date +%H:%M)" >> $L || echo "qbo_SB failed $(date +%H:%M)" >> $L
